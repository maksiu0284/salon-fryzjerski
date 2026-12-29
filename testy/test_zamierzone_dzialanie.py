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


# --- M9: kolory stanów w zamówieniach -----------------------------------------------------------------------------

def _produkty_zamowienia(conn):
    """Produkty o stanie: zero, poniżej, równo i powyżej minimum, ujemny, bez minimum i czasowo nieużywany."""
    from salon.logika import magazyn
    ids = {}
    for nazwa, minimum, stan in (("A zero", 100, 0), ("B ponizej", 100, 99.5), ("C rowno", 100, 100),
                                 ("D powyzej", 100, 100.5), ("E ujemny", 100, None), ("F bez minimum", 0, 0),
                                 ("G bez minimum ze stanem", 0, 30), ("H nieuzywany", 100, 0)):
        pid = magazyn.zapisz_produkt(conn, {"nazwa": nazwa, "jednostka": "ml", "pojemnosc": 50, "min_stan": minimum,
                                            "cena_opakowania": 20, "czasowo_nieuzywany": "1" if nazwa[0] == "H" else "0"},
                                     "test")
        if stan:
            _dostawa(conn, pid, stan)
        if stan is None:
            magazyn.wydaj(conn, pid, 10, "korekta", uzytkownik="test")
        ids[nazwa[0]] = pid
    return ids


def test_M9_kolory_kolejnosc_i_domyslny_wybor(conn, salon):
    from salon.logika import magazyn
    ids = _produkty_zamowienia(conn)
    poz = {p["id"]: p for p in magazyn.pozycje_zamowienia(conn)}
    assert ids["H"] not in poz                                   # czasowo nieużywany pominięty
    assert {k: poz[ids[k]]["kolor"] for k in "ABCDEFG"} == {
        "A": "czerwony", "B": "pomaranczowy", "C": "zolty", "D": "zielony", "E": "czerwony", "F": "czerwony",
        "G": "zielony"}
    # Domyślnie tylko poniżej ustawionego minimum; produkt bez minimum nie, nawet przy zerze.
    assert {k for k in "ABCDEFG" if poz[ids[k]]["domyslnie"]} == {"A", "B", "E"}
    assert poz[ids["A"]]["opakowan"] == 2 and poz[ids["B"]]["opakowan"] == 1 and poz[ids["E"]]["opakowan"] == 3
    assert poz[ids["C"]]["opakowan"] == 1                        # propozycja po ręcznym zaznaczeniu
    kolory = [p["kolor"] for p in magazyn.pozycje_zamowienia(conn)]
    assert kolory == sorted(kolory, key=lambda k: magazyn.KOLORY_STANU[k][0])
    assert poz[ids["C"]]["opis_stanu"] == "Równo z minimum"


def test_M9_tekst_bez_zmian_taki_jak_dotad_i_tylko_zaznaczone(conn, salon):
    from salon.logika import magazyn
    ids = _produkty_zamowienia(conn)
    domyslny = magazyn.tekst_zamowienia(conn, "Salon")
    linie = domyslny.splitlines()[2:]
    assert [l.split(" – ")[0] for l in linie] == ["1. A zero", "2. B ponizej", "3. E ujemny"]
    wybor = {p["id"]: p["opakowan"] for p in magazyn.pozycje_zamowienia(conn) if p["domyslnie"]}
    assert magazyn.tekst_zamowienia(conn, "Salon", wybor) == domyslny
    tekst = magazyn.tekst_zamowienia(conn, "Salon", {ids["C"]: 4, ids["B"]: 0})
    assert tekst.splitlines()[2:] == ["1. C rowno – 4 op. (po 50 ml)"]
    assert magazyn.tekst_zamowienia(conn, "Salon", {}) == ""


def test_M9_ekran_pobierz_licznik_i_haslo(app, conn, salon):
    ids = _produkty_zamowienia(conn)
    a = klient(app)
    zaloguj(a, salon["anna"]["id"], "222222")
    assert a.get("/magazyn/zamowienie.txt").status_code in (302, 303)
    assert "Produkty do zamówienia" not in a.get("/magazyn?k=zamowienie").text
    w = klient(app, "192.168.1.61")
    zaloguj(w, salon["wl"]["id"], "111111")
    assert w.get("/magazyn/zamowienie.txt?wybor=1&p=1").headers["location"].startswith("/administrator")
    admin(w, salon)
    strona = w.get("/magazyn?k=zamowienie").text
    for kolor in ("stan-czerwony", "stan-pomaranczowy", "stan-zolty", "stan-zielony"):
        assert kolor in strona
    assert strona.index("A zero") < strona.index("B ponizej") < strona.index("C rowno") < strona.index("D powyzej")
    assert f'value="{ids["A"]}" checked' in strona and f'value="{ids["C"]}" aria' in strona
    domyslny = w.get("/magazyn/zamowienie.txt").text
    assert w.get(f"/magazyn/zamowienie.txt?wybor=1&p={ids['A']}&op_{ids['A']}=2&p={ids['B']}&op_{ids['B']}=1"
                 f"&p={ids['E']}&op_{ids['E']}=3&op_{ids['C']}=1").text == domyslny
    tylko = w.get(f"/magazyn/zamowienie.txt?wybor=1&p={ids['D']}&op_{ids['D']}=5&op_{ids['A']}=2").text
    assert "D powyzej – 5 op." in tylko and "A zero" not in tylko
    assert w.get("/magazyn/zamowienie.txt?wybor=1").text == "Brak pozycji do zamówienia."
    # Licznik w Stanach liczy nadal tylko poniżej minimum (A, B, E).
    assert "3 do zamówienia" in w.get("/magazyn").text


# --- wspólne: cztery role --------------------------------------------------------------------------------------------

@pytest.fixture
def role(app, salon, ewa):
    """A – Anna, B – Ewa, WL – właścicielka po PIN-ie, ADM – właścicielka w trybie administratora."""
    a, b, wl, adm = (klient(app, f"192.168.1.{n}") for n in (71, 72, 73, 74))
    zaloguj(a, salon["anna"]["id"], "222222")
    zaloguj(b, ewa, "333333")
    zaloguj(wl, salon["wl"]["id"], "111111")
    admin(adm, salon)
    return {"A": a, "B": b, "WL": wl, "ADM": adm, "a": salon["anna"]["id"], "b": ewa, "wl": salon["wl"]["id"]}


def _historia(conn, rid):
    return wiersze(conn, "SELECT * FROM historia_zmian WHERE obiekt = 'rezerwacja' AND obiekt_id = ? ORDER BY id", (rid,))


# --- 1. Rezerwacje i kalendarz -------------------------------------------------------------------------------------

