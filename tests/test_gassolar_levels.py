"""Gas and solar at each level of detail, from a point mass to the full model."""

from pathlib import Path

import pytest
from gpkit.gpm import load

LEVELS = Path(__file__).parents[1] / "gpkitmodels" / "gassolar" / "levels.gpm"


@pytest.mark.parametrize(
    "model, weight",
    [
        ("GasPointMass", 195.753),
        ("GasAirframe", 127.425),
        ("aircraft.Gas", 141.172),
        ("SolarPointMass", 51.232),
        ("SolarAirframe", 80.955),
        ("aircraft.Solar", 88.221),
        ("aircraft.Solar25", 191.781),
    ],
)
def test_level(model, weight):
    sol = load(LEVELS, model).solve(verbosity=0)
    assert sol.cost.to("lbf").magnitude == pytest.approx(weight, rel=1e-4)
