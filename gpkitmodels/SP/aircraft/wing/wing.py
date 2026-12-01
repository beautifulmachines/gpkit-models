"wing.py"

import numpy as np
from gpkit import SignomialsEnabled, Var, guess

from gpkitmodels.GP.aircraft.wing.wing import Wing as WingGP


class Wing(WingGP):
    """
    The wing plus its lift-curve slope, for designs where tail sizing depends on it.
    Adds a signomial constraint.
    """

    mw = Var("-", "span wise effectiveness")

    def setup(self, N=5):
        self.wing = WingGP.setup(self, N=N)
        with SignomialsEnabled():
            # first guess: no credit for finite-wing effects, so the first GP
            # uses the infinite-wing lift slope, 2*pi
            mw, AR = self.mw, self.planform.AR
            constraints = [guess({mw: 1, 2 * mw / AR: 0}) >= 2 * np.pi]

        return self.wing, constraints
