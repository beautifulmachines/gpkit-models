"tests for the beam component and its load cases"

import gpkit.examples.beam
import pytest
from gpkit import Model, SignomialsEnabled, Variable
from gpkit.constraints.set import fixed_values

from gpkitmodels.GP.beam.beam import Beam, BeamLoading


def solved(beam, case, constraints=(), subs=None, sp=False):
    "Solve for the case's tip deflection; return the solution"
    m = Model(case.w[-1], [beam, case, *constraints], subs or {})
    return m.localsolve(verbosity=0) if sp else m.solve(verbosity=0)


def test_matches_the_gpkit_beam_example():
    "The same discretization, so the same deflections"
    expected = gpkit.examples.beam.Beam.default().solve(verbosity=0)["w"]
    beam = Beam(4)
    load = BeamLoading(beam)
    sol = solved(beam, load, subs={beam.L: 5, beam.EI: 1e4, load.q: 100})
    assert sol[load.w].magnitude == pytest.approx(expected.magnitude, rel=1e-4)


class TwoCases(Model):
    "One beam, as a parent model holds it, loaded two ways"

    def setup(self):
        self.beam = Beam(4)
        self.light, self.heavy = BeamLoading(self.beam), BeamLoading(self.beam)
        self.cost = self.light.w[-1] * self.heavy.w[-1]
        return [self.beam, self.light, self.heavy]


def test_two_load_cases_share_one_beam():
    "The beam is linear, so twice the load deflects it twice as far"
    m = TwoCases()
    m.substitutions.update(
        {m.beam.L: 5, m.beam.EI: 1e4, m.light.q: 100, m.heavy.q: 200}
    )
    sol = m.solve(verbosity=0)
    tip = [sol[case.w[-1]].magnitude for case in (m.light, m.heavy)]
    assert tip[1] == pytest.approx(2 * tip[0], rel=1e-4)


def tip_loaded(N):
    "A cantilever 2 m long, EI = 1e3 N m^2, carrying 100 N at its tip only"
    beam = Beam(N)
    load = BeamLoading(beam, point_loads={-1: Variable("F", "N", value=100)})
    return load, solved(beam, load, subs={beam.L: 2, beam.EI: 1e3, load.q: 0})


def test_a_tip_load_is_carried_along_the_whole_beam():
    "V is the shear just outboard of each station, so 0 past the tip"
    load, sol = tip_loaded(6)
    V = sol[load.V].magnitude
    assert V[:-1] == pytest.approx(100, rel=1e-5)
    assert V[-1] == 0


def test_the_tip_slope_is_the_analytic_one():
    "F L^2 / 2EI: the moment is linear, so integrating it is exact at the stations"
    load, sol = tip_loaded(6)
    assert sol[load.theta[-1]].magnitude == pytest.approx(100 * 2**2 / (2 * 1e3))


def test_the_tip_deflection_converges_to_the_analytic_one():
    "F L^3 / 3EI: the slope is quadratic, so the trapezoidal rule converges to it"
    exact = 100 * 2**3 / (3 * 1e3)
    errors = [
        abs(sol[load.w[-1]].magnitude - exact) for load, sol in map(tip_loaded, (6, 21))
    ]
    assert errors[1] < errors[0] / 4
    assert errors[1] < 0.01 * exact


def test_boundary_values_are_exactly_zero():
    "Fixed on the elements themselves, with no floor constants or constraints"
    load = BeamLoading(Beam(4))
    zero = [load.V[-1], load.M[-1], load.theta[0], load.w[0]]
    assert [fixed_values(load)[e] for e in zero] == [0, 0, 0, 0]
    assert {vk.name for vk in load.own_varkeys} == {"q", "V", "M", "theta", "w"}


def relief(W):
    "A weight W hanging from the beam, as a point load"
    with SignomialsEnabled():
        return -W


def point_loaded(at, P, constraints=(), sp=False):
    """A beam 4 m long in 1 m segments, uniformly loaded at 100 N/m, with a point
    load P at a station"""
    beam = Beam(5)
    load = BeamLoading(beam, point_loads={at: P})
    subs = {beam.L: 4, beam.EI: 1e4, load.q: 100}
    return load, solved(beam, load, constraints, subs, sp=sp)


@pytest.mark.parametrize(
    ("P", "root_moment", "sp"),
    [
        (Variable("P", "N", value=50), 100 * 4**2 / 2 + 50 * 2, False),
        (relief(Variable("W", "N", value=50)), 100 * 4**2 / 2 - 50 * 2, True),
    ],
    ids=["adds bending, a GP", "relieves, an SP"],
)
def test_a_point_load_moves_the_root_moment_by_its_moment_arm(P, root_moment, sp):
    "Shear is linear in each segment, so the moment at the stations is exact"
    load, sol = point_loaded(2, P, sp=sp)
    assert sol[load.M[0]].magnitude == pytest.approx(root_moment, rel=1e-4)


def test_a_relieving_point_load_drops_the_shear_inboard_of_it():
    load, sol = point_loaded(2, relief(Variable("W", "N", value=50)), sp=True)
    V = sol[load.V].magnitude
    assert V[1] - V[2] == pytest.approx(100 * 1.0 - 50, rel=1e-4)  # q*dx - W
    assert V[2] - V[3] == pytest.approx(100 * 1.0, rel=1e-4)


def test_a_point_load_at_the_clamped_root_changes_nothing():
    load, sol = point_loaded(0, Variable("P", "N", value=50))
    assert sol[load.M[0]].magnitude == pytest.approx(100 * 4**2 / 2, rel=1e-4)


def test_a_free_relieving_weight_finds_its_bound():
    "Relief from a weight the design chooses, up to 50 N: it takes all 50"
    W = Variable("W", "N")
    limit = [W <= 50 * gpkit.units("N")]
    load, sol = point_loaded(2, relief(W), constraints=limit, sp=True)
    assert sol[load.M[0]].magnitude == pytest.approx(100 * 4**2 / 2 - 50 * 2, rel=1e-4)


def test_a_station_off_the_beam_is_refused():
    with pytest.raises(IndexError):
        BeamLoading(Beam(4), point_loads={4: Variable("P", "N", value=1)})
