"""Download the CGMacros data and the Neural ODE weights, and check them.

Reads   metadata/sources.tsv        where each file comes from
Checks  metadata/checksums.sha256   SHA-256 of every downloaded file
Files that are already present and correct are not downloaded again.
Run it from the project folder.
"""

import csv
import hashlib
import os
import stat
import time
import urllib.request
from pathlib import Path

SOURCES = Path("metadata/sources.tsv")
CHECKSUMS = Path("metadata/checksums.sha256")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def download(url, dest, attempts=3):
    print(f"Downloading {url}", flush=True)
    request = urllib.request.Request(url, headers={"User-Agent": "neural-ode-imputation"})
    # Servers sometimes fail for a moment: wait and try again
    for attempt in range(1, attempts + 1):
        try:
            with urllib.request.urlopen(request, timeout=60) as response, open(dest, "wb") as out:
                while chunk := response.read(1 << 20):
                    out.write(chunk)
            return
        except OSError as err:
            if attempt == attempts:
                raise
            print(f"Attempt {attempt} failed ({err}); retrying in {10 * attempt} s", flush=True)
            time.sleep(10 * attempt)


def main():
    expected = {}
    for line in CHECKSUMS.read_text().splitlines():
        value, name = line.split()
        expected[name] = value
    with open(SOURCES, newline="") as fh:
        sources = list(csv.DictReader(fh, delimiter="\t"))

    # Download each file that is missing or changed, then check it
    for source in sources:
        dest = Path(source["dest"])
        if dest.exists() and sha256(dest) == expected[source["dest"]]:
            continue
        if dest.exists():
            os.chmod(dest, stat.S_IRUSR | stat.S_IWUSR)
        download(source["url"], dest)
        if sha256(dest) != expected[source["dest"]]:
            raise SystemExit(f"{dest}: checksum does not match metadata/checksums.sha256")

    # Downloaded files are never edited: make them read-only
    for name in expected:
        os.chmod(name, stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
    print(f"OK: all {len(expected)} files present, sha256 verified, read-only")


if __name__ == "__main__":
    main()
