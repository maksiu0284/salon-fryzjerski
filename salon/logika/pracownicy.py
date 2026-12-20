from ..baza import transakcja, wartosc, wiersz, wiersze, zapisz_historie
from ..konfiguracja import KOLORY_FRYZJEREK, PRZYPISEK_WLASCICIELA, RODZAJE_USLUGI
from ..narzedzia import (
    czy_poprawny_pin, domyslny_rodzaj_uslugi, hash_sekretu, kwota, liczba, minuty, poprawna_godzina, teraz_tekst,
)


class BladDanych(ValueError):
    pass


def lista_pracownikow(conn, tylko_aktywni: bool = True) -> list[dict]:
    warunek = "WHERE aktywny = 1" if tylko_aktywni else ""
    return wiersze(conn, f"SELECT * FROM pracownicy {warunek} ORDER BY czy_wlasciciel DESC, kolejnosc, nazwa COLLATE NOCASE")


def pracownik(conn, pracownik_id) -> dict | None:
    return wiersz(conn, "SELECT * FROM pracownicy WHERE id = ?", (int(liczba(pracownik_id)),))


def wlascicielka(conn) -> dict | None:
    return wiersz(conn, "SELECT * FROM pracownicy WHERE czy_wlasciciel = 1 ORDER BY id LIMIT 1")


def _wolny_kolor(conn) -> str:
    uzyte = [r[0] for r in conn.execute("SELECT kolor FROM pracownicy WHERE aktywny = 1").fetchall()]
    for kolor in KOLORY_FRYZJEREK:
        if kolor not in uzyte:
            return kolor
    return KOLORY_FRYZJEREK[len(uzyte) % len(KOLORY_FRYZJEREK)]


def dodaj_pracownika(conn, nazwa: str, pin: str, kto: str, czy_wlasciciel: bool = False, podstawa=0.0,
                     prowizja_damskie=30.0, prowizja_meskie=30.0, prowizja_sprzedaz=10.0) -> int:
    nazwa = (nazwa or "").strip()
    if not nazwa:
        raise BladDanych("Podaj imię i nazwisko pracownika.")
    if not czy_poprawny_pin(pin):
        raise BladDanych("PIN musi mieć dokładnie 6 cyfr.")
    if czy_wlasciciel and not nazwa.endswith(PRZYPISEK_WLASCICIELA):
        nazwa += PRZYPISEK_WLASCICIELA
    with transakcja(conn):
        if wartosc(conn, "SELECT 1 FROM pracownicy WHERE nazwa = ? COLLATE NOCASE", (nazwa,)):
            raise BladDanych("Pracownik o takiej nazwie już istnieje.")
        kolejnosc = int(wartosc(conn, "SELECT MAX(kolejnosc) FROM pracownicy", (), 0)) + 1
        kursor = conn.execute(
            "INSERT INTO pracownicy (nazwa, pin, czy_wlasciciel, kolor, podstawa, prowizja_damskie, prowizja_meskie, "
            "prowizja_sprzedaz, kolejnosc, utworzono) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (nazwa, hash_sekretu(pin), 1 if czy_wlasciciel else 0, _wolny_kolor(conn), kwota(liczba(podstawa)),
             liczba(prowizja_damskie), liczba(prowizja_meskie), liczba(prowizja_sprzedaz), kolejnosc, teraz_tekst()),
        )
        zapisz_historie(conn, kto, "pracownik", kursor.lastrowid, "Dodano pracownika", {"nazwa": nazwa})
        from .wynagrodzenia import zapisz_stawki
        zapisz_stawki(conn,kursor.lastrowid,"0001-01",podstawa,prowizja_damskie,prowizja_meskie,prowizja_sprzedaz,kto)
        return kursor.lastrowid


def zmien_stawki(conn, pracownik_id: int, podstawa, prowizja_damskie, prowizja_meskie, prowizja_sprzedaz,
                 kto: str) -> None:
    for wartosc_pct in (prowizja_damskie, prowizja_meskie, prowizja_sprzedaz):
        if not 0 <= liczba(wartosc_pct) <= 100:
            raise BladDanych("Prowizja musi mieścić się w przedziale 0–100%.")
    if liczba(podstawa) < 0:
        raise BladDanych("Podstawa nie może być ujemna.")
    with transakcja(conn):
        from .wynagrodzenia import zapisz_stawki, nastepny_miesiac
        zapisz_stawki(conn, int(pracownik_id), nastepny_miesiac(), podstawa, prowizja_damskie,
                       prowizja_meskie, prowizja_sprzedaz, kto)
        conn.execute(
            "UPDATE pracownicy SET podstawa = ?, prowizja_damskie = ?, prowizja_meskie = ?, prowizja_sprzedaz = ? "
            "WHERE id = ?",
            (kwota(liczba(podstawa)), liczba(prowizja_damskie), liczba(prowizja_meskie), liczba(prowizja_sprzedaz),
             int(pracownik_id)),
        )
        zapisz_historie(conn, kto, "pracownik", int(pracownik_id), "Zmiana stawek",
                        {"podstawa": podstawa, "damskie": prowizja_damskie, "meskie": prowizja_meskie,
                         "sprzedaz": prowizja_sprzedaz})


