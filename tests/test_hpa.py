"""Every choice of the human-powered aircraft's parts solves."""

from itertools import product
from pathlib import Path

import pytest
from gpkit.gpm import load

HPA = Path(__file__).parents[1] / "gpkitmodels" / "hpa" / "hpa.gpm"


@pytest.mark.parametrize(
    "spar, surface, propeller",
    product(
        ["TubeSpar", "BeamSpar", "CapSpar"],
        ["BuiltUp", "FoamCore"],
        ["SimpleProp", "DiskProp"],
    ),
)
def test_choices_solve(spar, surface, propeller):
    settings = {
        "ac.wing.Spar": spar,
        "ac.wing.Surface": surface,
        "ac.Propeller": propeller,
    }
    load(HPA, "Campaign", settings=settings).solve(verbosity=0)
