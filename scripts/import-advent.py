"""Import cleared Advent 2025 entries from a manual workflow run without logging recording links."""
import json
import os
import subprocess
from pathlib import Path
from urllib.parse import urlparse

CHALLENGE = "advent-2025"
LIVE = f"gs://ut-mixtape/{CHALLENGE}/data/submissions.json"


def read_days():
    archive = json.loads(subprocess.check_output(["gcloud", "storage", "cat", LIVE]))
    if archive["year"] != 2025:
        raise ValueError("Unexpected archive year")
    return archive["days"]


def main():
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())
    entries = json.loads(event["inputs"]["entries"])
    if not isinstance(entries, list) or not entries:
        raise ValueError("Expected an array of entries")
    days = set()
    for entry in entries:
        day = entry["day"]
        url = urlparse(entry["source"])
        if type(day) is not int or not 1 <= day <= 25 or day in days:
            raise ValueError("Expected distinct days from 1 to 25")
        if url.scheme != "https" or url.hostname not in {"drive.google.com", "youtu.be", "www.youtube.com", "youtube.com"}:
            raise ValueError(f"Expected a Drive or YouTube link for day {day}")
        if not entry["title"].strip() or not entry["by"].strip():
            raise ValueError(f"Missing credit for day {day}")
        days.add(day)

    # rsync needs an existing data prefix on the first put.
    seed = Path("empty-archive.json")
    seed.write_text(json.dumps({"year": 2025, "days": {}}))
    subprocess.run(["gcloud", "storage", "cp", "--no-clobber", "--cache-control=public,max-age=60",
                    str(seed), LIVE], check=True)
    existing = read_days()
    for entry in entries:
        day = str(entry["day"])
        if day in existing:
            print(f"Day {day} already exists", flush=True)
            continue
        result = subprocess.run(["scripts/mixtape", "put", CHALLENGE, day, entry["source"],
                                 "--title", entry["title"], "--by", entry["by"], "--live"],
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        print(f"Day {day}: {'failed' if result.returncode else 'uploaded'}", flush=True)

    saved = read_days()
    for entry in entries:
        day = str(entry["day"])
        found = saved.get(day, {})
        if not found.get("media") or any(found.get(k) != entry[k] for k in ("title", "by")):
            raise SystemExit(f"Day {day} did not verify. Check the source and retry missing entries.")
    print(f"Verified {len(entries)} entries")


if __name__ == "__main__":
    main()
