# Covara Risk Studio

Uni-Projekt: Portfolio-Risiko für Aktien und ETFs mit Value at Risk, Faktor-Analyse und Risiko-Wetter (Schwankungsprognose mit Terminen). Kurse kommen von Yahoo Finance (yfinance).

## Starten (lokal)

Im Projektordner (nach dem Entpacken heißt er `covara-risk-studio`):

```bash
cd covara-risk-studio
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env    # optional: GEMINI_API_KEY eintragen (nur für PDF/Screenshots nötig)
.venv/bin/uvicorn backend.main:app --reload --port 8010
```

Dann im Browser: http://localhost:8010 und mit dem Demo-Zugang einloggen.

## Seiten

| URL | Inhalt |
| --- | --- |
| `/` | Landing Page mit Trailer (synthetische Beispieldaten) |
| `/login` | Login-Seite: Konto (Supabase) oder Demo-Zugang |
| `/datenschutz` | Datenschutz & Impressum (auch unter `/impressum`) |
| `/app` | Studio (nur nach Login), sechs Bereiche, siehe unten |
| `/api/docs` | API-Dokumentation |

API-Endpunkte (alle außer Login brauchen die Demo-Sitzung):

| Endpunkt | Inhalt |
| --- | --- |
| `POST /api/history` | Tagesrenditen in Euro, S&P 500, Faktor-ETFs; zusätzlich `vix: {dates, level}` (^VIX auf die Handelstage gelegt) oder `null` |
| `POST /api/events` | `{tickers: [...]}` → je Ticker `{past: [...], next: [...]}`: vergangene Quartalszahlen-Termine und die der nächsten 95 Tage (Yahoo Finance, 12 Stunden Cache, Fehler ergeben leere Listen) |
| `GET /api/macro` | Fed-Zinsentscheide und US-Inflationsdaten aus `backend/data/macro_events.json` |
| `POST /api/stress` | `{tickers, weights}` → echte Krisen 2020, 2022 und August 2024: Verlust bis zum Tiefpunkt, Erholungszeit, Vergleich mit dem S&P 500, je Aktie (siehe unten), 6 Stunden Cache |
| `POST /api/backtest` | `{tickers, weights}` → VaR-Backtesting aller fünf Methoden über bis zu zehn Jahre (siehe unten), 6 Stunden Cache |
| `POST /api/first-dates` | `{tickers: [...]}` → erster Handelstag je Symbol bei Yahoo, für den Hinweis „damals nicht an der Börse“ in den Gedankenspielen (24 Stunden Cache) |
| `GET /api/samples` | drei Beispieldepots für den Methodenvergleich (konzentriert, breit gestreut, defensiv) |

Bereiche im Studio (Hash in der Adresse):

| Hash | Bereich | Inhalt |
| --- | --- | --- |
| `#depot` | Depot laden | Import aus CSV oder Excel (Spalten automatisch erkannt, sonst per Auswahl zugeordnet), PDF oder Screenshot (Google Gemini), oder Demo-Portfolio |
| `#portfolio` | Portfolio | Urteil gegen einen S&P-500-ETF, die 3 wichtigsten Punkte mit Wirkung in Euro, Übersetzung der Zahlen, Wertverlauf, Risikoklasse, Positionen, Sektoren, Kennzahlen, Drawdown |
| `#risiko` | Risiko | drei Abschnitte: Verlust (VaR, ES, Histogramm), Aktien (Risikobeiträge, Was-wäre-wenn), Faktoren (Stil-Profil, Euro-Wirkung je Faktor) |
| `#vola` | Risiko-Wetter | Wetter für heute, 1 Woche, 1 Monat, 3 Monate; Schwankung mit Prognose-Fächer und Terminen; was kommt; Sturmtreiber; Markt gegen Modell (VIX); Trefferquote; VaR mit Prognose |
| `#stress` | Stresstests | Antwort zuerst: drei echte Krisen (2020, 2022, August 2024) mit Kursen von damals, Erholungszeit, Verlauf gegen den S&P-500-ETF, Verlust je Aktie; dazu 2008 und 2000 als Gedankenspiele und ein eigenes Szenario |
| `#modell` | Modell-Check | Backtesting für dein Depot oder ein Beispieldepot: Ausreißer je Methode, Urteil, Ampel, Verlauf mit VaR-Linie, „Warum die Methoden so abschneiden“, Vergleichstabelle Methoden × Depots mit Fazit; Teststatistiken unter „Für Profis“ |
| `#einstellungen` | Einstellungen | Sicherheit und Zeitraum der Risikomessung, Farbmodus |

