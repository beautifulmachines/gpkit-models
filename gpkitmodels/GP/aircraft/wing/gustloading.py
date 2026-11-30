"spar loading for gust case"

import os

import numpy as np
import pandas as pd
from adce.admath import cos
from gpkit import Var, VectorVariable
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
    Ww = Var("lbf", "wing weight")

    def setup(self, wing, state, v, cl, point_weights=None):
        # v and cl are the airspeed and wing lift coefficient of each flight condition
        self.v, self.cl = v, cl
        return super().setup(wing, state, point_weights)

    def return_cosm1(self, c):
        "1 - cos(eta*pi/2) outboard of the root, where the gust shape is nonzero"
        eta = array(c[self.wing.planform.eta])
        return 1 - array(cos(eta[1:] * pi / 2))

    def lift(self):
        "Lift along the span, raised by the worst gust, which is 0 at the root"
        N, M = self.wing.N, np.size(self.v)
        agust = self.agust = VectorVariable(
            (N - 1, M), "agust", "-", "gust angle of attack outboard of the root"
        )
        cosminus1 = self.cosminus1 = VectorVariable(
            N - 1, "cosminus1", "-", "1 minus cosine factor", value=self.return_cosm1
        )
        g = self.g = VectorVariable(
            N, "g", "-", "worst gust angle over lift coefficient", value={0: 0}
        )
        path = os.path.dirname(os.path.abspath(__file__))
        df = pd.read_csv(path + os.sep + "arctan_fit.csv").to_dict(orient="records")[0]
        gust = 1 + 2 * pi * g * (1 + self.Ww / self.W)
        return [
            # fit for arctan from 0 to 1, RMS = 0.044
            FitCS(df, agust, [cosminus1[:, None] * self.vgust / self.v]),
            g[1:, None] >= agust / self.cl,
            self.q >= self.W * self.n / self.b * self.cbar * gust,
        ]
