"""Testy pilnujące listy zamierzonego działania (numery punktów w nazwach testów).

Dane wyłącznie fikcyjne: telefony 111111111, 111111112 i kolejne.
"""
from datetime import timedelta

import pytest
from starlette.testclient import TestClient

from salon.baza import wartosc, wiersz, wiersze
from salon.narzedzia import dzisiaj

HASLO = "Bardzo-dobre-haslo1"
JUTRO = (dzisiaj() + timedelta(days=1)).isoformat()


@pytest.fixture
def app(salon):
    from salon.web.aplikacja import utworz_aplikacje
    return utworz_aplikacje()


@pytest.fixture
def ewa(conn, salon):
    from salon.logika import pracownicy
    return pracownicy.dodaj_pracownika(conn, "Ewa Nowak", "333333", "test", podstawa=1000,
                                       prowizja_damskie=40, prowizja_meskie=30, prowizja_sprzedaz=10)


def klient(app, adres="192.168.1.60"):
    return TestClient(app, client=(adres, 50000), follow_redirects=False)


def zaloguj(k, pid, pin):
    r = k.post("/logowanie", data={"profil": str(pid), "pin": pin})
    assert r.status_code in (302, 303)
    return r


def admin(k, salon):
    zaloguj(k, salon["wl"]["id"], "111111")
    return k.post("/tryb-administratora", data={"haslo": HASLO, "powrot": "/wiecej"})


def komunikaty(k):
    """Treść następnej strony z komunikatami z sesji."""
    return k.get("/kalendarz").text


def _rezerwacja(conn, pracownik_id, godzina="10:00", data=None, telefon="111111111", czas=None, uslugi=(1,),
                notatki=""):
    from salon.logika import rezerwacje
    dane = {"data": data or dzisiaj().isoformat(), "godzina": godzina, "pracownik_id": pracownik_id,
            "imie": "Jan", "nazwisko": "Testowy", "telefon": telefon, "uslugi": list(uslugi), "notatki": notatki}
    if czas:
        dane["czas_min"] = czas
    return rezerwacje.dodaj(conn, dane, "test")


# --- R15: rezerwacja poza godzinami salonu ------------------------------------------------------------------------

def _poza(conn, godzina, czas, data=JUTRO):
    from salon.logika import rezerwacje
    return rezerwacje.poza_godzinami(conn, data, godzina, czas)


def test_R15_granice_godzin_z_ustawien(conn, salon):
    # Bez grafiku: godziny z Ustawień, domyślnie 09:00–18:00.
    assert _poza(conn, "09:00", 60) == ""
    assert _poza(conn, "17:00", 60) == ""            # koniec dokładnie o zamknięciu – bez ostrzeżenia
    assert _poza(conn, "17:01", 60) != ""            # minuta po zamknięciu
    assert _poza(conn, "08:59", 30) != ""            # minuta przed otwarciem
    assert _poza(conn, "07:00", 30) == "Wizyta wykracza poza godziny salonu (09:00–18:00). Możesz ją mimo to zapisać."


def test_R15_godziny_z_grafiku_pracujacych(conn, salon, ewa):
    from salon.logika import pracownicy
    from salon.logika.rozliczenia import godzina_zamkniecia_salonu
    from datetime import date
    pracownicy.zapisz_grafik(conn, [JUTRO], salon["anna"]["id"], "08:00", "16:00", False, "", "test")
    pracownicy.zapisz_grafik(conn, [JUTRO], ewa, "11:00", "20:00", False, "", "test")
    # Zamknięcie liczone tą samą funkcją co podsumowanie miesiąca.
    assert godzina_zamkniecia_salonu(conn, date.fromisoformat(JUTRO)) == "20:00"
    assert _poza(conn, "08:00", 30) == ""
    assert _poza(conn, "07:55", 30) != ""
    assert _poza(conn, "19:00", 60) == ""
    assert "(08:00–20:00)" in _poza(conn, "19:30", 60)


def test_R15_dzien_wolny_dla_wszystkich(conn, salon):
    from salon.logika import pracownicy
    for p in pracownicy.lista_pracownikow(conn):
        pracownicy.zapisz_grafik(conn, [JUTRO], p["id"], "", "", True, "", "test")
    assert "wszyscy mają wolne" in _poza(conn, "10:00", 60)


