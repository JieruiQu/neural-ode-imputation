# Project structure

| Folder | What goes in it | Rule |
|--------|-----------------|------|
| `data/raw/` | CGMacros ZIP and data dictionaries, downloaded by `scripts/download_data.py` | Read-only, not committed |
| `data/processed/` | Dexcom readings, participants, masks | Rebuilt by the workflow |
| `metadata/` | Data sources, checksums, description of the raw files | Committed |
| `scripts/` | Download, preparation, methods and evaluation code | Committed |
| `config/` | All settings of the analysis (`config.yaml`) | Committed |
| `workflow/` | `Snakefile` | Committed |
| `models/` | Neural ODE weights, downloaded from the `model-v1` release | Not committed |
| `notebooks/` | Exploration | Committed |
| `reports/` | Quarto report source and bibliography | Source committed, HTML not |
| `results/` | Predictions and result tables made by the workflow | Rebuilt, not committed |
| `docs/` | This file, software versions, the workflow graph | Committed |
| `envs/` | Conda exports of the Pixi environment | Generated |
| `containers/` | `Dockerfile` and `apptainer.def`, built from `pixi.lock` | Committed |
| `.github/workflows/` | The reproduce-from-a-clean-clone check | Committed |