Jede Seite folgt demselben Muster: Urteil mit Maßstab, Übersetzung in Alltagssprache, Hebel mit Wirkung in Euro.
Fachdetails (Methodenvergleich, t-Werte, R², Alpha, GARCH-Parameter, Tracking Error, Calmar, Sortino) stehen eingeklappt
unter „Für Profis“. Alte Links funktionieren weiter: `#uebersicht` und `#kennzahlen` führen zu `#portfolio`,
`#beitraege` und `#faktoren` zu `#risiko` und springen dort zum passenden Abschnitt.

## Wie gerechnet wird

- **Backend (`backend/`)**: lädt zwei Jahre Tagesschlusskurse über yfinance, rechnet sie in Euro um und liefert
  die Tagesrenditen plus den S&P 500 (`^GSPC`) als Markt. Zusätzlich die Faktor-ETFs IWM, IVE, IVW, MTUM, QUAL
  und USMV (fehlt einer, entfällt nur dieser Faktor). Kurse werden je Symbol 6 Stunden gecacht.
- **Browser (`frontend/static/app.js`)**: rechnet alles Weitere in `compute()`, die Ergebnisse hängen an `D`.
- **Value at Risk / Expected Shortfall**: historisch aus überlappenden Zeiträumen (1, 10 oder 21 Tage) der letzten
  zwei Jahre. Unter „Für Profis“ zusätzlich parametrisch, Monte Carlo und Cornish-Fisher.
- **Vergleich mit einem S&P-500-ETF** (`D.etf`): gleicher Betrag, gleiche Sicherheit, gleicher Zeitraum, VaR genauso
  historisch gerechnet. Volatilität = Standardabweichung der Tagesrenditen × √252. Ampel nach
  Verhältnis Depot-Volatilität / ETF-Volatilität: unter 0,9 ruhiger, bis 1,15 wie der Markt, bis 1,4 erhöht, darüber hoch.
- **Übersetzung** (`D.mean`): Überschreitungen pro Jahr = (1 − Sicherheit) × 252 / Zeitraum in Tagen.
  Verlustjahr: Wahrscheinlichkeit für ein Jahr im Minus unter Normalverteilung, als „etwa jedes X. Jahr“.
- **Die 3 wichtigsten Punkte** (`D.levers`): alle Kandidaten bekommen eine Wirkung in Euro, die drei größten werden gezeigt.
  - Klumpen: Aktie mit Risikoanteil über 1,3 × Gewicht und über 12 %; Gewicht auf 2/3, übrige anteilig größer;
    Wirkung = Änderung des parametrischen VaR (dieselbe Rechnung wie der Was-wäre-wenn-Regler).
  - Streuung: firmenspezifischer Risikoanteil über 15 %; 5 weitere gleich gewichtete Aktien senken diese Varianz um
    den Faktor n/(n+5).
  - Stil: Stil-Faktor mit |t| ≥ 2 und größtem |Beta|; Wirkung = |Beta| × 10 % × Depotwert.
  - Sektor: größter Sektor über 35 %; Wirkung, wenn er auf 25 % sinkt.
  - Wetter: Risiko-Wetter der nächsten Woche mindestens „Unruhig“; Wirkung = VaR 1 Woche (Prognose) − VaR 1 Woche (normal).
  - Gibt es weniger als drei, füllen positive Hinweise auf.
- **Risikobeiträge**: Euler-Zerlegung der Varianz (Anteil am Risiko gegen Gewicht).
- **Faktoren**: Regression der Depotrendite auf Markt, Größe (IWM − S&P 500), Value (IVE − IVW), Momentum,
  Qualität und Geringe Schwankung (jeweils ETF − S&P 500). Daraus das Stil-Profil als Satz, die Euro-Wirkung je
  Faktor bei 10 % Rückstand und die Risikozerlegung (Faktoren gegen firmenspezifisch).
