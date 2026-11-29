"a beam, and the load cases that bend it"

from contextlib import nullcontext

from gpkit import Model, NomialArray, SignomialsEnabled, Variable, Vectorize


class Beam(Model):
    """
    A straight beam of uniform segments: its length and the bending stiffness of
    each segment. A component that is a beam, such as a spar, subclasses Beam and
    sets its own number of stations N, and each segment's length dx and bending
    stiffness EI, in its setup().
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
    spread along its span and any concentrated at its stations, and the shear,
    moment, slope and deflection that result. Shear and moment build up from the
    free tip toward the root; slope and deflection build up from the root outward.
    """

    def setup(self, beam, point_loads=None):
        # point_loads maps a station to a force concentrated there, indexed like
        # the stations (so -1 is the tip). A negative one, a weight that relieves
        # the beam, makes the model signomial.
        N, dx, EI = beam.N, beam.dx, beam.EI
        with Vectorize(N):
            q = self.q = Variable("q", "N/m", "distributed load")
            V = self.V = Variable("V", "N", "shear just outboard", value={-1: 0})
            M = self.M = Variable("M", "N*m", "moment", value={-1: 0})
            theta = self.theta = Variable("theta", "-", "slope", value={0: 0})
            w = self.w = Variable("w", "m", "deflection", value={0: 0})

        P = [0] * N
        for i, load in (point_loads or {}).items():
            P[range(N)[i]] += load  # a station off the beam raises IndexError
        with SignomialsEnabled() if point_loads else nullcontext():
            inboard = V[1:] + NomialArray(P[1:])  # shear just inboard of each station
            return [
                V[:-1] >= inboard + 0.5 * dx * (q[:-1] + q[1:]),
                M[:-1] >= M[1:] + 0.5 * dx * (V[:-1] + inboard),
                theta[1:] >= theta[:-1] + 0.5 * dx * (M[1:] + M[:-1]) / EI,
                w[1:] >= w[:-1] + 0.5 * dx * (theta[1:] + theta[:-1]),
            ]
