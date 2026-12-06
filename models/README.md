# models

Weights of the trained Neural ODE (`neural_ode.pt`).

- `pixi run train` trains the model once on the training participants
  (settings in `config/config.yaml`, code in `scripts/train_neural_ode.py`).
- The weights are published as an asset of a GitHub release of this
  repository. `pixi run reproduce` downloads them and checks their SHA-256
  checksum, like the raw data; it does not train the model again.
- The weights are not committed to Git (see `.gitignore`).
