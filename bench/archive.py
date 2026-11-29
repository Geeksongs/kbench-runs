#!/usr/bin/env python3
"""Keep the downloaded results of one run for good, as history/<run id>.json."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main():
    source, run_id = Path(sys.argv[1]), sys.argv[2]
    runs, results = {}, []
    for meta_file in sorted(source.rglob("meta.json")):
        meta = json.loads(meta_file.read_text())
        runs.setdefault(meta["group"], []).append(meta)
        for file in sorted(meta_file.parent.glob("*.json")):
            if file.name != "meta.json":
                results.append(dict(json.loads(file.read_text()), group=meta["group"], round=meta["round"]))
    if not results:
        return
    target = ROOT / "history" / f"{run_id}.json"
    # Never replace an archive by one with fewer results (expired or missing downloads)
    if target.exists() and len(json.loads(target.read_text())["results"]) > len(results):
        return
    target.parent.mkdir(exist_ok=True)
    target.write_text(json.dumps({"run_id": run_id, "runs": runs, "results": results}, indent=1) + "\n")


if __name__ == "__main__":
    main()
