#!/usr/bin/env python3
"""Put or replace the entry for a day, then make it live (issue #63).

    scripts/day.py put advent-2026 19 "<recording or YouTube link>" \\
        --title "Song title" --by "Performer(s)" \\
        --message "The organiser's post" --note "Optional note from the performer"
    # check it: https://ukuleletuesday.github.io/mixtape/advent-2026/?preview#day-19
    scripts/day.py publish advent-2026 19

`put` fetches the bucket's data first, encodes the recording, puts the entry
in preview (replacing whatever that day had there) and uploads only what
changed. Nothing else is overwritten. The entry only shows with ?preview,
whatever the date, until `publish` makes it live; a live door still opens on
its own day. `put --live` skips the preview.

Optional: --link URL (repeatable) for "Also on SoundCloud" links, and --cover
to generate a pixel-art cover with Gemini (scripts/covers.py; needs
`gcloud auth application-default login`). Without a cover, an audio door shows
a note icon.

Needs gcloud signed in with write access to gs://ut-mixtape, and ffmpeg.
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUCKET = "gs://ut-mixtape"
SITE = "https://ukuleletuesday.github.io/mixtape"
LIVE, PREVIEW = "submissions.json", "preview.json"
YOUTUBE = re.compile(r"^https?://(www\.|m\.)?(youtube\.com|youtu\.be)/")


def gcloud(*args):
    subprocess.run(["gcloud", "storage", *args], check=True)


def fetch_data(challenge):
    """Make the local data/ an exact copy of the bucket's, so nothing stale gets uploaded."""
    local = ROOT / "site" / challenge / "data"
    local.mkdir(parents=True, exist_ok=True)
    gcloud("rsync", f"{BUCKET}/{challenge}/data", str(local), "--delete-unmatched-destination-objects")
    return local


def load(path, year=None):
    if path.exists():
        return json.loads(path.read_text())
    return {"year": year, "days": {}}


def save(path, data):
    data["days"] = dict(sorted(data["days"].items(), key=lambda kv: int(kv[0])))
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def upload_data(challenge, *names):
    for name in names:
        gcloud("cp", str(ROOT / "site" / challenge / "data" / name), f"{BUCKET}/{challenge}/data/{name}",
               "--cache-control=public, max-age=60")


def upload_media(challenge, files):
    for f in files:
        gcloud("cp", str(ROOT / "site" / challenge / f), f"{BUCKET}/{challenge}/{f}",
               "--cache-control=public, max-age=86400")


def files_of(entry):
    """The bucket files an entry uses (recordings, posters, pictures, cover)."""
    out = {m[k] for m in entry.get("media", []) for k in ("src", "poster") if k in m and not m[k].startswith("http")}
    return out | ({entry["cover"]} if entry.get("cover") else set())


def report_orphans(challenge, old_entries, *datas):
    """Files of replaced entries that nothing uses any more: say how to delete them (opt-outs)."""
    used = set().union(*(files_of(e) for d in datas for e in d["days"].values()))
    orphans = sorted(set().union(*(files_of(e) for e in old_entries)) - used)
    if orphans:
        print("\nThe entry it replaced used files nothing uses now. To delete them from the bucket:")
        print("  gcloud storage rm " + " ".join(f"{BUCKET}/{challenge}/{f}" for f in orphans))


def encode(src, challenge, day):
    """Encode a recording as media/dayNN-<hash>.*: a new name each time, so a replaced
    recording never comes from a browser's cache (media is cached for a day)."""
    digest = hashlib.sha256(src.read_bytes()).hexdigest()[:8]
    name = f"day{day:02d}-{digest}"
    subprocess.run([str(ROOT / "scripts" / "encode.sh"), str(src), challenge, name], check=True)
    media_dir = ROOT / "site" / challenge / "media"
    if (media_dir / f"{name}.mp4").exists():
        return [{"type": "video", "src": f"media/{name}.mp4", "poster": f"media/{name}.jpg"}]
    return [{"type": "audio", "src": f"media/{name}.m4a"}]


def link_label(url):
    if "soundcloud" in url:
        return "Also on SoundCloud"
    if "youtu" in url:
        return "Also on YouTube"
    return "Link"


