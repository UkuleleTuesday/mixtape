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
    media/                   recordings (git-ignored, live in the bucket)
scripts/
  encode.sh                  convert a submission for the web
  upload.sh                  upload a challenge's data/ and media/ to the bucket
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
  and delete the recording:
  `gcloud storage rm gs://ut-mixtape/<challenge>/media/<file>`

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

Advent preview flags: `?today=24` (pretend it's that day), `?reset` (forget
opened doors), `?debug` (outline door hit areas). `#day-15` opens a day.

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

## Adding a day by hand (Advent)

1. `scripts/encode.sh "<file from WhatsApp>" advent-2026 day15`
2. Add the day to `site/advent-2026/data/submissions.json` (your local copy of the bucket's):

   ```json
   "15": {
     "title": "Song title (or the performer's name if there's no title)",
     "by": "Performer(s), when there's a title",
     "message": "The organiser's post",
     "note": "Optional message from the performer",
     "media": [
       { "type": "video", "src": "media/day15.mp4", "poster": "media/day15.jpg" },
       { "type": "audio", "src": "media/day15.m4a" },
       { "type": "youtube", "src": "https://youtu.be/VIDEO_ID" },
       { "type": "image", "src": "media/day15.jpg", "alt": "..." }
     ],
     "links": [{ "label": "Also on SoundCloud", "href": "https://..." }]
   }
   ```

3. `scripts/upload.sh advent-2026`. No commit needed: data and media only live in the bucket.

The door positions are hand-measured on this artwork (`DOORS` in the page);
new artwork needs them re-measured with `?debug`.

## Next

- Organisers drop files in a shared Drive folder (or a Sheet) and a scheduled
  GitHub Action syncs them to the bucket and updates the data, so nobody edits
  JSON.
