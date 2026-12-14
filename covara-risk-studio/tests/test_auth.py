"""Anmeldung und Sicherheit: kein geheimer Schlüssel im Browser, Token-Prüfung, Sitzungen."""
import base64
import json
import re
import urllib.error
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend import auth, main

URL = "https://abcdefgh.supabase.co"
FRONTEND = Path(__file__).resolve().parent.parent / "frontend"


def jwt(role: str) -> str:
    enc = lambda d: base64.urlsafe_b64encode(json.dumps(d).encode()).decode().rstrip("=")
    return f"{enc({'alg': 'HS256'})}.{enc({'role': role})}.signatur"


@pytest.fixture
def env(monkeypatch):
    def set_(url=URL, key="sb_publishable_abc123"):
        monkeypatch.setenv("SUPABASE_URL", url)
        monkeypatch.setenv("SUPABASE_PUBLISHABLE_KEY", key)
    return set_


def test_config_publishable_key_ok(env):
    env()
    assert auth.config() == {"url": URL, "key": "sb_publishable_abc123"}


@pytest.mark.parametrize("key", ["sb_secret_xyz", jwt("service_role")])
def test_config_refuses_secret_keys(env, key):
    env(key=key)
    assert auth.config() is None                     # Konten bleiben aus, der Schlüssel geht nie an den Browser


def test_config_old_anon_jwt_ok(env):
    env(key=jwt("anon"))
    assert auth.config()["key"] == jwt("anon")


def test_config_bad_url_or_missing(env, monkeypatch):
    env(url="http://evil.example.com")
    assert auth.config() is None
    monkeypatch.delenv("SUPABASE_URL")
    assert auth.config() is None


def test_api_config_never_contains_secret(env):
    env(key="sb_secret_xyz")
    r = TestClient(main.app).get("/api/config")
    assert r.json() == {"auth": None} and "sb_secret" not in r.text


def test_frontend_has_no_secret_keys():
    """Kein service_role- oder Secret-Key und kein Gemini-Schlüssel in HTML/JS/CSS."""
    bad = re.compile(r"sb_secret_|service_role|AIza[0-9A-Za-z_-]{20}")
    hits = [p.name for p in FRONTEND.rglob("*") if p.is_file() and p.suffix in {".html", ".js", ".css"}
            and bad.search(p.read_text(encoding="utf-8"))]
    assert hits == []


class FakeResp:
    def __init__(self, body):
        self.body = json.dumps(body).encode()

    def read(self):
        return self.body

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def test_verify_ok_and_unconfirmed(env, monkeypatch):
    env()
    monkeypatch.setattr(auth.urllib.request, "urlopen",
                        lambda req, **kw: FakeResp({"id": "u1", "email": "a@b.de", "email_confirmed_at": "2026-01-01"}))
    assert auth.verify("x" * 20) == {"id": "u1", "email": "a@b.de"}
    monkeypatch.setattr(auth.urllib.request, "urlopen", lambda req, **kw: FakeResp({"id": "u1", "email": "a@b.de"}))
    with pytest.raises(auth.AuthError, match="bestätigen"):
        auth.verify("x" * 20)


def test_verify_expired_token(env, monkeypatch):
    env()

    def boom(req, **kw):
        raise urllib.error.HTTPError(req.full_url, 401, "Unauthorized", {}, None)

    monkeypatch.setattr(auth.urllib.request, "urlopen", boom)
    with pytest.raises(auth.AuthError, match="abgelaufen"):
        auth.verify("x" * 20)


def test_verify_without_config(monkeypatch):
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    with pytest.raises(auth.AuthError, match="nicht eingerichtet"):
        auth.verify("x" * 20)


def test_session_login_and_logout(monkeypatch):
    monkeypatch.setattr(main.auth, "verify", lambda tok: {"id": "u1", "email": "a@b.de"})
    c = TestClient(main.app)
    r = c.post("/api/session", json={"access_token": "t" * 20})
    assert r.status_code == 200
    me = c.get("/api/me").json()
    assert me["demo"] is False and me["email"] == "a@b.de"
    assert c.post("/api/logout").status_code == 200
    assert c.get("/api/me").status_code == 401


def test_session_rejected(monkeypatch):
    def no(tok):
        raise auth.AuthError("Anmeldung abgelaufen. Bitte neu anmelden.")

    monkeypatch.setattr(main.auth, "verify", no)
    r = TestClient(main.app).post("/api/session", json={"access_token": "t" * 20})
    assert r.status_code == 401 and "abgelaufen" in r.json()["detail"]


def test_session_cookie_is_httponly():
    r = TestClient(main.app).post("/api/demo-login")
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie
