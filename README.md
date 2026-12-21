# UT Mixtape

Web pages for Ukulele Tuesday's mixtapes: the Advent calendar, and later
Paddy's Day, Valentine's and the rest. Members record a song; each mixtape
gets a page where people can find and play every entry, instead of it getting
buried in the WhatsApp group.

**Why "mixtape".** In the UT community these have long been called
challenges, and people still say that. This project calls them mixtapes on
purpose: a mixtape is everyone's songs side by side, not a competition, so
everyone is welcome to send one whatever their level.

Static pages, no build step, no backend.

- **Site:** GitHub Pages, <https://mixtape.ukuleletuesday.ie/> (custom domain: a CNAME at Blacknight to `ukuleletuesday.github.io`, like songbooks; the old `ukuleletuesday.github.io/mixtape/` links redirect)
- **Submissions** (each mixtape's `submissions.json` and recordings): the
  `ut-mixtape` bucket on Google Cloud Storage. They are **never committed**:
  this repo is public, and performers' names and recordings must stay
  deletable.

## Layout

```
site/
  index.html                 list of mixtapes (share.jpg: its link preview, icon.svg: its tab icon)
  mixtape.css                what every page shares: tokens, the card, the home page's look (see DESIGN.md)
  design/index.html          the shared design page, with a link to each mixtape's own
  advent-2025/
    index.html               wooden cabinet with 24 drawers and a Christmas Day bonus
    cabinet.css, cabinet.js  drawer interactions, song cards and player
    theme.css                palette, type and home page card
    design/index.html        design examples
  advent-2026/
    index.html               the Advent calendar page
    theme.css                its tokens, fonts and home page card, scoped to [data-theme="advent-2026"]
    advent.css               its 8-bit design system: base styles and components
    design/index.html        its living design system page
    fonts/                   its pixel fonts
    assets/calendar.webp     its artwork (thumb.webp: card thumbnail, share.jpg: link preview)
    data/submissions.json    one entry per day (git-ignored, lives in the bucket)
    data/preview.json        entries uploaded but not live yet (same)
    media/                   recordings (git-ignored, live in the bucket)
art/
  advent-2026/calendar.png   lossless master of the artwork: edit this, then run scripts/export-art
scripts/
  export-art                 encodes art/ masters to the WebP each page serves (uv script)
  mixtape                    put, publish and encode entries (uv script)
  share-images.mjs           renders the link-preview images (share.jpg) from share-images.html
  upload.sh                  bulk upload of data/ and media/ (overwrites)
```

A new mixtape is a new folder under `site/` with its own design system, plus a
card in `site/index.html`. How to design one: [DESIGN.md](DESIGN.md).
In the bucket it lives under `gs://ut-mixtape/<mixtape>/`.

## Hosting and privacy

- Bucket `ut-mixtape` in GCP project `ukulele-tuesday-website`, defined in
  [UkuleleTuesday/infrastructure](https://github.com/UkuleleTuesday/infrastructure) (`mixtape.tf`).
- Anyone with a file's address can play it, but the bucket can't be listed,
  pages ask search engines not to index them, and only this site's scripts can
  read the data in a browser (CORS).
- The home page tells performers how to ask for changes or removal: by email
  to dev@ukuleletuesday.ie (the Developers group), or via the organiser or exec.
- Opt-outs: remove the entry from `submissions.json`, run `scripts/upload.sh`,
  and delete the recording and its cover, if it has one:
  `gcloud storage rm gs://ut-mixtape/<mixtape>/media/<file>`
- Covers are made with Gemini on Vertex AI in the same project, from an
  entry's title and messages only (never the recording). Under Vertex AI's
  terms Google doesn't train on what we send; the home page tells performers.

## Tests

`uvx pytest tests/mixtape` (needs uv, ffmpeg): `scripts/mixtape` end to end
against a fake bucket. CI runs them on changes to `scripts/` or the tests.

## Lighthouse

`.github/workflows/lighthouse.yml` audits the home, Advent and design pages
(performance, accessibility, best practices) on every PR and push to main that
touches `site/`. It posts the scores as a PR comment and in the run summary.
It's informational only and never blocks a merge. The calendar is served with
made-up entries from `tests/lighthouse/`, since real submissions aren't in git.

## Deploying

- **Pages:** pushing `site/` to `main` runs `.github/workflows/pages.yml`.
- **Submissions:** `scripts/mixtape` (below). `scripts/upload.sh advent-2026`
  overwrites the bucket's `data/` and `media/` with yours, so fetch first:
  `gcloud storage rsync gs://ut-mixtape/advent-2026/data site/advent-2026/data`

## Run it locally

```sh
python3 -m http.server -d site 8000
# open http://localhost:8000/advent-2026/
```

Locally the page reads your own `site/<mixtape>/data/` and `media/` (fetch
them from the bucket first), since the bucket only lets the Pages site read
its data.

The 2025 archive at `/advent-2025/` plays every published day in date order,
including the Christmas Day bonus at `#day-25`. There is no daily unlock.
Use `?preview` to include entries waiting for publication without saving opened
drawers. Use `?reset` to clear the 2025 drawers on this device.

Advent 2026 URL flags: `?preview` (also show entries not live yet, see below),
`?today=24` (pretend it's that day), `?reset` (forget opened doors), `?debug` (outline doors, and their phone tap areas). `#day-15` opens a day.

## Putting or replacing a day's entry

Needs [uv](https://docs.astral.sh/uv/), ffmpeg, and gcloud signed in with
bucket write access (`gcloud auth login`, ukuleletuesday.ie account).

```sh
scripts/mixtape put advent-2026 19 "<file or link>" \
  --title "Song title" --by "Performer(s)" \
  --message "The organiser's post" --note "The performer's message"
# check: https://mixtape.ukuleletuesday.ie/advent-2026/?preview#day-19
scripts/mixtape publish advent-2026 19
```

- `--by` is always the performer(s). Song unknown: leave out `--title`, and
  the calendar shows the performers as the heading. `--note`,
  `--link URL` and `--cover` are optional; a failed cover doesn't block.
- `put` again replaces that day's preview. `put --live` skips the preview.
- Published early, a door still opens only on its day: at midnight Dublin time
  (Europe/Dublin, for every visitor wherever they are). `?today=N` previews a day.
- Both commands fetch the bucket's data first and upload only what changed.
- Replacing an entry prints its unused files and the command to delete them.
- `scripts/mixtape --help` for the rest. No commit needed.

### From any device

In GitHub: Actions > **Put a day** > Run workflow, then **Publish days**. Same
commands, run by GitHub. The recording must be a link that opens without
signing in: share it as **"Anyone with the link"**, not with specific people
(Drive, Dropbox, any direct download), or use a YouTube link.

### Preview mode

`?preview` also shows `data/preview.json`: tagged PREVIEW, open whatever the
date, and replacing the live entry for their day. Nothing opened is
remembered. Unlisted, but anyone with the flag can see it.

### Entry format (editing by hand)

`data/submissions.json` (live) and `data/preview.json` hold
`{ "year": 2026, "days": { "19": { ... } } }`, one entry per day:

```json
"15": {
  "title": "Song title (or the performer's name if there's no title)",
  "by": "Performer(s), when there's a title",
  "message": "The organiser's post",
  "note": "Optional message from the performer",
  "cover": "media/day15-cover-1a2b3c4d.webp",
  "media": [
    { "type": "video", "src": "media/day15.mp4", "poster": "media/day15.jpg" },
    { "type": "audio", "src": "media/day15.m4a" },
    { "type": "youtube", "src": "https://youtu.be/VIDEO_ID" },
    { "type": "image", "src": "media/day15.jpg", "alt": "..." }
  ],
  "links": [{ "label": "Also on SoundCloud", "href": "https://..." }]
}
```

Fetch the live data first (see Deploying).

## Importing from a collection index (Advent)

The days are collected from the WhatsApp chat into a reviewed folder (e.g.
"UT Advent Calendar 2026": `index.json` plus the media files it names). To
rebuild the data and encode any new recordings from it:

```sh
python3 -I scripts/import-index.py "<folder>" advent-2026
scripts/upload.sh advent-2026
```

`index.json` is the source of truth: the page shows its announcements and
performer messages word for word.

`--preview` puts days that aren't live yet in `preview.json`.

## Covers

An entry's `cover` is the picture behind its door and next to its audio
player, so audio days don't all look the same (issue #27). It wins over a
video poster or YouTube thumbnail. Covers live in the bucket with the media.

To generate pixel-art covers with Gemini for the audio days that don't have
one yet, then check them **at door size** before uploading:

```sh
gcloud auth application-default login   # once, with your ukuleletuesday.ie account
scripts/covers.py advent-2026 --preview /tmp/covers.png
scripts/upload.sh advent-2026   # fetch the live data first: see Deploying
```

For a single new entry, `scripts/mixtape put ... --cover` does this for you.

`--days 3 7 --regenerate` redoes particular days. A cover shows tiny on a
phone (about 36 × 34 px, the left third behind the open door panel), so the
prompt asks for one bold subject on a plain night sky; the preview shows each
cover at that size, panel included. A cover you'd rather pick by hand is just a square image in
`media/` named in `cover`. Vertex AI rate-limits image generation, so expect
about a minute per cover.

The door positions are hand-measured on this artwork (`DOORS` in the page);
new artwork needs them re-measured with `?debug`.

## Next

- Organisers drop files in a shared Drive folder (or a Sheet) and a scheduled
  GitHub Action syncs them to the bucket and updates the data, so nobody edits
  JSON.
