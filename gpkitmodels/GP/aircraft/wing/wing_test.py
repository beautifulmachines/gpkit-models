"wing test"

import pytest
from gpkit import Model, Var, Vectorize

from gpkitmodels.GP.aircraft.wing.boxspar import BoxSpar
from gpkitmodels.GP.aircraft.wing.wing import Wing


class FlightState(Model):
    "Flight State"

    V = Var("m/s", "airspeed", value=50)
    rho = Var("kg/m^3", "air density", value=1.255)
    mu = Var("N*s/m**2", "air viscosity", value=1.5e-5)
    qne = Var("kg/s^2/m", "never exceed dynamic pressure")

    def setup(self):
        return [self.qne == self.V**2 * self.rho * 1.2]


def wing_test():
    "test wing models"

    W = Wing()
    W.substitutions[W.W] = 50
    W.substitutions[W.planform.tau] = 0.115
    fs = FlightState()
    perf = W.flight_model(W, fs)
    loading = [W.spar.loading(W, fs.qne)]
    loading[0].substitutions["W"] = 100
    loading.append(W.spar.gustloading(W, fs.qne, fs.V, perf.CL))
    loading[1].substitutions["W"] = 100

    m = Model(
        perf.Cd,
        [
            loading[1].Ww == W.W,
            loading[1].Ww <= 0.5 * fs.rho * fs.V**2 * perf.CL * W.planform.S,
            W,
            fs,
            perf,
            loading,
        ],
    )
    sol = m.solve(verbosity=0)
    assert sol.cost == pytest.approx(0.0072948, rel=1e-2)


def box_spar():
    "test wing models"

    class _BoxSparWing(Wing):
        spar_model = BoxSpar

    W = _BoxSparWing()
    W.substitutions[W.W] = 50
    W.substitutions[W.planform.tau] = 0.115
    fs = FlightState()
    perf = W.flight_model(W, fs)
    loading = [W.spar.loading(W, fs.qne)]
    loading[0].substitutions["W"] = 100
    loading.append(W.spar.gustloading(W, fs.qne, fs.V, perf.CL))
    loading[1].substitutions["W"] = 100

    m = Model(
        perf.Cd,
        [
            loading[1].Ww == W.W,
            loading[1].Ww <= fs.qne * perf.CL * W.planform.S,
            W,
            fs,
            perf,
            loading,
        ],
    )
    sol = m.solve(verbosity=0)
    assert sol.cost == pytest.approx(0.0073601, rel=1e-2)


def gust_envelope():
    "in level flight over two airspeeds, the faster one sets the gust case"

    W = Wing()
    W.substitutions[W.W] = 50
    W.substitutions[W.planform.tau] = 0.115
    with Vectorize(2):
        fs = FlightState()
        perf = W.flight_model(W, fs)
    gust = W.spar.gustloading(W, fs.qne, fs.V, perf.CL)
    gust.substitutions["W"] = 100

    m = Model(
        perf.Cd.prod(),
        [
            gust.Ww == W.W,
            gust.Ww == 0.5 * fs.rho * fs.V**2 * perf.CL * W.planform.S,
            W,
            fs,
            perf,
            gust,
        ],
    )
    m.substitutions[fs.V] = [50, 30]
    sol = m.solve(verbosity=0)
    ratio = (sol[gust.agust] / sol[perf.CL]).magnitude
    assert sol[gust.g][1:] == pytest.approx(ratio.max(axis=1), rel=1e-6)
    assert (ratio[:, 0] > ratio[:, 1]).all()


def wing_aero_vectorized():
    "WingAero builds inside Vectorize, one lift coefficient per flight condition"
    W = Wing()
    W.substitutions[W.planform.tau] = 0.115
    with Vectorize(5):
        fs = FlightState()
        perf = W.flight_model(W, fs)
    assert perf.CL.shape == (5,)


def test():
    "tests"
    wing_test()
    box_spar()
    gust_envelope()
    wing_aero_vectorized()


if __name__ == "__main__":
    test()
