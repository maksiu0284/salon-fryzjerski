from datetime import date, timedelta

import pytest

from salon.logika import rezerwacje as r


def _dane(salon, **zmiany):
    d = {"data": (date.today() + timedelta(days=1)).isoformat(), "godzina": "10:00", "pracownik_id": salon["anna"]["id"],
         "imie": "Joanna", "nazwisko": "Nowak", "telefon": "500 000 001", "uslugi": [salon["uslugi"]["k"]]}
    d.update(zmiany)
    return d


def test_dodanie_i_czas_z_uslug(salon, conn):
    rid = r.dodaj(conn, _dane(salon), "test")
    rez = r.pobierz(conn, rid)
    assert rez["czas_min"] == 120 and rez["uslugi_opis"] == "Koloryzacja"
    assert rez["telefon"] == "+48500000001"
    assert conn.execute("SELECT COUNT(*) FROM klienci").fetchone()[0] == 1


def test_bez_telefonu_tylko_opis(salon, conn):
    rid = r.dodaj(conn, _dane(salon, imie="Pani z grzywką", nazwisko="", telefon=""), "test")
    assert r.pobierz(conn, rid)["telefon"] == ""
    with pytest.raises(r.BladRezerwacji):
        r.dodaj(conn, _dane(salon, imie="", nazwisko="", telefon=""), "test")


def test_kolizje_ostrzegaja_ale_pozwalaja(salon, conn):
    r.dodaj(conn, _dane(salon), "test")
    d = _dane(salon, godzina="11:00", imie="Ewa", uslugi=[salon["uslugi"]["d"]])
    kol = r.kolizje(conn, d["pracownik_id"], d["data"], "11:00", 45)
    assert kol and "Joanna Nowak" in kol[0] and "10:00–12:00" in kol[0]
    r.dodaj(conn, d, "test")
    assert not r.kolizje(conn, d["pracownik_id"], d["data"], "12:00", 30)


def test_zmiana_terminu_kasuje_sms(salon, conn):
    rid = r.dodaj(conn, _dane(salon), "test")
    r.oznacz_sms(conn, rid, "test")
    r.aktualizuj(conn, rid, _dane(salon, notatki="x"), "test")
    assert r.pobierz(conn, rid)["sms_wyslany"]
    wynik = r.aktualizuj(conn, rid, _dane(salon, godzina="12:00"), "test")
    assert wynik["zmiana_terminu"] and r.pobierz(conn, rid)["sms_wyslany"] is None


def test_usuwanie_z_powodem(salon, conn):
    a = r.dodaj(conn, _dane(salon), "test")
    b = r.dodaj(conn, _dane(salon, godzina="15:00"), "test")
    r.usun(conn, a, r.POWOD_ODWOLAL, "test")
    r.usun(conn, b, r.POWOD_POMYLKA, "test")
    assert r.pobierz(conn, a)["status"] == "Odwołana"
    assert r.pobierz(conn, b) is None
    assert not r.kolizje(conn, salon["anna"]["id"], _dane(salon)["data"], "10:00", 60)


def test_wolne_okna(salon, conn):
    okna = r.wolne_okna([{"godzina": "10:00", "czas_min": 60, "status": "Zaplanowana"}], "09:00", "13:00")
    assert okna == [("09:00", "10:00"), ("11:00", "13:00")]
