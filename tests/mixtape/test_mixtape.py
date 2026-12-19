"""scripts/mixtape, end to end against a fake bucket (see conftest.py)."""
import json
import re
import subprocess

URL = "https://youtu.be/abcdefghijk"


def src(entry):
    return entry["media"][0]["src"]


# --- put ---------------------------------------------------------------------

def test_put_goes_to_preview_and_leaves_live_alone(repo, media):
    res = repo.run("put", "advent-2026", 19, media["song"], "--title", "Song", "--by", "Perf",
                   "--message", "ADVENT DAY 19", "--note", "Hi!")
    entry = repo.bucket_json("preview.json")["days"]["19"]
    assert entry == {"title": "Song", "by": "Perf", "message": "ADVENT DAY 19", "note": "Hi!",
                     "media": [{"type": "audio", "src": src(entry)}]}
    assert re.fullmatch(r"media/day19-[0-9a-f]{8}\.m4a", src(entry))
    assert repo.bucket_json("submissions.json")["days"].keys() == {"1", "2"}
    assert repo.uploads() == [src(entry), "data/preview.json"]  # only what changed
    assert "?preview#day-19" in res.stdout
    assert "mixtape publish advent-2026 19" in res.stdout


def test_put_never_uploads_a_stale_local_copy(repo, media):
    data = repo.local / "data"
    data.mkdir()
    (data / "submissions.json").write_text('{"year": 2026, "days": {"1": {"title": "STALE"}}}')
    (data / "preview.json").write_text('{"year": 2026, "days": {"9": {"title": "STALE"}}}')
    repo.run("put", "advent-2026", 19, media["song"], "--title", "Song", "--by", "Perf")
    assert repo.bucket_json("submissions.json")["days"]["1"]["title"] == "One"
    assert repo.bucket_json("preview.json")["days"].keys() == {"19"}


def test_put_again_replaces_the_preview_and_names_the_unused_file(repo, media):
    repo.run("put", "advent-2026", 19, media["song"], "--title", "First", "--by", "Perf")
    first = src(repo.bucket_json("preview.json")["days"]["19"])
    res = repo.run("put", "advent-2026", 19, media["song2"], "--title", "Second", "--by", "Perf")
    entry = repo.bucket_json("preview.json")["days"]["19"]
    assert entry["title"] == "Second"
    assert src(entry) != first  # a new name, so no browser plays the cached old one
    assert "was in preview: First (replacing it)" in res.stdout
    assert f"gcloud storage rm gs://ut-mixtape/advent-2026/{first}" in res.stdout


def test_put_video_live_with_links(repo, media):
    res = repo.run("put", "advent-2026", 20, media["video"], "--title", "Vid", "--by", "Perf", "--live",
                   "--link", "https://on.soundcloud.com/x", "--link", "https://example.com/y")
    entry = repo.bucket_json("submissions.json")["days"]["20"]
    name = src(entry)[:-len(".mp4")]
    assert entry["media"] == [{"type": "video", "src": f"{name}.mp4", "poster": f"{name}.jpg"}]
    assert entry["links"] == [{"label": "Also on SoundCloud", "href": "https://on.soundcloud.com/x"},
                              {"label": "Link", "href": "https://example.com/y"}]
    assert {f"{name[len('media/'):]}.mp4", f"{name[len('media/'):]}.jpg"} <= set(repo.bucket_media())
    assert repo.bucket_json("preview.json") is None  # never touched
    assert "is live" in res.stdout


def test_put_youtube_over_a_live_day_keeps_it_live_until_published(repo):
    res = repo.run("put", "advent-2026", 2, URL, "--title", "Fixed", "--by", "Perf")
    assert repo.bucket_json("preview.json")["days"]["2"]["media"] == [{"type": "youtube", "src": URL}]
    assert repo.bucket_json("submissions.json")["days"]["2"]["title"] == "Two"
    assert "it stays live until you publish this one" in res.stdout
    assert repo.uploads() == ["data/preview.json"]  # no media for a YouTube link


def test_put_live_drops_that_days_preview(repo, media):
    repo.run("put", "advent-2026", 19, media["song"], "--title", "Draft", "--by", "Perf")
    repo.run("put", "advent-2026", 19, media["song2"], "--title", "Final", "--by", "Perf", "--live")
    assert repo.bucket_json("submissions.json")["days"]["19"]["title"] == "Final"
    assert "19" not in repo.bucket_json("preview.json")["days"]


def test_put_live_over_a_live_day_names_its_unused_files(repo, media):
    res = repo.run("put", "advent-2026", 1, media["song"], "--title", "New one", "--by", "Perf", "--live")
    assert repo.bucket_json("submissions.json")["days"]["1"]["title"] == "New one"
    assert "gcloud storage rm gs://ut-mixtape/advent-2026/media/day01.m4a" in res.stdout


def test_put_with_a_cover(repo, media):
    # a stand-in covers.py: records a cover for the day, as the real one does
    covers = repo.scripts / "covers.py"
    covers.write_text(f"""#!{__import__('sys').executable}
import json, sys
from pathlib import Path
base = Path(__file__).resolve().parent.parent / "site" / sys.argv[1]
(base / "media" / "day19-cover-abc.webp").write_bytes(b"cover")
data = json.loads((base / "data" / "preview.json").read_text())
data["days"][sys.argv[3]]["cover"] = "media/day19-cover-abc.webp"
(base / "data" / "preview.json").write_text(json.dumps(data))
""")
    covers.chmod(0o755)
    repo.run("put", "advent-2026", 19, media["song"], "--title", "Song", "--by", "Perf", "--cover")
    assert repo.bucket_json("preview.json")["days"]["19"]["cover"] == "media/day19-cover-abc.webp"
    assert "day19-cover-abc.webp" in repo.bucket_media()


