# Neural ODE imputation of CGM gaps

When a continuous glucose monitor (CGM) loses data for a few minutes or a few
hours, how well can we fill the gap, and how wide must an interval be to
contain the true glucose value? This project hides readings in real CGM data,
either at random points or in blocks of 15 minutes to 4 hours. It fills them
with three interpolation methods (linear, PCHIP, cubic spline) and a small
Neural ODE, and uses split conformal prediction to turn each method's
predictions into 90% intervals. The results are reported by gap length and by
diabetes group.

Author: Jierui Qu ([ORCID 0009-0009-6197-5032](https://orcid.org/0009-0009-6197-5032))

## Publication

None. The data is CGMacros v1.0.0 from PhysioNet (see Data). The methods
follow Fritsch and Carlson (1980) for PCHIP, Chen et al. (2018) and Rubanova
et al. (2019) for the Neural ODE, and Lei et al. (2018) for split conformal
prediction; the full references are in the report.

## Reproduce the results

Requirements: [Pixi](https://pixi.prefix.dev/latest/) and an internet
connection. No other installation is needed.

```bash
git clone https://github.com/JieruiQu/neural-ode-imputation.git
cd neural-ode-imputation
pixi run reproduce
```

`pixi run reproduce` installs the exact software versions in `pixi.lock`,
downloads the raw data and the Neural ODE weights and checks their checksums,
runs the Snakemake workflow and renders the report. A GitHub Action runs the
same command on every push.

The Neural ODE is not trained by `reproduce`: its weights are an asset of the
[`model-v1` release](https://github.com/JieruiQu/neural-ode-imputation/releases/tag/model-v1).
`pixi run train` trains it again (about 30 seconds on a CPU). `pixi task list`
shows all tasks.

![The steps of the workflow](docs/rulegraph.svg)

## Container

`containers/Dockerfile` builds an image with the same packages as `pixi.lock`.
You need [Docker](https://docs.docker.com/get-docker/) and about 15 GB of free
disk space. From this folder:

```bash
docker build --platform linux/amd64 -f containers/Dockerfile \
  --build-arg ENV_NAME=default -t neural-ode-imputation:0.1.0 .
docker run --rm --platform linux/amd64 -v "$PWD":/work -w /work neural-ode-imputation:0.1.0 \
  bash -c "python scripts/download_data.py && snakemake --cores 4 && quarto render reports/cgm-report.qmd"
```

The project folder is mounted at `/work`, so the results appear in `results/`
and `reports/` as with Pixi. The image I built on 2026-12-06 has ID
`sha256:559d6a5c603f2eb167ad3bb5b7b35b482ef004b476ca7ea19539297e576cf997`, and
its result tables are identical to those made with Pixi on my laptop.

## Hardware

Any laptop from the last few years; no GPU. Measured on 2026-12-06 (Apple M4
Pro, 24 GB memory, 4 cores): 2.0 GB of disk for the software environment,
630 MB for the raw data and under 20 MB for the processed data and results;
after the download, the Snakemake workflow takes about 12 seconds and less
than 400 MB of memory. Tested on macOS and on
Linux (GitHub Actions and the container); `pixi.lock` also covers Windows and
Intel Macs.

## Outputs

| Path | Content |
|------|---------|
| `reports/cgm-report.html` | The report: data, methods, errors, intervals, software versions |
| `results/tables/point_errors.csv` | RMSE and MAE of each method, overall, by gap length and by group |
| `results/tables/intervals.csv` | Coverage and width of the conformal intervals, in the same subsets |
| `results/predictions/` | Every hidden reading with its true and predicted value |
| `data/processed/` | The Dexcom readings, the participants with their group and split, the masks |

Expected RMSE (mg/dL) on the test participants, for blocks of missing
readings: linear 19.80, PCHIP 19.60, cubic spline 26.21, Neural ODE 20.28;
for gaps over 150 minutes, the Neural ODE is lowest (26.03). Coverage of the
90% intervals over all test readings: 87.2% to 92.4%. The numbers should
match to the digits shown: runs on macOS and in the Linux container gave
identical tables.

## Data

CGMacros v1.0.0 (Gutierrez-Osuna et al., 2025), from PhysioNet:
<https://doi.org/10.13026/3z8q-x658>, license CC BY-NC-SA 4.0. It has 45
participants (15 healthy, 16 with pre-diabetes, 14 with type 2 diabetes) who
wore two CGMs for ten days. This project uses only the Dexcom readings (one
every 5 minutes) and each participant's HbA1c, which sets their group.
Sources, checksums and the meaning of each file are in `metadata/`.

## Data availability

The raw data is openly available on PhysioNet at
<https://doi.org/10.13026/3z8q-x658> under the CC BY-NC-SA 4.0 license. It is
not stored in this repository: `scripts/download_data.py` downloads it and
checks it against the SHA-256 checksums published by PhysioNet. All derived
data and results are rebuilt from it with `pixi run reproduce`.

## Repository contents

See `docs/structure.md` (each folder also has its own README).

## Cite

See `CITATION.cff` (GitHub: "Cite this repository").

## License

Code: MIT (`LICENSE`). Report text and figures: CC BY 4.0. The raw data keeps
its PhysioNet license, CC BY-NC-SA 4.0; the Neural ODE weights are trained on
it and are shared under the same license.

## Contact

Questions and problems: open an issue on GitHub. Contributions: see
`CONTRIBUTING.md`. Everyone taking part follows `CODE_OF_CONDUCT.md`.

---
Project layout generated from the Reproducible and Open Science project template
(<https://github.com/khan-lab/cbio7501-f26/tree/main/templates/cookiecutter-repro-project>).
