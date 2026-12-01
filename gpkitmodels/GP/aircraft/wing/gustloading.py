"spar loading for gust case"

import os

import numpy as np
import pandas as pd
from adce.admath import cos
from gpkit import Model, Var, VectorVariable
from numpy import array, pi

from gpkitmodels.tools.fit_constraintset import FitCS

from .sparloading import SparLoading


class GustL(SparLoading):
    """
    A gust load case for the spar: the same as the maximum-load case, plus the extra
    lift from flying through a vertical gust. Over several flight conditions, each
    station is sized for its worst gust.
    """

    vgust = Var("m/s", "gust velocity", value=10)

    def setup(self, wing, qne, W, states, point_weights=None):
        # the flight conditions to size over, one or a list; each gives its V and rho
        states = [states] if isinstance(states, Model) else states
        self.v = np.hstack([np.ravel(s.V) for s in states])
        rho = np.hstack([np.ravel(s.rho) for s in states])
        self.qdyn = 0.5 * rho * self.v**2
        return super().setup(wing, qne, W, point_weights)

    def return_cosm1(self, c):
        "1 - cos(eta*pi/2) outboard of the root, where the gust shape is nonzero"
        eta = array(c[self.wing.planform.eta])
        return 1 - array(cos(eta[1:] * pi / 2))

    def lift(self):
        "Lift along the span, raised by the worst gust, which is 0 at the root"
        N, M = self.wing.N, np.size(self.v)
        agust = self.agust = VectorVariable(
            (M, N - 1), "agust", "-", "gust angle of attack outboard of the root"
        )
        cosminus1 = self.cosminus1 = VectorVariable(
            N - 1, "cosminus1", "-", "1 minus cosine factor", value=self.return_cosm1
        )
        g = self.g = VectorVariable(
            N, "g", "Pa", "worst gust angle times dynamic pressure", value={0: 0}
        )
        path = os.path.dirname(os.path.abspath(__file__))
        df = pd.read_csv(path + os.sep + "arctan_fit.csv").to_dict(orient="records")[0]
        S = self.wing.planform.S
        return [
            # fit for arctan from 0 to 1, RMS = 0.044
            # one row of agust per flight condition, one column per station
            FitCS(df, agust, [cosminus1 * self.vgust / self.v[:, None]]),
            g[1:] >= agust * self.qdyn[:, None],
            # the gust adds lift 2*pi*agust*qdyn per unit area, on top of carrying W
            self.q >= self.n / self.b * self.cbar * (self.W + 2 * pi * S * g),
        ]
