import argparse, json
from pathlib import Path
from backend.app.db import seed

parser = argparse.ArgumentParser()
parser.add_argument("--folder", default="data")
parser.add_argument("--mapping")
args = parser.parse_args()
seed(
    args.folder,
    json.loads(Path(args.mapping).read_text(encoding="utf-8-sig"))
    if args.mapping
    else None,
)
