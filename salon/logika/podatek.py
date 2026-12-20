from ..baza import ustawienie
from ..narzedzia import liczba


def platnik_vat(conn, miesiac: str | None = None) -> bool:
    # Dawne pola pozostają wyłącznie dla odtworzenia historii. Nowe rozliczenia: brutto.
    return False


def stawka_uslug(conn) -> float:
    return liczba(ustawienie(conn, "stawka_vat_uslug", "23"), 23.0)


def stawka_produktow(conn) -> float:
    return liczba(ustawienie(conn, "stawka_vat_produktow", "23"), 23.0)


def netto(brutto: float, stawka: float) -> float:
    return liczba(brutto) / (1 + liczba(stawka) / 100)
