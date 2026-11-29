# Beam

A beam clamped at its root, split into segments at stations numbered from $0$ at the root to
$N-1$ at the tip. The model has two parts:

- **The component**, what the structure is. Any component that gives its number of stations
  $N$, and each segment's length $\Delta x_i$ and bending stiffness $EI_i$, can be loaded as a
  beam. The wing spars and the tail boom provide these from their own geometry and material;
  `Beam` is a minimal component of uniform segments, for a beam on its own.
- **`BeamLoading`**, a load case: one way the beam is loaded and how it responds. It holds the
  distributed load $q$, and the shear $V$, moment $M$, slope $\theta$ and deflection $w$ at
  each station. A beam loaded several ways, such as in a maneuver and in a gust, has one load
  case for each.

$V_i$ is the shear just outboard of station $i$. A point load $P_i$, concentrated at station
$i$, enters the segment inboard of it. Shear and moment build up from the free tip toward the
root, and slope and deflection from the root outward, by the trapezoidal rule:

\begin{align}
    V_i &\geq V_{i+1} + P_{i+1} + \tfrac{1}{2}(q_i + q_{i+1})\,\Delta x_i \\
    M_i &\geq M_{i+1} + \tfrac{1}{2}(V_i + V_{i+1} + P_{i+1})\,\Delta x_i \\
    \theta_{i+1} &\geq \theta_i + \tfrac{1}{2}\frac{M_i + M_{i+1}}{EI_i}\,\Delta x_i \\
    w_{i+1} &\geq w_i + \tfrac{1}{2}(\theta_i + \theta_{i+1})\,\Delta x_i
\end{align}

with $\theta_0 = w_0 = 0$ at the clamped root, and $V_{N-1} = M_{N-1} = 0$ past the free tip.
A load at the tip is the point load $P_{N-1}$. Within a segment the shear is linear when the
distributed load is uniform, so the moments at the stations are then exact. A negative point
load, such as a weight hanging under a lifting wing, relieves the beam and makes the model
signomial.
