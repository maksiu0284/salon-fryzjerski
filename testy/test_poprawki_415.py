"""Poprawki 4.1.5. Dane wyłącznie fikcyjne (telefony 111111111 i kolejne)."""
import base64
import io
import json
import sqlite3
import zipfile

import pytest
from starlette.testclient import TestClient

from salon.baza import wartosc, wiersz
from salon.narzedzia import dzisiaj

HASLO = "Bardzo-dobre-haslo1"


@pytest.fixture
def app(salon):
    from salon.web.aplikacja import utworz_aplikacje
    return utworz_aplikacje()


def klient(app, adres="192.168.1.50"):
    return TestClient(app, client=(adres, 50000), follow_redirects=False)


def zaloguj(k, pid, pin):
    return k.post("/logowanie", data={"profil": str(pid), "pin": pin})


def admin(k, salon):
    zaloguj(k, salon["wl"]["id"], "111111")
    return k.post("/tryb-administratora", data={"haslo": HASLO, "powrot": "/wiecej"})


def _rezerwacja(conn, pracownik_id, godzina="10:00"):
    from salon.logika import rezerwacje
    return rezerwacje.dodaj(conn, {"data": dzisiaj().isoformat(), "godzina": godzina, "pracownik_id": pracownik_id,
                                   "imie": "Jan", "nazwisko": "Testowy", "telefon": "111111111", "uslugi": [1]}, "test")


def _formularz(rid, pracownik_id):
    return {"rezerwacja_id": rid, "pracownik_id": pracownik_id, "data": dzisiaj().isoformat(), "godzina": "10:00",
            "imie": "Jan", "nazwisko": "Testowy", "telefon": "111111111", "uslugi_nazwa[]": "Strzyżenie damskie",
            "uslugi_rodzaj[]": "Damska", "uslugi_cena[]": "80", "uslugi_czas[]": "45", "platnosc": "Gotówka"}


# --- sesje -------------------------------------------------------------------------------------------------------

def test_zmiana_pinu_konczy_inne_sesje_pracownicy(app, conn, salon):
    from salon.logika import pracownicy
    a = klient(app)
    zaloguj(a, salon["anna"]["id"], "222222")
    assert a.get("/kalendarz").status_code == 200
    pracownicy.zmien_pin(conn, salon["anna"]["id"], "444444", "Ilona")
    assert a.get("/kalendarz").headers["location"] == "/logowanie"
    zaloguj(a, salon["anna"]["id"], "444444")
    assert a.get("/kalendarz").status_code == 200


def test_zmiana_hasla_konczy_tryb_administratora_na_innych_urzadzeniach(app, salon):
    w1, w2 = klient(app, "192.168.1.51"), klient(app, "192.168.1.52")
    admin(w1, salon)
    admin(w2, salon)
    nowe = "Inne-dobre-haslo22"
    w1.post("/bezpieczenstwo/haslo", data={"stare": HASLO, "nowe": nowe, "nowe2": nowe})
    assert w1.get("/ustawienia").status_code == 200, "zmieniająca zachowuje tryb administratora"
    assert w2.get("/ustawienia").headers["location"].startswith("/administrator")
    assert w2.get("/kalendarz").status_code == 200, "PIN-em nadal zalogowana"


def test_wlasna_zmiana_pinu_wlascicielki_nie_wylogowuje(app, salon):
    w = klient(app)
    admin(w, salon)
    w.post("/kadra/pracownik", data={"id": salon["wl"]["id"], "akcja": "pin", "pin": "555555"})
    assert w.get("/kadra").status_code == 200