- **Risiko-Wetter** (`D.w2`, Modell in `app.js` ab „Risiko-Wetter: Modell“):
  - GJR-GARCH(1,1) mit Varianz-Targeting ω = v0·(1 − α − γ/2 − β); α, γ, β per Maximum Likelihood auf einem groben
    Gitter (α 0–0,20, γ 0–0,30, β 0,60–0,99), danach zweimal feiner. GARCH(1,1) zum Vergleich (Log-Likelihood, AIC).
  - Prognose per gefilterter historischer Simulation: 2.000 Pfade × 63 Handelstage, je Tag ein zufälliges
    standardisiertes Residuum; daraus Perzentile 10/25/50/75/90 der Jahres-Schwankung und VaR/ES für 1, 5, 21, 63 Tage.
  - Termine: Aktien-Multiplikator m = Median max(|r_D|, |r_D+1|) an vergangenen Quartalszahlen / Median |r|
    (mindestens 1, ab 3 Terminen), Aufschlag Δvar = w²σ²(m² − 1). Fed und CPI: Multiplikator aus dem S&P 500 an
    vergangenen Terminen (sonst 1,3), Aufschlag β²σ_M²(m² − 1). Zukünftige Handelstage = Mo–Fr.
  - Stufen nach Median-Schwankung / Langfrist-Schwankung: Ruhig < 0,85, Wechselhaft < 1,15, Unruhig < 1,5, sonst Sturm;
    eine Stufe höher, wenn ein Termintag allein 1,5 erreicht.
  - Sturmtreiber: 5-Tage-GJR-Prognose je Aktie (α, γ, β des Depots, eigene Langfrist-Varianz) plus Termin-Aufschläge,
    Euler-Beiträge; Hebel = Gewicht des größten Treibers halbieren, Wirkung auf den parametrischen 1-Wochen-VaR.
  - Markt gegen Modell: √(β²·(VIX/100)² + firmenspezifische Varianz p.a.) gegen die 1-Monats-Prognose, ±15 %.
  - Trefferquote: Parameter nur auf den ersten 250 Handelstagen, danach fest vorwärts gefiltert; je Wochenstart
    300 Pfade × 5 Tage, Treffer, wenn die tatsächliche Wochen-Schwankung im 10–90-%-Band liegt; Vergleich mit
    „wie zuletzt“ (20-Tage-Schwankung).
  - Datenquellen: Quartalszahlen von Yahoo Finance; Fed-Termine von federalreserve.gov (FOMC-Kalender, zweiter
    Sitzungstag); CPI-Termine von bls.gov (Release-Kalender); VIX (^VIX) von Yahoo Finance.
- **Modell-Check / Backtesting** (`backend/backtest.py`, nur numpy): lädt zehn Jahre Kurse in Euro (`data.long_returns`), damit
  Corona 2020 und der Zinsschock 2022 im Prüfzeitraum liegen,
  schätzt für jeden Prüftag den 1-Tages-VaR nur mit den 500 Handelstagen davor (rollierend, Gewichte von heute) und zählt
  Überschreitungen. Methoden: historisch, Normalverteilung, Monte Carlo (multivariat normal), Cornish-Fisher und GJR-GARCH(1,1)
  mit gefilterter historischer Simulation (Parameter alle 21 Tage neu geschätzt). Tests: Kupiec (Anzahl), Christoffersen
  (Unabhängigkeit), bedingte Abdeckung, Basler Ampel (Binomial, grün < 95 %, gelb < 99,99 %). Urteil: Kupiec auf 5 % →
  „Trifft“, „Unterschätzt“ (zu viele Ausreißer) oder „Zu vorsichtig“ (zu wenige); „Trifft knapp“ bei gelber Ampel oder gehäuften
  Ausreißern. Mit kürzerer Historie schätzt Covara mit 250 Tagen; unter zwei Jahren gemeinsamer Kurse gibt es eine Meldung.
  Methodenvergleich: dieselbe Prüfung für drei Beispieldepots (`SAMPLES` in `backend/main.py`), im Browser nacheinander im
  Hintergrund geladen; die Vergleichstabelle zieht ein Fazit, welche Methode bei den meisten Depots trifft oder unterschätzt.
  Antworten werden per GZip komprimiert.
- **Stresstests mit echten Krisen** (`backend/stress.py`): Hoch und Tief jeder Krise kommen aus dem S&P 500 in Dollar
  (19.02.–23.03.2020, 03.01.–12.10.2022, 16.07.–05.08.2024). Zu Beginn wird das Depot mit den heutigen Gewichten
  gekauft und danach gehalten (kein Umschichten), mit echten Kursen in Euro. Aktien ohne Kurse zu Beginn der Krise
  folgen dem Markt mit ihrem Beta und sind als „geschätzt“ markiert, samt Anteil am Depot. Erholungszeit: Kalendertage
  ab Krisenbeginn, bis der Wert wieder den Stand vor der Krise erreicht, sonst „noch nicht erholt“.
