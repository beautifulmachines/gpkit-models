"spar loading for gust case"

import os

import pandas as pd
from adce.admath import cos
from gpkit import Var, VectorVariable
from numpy import array, pi

from gpkitmodels.tools.fit_constraintset import FitCS

from .sparloading import SparLoading


class GustL(SparLoading):
    """
    A gust load case for the spar: the same as the maximum-load case, plus the extra
    lift from flying through a vertical gust.
    """

    vgust = Var("m/s", "gust velocity", value=10)
    Ww = Var("lbf", "wing weight")
    v = Var("m/s", "vehicle speed")
    cl = Var("-", "wing lift coefficient")

    def return_cosm1(self, c):
        "1 - cos(eta*pi/2) outboard of the root, where the gust shape is nonzero"
        eta = array(c[self.wing.planform.eta])
        return 1 - array(cos(eta[1:] * pi / 2))

    def lift(self):
        "Lift along the span, raised by the gust's angle of attack, which is 0 at the root"
        N = self.wing.N
        agust = self.agust = VectorVariable(
            N, "agust", "-", "gust angle of attack", value={0: 0}
        )
        cosminus1 = self.cosminus1 = VectorVariable(
            N - 1, "cosminus1", "-", "1 minus cosine factor", value=self.return_cosm1
        )
        path = os.path.dirname(os.path.abspath(__file__))
        df = pd.read_csv(path + os.sep + "arctan_fit.csv").to_dict(orient="records")[0]
        gust = 1 + 2 * pi * agust / self.cl * (1 + self.Ww / self.W)
        return [
            # fit for arctan from 0 to 1, RMS = 0.044
            FitCS(df, agust[1:], [cosminus1 * self.vgust / self.v]),
            self.q >= self.W * self.N / self.b * self.cbar * gust,
        ]