def test_kod_odzyskiwania_nie_trafia_do_ciasteczka(app, conn, salon):
    from salon.logika import dostep
    kod = dostep.nowy_kod(conn, "test")
    k = TestClient(app, base_url="http://localhost", client=("127.0.0.1", 5000), follow_redirects=False)
    r = k.post("/odzyskiwanie", data={"kod": kod, "haslo": "Nowe-dobre-haslo33", "haslo2": "Nowe-dobre-haslo33"})
    assert r.status_code == 200
    nowy = r.text.split('<div class="kod">')[1].split("<")[0].strip()
    assert len(nowy) == 19
    surowe = base64.b64decode(k.cookies.get("salon_sesja").split(".")[0] + "==").decode()
    assert nowy not in surowe and nowy.replace("-", "") not in surowe
    pdf = k.get("/kod-odzyskiwania.pdf")
    assert pdf.status_code == 200 and pdf.headers["content-type"] == "application/pdf"
    assert k.get("/kod-odzyskiwania.pdf").status_code == 303, "tylko jeden raz"


# --- logowanie ---------------------------------------------------------------------------------------------------

def test_limit_prob_profilu_z_wielu_adresow(app, salon):
    for n in range(12):
        k = klient(app, f"192.168.1.{100 + n}")
        for i in range(4):
            zaloguj(k, salon["anna"]["id"], f"{900000 + n * 10 + i:06d}")
    r = zaloguj(klient(app, "192.168.1.250"), salon["anna"]["id"], "222222")
    assert r.headers["location"].startswith("/logowanie")


def test_odblokowanie_przywraca_logowanie(app, conn, salon):
    from salon.logika import dostep
    for n in range(12):
        k = klient(app, f"192.168.1.{100 + n}")
        for i in range(4):
            zaloguj(k, salon["anna"]["id"], f"{900000 + n * 10 + i:06d}")
    dostep.odblokuj(conn, "Anna Kowalska", "Ilona")
    assert zaloguj(klient(app, "192.168.1.250"), salon["anna"]["id"], "222222").headers["location"] == "/kalendarz"


# --- rozliczenia ---------------------------------------------------------------------------------------------------

def test_fryzjerka_nie_rozlicza_rezerwacji_innej_osoby(app, conn, salon):
    from salon.logika import pracownicy
    ewa = pracownicy.dodaj_pracownika(conn, "Ewa Testowa", "333333", "test")
    rid = _rezerwacja(conn, ewa)
    a = klient(app)
    zaloguj(a, salon["anna"]["id"], "222222")
    r = a.post("/rozlicz", data=_formularz(rid, salon["anna"]["id"]))
    assert r.status_code == 422
    assert wiersz(conn, "SELECT status, wizyta_id FROM rezerwacje WHERE id=?", (rid,)) == \
        {"status": "Zaplanowana", "wizyta_id": None}


def test_wlascicielka_moze_rozliczyc_rezerwacje_innej_osoby(app, conn, salon):
    rid = _rezerwacja(conn, salon["anna"]["id"])
    w = klient(app)
    zaloguj(w, salon["wl"]["id"], "111111")
    r = w.post("/rozlicz", data=_formularz(rid, salon["anna"]["id"]))
    assert r.status_code == 303
    assert wartosc(conn, "SELECT status FROM rezerwacje WHERE id=?", (rid,)) == "Rozliczona"


@pytest.mark.parametrize("status", ["Odwołana", "Nie przyszedł"])
def test_nie_rozlicza_odwolanej_ani_nieobecnej(app, conn, salon, status):
    rid = _rezerwacja(conn, salon["anna"]["id"])
    conn.execute("UPDATE rezerwacje SET status=? WHERE id=?", (status, rid))
    a = klient(app)
    zaloguj(a, salon["anna"]["id"], "222222")
    assert a.post("/rozlicz", data=_formularz(rid, salon["anna"]["id"])).status_code == 422
    assert wartosc(conn, "SELECT COUNT(*) FROM wizyty") == 0


# --- pliki i żądania -----------------------------------------------------------------------------------------------

def test_duze_zadanie_bez_logowania_odrzucone(app):
    r = klient(app).post("/logowanie", files={"x": ("a.bin", b"0" * (2 * 1024 * 1024))}, data={"profil": "1"})
    assert r.status_code == 413


def test_zwykle_logowanie_miesci_sie_w_limicie(app, salon):
    assert zaloguj(klient(app), salon["anna"]["id"], "222222").headers["location"] == "/kalendarz"


