"""Gas and solar at each level of detail, from a point mass to the full model."""

from pathlib import Path

import pytest
from gpkit.gpm import load

LEVELS = Path(__file__).parents[1] / "gpkitmodels" / "gassolar" / "levels.gpm"


@pytest.mark.parametrize(
    "model, weight",
    [
        ("GasPointMass", 50.500),
        ("GasAirframe", 37.556),
        ("aircraft.Gas", 49.851),
        ("SolarPointMass", 41.549),
        ("SolarAirframe", 30.677),
        ("aircraft.Solar", 31.949),
    ],
)
def test_level(model, weight):
    sol = load(LEVELS, model).solve(verbosity=0)
    assert sol.cost.to("lbf").magnitude == pytest.approx(weight, rel=1e-4)
