"""Konten über Supabase (E-Mail und Passwort).

Der Browser meldet sich direkt bei Supabase an und schickt das Anmelde-Token einmal an /api/session.
Hier wird es bei Supabase geprüft (GET /auth/v1/user), danach gilt das Cookie wie beim Demo-Zugang.

Nötig sind nur SUPABASE_URL und SUPABASE_PUBLISHABLE_KEY (sb_publishable_…). Beide dürfen öffentlich sein,
die Daten schützt Row Level Security in der Datenbank. Ein Secret- oder service_role-Key wird nirgends gebraucht.
"""
from __future__ import annotations

import json
import logging
import os
import re
import ssl
import urllib.error
import urllib.request

try:  # Zertifikate aus certifi: manche Mac-Pythons haben keine eigenen
    import certifi
    _SSL = ssl.create_default_context(cafile=certifi.where())
except ImportError:
    _SSL = ssl.create_default_context()

log = logging.getLogger("uvicorn.error")
URL_RE = re.compile(r"^https://[a-z0-9-]+\.supabase\.co$")


class AuthError(Exception):
    pass


def config() -> dict | None:
    """Was der Browser für Supabase braucht, oder None, wenn Konten auf diesem Server nicht eingerichtet sind."""
    url = os.environ.get("SUPABASE_URL", "").strip().rstrip("/")
    key = os.environ.get("SUPABASE_PUBLISHABLE_KEY", "").strip()
    if not url or not key:
        return None
    if not URL_RE.match(url):
        log.warning("SUPABASE_URL sieht falsch aus (erwartet https://<projekt>.supabase.co)")
        return None
    if key.startswith("sb_secret_") or _is_service_role(key):
        log.error("SUPABASE_PUBLISHABLE_KEY ist ein geheimer Schlüssel! Konten bleiben aus. Bitte den Publishable Key eintragen.")
        return None
    return {"url": url, "key": key}


def _is_service_role(key: str) -> bool:
    """Alte JWT-Schlüssel: service_role darf nie in den Browser."""
    import base64
    parts = key.split(".")
    if len(parts) != 3:
        return False
    try:
        body = json.loads(base64.urlsafe_b64decode(parts[1] + "=" * (-len(parts[1]) % 4)))
    except Exception:
        return False
    return body.get("role") == "service_role"


def verify(token: str) -> dict:
    """Anmelde-Token bei Supabase prüfen. Gibt {"id", "email"} zurück."""
    cfg = config()
    if not cfg:
        raise AuthError("Konten sind auf diesem Server nicht eingerichtet.")
    if not token or len(token) > 8192:
        raise AuthError("Anmeldung ungültig.")
    req = urllib.request.Request(f"{cfg['url']}/auth/v1/user",
                                 headers={"apikey": cfg["key"], "Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(req, timeout=15, context=_SSL) as r:
            user = json.loads(r.read())
    except urllib.error.HTTPError as e:
        if e.code in (401, 403):
            raise AuthError("Anmeldung abgelaufen. Bitte neu anmelden.")
        log.warning("Supabase /user: HTTP %s", e.code)
        raise AuthError("Supabase ist gerade nicht erreichbar. Bitte gleich noch einmal versuchen.")
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
        log.warning("Supabase /user: %s", e)
        raise AuthError("Supabase ist gerade nicht erreichbar. Bitte gleich noch einmal versuchen.")
    if not user.get("id"):
        raise AuthError("Anmeldung ungültig.")
    if not user.get("email_confirmed_at") and not user.get("confirmed_at"):
        raise AuthError("Bitte zuerst die E-Mail-Adresse bestätigen (Link in der Mail).")
    return {"id": user["id"], "email": user.get("email") or ""}
