# Proposal: an upload and update form on the site

_For discussion. Builds on #55 (submissions without a maintainer), #66 (quirks
log) and #71 (publish step)._

## The problem in one line

The organiser has the recordings (WhatsApp files, on a phone) and the text, but
putting them on the page still needs a laptop, `gcloud`, or a GitHub account and a
public share link. Day 19's entry needed a laptop for exactly this reason (#66).

## What it looks like for the organiser

**Once:** open `ukuleletuesday.github.io/mixtape/put/`, tap **Sign in with
Google** (any Google account: Gmail is fine), add it to the home screen.

**Each entry** (about a minute, all on the phone):

1. The page shows the month as a grid: each day empty, in preview, or live,
   with its title.
2. Tap a day. Pick the recording straight from the phone (the WhatsApp video or
   voice note in the gallery or Files), or paste a YouTube link.
3. Fill in title, performer, the organiser's post and the performer's message.
4. Tap **Put in preview**. A progress bar while it uploads, then "encoding…",
   then the day's preview opens inline, as everyone will see it.
5. Tap **Make live** (or let doors go live on their date, if #71 option 1 is
   picked).

**Updating** is the same screen: tap a filled day and the form opens with its
text. Fix a typo and save without re-uploading the recording; attach a new file
only to replace it. **Moving** an entry to another day is one more button.

No file names to get right, no links to share, no JSON, no GitHub account.

## How it works

```
 organiser's phone                         Google Cloud (ukulele-tuesday-website)
 ─────────────────                         ──────────────────────────────────────
 site/put/ (GitHub Pages, static)
   │ 1. Sign in with Google → ID token (scopes: openid email only)
   │ 2. POST /uploads  ───────────────────▶ mixtape-api (Cloud Run)
   │                                          verifies the ID token, checks the
   │                                          email is an editor, returns a
   │ ◀──── signed resumable upload URL ───── 15-minute URL for one new object
   │ 3. PUT the file ─────────────────────▶ gs://ut-mixtape-inbox/<random id>
   │                                          (private bucket, deleted after 7 days)
   │ 4. POST /entries {day, upload id, text} ▶ mixtape-api: validates, starts
   │                                          the encode job
   │                                        mixtape-put (Cloud Run job)
   │                                          = scripts/mixtape put, unchanged
   │                                          logic: ffmpeg, cover, writes
   │                                          media/ and data/preview.json
   │                                          in gs://ut-mixtape
   │ 5. polls preview.json, shows the entry
```

- **The page** stays static on GitHub Pages, in the same design system as the
  rest of the site. It holds no secret: the OAuth client ID is public by design.
- **mixtape-api** is a small Python service (~150 lines): `POST /uploads`,
  `POST /entries`, `POST /publish`, `POST /move`. It does no media work itself.
- **mixtape-put** is the existing `scripts/mixtape` in a container with ffmpeg.
  The same engine the command line and the GitHub Actions forms already use, so
  there is still one way an entry gets written. Running it as a job means a phone
  going to sleep mid-encode doesn't matter.
- Recordings go **straight from the phone to the bucket**, not through the API
  (Cloud Run caps request bodies at 32 MiB; phone videos are often bigger), and
  resumably, so a flaky mobile connection picks up where it stopped.

## Other challenges

Built for Advent now, and only Advent. We can't guess the quirks of Paddy's Day
or Valentine's yet, so the form doesn't try to cover them. It just doesn't shut
them out:

- The challenge is a parameter everywhere: in the API calls, the bucket paths
  and the editors list.
- Advent's shape is Advent's, not the form's. 24 doors, one entry per day, a
  door per date in December: other challenges may have no days, a single day
  with many entries, or something else. So the API and the job refer to "an
  entry of a challenge", not "day N": for Advent the entry's key happens to be
  its day number. No 24, no December and no one-per-day rule outside Advent's
  own picker and page.
- The day picker is the only Advent-shaped part of the form. A later challenge
  that isn't a calendar replaces that part, and takes whatever else it needs
  (a list instead of days, several entries a day, per-challenge editors,
  closing dates) when we get there.
- Already day-shaped today, and left alone here: `scripts/mixtape` (entries
  keyed by day number, one per day) and the data format (`"days": {"19": …}`).
  The form adds no new day assumptions on top; the first challenge that isn't
  one-entry-per-day generalises those too.

## Security

The question is who can change the page, and what they could do with it.

