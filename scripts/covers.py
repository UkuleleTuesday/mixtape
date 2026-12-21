#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["google-genai>=1.20", "pillow>=10"]
# ///
"""Generate a pixel-art cover for entries that have no picture of their own
(issue #27, option 4: Gemini image generation on Vertex AI).

    scripts/covers.py advent-2026            # audio days without a cover
    scripts/covers.py advent-2026 --days 1 7 --regenerate

For each entry it sends Gemini the challenge's artwork as a style reference,
plus the entry's title, performer, organiser message and performer note
(text only: no recordings). The result is pixelated onto a hard grid,
saved as site/<challenge>/media/dayNN-cover-<hash>.webp and recorded as "cover" in
data/submissions.json (or data/preview.json, for entries not live yet).
Check them at door size (--preview sheet.png), then upload with
scripts/upload.sh.

Runs on Vertex AI in the UT project, signed in with
`gcloud auth application-default login`.
"""
import argparse
import hashlib
import io
import json
import sys
import time
from pathlib import Path

from google import genai
from google.genai import errors, types
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
PROJECT = "ukulele-tuesday-website"
MODEL = "gemini-2.5-flash-image"
SIZE = 256   # saved cover, in screen pixels
GRID = 128   # pixel-art grid the cover is snapped to (Gemini draws ~8px pixels at 1024)
TRIM = 0.06  # cut from each edge before pixelating: Gemini sometimes still draws a frame there

PROMPT = """\
You are drawing an icon-like cover picture for one entry in a ukulele club's
online Advent calendar. It is shown tiny, about 32 x 32 screen pixels behind
a little door that is ajar (the open door hides its left third), so it must
read at a glance like a game sprite.

Style: take the palette and pixel style of the attached artwork, not its busy
composition. 8-bit pixel art, chunky pixels, dark outlines; snow cream,
fairy-light gold, holly green, berry red and dark chocolate brown.

Composition:
- ONE subject, drawn large and centred, filling most of the square. Keep its
  most recognisable part in the middle so it still reads with the left edge
  hidden.
- A warm glowing background, like the light of a lit window at night: a soft
  radial glow, pale butter yellow (#fff3b8) in the centre, through golden
  amber (#f6b73c), to deep caramel brown (#9a5a12) at the edges. The glow
  runs right out to all four edges of the square: no frame, border, rim,
  dark vignette band, rounded corners or white corners. Nothing else in the
  background: no stars, no scenery, no landscape, no buildings, no horizon.
- Strong contrast between the subject and the glow: give the subject thick
  dark outlines and colours that stand out on gold (berry red, holly green,
  dark brown, cream), not a mostly yellow or gold subject. Big simple shapes,
  no fine detail.
- Pick the single most distinctive image in this entry: a creature, object or
  symbol from the title, the song's imagery, the performer's nickname or the
  message. Avoid generic Christmas filler. Do not draw a ukulele or guitar
  unless the entry is specifically about the instrument.
- Ignore day numbers and "Advent day" wording in the posts.
- Never base the picture on a person's real name, nationality, ethnicity or
  religion. A playful nickname (like "Chicken Dan") is fair game. If the
  entry has nothing distinctive, draw one cheerful festive object of your
  choice (a bauble, a robin, a gingerbread man, a mug of cocoa...).
- Draw a concrete, chunky thing, never an abstract idea, figure or
  personification.
- One silhouette that is recognisable even as a blurry 20-pixel blob: no
  scenes made of several small parts.
- No text, letters or numbers. No real people or recognisable faces; no copy
  of any album cover, logo or artist.

The entry:
{facts}
"""


def facts(e):
    lines = [f"- Title: {e['title']}"] if e.get("title") else []
    if e.get("by"):
        lines.append(f"- Performed by: {e['by']}")
    if e.get("message"):
        lines.append(f"- Organiser's post: {e['message']}")
    if e.get("note"):
        lines.append(f"- Performer's note: {e['note']}")
    return "\n".join(lines)


