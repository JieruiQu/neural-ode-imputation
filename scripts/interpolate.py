"""Fill the hidden CGM readings by interpolation (linear, PCHIP, cubic spline).

Writes PREDICTIONS_CSV with one row per hidden reading, mechanism and method:
subject, minute, mechanism, method, glucose, predicted, gap_min.
gap_min is the time between the observed readings on either side of the gap.
"""

import argparse

import numpy as np
import pandas as pd
from scipy.interpolate import CubicSpline, PchipInterpolator


def interpolate(method, t, y, t_new):
    if method == "linear":
        return np.interp(t_new, t, y)
    if method == "pchip":
        return PchipInterpolator(t, y)(t_new)
    if method == "cubic_spline":
        return CubicSpline(t, y, bc_type="natural")(t_new)
    raise ValueError(f"unknown method {method}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cgm_csv")
    parser.add_argument("masks_csv")
    parser.add_argument("predictions_csv")
    parser.add_argument("--methods", nargs="+", required=True)
    parser.add_argument("--sensor-range", type=float, nargs=2, required=True)
    args = parser.parse_args()

    data = pd.read_csv(args.cgm_csv).merge(pd.read_csv(args.masks_csv), on=["subject", "minute"])

    # Fill each episode from its observed readings only
    tables = []
    for (subject, episode), df in data.groupby(["subject", "episode"]):
        t = df["minute"].to_numpy(dtype=float)
        y = df["glucose"].to_numpy(dtype=float)
        for mechanism in ["MCAR", "Block"]:
            hidden = df[mechanism].to_numpy()
            if not hidden.any():
                continue
            t_obs, y_obs, t_new = t[~hidden], y[~hidden], t[hidden]
            right = np.searchsorted(t_obs, t_new)
            gap = t_obs[right] - t_obs[right - 1]
            for method in args.methods:
                predicted = np.clip(interpolate(method, t_obs, y_obs, t_new), *args.sensor_range)
                tables.append(pd.DataFrame({
                    "subject": subject,
                    "minute": t_new.astype(int),
                    "mechanism": mechanism,
                    "method": method,
                    "glucose": y[hidden],
                    "predicted": predicted.round(2),
                    "gap_min": gap.astype(int),
                }))

    pd.concat(tables).to_csv(args.predictions_csv, index=False)


if __name__ == "__main__":
    main()
