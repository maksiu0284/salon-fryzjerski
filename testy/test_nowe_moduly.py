import io
import zipfile
from datetime import datetime

import pytest

FAKTURA = """<?xml version="1.0" encoding="UTF-8"?>
<Faktura xmlns="http://crd.gov.pl/wzor/2025/06/25/13775/">
  <Podmiot1><DaneIdentyfikacyjne><NIP>1111111111</NIP><Nazwa>Hurtownia Fryz Sp. z o.o.</Nazwa></DaneIdentyfikacyjne></Podmiot1>
  <Fa>
    <KodWaluty>PLN</KodWaluty><P_1>2026-10-20</P_1><P_2>FV/10/2026</P_2>
    <P_13_1>120.00</P_13_1><P_14_1>27.60</P_14_1><P_15>147.60</P_15><RodzajFaktury>VAT</RodzajFaktury>
    <FaWiersz><NrWierszaFa>1</NrWierszaFa><P_7>Farba 6.0 60g</P_7><P_8A>szt</P_8A><P_8B>2</P_8B>
      <P_9A>30.00</P_9A><P_11>60.00</P_11><P_12>23</P_12></FaWiersz>
    <FaWiersz><NrWierszaFa>2</NrWierszaFa><P_7>Szampon 250 ml</P_7><P_8A>szt</P_8A><P_8B>2</P_8B>
      <P_9A>30.00</P_9A><P_11>60.00</P_11><P_12>23</P_12></FaWiersz>
  </Fa>
</Faktura>""".encode()


def _grafik(conn, salon, dzien, do, wolne=False):
    from salon.logika import pracownicy
    for p in (salon["wl"]["id"], salon["anna"]["id"]):
        pracownicy.zapisz_grafik(conn, [dzien], p, "09:00", do, wolne, "", "test")


def test_przycisk_po_zamknieciu_wedlug_grafiku(conn, salon):
    from salon.logika.rozliczenia import stan_przycisku_zamkniecia
    _grafik(conn, salon, "2026-10-31", "16:00")
    assert not stan_przycisku_zamkniecia(conn, datetime(2026, 10, 31, 15, 59))["mozna"]
    stan = stan_przycisku_zamkniecia(conn, datetime(2026, 10, 31, 16, 0))
    assert stan["mozna"] and stan["godzina"] == "16:00"
    assert not stan_przycisku_zamkniecia(conn, datetime(2026, 10, 30, 23, 0))["ostatni_dzien"]


def test_przycisk_bez_grafiku_i_dzien_wolny(conn, salon):
    from salon.logika.rozliczenia import stan_przycisku_zamkniecia
    assert not stan_przycisku_zamkniecia(conn, datetime(2026, 11, 30, 17, 0))["mozna"]
    assert stan_przycisku_zamkniecia(conn, datetime(2026, 11, 30, 18, 0))["mozna"]
    _grafik(conn, salon, "2026-12-31", "", wolne=True)
    stan = stan_przycisku_zamkniecia(conn, datetime(2026, 12, 31, 8, 0))
    assert stan["mozna"] and stan["godzina"] is None


def test_ksef_wymaga_decyzji(conn, salon):
    from salon.logika import ksef, magazyn
    f = ksef.czytaj_fakture(FAKTURA, "1111111111-20261020-ABCDEF123456-01.xml")
    assert f.numer == "FV/10/2026" and len(f.pozycje) == 2 and f.kwota_brutto == 147.6
    ksef.zaproponuj(conn, f)
    wynik = ksef.przyjmij(conn, f, {1: {"produkt_id": salon["farba"], "przelicznik": 60, "zapamietaj": True},
                                    2: {"produkt_id": "pomin"}}, "test")
    assert wynik == {"przyjete": 1, "pominiete": 1, "wydane": 0}
    assert magazyn.stan(conn, salon["farba"]) == pytest.approx(120)
    with pytest.raises(ksef.BladFaktury):
        ksef.przyjmij(conn, f, {}, "test")
    f2 = ksef.czytaj_fakture(FAKTURA.replace(b"FV/10/2026", b"FV/11/2026"), "")
    ksef.zaproponuj(conn, f2)
    assert f2.pozycje[0].zapamietane and f2.pozycje[0].przelicznik == 60


def test_ksef_odrzuca_encje():
    from salon.logika import ksef
    with pytest.raises(ksef.BladFaktury):
        ksef.czytaj_fakture(b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "b">]><Faktura/>')


