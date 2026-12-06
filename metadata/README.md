# metadata

Files that describe the raw data. They are small, written by hand and committed.

## sources.tsv

Where each raw file comes from. Columns: `name`; `url` (download link);
`dest` (where it goes in the project). The data links point to PhysioNet's
open data bucket on AWS (`s3://physionet-open/cgmacros/1.0.0/`), the same files
that <https://physionet.org/files/cgmacros/1.0.0/> serves. The last row is the
trained Neural ODE, from the `model-v1` release of this repository.

## checksums.sha256

SHA-256 checksum of every downloaded file. For the data, they are copied from
PhysioNet's `SHA256SUMS.txt` for CGMacros v1.0.0 on 2026-12-06; for the
weights, computed when the model was trained. Check with
`shasum -a 256 -c metadata/checksums.sha256`.

## Raw files

| File | What it is |
|------|------------|
| `CGMacros_dateshifted365.zip` | One CSV per participant (`CGMacros-0XX.csv`, one row per minute), `bio.csv` (one row per participant) and meal photos. We keep the ZIP as downloaded and read the CSV files from inside it. |
| `DataDictionary_CGMacros-00X.csv` | Meaning of each column of the participant CSV files. |
| `DataDictionary_Bio.csv` | Meaning of each column of `bio.csv`. |

This project uses two columns of the participant files, `Timestamp` and
`Dexcom GL` (glucose in mg/dL), and the `A1c PDL (Lab)` column of `bio.csv`
(HbA1c in %).
