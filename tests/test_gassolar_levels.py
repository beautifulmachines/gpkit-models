"""Gas and solar at each level of detail, from a point mass to the full model."""

from pathlib import Path

import pytest
from gpkit.gpm import load

LEVELS = Path(__file__).parents[1] / "gpkitmodels" / "gassolar" / "levels.gpm"


@pytest.mark.parametrize(
    "model, weight",
    [
        ("GasPointMass", 103.874),
        ("GasAirframe", 64.721),
        ("aircraft.Gas", 67.714),
        ("SolarPointMass", 69.219),
        ("SolarAirframe", 50.567),
        ("aircraft.Solar", 52.910),
    ],
)
def test_level(model, weight):
    sol = load(LEVELS, model).solve(verbosity=0)
    assert sol.cost.to("lbf").magnitude == pytest.approx(weight, rel=1e-4)
