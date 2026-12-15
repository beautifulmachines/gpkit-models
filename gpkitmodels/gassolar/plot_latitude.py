"Takeoff weight vs design latitude for gas and solar, with the December solstice sun."

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from gpkit.exceptions import Infeasible
from gpkit.gpm import load
from sun import sun

HERE = Path(__file__).parent
COLORS = {"Gas": "#f47230", "Solar": "#257de0"}
LEVELS = {
    "1_point_mass": ("Level 1, point mass", ":"),
    "6_sun": ("Level 6, sun", "-"),
}
YMAX = 130
latitudes = np.arange(0, 51, 2)

fig, ax = plt.subplots(figsize=(7.5, 4.8))
for level, (label, style) in LEVELS.items():
    for name in ("Gas", "Solar"):
        weights = []
        for lat in latitudes:
            m = load(HERE / f"{level}.gpm", problem=name)
            e_sun, t_night, k = sun(lat)
            m.substitutions[m.get_var("state.E_sun")] = e_sun / 1000  # kW*hr/m^2
            m.substitutions[m.get_var("state.t_night")] = t_night  # hr
            m.substitutions[m.get_var("state.k")] = k  # W/(m^2*hr)
            try:
                weights.append(m.solve(verbosity=0).cost.to("lbf").magnitude)
            except Infeasible:
                weights.append(np.nan)
        weights = np.array(weights)
        ax.plot(
            latitudes,
            weights,
            color=COLORS[name],
            lw=2,
            ls=style,
            label=f"{name}, {label.lower()}",
        )
        print(level, name, "feasible up to", latitudes[~np.isnan(weights)][-1], "deg N")

ax.set_xlabel("Design latitude, on the December solstice [deg N]")
ax.set_ylabel("Takeoff weight [lb]")
ax.set_title("Lightest aircraft carrying 10 lb, by latitude", loc="left")
ax.set_ylim(0, YMAX)
ax.grid(color="#e5e5e5", lw=0.8)
ax.legend(frameon=False, loc="upper left")
for side in ("top", "right"):
    ax.spines[side].set_visible(False)
fig.tight_layout()
out = HERE / "latitude.png"
fig.savefig(out, dpi=150)
print(out)
