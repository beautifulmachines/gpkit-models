"Takeoff weight vs design latitude for gas and solar, with the December solstice sun."

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from gpkit.exceptions import Infeasible
from gpkit.gpm import load
from sun import sun

HERE = Path(__file__).parent
COLORS = {"Gas": "#f47230", "Solar": "#257de0"}
# Each level's model, by architecture, and its line style.
LEVELS = {
    "Point mass": ("{}PointMass", ":"),
    "Full detail": ("aircraft.{}", "-"),
}
YMAX = 130
latitudes = np.arange(0, 51, 2)

fig, ax = plt.subplots(figsize=(7.5, 4.8))
for label, (model, style) in LEVELS.items():
    for name in ("Gas", "Solar"):
        weights = []
        for lat in latitudes:
            m = load(HERE / "levels.gpm", model.format(name))
            e_sun, t_night, k = sun(lat)
            # In kW*hr/m^2, hr and W/(m^2*hr).
            m.substitutions[m.get_var("loiter.station.E_sun")] = e_sun / 1000
            m.substitutions[m.get_var("loiter.station.t_night")] = t_night
            m.substitutions[m.get_var("loiter.station.k")] = k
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
        print(label, name, "feasible up to", latitudes[~np.isnan(weights)][-1], "deg N")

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
