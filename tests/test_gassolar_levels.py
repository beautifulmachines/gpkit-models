"""Gas and solar at each level of detail, and every choice of airframe part."""

from itertools import product
from math import log, pi
from pathlib import Path

import pytest
from gpkit.exceptions import PrimalInfeasible
from gpkit.gpm import GPMError, load

GASSOLAR = Path(__file__).parents[1] / "gpkitmodels" / "gassolar"
LIB = "gpkitmodels/gassolar/"  # how a setting names one of its files


def weight(file, model, settings=None):
    "Takeoff weight in lbf."
    sol = load(GASSOLAR / file, model, settings=settings).solve(verbosity=0)
    return sol.cost.to("lbf").magnitude


@pytest.mark.parametrize(
    "model, expected",
    [
        ("GasPointMass", 252.334),
        ("GasAirframe", 177.291),
        (f"{LIB}design::Gas", 200.123),
        ("SolarAirframe", 89.946),
        (f"{LIB}design::Solar", 98.956),
        (f"{LIB}design::Solar25", 269.383),
    ],
)
def test_level(model, expected):
    assert weight("levels.gpm", model) == pytest.approx(expected, rel=1e-4)


def test_solar_is_a_choice_of_aircraft():
    "Gas and solar are two choices on one problem, Design."
    settings = {"Aircraft": f"{LIB}aircraft::SolarAircraft"}
    assert weight("design.gpm", "Design", settings) == pytest.approx(98.956, rel=1e-4)


TRANSIT = {"aircraft.Mission": f"{LIB}mission::GasTransitMission"}
DF70 = {"aircraft.power.Engine": f"{LIB}propulsion::DF70"}


def solved(settings):
    "The gas aircraft's values, by ref."
    sol = load(GASSOLAR / "design.gpm", "Gas", settings=settings).solve(verbosity=0)
    return {vk.ref: value for vk, value in sol.variables.items()}


def test_transit_against_the_wind():
    "The way out makes good its airspeed less the wind; the way back, its airspeed."
    v = solved(TRANSIT)
    V_wind = v["mission.station.V_wind"]
    for leg, headwind in (("out", V_wind), ("back", 0)):
        V_ground = v[f"mission.{leg}.leg.state.V"] - headwind  # knot
        distance = V_ground * v[f"mission.{leg}.t"]  # nmi
        assert distance == pytest.approx(200, rel=1e-3)


def test_transit_costs_weight():
    "Cruising to the station and back takes fuel, and more of it against a headwind."
    still = TRANSIT | {"mission.out.f_head": 0}
    no_transit, still_air, headwind = (
        weight("design.gpm", "Gas", settings) for settings in (None, still, TRANSIT)
    )
    assert no_transit < still_air < headwind


def test_fixed_engine():
    "The DF70 keeps its power and weight whatever the endurance."
    for days in (4, 5):
        v = solved(DF70 | {"mission.t": f"{days} [day]"})
        assert v["aircraft.power.engine.P_max"] == 5.17
        assert v["aircraft.power.engine.W"] == pytest.approx(7.76, rel=1e-4)


def test_latitude_sets_the_sun():
    "At the equator there is more sun than at 11 deg N, so the solar aircraft is lighter."
    settings = {"mission.latitude": "0 [deg]"}
    assert weight("design.gpm", "Solar", settings) < 90


@pytest.mark.parametrize("latitude", [-10, 20])
def test_wind_must_cover_the_latitude(latitude):
    "The solar station's December wind covers the equator to 11 deg N."
    with pytest.raises(PrimalInfeasible, match="from_pole"):
        weight("design.gpm", "Solar", {"mission.latitude": f"{latitude} [deg]"})


@pytest.mark.parametrize(
    "taper, k_y, k_mass, k_tip, k_web, k_core",
    [
        (1, 1 / 4, 1 / 3, 1 / 2, 1, 1 / 3),
        (0.5, 2 / 9, log(2) - 1 / 3, 2 - 2 * log(2), 3 / 4, 5 / 16),
    ],
)
def test_taper_factors(taper, k_y, k_mass, k_tip, k_web, k_core):  # noqa: PLR0913, PLR0917
    "The wing's taper factors against their integrals, worked out by hand."
    wing = "aircraft.airframe.wing"
    settings = {f"{wing}.planform.taper": taper}
    sol = load(GASSOLAR / "design.gpm", "Solar", settings=settings).solve(verbosity=0)
    values = {vk.ref: value for vk, value in sol.variables.items()}
    assert values[f"{wing}.planform.k_y"] == pytest.approx(k_y)
    assert values[f"{wing}.spar.k_mass"] == pytest.approx(k_mass, rel=1e-3)
    assert values[f"{wing}.spar.k_tip"] == pytest.approx(k_tip, rel=1e-3)
    assert values[f"{wing}.spar.k_web"] == pytest.approx(k_web)
    assert values[f"{wing}.spar.k_core"] == pytest.approx(k_core)


