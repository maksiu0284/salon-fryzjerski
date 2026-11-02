import pytest

from salon.logika import magazyn


def test_fifo_i_niedobor(salon, conn):
    magazyn.przyjmij_partie(conn, 1, 100, 0.40, 0.50, data="2026-01-01")
    magazyn.przyjmij_partie(conn, 1, 100, 0.80, 1.00, data="2026-02-01")
    w = magazyn.wydaj(conn, 1, 150, "zuzycie")
    assert w.koszt_brutto == pytest.approx(100 * 0.5 + 50 * 1.0)
    assert w.koszt_netto == pytest.approx(100 * 0.4 + 50 * 0.8)
    assert magazyn.stan(conn, 1) == pytest.approx(50)
    w2 = magazyn.wydaj(conn, 1, 80, "zuzycie")
    assert w2.niedobor == pytest.approx(30)
    assert magazyn.stan(conn, 1) == pytest.approx(-30)
    magazyn.przyjmij_partie(conn, 1, 100, 0.8, 1.0)
    assert magazyn.stan(conn, 1) == pytest.approx(70)


def test_zwrot_do_tych_samych_partii(salon, conn):
    p1 = magazyn.przyjmij_partie(conn, 1, 10, 1, 1.23, data="2026-01-01")
    p2 = magazyn.przyjmij_partie(conn, 1, 10, 2, 2.46, data="2026-01-02")
    magazyn.wydaj(conn, 1, 15, "zuzycie", wizyta_id=99)
    magazyn.cofnij_wydania_wizyty(conn, 99)
    stany = dict(conn.execute("SELECT id, pozostalo FROM partie").fetchall())
    assert stany[p1] == pytest.approx(10) and stany[p2] == pytest.approx(10)
    assert magazyn.cofnij_wydania_wizyty(conn, 99) == 0


def test_korekta(salon, conn):
    magazyn.przyjmij_partie(conn, 1, 10, 1, 1.23)
    magazyn.korekta_stanu(conn, 1, 4)
    assert magazyn.stan(conn, 1) == pytest.approx(4)
    magazyn.korekta_stanu(conn, 1, 12)
    assert magazyn.stan(conn, 1) == pytest.approx(12)


def test_ilosc_dodatnia(salon, conn):
    with pytest.raises(magazyn.BladMagazynu):
        magazyn.wydaj(conn, 1, 0, "zuzycie")