def test_R1_R4_R11_fryzjerka_przenosi_i_edytuje_cudza_rezerwacje(conn, role):
    """Próba 1: telefon klienta pod nieobecność fryzjerki B."""
    from salon.logika import rezerwacje
    rid = _rezerwacja(conn, role["b"], "12:00", uslugi=(1, 3), notatki="Farba jak ostatnio")
    a = role["A"]
    assert "Edytuj" in a.get(f"/rezerwacja/{rid}", headers={"HX-Request": "true"}).text
    # Przeniesienie: zmiana godziny, dnia i osoby bez pełnej edycji.
    r = a.post(f"/rezerwacja/{rid}/przenies", data={"data": JUTRO, "godzina": "13:05", "pracownik_id": str(role["a"])})
    assert r.status_code == 303
    n = rezerwacje.pobierz(conn, rid)
    assert (n["data"], n["godzina"], n["pracownik_id"]) == (JUTRO, "13:05", role["a"])
    assert [u["usluga_id"] for u in n["uslugi"]] == [1, 3] and n["notatki"] == "Farba jak ostatnio"
    assert (n["imie"], n["telefon"][-9:]) == ("Jan", "111111111")
    # Pełna edycja cudzej rezerwacji (z powrotem do B, inna godzina).
    r = a.post(f"/rezerwacja/{rid}/edycja", data={"data": JUTRO, "godzina": "14:00", "pracownik_id": str(role["b"]),
                                                  "imie": "Jan", "nazwisko": "Testowy", "telefon": "111111111",
                                                  "notatki": "Farba jak ostatnio", "uslugi[]": ["1", "3"]})
    assert r.status_code == 303
    n = rezerwacje.pobierz(conn, rid)
    assert (n["godzina"], n["pracownik_id"]) == ("14:00", role["b"]) and len(n["uslugi"]) == 2
    zmiany = [h for h in _historia(conn, rid) if h["akcja"] == "Zmiana rezerwacji"]
    assert len(zmiany) == 2 and all(h["uzytkownik"] == "Anna Kowalska" for h in zmiany)
    assert "13:05" in zmiany[0]["szczegoly"] and "pracownik_id" in zmiany[0]["szczegoly"]


def test_R2_fryzjerka_widzi_kalendarz_salonu_i_dodaje_dla_innej(conn, role):
    _rezerwacja(conn, role["b"], "12:00", telefon="111111115")
    a = role["A"]
    strona = a.get(f"/kalendarz?d={dzisiaj().isoformat()}&widok=salon").text
    assert "Ewa Nowak" in strona and "Jan" in strona
    r = a.post("/rezerwacja/nowa", data={"data": JUTRO, "godzina": "11:00", "pracownik_id": str(role["b"]),
                                         "imie": "Basia", "telefon": "111111116"})
    assert r.status_code == 303
    assert wartosc(conn, "SELECT pracownik_id FROM rezerwacje WHERE imie = 'Basia'") == role["b"]


@pytest.mark.parametrize("kto", ["A", "B", "WL", "ADM"])
def test_R3_zazebiajace_sie_wizyty_zapisuja_sie_z_ostrzezeniem(conn, role, kto):
    """Próba 3: dodawanie, edycja i przenoszenie z kolizją."""
    k = role[kto]
    pid = str(role["b"])
    _rezerwacja(conn, role["b"], "10:00", data=JUTRO, czas=60)
    dane = {"data": JUTRO, "godzina": "10:30", "pracownik_id": pid, "imie": "Druga", "czas_min": "30"}
    assert k.post("/rezerwacja/nowa", data=dane).status_code == 303
    assert "koliduje" in komunikaty(k)
    rid = wartosc(conn, "SELECT id FROM rezerwacje WHERE imie = 'Druga'")
    k.post(f"/rezerwacja/{rid}/edycja", data={**dane, "godzina": "10:15"})
    assert wartosc(conn, "SELECT godzina FROM rezerwacje WHERE id = ?", (rid,)) == "10:15"
    assert "koliduje" in komunikaty(k)
    k.post(f"/rezerwacja/{rid}/przenies", data={"data": JUTRO, "godzina": "10:45", "pracownik_id": pid})
    assert wartosc(conn, "SELECT godzina FROM rezerwacje WHERE id = ?", (rid,)) == "10:45"
    assert "koliduje" in komunikaty(k)


def test_R5_nietypowa_godzina_zapisuje_sie(conn, role):
    role["A"].post("/rezerwacja/nowa", data={"data": JUTRO, "godzina": "09:11", "pracownik_id": str(role["a"]),
                                             "imie": "Nietypowa"})
    assert wartosc(conn, "SELECT godzina FROM rezerwacje WHERE imie = 'Nietypowa'") == "09:11"
    godz = role["A"].get(f"/rezerwacja/godziny?data={JUTRO}&pracownik_id={role['a']}&czas_min=30").json()
    assert all(int(g[3:]) % 5 == 0 for g in godz["wolne"])


def test_R6_kropki_bez_nieobecnosci_i_odwolanych(conn, role):
    from salon.logika import rezerwacje
    r1 = _rezerwacja(conn, role["a"], "10:00", data=JUTRO)
    r2 = _rezerwacja(conn, role["b"], "11:00", data=JUTRO, telefon="111111117")
    assert len(rezerwacje.kropki_dni(conn, JUTRO, JUTRO)[JUTRO]) == 2
    rezerwacje.zmien_status(conn, r1, "Nie przyszedł", "test")
    rezerwacje.usun(conn, r2, rezerwacje.POWOD_ODWOLAL, "test")
    assert JUTRO not in rezerwacje.kropki_dni(conn, JUTRO, JUTRO)


def test_R7_R13_fryzjerka_usuwa_cudza_rezerwacje_z_powodem_i_oznacza_nieobecnosc(conn, role):
    a = role["A"]
    r1 = _rezerwacja(conn, role["b"], "10:00")
    r2 = _rezerwacja(conn, role["b"], "12:00", telefon="111111118")
    r3 = _rezerwacja(conn, role["b"], "14:00", telefon="111111119")
    assert a.get(f"/rezerwacja/{r1}/usun").status_code == 200
    a.post(f"/rezerwacja/{r1}/usun", data={"powod": "odwolal"})
    assert wartosc(conn, "SELECT status FROM rezerwacje WHERE id = ?", (r1,)) == "Odwołana"
    a.post(f"/rezerwacja/{r2}/usun", data={"powod": "pomylka"})
    assert wartosc(conn, "SELECT COUNT(*) FROM rezerwacje WHERE id = ?", (r2,)) == 0
    a.post(f"/rezerwacja/{r3}/status", data={"status": "nieobecny"})
    assert wartosc(conn, "SELECT status FROM rezerwacje WHERE id = ?", (r3,)) == "Nie przyszedł"
    assert {h["uzytkownik"] for h in _historia(conn, r1)[1:]} == {"Anna Kowalska"}
    assert any(h["uzytkownik"] == "Anna Kowalska" and "pomyłka" in h["akcja"] for h in _historia(conn, r2))


