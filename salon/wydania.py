"""Dobrowolne sprawdzenie publicznego przekierowania, bez przekazywania danych salonu."""
import time
import re
import urllib.request
from . import WERSJA, STRONA_PROJEKTU
from .baza import polaczenie, ustawienie, zapisz_ustawienie
from .instalacja import numer


def nowsza(s):
    return bool(re.fullmatch(r"[0-9]{1,6}\.[0-9]{1,6}\.[0-9]{1,6}", s)) and numer(s) > numer(WERSJA)


def sprawdz():
    with polaczenie() as c:
        if ustawienie(c, "szukaj_wydan", "0") != "1":
            return
        if time.time() - float(ustawienie(c, "ostatnia_proba_wydania", "0")) < 86400:
            return
        zapisz_ustawienie(c, "ostatnia_proba_wydania", str(time.time()))
    url = STRONA_PROJEKTU + "/releases/"
    with urllib.request.urlopen(urllib.request.Request(url + "latest", method="HEAD"), timeout=6) as r:
        if not r.url.startswith(url + "tag/v"):
            return
        v = r.url.removeprefix(url + "tag/v")
        if nowsza(v):
            with polaczenie() as c:
                zapisz_ustawienie(c, "najnowsze_wydanie", v)


def harmonogram(stop):
    while not stop.is_set():
        try:
            sprawdz()
        except Exception:
            pass  # Niedostępność sieci nie blokuje pracy salonu.
        stop.wait(300)
