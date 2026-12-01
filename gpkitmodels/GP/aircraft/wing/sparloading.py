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
    Nsafety = Var("-", "factor of safety", value=1.5)
    kappa = Var("-", "max tip deflection ratio", value=0.2)
    n = Var("-", "load factor")
    twmax = Var("-", "max tip twist", value=15.0 * pi / 180)

    def lift(self):
        "Lift along the span, in proportion to the local chord"
        return [self.q >= self.n * self.W / self.b * self.cbar]

    def relief(self, point_weights):
        "Weights hanging from the spar, pulled down by this case's load factor"
        if point_weights is None:
            return None
        with SignomialsEnabled():
            return {i: -self.n * W for i, W in point_weights.items()}

    def setup(self, wing, qne, W, point_weights=None):
        # point_weights maps a station to a weight hanging from the spar there,
        # such as a pod; this case's load factor turns it into relief.
        # qne, the never-exceed dynamic pressure, sets the pitching moment that
        # twists the spar.
        # W is the weight the wing's lift carries in this case; the caller picks it,
        # since a case may fly heavier or lighter than another.
        self.wing = wing
        self.W = W
        spar = wing.spar
        b = self.b = wing.planform.b
        self.cbar = wing.planform.cbar

        constraints = [
            *super().setup(spar, point_loads=self.relief(point_weights)),
            *self.lift(),
            self.n == self.Nsafety * self.Nmax,
            spar.material.sigma >= self.M[:-1] / spar.Sy,
            self.w[-1] / (b / 2) <= self.kappa,
        ]

        if hasattr(spar, "J"):  # the spar resists twist, so limit it
            # Like shear and slope: torque builds up from the tip, each segment
            # adding its own pitching moment, and twist builds up from the root.
            N = wing.N
            T = self.T = VectorVariable(
                N, "T", "N*m", "torque just outboard", value={-1: 0}
            )
            phi = self.phi = VectorVariable(N, "phi", "-", "twist angle", value={0: 0})
            self.qne = qne
            G, J, dx = spar.shearMaterial.G, spar.J, spar.dx
            pitching = wing.planform.CM * wing.planform.cave**2 * qne * dx
            constraints += [
                T[:-1] >= T[1:] + pitching * self.Nsafety,
                phi[1:] >= phi[:-1] + 0.5 * dx * (T[:-1] + T[1:]) / (G * J),
                self.twmax >= phi[-1],
            ]
        return constraints