def _zip_z_baza(dodatki):
    from salon.konfiguracja import plik_bazy
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(plik_bazy(), "salon4.db")
        for nazwa, rozmiar in dodatki:
            with z.open(nazwa, "w", force_zip64=True) as f:
                blok = b"\0" * (1 << 20)
                for _ in range(rozmiar):
                    f.write(blok)
    return b.getvalue()


def test_kopia_z_ogromnym_plikiem_po_rozpakowaniu_odrzucona(conn, salon, monkeypatch):
    from salon.logika import kopie
    monkeypatch.setattr(kopie, "MAKS_PLIK_W_KOPII", 8 * 1024 * 1024)
    dane = _zip_z_baza([("zdjecia/2026/12/duze.jpg", 16)])
    with pytest.raises(ValueError, match="za duż"):
        kopie.przywroc_kopie(dane, "Ilona")
    from salon.konfiguracja import katalog_zdjec
    assert not list(katalog_zdjec().rglob("duze.jpg"))


def test_kopia_bez_miejsca_na_dysku_odrzucona(conn, salon, monkeypatch):
    from salon.logika import kopie
    import shutil
    from collections import namedtuple
    Wynik = namedtuple("Wynik", "total used free")
    monkeypatch.setattr(shutil, "disk_usage", lambda p: Wynik(10, 10, 1024))
    with pytest.raises(ValueError, match="miejsca"):
        kopie.przywroc_kopie(_zip_z_baza([]), "Ilona")


def test_zwykla_kopia_ze_zdjeciem_nadal_sie_przywraca(conn, salon):
    from salon.logika import kopie
    from salon.konfiguracja import katalog_zdjec
    dane = _zip_z_baza([("zdjecia/2026/12/wizyta_1_po.jpg", 1)])
    kopie.przywroc_kopie(dane, "Ilona")
    assert (katalog_zdjec() / "2026/12/wizyta_1_po.jpg").stat().st_size == 1 << 20


def test_zdjecie_tylko_jpg_png_webp(salon):
    from PIL import Image
    from salon.logika.zdjecia import BladZdjecia, zapisz_zdjecie
    for fmt in ("JPEG", "PNG", "WEBP"):
        b = io.BytesIO()
        Image.new("RGB", (40, 30), "red").save(b, fmt)
        assert zapisz_zdjecie(b.getvalue(), "2026-12-01", 1, "po").endswith(".jpg")
    for fmt in ("TIFF", "BMP", "GIF"):
        b = io.BytesIO()
        Image.new("RGB", (40, 30), "red").save(b, fmt)
        with pytest.raises(BladZdjecia):
            zapisz_zdjecie(b.getvalue(), "2026-12-01", 1, "po")


def test_duze_zdjecie_z_telefonu_zmniejszone(salon):
    from PIL import Image
    from salon.logika.zdjecia import zapisz_zdjecie, sciezka_zdjecia
    b = io.BytesIO()
    Image.new("RGB", (6000, 4500), "blue").save(b, "JPEG", quality=70)
    sciezka = sciezka_zdjecia(zapisz_zdjecie(b.getvalue(), "2026-12-01", 2, "przed"))
    with Image.open(sciezka) as o:
        assert max(o.size) <= 1600


def test_faktura_z_deklaracja_w_innym_kodowaniu_odrzucona():
    from salon.logika import ksef
    xml = ('<?xml version="1.0" encoding="UTF-16"?><!DOCTYPE Faktura [<!ENTITY a "x">]>'
           '<Faktura><Fa>&a;</Fa></Faktura>').encode("utf-16")
    with pytest.raises(ksef.BladFaktury, match="niedozwolone"):
        ksef.czytaj_fakture(xml, "x.xml")


# --- CSV -----------------------------------------------------------------------------------------------------------