| Risk | How it's handled |
|---|---|
| A stranger finds the API | Every call needs a Google ID token for our client ID (signature, `aud`, `iss`, expiry, `email_verified` checked with `google-auth`) **and** an email on the editors list. Anything else is a 403 before any work. CORS allows only `ukuleletuesday.github.io`. |
| Cross-site request forgery | The token travels in an `Authorization` header, never a cookie, so another site can't make the browser send it. |
| Secrets leaking from a public repo | There are none. No API keys, no service-account key files: the API signs upload URLs through IAM (`signBlob`), and the job runs as its own service account. |
| Editors' emails in a public repo | The list lives in Secret Manager, set by hand, not in either repo. |
| An editor's Google account is taken over | It can only do what the form does: put, move or publish an entry. Entries land in preview by default. The bucket's soft delete (7 days) and object versioning on `data/` let us roll back. Removing the email from the list cuts access at once. |
| A crafted media file | Only the re-encoded output is ever served; the original stays in the private inbox and is deleted. ffmpeg runs in the job's sandbox, whose service account can write only `ut-mixtape`. Size cap (500 MB) on the signed URL, duration cap and `ffprobe` check before encoding. |
| Script injection through the text fields | Server-side validation: length limits, plain text only, links must be `https://` (the page escapes text, but would accept a `javascript:` link today). |
| Someone runs up the bill | Cloud Run max instances 2, request and job timeouts; unauthenticated calls cost a token check. |
| Two writers at once (form, GitHub Actions, laptop) | `data/*.json` uploads use a generation precondition (`ifGenerationMatch`): a stale writer fails and retries instead of overwriting. Fixes the same risk for the existing paths too. |
| Uploads lingering | Private inbox bucket, no public access, lifecycle rule deletes everything after 7 days; the job deletes its upload when done. |

The one new public surface is an endpoint that refuses everyone not on the list.
That is the same kind of boundary as today's GitHub Actions forms (refuse
everyone without write access to the repo), with a lower bar for the people
who are on it.

**Why not a shared secret link** (e.g. `put/?key=…`)? It gets forwarded in
WhatsApp, can't be revoked per person, and doesn't say who changed what.

**Why Google sign-in rather than GitHub?** The organiser has a Google account
already; a GitHub account with write access to the repo is exactly the friction
we're removing.

## What changes where

**UkuleleTuesday/infrastructure** (`mixtape.tf`), roughly 80 lines:
- bucket `ut-mixtape-inbox`: private, uniform access, 7-day delete, CORS `PUT`
  from the Pages origin
- service accounts `mixtape-api` (token creator on itself, object creator on
  the inbox, `run.jobs.run` on the job) and `mixtape-put` (read inbox, write
  `ut-mixtape`, Vertex AI for covers)
- Cloud Run service and job, Artifact Registry repo, Secret Manager secret for
  the editors list
- `allUsers` may invoke the API: carries the `public-access=allowed` tag, like
  the bucket, since the org's domain restriction would block it otherwise
- an OAuth client (web, `openid email`, External; non-sensitive scopes, so no
  Google verification): created once in the console, its ID goes in the page

**UkuleleTuesday/mixtape:**
- `site/put/index.html`: the form (noindex, like the other pages)
- `api/`: the service and its Dockerfile; the job image is `scripts/mixtape` +
  ffmpeg
- `scripts/mixtape`: accept a `gs://` source; `put --keep-media` to change only
  the text (fixes the "re-encodes on every put" quirk); a `move` command;
  generation preconditions on data uploads
- a workflow that builds and deploys both images on push to `main` (the
  existing `mixtape-deploy` identity, plus Cloud Run deploy rights)

## Rollout

1. `scripts/mixtape` changes, with tests: useful on their own.
2. Infrastructure, API and job, tried with `curl` and a test challenge folder.
3. The page, checked on a real phone with a real WhatsApp video.
4. The organiser uses it for a few days with a maintainer watching; quirks go
   in #66.
5. Keep the GitHub Actions forms as the fallback.

## Alternatives considered

- **Drive folder as the inbox** (#55 option d): no new page, but the day lives in
  a file name and the text in a separate sheet, and there's no feedback when
  something goes wrong (a typo in a name just means nothing happens). Moving an
  entry is a rename. Needs polling, so a scheduler too.
- **Google Form with file upload:** familiar and nothing to host, but it can't
  show what's on each day, can't edit an entry's text without a new submission,
  and still needs a poller or Apps Script glue to reach the bucket.
- **Uploading with the editor's own Google Cloud credentials** (no API at all,
  only IAM): the tightest model, but asks for a Cloud Storage scope that Google
  shows as a scary consent screen, and needs every editor to have a
  `ukuleletuesday.ie` account. Worth it only if they all do.
- **Today's GitHub Actions forms:** stay as the fallback; they need a GitHub
  account and a public share link, which is the friction this removes.

## Open questions

1. **Who are the editors?** The organiser plus one or two helpers? Do they have
   `ukuleletuesday.ie` accounts or personal Gmail? (Gmail works with this design;
   all-`ukuleletuesday.ie` would make the no-API alternative possible.)
2. **#71:** if doors go live on their own date, the form needs no **Make live**
   button and the organiser has one step less.
3. **Covers:** generate automatically for audio entries, with a "regenerate"
   button?
4. **Performers submitting themselves** is out of scope here: it needs consent
   capture, abuse protection and moderation, and is better as a step after this.
