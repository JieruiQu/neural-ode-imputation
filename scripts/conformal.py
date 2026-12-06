"""Split conformal intervals around the predictions of each method.

For each kind of missing data and each method, q is the conformal quantile of
the absolute errors on the calibration participants, and the interval is the
prediction plus or minus q. If calibration and test errors are exchangeable,
the interval contains the true value with probability at least LEVEL
(Vovk et al. 2005; Lei et al. 2018).

Writes INTERVALS_CSV: mechanism, method, subset, n, coverage, width.
coverage is the share of test readings inside their interval; width is 2q.
"""

import argparse

import numpy as np
import pandas as pd

from evaluate import by_subset


def conformal_quantile(errors, level):
    n = len(errors)
    return np.quantile(errors, min(1.0, np.ceil((n + 1) * level) / n), method="higher")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("participants_csv")
    parser.add_argument("intervals_csv")
    parser.add_argument("predictions_csv", nargs="+")
    parser.add_argument("--level", type=float, required=True)
    parser.add_argument("--gap-bins", type=int, nargs="+", required=True)
    args = parser.parse_args()

    participants = pd.read_csv(args.participants_csv)
    predictions = pd.concat(pd.read_csv(path) for path in args.predictions_csv).merge(participants, on="subject")
    predictions["error"] = (predictions["predicted"] - predictions["glucose"]).abs()

    # q from the calibration participants, for each mechanism and method
    calibration = predictions[predictions["split"] == "calibration"]
    q = (
        calibration.groupby(["mechanism", "method"])["error"]
        .apply(lambda errors: conformal_quantile(errors.to_numpy(), args.level))
        .rename("q")
    )

    # Coverage and width on the test participants
    test = predictions[predictions["split"] == "test"].join(q, on=["mechanism", "method"])
    test["covered"] = test["error"] <= test["q"]
    intervals = (
        by_subset(test, args.gap_bins)
        .groupby(["mechanism", "method", "subset"], sort=False)
        .agg(n=("covered", "size"), coverage=("covered", "mean"), q=("q", "first"))
        .reset_index()
    )
    intervals["width"] = 2 * intervals.pop("q")
    intervals.round({"coverage": 3, "width": 2}).to_csv(args.intervals_csv, index=False)


if __name__ == "__main__":
    main()
