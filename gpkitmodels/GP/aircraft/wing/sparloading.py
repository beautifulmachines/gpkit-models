"spar loading"

from gpkit import SignomialsEnabled, Var, VectorVariable
from numpy import pi

from gpkitmodels.GP.beam.beam import BeamLoading


class SparLoading(BeamLoading):
    """
    A load case for the spar: lift spread along the span at the maximum load factor,
    limited by stress, tip deflection and twist.
    """

    Nmax = Var("-", "max loading", value=5)
    Nsafety = Var("-", "safety load factor", value=1.0)
    kappa = Var("-", "max tip deflection ratio", value=0.2)
    W = Var("lbf", "loading weight")
    N = Var("-", "loading factor")
    twmax = Var("-", "max tip twist", value=15.0 * pi / 180)

    def lift(self):
        "Lift along the span, in proportion to the local chord"
        return [self.q >= self.N * self.W / self.b * self.cbar]

    def relief(self, point_weights):
        "Weights hanging from the spar, pulled down by this case's load factor"
        if point_weights is None:
            return None
        with SignomialsEnabled():
            return {i: -self.N * W for i, W in point_weights.items()}

    def setup(self, wing, state, point_weights=None):
        # point_weights maps a station to a weight hanging from the spar there,
        # such as a pod; this case's load factor turns it into relief.
        self.wing = wing
        spar = wing.spar
        b = self.b = wing.planform.b
        self.cbar = wing.planform.cbar

        constraints = [
            *BeamLoading.setup(self, spar, point_loads=self.relief(point_weights)),
            *self.lift(),
            self.N == self.Nsafety * self.Nmax,
            spar.material.sigma >= self.M[:-1] / spar.Sy,
            self.w[-1] / (b / 2) <= self.kappa,
        ]

        if hasattr(spar, "J"):  # the spar resists twist, so limit it
            Mtw = self.Mtw = VectorVariable(
                wing.N - 1, "Mtw", "N*m", "local moment due to twisting"
            )
            phi = self.phi = VectorVariable(wing.N - 1, "phi", "-", "twist angle")
            qne = self.qne = state.qne
            G, J, dx = spar.shearMaterial.G, spar.J, spar.dx
            cave = wing.planform.cave
            constraints += [
                Mtw >= wing.planform.CM * cave**2 * qne * dx * self.Nsafety,
                phi[0] >= Mtw[0] / G / J[0] * dx[0],
                phi[1:] >= phi[:-1] + Mtw[1:] / G / J[1:] * dx[1:],
                self.twmax >= phi[-1],
            ]
        return constraints
