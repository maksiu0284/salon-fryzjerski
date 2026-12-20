"""Zabezpieczenia aktualizacji: wyłącznie syntetyczne katalogi tmp_path."""
import sqlite3
import zipfile

import pytest

from salon import WERSJA
from salon import __main__ as start
from salon.baza import ustawienie, zapisz_ustawienie
from salon.konfiguracja import plik_bazy


def test_brak_bazy_nie_tworzy_pustego_salonu(tmp_path, monkeypatch):
    monkeypatch.setenv("SALON_DANE", str(tmp_path))
    with pytest.raises(ValueError, match="Brak istniejącej bazy"):
        start.sprawdz_baze_przed_startem(True)
    assert not plik_bazy().exists()


def test_nowy_salon_nadal_dozwolony(tmp_path, monkeypatch):
    monkeypatch.setenv("SALON_DANE", str(tmp_path))
    start.sprawdz_baze_przed_startem()
    assert not plik_bazy().exists()


def test_obcy_plik_nie_jest_nadpisywany(tmp_path, monkeypatch):
    monkeypatch.setenv("SALON_DANE", str(tmp_path))
    plik_bazy().write_bytes(b"to nie jest sqlite")
    with pytest.raises(sqlite3.DatabaseError):
        start.sprawdz_baze_przed_startem(True)
    assert plik_bazy().read_bytes() == b"to nie jest sqlite"


def test_nowsza_baza_zatrzymana(conn):
    zapisz_ustawienie(conn, "wersja_schematu", "999")
    with pytest.raises(ValueError, match="Nieobsługiwana"):
        start.sprawdz_baze_przed_startem(True)
    assert ustawienie(conn, "wersja_schematu") == "999"


def test_baza_4x_przechodzi_kontrole(conn):
    start.sprawdz_baze_przed_startem(True)


def test_obca_baza_sqlite_zatrzymana(tmp_path, monkeypatch):
    monkeypatch.setenv("SALON_DANE", str(tmp_path))
    with sqlite3.connect(plik_bazy()) as db:
        db.execute("CREATE TABLE obca (id INTEGER)")
    with pytest.raises(ValueError, match="nie jest rozpoznaną"):
        start.sprawdz_baze_przed_startem(True)


def test_kopia_blad_blokuje_start(conn, salon, monkeypatch):
    zapisz_ustawienie(conn, "wersja_programu", "4.0.1")
    def blad(*args, **kwargs):
        raise OSError("brak miejsca")
    monkeypatch.setattr(start.kopie, "wykonaj_kopie", blad)
    with pytest.raises(RuntimeError, match="brak miejsca"):
        start.kopia_przed_aktualizacja()
    assert ustawienie(conn, "wersja_programu") == "4.0.1"


def test_kopia_chroniona_poza_rotacja(conn, salon, tmp_path):
    zapisz_ustawienie(conn, "wersja_programu", "4.0.1")
    zapisz_ustawienie(conn, "kopia_katalog", str(tmp_path / "nieobecny-dysk"))
    start.kopia_przed_aktualizacja()
    pliki = list((tmp_path / "kopie" / "aktualizacje").glob("*/*.zip"))
    assert len(pliki) == 1
    with zipfile.ZipFile(pliki[0]) as z:
        assert z.testzip() is None and "salon4.db" in z.namelist()
    assert not (tmp_path / "nieobecny-dysk").exists()
    zapisz_ustawienie(conn, "wersja_programu", WERSJA)
    start.kopia_przed_aktualizacja()
    assert len(list((tmp_path / "kopie" / "aktualizacje").glob("*/*.zip"))) == 1


def test_cli_zatrzymuje_migracje_po_bledzie_kopii(conn, salon, monkeypatch):
    monkeypatch.setattr(start.serwer, "wczytaj_konfiguracje", lambda: {"port": 0})
    zapisz_ustawienie(conn, "wersja_programu", "4.0.1")
    monkeypatch.setattr("sys.argv", ["salon", "--aktualizuj"])
    def blad():
        raise RuntimeError("test przerwania")
    monkeypatch.setattr(start, "kopia_przed_aktualizacja", blad)
    monkeypatch.setattr(start, "przygotuj_baze", lambda: pytest.fail("Migracja nie powinna ruszyć"))
    with pytest.raises(SystemExit) as e:
        start.main()
    assert e.value.code == 2
