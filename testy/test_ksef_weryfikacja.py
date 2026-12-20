"""Ręczna decyzja właścicielki; dokumenty i dane wyłącznie syntetyczne."""
import copy
import json

import pytest

from salon.baza import wartosc, wiersz
from salon.logika import ksef, magazyn
from salon.logika.podglad import zapisu
from test_nowe_moduly import FAKTURA
from test_zasady_410 import http


ROZBIEZNA = FAKTURA.replace(b"<P_15>147.60</P_15>", b"<P_15>132.84</P_15>")


def decyzje(salon):
    return {1: {"produkt_id": salon["farba"], "przelicznik": 60},
            2: {"produkt_id": "pomin"}}


def uzgodnienie(**kw):
    d = {"potwierdzono": True, "tryb": "pozycje", "powod": "Rabat 10% według syntetycznego dokumentu.",
         "wartosci": {1: "66,42", 2: "66,42"}, "poza_pozycjami": "0"}
    d.update(kw)
    return d


def pusta_baza(conn):
    for t in ("koszty", "dokumenty_zakupu", "partie", "ruchy_magazynu"):
        assert wartosc(conn, f"SELECT COUNT(*) FROM {t}") == 0, t


def test_parser_dopuszcza_podglad_rozbieznosci():
    f = ksef.czytaj_fakture(ROZBIEZNA)
    assert f.wymaga_weryfikacji
    assert f.suma_pozycji_brutto == 147.6
    assert f.roznica_brutto == -14.76
    assert f.xml == ROZBIEZNA


def test_brak_weryfikacji_blokuje_zapis(conn, salon):
    with pytest.raises(ksef.BladFaktury, match="weryfikacji"):
        ksef.przyjmij(conn, ksef.czytaj_fakture(ROZBIEZNA), decyzje(salon), "Ilona")
    pusta_baza(conn)


@pytest.mark.parametrize("pole,wartosc_pola", [
    ("potwierdzono", False), ("powod", " "), ("tryb", "nieznany"),
    ("wartosci", {1: "66,42"}), ("wartosci", {1: "NaN", 2: "66.42"}),
    ("wartosci", {1: "abc", 2: "66.42"}), ("wartosci", {1: "-1", 2: "133.84"}),
    ("wartosci", {1: "60", 2: "60"}), ("poza_pozycjami", "inf"),
])
def test_bledy_uzgodnienia_nic_nie_zapisuja(conn, salon, pole, wartosc_pola):
    with pytest.raises(ksef.BladFaktury):
        ksef.przyjmij(conn, ksef.czytaj_fakture(ROZBIEZNA), decyzje(salon), "Ilona",
                     weryfikacja=uzgodnienie(**{pole: wartosc_pola}))
    pusta_baza(conn)


def test_poprawne_uzgodnienie_koszt_fifo_xml_i_historia(conn, salon):
    f = ksef.czytaj_fakture(ROZBIEZNA)
    przed = copy.deepcopy(f)
    ksef.przyjmij(conn, f, decyzje(salon), "Ilona", weryfikacja=uzgodnienie())
    assert f == przed
    assert wartosc(conn, "SELECT kwota FROM koszty") == 132.84
    assert magazyn.stan(conn, salon["farba"]) == 120
    assert wartosc(conn, "SELECT cena_brutto FROM partie") == pytest.approx(66.42 / 120)
    assert wartosc(conn, "SELECT oryginal_xml FROM dokumenty_zakupu") == ROZBIEZNA
    log = wiersz(conn, "SELECT * FROM historia_zmian WHERE akcja='Ręczna weryfikacja kwot brutto'")
    assert log["uzytkownik"] == "Ilona" and log["obiekt_id"]
    dane = json.loads(log["szczegoly"])
    assert dane["pozycje"][0]["brutto_przed"] == 73.8
    assert dane["pozycje"][0]["brutto_po"] == 66.42
    assert dane["roznica_przed"] == -14.76
    with pytest.raises(ksef.BladFaktury, match="już"):
        ksef.przyjmij(conn, f, decyzje(salon), "Ilona", weryfikacja=uzgodnienie())
    assert wartosc(conn, "SELECT COUNT(*) FROM koszty") == 1
    assert magazyn.stan(conn, salon["farba"]) == 120


def test_tylko_koszt_z_rozbieznoscia(conn, salon):
    ksef.przyjmij(conn, ksef.czytaj_fakture(ROZBIEZNA), {}, "Ilona",
                 weryfikacja=uzgodnienie(tryb="koszt", wartosci={}))
    assert wartosc(conn, "SELECT kwota FROM koszty") == 132.84
    assert wartosc(conn, "SELECT COUNT(*) FROM partie") == 0
    assert wartosc(conn, "SELECT COUNT(*) FROM ruchy_magazynu") == 0


def test_tylko_koszt_nie_moze_po_cichu_pominac_wybranego_towaru(conn, salon):
    with pytest.raises(ksef.BladFaktury, match="pominięcia"):
        ksef.przyjmij(conn, ksef.czytaj_fakture(ROZBIEZNA), decyzje(salon), "Ilona",
                     weryfikacja=uzgodnienie(tryb="koszt"))
    pusta_baza(conn)


def test_kwota_poza_pozycjami_nie_jest_drugim_kosztem(conn, salon):
    ksef.przyjmij(conn, ksef.czytaj_fakture(ROZBIEZNA), decyzje(salon), "Ilona",
                 weryfikacja=uzgodnienie(wartosci={1: "60", 2: "60"}, poza_pozycjami="12,84"))
    assert wartosc(conn, "SELECT COUNT(*) FROM koszty") == 1
    assert wartosc(conn, "SELECT kwota FROM koszty") == 132.84
    assert wartosc(conn, "SELECT cena_brutto FROM partie") == 0.5