- **Gedankenspiele 2008 und 2000**: Beta × Marktbewegung + geschätzter Sektoraufschlag; der ETF verliert genau die Marktbewegung.
- **Depot-Import** (`backend/importer.py`, `POST /api/import`): liest CSV (Trennzeichen `;` `,` Tab) und Excel (.xlsx),
  sucht die Kopfzeile in den ersten 15 Zeilen und erkennt Name, ISIN, Ticker und Stückzahl an typischen Überschriften
  (z. B. „Wertpapierbezeichnung“, „Stück/Nominale“, „Anzahl“, „Quantity“), ISINs auch am Inhalt. Deutsche und englische
  Zahlen (`1.234,5` / `1,234.5`) werden verstanden, Summen- und Bargeldzeilen übersprungen. Ist die Erkennung unsicher,
  ordnet man die Spalten im Browser per Auswahl zu (`mapping` im Formular). Zeilen ohne ISIN/Ticker und nicht gefundene
  Ticker sucht Covara über den Namen bei Yahoo Finance (Hinweis „bitte prüfen“). Danach Prüfliste wie gehabt.
- **PDF/Screenshot-Import** (`backend/gemini.py`): schickt PDF, PNG, JPG, WEBP oder HEIC an Google Gemini
  (`gemini-3.5-flash-lite`, Gratis-Kontingent; per `GEMINI_MODEL` änderbar) und bekommt Positionen als JSON nach festem
  Schema zurück. Nur mit `GEMINI_API_KEY` auf dem Server, sonst eine verständliche Meldung; CSV/Excel gehen immer.
  Achtung: Im Gratis-Kontingent darf Google die Inhalte zur Verbesserung seiner Produkte nutzen. Die App weist darauf hin.
- **Konten** (`backend/auth.py`, `frontend/static/login.js`, `supabase/schema.sql`): Anmeldung mit E-Mail und Passwort
  über Supabase (Bestätigungsmail, Passwort vergessen, Passwort ändern, Konto löschen). Der Browser kennt nur den
  Publishable Key; die Tabelle `depots` (eine Zeile pro Nutzer: Depot + Einstellungen) ist per Row Level Security
  geschützt, jeder sieht nur seine eigene Zeile. Das Backend prüft das Anmelde-Token einmal bei Supabase
  (`POST /api/session`) und setzt dann sein Cookie. Ein Secret- oder service_role-Key wird nirgends gebraucht.
  Ohne `SUPABASE_URL`/`SUPABASE_PUBLISHABLE_KEY` gibt es nur den Demo-Zugang. Der Demo-Zugang speichert nichts auf dem Server.
- Der Trailer auf der Startseite nutzt ein festes Beispielportfolio mit simulierten Kursen.

Hebel zeigen, was eine Änderung bewirken würde. Das ist keine Anlageberatung.

## Tests

```bash
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest
```

Prüft den Import (CSV/Excel, Zahlenformate, Fehlermeldungen), die Datenpipeline mit festen Kursen statt Yahoo
(Euro-Umrechnung auch für Pence, Feiertage, Lücken vor dem Börsengang, Fehlermeldungen), Anmeldung und Sicherheit
(kein Secret- oder service_role-Key im Browser, Token-Prüfung, Sitzung und Abmelden), die API (Login-Schutz, lesbare
Fehler bei Yahoo-Ausfall, Cache, Versionsnummern an CSS/JS, Termin-Kalender aktuell), das Glossar, den
Backtesting-Rechenkern (bekannte Werte: Basler Ampel, Kupiec von Hand, simulierte Daten), die echten Stresstests
(Krisenfenster, kaufen und halten, Beta-Schätzung, Erholungszeit) und mit Node den Rechenkern im
Browser (`frontend/static/core.js`). Kein Test braucht Internet.

## Schlüssel und Einstellungen (.env)

Schlüssel (`GEMINI_API_KEY` für PDF/Screenshots, `SUPABASE_URL` und `SUPABASE_PUBLISHABLE_KEY` für Konten) gehören in die Datei `.env` im Projektordner. Sie ist in `.gitignore`
eingetragen und wird **nie** zu GitHub gepusht. Als Vorlage dient `.env.example`:

```bash
cp .env.example .env   # Schlüssel eintragen und Server neu starten
```

Der Server liest die Datei beim Start (`python-dotenv`); die Werte bleiben auf dem Server. Einzige Ausnahme: Supabase-Adresse und Publishable Key gehen an den Browser
(`GET /api/config`); beide sind laut Supabase öffentlich, geschützt wird über Row Level Security.
