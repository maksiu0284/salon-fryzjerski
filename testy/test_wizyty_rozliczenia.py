from datetime import date, timedelta

import pytest

from salon.baza import zapisz_ustawienie
from salon.logika import magazyn, rezerwacje, rozliczenia, wizyty

DZIS = date.today().isoformat()


def _wizyta(salon, **zmiany):
    d = {"data": DZIS, "godzina": "10:00", "pracownik_id": salon["anna"]["id"], "imie": "Joanna",
         "nazwisko": "Nowak", "telefon": "500000001",
         "uslugi": [{"usluga_id": salon["uslugi"]["k"], "nazwa": "Koloryzacja", "rodzaj": "Damska", "cena": 200,
                     "czas_min": 120},
                    {"usluga_id": salon["uslugi"]["m"], "nazwa": "Strzyżenie męskie", "rodzaj": "Męska", "cena": 50,
                     "czas_min": 30}],
         "materialy": [{"produkt_id": 1, "ilosc": 60}], "sprzedaz": [{"produkt_id": 2, "ilosc": 1, "cena": 61.5}],
         "platnosc": "Karta"}
    d.update(zmiany)
    return d


@pytest.fixture
def z_towarem(salon, conn):
    magazyn.przyjmij_partie(conn, 1, 120, 0.40, 0.50, data="2026-01-01")
    magazyn.przyjmij_partie(conn, 2, 5, 20, 24.6, data="2026-01-01")
    return salon


def test_zapis_i_koszty(z_towarem, conn):
    wid, uwagi = wizyty.zapisz_wizyte(conn, _wizyta(z_towarem), z_towarem["anna"])
    w = wizyty.pobierz(conn, wid)
    assert w["suma_damskie"] == 200 and w["suma_meskie"] == 50 and w["suma_sprzedaz"] == 61.5
    assert w["koszt_materialow"] == pytest.approx(30) and w["koszt_sprzedanych"] == pytest.approx(24.6)
    assert w["kwota_karta"] == pytest.approx(311.5) and w["czas_min"] == 150
    assert magazyn.stan(conn, 1) == pytest.approx(60)


def test_walidacje(z_towarem, conn):
    with pytest.raises(wizyty.BladWizyty, match="telefonu"):
        wizyty.zapisz_wizyte(conn, _wizyta(z_towarem, telefon="12"), z_towarem["anna"])
    with pytest.raises(wizyty.BladWizyty, match="przyszłą"):
        wizyty.zapisz_wizyte(conn, _wizyta(z_towarem, data=(date.today() + timedelta(days=1)).isoformat()),
                             z_towarem["wl"])
    with pytest.raises(wizyty.BladWizyty, match="swoje"):
        wizyty.zapisz_wizyte(conn, _wizyta(z_towarem, pracownik_id=z_towarem["wl"]["id"]), z_towarem["anna"])
    with pytest.raises(wizyty.BladWizyty, match="części"):
        wizyty.zapisz_wizyte(conn, _wizyta(z_towarem, platnosc="Dzielona", kwota_gotowka=100, kwota_karta=100),
                             z_towarem["anna"])
    with pytest.raises(wizyty.BladWizyty, match="co najmniej jedną"):
        wizyty.zapisz_wizyte(conn, _wizyta(z_towarem, uslugi=[], sprzedaz=[]), z_towarem["anna"])


def test_anonimowa(z_towarem, conn):
    wid, _ = wizyty.zapisz_wizyte(conn, _wizyta(z_towarem, anonimowy=1, imie="", nazwisko="", telefon=""),
                                  z_towarem["anna"])
    w = wizyty.pobierz(conn, wid)
    assert w["imie"] == "Klient anonimowy" and w["klient_id"] is None
    assert conn.execute("SELECT COUNT(*) FROM klienci").fetchone()[0] == 0


def test_rezerwacja_rozliczona_i_usuniecie(z_towarem, conn):
    rid = rezerwacje.dodaj(conn, {"data": DZIS, "godzina": "10:00", "pracownik_id": z_towarem["anna"]["id"],
                                  "imie": "Joanna", "telefon": "500000001"}, "t")
    wid, _ = wizyty.zapisz_wizyte(conn, _wizyta(z_towarem, rezerwacja_id=rid), z_towarem["anna"])
    assert rezerwacje.pobierz(conn, rid)["status"] == "Rozliczona"
    wizyty.usun_wizyte(conn, wid, "Pomyłka", z_towarem["anna"])
    assert rezerwacje.pobierz(conn, rid)["status"] == "Zaplanowana"
    assert magazyn.stan(conn, 1) == pytest.approx(120) and magazyn.stan(conn, 2) == pytest.approx(5)


def test_poprawka_przelicza_magazyn(z_towarem, conn):
    wid, _ = wizyty.zapisz_wizyte(conn, _wizyta(z_towarem), z_towarem["anna"])
    wizyty.aktualizuj_wizyte(conn, wid, _wizyta(z_towarem, materialy=[{"produkt_id": 1, "ilosc": 30}], sprzedaz=[],
                                                platnosc="Gotówka"), z_towarem["anna"])
    w = wizyty.pobierz(conn, wid)
    assert w["koszt_materialow"] == pytest.approx(15) and w["suma_sprzedaz"] == 0
    assert w["kwota_gotowka"] == 250 and magazyn.stan(conn, 1) == pytest.approx(90)
    assert magazyn.stan(conn, 2) == pytest.approx(5)