def pixelate(img):
    img = img.convert("RGB")
    side = min(img.size)
    cut = round(side * TRIM)
    img = img.crop(((img.width - side) // 2 + cut, (img.height - side) // 2 + cut,
                    (img.width + side) // 2 - cut, (img.height + side) // 2 - cut))
    small = img.resize((GRID, GRID), Image.Resampling.BOX)
    return small.resize((SIZE, SIZE), Image.Resampling.NEAREST)


DOOR_W, DOOR_H, PANEL = 33, 32, 11  # a door on a phone, in CSS px; the open panel hides the left PANEL px


def door_view(cover, dpr=3):
    """The cover as a phone shows it behind an open door, at dpr: it fills the
    opening (object-fit: cover) and the open panel hides its left third."""
    w, h = DOOR_W * dpr, DOOR_H * dpr
    big = cover.resize((w, w), Image.Resampling.LANCZOS)
    view = big.crop((0, (w - h) // 2, w, (w - h) // 2 + h))
    view.paste((31, 77, 43), (0, 0, PANEL * dpr, h))  # the door panel, holly green
    return view


def preview_sheet(covers, path):
    """Each cover full size next to its door view (3x phone, enlarged 2x
    so it's easy to look at, and at 1x)."""
    w3, h3 = DOOR_W * 6, DOOR_H * 6   # 3x, enlarged 2x
    w1, h1 = DOOR_W * 2, DOOR_H * 2   # 1x, enlarged 2x
    cell_w, cell_h = SIZE + w3 + w1 + DOOR_W + 50, SIZE + 20
    sheet = Image.new("RGB", (cell_w, cell_h * len(covers)), (11, 18, 48))
    for i, cover in enumerate(covers):
        y = i * cell_h + 10
        x = SIZE + 20
        sheet.paste(cover, (10, y))
        sheet.paste(door_view(cover).resize((w3, h3), Image.Resampling.NEAREST), (x, y))
        sheet.paste(door_view(cover, 1).resize((w1, h1), Image.Resampling.NEAREST), (x + w3 + 10, y))
        sheet.paste(door_view(cover, 1), (x + w3 + w1 + 20, y))
    sheet.save(path)


def generate(client, style, entry):
    resp = client.models.generate_content(
        model=MODEL,
        contents=[style, PROMPT.format(facts=facts(entry))],
        config=types.GenerateContentConfig(
            response_modalities=["IMAGE"],
            image_config=types.ImageConfig(aspect_ratio="1:1"),
        ),
    )
    cand = (resp.candidates or [None])[0]
    for part in (cand and cand.content and cand.content.parts) or []:
        if part.inline_data:
            return Image.open(io.BytesIO(part.inline_data.data))
    why = cand.finish_reason if cand else resp.prompt_feedback
    raise RuntimeError(f"no image ({why})")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("challenge")
    ap.add_argument("--days", nargs="*", type=int, help="only these days (default: audio days)")
    ap.add_argument("--regenerate", action="store_true", help="replace covers that already exist")
    ap.add_argument("--raw", type=Path, help="also keep Gemini's unpixelated output in this folder")
    ap.add_argument("--preview", type=Path, help="write a sheet of the new covers at door size (PNG) to check them")
    args = ap.parse_args()

    base = ROOT / "site" / args.challenge
    style = types.Part.from_bytes(data=(base / "assets" / "calendar.webp").read_bytes(), mime_type="image/webp")
    client = genai.Client(vertexai=True, project=PROJECT, location="global")

    made = []
    # live entries and the ones in preview (not live yet, issue #58); a day in both: its preview
    todo = {}
    for data_file in (base / "data" / "submissions.json", base / "data" / "preview.json"):
        if data_file.exists():
            data = json.loads(data_file.read_text())
            todo.update({int(key): (data_file, data, key, e) for key, e in data["days"].items()})
    for _, (data_file, data, key, e) in sorted(todo.items()):
        day = int(key)
        if args.days and day not in args.days:
            continue
        if not args.days and e["media"][0]["type"] != "audio":
            continue
        if e.get("cover") and not args.regenerate:
            continue
        print(f"day {day}: {e.get('title', '(no title)')}", file=sys.stderr)
        for attempt in range(4):
            try:
                img = generate(client, style, e)
                break
            except RuntimeError as err:
                print(f"  {err}", file=sys.stderr)
            except errors.ClientError as err:
                if err.code != 429:
                    raise
                print("  rate limited, waiting", file=sys.stderr)
                time.sleep(30 * (attempt + 1))
        else:
            print("  skipped", file=sys.stderr)
            continue
        if args.raw:
            args.raw.mkdir(parents=True, exist_ok=True)
            img.save(args.raw / f"day{day:02d}.png")
        cover = pixelate(img)
        buf = io.BytesIO()
        cover.save(buf, "WEBP", lossless=True)
        # a new name for each cover, so a regenerated one never comes from a browser's cache
        name = f"media/day{day:02d}-cover-{hashlib.sha256(buf.getvalue()).hexdigest()[:8]}.webp"
        (base / name).write_bytes(buf.getvalue())
        made.append(cover)
        e["cover"] = name
        data_file.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")

    if args.preview and made:
        preview_sheet(made, args.preview)
        print(f"preview: {args.preview}", file=sys.stderr)


if __name__ == "__main__":
    main()
