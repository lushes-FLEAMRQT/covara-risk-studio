"""Covara Risk Studio – Server.

Start (im Ordner covara/):
    .venv/bin/uvicorn backend.main:app --reload --port 8010
"""
from __future__ import annotations

import hashlib
import json
import re
import secrets
import time
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")  # Schlüssel (z. B. GEMINI_API_KEY), nur serverseitig

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .data import MACRO, UNIVERSE, DataError, events, first_dates, history, long_prices, long_returns, norm, random_tickers, resolve, search_names
from . import auth, backtest, gemini, stress
from .importer import FIELDS, ReadError, guess, load, positions

FRONTEND = Path(__file__).resolve().parent.parent / "frontend"
COOKIE = "covara_session"
# Cookie-Token → {"demo": bool, "email": str}. Lebt so lange wie der Server; Konten melden sich danach
# im Browser automatisch neu an (Supabase merkt sich die Anmeldung), der Demo-Zugang muss neu öffnen.
SESSIONS: dict[str, dict] = {}

def _page(name: str) -> HTMLResponse:
    """HTML-Seite mit Versionsnummer an CSS/JS (?v=…): nach jedem Update lädt der Browser die neuen Dateien
    statt alter aus dem Zwischenspeicher. Die Nummer ist ein Fingerabdruck der jeweiligen Datei."""
    html = (FRONTEND / name).read_text(encoding="utf-8")

    def ver(m):
        f = FRONTEND / "static" / m.group(2)
        v = hashlib.sha1(f.read_bytes()).hexdigest()[:10] if f.is_file() else "0"
        return f'{m.group(1)}/static/{m.group(2)}?v={v}"'

    html = re.sub(r'((?:src|href)=")/static/([\w./-]+\.(?:css|js))"', ver, html)
    return HTMLResponse(html, headers={"Cache-Control": "no-cache"})


app = FastAPI(title="Covara Risk Studio", docs_url="/api/docs", redoc_url=None)
app.add_middleware(GZipMiddleware, minimum_size=2000)   # Kursreihen und Backtests komprimiert übertragen


def logged_in(request: Request) -> bool:
    return request.cookies.get(COOKIE) in SESSIONS


def need_login(request: Request):
    if not logged_in(request):
        raise HTTPException(401, "Bitte zuerst anmelden.")


def yahoo(fn):
    try:
        return fn()
    except DataError as e:
        raise HTTPException(422, str(e))
    except Exception:
        raise HTTPException(502, "Yahoo Finance ist gerade nicht erreichbar. Bitte gleich noch einmal versuchen.")


# ---------- Seiten ----------
@app.get("/", include_in_schema=False)
def landing():
    return _page("index.html")


@app.get("/login", include_in_schema=False)
def login_page():
    # Keine Weiterleitung hier: Links aus Bestätigungs- und Passwort-Mails landen auf /login und
    # tragen die Anmeldung im #-Teil der Adresse, den nur der Browser sieht. login.js leitet weiter.
    return _page("login.html")


@app.get("/datenschutz", include_in_schema=False)
@app.get("/impressum", include_in_schema=False)
def legal_page():
    return _page("datenschutz.html")


@app.get("/app", include_in_schema=False)
def app_page(request: Request):
    if not logged_in(request):
        return RedirectResponse("/login", status_code=303)
    return _page("app.html")


# ---------- Anmeldung: Demo-Zugang oder Konto (Supabase) ----------
def _open_session(who: dict, request: Request) -> JSONResponse:
    SESSIONS.pop(request.cookies.get(COOKIE, ""), None)
    token = secrets.token_urlsafe(24)
    SESSIONS[token] = who
    res = JSONResponse({"ok": True, **who})
    res.set_cookie(COOKIE, token, httponly=True, samesite="lax", max_age=8 * 3600,
                   secure=request.url.scheme == "https")
    return res


@app.post("/api/demo-login")
def demo_login(request: Request):
    return _open_session({"demo": True, "email": ""}, request)


@app.get("/api/config")
def api_config():
    """Öffentlich: Supabase-Adresse und Publishable Key für den Browser (oder null, wenn keine Konten)."""
    return {"auth": auth.config()}


class SessionIn(BaseModel):
    access_token: str = Field(min_length=10, max_length=8192)


@app.post("/api/session")
def api_session(body: SessionIn, request: Request):
    """Konto-Anmeldung: Token aus dem Browser bei Supabase prüfen, dann Cookie setzen."""
    try:
        user = auth.verify(body.access_token)
    except auth.AuthError as e:
        raise HTTPException(401, str(e))
    return _open_session({"demo": False, "email": user["email"], "uid": user["id"]}, request)


