"""The wind a station holds against, fit to density within one band of the atmosphere.

At each pressure level, the wind is the worst December 90th-percentile wind of any latitude from
the equator up to the design latitude, from wind_december.csv (beautifulmachines/gassolar's
environment data). A band is a convex bucket in log-log: the troposphere below the jet stream,
or the stratosphere from the jet stream's peak up. The fit is a two-term posynomial,

    V_wind/(10 [m/s]) >= c_1*(rho/rho_sl)^p_1 + c_2*(rho/rho_sl)^p_2,

by least squares on log wind, with each exponent within 4 of zero: the data has a pressure level
every few thousand feet, too coarse to support a steeper wall. Where one term fits about as well,
c_2 is zero. Run it to print a station's fit:
python fit_wind.py troposphere|stratosphere LATITUDE
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import least_squares

DATA = Path(__file__).parent / "wind_december.csv"
RHO_SL = 1.225  # kg/m^3
V_REF = 10.0  # m/s
# The pressure levels each band spans, in mb. The stratosphere's runs from 30 mb down to the
# jet stream's peak, wherever that is at the design latitude.
TROPOSPHERE = (400, 850)
STRATOSPHERE_TOP, JET_LEVELS = 30, (100, 400)
P_BOUND = 4  # largest exponent magnitude
ONE_TERM_RMS = 0.005  # a second term must cut rms error by this much to be kept


def density(p_mb):
    "Density [kg/m^3] at a pressure in the standard atmosphere, to 32 km."
    p = p_mb * 100.0
    r, g = 287.05, 9.80665
    if p > 22632:  # troposphere: temperature falls 6.5 K/km
        t = 288.15 * (p / 101325) ** (r * 0.0065 / g)
    elif p > 5474.9:  # tropopause to 20 km: isothermal
        t = 216.65
    else:  # 20 to 32 km: temperature rises 1 K/km
        t = 216.65 * (p / 5474.9) ** (-r * 0.001 / g)
    return p / (r * t)


def envelope(latitude):
    "Each pressure level's worst wind [m/s] from the equator up to latitude."
    df = pd.read_csv(DATA)
    df = df[df["latitude_deg"] <= latitude]
    return df.groupby("pressure_mb")["wind_90_m_per_s"].max()


def band_levels(band, wind):
    "The pressure levels in a band, in mb."
    if band == "troposphere":
        lo, hi = TROPOSPHERE
    else:
        jet = wind[(wind.index >= JET_LEVELS[0]) & (wind.index <= JET_LEVELS[1])]
        lo, hi = STRATOSPHERE_TOP, jet.idxmax()
    return wind.index[(wind.index >= lo) & (wind.index <= hi)]


def fit(band, latitude):
    "c_1, p_1, c_2, p_2, the band's densities, and the fit's rms and max relative error."
    wind = envelope(latitude)
    levels = band_levels(band, wind)
    rho = np.array([density(p) for p in levels])
    x, y = np.log(rho / RHO_SL), np.log(wind[levels].to_numpy() / V_REF)

    def residual(theta):
        lc1, p1, lc2, p2 = theta
        return np.log(np.exp(lc1 + p1 * x) + np.exp(lc2 + p2 * x)) - y

    bounds = (
        [-np.inf, -P_BOUND, -np.inf, -P_BOUND],
        [np.inf, P_BOUND, np.inf, P_BOUND],
    )
    two = min(
        (
            least_squares(residual, [0.0, p1, 0.0, p2], bounds=bounds)
            for p1 in (-3, -1)
            for p2 in (1, 3)
        ),
        key=lambda r: r.cost,
    )
    p1, lc1 = np.polyfit(x, y, 1)
    one = np.array([lc1, p1, -np.inf, 0.0])
    terms = []
    for theta in (one, two.x):
        err = np.exp(residual(theta)) - 1
        terms.append((theta, np.sqrt(np.mean(err**2)), np.max(np.abs(err))))
    (theta, rms, max_err) = (
        terms[1] if terms[0][1] - terms[1][1] > ONE_TERM_RMS else terms[0]
    )
    lc1, p1, lc2, p2 = theta
    return np.exp(lc1), p1, np.exp(lc2), p2, rho, rms, max_err


if __name__ == "__main__":
    BAND, LAT = sys.argv[1], float(sys.argv[2])
    C1, P1, C2, P2, RHO, RMS, MAX = fit(BAND, LAT)
    print(f"# {BAND}, worst wind from 0 to {LAT:g} deg: rms {RMS:.1%}, max {MAX:.1%}")
    print(f"param p_1 = {P1:.3g}\nparam p_2 = {P2:.3g}")
    print(f"c_1 = {C1:.3g}\nc_2 = {C2:.3g}")
    print(f"rho from {RHO.min():.3g} to {RHO.max():.3g} [kg/m^3]")
