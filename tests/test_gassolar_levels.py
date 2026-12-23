"""Gas and solar at each level of detail, and every choice of airframe part."""

from itertools import product
from pathlib import Path

import pytest
from gpkit.exceptions import UnboundedGP
from gpkit.gpm import GPMError, load

GASSOLAR = Path(__file__).parents[1] / "gpkitmodels" / "gassolar"


def weight(file, model, settings=None):
    "Takeoff weight in lbf."
    sol = load(GASSOLAR / file, model, settings=settings).solve(verbosity=0)
    return sol.cost.to("lbf").magnitude


@pytest.mark.parametrize(
    "model, expected",
    [
        ("GasPointMass", 252.084),
        ("GasAirframe", 190.107),
        ("design::Gas", 225.061),
        ("SolarAirframe", 85.159),
        ("design::Solar", 93.597),
        ("design::Solar25", 210.803),
    ],
)
def test_level(model, expected):
    assert weight("levels.gpm", model) == pytest.approx(expected, rel=1e-4)


def test_solar_is_a_choice_of_aircraft():
    "Gas and solar are two choices on one problem, Design."
    settings = {
        "Aircraft": "aircraft::SolarAircraft",
        "Station": "station::StratosphereStation",
    }
    assert weight("design.gpm", "Design", settings) == pytest.approx(93.597, rel=1e-4)


@pytest.mark.parametrize("model", ["design::Gas", "design::Solar"])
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
    """A combination solves if its configuration sizes the tail, and if the wing has
    a planform wherever solar or a conventional tail needs one."""
    settings = {
        "aircraft.Configuration": f"airframe::{configuration}",
        "aircraft.airframe.Wing": f"wing::{wing}",
        "aircraft.airframe.Fuselage": f"fuselage::{fuselage}",
        "aircraft.airframe.Tail": f"tail::{tail}",
    }
    conventional = configuration == "ConventionalAirframe"
    sized = tail == ("BoomTail" if conventional else "LumpedTail")
    needs_planform = conventional or model == "design::Solar"
    if sized and not (needs_planform and wing == "LumpedWing"):
        assert weight("levels.gpm", model, settings) > 0
    else:
        with pytest.raises((GPMError, UnboundedGP)):
            weight("levels.gpm", model, settings)
