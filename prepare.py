"""Rebuild the small, frozen AMZN extract from the Rdatasets CSV."""
import argparse
import csv
from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen

URL = "https://vincentarelbundock.github.io/Rdatasets/csv/tsibbledata/gafa_stock.csv"
DIGEST = "67aaa90ce6ab3cb2832b2658f50af5a9ff700810fa79c688178aec7a0b49bdfb"
FILE = Path(__file__).parent / "data" / "amzn.csv"


def extract(raw):
    if sha256(raw).hexdigest() != DIGEST:
        raise ValueError("Upstream file changed. Check the source before replacing the sample.")
    rows = [(r["Date"], r["Adj_Close"]) for r in csv.DictReader(raw.decode().splitlines())
            if r["Symbol"] == "AMZN"]
    FILE.parent.mkdir(exist_ok=True)
    with FILE.open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["date", "adjusted_close"])
        writer.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", nargs="?", type=Path, help="optional local copy of gafa_stock.csv")
    args = parser.parse_args()
    if args.csv:
        extract(args.csv.read_bytes())
    else:
        with urlopen(URL, timeout=30) as response:
            extract(response.read())
