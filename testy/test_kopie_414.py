import sqlite3
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from salon.baza import polaczenie, ustawienia, zapisz_ustawienie
from salon.logika import kopie
from salon.web.aplikacja import utworz_aplikacje


def test_piec_przywrocen_i_brak_blokad(salon, tmp_path, monkeypatch):
    katalog = tmp_path / "tymczasowe"
    katalog.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(katalog))
    oryginal = kopie.wykonaj_kopie()
    dane = oryginal.read_bytes()
    pliki = {oryginal}
    for i in range(5):
        with polaczenie() as c:
            zapisz_ustawienie(c, "nazwa_salonu", str(i))
        pliki.add(kopie.przywroc_kopie(dane, "QA"))
        assert not list(katalog.iterdir())
        with polaczenie() as c:
            assert ustawienia(c)["nazwa_salonu"] == "Salon Testowy"
            assert c.execute("pragma integrity_check").fetchone()[0] == "ok"
    assert len(pliki) == 6 and oryginal.read_bytes() == dane


@pytest.mark.parametrize("restore", [False, True])
def test_zamkniecie_przy_awarii(salon, monkeypatch, restore):
    dane = kopie.wykonaj_kopie().read_bytes()
    otwarte = []
    connect = sqlite3.connect
    class Awaria(sqlite3.Connection):
        def backup(self, cel, **kwargs):
            if not restore or len(otwarte) > 1:
                otwarte.append((self, cel))
                raise sqlite3.OperationalError("próba błędu")
            otwarte.extend([self, cel])
            return super().backup(cel, **kwargs)
    def polacz(*a, **k):
        return connect(*a, **dict(k, factory=Awaria))
    monkeypatch.setattr(sqlite3, "connect", polacz)
    if restore:
        with pytest.raises(kopie.BladPoRozpoczeciuOdtwarzania):
            kopie.przywroc_kopie(dane, "QA")
    else:
        with pytest.raises(sqlite3.OperationalError):
            kopie.wykonaj_kopie()
    for c in otwarte[-1]:
        with pytest.raises(sqlite3.ProgrammingError):
            c.execute("SELECT 1")


@pytest.mark.parametrize("wariant", ["ok", "sprzatanie", "integralnosc", "zly_zip"])
def test_sesje_po_przywroceniu(salon, monkeypatch, wariant):
    app = utworz_aplikacje()
    a, b = [TestClient(app, follow_redirects=False) for _ in range(2)]
    for c in (a,b):
        c.post("/logowanie", data={"profil":salon["wl"]["id"],"pin":"111111"})
    a.post("/tryb-administratora", data={"haslo":"Bardzo-dobre-haslo1"})
    assert len(app.state.sesje) == 2
    dane = kopie.wykonaj_kopie().read_bytes()
    if wariant == "zly_zip":
        dane = b"uszkodzona kopia"
    if wariant == "sprzatanie":
        cleanup = tempfile.TemporaryDirectory.cleanup
        def sprzatanie(self):
            glowny = (Path(self.name)/"kopia.zip").exists()
            cleanup(self)
            if glowny:
                raise PermissionError("symulacja blokady")
        monkeypatch.setattr(tempfile.TemporaryDirectory, "cleanup", sprzatanie)
    if wariant == "integralnosc":
        kontrola = kopie._sprawdz_integralnosc
        def blad(c):
            if c.row_factory is sqlite3.Row:
                raise ValueError("symulacja kontroli po migracji")
            kontrola(c)
        monkeypatch.setattr(kopie, "_sprawdz_integralnosc", blad)
    r = a.post("/kopie/przywroc", data={"potwierdzenie":"PRZYWRÓĆ"}, files={"plik":("kopia.zip", dane)})
    if wariant == "zly_zip":
        assert r.headers["location"] == "/kopie" and len(app.state.sesje) == 2
        return
    assert r.headers["location"] == "/logowanie" and not app.state.sesje
    assert b.post("/sesja/stan").status_code == 401
    tekst = a.get("/logowanie").text
    assert {"sprzatanie":"Nie powtarzaj odtwarzania", "integralnosc":"Nie zakończono przywracania",
            "ok":"Przywrócono dane z kopii"}[wariant] in tekst