def test_rodo_eksport_i_anonimizacja(conn, salon):
    from salon.logika import klienci, pdf, rodo
    kid = klienci.zapisz_klienta(conn, "Ewa", "Nowak", "500000001", "test") if hasattr(klienci, "zapisz_klienta") else None
    if kid is None:
        conn.execute("INSERT INTO klienci (imie, nazwisko, telefon, utworzono) VALUES ('Ewa', 'Nowak', '500000001', '2020-01-01')")
        kid = conn.execute("SELECT id FROM klienci WHERE telefon = '500000001'").fetchone()[0]
    with pytest.raises(ValueError):
        klienci.zapisz_dane_zdrowotne(conn, kid, "alergia na PPD", "test")
    klienci.ustaw_zgode(conn, kid, "dane_zdrowotne", True, "test", klienci.SPOSOBY_ZGODY[0])
    klienci.zapisz_dane_zdrowotne(conn, kid, "alergia na PPD", "test")
    dane = rodo.eksport_klienta(conn, kid)
    assert dane["Klient"]["Informacje o zdrowiu"] == "alergia na PPD"
    paczka = rodo.paczka_eksportu(conn, kid, pdf.dane_klienta(dane, "Salon"))
    assert "dane_klienta.pdf" in zipfile.ZipFile(io.BytesIO(paczka)).namelist()
    assert pdf.formularz_zgod(klienci.ZGODY, "Salon", klienci.klient(conn, kid))[:4] == b"%PDF"
    assert pdf.klauzula_informacyjna(rodo.klauzula(conn), "Salon")[:4] == b"%PDF"
    rodo.anonimizuj(conn, kid, "test")
    k = klienci.klient(conn, kid)
    assert k["anonimizowano"] and not k["telefon"] and not k["dane_zdrowotne"]
    with pytest.raises(ValueError):
        rodo.eksport_klienta(conn, kid)


def test_kopia_i_przywrocenie(conn, salon, tmp_path):
    from salon.baza import ustawienia, zapisz_ustawienie
    from salon.logika import kopie
    katalog = tmp_path / "kopie"
    plik = kopie.wykonaj_kopie(str(katalog), 2, "test")
    assert plik.exists() and kopie.lista_kopii(str(katalog))
    assert kopie.plik_kopii(str(katalog), "../salon4.db") is None
    zapisz_ustawienie(conn, "nazwa_salonu", "Zmieniona")
    conn.commit()
    zabezpieczenie = kopie.przywroc_kopie(plik.read_bytes(), "test")
    assert zabezpieczenie.exists()
    from salon.baza import polaczenie
    with polaczenie() as c2:
        assert ustawienia(c2)["nazwa_salonu"] == "Salon Testowy"
    with pytest.raises(ValueError):
        kopie.przywroc_kopie(b"to nie zip", "test")


def test_raport_pdf(conn, salon):
    from salon.logika import pdf, rozliczenia
    r = rozliczenia.raport_miesiaca(conn, "2026-10")
    assert pdf.raport_miesiaca(r, "Salon", None)[:4] == b"%PDF"
    assert pdf.kod_odzyskiwania("ABCD-EFGH-IJKL-MNOP", "Salon")[:4] == b"%PDF"


def test_odzyskiwanie_z_nowym_pinem(conn, salon):
    from salon.baza import zapisz_ustawienie
    from salon.logika import dostep
    from salon.narzedzia import hash_sekretu
    zapisz_ustawienie(conn, "kod_odzyskiwania", hash_sekretu("ABCDEFGHJKLMNPQR"))
    for _ in range(5):
        dostep.zaloguj_pinem(conn, salon["wl"]["id"], "000000", "1.2.3.4")
    kod, blad = dostep.odzyskaj_haslo(conn, "ABCD-EFGH-JKLM-NPQR", "Inne-haslo-2026", "Inne-haslo-2026", "1.2.3.4", "654321")
    assert kod and not blad
    assert dostep.sprawdz_haslo_admina(conn, "Inne-haslo-2026", "1.2.3.4")[0]
    assert dostep.zaloguj_pinem(conn, salon["wl"]["id"], "654321", "1.2.3.4")[0]
    with pytest.raises(dostep.BladDanych):
        dostep.odzyskaj_haslo(conn, kod, "Inne-haslo-2027", "Inne-haslo-2027", "1.2.3.4", "12")
