"""Server: Schutz der Daten-Endpunkte, Demo-Zugang, Import ohne Netz (Yahoo wird ersetzt)."""
import pytest
from fastapi.testclient import TestClient

from backend import main


@pytest.fixture
def client():
    return TestClient(main.app)


@pytest.fixture
def demo(client):
    assert client.post("/api/demo-login").status_code == 200
    return client


def test_seiten_laden(client):
    assert client.get("/").status_code == 200
    assert client.get("/login").status_code == 200


@pytest.mark.parametrize("path,body", [
    ("/api/history", {"tickers": ["AAPL", "MSFT"]}),
    ("/api/random", {}),
])
def test_ohne_login_gesperrt(client, path, body):
    r = client.post(path, json=body)
    assert r.status_code == 401 and "anmelden" in r.json()["detail"]


def test_app_ohne_login_leitet_um(client):
    r = client.get("/app", follow_redirects=False)
    assert r.status_code in (302, 303, 307)


def test_demo_login(demo):
    assert demo.get("/api/me").json()["demo"] is True


def test_import_csv(demo, monkeypatch):
    fake = lambda items: [{"symbol": it["symbol"], "ok": True, "reason": "", "name": "X", "sector": "Technologie",
                           "currency": "USD", "last": 100.0, "days": 500, "fixed_from": None} for it in items]
    monkeypatch.setattr(main, "resolve", fake)
    r = demo.post("/api/import", files={"files": ("d.csv", b"Ticker;Anzahl\nAAPL;3\nMSFT;2,5\n", "text/csv")})
    assert r.status_code == 200
    rows = r.json()["rows"]
    assert [(x["symbol"], x["quantity"]) for x in rows] == [("AAPL", 3), ("MSFT", 2.5)]


def test_import_fehler_verstaendlich(demo):
    r = demo.post("/api/import", files={"files": ("alt.xls", b"x", "application/vnd.ms-excel")})
    assert r.status_code == 422 and "xlsx" in r.json()["detail"]


def test_yahoo_fehlschlag_wird_nicht_gemerkt(monkeypatch):
    """Ein kurzer Yahoo-Ausfall darf die App nicht stundenlang lahmlegen."""
    import pandas as pd
    from backend import data
    calls = []

    def fake_download(todo, **kw):
        calls.append(list(todo))
        if len(calls) == 1:
            return pd.DataFrame()                       # erster Versuch: Yahoo liefert nichts
        idx = pd.date_range("2025-01-01", periods=3)
        return pd.DataFrame({("Close", "ZZTEST"): [1.0, 2.0, 3.0]}, index=idx)

    monkeypatch.setattr(data.yf, "download", fake_download)
    assert data._closes(["ZZTEST"], "test")["ZZTEST"] is None
    assert data._closes(["ZZTEST"], "test")["ZZTEST"] is not None   # zweiter Versuch fragt wirklich neu
    assert len(calls) == 2


def test_beispieldepots(demo):
    s = demo.get("/api/samples").json()
    assert [x["key"] for x in s] == ["konzentriert", "breit", "defensiv"]
    assert all(len(x["tickers"]) == len(x["weights"]) >= 5 for x in s)


def test_backtest_prueft_gewichte(demo):
    r = demo.post("/api/backtest", json={"tickers": ["AAPL", "MSFT"], "weights": [1, -1]})
    assert r.status_code == 422 and "Gewichte" in r.json()["detail"]


def test_erster_handelstag(demo, monkeypatch):
    import pandas as pd
    from backend import data
    data._first.clear()
    idx = pd.to_datetime(["2008-01-01", "2008-04-01", "2010-07-01"])
    df = pd.DataFrame({("Close", "AAA"): [1.0, 2.0, 3.0], ("Close", "BBB"): [None, None, 5.0]}, index=idx)
    monkeypatch.setattr(data.yf, "download", lambda *a, **k: df)
    r = demo.post("/api/first-dates", json={"tickers": ["AAA", "BBB"]}).json()
    assert r == {"AAA": "2008-01-01", "BBB": "2010-07-01"}


def test_datenschutz_und_schriften_lokal():
    from fastapi.testclient import TestClient
    from backend.main import app, FRONTEND
    c = TestClient(app)
    for path in ("/datenschutz", "/impressum"):
        r = c.get(path)
        assert r.status_code == 200 and "Impressum" in r.text and "st80004404@stud.hfwu.de" in r.text
    for name in ("index.html", "login.html", "app.html", "datenschutz.html"):
        html = (FRONTEND / name).read_text(encoding="utf-8")
        assert "fonts.googleapis.com" not in html and "fonts.gstatic.com" not in html
        assert "/static/fonts.css" in html
        if name != "datenschutz.html":
            assert 'href="/datenschutz"' in html
    assert c.get("/static/fonts/Manrope-latin.woff2").status_code == 200


def test_nur_abgeschlossene_handelstage():
    import pandas as pd
    from backend.data import _settled
    ser = pd.Series([1.0, 2.0, 3.0], index=pd.to_datetime(["2026-12-14", "2026-12-15", "2026-12-16"]))
    ny = lambda t: pd.Timestamp(t, tz="America/New_York")
    assert list(_settled(ser, ny("2026-12-16 10:14")).index.day) == [14, 15]      # Börse offen: heute weglassen
    assert list(_settled(ser, ny("2026-12-16 17:00")).index.day) == [14, 15, 16]  # nach Börsenschluss: alles
    assert list(_settled(ser, ny("2026-12-17 04:14")).index.day) == [14, 15, 16]  # früh am nächsten Morgen