def test_csv_neutralizuje_formuly():
    from salon.narzedzia import komorka_csv
    for zle in ("=1+1", "+48 cmd", "-2+3", "@SUM(A1)", "\t=1", "\r=1"):
        assert komorka_csv(zle).startswith("'")
    for dobre in ("Anna", "-12,50", "-12.5", "1189,30", "", 0, 12.5, -3):
        assert komorka_csv(dobre) == dobre


def test_csv_raportu_i_eksportu_rodo_bez_formul(conn, salon):
    from salon.logika import koszty, rodo, klienci
    from salon.web.wiecej import csv_raportu
    from salon.logika.rozliczenia import raport_miesiaca
    m = dzisiaj().isoformat()[:7]
    koszty.dodaj_koszt(conn, dzisiaj().isoformat(), "Inne i Serwis", '=HYPERLINK("http://x.example.invalid")', 10, "test")
    tekst = csv_raportu(raport_miesiaca(conn, m)).decode("utf-8-sig")
    assert ";=HYPERLINK" not in tekst and "'=HYPERLINK" in tekst
    kid = klienci.zapisz_klienta(conn, "111111115", "=cmd", "Testowa", "test")
    paczka = zipfile.ZipFile(io.BytesIO(rodo.paczka_eksportu(conn, kid)))
    assert ";=cmd" not in paczka.read("klient.csv").decode("utf-8-sig")


def test_csv_kwoty_z_dwoma_miejscami(conn, salon):
    from salon.web.wiecej import csv_raportu
    from salon.logika.rozliczenia import raport_miesiaca
    tekst = csv_raportu(raport_miesiaca(conn, dzisiaj().isoformat()[:7])).decode("utf-8-sig")
    wiersz_anny = next(w for w in tekst.splitlines() if w.startswith("Anna"))
    assert ";1000,00;" in wiersz_anny


# --- nagłówki i kreator ----------------------------------------------------------------------------------------------

def test_naglowek_content_security_policy(app, salon):
    r = klient(app).get("/logowanie")
    csp = r.headers["content-security-policy"]
    for czesc in ("default-src 'self'", "frame-ancestors 'none'", "form-action 'self'", "object-src 'none'"):
        assert czesc in csp


def test_kreator_tylko_pod_adresem_tego_komputera(conn, monkeypatch, tmp_path):
    from salon.web.aplikacja import utworz_aplikacje
    app = utworz_aplikacje()
    obcy = TestClient(app, base_url="http://inny.example.invalid:8501", client=("127.0.0.1", 5000),
                      follow_redirects=False)
    assert obcy.get("/kreator").status_code == 400
    assert obcy.post("/kreator", data={"nazwa_salonu": "X"}).status_code == 400
    lokalny = TestClient(app, base_url="http://localhost:8501", client=("127.0.0.1", 5000), follow_redirects=False)
    assert lokalny.get("/kreator").status_code == 200


# --- dane po anonimizacji ------------------------------------------------------------------------------------------

def test_anonimizacja_nie_zostawia_danych_w_pliku_bazy(conn, salon):
    from PIL import Image
    from salon.logika import rezerwacje, rodo, wizyty
    from salon.konfiguracja import plik_bazy
    dzis = dzisiaj().isoformat()
    b = io.BytesIO()
    Image.new("RGB", (50, 50), "red").save(b, "JPEG")
    rid = rezerwacje.dodaj(conn, {"data": dzis, "godzina": "10:00", "pracownik_id": salon["anna"]["id"],
                                  "imie": "Zuzanna", "nazwisko": "Unikalnowska", "telefon": "111111119",
                                  "uslugi": [1], "notatki": "dzwonić 111111119"}, "test")
    wizyty.zapisz_wizyte(conn, {"rezerwacja_id": rid, "data": dzis, "godzina": "10:00",
                                "pracownik_id": salon["anna"]["id"], "imie": "Zuzanna", "nazwisko": "Unikalnowska",
                                "telefon": "111111119", "uwagi": "Zuzanna Unikalnowska prosi", "platnosc": "Karta",
                                "zgoda_zdjecia": True, "zdjecia": {"przed": b.getvalue()},
                                "uslugi": [{"nazwa": "S", "rodzaj": "Damska", "cena": 80, "czas_min": 30}]},
                         {**salon["wl"], "admin": True})
    rezerwacje.dodaj(conn, {"data": dzis, "godzina": "15:00", "pracownik_id": salon["anna"]["id"], "imie": "Zuzanna",
                            "nazwisko": "Unikalnowska", "telefon": "111111119", "uslugi": [1]}, "test")
    kid = wartosc(conn, "SELECT id FROM klienci WHERE nazwisko='Unikalnowska'")
    rodo.anonimizuj(conn, kid, "Ilona")
    assert b"Unikalnowska" not in plik_bazy().read_bytes()
    from salon.baza import polaczenie
    with polaczenie() as inne:
        assert inne.execute("PRAGMA secure_delete").fetchone()[0] == 1, "usunięte dane są zerowane w pliku"


