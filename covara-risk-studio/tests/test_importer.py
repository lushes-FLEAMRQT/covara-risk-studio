"""Depot-Import: Kopfzeile finden, Spalten erkennen, Zahlen lesen, Fehler verständlich melden."""
import io

import pytest
from openpyxl import Workbook

from backend.importer import ReadError, guess, load, positions, qty_value, read_table


def table(name, text):
    t = {"file": name, **read_table(name, text.encode("utf-8"))}
    m, sure = guess(t)
    return t, m, sure


def test_deutscher_export_mit_vorspann_und_summe():
    csv = ("Depotübersicht vom 14.12.2026;;;\n"
           ";;;\n"
           "Wertpapierbezeichnung;ISIN;Stück/Nominale;Kurs\n"
           "Apple Inc.;US0378331005;12,5;210,30\n"
           "SAP SE;DE0007164600;1.234;180,00\n"
           "Summe;;;99.999,00\n")
    t, m, sure = table("depot.csv", csv)
    assert sure
    assert t["columns"][m["name"]] == "Wertpapierbezeichnung"
    assert t["columns"][m["qty"]] == "Stück/Nominale"   # nicht die Kurs-Spalte
    pos, _ = positions(t, m)
    assert [p["isin"] for p in pos] == ["US0378331005", "DE0007164600"]
    assert [p["quantity"] for p in pos] == [12.5, 1234]    # Summenzeile fällt weg


def test_englischer_export_mit_komma_trenner():
    t, m, sure = table("export.csv", "Symbol,Name,Quantity\nAAPL,Apple,\"1,250\"\nMSFT,Microsoft,3.5\n")
    assert sure
    pos, _ = positions(t, m)
    assert [(p["symbol"], p["quantity"]) for p in pos] == [("AAPL", 1250), ("MSFT", 3.5)]


def test_isin_am_inhalt_erkannt():
    t, m, _ = table("x.csv", "Titel;Kennung;Anzahl\nApple;US0378331005;3\nSAP;DE0007164600;4\n")
    assert m["isin"] == 1


def test_isin_in_ticker_spalte():
    t, m, _ = table("x.csv", "Titel;Code-Nr;Anzahl\nApple;US0378331005;3\n")
    pos, _ = positions(t, m)
    assert pos[0]["isin"] == "US0378331005" and pos[0]["symbol"] is None


def test_unsichere_erkennung_ohne_kopfzeile():
    _, _, sure = table("roh.csv", "Apple;3\nSAP;4\n")
    assert not sure                                      # Browser fragt dann per Auswahl nach


@pytest.mark.parametrize("raw,comma,want", [
    ("35,5", True, 35.5), ("1.234,5", True, 1234.5), ("1,234.5", False, 1234.5),
    ("12 Stk.", False, 12), ("0", False, None), ("abc", False, None), (7.0, False, 7.0),
])
def test_stueckzahlen(raw, comma, want):
    assert qty_value(raw, comma) == want


def test_excel():
    wb = Workbook()
    ws = wb.active
    ws.append(["Name", "Ticker", "Anzahl"])
    ws.append(["Apple", "AAPL", 10])
    buf = io.BytesIO()
    wb.save(buf)
    tables, docs = load([("depot.xlsx", buf.getvalue())])
    pos, _ = positions(tables[0], guess(tables[0])[0])
    assert docs == [] and pos[0]["symbol"] == "AAPL" and pos[0]["quantity"] == 10


def test_pdf_geht_an_gemini():
    tables, docs = load([("auszug.pdf", b"%PDF-1.4")])
    assert tables == [] and docs[0][0] == "auszug.pdf"


@pytest.mark.parametrize("files,msg", [
    ([], "Keine Datei"),
    ([("leer.csv", b"")], "leer"),
    ([("alt.xls", b"x")], "altes Excel"),
    ([("bild.gif", b"x")], "GIF"),
    ([(f"{i}.csv", b"a") for i in range(6)], "Höchstens"),
])
def test_fehlermeldungen(files, msg):
    with pytest.raises(ReadError, match=msg):
        load(files)