def test_podglad_wycofuje_takze_historie(conn, salon):
    f = ksef.czytaj_fakture(ROZBIEZNA)
    n = wartosc(conn, "SELECT COUNT(*) FROM historia_zmian")
    zmiany = zapisu(conn, lambda: ksef.przyjmij(conn, f, decyzje(salon), "Ilona", weryfikacja=uzgodnienie()))
    assert zmiany
    pusta_baza(conn)
    assert wartosc(conn, "SELECT COUNT(*) FROM historia_zmian") == n
    assert f.wymaga_weryfikacji


def test_niewielka_roznica_nadal_obslugiwana():
    f = ksef.czytaj_fakture(FAKTURA.replace(b"<P_15>147.60</P_15>", b"<P_15>147.61</P_15>"))
    assert not f.wymaga_weryfikacji and f.suma_pozycji_brutto == 147.61


def test_31_pozycji_roznica_4_grosze_uzgodniona_jako_zaokraglenie(conn, salon):
    # W pełni wymyślone nazwy i kwoty; nie jest to faktura użytkownika.
    rows = "".join(
        f"<FaWiersz><NrWierszaFa>{i}</NrWierszaFa><P_7>Towar testowy {i}</P_7>"
        f"<P_8B>1</P_8B><P_11>{'1.03' if i<=13 else '1.00'}</P_11><P_12>23</P_12></FaWiersz>"
        for i in range(1, 32))
    xml = (f"<Faktura><Podmiot1><DaneIdentyfikacyjne><NIP>1111111111</NIP><Nazwa>Test</Nazwa>"
           f"</DaneIdentyfikacyjne></Podmiot1><Fa><KodWaluty>PLN</KodWaluty><P_1>2026-11-05</P_1>"
           f"<P_2>TEST-31-POZYCJI</P_2><P_15>38.61</P_15>{rows}</Fa></Faktura>").encode()
    f = ksef.czytaj_fakture(xml)
    assert len(f.pozycje) == 31 and f.suma_pozycji_brutto == 38.65
    assert f.roznica_brutto == -0.04 and f.wymaga_weryfikacji
    ksef.przyjmij(conn, f, {1: {"produkt_id": salon["farba"], "przelicznik": 1}}, "Ilona",
                 weryfikacja=uzgodnienie(wartosci={p.nr: str(p.wartosc_brutto) for p in f.pozycje},
                                         poza_pozycjami="-0,04", powod="Różnica zaokrągleń VAT"))
    assert wartosc(conn, "SELECT kwota FROM koszty") == 38.61
    assert wartosc(conn, "SELECT COUNT(*) FROM partie") == 1
    assert wartosc(conn, "SELECT cena_brutto FROM partie") == 1.27


def post_dane(salon):
    return {"produkt_1": salon["farba"], "przelicznik_1": "60", "produkt_2": "pomin",
            "kategoria": "Materiały", "weryfikacja_brutto": "1", "weryfikacja_tryb": "pozycje",
            "weryfikacja_powod": "Rabat syntetyczny", "brutto_1": "66,42", "brutto_2": "66,42",
            "weryfikacja_poza": "0"}


def test_http_rozbieznosc_podglad_zatwierdzenie(http, conn, salon):
    from salon.konfiguracja import KATEGORIA_FAKTURY_MATERIALY
    r = http.post("/magazyn/ksef", files={"plik": ("test.xml", ROZBIEZNA, "application/xml")})
    assert "Wymagana weryfikacja właścicielki" in r.text
    url = str(r.url)
    pusta_baza(conn)
    dane = post_dane(salon)
    dane["kategoria"] = KATEGORIA_FAKTURY_MATERIALY
    r = http.post(url, data=dane)
    assert "Potwierdź skutki zapisu" in r.text and "Rabat syntetyczny" in r.text
    pusta_baza(conn)
    back = http.post(url, data={**dane, "potwierdz_podglad": "1", "wroc_do_faktury": "1"})
    assert 'value="66,42"' in back.text and "Rabat syntetyczny" in back.text
    pusta_baza(conn)
    r = http.post(url, data={**dane, "potwierdz_podglad": "1"})
    assert "Przyjęto fakturę" in r.text
    assert wartosc(conn, "SELECT kwota FROM koszty") == 132.84
    assert magazyn.stan(conn, salon["farba"]) == 120


def test_http_blad_zachowuje_pola_i_nic_nie_zapisuje(http, conn, salon):
    r = http.post("/magazyn/ksef", files={"plik": ("test.xml", ROZBIEZNA, "application/xml")})
    d = post_dane(salon)
    d["brutto_1"] = "61,11"
    r = http.post(str(r.url), data=d)
    assert "pozostaje różnica" in r.text and 'value="61,11"' in r.text
    assert "Rabat syntetyczny" in r.text
    pusta_baza(conn)


def test_http_pracownica_nie_moze_importowac(http, conn, salon):
    http.post("/wyloguj")
    http.post("/logowanie", data={"profil": salon["anna"]["id"], "pin": "222222"})
    r = http.post("/magazyn/ksef", files={"plik": ("test.xml", ROZBIEZNA, "application/xml")},
                  follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/kalendarz"
    pusta_baza(conn)
