"""Takeoff weight vs design latitude for gas and solar, on the December solstice.

At each latitude, the station has that latitude's sun and the worst wind from the equator up to
it, fit for the station's band: the troposphere for gas, the stratosphere for solar.
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from fit_wind import fit
from gpkit.exceptions import Infeasible
from gpkit.gpm import load

HERE = Path(__file__).parent
LIB = "gpkitmodels/gassolar/"  # how load names one of its files
COLORS = {"Gas": "#f47230", "Solar": "#257de0"}
BANDS = {"Gas": "troposphere", "Solar": "stratosphere"}
# Each level's model, by architecture, and its line style.
LEVELS = {
    "Point mass": ({"Gas": "GasPointMass"}, ":"),
    "Full detail": ({"Gas": f"{LIB}design::Gas", "Solar": f"{LIB}design::Solar"}, "-"),
}
YMAX = 250
latitudes = np.arange(0, 41, 2)


def station(name, lat):
    "Settings for the station at a latitude, with a wind fit that covers it."
    c_1, p_1, c_2, p_2, rho, _, _ = fit(BANDS[name], lat)
    return {
        "mission.latitude": f"{lat} [deg]",
        # Never zero, since the station divides by it.
        "mission.station.latitude_max": f"{max(lat, 1)} [deg]",
        "mission.station.c_1": str(c_1),
        "mission.station.p_1": str(p_1),
        "mission.station.c_2": str(c_2),
        "mission.station.p_2": str(p_2),
        "mission.station.rho_min": f"{rho.min()} [kg/m^3]",
        "mission.station.rho_max": f"{rho.max()} [kg/m^3]",
    }


fig, ax = plt.subplots(figsize=(7.5, 4.8))
for label, (models, style) in LEVELS.items():
    for name, model in models.items():
        weights = []
        for lat in latitudes:
            m = load(HERE / "levels.gpm", model, settings=station(name, lat))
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
