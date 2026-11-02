import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


@pytest.fixture
def conn(tmp_path, monkeypatch):
    monkeypatch.setenv("SALON_DANE", str(tmp_path))
    from salon.baza import polaczenie, przygotuj_baze
    przygotuj_baze()
    with polaczenie() as c:
        yield c


@pytest.fixture
def salon(conn):
    from salon.logika import dostep, pracownicy
    dostep.kreator(conn, "Salon Testowy", "Ilona", "111111", "Bardzo-dobre-haslo1", "Bardzo-dobre-haslo1")
    anna = pracownicy.dodaj_pracownika(conn, "Anna Kowalska", "222222", "test", podstawa=1000,
                                       prowizja_damskie=40, prowizja_meskie=30, prowizja_sprzedaz=10)
    strzyzenie = pracownicy.zapisz_usluge(conn, {"nazwa": "Strzyżenie damskie", "kategoria": "Strzyżenie",
                                                  "cena": 80, "czas_min": 45}, "test")
    meskie = pracownicy.zapisz_usluge(conn, {"nazwa": "Strzyżenie męskie", "kategoria": "Strzyżenie",
                                              "cena": 50, "czas_min": 30}, "test")
    farba = pracownicy.zapisz_usluge(conn, {"nazwa": "Koloryzacja", "kategoria": "Koloryzacja",
                                             "cena": 200, "czas_min": 120}, "test")
    conn.execute("INSERT INTO produkty (nazwa, jednostka, pojemnosc, cena_opakowania, stawka_vat, do_sprzedazy, "
                 "cena_sprzedazy) VALUES ('Farba 6.0', 'g', 60, 30, 23, 0, 0)")
    conn.execute("INSERT INTO produkty (nazwa, jednostka, pojemnosc, cena_opakowania, stawka_vat, do_sprzedazy, "
                 "cena_sprzedazy) VALUES ('Szampon 250', 'szt', 1, 30, 23, 1, 61.5)")
    wl = pracownicy.wlascicielka(conn)
    return {
        "wl": {"id": wl["id"], "nazwa": wl["nazwa"], "czy_wlasciciel": 1},
        "anna": {"id": anna, "nazwa": "Anna Kowalska", "czy_wlasciciel": 0},
        "uslugi": {"d": strzyzenie, "m": meskie, "k": farba},
        "farba": 1,
        "szampon": 2,
    }