def put(args):
    source = args.source
    if not YOUTUBE.match(source) and not Path(source).is_file():
        sys.exit(f"not a file or a YouTube link: {source}")
    data_dir = fetch_data(args.challenge)
    live = load(data_dir / LIVE)
    preview = load(data_dir / PREVIEW, live.get("year"))
    key = str(args.day)

    media = [{"type": "youtube", "src": source}] if YOUTUBE.match(source) else encode(Path(source), args.challenge, args.day)
    entry = {
        "title": args.title,
        "by": args.by,
        "message": args.message,
        "note": args.note,
        "media": media,
        "links": [{"label": link_label(u), "href": u} for u in args.link] or None,
    }
    entry = {k: v for k, v in entry.items() if v is not None}

    target, target_name = (live, LIVE) if args.live else (preview, PREVIEW)
    old = [d["days"][key] for d in (live, preview) if key in d["days"]]
    if key in live["days"]:
        print(f"day {key} is live now: {live['days'][key].get('title')}" + (" (replacing it)" if args.live else
              " (it stays live until you publish this one)"))
    if key in preview["days"]:
        print(f"day {key} was in preview: {preview['days'][key].get('title')} (replacing it)")
    target["days"][key] = entry
    changed = {target_name}
    if args.live and preview["days"].pop(key, None) is not None:
        changed.add(PREVIEW)  # live now: drop the preview, or ?preview would show the old one
    save(data_dir / target_name, target)
    if PREVIEW in changed and target_name != PREVIEW:
        save(data_dir / PREVIEW, preview)

    if args.cover and media[0]["type"] == "audio":
        # covers.py finds the entry (live or preview), writes media/dayNN-cover.webp and records it
        try:
            subprocess.run([str(ROOT / "scripts" / "covers.py"), args.challenge, "--days", key, "--regenerate"], check=True)
        except (OSError, subprocess.CalledProcessError) as err:
            print(f"no cover ({err}); carrying on without one", file=sys.stderr)
        target = load(data_dir / target_name)

    upload_media(args.challenge, sorted(files_of(target["days"][key])))
    upload_data(args.challenge, *sorted(changed))
    print(f"\nday {key}: {entry['title']}" + (" is live." if args.live else " is in preview."))
    if not args.live:
        print(f"Check it (give it a minute): {SITE}/{args.challenge}/?preview#day-{key}")
        print(f"Then make it live: scripts/day.py publish {args.challenge} {key}")
    report_orphans(args.challenge, old, live, preview)


def publish(args):
    data_dir = fetch_data(args.challenge)
    live, preview = load(data_dir / LIVE), load(data_dir / PREVIEW)
    keys = sorted(preview["days"], key=int) if args.all else [str(d) for d in args.days]
    if not keys:
        sys.exit("nothing in preview")
    missing = [k for k in keys if k not in preview["days"]]
    if missing:
        sys.exit(f"not in preview: day {', '.join(missing)}")
    replaced = []
    for k in keys:
        note = ""
        if k in live["days"]:
            replaced.append(live["days"][k])
            note = " (replaces the live entry)"
        live["days"][k] = preview["days"].pop(k)
        print(f"day {k}: {live['days'][k].get('title', '')}{note}")
    save(data_dir / LIVE, live)
    save(data_dir / PREVIEW, preview)
    upload_data(args.challenge, LIVE, PREVIEW)
    print("Live (give it a minute). A door still opens on its own day.")
    report_orphans(args.challenge, replaced, live, preview)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)

    p = sub.add_parser("put", help="put or replace a day's entry (in preview unless --live)")
    p.add_argument("challenge", help="e.g. advent-2026")
    p.add_argument("day", type=int)
    p.add_argument("source", help="the recording (audio or video file) or a YouTube link")
    p.add_argument("--title", required=True, help="the song's title, or the performer's name if there's no title")
    p.add_argument("--by", help="performer(s), when there's a title")
    p.add_argument("--message", help="the organiser's post, word for word")
    p.add_argument("--note", help="the performer's message, word for word")
    p.add_argument("--link", action="append", default=[], help="another place to hear it (repeatable)")
    p.add_argument("--cover", action="store_true", help="generate a pixel-art cover with Gemini (audio only)")
    p.add_argument("--live", action="store_true", help="make it live straight away, without a preview")
    p.set_defaults(func=put)

    p = sub.add_parser("publish", help="make preview entries live")
    p.add_argument("challenge")
    p.add_argument("days", nargs="*", type=int)
    p.add_argument("--all", action="store_true", help="everything in preview")
    p.set_defaults(func=publish)

    args = ap.parse_args()
    if args.command == "publish" and bool(args.days) == args.all:
        ap.error("give the days to make live, or --all")
    args.func(args)


if __name__ == "__main__":
    main()