@pytest.mark.parametrize("kto", ["A", "WL", "ADM"])
def test_R8_rozliczonej_nie_usunie_ani_nie_oznaczy_nieobecnosci(conn, role, salon, kto):
    from salon.logika import wizyty
    rid = _rezerwacja(conn, role["a"], "10:00")
    wizyty.zapisz_wizyte(conn, {**_wizyta(salon), "rezerwacja_id": rid, "telefon": "111111111"}, salon["anna"])
    k = role[kto]
    k.post(f"/rezerwacja/{rid}/usun", data={"powod": "pomylka"})
    k.post(f"/rezerwacja/{rid}/status", data={"status": "nieobecny"})
    assert wartosc(conn, "SELECT status FROM rezerwacje WHERE id = ?", (rid,)) == "Rozliczona"


def test_R10_bez_telefonu_nie_ma_przycisku_sms(conn, role):
    rid = _rezerwacja(conn, role["a"], "10:00", telefon="")
    tresc = role["A"].get(f"/rezerwacja/{rid}", headers={"HX-Request": "true"}).text
    assert "Brak numeru telefonu" in tresc and "data-sms" not in tresc
    rid2 = _rezerwacja(conn, role["a"], "12:00", telefon="111111112")
    assert "data-sms" in role["A"].get(f"/rezerwacja/{rid2}", headers={"HX-Request": "true"}).text


def test_R12_K7_nowa_rezerwacja_stalego_klienta_pokazuje_zdjecia_ostatniej_wizyty(conn, role, salon, monkeypatch):
    from salon.logika import wizyty
    monkeypatch.setattr("salon.logika.wizyty.zapisz_zdjecie", lambda tresc, data, wid, rodzaj: f"{wid}_{rodzaj}.jpg")
    d = {**_wizyta(salon, telefon="111111121"), "pracownik_id": role["b"], "zgoda_zdjecia": True,
         "zdjecia": {"po": b"jpg"}}
    wid, _ = wizyty.zapisz_wizyte(conn, d, {"id": role["b"], "nazwa": "Ewa Nowak", "czy_wlasciciel": 0})
    assert wartosc(conn, "SELECT foto_po FROM wizyty WHERE id = ?", (wid,))
    formularz = role["A"].get("/rezerwacja/nowa", headers={"HX-Request": "true"}).text
    assert "data-ostatnia-wizyta" in formularz
    for kto in ("A", "B", "WL", "ADM"):
        tresc = role[kto].get("/klienci/ostatnia-wizyta?telefon=111 111 121", headers={"HX-Request": "true"}).text
        assert "Ostatnia wizyta: Koloryzacja" in tresc and f"/zdjecie/{wid}/po" in tresc
    assert role["A"].get("/klienci/ostatnia-wizyta?telefon=111111199").text.strip() == ""
    assert klient(role["A"].app).get("/klienci/ostatnia-wizyta?telefon=111111121").status_code in (302, 303)


# --- 2. Rozliczanie wizyt ------------------------------------------------------------------------------------------

def _form_rozliczenia(pracownik_id, rid=None, telefon="111111131", **extra):
    d = {"pracownik_id": str(pracownik_id), "data": dzisiaj().isoformat(), "godzina": "10:00",
         "imie": "Jan", "nazwisko": "Testowy", "telefon": telefon, "uslugi_nazwa[]": "Strzyżenie damskie",
         "uslugi_rodzaj[]": "Damska", "uslugi_cena[]": "80", "uslugi_czas[]": "45", "platnosc": "Gotówka"}
    if rid:
        d["rezerwacja_id"] = str(rid)
    d.update(extra)
    return d


def test_W1_proba2_fryzjerka_nie_rozlicza_cudzej_rezerwacji_wlascicielka_tak(conn, role):
    rid = _rezerwacja(conn, role["b"], "10:00")
    a = role["A"]
    assert "Rozlicz wizytę" not in a.get(f"/rezerwacja/{rid}", headers={"HX-Request": "true"}).text
    assert "Rozlicz wizytę" in role["B"].get(f"/rezerwacja/{rid}", headers={"HX-Request": "true"}).text
    for pid in (role["a"], role["b"]):           # na siebie albo na B – oba odrzucone
        assert a.post("/rozlicz", data=_form_rozliczenia(pid, rid)).status_code == 422
    assert wartosc(conn, "SELECT COUNT(*) FROM wizyty") == 0
    # Bez rezerwacji, wpisana na B – też odrzucone.
    assert a.post("/rozlicz", data=_form_rozliczenia(role["b"])).status_code == 422
    for kto in ("WL", "ADM"):
        assert "Rozlicz wizytę" in role[kto].get(f"/rezerwacja/{rid}", headers={"HX-Request": "true"}).text
    assert role["WL"].post("/rozlicz", data=_form_rozliczenia(role["b"], rid)).status_code == 303
    assert wartosc(conn, "SELECT pracownik_id FROM wizyty") == role["b"]


def test_W1_fryzjerka_nie_poprawia_ani_nie_usuwa_cudzej_wizyty(conn, role, salon):
    from salon.logika import wizyty
    wid, _ = wizyty.zapisz_wizyte(conn, {**_wizyta(salon), "pracownik_id": role["b"]},
                                  {"id": role["b"], "nazwa": "Ewa Nowak", "czy_wlasciciel": 0})
    a = role["A"]
    assert a.get(f"/wizyta/{wid}").headers["location"] == "/rozlicz"
    assert a.get(f"/wizyta/{wid}/edycja").status_code in (302, 303)
    a.post(f"/wizyta/{wid}/edycja", data=_form_rozliczenia(role["b"], uslugi_cena__="1"))
    a.post(f"/wizyta/{wid}/usun", data={"powod": "Pomyłka – zła klientka"})
    assert wizyty.pobierz(conn, wid)["razem"] == 200


def test_W2_W3_zakres_poprawek_fryzjerki_wlascicielki_i_administratora(conn, role, salon):
    from salon.logika import wizyty
    b = {"id": role["b"], "nazwa": "Ewa Nowak", "czy_wlasciciel": 0}
    dzis, _ = wizyty.zapisz_wizyte(conn, {**_wizyta(salon), "pracownik_id": role["b"]}, b)
    moja, _ = wizyty.zapisz_wizyte(conn, _wizyta(salon, telefon="111111132"), salon["anna"])
    wczoraj = (dzisiaj() - timedelta(days=1)).isoformat()
    stara = conn.execute("INSERT INTO wizyty (data, godzina, pracownik_id, imie, nazwisko, suma_damskie, utworzono) "
                         "VALUES (?, '10:00', ?, 'Stara', 'Wizyta', 50, ?)", (wczoraj, role["a"], wczoraj)).lastrowid
    # Fryzjerka: tylko swoja z dzisiaj.
    assert role["A"].get(f"/wizyta/{moja}/edycja").status_code == 200
    assert role["A"].get(f"/wizyta/{stara}/edycja").status_code in (302, 303)
    # Właścicielka po PIN-ie: wszystkie dzisiejsze na liście i do poprawy, starsze nie.
    lista = role["WL"].get("/rozlicz").text
    assert lista.count("/wizyta/") >= 2
    assert role["WL"].get(f"/wizyta/{dzis}/edycja").status_code == 200
    r = role["WL"].get(f"/wizyta/{stara}/edycja")
    if wczoraj[:7] == dzisiaj().isoformat()[:7]:
        assert r.status_code in (302, 303)
        # Tryb administratora: cały bieżący miesiąc.
        assert role["ADM"].get(f"/wizyta/{stara}/edycja").status_code == 200
    poprzedni = conn.execute("INSERT INTO wizyty (data, godzina, pracownik_id, imie, nazwisko, suma_damskie, utworzono) "
                             "VALUES ('2020-01-15', '10:00', ?, 'Dawna', 'Wizyta', 50, '2020-01-15')",
                             (role["a"],)).lastrowid
    assert role["ADM"].get(f"/wizyta/{poprzedni}/edycja").status_code in (302, 303)


