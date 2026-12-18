#!/usr/bin/env python3
"""Build a challenge's submissions.json (and encode its media) from a
collection index.

    python3 -I scripts/import-index.py "<folder with index.json>" advent-2026

The folder is the reviewed collection (e.g. "UT Advent Calendar 2026"): an
index.json (schema_version 1: one record per day with contributors, title,
media type, source, file or YouTube url, announcement, submitter_message,
extra_links) next to the media files it names.

Writes site/<challenge>/data/submissions.json and encodes any media missing
from site/<challenge>/media/ (pass --reencode to redo all). Then upload with
scripts/upload.sh <challenge>.

With --preview, days that aren't live yet go to data/preview.json instead:
they only show on the page with ?preview, to check them before
`scripts/mixtape publish` makes them live (issue #58).
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def link_label(url):
    if "soundcloud" in url:
        return "Also on SoundCloud"
    if "youtu" in url:
        return "Also on YouTube"
    return "Link"


def entry(sub):
    day = sub["day"]
    name = f"day{day:02d}"
    who, title = sub["display_name"], sub.get("title")
    if sub["source"] == "youtube":
        media = [{"type": "youtube", "src": sub["url"]}]
    elif sub["media_type"] == "video":
        media = [{"type": "video", "src": f"media/{name}.mp4", "poster": f"media/{name}.jpg"}]
    elif sub["media_type"] == "audio":
        media = [{"type": "audio", "src": f"media/{name}.m4a"}]
    else:
        sys.exit(f"day {day}: unsupported media_type {sub['media_type']!r}")
    e = {
        "title": title or who,
        "by": who if title else None,
        "message": sub.get("announcement"),
        "note": sub.get("submitter_message"),
        "media": media,
        "links": [{"label": link_label(u), "href": u} for u in sub.get("extra_links") or []] or None,
    }
    return {k: v for k, v in e.items() if v is not None}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder", type=Path)
    ap.add_argument("challenge")
    ap.add_argument("--reencode", action="store_true", help="re-encode media that already exists")
    ap.add_argument("--preview", action="store_true",
                    help="put days that aren't live yet in data/preview.json, to check before mixtape publish")
    args = ap.parse_args()

    index = json.loads((args.folder / "index.json").read_text())
    if index.get("schema_version") != 1:
        sys.exit(f"unsupported schema_version {index.get('schema_version')!r}")

    site = ROOT / "site" / args.challenge
    media_dir = site / "media"
    days = {}
    for sub in sorted(index["submissions"], key=lambda s: s["day"]):
        days[str(sub["day"])] = entry(sub)
        if sub["source"] == "youtube":
            continue
        name = f"day{sub['day']:02d}"
        out = media_dir / (name + (".mp4" if sub["media_type"] == "video" else ".m4a"))
        if out.exists() and not args.reencode:
            continue
        src = args.folder / sub["file"]
        if not src.exists():
            print(f"day {sub['day']}: {sub['file']} not found, skipping media", file=sys.stderr)
            continue
        subprocess.run([str(ROOT / "scripts" / "mixtape"), "encode", str(src), args.challenge, name], check=True)

    data_dir = site / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    live_file = data_dir / "submissions.json"
    if args.preview:
        live = set(json.loads(live_file.read_text())["days"]) if live_file.exists() else set()
        new = {k: v for k, v in days.items() if k not in live}
        days = {k: v for k, v in days.items() if k in live}
        (data_dir / "preview.json").write_text(
            json.dumps({"year": index["year"], "days": new}, ensure_ascii=False, indent=2) + "\n")
        print(f"wrote site/{args.challenge}/data/preview.json ({len(new)} days: {', '.join(new) or 'none'})")

    data = {
        "year": index["year"],
        "title": index.get("calendar", "Ukulele Tuesday Advent Calendar"),
        "source": index.get("source_chat"),
        "days": days,
    }
    live_file.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    print(f"wrote site/{args.challenge}/data/submissions.json ({len(days)} days)")


if __name__ == "__main__":
    main()