@app.get("/api/me")
def api_me(request: Request):
    need_login(request)
    return SESSIONS[request.cookies.get(COOKIE)]


@app.post("/api/logout")
def logout(request: Request):
    SESSIONS.pop(request.cookies.get(COOKIE, ""), None)
    res = JSONResponse({"ok": True})
    res.delete_cookie(COOKIE)
    return res


# ---------- Daten ----------
@app.get("/api/universe")
def api_universe(request: Request):
    """Alle S&P-500-Aktien mit Name und Sektor (für „Aktie hinzufügen“)."""
    need_login(request)
    return UNIVERSE


class RandomIn(BaseModel):
    seed: int | None = None


@app.post("/api/random")
def api_random(body: RandomIn, request: Request):
    """Würfelt 8 bis 12 Aktien aus dem S&P 500 (Gewichte würfelt der Browser)."""
    need_login(request)
    return {"tickers": yahoo(lambda: random_tickers(body.seed))}


class HistoryIn(BaseModel):
    tickers: list[str] = Field(min_length=2, max_length=40)


@app.post("/api/history")
def api_history(body: HistoryIn, request: Request):
    """Zwei Jahre Tagesrenditen in Euro je Position plus S&P 500 als Markt."""
    need_login(request)
    return yahoo(lambda: history(body.tickers))


class EventsIn(BaseModel):
    tickers: list[str] = Field(min_length=1, max_length=40)


@app.post("/api/events")
def api_events(body: EventsIn, request: Request):
    """Termine der Quartalszahlen je Symbol: {"AAPL": {"past": [...], "next": [...]}}. Fehler je Symbol → leere Listen."""
    need_login(request)
    try:
        return events(body.tickers)
    except Exception:
        return {}


@app.post("/api/first-dates")
def api_first_dates(body: EventsIn, request: Request):
    """Erster Handelstag je Symbol: {"TSLA": "2010-06-01"}. Fehler → leeres Ergebnis, die App zeigt dann keinen Hinweis."""
    need_login(request)
    try:
        return first_dates(body.tickers)
    except Exception:
        return {}


@app.get("/api/macro")
def api_macro(request: Request):
    """Fed-Zinsentscheide (FOMC) und US-Inflationsdaten (CPI) aus den offiziellen Kalendern."""
    need_login(request)
    return MACRO


class BacktestIn(BaseModel):
    tickers: list[str] = Field(min_length=2, max_length=40)
    weights: list[float] = Field(min_length=2, max_length=40)


# Beispieldepots für den Methodenvergleich: lange Historie, klar verschiedene Charaktere
SAMPLES = [
    {"key": "konzentriert", "name": "Konzentriert", "desc": "Fünf Technologie-Werte, große Einzelgewichte",
     "tickers": ["NVDA", "TSLA", "AMD", "META", "NFLX"], "weights": [30, 25, 20, 15, 10]},
    {"key": "breit", "name": "Breit gestreut", "desc": "Zwölf große US-Aktien aus acht Branchen, gleich gewichtet",
     "tickers": ["AAPL", "MSFT", "AMZN", "JPM", "JNJ", "XOM", "PG", "HD", "CAT", "NEE", "UNH", "V"], "weights": [1] * 12},
    {"key": "defensiv", "name": "Defensiv", "desc": "Konsum, Gesundheit und Versorger: Firmen mit stabiler Nachfrage",
     "tickers": ["KO", "PG", "JNJ", "PEP", "DUK", "SO", "WMT", "MCD"], "weights": [15, 15, 15, 15, 10, 10, 10, 10]},
]

BT_CACHE: dict[str, tuple[float, dict]] = {}
BT_TTL = 6 * 3600
BT_MIN_TEST = 250        # mindestens ein Jahr Prüftage