def test_R15_ostrzezenie_przy_dodawaniu_edycji_i_przenoszeniu_zapis_dziala(app, conn, salon):
    a = klient(app)
    zaloguj(a, salon["anna"]["id"], "222222")
    # Podgląd w formularzu (to samo miejsce co kolizja), także z kolizją naraz.
    rid0 = _rezerwacja(conn, salon["anna"]["id"], "18:30", data=JUTRO, czas=60)
    podglad = a.post("/rezerwacja/kolizje", data={"data": JUTRO, "godzina": "18:30", "czas_min": "60",
                                                  "pracownik_id": str(salon["anna"]["id"])},
                     headers={"HX-Request": "true"}).text
    assert "koliduje" in podglad and "poza godziny salonu (09:00–18:00)" in podglad
    # Dodanie o 07:00 – zapis działa, komunikat z ostrzeżeniem.
    r = a.post("/rezerwacja/nowa", data={"data": JUTRO, "godzina": "07:00", "pracownik_id": str(salon["anna"]["id"]),
                                         "imie": "Ola", "telefon": "111111112", "czas_min": "30"})
    assert r.status_code == 303
    rid = wartosc(conn, "SELECT id FROM rezerwacje WHERE godzina = '07:00'")
    assert rid and "poza godziny salonu" in komunikaty(a)
    # Edycja: koniec dokładnie o 18:00 – bez ostrzeżenia.
    a.post(f"/rezerwacja/{rid}/edycja", data={"data": JUTRO, "godzina": "17:30", "pracownik_id": str(salon["anna"]["id"]),
                                              "imie": "Ola", "telefon": "111111112", "czas_min": "30"})
    assert "poza godziny salonu" not in komunikaty(a)
    # Przeniesienie na 17:45 – kończy się 18:15, ostrzeżenie, zapis działa.
    a.post(f"/rezerwacja/{rid}/przenies", data={"data": JUTRO, "godzina": "17:45",
                                                "pracownik_id": str(salon["anna"]["id"])})
    assert wartosc(conn, "SELECT godzina FROM rezerwacje WHERE id = ?", (rid,)) == "17:45"
    assert "poza godziny salonu" in komunikaty(a)
    assert rid0


# --- M8: zużycie materiału ponad stan -----------------------------------------------------------------------------

def _dostawa(conn, pid, ilosc, cena=0.5):
    from salon.logika import magazyn
    magazyn.przyjmij_partie(conn, pid, ilosc, cena / 1.23, cena, 23, uzytkownik="test")


def _wizyta(salon, materialy=(), sprzedaz=(), telefon="111111113"):
    return {"pracownik_id": salon["anna"]["id"], "data": dzisiaj().isoformat(), "godzina": "10:00",
            "imie": "Ala", "nazwisko": "Testowa", "telefon": telefon,
            "uslugi": [{"nazwa": "Koloryzacja", "rodzaj": "Damska", "cena": "200", "czas_min": "120"}],
            "materialy": [{"produkt_id": p, "ilosc": i} for p, i in materialy],
            "sprzedaz": [{"produkt_id": p, "ilosc": i, "cena": "61.5"} for p, i in sprzedaz],
            "platnosc": "Gotówka"}


def test_M8_granica_rowno_ze_stanem_i_sumowanie(conn, salon):
    from salon.logika import magazyn
    _dostawa(conn, salon["farba"], 20)
    f = salon["farba"]
    assert magazyn.ostrzezenia_stanu(conn, [{"produkt_id": f, "ilosc": 20}], []) == []
    assert magazyn.ostrzezenia_stanu(conn, [{"produkt_id": f, "ilosc": 20.5}], []) == [
        "Farba 6.0: na stanie 20 g, wpisano 20,5 g. Możesz zapisać, stan będzie ujemny."]
    # Ten sam produkt kilka razy oraz w materiałach i sprzedaży – sumowany.
    assert "wpisano 25 g" in magazyn.ostrzezenia_stanu(conn, [{"produkt_id": f, "ilosc": 15},
                                                              {"produkt_id": f, "ilosc": 10}], [])[0]
    s = salon["szampon"]
    _dostawa(conn, s, 1, 30)
    assert "wpisano 2 szt" in magazyn.ostrzezenia_stanu(conn, [{"produkt_id": s, "ilosc": 1}],
                                                        [{"produkt_id": s, "ilosc": 1}])[0]
    # Stan zero i ujemny też ostrzega; bez cen zakupu w tekście.
    assert "zł" not in " ".join(magazyn.ostrzezenia_stanu(conn, [{"produkt_id": s, "ilosc": 5}], []))


