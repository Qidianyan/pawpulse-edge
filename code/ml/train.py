import argparse
from pathlib import Path

from pipeline import export, load, train

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--root")
    parser.add_argument(
        "--out", type=Path, default=Path(__file__).resolve().parents[1] / "web/src"
    )
    args = parser.parse_args()
    print("weights bytes", export(args.out, *train(*load(args.root))))
