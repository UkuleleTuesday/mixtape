#!/usr/bin/env bash
# Upload a challenge's whole data/ and media/ to the bucket, overwriting the
# bucket's copies: fetch the live data first. For one entry, use scripts/mixtape.
# Needs gcloud signed in with write access to gs://ut-mixtape (e.g. a
# ukuleletuesday.ie account).
#   scripts/upload.sh advent-2026
# Only adds and updates files. To take a performer off (opt-out), remove their
# entry from submissions.json, upload again, and delete their file:
#   gcloud storage rm gs://ut-mixtape/<challenge>/media/<file>
set -euo pipefail
challenge="$1"
src="$(dirname "$0")/../site/$challenge"
dst="gs://ut-mixtape/$challenge"
gcloud storage rsync "$src/data" "$dst/data" --recursive --cache-control='public, max-age=60'
gcloud storage rsync "$src/media" "$dst/media" --recursive --cache-control='public, max-age=86400'