def run_backtest(tickers: list[str], weights: list[float]) -> dict:
    """Fünf Jahre Kurse laden und alle Methoden rollierend prüfen. Ergebnis 6 Stunden im Speicher."""
    if len(tickers) != len(weights) or any(not (w >= 0) for w in weights) or sum(weights) <= 0:
        raise DataError("Ungültige Gewichte.")
    tot = sum(weights)
    w = [x / tot for x in weights]
    key = json.dumps([[t, round(x, 4)] for t, x in sorted(zip(tickers, w))])
    hit = BT_CACHE.get(key)
    if hit and time.time() - hit[0] < BT_TTL:
        return hit[1]
    data = long_returns(tickers)
    X = data["returns"]
    T = len(X)
    window = backtest.WINDOW if T >= backtest.WINDOW + BT_MIN_TEST else 250
    if T < window + BT_MIN_TEST:
        short = ", ".join(f"{x['name']} (seit {x['since'][:7]})" for x in data["limited_by"]) or "einige Positionen"
        raise DataError(f"Für den Backtest braucht Covara mindestens zwei Jahre gemeinsame Kurse. Zu kurz: {short}.")
    out = backtest.run(X, w, data["dates"], window=window)
    out["limited_by"] = data["limited_by"]
    BT_CACHE[key] = (time.time(), out)
    return out


@app.get("/api/samples")
def api_samples(request: Request):
    """Drei Beispieldepots für den Methodenvergleich (Gewichte in Prozent bzw. gleich)."""
    need_login(request)
    return SAMPLES


@app.post("/api/backtest")
def api_backtest(body: BacktestIn, request: Request):
    """VaR-Backtesting: alle fünf Methoden an bis zu zehn Jahren Vergangenheit, Kupiec, Christoffersen, Ampel."""
    need_login(request)
    return yahoo(lambda: run_backtest(body.tickers, body.weights))


class StressIn(BaseModel):
    tickers: list[str] = Field(min_length=1, max_length=40)
    weights: list[float] = Field(min_length=1, max_length=40)


ST_CACHE: dict[str, tuple[float, dict]] = {}


def run_stress(tickers: list[str], weights: list[float]) -> dict:
    """Echte Krisen (2020, 2022, August 2024) mit den heutigen Gewichten, kaufen und halten. 6 Stunden im Speicher."""
    if len(tickers) != len(weights) or any(not (w >= 0) for w in weights) or sum(weights) <= 0:
        raise DataError("Ungültige Gewichte.")
    tot = sum(weights)
    w = [x / tot for x in weights]
    key = json.dumps([[t, round(x, 4)] for t, x in sorted(zip(tickers, w))])
    hit = ST_CACHE.get(key)
    if hit and time.time() - hit[0] < BT_TTL:
        return hit[1]
    data = long_prices(tickers)
    order = {t: x for t, x in zip([norm(t) for t in tickers], w)}
    crises = stress.run(data["prices"], data["market"], data["market_usd"], [order[t] for t in data["tickers"]], data["names"])
    if not crises:
        raise DataError("Für die echten Krisen fehlen gerade die Kurse des S&P 500 bei Yahoo Finance.")
    out = {"tickers": data["tickers"], "crises": crises}
    ST_CACHE[key] = (time.time(), out)
    return out


@app.post("/api/stress")
def api_stress(body: StressIn, request: Request):
    """Stresstests mit echten Krisenkursen: Verlust bis zum Tiefpunkt, Erholungszeit, Vergleich mit dem S&P 500."""
    need_login(request)
    return yahoo(lambda: run_stress(body.tickers, body.weights))


class ResolveItem(BaseModel):
    symbol: str | None = Field(default=None, max_length=40)
    isin: str | None = Field(default=None, max_length=20)


class ResolveIn(BaseModel):
    items: list[ResolveItem] = Field(min_length=1, max_length=60)


@app.post("/api/resolve")
def api_resolve(body: ResolveIn, request: Request):
    """Prüft Symbole gegen Yahoo Finance (Name, Währung, Kurs in Euro, Länge der Historie)."""
    need_login(request)
    return yahoo(lambda: resolve([i.model_dump() for i in body.items]))


MAX_POSITIONS = 60


def _show(v) -> str:
    if isinstance(v, float):
        return f"{v:.6f}".rstrip("0").rstrip(".").replace(".", ",")
    return str(v)


def _mapping(raw: str | None) -> dict:
    """Zuordnung aus dem Browser: {"datei.csv": {"name": 0, "isin": 2, "ticker": null, "qty": 3}}."""
    if not raw:
        return {}
    try:
        m = json.loads(raw)
    except json.JSONDecodeError:
        raise HTTPException(422, "Die Spalten-Zuordnung ist ungültig.")
    ok = lambda v: v is None or (isinstance(v, int) and v >= 0)
    return {f: {k: v.get(k) for k in FIELDS if ok(v.get(k))} for f, v in m.items() if isinstance(v, dict)}


