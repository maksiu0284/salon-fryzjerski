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
