"""Gas and solar at each level of detail, from a point mass to the full model."""

from pathlib import Path

import pytest
from gpkit.gpm import load

LEVELS = Path(__file__).parents[1] / "gpkitmodels" / "gassolar" / "levels.gpm"


@pytest.mark.parametrize(
    "model, weight",
    [
        ("GasPointMass", 190.565),
        ("GasAirframe", 107.102),
        ("aircraft.Gas", 114.037),
        ("SolarPointMass", 54.249),
        ("SolarAirframe", 63.025),
        ("aircraft.Solar", 68.333),
        ("aircraft.Solar25", 114.160),
    ],
)
def test_level(model, weight):
    sol = load(LEVELS, model).solve(verbosity=0)
    assert sol.cost.to("lbf").magnitude == pytest.approx(weight, rel=1e-4)
