from types import SimpleNamespace
from editor import app as editor

HEADERS = {"X-Mixtape": "editor"}


def test_requires_login(monkeypatch):
    monkeypatch.setenv("EDITORS", "organiser@example.org")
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
        assert change("save", day, title=day, youtube="https://youtu.be/0123456789A").status_code == 200
    assert change("publish", "1", version=version).status_code == 409
    assert change("move", "1", target="2").status_code == 200
    assert state()["drafts"]["1"]["title"] == "2"
    assert not state()["live"]
    assert change("publish", "2").status_code == 200
    assert change("save", "2", title="Correction").status_code == 200
    assert state()["drafts"]["2"]["media"] == state()["live"]["2"]["media"]
    assert state()["live"]["2"]["title"] == "1"
    assert change("move", "1", target="2").status_code == 400
