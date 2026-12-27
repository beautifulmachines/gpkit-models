"""Takeoff weight vs wind speed for gas and solar, at each level of detail.

Each flies a station whose wind is given: gas at 15,000 ft, solar at a density of 0.2 kg/m^3,
about 48,000 ft, where it flies at 11 deg N.
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from gpkit.exceptions import Infeasible
from gpkit.gpm import load

HERE = Path(__file__).parent
LIB = "gpkitmodels/gassolar/"  # how load names one of its files
COLORS = {"Gas": "#f47230", "Solar": "#257de0"}
AIR = {
    "Gas": {},
    "Solar": {
        "station.rho": "0.2 [kg/m^3]",
        "station.mu": "1.42e-5 [kg/(m*s)]",
    },
}
# Each level's model, by architecture, and its line style.
LEVELS = {
    "Point mass": ({"Gas": "GasPointMass"}, ":"),
    "Airframe": ({"Gas": "GasAirframe", "Solar": "SolarAirframe"}, "--"),
    "Full detail": ({"Gas": f"{LIB}design::Gas", "Solar": f"{LIB}design::Solar"}, "-"),
}
YMAX = 130
winds = np.linspace(8, 52, 45)

fig, ax = plt.subplots(figsize=(7.5, 4.8))
for label, (models, style) in LEVELS.items():
    for name, model in models.items():
        weights = []
        for vw in winds:
            settings = {
                "Station": f"{LIB}station::StationConditions",
                "station.V_wind": f"{vw} [knot]",
                **AIR[name],
            }
            m = load(HERE / "levels.gpm", model, settings=settings)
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
        print(label, name, "feasible up to", winds[~np.isnan(weights)][-1], "knots")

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
