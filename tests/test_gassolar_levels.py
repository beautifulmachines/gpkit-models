"""Gas and solar at each level of detail, and every choice of airframe part."""

from itertools import product
from math import log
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
        ("GasAirframe", 190.565),
        (f"{LIB}design::Gas", 225.668),
        ("SolarAirframe", 85.256),
        (f"{LIB}design::Solar", 93.712),
        (f"{LIB}design::Solar25", 211.480),
    ],
)
def test_level(model, expected):
    assert weight("levels.gpm", model) == pytest.approx(expected, rel=1e-4)


def test_solar_is_a_choice_of_aircraft():
    "Gas and solar are two choices on one problem, Design."
    settings = {"Aircraft": f"{LIB}aircraft::SolarAircraft"}
    assert weight("design.gpm", "Design", settings) == pytest.approx(93.712, rel=1e-4)


def test_latitude_sets_the_sun():
    "At the equator there is more sun than at 11 deg N, so the solar aircraft is lighter."
    settings = {"mission.latitude": "0 [deg]"}
    assert weight("design.gpm", "Solar", settings) < 90


@pytest.mark.parametrize("latitude", [-10, 20])
def test_wind_must_cover_the_latitude(latitude):
    "The solar station's December wind covers the equator to 11 deg N."
    with pytest.raises(PrimalInfeasible, match="from_pole"):
        weight("design.gpm", "Solar", {"mission.latitude": f"{latitude} [deg]"})


def test_taper_factors():
    "The spar's quadrature sums against their integrals, worked out for a taper of 0.5."
    settings = {"aircraft.airframe.wing.planform.taper": 0.5}
    sol = load(GASSOLAR / "design.gpm", "Gas", settings=settings).solve(verbosity=0)
    shape = "aircraft.airframe.wing.spar.shape"
    values = {vk.ref: value for vk, value in sol.variables.items()}
    assert values[f"{shape}.k_mass"] == pytest.approx(log(2) - 1 / 3, rel=1e-3)
    assert values[f"{shape}.k_tip"] == pytest.approx(2 - 2 * log(2), rel=1e-3)
    assert values[f"{shape}.k_M"] == pytest.approx(2 / 9)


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
