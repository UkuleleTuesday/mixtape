"""Write the pilot secret directly to the Secret Manager pipeline."""
import json
import os
import re
import secrets
from datetime import date


def prepare(raw):
    config = json.loads(raw)
    client = config["client_id"]
    grants = config["editors"]
    if not re.fullmatch(r"[a-zA-Z0-9-]+\.apps\.googleusercontent\.com", client):
        raise ValueError
    for challenge, editors in grants.items():
        if not challenge:
            raise ValueError
        for email, dates in editors.items():
            if email != email.strip().lower() or "@" not in email:
                raise ValueError
            if date.fromisoformat(dates["from"]) > date.fromisoformat(dates["through"]):
                raise ValueError
    return {"client_id": client, "editors": grants, "session_key": secrets.token_hex(32)}


if __name__ == "__main__":
    try:
        settings = prepare(os.environ["PILOT_SETTINGS"])
    except (ValueError, KeyError, TypeError, AttributeError):
        raise SystemExit("Check MIXTAPE_PILOT_SETTINGS against editor/README.md.") from None
    print(json.dumps(settings))