def test_sciezka_zastrzezona_windows():
    from salon.instalacja import zastrzezona
    assert zastrzezona("CON") and zastrzezona("nul.txt") and zastrzezona("COM1")
    assert not zastrzezona("zdjecia") and not zastrzezona("salon4.db")


def test_szablony_bez_wyrazen_htmx_wymagajacych_eval():
    """Polityka treści nie pozwala na eval: htmx nie może dostać filtrów zdarzeń ani wartości js:."""
    import re
    from pathlib import Path
    for plik in (Path(__file__).resolve().parents[1] / "salon" / "szablony").rglob("*.html"):
        tresc = plik.read_text(encoding="utf-8")
        assert not re.search(r'hx-trigger="[^"]*\[', tresc), plik.name
        assert "js:" not in tresc and "hx-on" not in tresc, plik.name


def test_podpowiedz_szukania_od_dwoch_znakow(app, conn, salon):
    _rezerwacja(conn, salon["anna"]["id"])
    k = klient(app)
    zaloguj(k, salon["wl"]["id"], "111111")
    wyniki = lambda q: k.get("/szukaj?q=" + q, headers={"HX-Request": "true"}).text.split('id="wyniki"')[1]
    assert "111 111 111" not in wyniki("J")
    assert "111 111 111" in wyniki("Ja")


def test_zdjecie_o_ogromnej_rozdzielczosci_odrzucone(salon):
    from PIL import Image
    from salon.logika.zdjecia import BladZdjecia, zapisz_zdjecie
    bufor = io.BytesIO()
    Image.new("1", (8000, 7000)).save(bufor, "PNG")
    with pytest.raises(BladZdjecia, match="rozdzielczość"):
        zapisz_zdjecie(bufor.getvalue(), dzisiaj().isoformat(), 1, "po")


def test_zadanie_z_origin_null_odrzucone(app):
    k = klient(app)
    r = k.post("/logowanie", data={"profil": "1", "pin": "000000"}, headers={"Origin": "null"})
    assert r.status_code == 403


def test_zablokowany_profil_nie_liczy_skrotu(conn, salon, monkeypatch):
    from salon.logika import dostep
    for _ in range(5):
        dostep.zaloguj_pinem(conn, salon["anna"]["id"], "000000", "192.168.1.70")
    liczone = []
    monkeypatch.setattr(dostep, "sprawdz_sekret", lambda *a: liczone.append(1) or False)
    p, komunikat = dostep.zaloguj_pinem(conn, salon["anna"]["id"], "222222", "192.168.1.70")
    assert p is None and "Zbyt wiele" in komunikat and not liczone


def test_nowy_katalog_i_pliki_tylko_dla_wlasciciela(tmp_path, monkeypatch):
    import os
    import stat
    if os.name == "nt":
        pytest.skip("uprawnienia POSIX")
    from salon.konfiguracja import katalog_danych
    stary = tmp_path / "stary"
    stary.mkdir(mode=0o755)
    stary.chmod(0o755)
    monkeypatch.setenv("SALON_DANE", str(stary))
    assert stat.S_IMODE(katalog_danych().stat().st_mode) == 0o700
