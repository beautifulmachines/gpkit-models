"a beam, and the load cases that bend it"

from gpkit import Model, NomialArray, SignomialsEnabled, Variable, Vectorize


class Beam(Model):
    """
    A straight beam of uniform segments: its length and the bending stiffness of
    each segment. Any component that gives its number of stations and each
    segment's length and stiffness can be loaded as a beam.
    """

    def setup(self, N=6):
        self.N = N
        self.L = Variable("L", "m", "length")
        with Vectorize(N - 1):
            self.EI = Variable("EI", "N*m^2", "bending stiffness")
        self.dx = self.L / (N - 1)
        return []


class BeamLoading(Model):
    """
    One way a beam clamped at its root is loaded, and how it responds: the load
    along its span, and the shear, moment, slope and deflection that result.
    Shear and moment build up from the free tip toward the root; slope and
    deflection build up from the root outward.
    """

    def setup(self, beam, tip_loaded=False, point_loads=None):
        # point_loads maps a station short of the tip to a force there, negative
        # for a weight that relieves the beam, which makes the model signomial.
        N, dx, EI = beam.N, beam.dx, beam.EI
        with Vectorize(N):
            q = self.q = Variable("q", "N/m", "distributed load")
            tip_shear = None if tip_loaded else {-1: 0}
            V = self.V = Variable("V", "N", "shear", value=tip_shear)
            M = self.M = Variable("M", "N*m", "moment", value={-1: 0})
            theta = self.theta = Variable("theta", "-", "slope", value={0: 0})
            w = self.w = Variable("w", "m", "deflection", value={0: 0})

        shear = V[1:] + 0.5 * dx * (q[:-1] + q[1:])
        if point_loads is None:
            shear_integration = V[:-1] >= shear
        else:
            with SignomialsEnabled():
                P = NomialArray([point_loads.get(i, 0) for i in range(N - 1)])
                shear_integration = V[:-1] >= shear + P

        return [
            shear_integration,
            M[:-1] >= M[1:] + 0.5 * dx * (V[:-1] + V[1:]),
            theta[1:] >= theta[:-1] + 0.5 * dx * (M[1:] + M[:-1]) / EI,
            w[1:] >= w[:-1] + 0.5 * dx * (theta[1:] + theta[:-1]),
        ]