def test_M8_rozliczenie_ponad_stan_zapisuje_sie_z_ostrzezeniem(app, conn, salon):
    from salon.logika import magazyn
    _dostawa(conn, salon["farba"], 20)
    a = klient(app)
    zaloguj(a, salon["anna"]["id"], "222222")
    strona = a.get("/rozlicz?nowa=1").text
    assert 'data-ostrzezenia-stanu' in strona and 'data-dostepne="20.0"' in strona
    r = a.post("/rozlicz", data={"pracownik_id": salon["anna"]["id"], "data": dzisiaj().isoformat(), "godzina": "10:00",
                                 "anonimowy": "1", "uslugi_nazwa[]": "Koloryzacja", "uslugi_rodzaj[]": "Damska",
                                 "uslugi_cena[]": "200", "uslugi_czas[]": "120", "mat_id[]": str(salon["farba"]),
                                 "mat_ilosc[]": "60", "platnosc": "Gotówka"})
    assert r.status_code == 303
    assert magazyn.stan(conn, salon["farba"]) == -40
    assert "Farba 6.0: na stanie 20 g, wpisano 60 g. Możesz zapisać, stan będzie ujemny." in komunikaty(a)


def test_M8_poprawa_wizyty_dolicza_jej_zuzycie(conn, salon):
    from salon.logika import magazyn, wizyty
    _dostawa(conn, salon["farba"], 20)
    wid, uwagi = wizyty.zapisz_wizyte(conn, _wizyta(salon, [(salon["farba"], 15)]), salon["anna"])
    assert uwagi == [] and magazyn.stan(conn, salon["farba"]) == 5
    # Do stanu 5 doliczone 15 zużyte przez tę wizytę – 20 to nie jest ponad stan.
    assert wizyty.aktualizuj_wizyte(conn, wid, _wizyta(salon, [(salon["farba"], 20)]), salon["anna"]) == []
    assert magazyn.stan(conn, salon["farba"]) == 0
    uwagi = wizyty.aktualizuj_wizyte(conn, wid, _wizyta(salon, [(salon["farba"], 21)]), salon["anna"])
    assert uwagi == ["Farba 6.0: na stanie 20 g, wpisano 21 g. Możesz zapisać, stan będzie ujemny."]
    assert magazyn.stan(conn, salon["farba"]) == -1


def test_M8_stan_zmieniony_w_trakcie_pracy(conn, salon):
    from salon.logika import wizyty
    _dostawa(conn, salon["farba"], 20)
    # Ekran pokazał stan 20; w tym czasie inna wizyta zużyła 10.
    wizyty.zapisz_wizyte(conn, _wizyta(salon, [(salon["farba"], 10)], telefon="111111114"), salon["anna"])
    _, uwagi = wizyty.zapisz_wizyte(conn, _wizyta(salon, [(salon["farba"], 15)]), salon["anna"])
    assert uwagi == ["Farba 6.0: na stanie 10 g, wpisano 15 g. Możesz zapisać, stan będzie ujemny."]


def test_M8_edycja_pokazuje_dostepne_z_wlasnym_zuzyciem(app, conn, salon):
    from salon.logika import wizyty
    _dostawa(conn, salon["farba"], 20)
    wid, _ = wizyty.zapisz_wizyte(conn, _wizyta(salon, [(salon["farba"], 15)]), salon["anna"])
    a = klient(app)
    zaloguj(a, salon["anna"]["id"], "222222")
    strona = a.get(f"/wizyta/{wid}/edycja").text
    assert 'data-pozycja="material" data-dostepne="20.0"' in strona
