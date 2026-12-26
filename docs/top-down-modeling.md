# Building a model top-down

A method for building an engineering model from simple to detailed. The gas vs solar aircraft
levels in [`gpkitmodels/gassolar/`](../gpkitmodels/gassolar/) are the worked case.

## The method

- Start with a model simple enough to check by hand.
- Every level is a complete problem that solves. When there are alternatives to compare, each
  level solves every one it can describe. A point mass has no wing area to hold solar cells, so
  only the gas aircraft has that level.
- Each step adds one physical effect: swap a component through a model param, override one
  relation, or add one.
- Say how each step moved the answer and why. A move nobody can explain is the finding.
- Keep every level. Simpler levels show which effect drives which part of the answer.
- Components live in their own files, shared across levels, so unchanged parts line up when
  levels are compared.

## Lessons

- Trust the solver; check the model: is it well posed, and does the answer make sense?
- A variable with nothing pushing on it (an unbounded GP) means the quantity sizes nothing yet.
  Either restate the physics through it, or leave it out until the level that gives it a cost.
- Read every constraint's sensitivity. A slack one says what isn't limiting at this level, and a
  binding one names what the next level should refine. Sensitivities only rank what is modeled,
  so also walk the mass and energy budgets for items missing entirely (propulsion, in the worked
  case).
- The simplest level is a different model, not the detailed one with parts left out (a point
  mass has no wing to leave unmodeled). Split the root where the architecture changes, not at
  every effect; levels only choose implementations and never depend on each other.
- A component owns what it is (a tank's capacity); a performance model owns what changes in
  operation (fuel burned); the parent couples them by path (`fuel_fits`). A coupling lands in the
  lowest model that sees both sides.
- A design quantity with no model yet gets a default (`AR = 20`) beside its description; the
  level that models it frees it with `override AR [-]`.
- Set a value to zero only when zero is the physical answer and it drops one term from a sum: the
  shear at a beam's free tip, the density of a hollow wing's fill, the climb rate in level flight.
  A zero that leaves a whole constraint with nothing to say is a mistake: a spar with no load has
  no size, and a battery can't fit in no volume. Zero never means "not modeled yet"; use a best
  guess.
- If a quantity can be zero, name it with `=` (`W_fill [lbf] = rho_fill*g*V`), not as a free
  variable with a constraint. A free variable is always positive, so it can't reach zero; an
  expression drops out of the sums that read it.
- A component is its geometry and parts; how it behaves in a condition is a model param of it
  (`Airfoil` with `param Aero`). Where peers swap, an interface names the role (`TailAero`) and
  each peer implements it, named for what it assumes (`FixedTailDragArea`). A model that refines
  another extends it.
- Load cases are conditions, not component properties: the component owns its sizing result
  (spar cap area), and each case bounds it.
- When a level splits one number into physics (a structure fraction into wing mass plus the rest),
  say how the new values were chosen, or the change between levels mixes physics with re-tuning.
- Sweep the main environment input early. Check what freedoms the optimizer uses at the
  extremes; a fixed summary value (e.g. L/D) can contradict a freedom the model still has.
