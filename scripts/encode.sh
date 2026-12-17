#!/usr/bin/env bash
# Re-encode one submission for the web.
#   scripts/encode.sh <input> <challenge> <name>
#   e.g. scripts/encode.sh "WhatsApp Video 2026-12-15 at 09.03.12.mp4" advent-2026 day15
# Video -> site/<challenge>/media/<name>.mp4 (H.264, max 720p) + <name>.jpg poster
# Audio -> site/<challenge>/media/<name>.m4a (AAC 128k)
set -euo pipefail
in="$1"; challenge="$2"; name="$3"
out="$(dirname "$0")/../site/$challenge/media"
mkdir -p "$out"
if ffprobe -v error -select_streams v -show_entries stream=codec_type -of csv=p=0 "$in" | grep -q video; then
  ffmpeg -v error -y -i "$in" -vf "scale='min(720,iw)':-2" -c:v libx264 -crf 26 -preset medium \
    -c:a aac -b:a 128k -movflags +faststart "$out/$name.mp4"
  dur=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$in")
  ffmpeg -v error -y -ss "$(awk "BEGIN{print $dur/3}")" -i "$in" -frames:v 1 -vf "scale='min(720,iw)':-2" "$out/$name.jpg"
else
  ffmpeg -v error -y -i "$in" -vn -c:a aac -b:a 128k -movflags +faststart "$out/$name.m4a"
fi
echo "encoded $in -> site/$challenge/media/$name.*"
