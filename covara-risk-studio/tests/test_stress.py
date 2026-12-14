"""Stresstests mit echten Krisenkursen: Krisenfenster, kaufen und halten, Beta-Schätzung, Erholungszeit."""
import numpy as np
import pandas as pd
import pytest

from backend import stress

IDX = pd.bdate_range("2018-01-01", "2025-06-30")


def curve(points: dict[str, float], base: float = 100.0) -> pd.Series:
    """Stückweise lineare Kurve durch Ankerpunkte, sonst konstant base."""
    s = pd.Series(np.nan, index=IDX)
    s.iloc[0] = base
    for d, v in points.items():
        s.loc[s.index[s.index.get_indexer([pd.Timestamp(d)], method="bfill")[0]]] = v
    return s.interpolate().ffill()


# S&P 500: drei Krisen mit klaren Hochs und Tiefs; 2022 erholt sich bis Ende nicht
MKT = curve({"2019-12-31": 100, "2020-02-19": 110, "2020-03-23": 66, "2020-09-01": 112,
             "2021-12-31": 140, "2022-01-03": 150, "2022-10-12": 105, "2024-07-01": 140,
             "2024-07-16": 145, "2024-08-05": 130, "2025-06-30": 146})


def test_window_finds_peak_and_trough():
    pk, tr = stress.window(MKT, stress.CRISES[0])
    assert (pk.date().isoformat(), tr.date().isoformat()) == ("2020-02-19", "2020-03-23")
    pk, tr = stress.window(MKT, stress.CRISES[2])
    assert (pk.date().isoformat(), tr.date().isoformat()) == ("2024-07-16", "2024-08-05")


def test_window_none_without_data():
    short = MKT.loc["2021-01-01":]
    assert stress.window(short, stress.CRISES[0]) is None


def test_buy_and_hold_loss_and_recovery():
    a = MKT.copy()                                   # läuft wie der Markt
    b = pd.Series(50.0, index=IDX)                   # bleibt stehen
    prices = pd.DataFrame({"A": a, "B": b})
    out = {c["key"]: c for c in stress.run(prices, MKT, MKT, [3, 1])}
    c = out["2020"]
    # 75 % im Markt (−40 %), 25 % unverändert → −30 %
    assert c["loss"] == pytest.approx(0.75 * (66 / 110 - 1), abs=1e-4)
    assert c["market_loss"] == pytest.approx(66 / 110 - 1, abs=1e-4)
    assert c["estimated"] == [] and c["est_weight"] == 0
    assert c["recovery"] is not None and c["recovery"] == c["market_recovery"]
    # Summe der Einzelbeiträge = Depotverlust
    assert sum(s["weight"] * s["ret"] for s in c["stocks"]) == pytest.approx(c["loss"], abs=1e-3)


def test_not_recovered_is_none():
    prices = pd.DataFrame({"A": MKT})
    c = {c["key"]: c for c in stress.run(prices, MKT, MKT, [1])}["2022"]
    assert c["recovery"] is None and c["market_recovery"] is None


def test_beta_estimate_for_stock_without_history():
    rm = MKT.pct_change().fillna(0)
    lev = 100 * (1 + 2 * rm).cumprod()               # Beta 2 zum Markt
    late = lev.where(IDX >= pd.Timestamp("2021-01-04"))   # erst nach Corona an der Börse
    prices = pd.DataFrame({"A": MKT, "NEU": late})
    out = {c["key"]: c for c in stress.run(prices, MKT, MKT, [1, 1], {"NEU": "Neu AG"})}
    c = out["2020"]
    assert c["est_weight"] == pytest.approx(0.5)
    e = c["estimated"][0]
    assert e["ticker"] == "NEU" and e["name"] == "Neu AG" and e["beta"] == pytest.approx(2, abs=0.05)
    assert e["since"] == "2021-01-04"
    neu = next(s for s in c["stocks"] if s["ticker"] == "NEU")
    assert neu["est"] and neu["ret"] == pytest.approx(2 * (66 / 110 - 1), abs=0.01)
    # 2022 gab es die Aktie schon: echte Kurse, nichts geschätzt
    assert out["2022"]["estimated"] == []


def test_estimate_never_below_floor():
    rm = MKT.pct_change().fillna(0)
    wild = 100 * (1 + 4 * rm).clip(lower=0.2).cumprod()
    prices = pd.DataFrame({"X": wild.where(IDX >= pd.Timestamp("2021-01-04"))})
    c = {c["key"]: c for c in stress.run(prices, MKT, MKT, [1])}["2020"]
    assert c["loss"] >= stress.FLOOR - 1 - 1e-9


def test_api_stress(monkeypatch):
    from fastapi.testclient import TestClient
    from backend import main

    def fake(tickers):
        prices = pd.DataFrame({"AAA": MKT, "BBB": pd.Series(50.0, index=IDX)})
        return {"tickers": ["AAA", "BBB"], "names": {"AAA": "Aaa", "BBB": "Bbb"}, "prices": prices, "market": MKT, "market_usd": MKT}

    monkeypatch.setattr(main, "long_prices", fake)
    main.ST_CACHE.clear()
    c = TestClient(main.app)
    c.post("/api/demo-login")
    r = c.post("/api/stress", json={"tickers": ["AAA", "BBB"], "weights": [1, 1]})
    assert r.status_code == 200
    keys = [x["key"] for x in r.json()["crises"]]
    assert keys == ["2020", "2022", "2024"]
    bad = c.post("/api/stress", json={"tickers": ["AAA", "BBB"], "weights": [1, -1]})
    assert bad.status_code == 422


def test_recovery_counts_from_crisis_start_to_first_day_back():
    """Erholungszeit: ab Krisenbeginn (Hoch) bis zum ersten Tag nach dem Tief mit Wert ≥ Stand vom Krisenbeginn."""
    prices = pd.DataFrame({"A": MKT})
    c = {c["key"]: c for c in stress.run(prices, MKT, MKT, [1])}["2020"]
    rel = MKT.loc["2020-02-19":] / MKT.loc["2020-02-19"]
    back = rel.loc["2020-03-23":]
    first = back[back >= 1].index[0]
    assert c["recovery"] == (first - pd.Timestamp("2020-02-19")).days
    assert c["recovery"] > (pd.Timestamp("2020-03-23") - pd.Timestamp("2020-02-19")).days
