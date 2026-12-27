"""Gas and solar at each level of detail, and every choice of airframe part."""

from itertools import product
from pathlib import Path

import pytest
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
        ("GasPointMass", 252.084),
        ("GasAirframe", 190.247),
        (f"{LIB}design::Gas", 225.273),
        ("SolarAirframe", 85.189),
        (f"{LIB}design::Solar", 93.633),
        (f"{LIB}design::Solar25", 211.009),
    ],
)
def test_level(model, expected):
    assert weight("levels.gpm", model) == pytest.approx(expected, rel=1e-4)


def test_solar_is_a_choice_of_aircraft():
    "Gas and solar are two choices on one problem, Design."
    settings = {
        "Aircraft": f"{LIB}aircraft::SolarAircraft",
        "Station": f"{LIB}station::StratosphereStation",
    }
    assert weight("design.gpm", "Design", settings) == pytest.approx(93.633, rel=1e-4)


@pytest.mark.parametrize("model", [f"{LIB}design::Gas", f"{LIB}design::Solar"])
@pytest.mark.parametrize("configuration", ["LumpedAirframe", "ConventionalAirframe"])
@pytest.mark.parametrize(
    "wing, fuselage, tail",
    product(
        ["LumpedWing", "RectangularWing"],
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
        fits = wing == "RectangularWing" and tail == "BoomTail"
    else:
        fits = model == f"{LIB}design::Gas" and tail == "LumpedTail"
    if fits:
        assert weight("levels.gpm", model, settings) > 0
    else:
        with pytest.raises(GPMError, match="has type .* isn't one"):
            weight("levels.gpm", model, settings)