@app.get("/api/features")
def api_features(request: Request):
    """Was dieser Server kann: Gemini-Import nur mit GEMINI_API_KEY."""
    need_login(request)
    return {"gemini": gemini.available()}


@app.post("/api/import")
def api_import(request: Request, files: list[UploadFile] = File(...), mapping: str | None = Form(None)):
    """CSV/Excel lesen und Spalten erkennen (oder Zuordnung aus dem Browser nutzen), PDF/Bilder über Gemini, danach Yahoo-Abgleich.

    Ist die Erkennung unsicher und kommt keine Zuordnung mit, gibt es nur die Tabellen-Vorschau (need_map = true).
    """
    need_login(request)
    given = _mapping(mapping)
    try:
        tables, docs = load([(f.filename or "Datei", f.file.read()) for f in files])
    except ReadError as e:
        raise HTTPException(422, str(e))
    warnings: list[str] = []

    info, pos, skipped = [], [], []
    for t in tables:
        auto, sure = guess(t)
        m = given.get(t["file"]) or auto
        info.append({"file": t["file"], "columns": t["columns"], "mapping": m, "sure": sure or t["file"] in given,
                     "preview": [[_show(c) for c in r] for r in t["rows"][:6]], "n": len(t["rows"])})
        if m.get("qty") is None or not any(m.get(f) is not None for f in ("name", "isin", "ticker")):
            continue
        p, s = positions(t, m)
        pos += p
        skipped += s
    need_map = any(not x["sure"] for x in info)
    if need_map:
        return {"need_map": True, "tables": info, "rows": [], "warnings": warnings, "skipped": []}

    # PDFs und Bilder: Gemini liest die Positionen. Scheitert das, laufen die Tabellen trotzdem weiter.
    if docs:
        try:
            got = gemini.extract(docs)
            pos += got["positions"]
            warnings += got["warnings"]
        except ReadError as e:
            if not tables:
                raise HTTPException(422, str(e))
            warnings.append(f"{', '.join(n for n, _ in docs)}: {e}")
    if len(pos) > MAX_POSITIONS:
        warnings.append(f"Nur die ersten {MAX_POSITIONS} von {len(pos)} Positionen übernommen.")
        pos = pos[:MAX_POSITIONS]

    # Zeilen nur mit Namen: Symbol über die Yahoo-Suche finden
    todo = [k for k, p in enumerate(pos) if not (p["symbol"] or p["isin"])]
    found = yahoo(lambda: search_names([pos[k]["name"] for k in todo])) if todo else []
    searched = set()
    for k, hit in zip(todo, found):
        if hit:
            pos[k]["symbol"] = hit
            searched.add(k)

    checked = yahoo(lambda: resolve([{"symbol": p["symbol"], "isin": p["isin"]} for p in pos])) if pos else []

    # Rückfall: Ticker/ISIN nicht gefunden (z. B. "ULVR" ohne Börsen-Endung) → über den Namen suchen
    miss = [k for k, c in enumerate(checked)
            if not c["symbol"] or c["reason"] == "Bei Yahoo Finance nicht gefunden"
            if k not in searched and pos[k]["name"] not in (pos[k]["symbol"], pos[k]["isin"])]
    if miss:
        hits = yahoo(lambda: search_names([pos[k]["name"] for k in miss]))
        again = [(k, h) for k, h in zip(miss, hits) if h]
        if again:
            redo = yahoo(lambda: resolve([{"symbol": h, "isin": None} for _, h in again]))
            for (k, _), c in zip(again, redo):
                if c["ok"]:
                    checked[k] = c
                    searched.add(k)

    def note(k, p, c):
        if c.get("fixed_from"):
            return f"Symbol {c['fixed_from']} passte nicht zur ISIN, ersetzt durch {c['symbol']}"
        if k in searched:
            return "Symbol aus dem Namen gesucht, bitte prüfen"
        if p["quantity"] is None:
            return "Keine Stückzahl erkannt"
        return p.get("note")

    rows = [{**c, "name_file": p["name"], "isin": p["isin"], "quantity": p["quantity"], "note": note(k, p, c)}
            for k, (p, c) in enumerate(zip(pos, checked))]
    if not rows:
        warnings.append("Keine Wertpapierpositionen gefunden." + (" Stimmt die Spalten-Zuordnung?" if tables else ""))
    return {"need_map": False, "tables": info, "rows": rows, "warnings": warnings, "skipped": skipped}


app.mount("/static", StaticFiles(directory=FRONTEND / "static"), name="static")