def test_W4_W5_proba5_usluga_meska_i_damska_na_jednej_wizycie(conn, role):
    from salon.logika import rozliczenia, wynagrodzenia, wizyty
    d = _form_rozliczenia(role["a"])
    d["uslugi_nazwa[]"] = ["Strzyżenie damskie", "Strzyżenie męskie"]
    d["uslugi_rodzaj[]"] = ["Damska", "Męska"]
    d["uslugi_cena[]"] = ["80", "50"]
    d["uslugi_czas[]"] = ["45", "30"]
    d["uslugi_id[]"] = ["1", "2"]
    assert role["A"].post("/rozlicz", data=d).status_code == 303
    w = wizyty.pobierz(conn, wartosc(conn, "SELECT id FROM wizyty"))
    assert [u["rodzaj"] for u in w["uslugi"]] == ["Damska", "Męska"]
    assert (w["suma_damskie"], w["suma_meskie"], w["razem"]) == (80, 50, 130)
    m = dzisiaj().isoformat()[:7]
    p = wynagrodzenia.pensja(conn, role["a"], m)
    assert (p["Prowizja damskie"], p["Prowizja męskie"]) == (32, 15)        # 40% z 80, 30% z 50
    dzien = rozliczenia.raport_dzienny(conn, dzisiaj().isoformat())
    assert dzien["Osoby"][0]["Damskie"] == 80 and dzien["Osoby"][0]["Męskie"] == 50 and dzien["Utarg"] == 130
    csv = role["ADM"].get(f"/miesiac/{m}/csv").content.decode("utf-8-sig")
    assert "Anna Kowalska;1;130,00;1000,00;47,00;0,00;0,00;1047,00" in csv


def test_W6_W7_W8_proba4_identyczne_wizyty_bez_rezerwacji_i_jedno_rozliczenie_rezerwacji(conn, role, salon):
    from salon.logika import magazyn, rozliczenia, wynagrodzenia
    _dostawa(conn, salon["farba"], 100)
    anon = _form_rozliczenia(role["a"], anonimowy="1", imie="", nazwisko="", telefon="")
    anon.update({"mat_id[]": str(salon["farba"]), "mat_ilosc[]": "10"})
    for _ in range(2):
        assert role["A"].post("/rozlicz", data=anon).status_code == 303
    assert wartosc(conn, "SELECT COUNT(*) FROM wizyty WHERE anonimowy = 1") == 2
    m = dzisiaj().isoformat()[:7]
    assert rozliczenia.raport_dzienny(conn, dzisiaj().isoformat())["Utarg"] == 160          # W8: do utargu
    assert wynagrodzenia.pensja(conn, role["a"], m)["Prowizja damskie"] == 64                # W8: do pensji
    assert magazyn.stan(conn, salon["farba"]) == 80                                          # W8: magazyn
    rid = _rezerwacja(conn, role["a"], "12:00")
    assert role["A"].post("/rozlicz", data=_form_rozliczenia(role["a"], rid)).status_code == 303
    assert role["A"].post("/rozlicz", data=_form_rozliczenia(role["a"], rid)).status_code == 422
    assert role["ADM"].post("/rozlicz", data=_form_rozliczenia(role["a"], rid)).status_code == 422
    assert wartosc(conn, "SELECT COUNT(*) FROM wizyty WHERE rezerwacja_id = ?", (rid,)) == 1


def test_W9_po_zapisie_wizyta_jest_na_liscie_dnia(conn, role):
    role["A"].post("/rozlicz", data=_form_rozliczenia(role["a"], imie="Zofia", nazwisko="Lista"))
    assert "Zofia" in role["A"].get("/rozlicz").text
    assert 'id="okno-potwierdzenia"' in role["A"].get("/rozlicz?nowa=1").text


@pytest.mark.parametrize("platnosc,czesci,ok", [
    ("Karta", {}, True), ("Blik", {}, True),
    ("Dzielona", {"kwota_gotowka": "30", "kwota_karta": "30", "kwota_blik": "20"}, True),
    ("Dzielona", {"kwota_gotowka": "30", "kwota_karta": "30", "kwota_blik": "19,99"}, False),
])
def test_W10_platnosci_i_suma_podzialu(conn, role, platnosc, czesci, ok):
    r = role["A"].post("/rozlicz", data=_form_rozliczenia(role["a"], platnosc=platnosc, **czesci))
    assert (r.status_code == 303) is ok
    assert wartosc(conn, "SELECT COUNT(*) FROM wizyty") == (1 if ok else 0)


def test_W11_W15_fryzjerka_usuwa_wlasne_dzisiejsze_rozliczenie_z_powodem(conn, role, salon):
    from salon.logika import magazyn
    _dostawa(conn, salon["farba"], 50)
    rid = _rezerwacja(conn, role["a"], "10:00")
    role["A"].post("/rozlicz", data=_form_rozliczenia(role["a"], rid, **{"mat_id[]": "1", "mat_ilosc[]": "20"}))
    wid = wartosc(conn, "SELECT id FROM wizyty")
    partia = wartosc(conn, "SELECT id FROM partie")
    role["A"].post(f"/wizyta/{wid}/usun", data={"powod": "inny", "powod_opis": ""})
    assert wartosc(conn, "SELECT COUNT(*) FROM wizyty") == 1                     # bez powodu – odmowa
    role["A"].post(f"/wizyta/{wid}/usun", data={"powod": "Wizyta wpisana dwa razy"})
    assert wartosc(conn, "SELECT COUNT(*) FROM wizyty") == 0
    assert wartosc(conn, "SELECT status FROM rezerwacje WHERE id = ?", (rid,)) == "Zaplanowana"
    assert magazyn.stan(conn, salon["farba"]) == 50
    assert wartosc(conn, "SELECT pozostalo FROM partie WHERE id = ?", (partia,)) == 50      # ta sama dostawa


def test_W12_W13_zamkniety_miesiac_przyszla_data_i_odwolana(conn, role):
    from salon.logika import rezerwacje, rozliczenia
    r = role["ADM"].post("/rozlicz", data=_form_rozliczenia(role["a"], data=JUTRO))
    assert r.status_code == 422 and "przyszłą datą" in r.text
    rid = _rezerwacja(conn, role["a"], "10:00")
    rezerwacje.usun(conn, rid, rezerwacje.POWOD_ODWOLAL, "test")
    assert role["WL"].post("/rozlicz", data=_form_rozliczenia(role["a"], rid)).status_code == 422
    rozliczenia.zamknij_miesiac(conn, "2020-01", "test")
    r = role["ADM"].post("/rozlicz", data=_form_rozliczenia(role["a"], data="2020-01-15"))
    assert r.status_code == 422 and "zamknięty" in r.text


