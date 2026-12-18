#!/usr/bin/env python3
"""Make preview entries live: move days from a challenge's data/preview.json
into data/submissions.json (issue #58).

A preview entry is uploaded but only shows with ?preview on the page, so it
can be checked first. Once it looks right:

    scripts/publish.py advent-2026 19        # day 19 (several: 19 20)
    scripts/publish.py advent-2026 --all     # everything in preview
    scripts/upload.sh advent-2026

A preview entry replaces a live entry for the same day. preview.json is kept,
emptied, so the next upload replaces the bucket's copy too.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("challenge")
    ap.add_argument("days", nargs="*", type=int, help="days to make live")
    ap.add_argument("--all", action="store_true", help="make every preview entry live")
    args = ap.parse_args()
    if bool(args.days) == args.all:
        ap.error("give the days to make live, or --all")

    data_dir = ROOT / "site" / args.challenge / "data"
    live_file, preview_file = data_dir / "submissions.json", data_dir / "preview.json"
    if not preview_file.exists():
        sys.exit(f"no {preview_file.relative_to(ROOT)}: nothing in preview")
    live = json.loads(live_file.read_text())
    preview = json.loads(preview_file.read_text())

    keys = sorted(preview["days"], key=int) if args.all else [str(d) for d in args.days]
    missing = [k for k in keys if k not in preview["days"]]
    if missing:
        sys.exit(f"not in preview: day {', '.join(missing)}")
    if not keys:
        sys.exit("nothing in preview")
    for k in keys:
        replaced = k in live["days"]
        live["days"][k] = preview["days"].pop(k)
        print(f"day {k}: {live['days'][k].get('title', '')}{' (replaces the live entry)' if replaced else ''}")
    live["days"] = dict(sorted(live["days"].items(), key=lambda kv: int(kv[0])))

    live_file.write_text(json.dumps(live, ensure_ascii=False, indent=2) + "\n")
    preview_file.write_text(json.dumps(preview, ensure_ascii=False, indent=2) + "\n")
    print(f"now upload them: scripts/upload.sh {args.challenge}")


if __name__ == "__main__":
    main()
