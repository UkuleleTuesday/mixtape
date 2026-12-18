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
  mixtape                    put or replace a day's entry, publish it, encode (uv script)
  upload.sh                  upload a challenge's whole data/ and media/ to the bucket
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

## Tests

`tests/mixtape/` tests `scripts/mixtape` end to end, as it's really run, in a
throwaway copy of the repo against a fake bucket (no Google Cloud access
needed). Run them with `uvx pytest tests/mixtape` (needs uv and ffmpeg).
`.github/workflows/tests.yml` runs them on every PR and push to main that
touches `scripts/` or the tests.

## Lighthouse

`.github/workflows/lighthouse.yml` audits the home, Advent and design pages
(performance, accessibility, best practices) on every PR and push to main that
touches `site/`. It posts the scores as a PR comment and in the run summary.
It's informational only and never blocks a merge. The calendar is served with
made-up entries from `tests/lighthouse/`, since real submissions aren't in git.

## Deploying

- **Pages:** pushing `site/` to `main` runs `.github/workflows/pages.yml`.
- **Submissions:** `scripts/mixtape` (below), with gcloud signed in to an
  account that can write to the bucket (e.g. your ukuleletuesday.ie account).
  `scripts/upload.sh advent-2026` uploads your whole local `data/` and
  `media/`, overwriting the bucket's: fetch the live data first, or you'll
  undo other people's changes:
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

## Putting or replacing a day's entry

This is the flow for adding a day, or replacing one, with `scripts/mixtape`.
You need [uv](https://docs.astral.sh/uv/) (it fetches the script's Python
dependencies by itself), ffmpeg, and gcloud signed in with write access to
the bucket (`gcloud auth login` with your ukuleletuesday.ie account).
`scripts/mixtape --help` lists the commands, and `--help` after one explains
it.

1. **Put it in preview.** Give the recording (the file from WhatsApp) or a
   YouTube link, and the words to show, copied word for word:

   ```sh
   scripts/mixtape put advent-2026 19 "<file or YouTube link>" \
     --title "Song title" --by "Performer(s)" \
     --message "The organiser's post" --note "The performer's message"
   ```

   No title? Use the performer's name as `--title` and leave out `--by`.
   `--note` is optional. `--link URL` adds another place to hear it. `--cover`
   generates a pixel-art cover (see Covers). It's optional: if it fails, the
   entry goes up without one.

2. **Check it** on your phone, after a minute:
   <https://ukuleletuesday.github.io/mixtape/advent-2026/?preview#day-19>.
   Without `?preview` nobody sees it yet. To fix something, run `put` again:
   it replaces that day's preview.

3. **Make it live:** `scripts/mixtape publish advent-2026 19`. It can go live
   early: the door still only opens on its own day.

`put` always fetches the bucket's data first and uploads only what it changed,
so it never overwrites anyone else's changes. Replacing an entry? It prints
the old entry's files that nothing uses any more, with the command to delete
them (for opt-outs). `put --live` skips the preview. No commit needed: data
and media only live in the bucket.

### Preview mode

Everyone sees the calendar as before. With `?preview` in the page's address,
it also shows the entries in `data/preview.json`: each has a PREVIEW tag on
its door and in its header, and opens whatever the date. A preview entry for
a day that's already live replaces it there, so a fix can be checked too.
Nothing you open in preview mode is remembered as opened. `preview.json` is as
private as `submissions.json`: not listed, but anyone with the flag can see it.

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

Fetch the live data before editing, and see the warning about `upload.sh`
under Deploying.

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

With `--preview`, the days that aren't live yet go to `preview.json`, to
check before `scripts/mixtape publish` makes them live.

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
