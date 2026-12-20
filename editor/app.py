"""One organiser service. Run python -m editor.app for an isolated local rehearsal."""
import argparse
import json
import os
import re
import runpy
import secrets
import subprocess
import tempfile
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from flask import Flask, abort, jsonify, request, send_from_directory, session
from google.auth.transport.requests import Request
from google.oauth2.id_token import verify_oauth2_token
from google.cloud import storage
from google.api_core.exceptions import PreconditionFailed

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
CHALLENGE = "advent-2026"
SETTINGS = Path("/etc/mixtape/settings.json")
DUBLIN = ZoneInfo("Europe/Dublin")
LIVE = f"{CHALLENGE}/data/submissions.json"
DRAFT = f"{CHALLENGE}/drafts.json"
LIMIT = 500 * 1024**2
LISTENER_BUCKET = "ut-mixtape"


def settings():
    try:
        config = json.loads(SETTINGS.read_text())
        return config if isinstance(config, dict) else {}
    except (OSError, ValueError):
        return {}


app = Flask(__name__, static_folder=None)
app.config.update(SECRET_KEY=settings().get("session_key"), SESSION_COOKIE_SECURE=True,
                  PERMANENT_SESSION_LIFETIME=timedelta(hours=1), SESSION_COOKIE_SAMESITE="Strict", MAX_CONTENT_LENGTH=32000)
demo = __name__ == "__main__"
if demo:
    sandbox = tempfile.TemporaryDirectory()
    app.config.update(SECRET_KEY=secrets.token_hex(), SESSION_COOKIE_SECURE=False,
                      MAX_CONTENT_LENGTH=LIMIT)


def bucket(private):
    inbox, public = os.environ["INBOX"], os.environ["PUBLIC_BUCKET"]
    if inbox == public or inbox == LISTENER_BUCKET:
        abort(503, "Configure an isolated private inbox.")
    return storage.Client().bucket(inbox if private else public)


def local(key):
    path = Path(sandbox.name) / key
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def read(key):
    if demo:
        path = local(key)
        if path.exists():
            return json.loads(path.read_text()), str(path.stat().st_mtime_ns)
    else:
        blob = bucket(key == DRAFT).get_blob(key)
        if blob:
            return json.loads(blob.download_as_bytes(if_generation_match=blob.generation)), str(blob.generation)
        # A staging calendar starts empty; the listener calendar must exist.
        if key == LIVE and os.getenv("PUBLIC_BUCKET") == LISTENER_BUCKET:
            abort(503, "Live calendar missing. Check the bucket.")
    return {"year": 2026, "days": {}}, "0"


def write(key, data, version):
    if demo:
        local(key).write_text(json.dumps(data))
    else:
        blob = bucket(key == DRAFT).blob(key)
        blob.cache_control = "no-store" if key == DRAFT else "public, max-age=60"
        blob.upload_from_string(json.dumps(data), content_type="application/json",
                                if_generation_match=int(version))


@app.errorhandler(PreconditionFailed)
def stale(error):
    return {"error": "The calendar changed. Reload before continuing."}, 409


def now():
    return datetime.now(timezone.utc)


def require_editor():
    email = session.get("email")
    if not email:
        abort(403)
    try:
        # Cloud Run refreshes mounted secrets without restarting the service.
        grant = settings()["editors"][CHALLENGE][email]
        first = date.fromisoformat(grant["from"])
        last = date.fromisoformat(grant["through"])
        if first <= now().astimezone(DUBLIN).date() <= last:
            return datetime.combine(last + timedelta(days=1), time.min, DUBLIN).astimezone(timezone.utc)
    except (OSError, KeyError, TypeError, ValueError, OverflowError):
        pass
    session.clear()
    abort(403)


@app.before_request
def guard():
    if request.method == "POST":
        if request.headers.get("X-Mixtape") != "editor":
            abort(403)
    if request.path.startswith("/api/") and not demo:
        require_editor()


@app.after_request
def private(response):
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["X-Frame-Options"] = "SAMEORIGIN"
    return response


