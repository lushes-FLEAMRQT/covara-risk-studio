"""Rechenkern des Backtestings: bekannte Werte aus der Literatur und simulierte Daten mit bekannter Wahrheit."""
import math

import numpy as np
import pytest

from backend import backtest as bt


def test_normalquantile():
    assert bt.norm_ppf(0.99) == pytest.approx(2.326348, abs=1e-6)
    assert bt.norm_ppf(0.95) == pytest.approx(1.644854, abs=1e-6)
    assert bt.norm_ppf(0.01) == pytest.approx(-2.326348, abs=1e-6)


def test_chi2():
    assert bt.chi2_sf(3.841459, 1) == pytest.approx(0.05, abs=1e-6)
    assert bt.chi2_sf(5.991465, 2) == pytest.approx(0.05, abs=1e-6)


@pytest.mark.parametrize("x,want", [(0, "gruen"), (4, "gruen"), (5, "gelb"), (9, "gelb"), (10, "rot")])
def test_basler_ampel_250_tage_99(x, want):
    assert bt.zone(x, 250, 0.01) == want


def test_kupiec_genau_erwartet_ist_perfekt():
    k = bt.kupiec(10, 1000, 0.01)
    assert k["lr"] == pytest.approx(0, abs=1e-12) and k["p"] == pytest.approx(1)


def test_kupiec_von_hand():
    # 250 Tage, 99 %, 8 Überschreitungen: LR = −2[242 ln .99 + 8 ln .01 − 242 ln(242/250) − 8 ln(8/250)]
    want = -2 * (242 * math.log(.99) + 8 * math.log(.01) - 242 * math.log(242 / 250) - 8 * math.log(8 / 250))
    assert bt.kupiec(8, 250, 0.01)["lr"] == pytest.approx(want)
    assert bt.kupiec(8, 250, 0.01)["p"] < 0.05


def test_kupiec_null_ueberschreitungen():
    k = bt.kupiec(0, 1000, 0.05)          # viel zu wenige: Modell überschätzt
    assert k["p"] < 1e-6
    assert bt.verdict(0, 1000, 0.05, k["p"]) == "ueberschaetzt"


def test_christoffersen_erkennt_haeufung():
    gehaeuft = np.zeros(500, int)
    gehaeuft[100:110] = 1                  # zehn Überschreitungen am Stück
    verteilt = np.zeros(500, int)
    verteilt[::50] = 1                     # zehn, gleichmäßig verteilt
    assert bt.christoffersen(gehaeuft)["p"] < 0.001
    assert bt.christoffersen(verteilt)["p"] > 0.05


def test_binomial():
    assert bt.binom_cdf(4, 250, 0.01) == pytest.approx(0.8922, abs=1e-4)


def test_gjr_findet_parameter():
    rng = np.random.default_rng(1)
    a, g, b, v = 0.05, 0.10, 0.85, 1e-4
    w = v * (1 - a - g / 2 - b)
    s2, r = v, []
    for _ in range(3000):
        x = math.sqrt(s2) * rng.standard_normal()
        r.append(x)
        s2 = w + (a + (g if x < 0 else 0)) * x * x + b * s2
    f = bt.gjr_fit(np.array(r))
    assert 0.75 < f["b"] < 0.95 and f["g"] > 0.02


def _gbm(T=900, n=3, seed=2):
    rng = np.random.default_rng(seed)
    return rng.standard_normal((T, n)) * 0.01 + 0.0003


def test_normalverteilte_daten_alle_treffen():
    X = _gbm()
    out = bt.run(X, np.array([0.5, 0.3, 0.2]), [f"d{i}" for i in range(len(X))], levels=(0.95,), window=250)
    res = {m["key"]: m for m in out["levels"]["0.95"]}
    assert len(out["dates"]) == len(X) - 250 == len(out["loss"])
    for k in ("hist", "param", "mc", "cf"):
        assert res[k]["verdict"] == "trifft", (k, res[k]["x"], res[k]["expected"])
    # Normalverteilung und Monte Carlo (ebenfalls normal) liegen fast gleich
    assert abs(res["param"]["avg"] - res["mc"]["avg"]) / res["param"]["avg"] < 0.03


def test_schwankungsphasen_normalverteilung_unterschaetzt_garch_nicht():
    rng = np.random.default_rng(3)
    vol = np.where((np.arange(1500) // 150) % 2 == 0, 0.006, 0.025)   # ruhige und stürmische Phasen
    x = rng.standard_normal(1500) * vol
    X = np.column_stack([x, x])
    out = bt.run(X, np.array([0.5, 0.5]), [str(i) for i in range(1500)], levels=(0.99,), window=500)
    res = {m["key"]: m for m in out["levels"]["0.99"]}
    # Mischung aus ruhigen und stürmischen Phasen hat dicke Ränder: die Normalverteilung unterschätzt bei 99 %
    assert res["param"]["verdict"] == "unterschaetzt" and res["param"]["zone"] == "rot"
    assert res["garch"]["verdict"] == "trifft" and res["hist"]["verdict"] == "trifft"
