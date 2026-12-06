"""Train the Neural ODE on the training participants.

This runs once (`pixi run train`); `pixi run reproduce` downloads the weights
instead of training again. Settings are in config/config.yaml under
`neural_ode`. In every epoch, new readings are hidden in each 16-hour window,
the same two ways as in scripts/make_masks.py, and the model learns to predict
them from the rest. Writes the weights and the glucose scaling to
models/neural_ode.pt.
"""

from pathlib import Path

import numpy as np
import pandas as pd
import torch
import yaml

from make_masks import block_mask, mcar_mask
from neural_ode import BiNeuralODE, episode_grid


def training_windows(cgm, length):
    """Cut every episode into windows of `length` grid points that overlap by half."""
    windows = []
    for _, df in cgm.groupby(["subject", "episode"]):
        grid, _ = episode_grid(df["minute"].to_numpy(), df["glucose"].to_numpy(dtype=float))
        windows += [grid[s : s + length] for s in range(0, len(grid) - length + 1, length // 2)]
    return np.stack(windows)


def hide(window, config, rng):
    """Hide readings of one window, at random or in blocks (half of the windows each)."""
    present = np.flatnonzero(~np.isnan(window))
    if rng.random() < 0.5:
        mask = mcar_mask(len(present), config["mask_fraction"], rng)
    else:
        mask = block_mask(len(present), config["mask_fraction"], config["block_lengths"], config["block_probs"], rng)
    hidden = np.zeros(len(window), dtype=bool)
    hidden[present[mask]] = True
    return hidden


def main():
    with open("config/config.yaml") as fh:
        config = yaml.safe_load(fh)
    settings = config["neural_ode"]

    # Training participants only; glucose is scaled to mean 0 and SD 1
    cgm = pd.read_csv("data/processed/cgm.csv")
    participants = pd.read_csv("data/processed/participants.csv")
    cgm = cgm[cgm["subject"].isin(participants.loc[participants["split"] == "train", "subject"])]
    mean, std = cgm["glucose"].mean(), cgm["glucose"].std()
    windows = (training_windows(cgm, settings["window_readings"]) - mean) / std
    print(f"{len(windows)} training windows from {cgm['subject'].nunique()} participants")

    # A small model trains fastest on one thread, and gives the same weights every run
    torch.set_num_threads(1)
    torch.manual_seed(settings["seed"])
    rng = np.random.default_rng(settings["seed"])
    model = BiNeuralODE(settings["hidden_size"])
    optimizer = torch.optim.Adam(model.parameters(), lr=settings["learning_rate"])
    print(f"{sum(p.numel() for p in model.parameters())} parameters")

    for epoch in range(settings["epochs"]):
        hidden = np.stack([hide(w, config, rng) for w in windows])
        order = rng.permutation(len(windows))
        squared_error, count = 0.0, 0
        for start in range(0, len(order), settings["batch_size"]):
            batch = order[start : start + settings["batch_size"]]
            y = torch.tensor(windows[batch], dtype=torch.float32)
            target = torch.tensor(hidden[batch])
            observed = ~torch.isnan(y) & ~target
            loss = ((model(y, observed)[target] - y[target]) ** 2).mean()
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            squared_error += loss.item() * target.sum().item()
            count += target.sum().item()
        print(f"Epoch {epoch + 1}: RMSE on hidden readings {np.sqrt(squared_error / count) * std:.2f} mg/dL", flush=True)

    path = Path(settings["weights"])
    path.parent.mkdir(exist_ok=True)
    torch.save({
        "state_dict": model.state_dict(),
        "hidden_size": settings["hidden_size"],
        "glucose_mean": float(mean),
        "glucose_std": float(std),
    }, path)
    print(f"Saved {path}")


if __name__ == "__main__":
    main()
