"""VaR-Backtesting: Wie gut hätten die fünf Methoden der App das Risiko in der Vergangenheit getroffen?

Vorgehen (rollierend, „out of sample“): Für jeden Prüftag t wird der 1-Tages-VaR nur mit den WINDOW
Handelstagen davor geschätzt und dann mit dem echten Verlust an Tag t verglichen. Liegt der Verlust
darüber, ist das eine Überschreitung.

Methoden (wie im Browser, frontend/static/app.js):
- hist:   historische Simulation (Quantil der Verluste im Fenster)
- param:  Normalverteilung (Varianz-Kovarianz)
- mc:     Monte Carlo mit multivariater Normalverteilung aus der Kovarianzmatrix der Aktien
- cf:     Cornish-Fisher (Normalverteilung, korrigiert um Schiefe und Wölbung)
- garch:  GJR-GARCH(1,1) mit gefilterter historischer Simulation (Barone-Adesi u. a. 1999);
          Parameter alle REFIT Tage neu geschätzt, dazwischen täglich mit den echten Renditen fortgeschrieben

Tests:
- Kupiec (1995), „Proportion of Failures“: passt die Anzahl der Überschreitungen zur Sicherheit?
- Christoffersen (1998), Unabhängigkeit: kommen Überschreitungen gehäuft (Tag nach Tag)?
- Bedingte Abdeckung: beides zusammen (Chi² mit 2 Freiheitsgraden).
- Ampel nach dem Basler Ausschuss (1996): Binomial-Wahrscheinlichkeit der Überschreitungen,
  grün unter 95 %, gelb unter 99,99 %, sonst rot. Bei 250 Tagen und 99 % sind das 0–4 / 5–9 / 10+.

Nur numpy, keine Netzwerkzugriffe: alles hier ist mit festen Zahlen testbar (tests/test_backtest.py).
"""
from __future__ import annotations

import math

import numpy as np

WINDOW = 500           # Schätzfenster: zwei Jahre, wie auf den übrigen Seiten der App
REFIT = 21             # GARCH-Parameter monatlich neu schätzen
MC_N = 4000            # Monte-Carlo-Szenarien je Tag
LEVELS = (0.95, 0.975, 0.99)
ALPHA = 0.05           # Signifikanzniveau der Tests
METHODS = {
    "hist": "Historisch",
    "param": "Normalverteilung",
    "mc": "Monte Carlo",
    "cf": "Cornish-Fisher",
    "garch": "GARCH",
}


