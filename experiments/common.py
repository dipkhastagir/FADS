# FADS: Shared Result Writers

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"
FIGURES = ROOT / "figures"
SEEDS = range(1, 21)


def save(name, rows, meta=None):
    RESULTS.mkdir(exist_ok=True)
    with open(RESULTS / f"{name}.json", "w") as fh:
        json.dump(dict(meta=meta or {}, rows=rows), fh, indent=2)
    with open(RESULTS / f"{name}.csv", "w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def load(name):
    with open(RESULTS / f"{name}.json") as fh:
        return json.load(fh)["rows"]
