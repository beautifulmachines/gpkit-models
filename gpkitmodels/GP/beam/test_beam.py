"tests for the beam component and its load cases"

import gpkit.examples.beam
import pytest
from gpkit import Model, SignomialsEnabled, Variable

from gpkitmodels.GP.beam.beam import Beam, BeamLoading


def solved(beam, *cases, constraints=(), subs=None, sp=False):
    "Solve for the first case's tip deflection; return the solution"
    m = Model(cases[0].w[-1], [beam, *cases, *constraints], subs or {})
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
    "A cantilever carrying only a force at its tip"
    beam = Beam(N)
    load = BeamLoading(beam, tip_loaded=True)
    F = Variable("F", "N", value=100)
    subs = {beam.L: 2, beam.EI: 1e3, load.q: 0}
    return load, solved(beam, load, constraints=[load.V[-1] >= F], subs=subs)


def test_a_tip_load_is_carried_along_the_whole_beam():
    load, sol = tip_loaded(6)
    assert sol[load.V].magnitude == pytest.approx(100, rel=1e-5)


def test_tip_deflection_converges_to_the_analytic_one():
    "F L^3 / (3 EI) = 100 * 8 / 3000 m"
    exact = 100 * 2**3 / (3 * 1e3)
    errors = [
        abs(sol[ld.w[-1]].magnitude - exact) for ld, sol in map(tip_loaded, (6, 21))
    ]
    assert errors[1] < errors[0] / 4
    assert errors[1] < 0.01 * exact


def test_boundary_values_are_exactly_zero():
    "Fixed on the elements themselves, with no floor constants or constraints"
    load = BeamLoading(Beam(4))
    zero = [load.V[-1], load.M[-1], load.theta[0], load.w[0]]
    assert [load.substitutions[e] for e in zero] == [0, 0, 0, 0]
    assert {vk.name for vk in load.own_varkeys} == {"q", "V", "M", "theta", "w"}


def test_a_loaded_tip_frees_the_tip_shear():
    load = BeamLoading(Beam(4), tip_loaded=True)
    assert load.V[-1].key not in load.substitutions
    assert load.M[-1].key in load.substitutions


def relieved(W, sp=False):
    "A uniformly loaded beam with a weight hanging at station 2"
    N, i = 5, 2
    beam = Beam(N)
    with SignomialsEnabled():
        point_loads = [-W if j == i else 0 for j in range(N - 1)]
    load = BeamLoading(beam, point_loads=point_loads)
    subs = {beam.L: 4, beam.EI: 1e4, load.q: 100}
    limit = [W <= 50 * gpkit.units("N")]
    return load, solved(beam, load, constraints=limit, subs=subs, sp=sp)


def test_a_relieving_point_load_drops_the_shear_where_it_acts():
    "With the weight fixed, the relief is a constant and the model is a GP"
    load, sol = relieved(Variable("W_{pod}", "N", value=50))
    V = sol[load.V].magnitude
    assert V[2] - V[3] == pytest.approx(100 * 1.0 - 50, rel=1e-4)  # q*dx - W
    assert V[1] - V[2] == pytest.approx(100 * 1.0, rel=1e-4)


def test_a_free_relieving_weight_makes_it_signomial():
    "Relief from a weight the design chooses: a signomial, at the same optimum"
    _, fixed = relieved(Variable("W_{pod}", "N", value=50))
    _, free = relieved(Variable("W_{pod}", "N"), sp=True)
    assert free.cost.magnitude == pytest.approx(fixed.cost.magnitude, rel=1e-4)
