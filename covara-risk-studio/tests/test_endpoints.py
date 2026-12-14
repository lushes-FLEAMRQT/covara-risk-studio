"""Weitere Endpunkte ohne Internet: Fehlermeldungen von Yahoo, Backtest mit zu kurzer Historie, Termine, Versionen."""
import re

import numpy as np
import pytest
from fastapi.testclient import TestClient

from backend import main
from backend.data import DataError


@pytest.fixture
def demo():
    c = TestClient(main.app)
    assert c.post("/api/demo-login").status_code == 200
    return c


@pytest.mark.parametrize("path,body", [
    ("/api/backtest", {"tickers": ["A", "B"], "weights": [1, 1]}),
    ("/api/stress", {"tickers": ["A"], "weights": [1]}),
    ("/api/events", {"tickers": ["A"]}),
    ("/api/resolve", {"items": [{"symbol": "A"}]}),
])
def test_new_endpoints_need_login(path, body):
    r = TestClient(main.app).post(path, json=body)
    assert r.status_code == 401


def test_yahoo_errors_become_readable_messages(demo, monkeypatch):
    def data_error(t):
        raise DataError("Keine Kurse bei Yahoo Finance für: XYZ.")

    monkeypatch.setattr(main, "history", data_error)
    r = demo.post("/api/history", json={"tickers": ["XYZ", "AAPL"]})
    assert r.status_code == 422 and r.json()["detail"] == "Keine Kurse bei Yahoo Finance für: XYZ."

    def crash(t):
        raise RuntimeError("Verbindung abgebrochen")

    monkeypatch.setattr(main, "history", crash)
    r = demo.post("/api/history", json={"tickers": ["XYZ", "AAPL"]})
    assert r.status_code == 502 and "nicht erreichbar" in r.json()["detail"]


def test_backtest_too_short_history(demo, monkeypatch):
    monkeypatch.setattr(main, "long_returns", lambda t: {
        "returns": np.zeros((400, 2)), "dates": [f"d{i}" for i in range(400)],
        "limited_by": [{"ticker": "NEU", "name": "Neu AG", "since": "2025-06-02"}]})
    main.BT_CACHE.clear()
    r = demo.post("/api/backtest", json={"tickers": ["ALT", "NEU"], "weights": [1, 1]})
    assert r.status_code == 422
    assert "mindestens zwei Jahre" in r.json()["detail"] and "Neu AG (seit 2025-06)" in r.json()["detail"]


def test_backtest_is_cached(demo, monkeypatch):
    calls = []
    rng = np.random.default_rng(0)
    X = rng.normal(0, 0.01, (800, 2))

    def lr(t):
        calls.append(t)
        return {"returns": X, "dates": [f"2020-01-{i:04d}" for i in range(800)], "limited_by": []}

    monkeypatch.setattr(main, "long_returns", lr)
    main.BT_CACHE.clear()
    body = {"tickers": ["A", "B"], "weights": [1, 1]}
    assert demo.post("/api/backtest", json=body).status_code == 200
    assert demo.post("/api/backtest", json=body).status_code == 200
    assert len(calls) == 1


def test_events_tolerate_errors(demo, monkeypatch):
    def boom(t):
        raise RuntimeError("Yahoo gedrosselt")

    monkeypatch.setattr(main, "events", boom)
    r = demo.post("/api/events", json={"tickers": ["AAPL"]})
    assert r.status_code == 200 and r.json() == {}


def test_macro_calendar(demo):
    m = demo.get("/api/macro").json()
    assert m and all(re.fullmatch(r"\d{4}-\d{2}-\d{2}", x["date"]) for x in m)
    # Risiko-Wetter schaut 95 Tage nach vorn: der Kalender muss mindestens so weit reichen
    import datetime as dt
    ahead = (dt.date.today() + dt.timedelta(days=95)).isoformat()
    assert max(x["date"] for x in m) >= ahead, "macro_events.json verlängern (FOMC- und CPI-Termine)"


def test_assets_carry_version(demo):
    html = demo.get("/app").text
    for f in ("styles.css", "core.js", "glossar.js", "app.js"):
        assert re.search(rf"/static/{re.escape(f)}\?v=[0-9a-f]{{10}}", html), f
    assert demo.get("/app").headers["cache-control"] == "no-cache"


def test_stress_weights_validated(demo):
    r = demo.post("/api/stress", json={"tickers": ["A", "B"], "weights": [1]})
    assert r.status_code == 422