def test_W14_fryzjerka_przenosi_cudza_rezerwacje_na_siebie_i_rozlicza(conn, role):
    rid = _rezerwacja(conn, role["b"], "10:00")
    a = role["A"]
    a.post(f"/rezerwacja/{rid}/przenies", data={"data": dzisiaj().isoformat(), "godzina": "10:00",
                                                "pracownik_id": str(role["a"])})
    assert "Rozlicz wizytę" in a.get(f"/rezerwacja/{rid}", headers={"HX-Request": "true"}).text
    assert a.post("/rozlicz", data=_form_rozliczenia(role["a"], rid)).status_code == 303
    assert wartosc(conn, "SELECT pracownik_id FROM wizyty WHERE rezerwacja_id = ?", (rid,)) == role["a"]
    zmiana = [h for h in _historia(conn, rid) if h["akcja"] == "Zmiana rezerwacji"][0]
    assert zmiana["uzytkownik"] == "Anna Kowalska" and "pracownik_id" in zmiana["szczegoly"]


# --- 3. Logowanie i uprawnienia ------------------------------------------------------------------------------------

M_BIEZ = dzisiaj().isoformat()[:7]
ADRESY_D3 = [
    "/finanse", "/finanse?k=koszty", "/finanse?k=raport", "/finanse?k=uslugi", "/finanse?k=miesiace",
    f"/miesiac/{M_BIEZ}", f"/miesiac/{M_BIEZ}/pdf", f"/miesiac/{M_BIEZ}/csv", f"/miesiac/{M_BIEZ}/wersje",
    "/magazyn/nowy", "/magazyn/zamowienie.txt", "/grafik", "/kadra", "/kadra?k=cennik",
    "/rodo", "/rodo/klauzula.pdf", "/rodo/zgody.pdf", "/klient/{kid}/eksport",
    "/ustawienia", "/ustawienia/zglos-blad", "/bezpieczenstwo", "/bezpieczenstwo/certyfikat-salonu.crt",
    "/kopie", "/kopie/pobierz/{kopia}",
]


def _przygotuj_d3(conn, role, salon, tmp_path):
    from salon.logika import klienci, kopie, wizyty
    wizyty.zapisz_wizyte(conn, _wizyta(salon, telefon="111111141"), salon["anna"])
    kid = klienci.znajdz_po_telefonie(conn, "111111141")["id"]
    kopia = kopie.wykonaj_kopie().name
    return kid, kopia


@pytest.mark.parametrize("adres", ADRESY_D3)
def test_D3_proba6_adresy_pdf_csv_po_hasle(conn, role, salon, tmp_path, adres):
    kid, kopia = _przygotuj_d3(conn, role, salon, tmp_path)
    url = adres.format(kid=kid, kopia=kopia)
    for kto, cel in (("A", "/kalendarz"), ("B", "/kalendarz"), ("WL", "/administrator")):
        r = role[kto].get(url)
        assert r.status_code in (302, 303), (kto, url, r.status_code)
        assert r.headers["location"].startswith(cel), (kto, url, r.headers["location"])
    if url.endswith(".crt"):
        return  # certyfikat istnieje tylko w trybie HTTPS; odmowa dla A, B i WL sprawdzona wyżej
    r = role["ADM"].get(url)
    assert r.status_code == 200, (url, r.status_code)


ZAPISY_D3 = [
    ("/finanse/koszt", {"data": dzisiaj().isoformat(), "kategoria": "Czynsz", "opis": "x", "kwota": "10"}, "koszty"),
    ("/grafik", {"daty": dzisiaj().isoformat(), "pracownik_id": "2", "od": "09:00", "do": "17:00"}, "grafik"),
    ("/kadra/usluga", {"nazwa": "Nowa", "kategoria": "Inne", "cena": "10", "czas_min": "30", "rodzaj": "Damska"},
     "uslugi"),
    ("/kadra/pracownik", {"nazwa": "Nowa Osoba", "pin": "555555"}, "pracownicy"),
    ("/magazyn/dostawa", {"produkt_id": "1", "opakowan": "1", "cena": "10"}, "partie"),
    ("/magazyn/produkt", {"nazwa": "Nowy", "jednostka": "ml", "pojemnosc": "10"}, "produkty"),
    ("/magazyn/import", {"tekst": "Import;ml;10;1;0;23;nie;"}, "produkty"),
    ("/magazyn/hurtownia", {"nazwa": "Hurt"}, "hurtownie"),
    ("/kopie/teraz", {}, None),
    ("/miesiac/zamknij", {"miesiac": M_BIEZ}, "rozliczenia_miesieczne"),
    (f"/miesiac/{M_BIEZ}/skladnik", {"pracownik_id": "2", "typ": "Dodatek", "kwota": "10", "opis": "x"},
     "skladniki_wynagrodzen"),
    ("/rodo/anonimizuj-nieaktywnych", {"potwierdz": "1"}, None),
]


@pytest.mark.parametrize("adres,dane,tabela", ZAPISY_D3)
def test_D3_proba6_zapisy_po_hasle(conn, role, salon, adres, dane, tabela):
    przed = wartosc(conn, f"SELECT COUNT(*) FROM {tabela}") if tabela else None
    for kto in ("A", "WL"):
        r = role[kto].post(adres, data=dane)
        assert r.status_code in (302, 303) and not r.headers["location"].startswith(adres), (kto, adres)
        if tabela:
            assert wartosc(conn, f"SELECT COUNT(*) FROM {tabela}") == przed, (kto, adres)


def test_D3_zakladki_magazynu_i_sumy_platnosci_po_hasle(conn, role, salon):
    from salon.logika import wizyty
    wizyty.zapisz_wizyte(conn, {**_wizyta(salon), "platnosc": "Karta"}, salon["anna"])
    for kto in ("A", "WL"):
        for k in ("dostawa", "ksef", "zamowienie"):
            strona = role[kto].get(f"/magazyn?k={k}").text
            assert "Przyjmij dostawę" not in strona and "Tekst zamówienia" not in strona
        kal = role[kto].get("/kalendarz").text
        assert "Utarg dnia" not in kal and "Gotówka / karta / BLIK" not in kal
        assert "<span>Karta</span>" not in role[kto].get("/rozlicz").text
    assert "Utarg dnia" in role["ADM"].get("/kalendarz").text
    assert "<span>Karta</span>" in role["ADM"].get("/rozlicz").text


def test_D2_wlascicielka_po_pinie_bez_finansow_z_wejsciem_do_trybu_administratora(conn, role):
    wiecej = role["WL"].get("/wiecej").text
    assert "Hasło administratora" in wiecej and 'href="/finanse"' not in wiecej
    assert 'href="/finanse"' in role["ADM"].get("/wiecej").text
    assert "Hasło administratora" not in role["A"].get("/wiecej").text


