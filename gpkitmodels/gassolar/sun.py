"""The sun at a latitude and day, as a station's three sun values.

Sunlight on a horizontal surface at the top of the atmosphere, in closed form:
- E_sun, the day's energy per area;
- t_night, the hours with the sun below the horizon;
- k, how fast sunlight rises after sunrise and falls before sunset.

Run it to print them: python sun.py LATITUDE [DAY], day of the year from 1 (355 is the December
solstice).
"""

import sys

import numpy as np

SOLAR_CONSTANT = 1361  # W/m^2, at the mean distance from the sun


def sun(latitude, day=355):
    "E_sun [W*hr/m^2], t_night [hr] and k [W/m^2/hr] at a latitude in degrees and a day."
    beta = 2 * np.pi * (day - 1) / 365
    # The sun's declination, by Spencer's series.
    decl = (
        0.006918
        - 0.399912 * np.cos(beta)
        + 0.070257 * np.sin(beta)
        - 0.006758 * np.cos(2 * beta)
        + 0.000907 * np.sin(2 * beta)
        - 0.002697 * np.cos(3 * beta)
        + 0.00148 * np.sin(3 * beta)
    )
    lat = np.deg2rad(latitude)
    # Sunlight at noon-relative hour angle w is P0*(a + b*cos(w)).
    p0 = SOLAR_CONSTANT / (1 + 0.017 * np.sin(2 * np.pi * (day - 93) / 365)) ** 2
    a, b = np.sin(lat) * np.sin(decl), np.cos(lat) * np.cos(decl)
    w_rise = np.arccos(-a / b)  # hour angle of sunrise
    rad_per_hr = 2 * np.pi / 24
    e_sun = 2 * p0 * (a * w_rise + b * np.sin(w_rise)) / rad_per_hr
    t_night = 24 - 2 * w_rise / rad_per_hr
    k = p0 * b * np.sin(w_rise) * rad_per_hr
    return e_sun, t_night, k


if __name__ == "__main__":
    LAT = float(sys.argv[1])
    DAY = int(sys.argv[2]) if len(sys.argv) > 2 else 355
    E_SUN, T_NIGHT, K = sun(LAT, DAY)
    print(f"E_sun = {E_SUN / 1000:.3g} [kW*hr/m^2]")
    print(f"t_night = {T_NIGHT:.4g} [hr]")
    print(f"k = {K:.3g} [W/(m^2*hr)]")
