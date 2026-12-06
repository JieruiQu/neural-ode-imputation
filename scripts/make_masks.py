"""Hide CGM readings in two ways, to test how well each method fills them.

MCAR   single readings, chosen at random
Block  runs of consecutive readings (15 minutes to 4 hours), like a sensor dropout

The first and last reading of each episode are never hidden, so every hidden
reading has an observed reading on both sides.
Writes MASKS_CSV: subject, minute, MCAR, Block (True = hidden).
"""

import argparse

import numpy as np
import pandas as pd


def mcar_mask(n, fraction, rng):
    mask = np.zeros(n, dtype=bool)
    interior = np.arange(1, n - 1)
    mask[rng.choice(interior, size=round(fraction * len(interior)), replace=False)] = True
    return mask


def block_mask(n, fraction, lengths, probs, rng):
    """Hide blocks that do not overlap and have 2 observed readings between them."""
    mask = np.zeros(n, dtype=bool)
    blocked = np.zeros(n, dtype=bool)
    blocked[[0, n - 1]] = True
    lengths, probs = list(lengths), list(probs)
    remaining = round(fraction * (n - 2))

    # Draw a block length, then a free place for it, until enough readings are hidden
    while True:
        options = [(length, p) for length, p in zip(lengths, probs) if length <= remaining]
        if not options:
            break
        sizes, weights = zip(*options)
        length = int(rng.choice(sizes, p=np.array(weights) / sum(weights)))
        free = np.convolve(~blocked, np.ones(length, dtype=int), "valid") == length
        starts = np.flatnonzero(free)
        if starts.size == 0:
            i = lengths.index(length)
            del lengths[i], probs[i]
            continue
        start = rng.choice(starts)
        mask[start : start + length] = True
        blocked[max(start - 2, 0) : start + length + 2] = True
        remaining -= length
    return mask


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cgm_csv")
    parser.add_argument("masks_csv")
    parser.add_argument("--fraction", type=float, required=True)
    parser.add_argument("--block-lengths", type=int, nargs="+", required=True)
    parser.add_argument("--block-probs", type=float, nargs="+", required=True)
    parser.add_argument("--seed", type=int, required=True)
    args = parser.parse_args()

    cgm = pd.read_csv(args.cgm_csv)
    rng = np.random.default_rng(args.seed)

    # One mask of each kind per episode
    tables = []
    for (subject, episode), df in cgm.groupby(["subject", "episode"]):
        n = len(df)
        tables.append(pd.DataFrame({
            "subject": subject,
            "minute": df["minute"].to_numpy(),
            "MCAR": mcar_mask(n, args.fraction, rng),
            "Block": block_mask(n, args.fraction, args.block_lengths, args.block_probs, rng),
        }))

    masks = pd.concat(tables)
    masks.to_csv(args.masks_csv, index=False)
    print(f"Hidden: {masks['MCAR'].mean():.1%} (MCAR), {masks['Block'].mean():.1%} (Block)")


if __name__ == "__main__":
    main()
