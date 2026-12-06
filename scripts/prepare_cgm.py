"""Extract the real Dexcom readings from CGMacros and split the participants.

The participant CSV files have one row per minute. Dexcom measures every 5
minutes, and the dataset publishers filled the minutes in between by linear
interpolation. We keep only the real readings.

Writes
  CGM_CSV           one row per Dexcom reading: subject, minute, glucose, episode
  PARTICIPANTS_CSV  one row per participant: subject, hba1c, group, split
"""

import argparse
import zipfile

import numpy as np
import pandas as pd

GROUPS = ["Healthy", "Pre-diabetes", "T2D"]


def read_csv(archive, name, columns):
    # Some column names in CGMacros have trailing spaces
    with archive.open(name) as fh:
        df = pd.read_csv(fh, usecols=lambda c: c.strip() in columns)
    return df.rename(columns=str.strip)


def native_readings(minute, glucose):
    """Return the minutes and values of the real 5-minute Dexcom readings."""
    keep = np.isfinite(glucose)
    t, y = minute[keep], glucose[keep]
    is_int = np.abs(y - np.round(y)) < 1e-4

    # Anchors: whole-number values where the slope changes or next to a gap
    anchors = []
    for k in range(len(t)):
        if not is_int[k]:
            continue
        if k == 0 or k == len(t) - 1 or t[k] - t[k - 1] > 5 or t[k + 1] - t[k] > 5:
            anchors.append(k)
            continue
        slope_left = (y[k] - y[k - 1]) / (t[k] - t[k - 1])
        slope_right = (y[k + 1] - y[k]) / (t[k + 1] - t[k])
        if abs(slope_right - slope_left) > 1e-4:
            anchors.append(k)

    # Between two anchors on one straight line, the real readings are 5 minutes apart
    whole = {int(t[k]): k for k in range(len(t)) if is_int[k]}
    rows = []
    for k in anchors:
        if rows:
            gap = t[k] - t[rows[-1]]
            if gap < 5:
                continue
            if gap % 5 == 0:
                rows += [whole[m] for m in range(int(t[rows[-1]]) + 5, int(t[k]), 5) if m in whole]
        rows.append(k)
    return t[rows], np.round(y[rows]).astype(int)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw_zip")
    parser.add_argument("cgm_csv")
    parser.add_argument("participants_csv")
    parser.add_argument("--hba1c-cutoffs", type=float, nargs=2, required=True)
    parser.add_argument("--episode-break", type=int, required=True)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--n-calibration", type=int, required=True)
    parser.add_argument("--n-test", type=int, required=True)
    args = parser.parse_args()

    archive = zipfile.ZipFile(args.raw_zip)

    # Participants and their group, from HbA1c
    bio = read_csv(archive, "CGMacros/bio.csv", ["subject", "A1c PDL (Lab)"])
    participants = pd.DataFrame({
        "subject": [f"CGMacros-{s:03d}" for s in bio["subject"]],
        "hba1c": bio["A1c PDL (Lab)"],
    })
    group = np.digitize(participants["hba1c"], args.hba1c_cutoffs)
    participants["group"] = [GROUPS[g] for g in group]

    # Split each group at random into test, calibration and training participants
    rng = np.random.default_rng(args.seed)
    participants["split"] = "train"
    for name in GROUPS:
        subjects = rng.permutation(participants.index[participants["group"] == name])
        participants.loc[subjects[: args.n_test], "split"] = "test"
        participants.loc[subjects[args.n_test : args.n_test + args.n_calibration], "split"] = "calibration"

    # Real Dexcom readings of each participant; a long gap starts a new episode
    tables = []
    for subject in participants["subject"]:
        df = read_csv(archive, f"CGMacros/{subject}/{subject}.csv", ["Timestamp", "Dexcom GL"])
        time = pd.to_datetime(df["Timestamp"])
        minute = ((time - time.iloc[0]).dt.total_seconds() / 60).round().astype(int).to_numpy()
        t, y = native_readings(minute, df["Dexcom GL"].to_numpy(dtype=float))
        episode = np.concatenate([[0], np.cumsum(np.diff(t) > args.episode_break)])
        tables.append(pd.DataFrame({"subject": subject, "minute": t, "glucose": y, "episode": episode}))

    pd.concat(tables).to_csv(args.cgm_csv, index=False)
    participants.to_csv(args.participants_csv, index=False)
    print(f"{len(participants)} participants, {sum(len(t) for t in tables)} Dexcom readings")


if __name__ == "__main__":
    main()
