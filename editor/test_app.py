import json
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from editor import app as editor
from editor.settings import prepare

HEADERS = {"X-Mixtape": "editor"}


@pytest.fixture
def grants(tmp_path, monkeypatch):
    file = tmp_path / "settings.json"
    file.write_text(json.dumps({"client_id": "client.example", "editors": {"advent-2026": {
        "organiser@example.org": {"from": "2026-11-15", "through": "2026-12-27"}
    }}}))
    monkeypatch.setattr(editor, "SETTINGS", file)
    monkeypatch.setattr(editor, "now", lambda: datetime(2026, 12, 19, tzinfo=timezone.utc))
    monkeypatch.setitem(editor.app.config, "SECRET_KEY", "local-test")
    return file


def test_requires_login():
    assert editor.app.test_client().get("/api/calendar").status_code == 403


def test_draft_swap_and_publish(tmp_path, monkeypatch):
    monkeypatch.setattr(editor, "demo", True)
    monkeypatch.setattr(editor, "sandbox", SimpleNamespace(name=tmp_path), raising=False)
    client = editor.app.test_client()

    def state():
        return client.get("/api/calendar").json

    def change(action, day, **kwargs):
        data = dict(action=action, day=day, version=state()["version"])
        return client.post("/api/change", headers=HEADERS, json=data | kwargs)

    version = state()["version"]
    for day in ("1", "2"):
        assert change("save", day, title=day, by="Perf", youtube="https://youtu.be/0123456789A").status_code == 200
    assert change("publish", "1", version=version).status_code == 409
    assert change("move", "1", target="2").status_code == 200
    assert state()["drafts"]["1"]["title"] == "2"
    assert not state()["live"]
    assert change("publish", "2").status_code == 200
    assert change("save", "2", title="Correction", by="Perf").status_code == 200
    assert change("save", "3", title="", by="Perf", youtube="https://youtu.be/0123456789A").status_code == 200
    assert change("save", "4", title="Song", by="", youtube="https://youtu.be/0123456789A").status_code == 400
    assert state()["drafts"]["2"]["media"] == state()["live"]["2"]["media"]
    assert state()["live"]["2"]["title"] == "1"
    assert change("move", "1", target="2").status_code == 400


def test_google_session_and_upload(monkeypatch, grants):
    monkeypatch.setenv("INBOX", "isolated-inbox")
    monkeypatch.setenv("PUBLIC_BUCKET", "isolated-staging")
    client = editor.app.test_client()
    verify = Mock()
    monkeypatch.setattr(editor, "verify_oauth2_token", verify)
    auth = {"token": "test-token"}
    assert client.post("/login", json=auth).status_code == 403
    verify.side_effect = ValueError()
    assert client.post("/login", json=auth, headers=HEADERS).status_code == 403
    verify.side_effect = None
    verify.return_value = {"email": "organiser@example.org", "email_verified": False}
    assert client.post("/login", json=auth, headers=HEADERS).status_code == 403
    verify.return_value = {"email": "outsider@example.org", "email_verified": True}
    assert client.post("/login", json=auth, headers=HEADERS).status_code == 403
    assert client.get("/api/calendar").status_code == 403
    verify.return_value = {"email": "Organiser@example.org", "email_verified": True}
    assert client.post("/login", json=auth, headers=HEADERS).status_code == 200
    assert verify.call_args.args[2] == "client.example"

    cloud = Mock()
    monkeypatch.setattr(editor.storage, "Client", lambda: cloud)
    blob = cloud.bucket.return_value.blob.return_value
    blob.create_resumable_upload_session.return_value = "https://example.org/upload"
    headers = dict(HEADERS, Origin="https://editor.example.org")
    assert client.post("/api/upload", json={"size": editor.LIMIT + 1}, headers=headers).status_code == 413
    res = client.post("/api/upload", json={"size": 500}, headers=headers)
    assert res.status_code == 200
    cloud.bucket.assert_called_once_with("isolated-inbox")
    cloud.bucket.return_value.blob.assert_called_once_with("incoming/" + res.json["id"])
    blob.create_resumable_upload_session.assert_called_once_with(
        content_type="application/octet-stream", size=500, origin=headers["Origin"], if_generation_match=0)
    monkeypatch.setenv("INBOX", "isolated-staging")
    assert client.post("/api/upload", json={"size": 1}, headers=headers).status_code == 503
    client.post("/login", json={}, headers=HEADERS)
    assert client.get("/api/calendar").status_code == 403


