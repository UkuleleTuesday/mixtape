# UT Mixtape

Web pages for Ukulele Tuesday's music submission challenges: the Advent
calendar, and later Paddy's Day, Valentine's and the rest. Members record a
song; each challenge gets a page where people can find and play every entry,
instead of it getting buried in the WhatsApp group.

Static pages, no build step, no backend.

- **Site:** GitHub Pages, <https://ukuleletuesday.github.io/mixtape/>
- **Submissions** (each challenge's `submissions.json` and recordings): the
  `ut-mixtape` bucket on Google Cloud Storage. They are **never committed**:
  this repo is public, and performers' names and recordings must stay
  deletable.

## Layout

```
site/
  index.html                 list of challenges
  mixtape.css                brand layer shared by every page (see DESIGN.md)
  design/index.html          living design system page
  advent-2026/
    index.html               the Advent calendar page
    theme.css                its theme: palette tokens and thumbnail
    assets/calendar.webp     its artwork (thumb.webp: card thumbnail)
    data/submissions.json    one entry per day (git-ignored, lives in the bucket)
    data/preview.json        entries uploaded but not live yet (same)
    media/                   recordings (git-ignored, live in the bucket)
scripts/
  encode.sh                  convert a submission for the web
  upload.sh                  upload a challenge's data/ and media/ to the bucket
  publish.py                 make entries checked in preview live
```

A new challenge is a new folder under `site/` with its own `theme.css`, plus a
card in `site/index.html`. How to design one: [DESIGN.md](DESIGN.md).
In the bucket it lives under `gs://ut-mixtape/<challenge>/`.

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
  `gcloud storage rm gs://ut-mixtape/<challenge>/media/<file>`
- Covers are made with Gemini on Vertex AI in the same project, from an
  entry's title and messages only (never the recording). Under Vertex AI's
  terms Google doesn't train on what we send; the home page tells performers.

## Lighthouse

`.github/workflows/lighthouse.yml` audits the home, Advent and design pages
(performance, accessibility, best practices) on every PR and push to main that
touches `site/`. It posts the scores as a PR comment and in the run summary.
It's informational only and never blocks a merge. The calendar is served with
made-up entries from `tests/lighthouse/`, since real submissions aren't in git.

## Deploying

- **Pages:** pushing `site/` to `main` runs `.github/workflows/pages.yml`.
- **Submissions:** `scripts/upload.sh advent-2026`, with gcloud signed in to
  an account that can write to the bucket (e.g. your ukuleletuesday.ie account).
  To edit the live data, first fetch it:
  `gcloud storage rsync gs://ut-mixtape/advent-2026/data site/advent-2026/data`

## Run it locally

```sh
python3 -m http.server -d site 8000
# open http://localhost:8000/advent-2026/
```

Locally the page reads your own `site/<challenge>/data/` and `media/` (fetch
them from the bucket first), since the bucket only lets the Pages site read
its data.

Advent URL flags: `?preview` (also show entries not live yet, see below),
`?today=24` (pretend it's that day), `?reset` (forget opened doors), `?debug` (outline doors, and their phone tap areas). `#day-15` opens a day.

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

## Checking an entry before it goes live (preview)

Put a new entry in `data/preview.json` instead of `submissions.json` (same
shape: `{ "year": 2026, "days": { "19": { ... } } }`), then
`scripts/upload.sh advent-2026`. Everyone still sees the calendar as before;
add `?preview` to the page's address to see it with the entries in preview:

<https://ukuleletuesday.github.io/mixtape/advent-2026/?preview>

There, a preview entry has a PREVIEW tag on its door and in its header, and
opens whatever the date. A preview entry for a day that's already live
replaces it, so a fix can be checked too. Nothing you open in preview mode is
remembered as opened. Once it looks right:

```sh
scripts/publish.py advent-2026 19     # or --all
scripts/upload.sh advent-2026
```

`preview.json` is as private as `submissions.json`: not listed, but anyone
with the flag can see it. `import-index.py --preview` puts the days that
aren't live yet in preview, and `covers.py` gives preview entries covers too.

## Adding a day by hand (Advent)

1. `scripts/encode.sh "<file from WhatsApp>" advent-2026 day15`
2. Add the day to `site/advent-2026/data/submissions.json` (your local copy of the bucket's),
   or to `preview.json` to check it first (see above):

   ```json
   "15": {
     "title": "Song title (or the performer's name if there's no title)",
     "by": "Performer(s), when there's a title",
     "message": "The organiser's post",
     "note": "Optional message from the performer",
     "cover": "media/day15-cover.webp",
     "media": [
       { "type": "video", "src": "media/day15.mp4", "poster": "media/day15.jpg" },
       { "type": "audio", "src": "media/day15.m4a" },
       { "type": "youtube", "src": "https://youtu.be/VIDEO_ID" },
       { "type": "image", "src": "media/day15.jpg", "alt": "..." }
     ],
     "links": [{ "label": "Also on SoundCloud", "href": "https://..." }]
   }
   ```

3. Optionally give it a cover (see below).
4. `scripts/upload.sh advent-2026`. No commit needed: data and media only live in the bucket.

## Covers

An entry's `cover` is the picture behind its door and next to its audio
player, so audio days don't all look the same (issue #27). It wins over a
video poster or YouTube thumbnail. Covers live in the bucket with the media.

To generate pixel-art covers with Gemini for the audio days that don't have
one yet, then check them **at door size** before uploading:

```sh
gcloud auth application-default login   # once, with your ukuleletuesday.ie account
scripts/covers.py advent-2026 --preview /tmp/covers.png
scripts/upload.sh advent-2026
```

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
