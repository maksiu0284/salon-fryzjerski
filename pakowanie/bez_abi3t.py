"""Usuwa z pliku wymagań Windows sumy paczek „abi3t” (np. cryptography-…-cp315-abi3.abi3t-win_amd64.whl).

Takie paczki wymagają python3t.dll, której PyInstaller nie dołącza do programu dla Windows. Bez tych sum
pip wybiera zwykłą paczkę abi3 tej samej wersji. Uruchamiane przez pakowanie/odswiez-wymagania.sh.
Użycie: python pakowanie/bez_abi3t.py pakowanie/windows/requirements-windows-x64.lock
"""
import json
import re
import sys
import urllib.request
from pathlib import Path


def pliki(nazwa, wersja):
    with urllib.request.urlopen(f"https://pypi.org/pypi/{nazwa}/{wersja}/json", timeout=30) as r:  # nosec B310
        return {u["digests"]["sha256"]: u["filename"] for u in json.load(r)["urls"]}


def main(sciezka):
    p = Path(sciezka)
    wynik, mapa, usuniete = [], {}, []
    for w in p.read_text(encoding="utf-8").splitlines(keepends=True):
        m = re.match(r"^([A-Za-z0-9_.-]+)==([^ ;\\]+)", w)
        if m:
            mapa = pliki(m[1], m[2])
            wynik.append(w)
            continue
        h = re.match(r"^\s+--hash=sha256:([0-9a-f]{64})", w)
        if h and "abi3t" in mapa.get(h[1], ""):
            usuniete.append(mapa[h[1]])
            continue
        wynik.append(w)
    tekst = re.sub(r"(--hash=sha256:[0-9a-f]{64}) \\\n(?!\s+--hash)", r"\1\n", "".join(wynik))
    p.write_text(tekst, encoding="utf-8")
    for f in usuniete:
        print("bez paczki abi3t:", f)


if __name__ == "__main__":
    main(sys.argv[1])
