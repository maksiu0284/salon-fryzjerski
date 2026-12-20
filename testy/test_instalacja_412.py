from contextlib import closing
import socket
import sqlite3
import zipfile
from pathlib import Path
import pytest
from salon import WERSJA, instalacja, wydania
from salon.__main__ import kopia_przed_aktualizacja, sprawdz_baze_przed_startem
from salon.baza import zapisz_ustawienie, ustawienie


@pytest.mark.parametrize("v", ["4.0.1", "4.1.0", "4.1.1", "4.1.2", "4.1.3"])
def test_pelny_powrot(v, conn, salon, tmp_path):
    zapisz_ustawienie(conn, "wersja_programu", v)
    for f in ["certyfikaty/test.key", "zdjecia/x.jpg", "klucz_sesji.bin", "kopie/stara.zip", "serwer.json"]:
        p = tmp_path / f
        p.parent.mkdir(exist_ok=True)
        p.write_bytes(b"{}")
    zip_path = kopia_przed_aktualizacja()
    with zipfile.ZipFile(zip_path) as z:
        assert "kopie/stara.zip" not in z.namelist()
        assert "certyfikaty/test.key" in z.namelist()
    cel = tmp_path / "odtworzenie"
    instalacja.odtworz(zip_path, cel, sprawdz_baze_przed_startem)
    assert (cel / "zdjecia/x.jpg").read_bytes() == b"{}"
    assert (cel / "certyfikaty/test.key").is_file()
    assert not (cel / "klucz_sesji.bin").exists()
    with closing(sqlite3.connect(cel / "salon4.db")) as db:
        assert db.execute("SELECT wartosc FROM ustawienia WHERE klucz='wersja_programu'").fetchone()[0] == v
    with pytest.raises(ValueError):
        instalacja.odtworz(zip_path, cel, sprawdz_baze_przed_startem)


def test_brak_miejsca(conn, salon, monkeypatch):
    zapisz_ustawienie(conn, "wersja_programu", "4.1.1")
    monkeypatch.setattr(instalacja.shutil, "disk_usage", lambda p: type("D", (), {"free":0}))
    with pytest.raises(RuntimeError, match="miejsca"):
        kopia_przed_aktualizacja()
    assert ustawienie(conn, "wersja_programu") == "4.1.1"


def test_nowsza_aplikacja(conn):
    zapisz_ustawienie(conn, "wersja_programu", "4.1.20")
    with pytest.raises(ValueError, match="Nieobsługiwana"):
        sprawdz_baze_przed_startem(True)


def test_zly_zip(tmp_path):
    z = tmp_path / "x.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("salon4.db", b"blad")
        f.writestr("zdjecia/../inna", b"blad")
    with pytest.raises(ValueError):
        instalacja.odtworz(z, tmp_path / "cel", sprawdz_baze_przed_startem)
    assert not (tmp_path / "cel").exists()


def test_dwa_procesy(tmp_path, monkeypatch):
    monkeypatch.setenv("SALON_DANE", str(tmp_path))
    monkeypatch.setattr(instalacja.serwer, "wczytaj_konfiguracje", lambda: {"port": 0})
    with instalacja.blokada():
        with pytest.raises(RuntimeError):
            with instalacja.blokada():
                pytest.fail()
    with socket.socket() as s:
        s.bind(("127.0.0.1",0))
        s.listen()
        with pytest.raises(RuntimeError):
            with instalacja.blokada(s.getsockname()[1]):
                pytest.fail()


def test_sprawdzanie_dobrowolne(conn, monkeypatch):
    from contextlib import nullcontext
    from types import SimpleNamespace
    calls = []
    def check(req, timeout):
        calls.append(req.full_url)
        return nullcontext(SimpleNamespace(url=wydania.STRONA_PROJEKTU + "/releases/tag/v4.12.0"))
    monkeypatch.setattr(wydania.urllib.request, "urlopen", check)
    wydania.sprawdz()
    assert not calls
    zapisz_ustawienie(conn, "szukaj_wydan", "1")
    wydania.sprawdz()
    wydania.sprawdz()
    assert len(calls) == 1
    assert ustawienie(conn, "najnowsze_wydanie") == "4.12.0"
    assert not wydania.nowsza(WERSJA) and not wydania.nowsza("4.1.9-rc")
