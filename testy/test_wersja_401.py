from datetime import date, timedelta

import pytest

from salon.logika import klienci, rezerwacje as r, wizyty

JUTRO = (date.today() + timedelta(days=1)).isoformat()


def _rez(salon, **zmiany):
    d = {"data": JUTRO, "godzina": "10:00", "pracownik_id": salon["anna"]["id"], "imie": "Joanna",
         "nazwisko": "Nowak", "telefon": "500 000 001", "uslugi": [salon["uslugi"]["d"]]}
    d.update(zmiany)
    return d


def test_uprawnienia_wlascicielki_bez_i_w_trybie_administratora(salon, conn):
    wl = salon["wl"]
    dzis = date.today()
    wczoraj = dzis - timedelta(days=1) if dzis.day > 1 else dzis
    wizyta = {"data": wczoraj.isoformat(), "pracownik_id": salon["anna"]["id"]}
    if wczoraj != dzis:
        assert not wizyty.uprawnienia_edycji(conn, wizyta, wl)[0]
        assert wizyty.uprawnienia_edycji(conn, wizyta, dict(wl, admin=True))[0]
    assert wizyty.uprawnienia_edycji(conn, {"data": dzis.isoformat(), "pracownik_id": 2}, wl)[0]
    assert not wizyty.uprawnienia_edycji(conn, {"data": "2020-01-10", "pracownik_id": 2}, dict(wl, admin=True))[0]


def test_wolne_godziny_co_5_minut_i_kolizje(salon, conn):
    r.dodaj(conn, _rez(salon), "test")
    wynik = r.wolne_godziny(conn, salon["anna"]["id"], JUTRO, 45, limit=200)
    assert wynik["wolne"], wynik
    assert all(int(g[3:]) % 5 == 0 for g in wynik["wolne"])
    assert "10:00" not in wynik["wolne"] and "10:30" not in wynik["wolne"]
    assert "10:45" in wynik["wolne"]


def test_kropki_dni(salon, conn):
    r.dodaj(conn, _rez(salon), "test")
    r.dodaj(conn, _rez(salon, godzina="12:00", pracownik_id=salon["wl"]["id"], imie="Ewa"), "test")
    k = r.kropki_dni(conn, JUTRO, JUTRO)
    assert len(k[JUTRO]) == 2
    tylko = r.kropki_dni(conn, JUTRO, JUTRO, salon["anna"]["id"])
    assert len(tylko[JUTRO]) == 1 and tylko[JUTRO][0]["liczba"] == 1


def test_wyszukiwanie_bez_polskich_znakow(salon, conn):
    klienci.zapisz_klienta(conn, "500000009", "Łucja", "Żółkiewska", "test")
    nazwy = [k["nazwisko"] for k in klienci.szukaj_klientow(conn, "zolk")]
    assert "Żółkiewska" in nazwy


def test_lista_adresow_pomija_wirtualne(monkeypatch):
    from salon import serwer
    monkeypatch.setattr(serwer.sys, "platform", "linux")
    monkeypatch.setattr(serwer, "_interfejsy_linux", lambda: {
        "127.0.0.1": "lo", "192.168.1.20": "enp8s0", "192.168.122.1": "virbr0", "172.17.0.1": "docker0",
        "169.254.3.4": "enp8s0", "100.80.1.2": "tailscale0"})
    monkeypatch.setattr(serwer, "_ip_trasy", lambda cel: "192.168.1.20")
    monkeypatch.setattr(serwer.socket, "gethostbyname_ex", lambda n: (n, [], []))
    adresy = serwer.lista_adresow()
    ip = [a["ip"] for a in adresy]
    assert ip[0] == "192.168.1.20" and adresy[0]["domyslny"] and adresy[0]["opis"].startswith("kabel")
    assert "192.168.122.1" not in ip and "172.17.0.1" not in ip and "169.254.3.4" not in ip
    assert serwer.adres_lokalny(ip) == "192.168.1.20"
    assert serwer.adres_lokalny(ip, "100.80.1.2") == "100.80.1.2"


