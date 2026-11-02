from ..baza import transakcja, wiersz, wiersze, zapisz_historie
from ..konfiguracja import KATEGORIE_KOSZTOW
from ..narzedzia import data_iso, kwota, liczba, teraz_tekst
from .podatek import netto


def dodaj_koszt(conn, data: str, kategoria: str, opis: str, kwota_brutto, kto: str, stawka_vat=23.0,
                kwota_netto=None, zrodlo: str = "Ręcznie") -> int:
    dzien = data_iso(data)
    if not dzien:
        raise ValueError("Podaj poprawną datę kosztu.")
    if kategoria not in KATEGORIE_KOSZTOW:
        raise ValueError("Wybierz kategorię z listy.")
    brutto = kwota(liczba(kwota_brutto))
    if brutto <= 0:
        raise ValueError("Kwota musi być większa od zera.")
    wartosc_netto = kwota(liczba(kwota_netto)) if kwota_netto not in (None, "") else kwota(netto(brutto, stawka_vat))
    with transakcja(conn):
        kursor = conn.execute(
            "INSERT INTO koszty (data, kategoria, opis, kwota, kwota_netto, zrodlo, utworzono) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (dzien, kategoria, (opis or "").strip(), brutto, wartosc_netto, zrodlo, teraz_tekst()),
        )
        zapisz_historie(conn, kto, "koszt", kursor.lastrowid, "Dodano koszt",
                        {"kategoria": kategoria, "kwota": brutto, "opis": opis})
        return kursor.lastrowid


def usun_koszt(conn, koszt_id: int, kto: str) -> None:
    k = wiersz(conn, "SELECT * FROM koszty WHERE id = ?", (int(koszt_id),))
    if not k:
        raise ValueError("Nie znaleziono kosztu.")
    with transakcja(conn):
        conn.execute("DELETE FROM koszty WHERE id = ?", (k["id"],))
        zapisz_historie(conn, kto, "koszt", k["id"], "Usunięto koszt", k)


def koszty_zakresu(conn, od: str, do: str) -> list[dict]:
    return wiersze(conn, "SELECT * FROM koszty WHERE data BETWEEN ? AND ? ORDER BY data DESC, id DESC", (od, do))
