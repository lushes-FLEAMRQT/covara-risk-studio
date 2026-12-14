"""Startet die Prüfung des Browser-Rechenkerns (core.js) mit Node, falls installiert."""
import shutil
import subprocess
from pathlib import Path

import pytest


@pytest.mark.skipif(not shutil.which("node"), reason="Node.js nicht installiert")
def test_core_js():
    r = subprocess.run(["node", str(Path(__file__).with_name("core_check.mjs"))], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr or r.stdout


@pytest.mark.skipif(not shutil.which("node"), reason="Node.js nicht installiert")
def test_glossar_js():
    """Glossar: eindeutige Begriffe und Schreibweisen, gültige Suchmuster, höchstens drei Sätze je Erklärung."""
    r = subprocess.run(["node", str(Path(__file__).with_name("glossar_check.mjs"))], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr or r.stdout
