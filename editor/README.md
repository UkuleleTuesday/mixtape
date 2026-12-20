# Advent organiser

From the repository root with ffmpeg and uv installed, run
`uv run --with-requirements editor/requirements.txt python -m editor.app`.
Open http://127.0.0.1:3030/put/ on that computer. This is an isolated rehearsal.
It needs no Google account and discards its temporary files on exit.

Add a recording to the unscheduled list or tap a day. Choose a file or paste
a YouTube link, then **Publish** to save and publish in one step, or **Save draft**
to preview it first. Leave the tab open during encoding.
Move swaps two occupied draft slots. Published dates stay fixed. To correct
a published entry, edit it and publish again. Confirm permission
before publishing. Publishing puts the files and listing online immediately.
The public calendar opens the door on its Dublin date.

## Staging and live

The service publishes to the bucket in its `PUBLIC_BUCKET` setting, which
Terraform sets from the module's `calendar_bucket` variable. By default that
is a private staging bucket with an empty calendar: publishing there reaches
no listener, so use synthetic recordings. The public listener site stays on
Pages.

To go live, set `calendar_bucket` to `ut-mixtape` in the infrastructure
repository. Terraform grants the runtime access and the service then
publishes to the listener calendar, which must already exist.

[Infrastructure PR 59](https://github.com/UkuleleTuesday/infrastructure/pull/59)
provisions the Cloud Run service, storage, permissions, Secret Manager and
Artifact Registry. Merge infrastructure first and wait for Terraform Apply.
The service starts with a Google sample image and empty settings.

[Deploy organiser](../.github/workflows/editor.yml) releases the
editor on pushes to main that affect it. It uses the existing
`GCP_WIF_PROVIDER` and deploy account, pushes the container and updates the
image by digest. The action checks practice mode is off and unauthenticated
calendar reads return 403. The action summary gives the HTTPS origin.
The editor stays closed until sign-in is configured.

## Organiser access

Register that origin on a Google **Web application** OAuth client. The
editor needs the client ID only. Under [Mixtape Actions secrets](https://github.com/UkuleleTuesday/mixtape/settings/secrets/actions)
set `MIXTAPE_ORGANISER_SETTINGS` to the complete list with this structure.

```json
{
  "client_id": "123-example.apps.googleusercontent.com",
  "editors": {
    "advent-2026": {
      "organiser@example.org": {"from": "2026-11-15", "through": "2026-12-27"}
    }
  }
}
```

Use lowercase Google emails. Everyone listed can upload, edit, rearrange
and publish for that challenge. Both dates are inclusive in Dublin.
Remove an email to revoke access early. Keep the actual list out of Git.

After changing the secret, run **Actions → Deploy organiser → Run workflow**
on main with **Refresh settings** checked. It validates the list, generates
a session key and adds a new secret version. This signs out existing sessions.
Ordinary image releases leave the settings alone.

The service checks grants on each API request. Previously issued private
playback links last up to 15 minutes, capped at the scheduled access end.
An existing upload URL can finish writing its one inbox file, but the
editor checks access again before saving or publishing.

Run tests with
`uv run --with pytest --with-requirements editor/requirements.txt python -m pytest editor tests/mixtape`.