@pytest.mark.parametrize("adres", ["/finanse", f"/miesiac/{M_BIEZ}/pdf", "/kopie", "/magazyn?k=zamowienie"])
def test_D4_tryb_administratora_z_telefonu_i_spoza_komputera(conn, salon, app, adres):
    tel = TestClient(app, client=("10.8.0.5", 40000), follow_redirects=False,
                     headers={"User-Agent": "Mozilla/5.0 (Linux; Android 15; Pixel) Mobile Safari"})
    admin(tel, salon)
    assert tel.get(adres).status_code == 200


def test_D6_proba10_odswiezenie_nie_wylogowuje(conn, role):
    for _ in range(3):
        assert role["A"].get("/kalendarz").status_code == 200
        assert role["ADM"].get("/finanse").status_code == 200


def test_D6_proba10_restart_wylogowuje_wszystkich(conn, salon, app):
    from salon.web.aplikacja import utworz_aplikacje
    a, adm = klient(app, "192.168.1.81"), klient(app, "192.168.1.82")
    zaloguj(a, salon["anna"]["id"], "222222")
    admin(adm, salon)
    po_restarcie = utworz_aplikacje()
    for stary in (a, adm):
        nowy = TestClient(po_restarcie, follow_redirects=False, cookies=stary.cookies)
        assert nowy.get("/kalendarz").headers["location"] == "/logowanie"


def test_D1_pin_dokladnie_6_cyfr_i_logowanie_nowym_pinem(app, conn, salon):
    from salon.logika import pracownicy
    from salon.logika.pracownicy import BladDanych
    for zly in ("12345", "1234567", "12a456", "", " 12345"):
        with pytest.raises(BladDanych):
            pracownicy.zmien_pin(conn, salon["anna"]["id"], zly, "test")
    pracownicy.zmien_pin(conn, salon["anna"]["id"], "000000", "test")
    k = klient(app)
    r = k.post("/logowanie", data={"profil": str(salon["anna"]["id"]), "pin": "00000"})
    assert "/kalendarz" not in r.headers.get("location", "")
    zaloguj(k, salon["anna"]["id"], "000000")
    assert k.get("/kalendarz").status_code == 200
    assert k.get("/finanse").status_code != 200                # PIN fryzjerki nie otwiera ekranów z hasłem


def test_D8_haslo_12_znakow_i_dwa_rodzaje(conn, salon):
    from salon.logika import dostep
    from salon.logika.pracownicy import BladDanych
    for zle in ("Krotkie-1ab", "samaliterkabez", "123456789012"):
        with pytest.raises(BladDanych):
            dostep.zmien_haslo_admina(conn, HASLO, zle, zle, "test")
    dostep.zmien_haslo_admina(conn, HASLO, "dwanascie12zn", "dwanascie12zn", "test")
    assert dostep.sprawdz_haslo_admina(conn, "dwanascie12zn", "127.0.0.1")[0]


# --- 4. Klienci, wyszukiwanie i RODO -------------------------------------------------------------------------------

def test_K1_kazdy_dodaje_klienta_i_ostrzezenie_o_numerze(conn, role):
    r = role["A"].post("/klienci/nowy", data={"imie": "Łucja", "nazwisko": "Żółkiewska", "telefon": "111111151"})
    assert r.status_code == 303
    r = role["B"].post("/klienci/nowy", data={"imie": "Inna", "nazwisko": "Osoba", "telefon": "111 111 151"})
    assert "już istnieje" in r.text
    assert wartosc(conn, "SELECT COUNT(*) FROM klienci WHERE telefon LIKE '%111111151'") == 1


def test_K2_podpowiedzi_bez_polskich_znakow_i_od_srodka(conn, role):
    role["A"].post("/klienci/nowy", data={"imie": "Łucja", "nazwisko": "Żółkiewska", "telefon": "111111152"})
    for fraza in ("zolkiew", "lkiews", "ŁUCJA"):
        tresc = role["B"].get(f"/klienci/podpowiedz?po_nazwisku=1&imie={fraza}", headers={"HX-Request": "true"}).text
        assert "Żółkiewska" in tresc, fraza


def test_K3_K7_fryzjerka_widzi_i_edytuje_karte_z_historia_i_zdjeciami_innych(conn, role, salon, monkeypatch):
    from salon.logika import klienci, wizyty
    monkeypatch.setattr("salon.logika.wizyty.zapisz_zdjecie", lambda tresc, data, wid, rodzaj: f"{wid}_{rodzaj}.jpg")
    wid, _ = wizyty.zapisz_wizyte(conn, {**_wizyta(salon, telefon="111111153"), "pracownik_id": role["b"],
                                         "zgoda_zdjecia": True, "zdjecia": {"przed": b"x"}},
                                  {"id": role["b"], "nazwa": "Ewa Nowak", "czy_wlasciciel": 0})
    kid = klienci.znajdz_po_telefonie(conn, "111111153")["id"]
    karta = role["A"].get(f"/klient/{kid}").text
    assert "Koloryzacja" in karta and "Ewa Nowak" in karta and f"/zdjecie/{wid}/przed" in karta
    role["A"].post(f"/klient/{kid}/dane", data={"imie": "Ala", "nazwisko": "Zmieniona", "telefon": "111111153",
                                                "notatka": "woli rano"})
    assert klienci.klient(conn, kid)["nazwisko"] == "Zmieniona"


def test_K4_bez_zgody_zdjecia_nie_sa_zapisywane(conn, salon, monkeypatch):
    from salon.logika import wizyty
    zapisane = []
    monkeypatch.setattr("salon.logika.wizyty.zapisz_zdjecie", lambda *a: zapisane.append(a) or "x.jpg")
    wid, uwagi = wizyty.zapisz_wizyte(conn, {**_wizyta(salon, telefon="111111154"), "zdjecia": {"po": b"x"}},
                                      salon["anna"])
    assert not zapisane and "brak zgody" in uwagi[0]
    assert wartosc(conn, "SELECT foto_po FROM wizyty WHERE id = ?", (wid,)) is None


def test_K5_anonimizacja_zostawia_kwoty_i_prowizje(conn, salon):
    from salon.logika import klienci, rodo, wynagrodzenia
    from salon.logika import wizyty
    wid, _ = wizyty.zapisz_wizyte(conn, _wizyta(salon, telefon="111111155"), salon["anna"])
    przed = wynagrodzenia.pensja(conn, salon["anna"]["id"], M_BIEZ)["Należna pensja"]
    rodo.anonimizuj(conn, klienci.znajdz_po_telefonie(conn, "111111155")["id"], "test")
    w = wizyty.pobierz(conn, wid)
    assert w["razem"] == 200 and "111111155" not in (w["telefon"] or "")
    assert wynagrodzenia.pensja(conn, salon["anna"]["id"], M_BIEZ)["Należna pensja"] == przed


