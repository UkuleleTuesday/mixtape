# Advent organiser

From the repository root with ffmpeg and uv installed, run
`uv run --with-requirements editor/requirements.txt python -m editor.app`.
Open http://127.0.0.1:3030/put/ on that computer. This is an isolated rehearsal.
It needs no Google account and discards its temporary files on exit.

Add a recording to the unscheduled list or tap a day. Choose a file or paste
a YouTube link, save, then preview. Leave the tab open during encoding.
Move swaps two occupied draft slots. Published dates stay fixed. To correct
a published entry, save a new draft and publish again. Confirm permission
before publishing. Publishing puts the files and listing online immediately.
The public calendar opens the door on its Dublin date.

## Cloud Run setup for a pilot

Build from the repository root with `docker build -f editor/Dockerfile .`.
Serve the editor and API together on their own HTTPS origin at /put/.
Keep the listener site on Pages. Use one instance, concurrency 1, 4 GiB
memory and a 600 second timeout. The single worker serialises edits and
encodes in the request. An interrupted upload must be retried.

- Register the service origin with a Google web OAuth client. Set CLIENT_ID,
  EDITORS (comma-separated Google emails) and a strong random SESSION_KEY
  shared across revisions. Supply the last two through Secret Manager.
- Set INBOX to a separate private bucket name. Allow PUT from the editor
  origin in bucket CORS. Expire only the incoming/ prefix after seven days.
  Give the runtime identity object access to this bucket, permission to sign
  blobs as itself for playback, and read/create/overwrite access to the
  advent-2026 prefix in ut-mixtape. Set COVERS=1 with Vertex AI permissions
  for optional audio artwork.
- Use a staging project with synthetic recordings before
  switching on production writes. Set PUBLIC_BUCKET to the staging bucket.
  Check sign-in, a real phone upload, preview playback and publication.
- Keep the CLI and Actions idle during edits. The editor checks object
  generations but publishing updates two objects separately. If interrupted
  after the live update, refresh and check the remaining draft before retrying.
  The existing public preview.json workflow is separate.
- For a takedown follow the main README, also removing any matching private
  draft from advent-2026/drafts.json and associated private and incoming files.
  Replaced files are retained until manually removed.

### Pilot deploy

Run `editor/deploy-pilot.sh` from a signed-in machine with Docker configured
for Artifact Registry. It builds and pushes an amd64 image and deploys
`mixtape-editor-pilot`. Set PROJECT, CLIENT_ID, INBOX and PUBLIC_BUCKET.
REGION defaults to europe-west1 and REPOSITORY to mixtape. Use an existing
Docker repository, two separate pilot buckets, and a private inbox with
public access prevention enforced. Seed the pilot calendar with
`{"year":2026,"days":{}}` in `advent-2026/data/submissions.json`.

The runtime identity is `mixtape-editor-pilot@PROJECT.iam.gserviceaccount.com`.
Grant it the permissions above for the pilot buckets only and access to
Secret Manager secrets `mixtape-pilot-editors` and `mixtape-pilot-session`.
Use the returned HTTPS origin in the OAuth client and inbox CORS. The script
leaves service invocation permissions to the project administrator. Browser
sign-in requires the sign-in page to be reachable before Google login.
The deployment script refuses the live bucket. No deploy runs on merge.

Run the suite from the repository root with
`uv run --with pytest --with-requirements editor/requirements.txt python -m pytest editor tests/mixtape`.