def test_uprawnienia(z_towarem, conn):
    w = {"data": DZIS, "pracownik_id": z_towarem["anna"]["id"]}
    assert wizyty.uprawnienia_edycji(conn, w, z_towarem["anna"])[0]
    stara = {"data": (date.today() - timedelta(days=1)).isoformat(), "pracownik_id": z_towarem["anna"]["id"]}
    assert not wizyty.uprawnienia_edycji(conn, stara, z_towarem["anna"])[0]
    obca = {"data": DZIS, "pracownik_id": z_towarem["wl"]["id"]}
    assert not wizyty.uprawnienia_edycji(conn, obca, z_towarem["anna"])[0]
    poprzedni = {"data": "2020-01-15", "pracownik_id": z_towarem["anna"]["id"]}
    assert not wizyty.uprawnienia_edycji(conn, poprzedni, z_towarem["wl"])[0]
    assert wizyty.uprawnienia_edycji(conn, w, z_towarem["wl"])[0]


def test_pensja_i_metody(z_towarem, conn):
    wizyty.zapisz_wizyte(conn, _wizyta(z_towarem), z_towarem["anna"])
    miesiac = DZIS[:7]
    rozliczenia.dodaj_skladnik(conn, miesiac, z_towarem["anna"]["id"], "Dodatek", "Premia", 200, "t")
    rozliczenia.dodaj_skladnik(conn, miesiac, z_towarem["anna"]["id"], "Potrącenie", "Zaliczka", 50, "t")
    od, do = rozliczenia.zakres_miesiaca(miesiac)
    p = [x for x in rozliczenia.rozliczenie_pracownikow(conn, od, do, miesiac) if x["id"] == z_towarem["anna"]["id"]][0]
    assert p["Prowizja damskie"] == pytest.approx(80) and p["Prowizja męskie"] == pytest.approx(15)
    assert p["Prowizja sprzedaż"] == pytest.approx(6.15)
    assert p["Do wypłaty"] == pytest.approx(1000 + 101.15 + 200 - 50)
    zapisz_ustawienie(conn, "metoda_prowizji_sprzedazy", "od_marzy")
    p = [x for x in rozliczenia.rozliczenie_pracownikow(conn, od, do, miesiac) if x["id"] == z_towarem["anna"]["id"]][0]
    assert p["Prowizja sprzedaż"] == pytest.approx((61.5 - 24.6) * 0.1)


def test_dawne_ustawienie_vat_nie_zmienia_modelu_brutto(z_towarem, conn):
    zapisz_ustawienie(conn, "platnik_vat", "1")
    zapisz_ustawienie(conn, "metoda_prowizji_sprzedazy", "od_marzy")
    wid, _ = wizyty.zapisz_wizyte(conn, _wizyta(z_towarem), z_towarem["anna"])
    w = wizyty.pobierz(conn, wid)
    assert w["koszt_sprzedanych"] == pytest.approx(24.6) and w["koszt_materialow"] == pytest.approx(30)
    raport = rozliczenia.raport_miesiaca(conn, DZIS[:7])
    assert raport["Salon"]["Marża na sprzedaży"] == pytest.approx(61.5 - 24.6)
    assert "brutto" in raport["Tryb VAT"]


def test_zamkniecie_miesiaca(z_towarem, conn):
    wizyty.zapisz_wizyte(conn, _wizyta(z_towarem), z_towarem["anna"])
    miesiac = DZIS[:7]
    r1 = rozliczenia.zamknij_miesiac(conn, miesiac, rozliczenia.SPOSOB_RECZNY)
    assert r1["Wersja"] == 1 and r1["Salon"]["Przychód brutto"] == pytest.approx(311.5)
    r2 = rozliczenia.zamknij_miesiac(conn, miesiac, rozliczenia.SPOSOB_KOREKTA)
    assert r2["Wersja"] == 2
    with pytest.raises(wizyty.BladWizyty, match="zamknięty"):
        wizyty.zapisz_wizyte(conn, _wizyta(z_towarem), z_towarem["anna"])


def test_automatyczne_zamkniecie(z_towarem, conn):
    conn.execute("INSERT INTO koszty (data, kategoria, kwota) VALUES ('2020-03-05', 'Czynsz', 1000)")
    assert rozliczenia.automatyczne_zamkniecie_zaleglych(conn) == ["2020-03"]
    z = rozliczenia.zamkniecie(conn, "2020-03")
    assert z["sposob"] == rozliczenia.SPOSOB_AUTOMATYCZNY and z["raport"]["Salon"]["Wynik salonu"] == -1000
    assert rozliczenia.automatyczne_zamkniecie_zaleglych(conn) == []


def test_logowanie_blokada(salon, conn):
    from salon.logika import dostep
    p, _ = dostep.zaloguj_pinem(conn, salon["anna"]["id"], "222222", "1.1.1.1")
    assert p
    for _ in range(5):
        p, kom = dostep.zaloguj_pinem(conn, salon["anna"]["id"], "000000", "1.1.1.1")
    assert p is None and "Zbyt wiele" in kom
    p, kom = dostep.zaloguj_pinem(conn, salon["anna"]["id"], "222222", "1.1.1.1")
    assert p is None
    dostep.odblokuj(conn, "Anna Kowalska", "t")
    p, _ = dostep.zaloguj_pinem(conn, salon["anna"]["id"], "222222", "1.1.1.1")
    assert p
