from ..baza import ustawienie
from ..narzedzia import liczba


def platnik_vat(conn, miesiac: str | None = None) -> bool:
    if ustawienie(conn, "platnik_vat", "0") != "1":
        return False
    od = ustawienie(conn, "platnik_vat_od_miesiaca", "")
    return not od or not miesiac or miesiac >= od


def stawka_uslug(conn) -> float:
    return liczba(ustawienie(conn, "stawka_vat_uslug", "23"), 23.0)


def stawka_produktow(conn) -> float:
    return liczba(ustawienie(conn, "stawka_vat_produktow", "23"), 23.0)


def netto(brutto: float, stawka: float) -> float:
    return liczba(brutto) / (1 + liczba(stawka) / 100)