def test_kod_qr_skalowalny_i_bez_localhost():
    from salon import serwer
    svg = serwer.kod_qr_svg("https://192.168.1.5:8501")
    assert "viewBox" in svg and 'width="' not in svg.split(">")[0]
    assert serwer.kod_qr_svg("https://localhost:8501") == ""


def test_raport_bledu_bez_tresci_wyjatku(tmp_path, monkeypatch):
    monkeypatch.setenv("SALON_DANE", str(tmp_path))
    from salon.logika import bledy
    try:
        raise ValueError("Joanna Nowak 500000001")
    except ValueError as w:
        bledy.zapisz_blad("POST", "/rozlicz", w)
    tekst = bledy.raport("https")
    assert "ValueError" in tekst and "/rozlicz" in tekst and "Joanna" not in tekst and "500000001" not in tekst


@pytest.fixture
def klient_http(tmp_path, monkeypatch):
    monkeypatch.setenv("SALON_DANE", str(tmp_path))
    from fastapi.testclient import TestClient
    from salon.web.aplikacja import utworz_aplikacje
    with TestClient(utworz_aplikacje(), base_url="http://localhost") as c:
        yield c


def test_kreator_na_czystej_bazie_i_nowy_klient(klient_http):
    from salon import serwer
    c = klient_http
    assert c.get("/logowanie", follow_redirects=False).headers["location"].endswith("/kreator")
    w = c.post("/kreator", data={"nazwa_salonu": "Salon Nowy", "imie": "Basia", "pin": "135790",
                                 "haslo": "Inne-dobre-haslo7", "haslo2": "Inne-dobre-haslo7"})
    assert w.status_code == 200 and "/kreator/gotowe" in w.text
    assert "Grafik pracy" in c.get("/kreator/gotowe").text
    serwer.PONOWNE_URUCHOMIENIE.clear()
    w = c.post("/kreator/gotowe")
    assert serwer.PONOWNE_URUCHOMIENIE.is_set() and "localhost" in w.text
    serwer.PONOWNE_URUCHOMIENIE.clear()
    assert c.post("/kreator/gotowe", follow_redirects=False).status_code == 303
    assert not serwer.PONOWNE_URUCHOMIENIE.is_set()
    strona = c.get("/logowanie").text
    assert "Basia" in strona and "Ilona" not in strona
    w = c.post("/logowanie", data={"profil": "1", "pin": "135790"}, follow_redirects=False)
    assert w.status_code == 303
    w = c.post("/klienci/nowy", data={"telefon": "500 000 011", "imie": "Ola", "nazwisko": "Lis",
                                      "notatka": "Krótkie włosy", "zgoda_sms_przypomnienia": "1",
                                      "sposob": "Ustnie w salonie"}, follow_redirects=False)
    assert w.status_code == 303 and w.headers["location"].startswith("/klient/")
    karta = c.get(w.headers["location"]).text
    assert "Krótkie włosy" in karta
    w = c.post("/klienci/nowy", data={"telefon": "500000011", "imie": "Ola"})
    assert "już istnieje" in w.text and "Otwórz kartę" in w.text
    assert c.get("/ustawienia", follow_redirects=False).status_code == 303


def test_kopia_przed_aktualizacja(salon, conn, tmp_path):
    from salon import WERSJA, __main__ as start
    from salon.baza import ustawienia, zapisz_ustawienie
    from salon.logika import kopie
    zapisz_ustawienie(conn, "wersja_programu", "4.0")
    katalog = kopie.konfiguracja_kopii(conn)["katalog"]
    przed = set(kopie.lista_kopii(katalog)) if hasattr(kopie, "lista_kopii") else set()
    start.kopia_przed_aktualizacja()
    from pathlib import Path
    pliki = list(Path(katalog).glob("*"))
    assert pliki and len(pliki) > len(przed)
    zapisz_ustawienie(conn, "wersja_programu", WERSJA)
    start.kopia_przed_aktualizacja()
    assert len(list(Path(katalog).glob("*"))) == len(pliki)
    assert ustawienia(conn)["wersja_programu"] == WERSJA
