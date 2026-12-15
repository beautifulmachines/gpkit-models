"""The shadow shield trade against its closed form."""

from pathlib import Path

import numpy as np
import pytest
from gpkit import ureg
from gpkit.gpm import load

GPM = Path(__file__).parent.parent / "gpkitmodels/spacecraft/shadow_shield.gpm"


def test_closed_form():
    """At the optimum a boom metre and a shield e-folding cost the same mass.

    L = 2*rho*A/(rho_L*mu), mu*t = ln(k*S*T/(4*pi*D_max)) - 2*ln(L), and the
    dose limit's multiplier is rho*A/mu.
    """
    m = load(GPM)
    sol = m.localsolve(verbosity=0, reltol=1e-8)  # sensitivities lag the cost
    T = (10 * ureg.yr).to("s").magnitude
    L = 2 * 800 * 1 / (10 * 8)
    t = (np.log(4e-16 * 1e17 * T / (4 * np.pi * 1e3)) - 2 * np.log(L)) / 8
    mass = 10 * L + 800 * t
    assert sol["boom.L"].to("m").magnitude == pytest.approx(L, rel=1e-4)
    assert sol["shield.t"].to("m").magnitude == pytest.approx(t, rel=1e-4)
    assert sol.cost.to("kg").magnitude == pytest.approx(mass, rel=1e-5)
    assert sol.sens.variables["S"] == pytest.approx(800 / 8 / mass, rel=1e-4)