def zmien_pin(conn, pracownik_id: int, pin: str, kto: str) -> None:
    if not czy_poprawny_pin(pin):
        raise BladDanych("PIN musi mieć dokładnie 6 cyfr.")
    with transakcja(conn):
        conn.execute("UPDATE pracownicy SET pin = ? WHERE id = ?", (hash_sekretu(pin), int(pracownik_id)))
        zapisz_historie(conn, kto, "pracownik", int(pracownik_id), "Zmiana PIN", {})


def zmien_nazwe(conn, pracownik_id: int, nowa: str, kto: str) -> str:
    p = pracownik(conn, pracownik_id)
    if not p:
        raise BladDanych("Nie znaleziono pracownika.")
    nowa = (nowa or "").strip()
    if p["czy_wlasciciel"]:
        nowa = nowa.replace(PRZYPISEK_WLASCICIELA, "").strip() + PRZYPISEK_WLASCICIELA
    if not nowa.replace(PRZYPISEK_WLASCICIELA, "").strip():
        raise BladDanych("Podaj nową nazwę.")
    with transakcja(conn):
        if wartosc(conn, "SELECT 1 FROM pracownicy WHERE nazwa = ? COLLATE NOCASE AND id != ?", (nowa, p["id"])):
            raise BladDanych("Pracownik o takiej nazwie już istnieje.")
        conn.execute("UPDATE pracownicy SET nazwa = ? WHERE id = ?", (nowa, p["id"]))
        zapisz_historie(conn, kto, "pracownik", p["id"], "Zmiana nazwy", {"przed": p["nazwa"], "po": nowa})
    return nowa


def usun_pracownika(conn, pracownik_id: int, kto: str) -> str:
    p = pracownik(conn, pracownik_id)
    if not p:
        raise BladDanych("Nie znaleziono pracownika.")
    if p["czy_wlasciciel"]:
        raise BladDanych("Konta właścicielki nie można usunąć.")
    with transakcja(conn):
        ma_dane = any(
            wartosc(conn, f"SELECT 1 FROM {t} WHERE pracownik_id = ? LIMIT 1", (p["id"],))
            for t in ("wizyty", "rezerwacje", "skladniki_wynagrodzen")
        )
        if ma_dane:
            conn.execute("UPDATE pracownicy SET aktywny = 0, pin = NULL, nieaktywny_od=? WHERE id = ?", (teraz_tekst()[:10],p["id"]))
            conn.execute("DELETE FROM grafik WHERE pracownik_id = ? AND data >= date('now')", (p["id"],))
            komunikat = "Pracownik ma historię wizyt – konto zostało wyłączone, historia zostaje w raportach."
        else:
            conn.execute("DELETE FROM grafik WHERE pracownik_id = ?", (p["id"],))
            conn.execute("DELETE FROM stawki_historia WHERE pracownik_id=?", (p["id"],))
            conn.execute("DELETE FROM podstawy_korekty WHERE pracownik_id=?", (p["id"],))
            conn.execute("DELETE FROM pracownicy WHERE id = ?", (p["id"],))
            komunikat = "Pracownik usunięty."
        zapisz_historie(conn, kto, "pracownik", p["id"], "Usunięto pracownika", {"nazwa": p["nazwa"]})
    return komunikat


def lista_uslug(conn, tylko_aktywne: bool = True) -> list[dict]:
    warunek = "WHERE aktywna = 1" if tylko_aktywne else ""
    return wiersze(conn, f"SELECT * FROM uslugi {warunek} ORDER BY kategoria COLLATE NOCASE, kolejnosc, nazwa COLLATE NOCASE")


def uslugi_wg_kategorii(conn) -> list[tuple[str, list[dict]]]:
    grupy = {}
    for u in lista_uslug(conn):
        grupy.setdefault(u["kategoria"] or "Inne", []).append(u)
    return list(grupy.items())


def najczestsze_uslugi(conn, pracownik_id=None, limit: int = 6) -> list[dict]:
    sql = (
        "SELECT u.*, COUNT(*) AS ile FROM wizyty_uslugi wu JOIN wizyty w ON w.id = wu.wizyta_id "
        "JOIN uslugi u ON u.id = wu.usluga_id WHERE u.aktywna = 1 AND w.data >= date('now', '-90 days')"
    )
    parametry = []
    if pracownik_id:
        sql += " AND w.pracownik_id = ?"
        parametry.append(int(pracownik_id))
    wynik = wiersze(conn, sql + " GROUP BY u.id ORDER BY ile DESC, u.nazwa LIMIT ?", (*parametry, limit))
    if len(wynik) < limit:
        znane = {u["id"] for u in wynik}
        wynik += [u for u in lista_uslug(conn) if u["id"] not in znane][: limit - len(wynik)]
    return wynik


