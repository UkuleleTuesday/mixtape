"""Fixtures for testing scripts/mixtape as it's really run (uv run --script),
in a throwaway copy of the repo, against a fake bucket.

Run: uvx pytest tests/mixtape   (needs uv and ffmpeg)
"""
import functools
import http.server
import json
import os
import shutil
import subprocess
import sys
import threading
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
CHALLENGE = "advent-2026"

# A stand-in for `gcloud storage`: gs://X is the folder $FAKE_BUCKET/X. Every
# call is logged to $FAKE_BUCKET/calls.log, so tests can check what was uploaded.
FAKE_GCLOUD = """#!PYTHON
import os, shutil, sys
root = os.environ["FAKE_BUCKET"]
path = lambda p: os.path.join(root, p[5:]) if p.startswith("gs://") else p
args = [a for a in sys.argv[1:] if not a.startswith("--")]
with open(os.path.join(root, "calls.log"), "a") as log:
    log.write(" ".join(args[1:]) + "\\n")
if args[:2] == ["storage", "cp"]:
    os.makedirs(os.path.dirname(path(args[3])), exist_ok=True)
    shutil.copy(path(args[2]), path(args[3]))
elif args[:2] == ["storage", "rsync"]:
    src, dst = path(args[2]), path(args[3])
    if not os.path.isdir(src):
        sys.exit(f"no such folder: {args[2]}")
    if "--delete-unmatched-destination-objects" in sys.argv:
        for f in set(os.listdir(dst)) - set(os.listdir(src)):
            os.remove(os.path.join(dst, f))
    for f in os.listdir(src):
        shutil.copy(os.path.join(src, f), os.path.join(dst, f))
else:
    sys.exit(f"fake gcloud can't do: {sys.argv[1:]}")
"""

LIVE = {
    "year": 2026,
    "days": {
        "1": {"title": "One", "media": [{"type": "audio", "src": "media/day01.m4a"}]},
        "2": {"title": "Two", "media": [{"type": "audio", "src": "media/day02.m4a"}]},
    },
}


class Repo:
    """A throwaway repo (scripts/ and site/<challenge>/) and its fake bucket."""

    def __init__(self, root):
        self.root = root
        self.bucket = root / "bucket"
        self.data = self.bucket / "ut-mixtape" / CHALLENGE / "data"
        self.media = self.bucket / "ut-mixtape" / CHALLENGE / "media"
        self.local = root / "repo" / "site" / CHALLENGE
        self.scripts = root / "repo" / "scripts"

    def run(self, *args, ok=True):
        env = {**os.environ, "FAKE_BUCKET": str(self.bucket), "PATH": f"{self.root / 'bin'}{os.pathsep}{os.environ['PATH']}"}
        res = subprocess.run([str(self.scripts / "mixtape"), *map(str, args)], capture_output=True, text=True, env=env)
        if ok and res.returncode:
            raise AssertionError(f"mixtape {' '.join(map(str, args))} failed:\n{res.stdout}\n{res.stderr}")
        if not ok:
            assert res.returncode, f"expected mixtape {' '.join(map(str, args))} to fail:\n{res.stdout}"
        return res

    def bucket_json(self, name):
        path = self.data / name
        return json.loads(path.read_text()) if path.exists() else None

    def bucket_media(self):
        return sorted(p.name for p in self.media.iterdir())

    def uploads(self):
        """The bucket paths uploaded to, in order."""
        log = self.bucket / "calls.log"
        lines = log.read_text().splitlines() if log.exists() else []
        return [line.split()[-1].split(f"ut-mixtape/{CHALLENGE}/")[-1] for line in lines if line.startswith("cp ")]

    def reset_log(self):
        (self.bucket / "calls.log").unlink(missing_ok=True)


@pytest.fixture
def repo(tmp_path):
    r = Repo(tmp_path)
    r.scripts.mkdir(parents=True)
    shutil.copy(REPO / "scripts" / "mixtape", r.scripts / "mixtape")
    (r.local).mkdir(parents=True)
    r.data.mkdir(parents=True)
    r.media.mkdir(parents=True)
    (r.data / "submissions.json").write_text(json.dumps(LIVE))
    for name in ("day01.m4a", "day02.m4a"):
        (r.media / name).write_bytes(b"old")
    (tmp_path / "bin").mkdir()
    gcloud = tmp_path / "bin" / "gcloud"
    gcloud.write_text(FAKE_GCLOUD.replace("PYTHON", sys.executable))
    gcloud.chmod(0o755)
    return r


def _make(path, *ffmpeg_args):
    if not path.exists():
        subprocess.run(["ffmpeg", "-v", "error", "-y", *ffmpeg_args, str(path)], check=True)
    return path


@pytest.fixture(scope="session")
def media(tmp_path_factory):
    """Short made-up recordings: two different songs and a video."""
    d = tmp_path_factory.mktemp("media")
    return {
        "song": _make(d / "song.wav", "-f", "lavfi", "-i", "sine=frequency=440:duration=1"),
        "song2": _make(d / "song2.wav", "-f", "lavfi", "-i", "sine=frequency=660:duration=1"),
        "video": _make(d / "clip.mp4", "-f", "lavfi", "-i", "testsrc=duration=1:size=320x240:rate=10",
                       "-f", "lavfi", "-i", "sine=duration=1", "-shortest"),
    }


@pytest.fixture(scope="session")
def server(media):
    """A local web server for the recordings, plus page.html, a web page."""
    folder = media["song"].parent
    (folder / "page.html").write_text("<html>Sign in</html>")
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(folder))
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_port}"
    httpd.shutdown()
