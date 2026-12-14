"""Stresstests mit echten Krisenkursen: Was hätte das heutige Depot in vergangenen Krisen verloren?

Rechenweg (kaufen und halten):
  Zu Beginn der Krise (Hoch des S&P 500) wird das Geld mit den heutigen Gewichten verteilt,
  danach laufen die Positionen ohne Umschichten mit ihren echten Kursen in Euro.
  Aktien, die damals noch nicht an der Börse waren, folgen dem Markt mit ihrem Beta:
  Wert = 1 + Beta × (Marktentwicklung seit Krisenbeginn).

Hoch und Tief jeder Krise kommen aus dem S&P 500 in Dollar, so wie sie üblicherweise datiert werden.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

# Suchfenster: Hoch im ersten Fenster, Tief zwischen Hoch und Fensterende
CRISES = [
    {"key": "2020", "name": "Corona-Crash 2020", "peak": ("2020-01-01", "2020-03-15"), "until": "2020-06-30"},
    {"key": "2022", "name": "Zinsschock 2022", "peak": ("2021-12-01", "2022-03-31"), "until": "2022-12-31"},
    {"key": "2024", "name": "Kurssturz August 2024", "peak": ("2024-06-15", "2024-07-31"), "until": "2024-08-09"},
]
TAIL = 63          # Handelstage nach dem Tief im Diagramm (etwa drei Monate)
MIN_OBS = 120      # so viele gemeinsame Tage braucht eine Beta-Schätzung, sonst Beta 1
FLOOR = 0.01       # eine geschätzte Aktie fällt höchstens auf 1 % ihres Werts


def betas(prices: pd.DataFrame, market: pd.Series) -> dict[str, float]:
    """Beta jeder Aktie zum S&P 500 (beides in Euro) über alle verfügbaren Tage."""
    rm = market.pct_change()
    out = {}
    for t in prices.columns:
        r = prices[t].pct_change()
        ok = r.notna() & rm.notna()
        if ok.sum() < MIN_OBS:
            out[t] = 1.0
            continue
        x, y = rm[ok].to_numpy(), r[ok].to_numpy()
        v = x.var()
        out[t] = float(np.cov(x, y, ddof=0)[0, 1] / v) if v > 0 else 1.0
    return out


def window(market_usd: pd.Series, c: dict) -> tuple[pd.Timestamp, pd.Timestamp] | None:
    """Hoch und Tief des S&P 500 für eine Krise; None, wenn die Kurse den Zeitraum nicht abdecken."""
    a, b = c["peak"]
    pk = market_usd.loc[a:b].dropna()
    if pk.empty or market_usd.index[0] > pd.Timestamp(a):
        return None
    peak = pk.idxmax()
    tr = market_usd.loc[peak:c["until"]].dropna()
    if len(tr) < 2:
        return None
    return peak, tr.idxmin()


def _recovery(rel: pd.Series, low: pd.Timestamp, start: pd.Timestamp) -> int | None:
    """Erholungszeit in Kalendertagen: ab Krisenbeginn (Hoch des S&P 500) bis zum ersten Tag nach dem Tiefpunkt,
    an dem der Wert wieder den Stand vom Krisenbeginn erreicht. None = bis heute nicht erholt. Für Depot und Markt gleich."""
    back = rel.loc[low:]
    back = back[back >= 1 - 1e-9]
    return None if back.empty else int((back.index[0] - start).days)


def run(prices: pd.DataFrame, market: pd.Series, market_usd: pd.Series, weights: list[float],
        names: dict[str, str] | None = None) -> list[dict]:
    """Alle Krisen für ein Depot. weights in der Reihenfolge von prices.columns, werden normiert."""
    names = names or {}
    tks = list(prices.columns)
    w = np.asarray(weights, float)
    w = w / w.sum()
    beta = betas(prices, market)
    out = []
    for c in CRISES:
        win = window(market_usd, c)
        if win is None:
            continue
        start, trough = win
        m_rel = market.loc[start:] / market.loc[start]
        rel, est = {}, []
        for k, t in enumerate(tks):
            p0 = prices[t].loc[start]
            if pd.notna(p0) and p0 > 0:
                rel[t] = (prices[t].loc[start:] / p0).ffill()
            else:
                rel[t] = (1 + beta[t] * (m_rel - 1)).clip(lower=FLOOR)
                first = prices[t].first_valid_index()
                est.append({"ticker": t, "name": names.get(t, t), "weight": float(w[k]), "beta": round(beta[t], 2),
                            "since": first.date().isoformat() if first is not None else None})
        dep = sum(w[k] * rel[t] for k, t in enumerate(tks))
        crisis = dep.loc[start:trough]
        low = crisis.idxmin()
        m_low = m_rel.loc[start:trough].idxmin()
        end = min(len(dep) - 1, dep.index.get_loc(trough) + TAIL)
        path = dep.iloc[: end + 1]
        out.append({
            "key": c["key"], "name": c["name"],
            "start": start.date().isoformat(), "trough": trough.date().isoformat(),
            "low": low.date().isoformat(), "loss": round(float(dep.loc[low] - 1), 4),
            "market_loss": round(float(m_rel.loc[m_low] - 1), 4), "market_low": m_low.date().isoformat(),
            "days": int((low - start).days),
            "recovery": _recovery(dep, low, start), "market_recovery": _recovery(m_rel, m_low, start),
            "estimated": est, "est_weight": round(sum(e["weight"] for e in est), 4),
            "stocks": [{"ticker": t, "ret": round(float(rel[t].loc[low] - 1), 4), "est": any(e["ticker"] == t for e in est),
                        "weight": round(float(w[k]), 4)} for k, t in enumerate(tks)],
            "dates": [d.date().isoformat() for d in path.index],
            "depot": [round(float(x), 4) for x in path.to_numpy()],
            "market": [round(float(x), 4) for x in m_rel.iloc[: end + 1].to_numpy()],
        })
    return out