@app.get("/")
@app.get("/put/")
def index():
    return send_from_directory(ROOT / "editor", "index.html")


@app.get("/config")
def config():
    return {"demo": demo, "staging": not demo and os.getenv("PUBLIC_BUCKET") != LISTENER_BUCKET,
            "client": settings().get("client_id", "") if not demo and app.secret_key else ""}


@app.post("/login")
def login():
    if not app.secret_key:
        abort(403)
    session.clear()
    if not demo and request.json.get("token"):
        client = settings().get("client_id")
        if not client or not isinstance(request.json["token"], str):
            abort(403)
        try:
            token = verify_oauth2_token(request.json["token"], Request(), client)
        except (ValueError, TypeError):
            abort(403)
        if token.get("email_verified") is not True or not token.get("email"):
            abort(403)
        session["email"] = token["email"].lower()
        require_editor()
        session.permanent = True
    return {}


@app.get("/<path:name>")
def assets(name):
    if name == "advent-2026/" or name == "advent-2026":
        name = "advent-2026/index.html"
    if not re.fullmatch(r"(?:advent-2026/(?:assets|fonts)/)?[\w.-]+|advent-2026/(?:index.html|theme.css|advent.css)", name):
        abort(404)
    return send_from_directory(SITE, name)


@app.get("/api/calendar")
def calendar():
    live, lv = read(LIVE)
    draft, dv = read(DRAFT)
    return jsonify(public=os.getenv("PUBLIC_BUCKET"), live=live["days"],
                   drafts=draft["days"], version=[lv, dv])


def upload_key(uid):
    if not isinstance(uid, str) or not re.fullmatch("[a-f0-9]{32}", uid):
        abort(400)
    return "incoming/" + uid


@app.post("/api/upload")
def upload():
    size = request.json.get("size")
    if type(size) is not int or not 0 < size <= LIMIT:
        abort(413)
    uid = secrets.token_hex(16)
    key = upload_key(uid)
    session["upload"] = uid
    if not demo and not request.headers.get("Origin"):
        abort(400)
    url = "/api/local" if demo else bucket(True).blob(key).create_resumable_upload_session(
        content_type="application/octet-stream", size=size, origin=request.headers["Origin"],
        if_generation_match=0)
    return {"id": uid, "url": url}


@app.put("/api/local")
def local_upload():
    if not demo:
        abort(404)
    local(upload_key(session["upload"])).write_bytes(request.get_data())
    return {}


def encode(uid, entry):
    if uid != session.get("upload"):
        abort(400)
    key = upload_key(uid)
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "recording"
        if demo:
            src = local(key)
        else:
            blob = bucket(True).get_blob(key)
            if not blob or not 0 < blob.size <= LIMIT:
                abort(400)
            blob.download_to_filename(src)
        probe = subprocess.check_output(["ffprobe", "-v", "error", "-protocol_whitelist", "file",
            "-format_whitelist", "mov,mp4,m4a,3gp,3g2,mj2,ogg,mp3,wav,flac,matroska,webm,aac",
            "-show_entries", "format=duration", "-of", "csv=p=0", str(src)], timeout=20)
        if not 0 < float(probe) <= 1200:
            abort(400)
        tools = runpy.run_path(str(ROOT / "scripts/mixtape"))
        base = Path(tmp) / "site" / CHALLENGE
        base.mkdir(parents=True)
        entry["media"] = tools["encode_media"](src, CHALLENGE, uid, output_dir=base / "media")
        if not demo and entry["media"][0]["type"] == "audio" and os.getenv("COVERS") == "1":
            from scripts import covers
            try:
                style = covers.types.Part.from_bytes(data=(SITE/CHALLENGE/"assets/calendar.webp").read_bytes(),
                                                     mime_type="image/webp")
                client = covers.genai.Client(vertexai=True, project=covers.PROJECT, location="global")
                cover = f"media/{uid}.webp"
                covers.pixelate(covers.generate(client, style, entry)).save(base / cover)
                entry["cover"] = cover
            except Exception:
                app.logger.warning("Cover unavailable")
        for file in tools["files_of"](entry):
            dest = f"{CHALLENGE}/{file}"
            if demo:
                local(dest).write_bytes((base / file).read_bytes())
            else:
                bucket(True).blob(dest).upload_from_filename(base / file, if_generation_match=0)