def test_private_draft_until_publication(monkeypatch, grants):
    client = editor.app.test_client()
    with client.session_transaction() as session:
        session["email"] = "organiser@example.org"

    inbox, public = Mock(), Mock()
    monkeypatch.setattr(editor, "bucket", lambda private: inbox if private else public)
    path = "media/" + "a" * 32 + ".m4a"
    draft = {"days": {"3": {"title": "Snow", "media": [{"type": "audio", "src": path}]}}}
    for store, data, version in ((inbox, draft, 5), (public, {"year": 2026, "days": {}}, 1)):
        obj = store.get_blob.return_value
        obj.generation = version
        obj.download_as_bytes.return_value = json.dumps(data).encode()
    public.blob.return_value.exists.return_value = False
    state = client.get("/api/calendar").json
    assert not state["live"] and state["drafts"]["3"]["title"] == "Snow"
    public.blob.assert_not_called()
    publish = {"action": "publish", "day": "3", "version": state["version"]}
    assert client.post("/api/change", headers=HEADERS, json=publish).status_code == 200
    inbox.copy_blob.assert_called_once_with(inbox.blob.return_value, public,
                                            editor.CHALLENGE + "/" + path, if_generation_match=0)
    published = public.blob.return_value.upload_from_string.call_args
    assert json.loads(published.args[0])["days"] == draft["days"]
    assert published.kwargs["if_generation_match"] == 1
    assert inbox.blob.return_value.upload_from_string.call_args.kwargs["if_generation_match"] == 5


def signed_in_client():
    client = editor.app.test_client()
    with client.session_transaction() as session:
        session["email"] = "organiser@example.org"
    return client


@pytest.mark.parametrize("instant, expected", [
    ("2026-11-14T23:59:59", 403),
    ("2026-11-15T00:00:00", 200),
    ("2026-12-27T23:59:59", 200),
    ("2026-12-28T00:00:00", 403),
])
def test_access_dates_at_login(monkeypatch, grants, instant, expected):
    monkeypatch.setattr(editor, "now", lambda: datetime.fromisoformat(instant).replace(tzinfo=timezone.utc))
    verify = Mock(return_value={"email": "organiser@example.org", "email_verified": True})
    monkeypatch.setattr(editor, "verify_oauth2_token", verify)
    response = editor.app.test_client().post("/login", headers=HEADERS, json={"token": "token"})
    assert response.status_code == expected


def test_expiry_with_an_open_phone_and_signed_preview(monkeypatch, grants):
    client = signed_in_client()
    bucket = Mock()
    sign = bucket.blob.return_value.generate_signed_url
    sign.return_value = "https://example.org/preview"
    monkeypatch.setattr(editor, "bucket", lambda private: bucket)
    monkeypatch.setattr("google.auth.default", Mock(return_value=(Mock(), "test-project")))
    midnight = datetime(2026, 12, 28, tzinfo=timezone.utc)
    monkeypatch.setattr(editor, "now", lambda: midnight - editor.timedelta(minutes=3))
    path = "/api/media/" + "a"*32 + ".mp4"
    assert client.get(path).status_code == 302
    assert sign.call_args.kwargs["expiration"] == midnight
    monkeypatch.setattr(editor, "now", lambda: midnight)
    assert client.post("/api/change", headers=HEADERS, json={"action": "publish", "day": "3"}).status_code == 403
    assert client.get(path).status_code == 403
    assert client.post("/api/upload", headers=HEADERS, json={"size": 20}).status_code == 403
    bucket.get_blob.assert_not_called()