def test_put_carries_on_when_the_cover_fails(repo, media):
    covers = repo.scripts / "covers.py"
    covers.write_text("#!/bin/sh\nexit 1\n")
    covers.chmod(0o755)
    res = repo.run("put", "advent-2026", 19, media["song"], "--title", "Song", "--by", "Perf", "--cover")
    assert "cover" not in repo.bucket_json("preview.json")["days"]["19"]
    assert "carrying on without one" in res.stderr


def test_put_from_a_download_link(repo, media, server):
    repo.run("put", "advent-2026", 19, f"{server}/song.wav", "--title", "Linked", "--by", "Perf")
    entry = repo.bucket_json("preview.json")["days"]["19"]
    assert re.fullmatch(r"media/day19-[0-9a-f]{8}\.m4a", src(entry))
    assert src(entry)[len("media/"):] in repo.bucket_media()


def test_put_refuses_a_link_to_a_web_page(repo, server):
    res = repo.run("put", "advent-2026", 19, f"{server}/page.html", "--title", "x", "--by", "Perf", ok=False)
    assert "gives a web page, not a file" in res.stderr
    assert repo.uploads() == []


def test_share_links_become_download_links(repo):
    code = ("import importlib.machinery as m, importlib.util as u, sys; l = m.SourceFileLoader('mixtape', sys.argv[1]); "
            "mod = u.module_from_spec(u.spec_from_loader('mixtape', l)); l.exec_module(mod); "
            "[print(mod.direct_url(x)) for x in sys.argv[2:]]")
    out = subprocess.run(["uv", "run", "-q", "--with", "typer", "python", "-c", code, str(repo.scripts / "mixtape"),
                          "https://drive.google.com/file/d/1AbC-d_E/view?usp=sharing",
                          "https://drive.google.com/open?id=XYZ",
                          "https://www.dropbox.com/s/x/a.m4a?dl=0",
                          "https://example.com/a.mp3"], check=True, capture_output=True, text=True).stdout.split()
    assert out == ["https://drive.usercontent.google.com/download?id=1AbC-d_E&export=download&confirm=t",
                   "https://drive.usercontent.google.com/download?id=XYZ&export=download&confirm=t",
                   "https://www.dropbox.com/s/x/a.m4a?dl=1",
                   "https://example.com/a.mp3"]


def test_put_refuses_bad_input(repo, media):
    assert "not a file or a link" in repo.run("put", "advent-2026", 5, "/nope.wav", "--title", "x", "--by", "Perf", ok=False).stderr
    assert "no challenge" in repo.run("put", "nope-2026", 5, media["song"], "--title", "x", "--by", "Perf", ok=False).stderr
    assert "--by" in repo.run("put", "advent-2026", 5, media["song"], ok=False).stderr
    assert repo.uploads() == []


# --- publish -----------------------------------------------------------------

def test_publish_makes_preview_entries_live(repo, media):
    repo.run("put", "advent-2026", 19, media["song"], "--title", "Nineteen", "--by", "Perf")
    repo.run("put", "advent-2026", 2, URL, "--title", "Fixed", "--by", "Perf")
    repo.reset_log()
    res = repo.run("publish", "advent-2026", 2, 19)
    live = repo.bucket_json("submissions.json")["days"]
    assert live["19"]["title"] == "Nineteen"
    assert live["2"]["title"] == "Fixed"
    assert list(live) == ["1", "2", "19"]  # kept in day order
    assert repo.bucket_json("preview.json")["days"] == {}
    assert sorted(repo.uploads()) == ["data/preview.json", "data/submissions.json"]
    assert "day 2: Fixed (replaces the live entry)" in res.stdout
    assert "gcloud storage rm gs://ut-mixtape/advent-2026/media/day02.m4a" in res.stdout


def test_publish_all(repo, media):
    repo.run("put", "advent-2026", 19, media["song"], "--title", "A", "--by", "Perf")
    repo.run("put", "advent-2026", 20, URL, "--title", "B", "--by", "Perf")
    repo.run("publish", "advent-2026", "--all")
    assert {"19", "20"} <= repo.bucket_json("submissions.json")["days"].keys()


def test_publish_refuses_bad_input(repo):
    assert "give the days" in repo.run("publish", "advent-2026", ok=False).stderr
    assert "give the days" in repo.run("publish", "advent-2026", 3, "--all", ok=False).stderr
    assert "nothing in preview" in repo.run("publish", "advent-2026", "--all", ok=False).stderr
    assert "not in preview: day 7" in repo.run("publish", "advent-2026", 7, ok=False).stderr
    assert repo.bucket_json("submissions.json")["days"].keys() == {"1", "2"}


# --- encode ------------------------------------------------------------------

def codecs(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name", "-of", "csv=p=0", str(path)],
                         check=True, capture_output=True, text=True).stdout
    return out.split()


def test_encode_audio_and_video(repo, media):
    repo.run("encode", media["song"], "advent-2026", "day15")
    repo.run("encode", media["video"], "advent-2026", "day16")
    out = repo.local / "media"
    assert codecs(out / "day15.m4a") == ["aac"]
    assert codecs(out / "day16.mp4") == ["h264", "aac"]
    assert (out / "day16.jpg").read_bytes()[:2] == b"\xff\xd8"  # a JPEG poster
    assert repo.uploads() == []  # encode alone uploads nothing


def test_help_lists_the_commands(repo):
    out = repo.run("--help").stdout
    for command in ("put", "encode", "publish"):
        assert re.search(rf"^\s+{command}\s", out, re.M), out
