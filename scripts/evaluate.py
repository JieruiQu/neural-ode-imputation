"""Point error (RMSE, MAE) of each method on the test participants.

Writes ERRORS_CSV: mechanism, method, subset, n, rmse, mae.
subset is "all", a gap length bin or a participant group.
"""

import argparse

import numpy as np
import pandas as pd


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("participants_csv")
    parser.add_argument("errors_csv")
    parser.add_argument("predictions_csv", nargs="+")
    parser.add_argument("--gap-bins", type=int, nargs="+", required=True)
    args = parser.parse_args()

    participants = pd.read_csv(args.participants_csv)
    predictions = pd.concat(pd.read_csv(path) for path in args.predictions_csv)
    test = predictions.merge(participants[participants["split"] == "test"], on="subject")

    # Gap length bins, e.g. "gap <= 30 min", "gap 30-75 min", "gap > 150 min"
    edges = args.gap_bins
    labels = [f"gap <= {edges[0]} min"]
    labels += [f"gap {a}-{b} min" for a, b in zip(edges, edges[1:])]
    labels += [f"gap > {edges[-1]} min"]
    test["gap_bin"] = pd.cut(test["gap_min"], [0, *edges, np.inf], labels=labels).astype(str)

    # Errors over all test readings, by gap length (shortest first) and by group
    subsets = pd.concat([
        test.assign(subset="all"),
        test.sort_values("gap_min").assign(subset=lambda df: df["gap_bin"]),
        test.assign(subset=test["group"]),
    ])
    subsets["squared"] = (subsets["predicted"] - subsets["glucose"]) ** 2
    subsets["absolute"] = (subsets["predicted"] - subsets["glucose"]).abs()
    errors = (
        subsets.groupby(["mechanism", "method", "subset"], sort=False)
        .agg(n=("squared", "size"), rmse=("squared", "mean"), mae=("absolute", "mean"))
        .reset_index()
    )
    errors["rmse"] = np.sqrt(errors["rmse"])
    errors.round(2).to_csv(args.errors_csv, index=False)


if __name__ == "__main__":
    main()
