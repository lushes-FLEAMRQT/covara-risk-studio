"""Datenpipeline ohne Internet: Yahoo wird durch feste Kurse ersetzt.

Geprüft: Umrechnung in Euro (auch Pence), Feiertage verschiedener Börsen, Fehlermeldungen,
gemeinsamer Zeitraum im Backtest und Lücken vor dem Börsengang bei den echten Krisen.
"""
import numpy as np
import pandas as pd
import pytest

from backend import data
from backend.data import DataError

IDX = pd.bdate_range("2023-01-02", periods=520)


def fake_yahoo(monkeypatch, prices: dict, meta: dict):
    """_closes und meta durch feste Werte ersetzen."""
    monkeypatch.setattr(data, "_closes", lambda syms, period=data.PERIOD: {s: prices.get(s) for s in syms})
    monkeypatch.setattr(data, "meta", lambda syms: {s: meta[s] for s in syms})


def eq(cur, name="X", sector="Technologie"):
    return {"name": name, "sector": sector, "currency": cur, "type": "EQUITY"}


def walk(seed, start=100.0, idx=IDX):
    r = np.random.default_rng(seed).normal(0, 0.01, len(idx))
    return pd.Series(start * np.cumprod(1 + r), index=idx)


BASE = {
    data.MARKET: walk(1, 4000),
    "EURUSD=X": pd.Series(1.10, index=IDX),        # 1 € = 1,10 $
    "EURGBP=X": pd.Series(0.85, index=IDX),        # 1 € = 0,85 £
}
META = {data.MARKET: eq("USD", "S&P 500"), "USA": eq("USD", "US AG"), "DEU": eq("EUR", "DE AG"), "GBR": eq("GBp", "UK plc")}


def test_to_eur_dollar_and_pence():
    fx = {"USD": pd.Series(1.10, index=IDX), "GBp": pd.Series(0.85, index=IDX)}
    usd = data._to_eur(pd.Series(110.0, index=IDX), "USD", fx)
    assert usd.iloc[-1] == pytest.approx(100.0)
    pence = data._to_eur(pd.Series(850.0, index=IDX), "GBp", fx)   # 850 Pence = 8,50 £ = 10 €
    assert pence.iloc[-1] == pytest.approx(10.0)
    assert data._to_eur(pd.Series(5.0, index=IDX), "EUR", fx).iloc[0] == 5.0


def test_fx_pairs():
    assert data._fx_pairs({"USD", "EUR", "GBp"}) == {"USD": "EURUSD=X", "GBp": "EURGBP=X"}


def test_history_in_euro_with_holidays(monkeypatch):
    de = walk(3, 50.0).drop(IDX[100])               # deutscher Feiertag: kein Kurs an diesem Tag
    prices = {**BASE, "USA": pd.Series(110.0, index=IDX), "DEU": de, "GBR": pd.Series(850.0, index=IDX)}
    fake_yahoo(monkeypatch, prices, META)
    h = data.history(["USA", "DEU", "GBR"])
    assert h["tickers"] == ["USA", "DEU", "GBR"]
    assert h["last"][0] == pytest.approx(100.0) and h["last"][2] == pytest.approx(10.0)
    assert len(h["dates"]) == len(IDX) - 1            # Feiertag fortgeschrieben, kein Tag verloren
    assert all(len(r) == len(h["dates"]) for r in h["returns"]) and len(h["market"]) == len(h["dates"])
    assert h["factors"] == {} and h["vix"] is None    # optionale Daten fehlen: kein Fehler


@pytest.mark.parametrize("tickers,msg", [
    (["USA"], "Mindestens zwei"),
    (["USA", "usa"], "nur einmal"),
])
def test_history_input_errors(monkeypatch, tickers, msg):
    fake_yahoo(monkeypatch, {**BASE, "USA": walk(2)}, META)
    with pytest.raises(DataError, match=msg):
        data.history(tickers)


def test_history_short_and_missing(monkeypatch):
    short = walk(4).iloc[-200:]
    fake_yahoo(monkeypatch, {**BASE, "USA": walk(2), "DEU": short}, META)
    with pytest.raises(DataError, match="Keine zwei Jahre Kurshistorie für: DEU"):
        data.history(["USA", "DEU"])
    fake_yahoo(monkeypatch, {**BASE, "USA": walk(2), "DEU": walk(3)}, {**META, "DEU": eq("")})
    with pytest.raises(DataError, match="keine Währung für: DEU"):
        data.history(["USA", "DEU"])
    fake_yahoo(monkeypatch, {data.MARKET: walk(1), "USA": walk(2), "DEU": walk(3)}, META)
    with pytest.raises(DataError, match="Wechselkursdaten fehlen"):
        data.history(["USA", "DEU"])


LONG_IDX = pd.bdate_range("2017-01-02", "2024-12-31")


def test_long_returns_common_window(monkeypatch):
    late = walk(5, idx=LONG_IDX).loc["2020-06-01":]
    prices = {data.MARKET: walk(1, idx=LONG_IDX), "EURUSD=X": pd.Series(1.1, index=LONG_IDX),
              "USA": walk(2, idx=LONG_IDX), "DEU": late}
    fake_yahoo(monkeypatch, prices, META)
    out = data.long_returns(["USA", "DEU"])
    assert out["dates"][0] >= "2020-06-01"
    assert out["limited_by"] == [{"ticker": "DEU", "name": "DE AG", "since": late.index[0].date().isoformat()}]
    assert out["returns"].shape == (len(out["dates"]), 2) and not np.isnan(out["returns"]).any()


def test_long_prices_keep_gap_before_ipo(monkeypatch):
    late = walk(5, idx=LONG_IDX).loc["2021-01-04":]
    prices = {data.MARKET: walk(1, idx=LONG_IDX), "EURUSD=X": pd.Series(1.1, index=LONG_IDX),
              "USA": walk(2, idx=LONG_IDX).drop(LONG_IDX[300]), "DEU": late}
    fake_yahoo(monkeypatch, prices, META)
    out = data.long_prices(["USA", "DEU"])
    px = out["prices"]
    assert px["DEU"].loc[:"2020-12-31"].isna().all()          # vor dem Börsengang: Lücke bleibt (→ Beta-Schätzung)
    assert px["DEU"].loc["2021-01-04":].notna().all()
    assert px["USA"].notna().all()                            # Feiertag fortgeschrieben
    assert out["market"].iloc[0] == pytest.approx(prices[data.MARKET].iloc[0] / 1.1)
    assert out["market_usd"].iloc[0] == pytest.approx(prices[data.MARKET].iloc[0])


def test_closes_does_not_cache_failures(monkeypatch):
    calls = []

    def dl(todo, **kw):
        calls.append(list(todo))
        return pd.DataFrame()

    monkeypatch.setattr(data.yf, "download", dl)
    data._cache.pop((data.PERIOD, "ZZZ"), None)
    assert data._closes(["ZZZ"])["ZZZ"] is None
    assert data._closes(["ZZZ"])["ZZZ"] is None
    assert len(calls) == 2                                    # zweiter Aufruf fragt Yahoo erneut