@pytest.mark.parametrize(
    "taper, k_tip, k_slope", [(1, 1 / 3, 1 / 2), (0.5, 8 * log(2) - 5, 1)]
)
def test_boom_deflection(taper, k_tip, k_slope):
    """A constant tube's tip deflects F*l^3/(3*E*I) and turns F*l^2/(2*E*I); a cone's
    are their integrals worked out."""
    boom = "aircraft.airframe.tail.boom"
    settings = {f"{boom}.taper": taper}
    sol = load(GASSOLAR / "design.gpm", "Solar", settings=settings).solve(verbosity=0)
    values = {vk.ref: value for vk, value in sol.variables.items()}
    assert values[f"{boom}.k_tip"] == pytest.approx(k_tip, rel=3e-3)
    assert values[f"{boom}.k_slope"] == pytest.approx(k_slope, rel=3e-3)


@pytest.mark.parametrize("model, expected", [("Gas", 203.379), ("Solar", 100.274)])
def test_static_margin(model, expected):
    "The tail gives the center of gravity's range, worked out from the design's geometry."
    settings = {"aircraft.airframe.Stability": f"{LIB}stability::StaticMargin"}
    problem = load(GASSOLAR / "design.gpm", model, settings=settings)
    sol = problem.localsolve(verbosity=0)
    assert sol.cost.to("lbf").magnitude == pytest.approx(expected, rel=1e-4)

    def si(name):
        return sol[f"aircraft.airframe.{name}"].to_base_units().magnitude

    S, S_h, l = si("wing.S"), si("tail.S_h"), si("tail.l")
    AR = sol["aircraft.airframe.wing.AR"]
    c = (S / AR) ** 0.5
    a_w = 2 * pi / (1 + 2 / AR)
    a_h = 2 * pi / (1 + 2 / 5)
    downwash = a_w * (c / (4 * pi * l) + 2 / (pi * AR))
    boom_EI = 150e9 * pi * si("tail.boom.r") ** 3 * si("tail.boom.t")
    bend = a_h * 0.5 * 1.225 * si("design.V_ne") ** 2 * S_h * l**2 / boom_EI
    V_h = S_h * l / (S * 28 / 27 * c)
    aft = V_h * a_h / (1 + bend) / a_w * (1 - downwash)
    forward = V_h * 0.75 / 1.3
    assert aft + forward == pytest.approx(0.35 + 0.2 + 0.14 / 1.3, rel=1e-3)


def test_boom_taper_limit():
    "Below a taper of 0.5 the boom's root no longer has the greatest stress."
    with pytest.raises(PrimalInfeasible, match="taper"):
        weight("design.gpm", "Solar", {"aircraft.airframe.tail.boom.taper": 0.4})


@pytest.mark.parametrize("model", [f"{LIB}design::Gas", f"{LIB}design::Solar"])
@pytest.mark.parametrize("configuration", ["LumpedAirframe", "ConventionalAirframe"])
@pytest.mark.parametrize(
    "wing, fuselage, tail",
    product(
        ["LumpedWing", "TaperedWing"],
        ["LumpedFuselage", "SpheroidFuselage"],
        ["LumpedTail", "BoomTail"],
    ),
)
def test_part_choices(model, configuration, wing, fuselage, tail):
    """A conventional airframe needs a wing with a planform and a boom tail to size
    against it. A lumped one needs a lumped tail, and has nowhere for solar's cells."""
    settings = {
        "aircraft.Configuration": f"{LIB}airframe::{configuration}",
        "aircraft.airframe.Wing": f"{LIB}wing::{wing}",
        "aircraft.airframe.Fuselage": f"{LIB}fuselage::{fuselage}",
        "aircraft.airframe.Tail": f"{LIB}tail::{tail}",
    }
    if configuration == "ConventionalAirframe":
        fits = wing == "TaperedWing" and tail == "BoomTail"
    else:
        fits = model == f"{LIB}design::Gas" and tail == "LumpedTail"
    if fits:
        assert weight("levels.gpm", model, settings) > 0
    else:
        with pytest.raises(GPMError, match="has type .* isn't one"):
            weight("levels.gpm", model, settings)