def test_K6_sms_otwiera_aplikacje_telefonu(conn, role):
    rid = _rezerwacja(conn, role["a"], "10:00", telefon="111111156")
    tresc = role["A"].get(f"/rezerwacja/{rid}", headers={"HX-Request": "true"}).text
    assert 'href="sms:+48111111156?body=' in tresc
    # Oznaczenie „wysłano” to tylko notatka człowieka – program nie ma bramki SMS.
    role["A"].post(f"/rezerwacja/{rid}/sms")
    assert wartosc(conn, "SELECT sms_wyslany FROM rezerwacje WHERE id = ?", (rid,))


# --- 5–6. Finanse i pensje: próba 7 (przykład ze specyfikacji 1.2) -------------------------------------------------

def _faktura_400(dzien):
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<Faktura xmlns="http://crd.gov.pl/wzor/2025/06/25/13775/">
  <Podmiot1><DaneIdentyfikacyjne><NIP>1111111111</NIP><Nazwa>Hurtownia Testowa</Nazwa></DaneIdentyfikacyjne></Podmiot1>
  <Fa><KodWaluty>PLN</KodWaluty><P_1>{dzien}</P_1><P_2>FV/400/TEST</P_2>
    <P_13_1>325.20</P_13_1><P_14_1>74.80</P_14_1><P_15>400.00</P_15><RodzajFaktury>VAT</RodzajFaktury>
    <FaWiersz><NrWierszaFa>1</NrWierszaFa><P_7>Farba 6.0 60g</P_7><P_8A>szt</P_8A><P_8B>5</P_8B>
      <P_11A>300.00</P_11A><P_12>23</P_12></FaWiersz>
    <FaWiersz><NrWierszaFa>2</NrWierszaFa><P_7>Transport</P_7><P_8A>szt</P_8A><P_8B>1</P_8B>
      <P_11A>100.00</P_11A><P_12>23</P_12></FaWiersz>
  </Fa>
