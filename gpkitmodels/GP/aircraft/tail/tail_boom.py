"tail boom model"

from gpkit import Model, Var, Variable, VectorVariable, units
from numpy import pi

from gpkitmodels import g
from gpkitmodels.GP.beam.beam import BeamLoading

from .tube_spar import TubeSpar


class TailBoomAero(Model):
    "Skin-friction drag of the tail boom at one flight condition."

    Cf = Var("-", "tail boom skin friction coefficient")
    Re = Var("-", "tail boom reynolds number")

    def setup(self, static, state):
        self.state = state

        l = self.l = static.l
        rho = self.rho = state.rho
        V = self.V = state.V
        mu = self.mu = state.mu

        return [
            self.Re == V * rho * l / mu,
            self.Cf >= 0.455 / self.Re**0.3,
        ]


class TailBoomBending(BeamLoading):
    """
    A load case for the tail boom: the tail's maximum force, at the end of the boom,
    bends it, limited by stress and tip deflection.
    """

    kappa = Var("-", "max tail boom deflection", value=0.1)
    Nsafety = Var("-", "safety load factor", value=1.0)

    def setup(self, tailboom, htail, state):
        self.state = state
        self.htail = htail
        self.tailboom = tailboom

        constraints = [
            *BeamLoading.setup(self, tailboom, tip_loaded=True),
            self.V[-1] >= state.qne * htail.planform.S,  # the tail force
            tailboom.material.sigma >= self.M[:-1] / tailboom.Sy,
            self.w[-1] / tailboom.l * htail.planform.CLmax * self.Nsafety <= self.kappa,
        ]
        if hasattr(tailboom, "J"):
            constraints.append(tailboom.J >= 1e-10 * units("m^4"))

        return constraints, {self.q: 0}  # the boom carries no load along its length


class TailBoom(TubeSpar):
    "The carbon tube that carries the tails behind the wing."

    l = Var("ft", "tail boom length")
    S = Var("ft^2", "tail boom surface area")
    b = Var("ft", "twice tail boom length")
    tau = Var("-", "thickness to width ratio", value=1.0)
    rhoA = Var("kg/m^2", "total aerial density", value=0.15)

    flight_model = TailBoomAero
    tailLoad = TailBoomBending
    secondaryWeight = None
    spar_model = TubeSpar  # override in subclasses to swap spar type

    def setup(self, N=5):
        self.N = N
        # deta and cave must exist before spar_model.setup() accesses surface.deta/cave
        self.deta = Variable(
            "deta", "-", "normalized segment length", value=1.0 / (N - 1)
        )
        self.cave = VectorVariable(N - 1, "cave", "in", "average segment width")
        self.spar = type(self).spar_model.setup(self, N, self)

        if self.secondaryWeight:
            self.weight.right += self.rhoA * g * self.S

        d0 = self.d0 = self.d[0]

        return self.spar, [self.S == self.l * pi * d0, self.b == 2 * self.l]
