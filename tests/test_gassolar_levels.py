"""Gas and solar at each level of detail, from a point mass to the full model."""

from pathlib import Path

import pytest
from gpkit.gpm import load

LEVELS = Path(__file__).parents[1] / "gpkitmodels" / "gassolar" / "levels.gpm"


@pytest.mark.parametrize(
    "model, weight",
    [
        ("GasPointMass", 195.753),
        ("GasAirframe", 167.042),
        ("aircraft.Gas", 190.132),
        ("SolarPointMass", 47.871),
        ("SolarAirframe", 85.159),
        ("aircraft.Solar", 93.597),
        ("aircraft.Solar25", 210.803),
    ],
)
def test_level(model, weight):
    sol = load(LEVELS, model).solve(verbosity=0)
    assert sol.cost.to("lbf").magnitude == pytest.approx(weight, rel=1e-4)