def zapisz_usluge(conn, dane: dict, kto: str, usluga_id: int | None = None) -> int:
    nazwa = (dane.get("nazwa") or "").strip()
    if not nazwa:
        raise BladDanych("Podaj nazwę usługi.")
    rodzaj = dane.get("rodzaj") if dane.get("rodzaj") in RODZAJE_USLUGI else domyslny_rodzaj_uslugi(nazwa)
    kategoria = (dane.get("kategoria") or "").strip() or "Inne"
    cena = kwota(max(0.0, liczba(dane.get("cena"))))
    czas = int(liczba(dane.get("czas_min"), 30)) or 30
    with transakcja(conn):
        if wartosc(conn, "SELECT 1 FROM uslugi WHERE nazwa = ? COLLATE NOCASE AND id != ?", (nazwa, usluga_id or 0)):
            raise BladDanych("Usługa o takiej nazwie już istnieje.")
        if usluga_id:
            conn.execute(
                "UPDATE uslugi SET nazwa = ?, kategoria = ?, rodzaj = ?, cena = ?, czas_min = ?, aktywna = 1 WHERE id = ?",
                (nazwa, kategoria, rodzaj, cena, czas, int(usluga_id)),
            )
            zapisz_historie(conn, kto, "usluga", int(usluga_id), "Zmiana usługi", {"nazwa": nazwa, "cena": cena})
            return int(usluga_id)
        kursor = conn.execute(
            "INSERT INTO uslugi (nazwa, kategoria, rodzaj, cena, czas_min) VALUES (?, ?, ?, ?, ?)",
            (nazwa, kategoria, rodzaj, cena, czas),
        )
        zapisz_historie(conn, kto, "usluga", kursor.lastrowid, "Dodano usługę", {"nazwa": nazwa})
        return kursor.lastrowid


def usun_usluge(conn, usluga_id: int, kto: str) -> None:
    with transakcja(conn):
        uzywana = wartosc(conn, "SELECT 1 FROM wizyty_uslugi WHERE usluga_id = ? UNION "
                                "SELECT 1 FROM rezerwacje_uslugi WHERE usluga_id = ? LIMIT 1",
                          (int(usluga_id), int(usluga_id)))
        if uzywana:
            conn.execute("UPDATE uslugi SET aktywna = 0 WHERE id = ?", (int(usluga_id),))
        else:
            conn.execute("DELETE FROM uslugi WHERE id = ?", (int(usluga_id),))
        zapisz_historie(conn, kto, "usluga", int(usluga_id), "Usunięto usługę", {})


def grafik_dnia(conn, data: str) -> dict:
    return {g["pracownik_id"]: g for g in wiersze(conn, "SELECT * FROM grafik WHERE data = ?", (data,))}


def grafik_zakresu(conn, od: str, do: str) -> list[dict]:
    return wiersze(
        conn,
        "SELECT g.*, p.nazwa AS pracownik FROM grafik g JOIN pracownicy p ON p.id = g.pracownik_id "
        "WHERE g.data BETWEEN ? AND ? ORDER BY g.data, p.kolejnosc",
        (od, do),
    )


def zapisz_grafik(conn, daty: list[str], pracownik_id: int, od: str, do: str, wolne: bool, opis: str,
                  kto: str) -> int:
    if not daty:
        raise BladDanych("Wybierz co najmniej jeden dzień.")
    if not wolne:
        od, do = poprawna_godzina(od), poprawna_godzina(do)
        if not od or not do or minuty(do) <= minuty(od):
            raise BladDanych("Godzina zakończenia musi być późniejsza niż rozpoczęcia.")
    with transakcja(conn):
        for data in daty:
            conn.execute(
                "INSERT INTO grafik (data, pracownik_id, od, do, wolne, opis) VALUES (?, ?, ?, ?, ?, ?) "
                "ON CONFLICT(data, pracownik_id) DO UPDATE SET od = excluded.od, do = excluded.do, "
                "wolne = excluded.wolne, opis = excluded.opis",
                (data, int(pracownik_id), "" if wolne else od, "" if wolne else do, 1 if wolne else 0,
                 (opis or "").strip()),
            )
        zapisz_historie(conn, kto, "grafik", int(pracownik_id), "Zapisano grafik",
                        {"dni": len(daty), "wolne": wolne, "od": od, "do": do})
    return len(daty)


def usun_grafik(conn, data: str, pracownik_id: int, kto: str) -> None:
    with transakcja(conn):
        conn.execute("DELETE FROM grafik WHERE data = ? AND pracownik_id = ?", (data, int(pracownik_id)))
        zapisz_historie(conn, kto, "grafik", int(pracownik_id), "Usunięto wpis grafiku", {"data": data})
