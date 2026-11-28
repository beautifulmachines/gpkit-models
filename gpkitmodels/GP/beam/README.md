# Beam

A beam clamped at its root, split into segments at $N$ stations from the root ($i = 1$) to the
tip ($i = N$). The model has two parts:

- **`Beam`**, the component: what the structure is. Any component that gives each segment's
  length $\Delta x_i$ and bending stiffness $EI_i$ can be loaded as a beam, such as a wing spar
  or a tail boom.
- **`BeamLoading`**, a load case: one way the beam is loaded and how it responds. It holds the
  distributed load $q$, the shear $V$, moment $M$, slope $\theta$ and deflection $w$ at each
  station. A beam loaded several ways, such as in a maneuver and in a gust, has one load case
  for each.

Shear and moment build up from the free tip toward the root, and slope and deflection from the
root outward, by the trapezoidal rule:

\begin{align}
    V_i &\geq V_{i+1} + \tfrac{1}{2}(q_i + q_{i+1})\,\Delta x_i + P_i \\
    M_i &\geq M_{i+1} + \tfrac{1}{2}(V_i + V_{i+1})\,\Delta x_i \\
    \theta_{i+1} &\geq \theta_i + \tfrac{1}{2}\frac{M_i + M_{i+1}}{EI_i}\,\Delta x_i \\
    w_{i+1} &\geq w_i + \tfrac{1}{2}(\theta_i + \theta_{i+1})\,\Delta x_i
\end{align}

with $\theta_1 = w_1 = 0$ at the clamped root, and $V_N = M_N = 0$ at the free tip unless a load
acts there. $P_i$ are optional point loads. A negative one, such as a weight hanging under a
lifting wing, relieves the beam and makes the shear constraint signomial.
