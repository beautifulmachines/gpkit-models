"""Gas and solar at each level of detail, and every choice of airframe part."""

from itertools import product
from pathlib import Path

import pytest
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
@pytest.mark.parametrize(
    "wing, fuselage, tail",
    product(
        ["wing::LumpedWing", "wing::RectangularWing"],
        ["fuselage::LumpedFuselage", "fuselage::SpheroidFuselage"],
        ["tail::LumpedTail", "tail::BoomTail"],
    ),
)
def test_part_choices(model, wing, fuselage, tail):
    "Each combination solves, unless a part needs the shape a lumped wing doesn't have."
    settings = {
        "aircraft.airframe.Wing": wing,
        "aircraft.airframe.Fuselage": fuselage,
        "aircraft.airframe.Tail": tail,
    }
    if wing == "wing::LumpedWing" and (
        model == "design::Solar" or tail == "tail::BoomTail"
    ):
        with pytest.raises(GPMError, match=r"airframe\.wing has no (V_inside|S) "):
            load(GASSOLAR / "levels.gpm", model, settings=settings)
    else:
        assert weight("levels.gpm", model, settings) > 0
