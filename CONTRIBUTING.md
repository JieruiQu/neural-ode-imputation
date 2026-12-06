# Contributing

Thank you for helping. This is a small research project, so the process is simple:

1. Open an issue describing the problem or idea before larger changes.
2. Fork the repository, make a branch, and check that `pixi run reproduce`
   still works on your computer.
3. Open a pull request. The *Reproduce* check must pass before merging.

Please keep raw data and model weights out of Git (both are downloaded by
`scripts/download_data.py`), put settings in `config/config.yaml`, and commit
`pixi.toml` and `pixi.lock` together. A retrained Neural ODE needs a new
release asset and a new line in `metadata/checksums.sha256`.