# ---------- Normalverteilung ohne scipy ----------
def norm_ppf(p: float) -> float:
    """Quantil der Standardnormalverteilung (Acklam, Fehler < 1e-9)."""
    a = [-39.69683028665376, 220.9460984245205, -275.9285104469687, 138.357751867269, -30.66479806614716, 2.506628277459239]
    b = [-54.47609879822406, 161.5858368580409, -155.6989798598866, 66.80131188771972, -13.28068155288572]
    c = [-0.007784894002430293, -0.3223964580411365, -2.400758277161838, -2.549732539343734, 4.374664141464968, 2.938163982698783]
    d = [0.007784695709041462, 0.3224671290700398, 2.445134137142996, 3.754408661907416]
    if p < 0.02425:
        q = math.sqrt(-2 * math.log(p))
        return (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1)
    if p > 1 - 0.02425:
        return -norm_ppf(1 - p)
    q = p - 0.5
    r = q * q
    return (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q / (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1)


def chi2_sf(x: float, df: int) -> float:
    """P(Chi² > x) für 1 oder 2 Freiheitsgrade."""
    x = max(x, 0.0)
    if df == 1:
        return math.erfc(math.sqrt(x / 2))
    if df == 2:
        return math.exp(-x / 2)
    raise ValueError("nur 1 oder 2 Freiheitsgrade")


def binom_cdf(k: int, n: int, p: float) -> float:
    """P(X ≤ k) für X ~ Binomial(n, p), über Logarithmen (stabil auch für n ≈ 1.000)."""
    if k < 0:
        return 0.0
    if k >= n:
        return 1.0
    lp, lq = math.log(p), math.log1p(-p)
    s = 0.0
    for i in range(k + 1):
        s += math.exp(math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * lp + (n - i) * lq)
    return min(s, 1.0)


# ---------- Tests ----------
def _xlogy(x: float, y: float) -> float:
    return 0.0 if x == 0 else x * math.log(y)


def kupiec(x: int, n: int, p: float) -> dict:
    """Proportion-of-Failures-Test. x Überschreitungen in n Tagen, erwartete Quote p."""
    phat = x / n
    lr = -2 * (_xlogy(n - x, 1 - p) + _xlogy(x, p) - _xlogy(n - x, 1 - phat) - _xlogy(x, phat))
    return {"lr": lr, "p": chi2_sf(lr, 1)}


def christoffersen(hits: np.ndarray) -> dict:
    """Unabhängigkeitstest (Markov-Kette erster Ordnung) auf der 0/1-Folge der Überschreitungen."""
    h = np.asarray(hits, dtype=int)
    a, b = h[:-1], h[1:]
    n00 = int(np.sum((a == 0) & (b == 0)))
    n01 = int(np.sum((a == 0) & (b == 1)))
    n10 = int(np.sum((a == 1) & (b == 0)))
    n11 = int(np.sum((a == 1) & (b == 1)))
    p01 = n01 / (n00 + n01) if n00 + n01 else 0.0
    p11 = n11 / (n10 + n11) if n10 + n11 else 0.0
    p = (n01 + n11) / max(n00 + n01 + n10 + n11, 1)
    l0 = _xlogy(n00 + n10, 1 - p) + _xlogy(n01 + n11, p)
    l1 = _xlogy(n00, 1 - p01) + _xlogy(n01, p01) + _xlogy(n10, 1 - p11) + _xlogy(n11, p11)
    lr = max(-2 * (l0 - l1), 0.0)
    return {"lr": lr, "p": chi2_sf(lr, 1), "pairs": n11}


def zone(x: int, n: int, p: float) -> str:
    """Basler Ampel, verallgemeinert auf beliebige Tage und Sicherheit."""
    c = binom_cdf(x, n, p)
    return "gruen" if c < 0.95 else "gelb" if c < 0.9999 else "rot"


def verdict(x: int, n: int, p: float, kp: float) -> str:
    """trifft / unterschaetzt / ueberschaetzt (Kupiec auf 5 %)."""
    if kp >= ALPHA:
        return "trifft"
    return "unterschaetzt" if x > n * p else "ueberschaetzt"


# ---------- GJR-GARCH(1,1) ----------
def _gjr_ll(e: np.ndarray, v0: float, a: np.ndarray, g: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Log-Likelihood für viele Parameter auf einmal (Vektoren a, g, b), Varianz-Targeting."""
    w = v0 * (1 - a - g / 2 - b)
    s2 = np.full(a.shape, v0)
    ll = np.zeros(a.shape)
    for x in e:
        ll += np.log(s2) + x * x / s2
        s2 = w + (a + (g if x < 0 else 0)) * x * x + b * s2
    return -0.5 * ll


def gjr_fit(r: np.ndarray) -> dict:
    """Grobes Gitter, danach zweimal feiner um das beste Ergebnis (wie im Browser)."""
    m = float(np.mean(r))
    e = np.asarray(r, dtype=float) - m
    v0 = float(np.mean(e * e))
    A, G, B = np.meshgrid(np.linspace(0, 0.2, 9), np.linspace(0, 0.3, 7), np.linspace(0.6, 0.99, 14), indexing="ij")
    steps = (0.025, 0.05, 0.03)
    best = None
    for _ in range(3):
        a, g, b = A.ravel(), G.ravel(), B.ravel()
        ok = (a >= 0) & (g >= 0) & (b >= 0) & (a + g / 2 + b < 0.999)
        a, g, b = a[ok], g[ok], b[ok]
        ll = _gjr_ll(e, v0, a, g, b)
        i = int(np.argmax(ll))
        best = (float(a[i]), float(g[i]), float(b[i]))
        steps = tuple(s / 3 for s in steps)
        A, G, B = np.meshgrid(*(np.linspace(c - 2 * s, c + 2 * s, 5) for c, s in zip(best, steps)), indexing="ij")
    a, g, b = best
    return {"m": m, "v0": v0, "a": a, "g": g, "b": b, "w": v0 * (1 - a - g / 2 - b)}


def _gjr_filter(e: np.ndarray, f: dict) -> tuple[np.ndarray, float]:
    """Bedingte Varianz für jeden Tag des Fensters und die Prognose für den Tag danach."""
    s2 = f["v0"]
    out = np.empty(len(e))
    for t, x in enumerate(e):
        out[t] = s2
        s2 = f["w"] + (f["a"] + (f["g"] if x < 0 else 0)) * x * x + f["b"] * s2
    return out, s2


# ---------- Rollierende VaR-Schätzung ----------
def _q(sorted_losses: np.ndarray, conf: float) -> np.ndarray:
    """Quantil wie im Browser (core.js qu): Element floor(conf·n) der aufsteigend sortierten Verluste."""
    n = sorted_losses.shape[-1]
    return sorted_losses[..., min(n - 1, int(math.floor(conf * n)))]


def rolling_var(X: np.ndarray, w: np.ndarray, levels=LEVELS, window: int = WINDOW, seed: int = 5) -> dict:
    """VaR je Methode, Sicherheit und Prüftag als Anteil am Depotwert (positiv = Verlust).

    X: Renditen der Aktien, Form (T, n). w: Gewichte (Summe 1). Prüftage: window … T−1.
    Rückgabe: {"loss": (T−window,), "var": {conf: {methode: (T−window,)}}}
    """
    X = np.asarray(X, dtype=float)
    w = np.asarray(w, dtype=float)
    T, n = X.shape
    if T <= window + 20:
        raise ValueError("zu wenige Tage für den Backtest")
    R = X @ w
    N = T - window
    loss = -R[window:]

    win = np.lib.stride_tricks.sliding_window_view(R, window)[:N]          # Fenster vor jedem Prüftag
    mu = win.mean(axis=1)
    sd = win.std(axis=1, ddof=1)
    srt = np.sort(-win, axis=1)
    lz = (-win - (-mu)[:, None]) / sd[:, None]
    skew = (lz ** 3).mean(axis=1)
    kurt = (lz ** 4).mean(axis=1) - 3

    # Monte Carlo: gleiche Zufallszahlen an jedem Tag (weniger Rauschen zwischen den Tagen)
    Z = np.random.default_rng(seed).standard_normal((MC_N, n))
    mc_sorted = np.empty((N, MC_N))
    for i in range(N):
        Xw = X[i:i + window]
        C = np.cov(Xw, rowvar=False).reshape(n, n)
        try:
            L = np.linalg.cholesky(C)
        except np.linalg.LinAlgError:
            vals, vecs = np.linalg.eigh(C)
            L = vecs * np.sqrt(np.clip(vals, 0, None))
        sims = Xw.mean(axis=0) @ w + Z @ (L.T @ w)
        mc_sorted[i] = np.sort(-sims)

    # GARCH: alle REFIT Tage neu schätzen, dazwischen mit echten Renditen fortschreiben
    g_sig = np.empty(N)
    g_mu = np.empty(N)
    g_z = [None] * N
    for i0 in range(0, N, REFIT):
        f = gjr_fit(R[i0:i0 + window])
        e = R[i0:i0 + window] - f["m"]
        s2s, s2 = _gjr_filter(e, f)
        z = np.sort(-(e / np.sqrt(s2s)))                                     # standardisierte Verluste
        for i in range(i0, min(i0 + REFIT, N)):
            g_sig[i], g_mu[i], g_z[i] = math.sqrt(s2), f["m"], z
            x = R[window + i] - f["m"]
            s2 = f["w"] + (f["a"] + (f["g"] if x < 0 else 0)) * x * x + f["b"] * s2

    out = {}
    for conf in levels:
        z = norm_ppf(conf)
        zc = z + (z * z - 1) * skew / 6 + (z ** 3 - 3 * z) * kurt / 24 - (2 * z ** 3 - 5 * z) * skew ** 2 / 36
        gq = np.array([_q(g_z[i], conf) for i in range(N)])
        out[conf] = {
            "hist": _q(srt, conf),
            "param": z * sd - mu,
            "mc": _q(mc_sorted, conf),
            "cf": zc * sd - mu,
            "garch": g_sig * gq - g_mu,
        }
    return {"loss": loss, "var": out}


def evaluate(loss: np.ndarray, var: np.ndarray, conf: float) -> dict:
    """Überschreitungen zählen und alle Tests rechnen."""
    hits = (loss > var).astype(int)
    n, x, p = len(hits), int(hits.sum()), 1 - conf
    kp = kupiec(x, n, p)
    ch = christoffersen(hits)
    lr_cc = kp["lr"] + ch["lr"]
    return {
        "n": n, "x": x, "expected": n * p, "rate": x / n,
        "kupiec": kp, "christoffersen": ch, "cc": {"lr": lr_cc, "p": chi2_sf(lr_cc, 2)},
        "zone": zone(x, n, p), "verdict": verdict(x, n, p, kp["p"]), "clustered": ch["p"] < ALPHA,
        "avg": float(np.mean(var)), "hits": np.flatnonzero(hits).tolist(),
    }


def run(X: np.ndarray, w: np.ndarray, dates: list[str], levels=LEVELS, window: int = WINDOW) -> dict:
    """Kompletter Backtest für ein Depot: Verlauf und Testergebnisse je Sicherheit und Methode."""
    rv = rolling_var(X, w, levels, window)
    loss = rv["loss"]
    r5 = lambda a: np.round(np.asarray(a, dtype=float), 4).tolist()   # 0,01 % genau reicht, hält die Antwort klein
    res = {}
    for conf in levels:
        res[f"{conf:g}"] = [{"key": k, "name": METHODS[k], "var": r5(rv["var"][conf][k]), **evaluate(loss, rv["var"][conf][k], conf)}
                            for k in METHODS]
    return {"window": window, "dates": dates[window:], "fit_start": dates[0], "loss": r5(loss), "levels": res}