@pytest.mark.parametrize("replacement", [
    None, "organiser@example.org", "{}", '{"advent-2026": null}',
    '{"advent-2027":{"organiser@example.org":{"from":"2026-01-01","through":"2027-12-31"}}}',
    '{"advent-2026":{"organiser@example.org":{"from":"2026-01-01"}}}',
    '{"advent-2026":{"organiser@example.org":{"from":"2026-01-01","through":"invalid"}}}',
])
def test_revocation_or_invalid_secret_fails_closed(monkeypatch, grants, replacement):
    client = signed_in_client()
    monkeypatch.setattr(editor, "read", lambda key: ({"days": {}}, "0"))
    assert client.get("/api/calendar").status_code == 200
    if replacement is None:
        grants.unlink()
    else:
        grants.write_text(json.dumps({"editors": json.loads(replacement)}) if replacement.startswith("{") else replacement)
    assert client.get("/api/calendar").status_code == 403


def test_dublin_summer_time(monkeypatch, grants):
    grants.write_text(json.dumps({"editors": {editor.CHALLENGE: {
        "organiser@example.org": {"from": "2026-09-01", "through": "2026-09-30"}
    }}}))
    monkeypatch.setattr(editor, "now", lambda: datetime(2026, 9, 30, 23, tzinfo=timezone.utc))
    assert signed_in_client().get("/api/calendar").status_code == 403


def test_bootstrap_without_signin(monkeypatch, grants):
    grants.write_text("{}")
    monkeypatch.setitem(editor.app.config, "SECRET_KEY", None)
    monkeypatch.setenv("PUBLIC_BUCKET", "isolated-staging")
    client = editor.app.test_client()
    assert client.get("/config").json == {"demo": False, "staging": True, "client": ""}
    assert client.get("/api/calendar").status_code == 403
    assert client.post("/login", headers=HEADERS, json={"token": "test"}).status_code == 403


def test_staging_and_listener_buckets(monkeypatch, grants):
    monkeypatch.setenv("INBOX", "isolated-inbox")
    cloud = Mock()
    cloud.bucket.return_value.get_blob.return_value = None
    monkeypatch.setattr(editor.storage, "Client", lambda: cloud)
    client = signed_in_client()
    # Staging starts with an empty calendar.
    monkeypatch.setenv("PUBLIC_BUCKET", "isolated-staging")
    assert client.get("/config").json["staging"] is True
    state = client.get("/api/calendar").json
    assert state["live"] == state["drafts"] == {}
    assert state["version"] == ["0", "0"]
    # The listener calendar must already exist before publishing to it.
    monkeypatch.setenv("PUBLIC_BUCKET", "ut-mixtape")
    assert client.get("/config").json["staging"] is False
    assert client.get("/api/calendar").status_code == 503
    # The inbox can never be the listener bucket.
    monkeypatch.setenv("INBOX", "ut-mixtape")
    monkeypatch.setenv("PUBLIC_BUCKET", "isolated-staging")
    assert client.get("/api/calendar").status_code == 503


def test_release_settings(grants):
    config = json.loads(grants.read_text())
    config["client_id"] = "123-test.apps.googleusercontent.com"
    prepared = prepare(json.dumps(config))
    assert prepared["editors"] == config["editors"]
    assert prepared["session_key"] != prepare(json.dumps(config))["session_key"]
    grants.write_text(json.dumps(prepared))
    assert editor.app.test_client().get("/config").json.keys() == {"demo", "staging", "client"}
    config["editors"]["advent-2026"]["organiser@example.org"]["through"] = "2024-01-01"
    with pytest.raises(ValueError):
        prepare(json.dumps(config))
