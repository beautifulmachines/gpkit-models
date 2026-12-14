"Takeoff weight vs wind speed for gas and solar, at each level of detail."

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from gpkit.exceptions import Infeasible
from gpkit.gpm import load

HERE = Path(__file__).parent
COLORS = {"Gas": "#f47230", "Solar": "#257de0"}
DASH_DOT_DOT = (0, (5, 1.5, 1, 1.5, 1, 1.5))  # on, off lengths in line widths
LONG_DASH_DOT = (0, (9, 2, 2, 2))
LEVELS = {
    "1_point_mass": ("Level 1, point mass", ":"),
    "2_components": ("Level 2, components", "--"),
    "3_structure": ("Level 3, wing structure", "-."),
    "4_propulsion": ("Level 4, propulsion", DASH_DOT_DOT),
    "5_tail": ("Level 5, tail", LONG_DASH_DOT),
    "6_sun": ("Level 6, sun", "-"),
}
YMAX = 130
winds = np.linspace(8, 52, 45)

fig, ax = plt.subplots(figsize=(7.5, 4.8))
for level, (label, style) in LEVELS.items():
    for name in ("Gas", "Solar"):
        weights = []
        for vw in winds:
            m = load(HERE / f"{level}.gpm", problem=name)
            m.substitutions[m.get_var("state.V_wind")] = vw  # knots
            try:
                weights.append(m.solve(verbosity=0).cost.to("lbf").magnitude)
            except Infeasible:
                weights.append(np.nan)
        weights = np.array(weights)
        ax.plot(
            winds,
            weights,
            color=COLORS[name],
            lw=2,
            ls=style,
            label=f"{name}, {label.lower()}",
        )
        print(level, name, "feasible up to", winds[~np.isnan(weights)][-1], "knots")

ax.set_xlabel("Wind speed to hold station against [knots]")
ax.set_ylabel("Takeoff weight [lb]")
ax.set_title("Lightest aircraft carrying 10 lb, by level of detail", loc="left")
ax.set_ylim(0, YMAX)
ax.grid(color="#e5e5e5", lw=0.8)
ax.legend(frameon=False, loc="upper left")
for side in ("top", "right"):
    ax.spines[side].set_visible(False)
fig.tight_layout()
out = HERE / "wind.png"
fig.savefig(out, dpi=150)
print(out)
