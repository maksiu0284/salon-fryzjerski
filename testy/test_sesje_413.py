from fastapi.testclient import TestClient
import pytest
from salon.web.aplikacja import utworz_aplikacje
from salon import serwer


@pytest.fixture
def klient(salon):
    c = TestClient(utworz_aplikacje(), follow_redirects=False)
    c.post("/logowanie", data={"profil": salon["wl"]["id"], "pin":"111111"})
    c.post("/tryb-administratora", data={"haslo":"Bardzo-dobre-haslo1"})
    assert 295 <= c.post("/sesja/stan").json()["admin"] <= 300
    return c


def test_restart(klient):
    nowy = TestClient(utworz_aplikacje(), follow_redirects=False)
    nowy.cookies.update(klient.cookies)
    assert nowy.post("/sesja/stan").status_code == 401
    assert nowy.get("/bezpieczenstwo").headers["location"] == "/logowanie"


def test_blokada(klient):
    klient.post("/wyloguj")
    assert not klient.app.state.sesje
    assert klient.post("/sesja/stan").status_code == 401


def test_bezczynnosc(klient):
    stan = next(iter(klient.app.state.sesje.values()))
    stan["aktywnosc"] -= 301
    klient.get("/wiecej")
    s = klient.post("/sesja/stan").json()
    assert s["admin"] == 0 and 590 < s["sesja"] <= 599
    assert klient.post("/sesja/aktywnosc").json()["sesja"] == 900
    stan["aktywnosc"] -= 901
    assert klient.post("/sesja/aktywnosc").status_code == 401


def test_limit(klient):
    klient.post("/bezpieczenstwo/limit-admina", data={"minuty":"2"})
    assert 115 <= klient.post("/sesja/stan").json()["admin"] <= 120
    stan = next(iter(klient.app.state.sesje.values()))
    stan["admin_do"] -= 1801
    assert klient.post("/sesja/aktywnosc").json()["admin"] == 0


@pytest.mark.parametrize("tryb", ["lokalny","https","serwer"])
def test_kreator(conn, tryb):
    c = TestClient(utworz_aplikacje(), base_url="http://localhost")
    assert c.get("/gotowosc").status_code == 503
    c.post("/kreator", data=dict(sposob=tryb, nazwa_salonu="Test", imie="Test", pin="111111",
                                haslo="Bardzo-dobre-haslo1", haslo2="Bardzo-dobre-haslo1"))
    k = serwer.wczytaj_konfiguracje()
    assert k["tryb"] == tryb
    strona = c.get("/kreator/gotowe").text
    if tryb == "https":
        assert serwer.informacje_o_certyfikacie()["windows"] in strona
    else:
        assert not serwer.plik_ca().exists()
        assert not serwer.kody_dla_telefonow(k)
    try:
        assert "/gotowosc" in c.post("/kreator/gotowe").text
    finally:
        serwer.PONOWNE_URUCHOMIENIE.clear()