</Faktura>""".encode()


@pytest.fixture
def przyklad_12(conn, salon):
    """Przychody 10 000 zł, koszty w Finansach 2500 zł (w tym faktura 400 zł), należne pensje 4000 zł."""
    from salon.konfiguracja import KATEGORIE_KOSZTOW, KATEGORIA_FAKTURY_MATERIALY
    from salon.logika import koszty, ksef, magazyn, pracownicy, wizyty, wynagrodzenia
    d = dzisiaj().isoformat()
    celina = pracownicy.dodaj_pracownika(conn, "Celina Test", "444444", "test", podstawa=0,
                                         prowizja_damskie=40, prowizja_meskie=20, prowizja_sprzedaz=0)
    magazyn.przyjmij_partie(conn, salon["farba"], 100, 6 / 1.23, 6, 23, uzytkownik="test")
    magazyn.przyjmij_partie(conn, salon["szampon"], 1, 500 / 1.23, 500, 23, uzytkownik="test")
    wl = {**salon["wl"], "admin": True}
    baza = {"data": d, "godzina": "10:00", "pracownik_id": celina, "anonimowy": True, "platnosc": "Gotówka"}
    wizyty.zapisz_wizyte(conn, {**baza, "uslugi": [{"nazwa": "Koloryzacja", "rodzaj": "Damska", "cena": 6000}],
                                "materialy": [{"produkt_id": salon["farba"], "ilosc": 100}]}, wl)
    wizyty.zapisz_wizyte(conn, {**baza, "platnosc": "Karta",
                                "uslugi": [{"nazwa": "Strzyżenie męskie", "rodzaj": "Męska", "cena": 3000}],
                                "sprzedaz": [{"produkt_id": salon["szampon"], "ilosc": 1, "cena": 1000}]}, wl)
    f = ksef.czytaj_fakture(_faktura_400(d))
    ksef.przyjmij(conn, f, {1: {"produkt_id": salon["farba"], "przelicznik": 60}, 2: {"produkt_id": "pomin"}},
                  "test", kategoria=KATEGORIA_FAKTURY_MATERIALY)
    koszty.dodaj_koszt(conn, d, KATEGORIE_KOSZTOW[0], "Czynsz, media, ZUS i podatki", 2100, "test")
    wynagrodzenia.dodaj_skladnik(conn, celina, M_BIEZ, "Zaliczka", 1000, "zaliczka", "test")
    return celina


def test_F2_F3_F5_S2_S3_P1_P6_proba7_wynik_3500_na_ekranie_pdf_i_csv(conn, salon, app, przyklad_12):
    from salon.logika import magazyn, rozliczenia, wynagrodzenia
    role = {"ADM": klient(app, "192.168.1.90")}
    admin(role["ADM"], salon)
    r = rozliczenia.raport_miesiaca(conn, M_BIEZ)["Salon"]
    assert r["Przychód brutto"] == 10000
    assert r["Wynagrodzenia razem"] == 4000
    assert r["Wynik salonu"] == 3500                      # F2; FIFO 600 i zaliczka 1000 nie obniżają (F3, P6)
    assert r["Zużycie materiałów (wg wizyt)"] == 600
    k = wiersze(conn, "SELECT * FROM koszty WHERE anulowany = 0 ORDER BY id")
    assert [x["kwota"] for x in k] == [400, 2100] and k[0]["data"] == dzisiaj().isoformat()     # S2, F5
    assert magazyn.stan(conn, salon["farba"]) == 300                                            # S3: tylko materiały
    c = wynagrodzenia.pensja(conn, przyklad_12, M_BIEZ)
    assert (c["Należna pensja"], c["Zaliczki"], c["Pozostało do wypłaty"]) == (3000, 1000, 2000)
    pozostalo = sum(p["Pozostało do wypłaty"] for p in rozliczenia.raport_miesiaca(conn, M_BIEZ)["Pracownicy"])
    assert pozostalo == 3000
    ekran = role["ADM"].get(f"/miesiac/{M_BIEZ}").text.replace("\xa0", " ")
    assert "3 500,00 zł" in ekran and "10 000,00 zł" in ekran and "4 000,00 zł" in ekran
    csv = role["ADM"].get(f"/miesiac/{M_BIEZ}/csv").content.decode("utf-8-sig")
    assert "Wynik salonu;3500,00" in csv and "Przychód brutto;10000,00" in csv
    assert "Celina Test;2;10000,00;0,00;3000,00;0,00;0,00;3000,00;1000,00;0,00;2000,00" in csv
    assert ";400,00" in csv and ";2100,00" in csv
    assert role["ADM"].get(f"/miesiac/{M_BIEZ}/pdf").content[:4] == b"%PDF"


def test_F2_P6_proba7_kwoty_w_pdf(salon, app, przyklad_12):
    """Kwoty próby 7 w treści PDF. Wymaga pypdf (tylko do testów); bez niego pomijany tylko ten test."""
    pypdf = pytest.importorskip("pypdf")
    k = klient(app, "192.168.1.90")
    admin(k, salon)
    pdf = k.get(f"/miesiac/{M_BIEZ}/pdf").content
    import io
    tekst = "".join(s.extract_text() for s in pypdf.PdfReader(io.BytesIO(pdf)).pages).replace("\xa0", " ")
    for kwota in ("3 500,00", "10 000,00", "4 000,00", "2 000,00", "400,00"):
        assert kwota in tekst, kwota


def test_P2_prowizja_od_kwoty_klienta_bez_odejmowania_materialow(conn, przyklad_12):
    from salon.logika import wynagrodzenia
    p = wynagrodzenia.pensja(conn, przyklad_12, M_BIEZ)
    assert p["Prowizja damskie"] == 2400                  # 40% z 6000, mimo zużycia materiałów za 600 zł


# --- 7. Magazyn --------------------------------------------------------------------------------------------------

def test_M3_czasowo_nieuzywany_nadal_przy_wizycie_i_w_dostawie(conn, role, salon):
    from salon.logika import magazyn
    p = magazyn.produkt(conn, salon["farba"])
    magazyn.zapisz_produkt(conn, {**p, "min_stan": 100, "czasowo_nieuzywany": "1"}, "test", salon["farba"])
    assert "Farba 6.0" in role["A"].get("/rozlicz?nowa=1").text
    assert "Farba 6.0" in role["ADM"].get("/magazyn?k=dostawa").text
    assert "Farba 6.0" not in role["ADM"].get("/magazyn/zamowienie.txt").text


def test_M4_ilosc_do_minimum_w_pelnych_opakowaniach_i_granica(conn, salon):
    from salon.logika import magazyn
    pid = magazyn.zapisz_produkt(conn, {"nazwa": "Maska 250 ml", "jednostka": "ml", "pojemnosc": 250, "min_stan": 500,
                                        "cena_opakowania": 30, "czasowo_nieuzywany": "0"}, "test")
    def propozycja():
        return {p["id"]: p["opakowan"] for p in magazyn.do_zamowienia(conn)}.get(pid)
    assert propozycja() == 2                                    # 0 → 500: dwa opakowania po 250
    _dostawa(conn, pid, 1)
    assert propozycja() == 2                                    # brak 499 → nadal 2 pełne opakowania
    _dostawa(conn, pid, 249)
    assert propozycja() == 1                                    # brak 250 → jedno
    _dostawa(conn, pid, 249.5)
    assert propozycja() == 1                                    # brak 0,5 → jedno pełne opakowanie
    _dostawa(conn, pid, 0.5)
    assert propozycja() is None                                 # równo z minimum – bez domyślnego zamówienia
    assert not {p["id"]: p for p in magazyn.pozycje_zamowienia(conn)}[pid]["domyslnie"]


def test_M5_M6_stany_bez_cen_zakupu_dla_fryzjerki_i_pinu(conn, role, salon):
    _dostawa(conn, salon["farba"], 60, 0.77)
    for kto in ("A", "B", "WL"):
        for adres in ("/magazyn", f"/magazyn/produkt/{salon['farba']}", "/rozlicz?nowa=1"):
            tresc = role[kto].get(adres).text
            assert "Wartość magazynu" not in tresc and "Marża" not in tresc and "0,77" not in tresc, (kto, adres)
        assert "Farba 6.0" in role[kto].get("/magazyn").text
    assert "Wartość magazynu" in role["ADM"].get("/magazyn").text


def test_M7_zuzycie_ponad_stan_bez_blokady_i_dostawa_pokrywa_brak(conn, salon):
    from salon.logika import magazyn, wizyty
    _dostawa(conn, salon["farba"], 20)
    wizyty.zapisz_wizyte(conn, _wizyta(salon, [(salon["farba"], 60)]), salon["anna"])
    assert magazyn.stan(conn, salon["farba"]) == -40
    _dostawa(conn, salon["farba"], 100)
    assert magazyn.stan(conn, salon["farba"]) == 60


def test_M1_proba8_dostawa_reczna_z_dawnym_polem_bez_kosztu(conn, role, salon):
    przed = wartosc(conn, "SELECT COUNT(*) FROM koszty")
    for dawne in ({"koszt": "1"}, {"dodaj_koszt": "1", "kategoria": "Czynsz i Rachunki"}, {"jako_koszt": "on"}):
        role["ADM"].post("/magazyn/dostawa", data={"produkt_id": "1", "opakowan": "1", "cena": "30",
                                                   "data": dzisiaj().isoformat(), **dawne})
    assert wartosc(conn, "SELECT COUNT(*) FROM koszty") == przed
    assert wartosc(conn, "SELECT COUNT(*) FROM partie") == 3


# --- 8. Faktury KSeF ---------------------------------------------------------------------------------------------

def test_S4_proba9_faktura_z_roznica_kwot_zapisana_po_uzasadnieniu(conn, role, salon):
    """Ścieżka HTTP pilnowana przez test_http_rozbieznosc_podglad_zatwierdzenie; tu odmowa bez trybu administratora."""
    xml = _faktura_400(dzisiaj().isoformat()).replace(b"<P_15>400.00</P_15>", b"<P_15>390.00</P_15>")
    for kto in ("A", "WL"):
        r = role[kto].post("/magazyn/ksef", files={"plik": ("f.xml", xml, "application/xml")})
        assert r.status_code in (302, 303) and wartosc(conn, "SELECT COUNT(*) FROM dokumenty_zakupu") == 0
    r = role["ADM"].post("/magazyn/ksef", files={"plik": ("f.xml", xml, "application/xml")})
    r = role["ADM"].get(r.headers["location"])
    assert r.status_code == 200 and "Wymagana weryfikacja właścicielki" in r.text


# --- 9. Instalacja, aktualizacja i dane ----------------------------------------------------------------------------

def test_I7_trzy_tryby_dostepu_w_kreatorze():
    from pathlib import Path
    kreator = (Path(__file__).resolve().parents[1] / "salon/szablony/kreator.html").read_text(encoding="utf-8")
    for tryb in ('value="lokalny"', 'value="https"', 'value="serwer"'):
        assert tryb in kreator


def test_I8_autostart_domyslnie_wylaczony(tmp_path, monkeypatch):
    import os
    if os.name == "nt":
        pytest.skip("autostart Windows sprawdzany na maszynie Windows")
    monkeypatch.setenv("HOME", str(tmp_path))
    import importlib
    from salon import okno
    importlib.reload(okno)
    assert okno.autostart() is False


def test_I9_zwykla_kopia_nie_jest_szyfrowana(conn, salon):
    import zipfile
    from salon.logika import kopie
    plik = kopie.wykonaj_kopie()
    with zipfile.ZipFile(plik) as z:
        assert any(n.endswith("salon4.db") for n in z.namelist())
        assert not any(i.flag_bits & 0x1 for i in z.infolist())


def test_I10_licencja_gpl_i_autor_w_programie(app, salon):
    from pathlib import Path
    import salon as program
    assert "GNU GENERAL PUBLIC LICENSE" in (Path(program.__file__).resolve().parents[1] / "LICENSE.txt").read_text()
    assert program.LICENCJA.startswith("GPL-3.0") and program.AUTOR and "@" in program.EMAIL_AUTORA
    strona = klient(app).get("/logowanie").text
    assert program.AUTOR in strona and "GPL-3.0" in strona