@app.get("/api/media/<name>")
def media(name):
    if not re.fullmatch(r"[a-f0-9]{32}\.(mp4|m4a|jpg|webp)", name):
        abort(404)
    key = f"{CHALLENGE}/media/{name}"
    if demo:
        return send_from_directory(local(key).parent, name)
    from flask import redirect
    import google.auth
    credentials, _ = google.auth.default()
    credentials.refresh(Request())
    expires = min(require_editor(), now() + timedelta(minutes=15))
    return redirect(bucket(True).blob(key).generate_signed_url(version="v4", expiration=expires,
                    service_account_email=credentials.service_account_email, access_token=credentials.token))


def slot(value):
    if not isinstance(value, str) or not re.fullmatch(r"[1-9]|1\d|2[0-4]|u[a-f0-9]{12}", value):
        abort(400)
    return value


@app.post("/api/change")
def change():
    p = request.json
    if not isinstance(p, dict) or not all(isinstance(p.get(k, ""), str)
                                         for k in ("day", "target", "upload", "youtube")):
        abort(400)
    if "day" not in p or p.get("action") not in ("save", "move", "publish"):
        abort(400)
    if p["action"] == "move" and "target" not in p:
        abort(400)
    live, lv = read(LIVE)
    drafts, dv = read(DRAFT)
    if p.get("version") != [lv, dv]:
        return stale(None)
    days = drafts["days"]
    day = slot(p["day"]) if p["day"] else "u" + secrets.token_hex(6)
    action = p["action"]
    if action == "save":
        entry = dict(days.get(day, live["days"].get(day, {})))
        for field in ("title", "by", "note", "message"):
            value = p.get(field, "")
            if not isinstance(value, str) or len(value) > (200 if field in ("title", "by") else 5000):
                abort(400)
            entry[field] = value.strip()
        if not entry["by"]:
            abort(400)
        if p.get("upload") and p.get("youtube"):
            abort(400)
        if p.get("upload") or p.get("youtube"):
            entry.pop("cover", None)
            if p.get("upload"):
                try:
                    encode(p["upload"], entry)
                except (ValueError, subprocess.SubprocessError):
                    return {"error": "Choose a playable recording under 20 minutes."}, 400
            else:
                match = re.fullmatch(r"https://(?:(?:www\.|m\.)?youtube\.com/(?:watch\?v=|shorts/|embed/)|youtu\.be/)([\w-]{11})(?:[?&].*)?", p["youtube"])
                if not match:
                    return {"error": "Check the YouTube link."}, 400
                entry["media"] = [{"type": "youtube", "src": "https://youtu.be/" + match[1]}]
        if not entry.get("media"):
            abort(400)
        if not demo and p.get("upload"):
            require_editor()
        days[day] = entry
    elif action == "move" and day in days:
        target = slot(p["target"]) if p["target"] else "u" + secrets.token_hex(6)
        if target in live["days"] or day in live["days"]:
            abort(400)
        moved = days.pop(day)
        if target in days:
            days[day] = days[target]
        day = target
        days[day] = moved
    elif action == "publish" and day in days and day.isdigit():
        entry = days.pop(day)
        if not demo:
            inbox, public = bucket(True), bucket(False)
            for file in runpy.run_path(str(ROOT / "scripts/mixtape"))["files_of"](entry):
                key = f"{CHALLENGE}/{file}"
                if not public.blob(key).exists():
                    require_editor()
                    inbox.copy_blob(inbox.blob(key), public, key, if_generation_match=0)
            require_editor()
        live["days"][day] = entry
        write(LIVE, live, lv)
    else:
        abort(400)
    write(DRAFT, drafts, dv)
    return {"day": day}


if demo:
    parser = argparse.ArgumentParser(description="Temporary practice calendar only")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=3030)
    args = parser.parse_args()
    app.run(host=args.host, port=args.port, threaded=False)
