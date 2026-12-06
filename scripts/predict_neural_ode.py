"""Fill the hidden CGM readings with the trained Neural ODE.

Runs on the calibration and test participants only: the model was trained on
the others. Writes PREDICTIONS_CSV with the same columns as
scripts/interpolate.py, with method "neural_ode".
"""

import argparse

import numpy as np
import pandas as pd
import torch

from neural_ode import BiNeuralODE, episode_grid


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cgm_csv")
    parser.add_argument("masks_csv")
    parser.add_argument("participants_csv")
    parser.add_argument("weights")
    parser.add_argument("predictions_csv")
    parser.add_argument("--sensor-range", type=float, nargs=2, required=True)
    args = parser.parse_args()

    checkpoint = torch.load(args.weights, weights_only=True)
    model = BiNeuralODE(checkpoint["hidden_size"])
    model.load_state_dict(checkpoint["state_dict"])
    model.eval()
    torch.set_num_threads(1)
    mean, std = checkpoint["glucose_mean"], checkpoint["glucose_std"]

    participants = pd.read_csv(args.participants_csv)
    held_out = participants.loc[participants["split"] != "train", "subject"]
    data = pd.read_csv(args.cgm_csv).merge(pd.read_csv(args.masks_csv), on=["subject", "minute"])
    data = data[data["subject"].isin(held_out)]

    # Run the model on each whole episode, once per kind of missing data
    tables = []
    for (subject, episode), df in data.groupby(["subject", "episode"]):
        t = df["minute"].to_numpy()
        y = df["glucose"].to_numpy(dtype=float)
        grid, index = episode_grid(t, (y - mean) / std)
        for mechanism in ["MCAR", "Block"]:
            hidden = df[mechanism].to_numpy()
            if not hidden.any():
                continue
            observed = np.zeros(len(grid), dtype=bool)
            observed[index[~hidden]] = True
            with torch.no_grad():
                output = model(torch.tensor(grid[None], dtype=torch.float32), torch.tensor(observed[None]))
            predicted = np.clip(output[0].numpy()[index[hidden]] * std + mean, *args.sensor_range)
            t_obs = t[~hidden]
            right = np.searchsorted(t_obs, t[hidden])
            tables.append(pd.DataFrame({
                "subject": subject,
                "minute": t[hidden],
                "mechanism": mechanism,
                "method": "neural_ode",
                "glucose": y[hidden],
                "predicted": predicted.round(2),
                "gap_min": t_obs[right] - t_obs[right - 1],
            }))

    pd.concat(tables).to_csv(args.predictions_csv, index=False)


if __name__ == "__main__":
    main()
