from ..baza import transakcja, ustawienia, wiersz, wiersze, zapisz_historie
from ..konfiguracja import STATUS_NIEOBECNY, STATUS_ODWOLANA, STATUS_ROZLICZONA, STATUS_ZAPLANOWANA
from ..narzedzia import (
    czy_poprawny_telefon, data_iso, godzina_z_minut, liczba, minuty, normalizuj_telefon, poprawna_godzina, teraz_tekst,
    dzisiaj, teraz,
)
from .klienci import zapisz_klienta

STATUSY_POZA_KALENDARZEM = (STATUS_NIEOBECNY, STATUS_ODWOLANA)
POWOD_ODWOLAL = "odwolal"
POWOD_POMYLKA = "pomylka"


class BladRezerwacji(ValueError):
    pass


def uslugi_z_cennika(conn, identyfikatory) -> list[dict]:
    wynik = []
    for nr, uid in enumerate(identyfikatory or []):
        u = wiersz(conn, "SELECT id, nazwa, czas_min, cena, rodzaj FROM uslugi WHERE id = ?", (int(uid),))
        if u:
            u["kolejnosc"] = nr
            wynik.append(u)
    return wynik


def kolizje(conn, pracownik_id, data, godzina, czas_min, pomin_id=None) -> list[str]:
    poczatek = minuty(godzina)
    if poczatek is None or not pracownik_id:
        return []
    koniec = poczatek + int(liczba(czas_min))
    wynik = []
    for r in wiersze(
        conn,
        "SELECT id, godzina, czas_min, imie, nazwisko, uslugi_opis FROM rezerwacje "
        "WHERE pracownik_id = ? AND data = ? AND status NOT IN (?, ?) ORDER BY godzina",
        (int(pracownik_id), data_iso(data), *STATUSY_POZA_KALENDARZEM),
    ):
        if pomin_id is not None and int(r["id"]) == int(pomin_id):
            continue
        p2 = minuty(r["godzina"])
        if p2 is None:
            continue
        k2 = p2 + int(liczba(r["czas_min"]))
        if poczatek < k2 and p2 < koniec:
            opis = f"{r['godzina']}–{godzina_z_minut(k2)} {r['imie']} {r['nazwisko']}".strip()
            if r["uslugi_opis"]:
                opis += f" ({r['uslugi_opis']})"
            wynik.append(opis)
    return wynik


def godziny_salonu(conn, data) -> dict:
    """Godziny otwarcia salonu w danym dniu: z grafiku pracujących osób, a bez grafiku z Ustawień."""
    from datetime import date
    from .rozliczenia import godzina_zamkniecia_salonu
    iso = data_iso(data)
    ust = ustawienia(conn)
    od_ust = poprawna_godzina(ust.get("godzina_otwarcia")) or "09:00"
    if not iso:
        return {"od": od_ust, "do": poprawna_godzina(ust.get("godzina_zamkniecia")) or "18:00", "wolne": False}
    zamkniecie = godzina_zamkniecia_salonu(conn, date.fromisoformat(iso))
    if zamkniecie is None:
        return {"od": None, "do": None, "wolne": True}
    pracujacy = [g for g in wiersze(conn, "SELECT g.* FROM grafik g JOIN pracownicy p ON p.id = g.pracownik_id "
                                          "WHERE g.data = ? AND p.aktywny = 1", (iso,))
                 if not g["wolne"] and g["do"]]
    starty = [minuty(g["od"]) for g in pracujacy if minuty(g["od"]) is not None]
    otwarcie = godzina_z_minut(min(starty)) if pracujacy and starty else od_ust
    return {"od": otwarcie, "do": zamkniecie, "wolne": False}


def poza_godzinami(conn, data, godzina, czas_min) -> str:
    """Ostrzeżenie R15: wizyta przed otwarciem, po zamknięciu albo w dniu wolnym dla wszystkich. Nie blokuje zapisu."""
    poczatek = minuty(godzina)
    if poczatek is None or not data_iso(data):
        return ""
    g = godziny_salonu(conn, data)
    if g["wolne"]:
        return "Wizyta wypada w dniu, gdy według grafiku wszyscy mają wolne. Możesz ją mimo to zapisać."
    koniec = poczatek + max(0, int(liczba(czas_min)))
    otwarcie, zamkniecie = minuty(g["od"]), minuty(g["do"])
    if (otwarcie is not None and poczatek < otwarcie) or (zamkniecie is not None and koniec > zamkniecie):
        return f"Wizyta wykracza poza godziny salonu ({g['od']}–{g['do']}). Możesz ją mimo to zapisać."
    return ""


def _sprawdz(conn, dane: dict) -> dict:
    data = data_iso(dane.get("data"))
    godzina = poprawna_godzina(dane.get("godzina"))
    imie = (dane.get("imie") or "").strip()
    nazwisko = (dane.get("nazwisko") or "").strip()
    telefon = (dane.get("telefon") or "").strip()
    bledy = []
    if not data:
        bledy.append("Podaj poprawną datę.")
    if not godzina:
        bledy.append("Podaj poprawną godzinę.")
    if not imie and not nazwisko:
        bledy.append("Wpisz imię klienta lub krótki opis, np. Pani z grzywką.")
    if telefon and not czy_poprawny_telefon(telefon):
        bledy.append("Numer telefonu wygląda na niepoprawny (potrzeba 9 cyfr).")
    pracownik = wiersz(conn, "SELECT id, nazwa FROM pracownicy WHERE id = ?", (int(liczba(dane.get("pracownik_id"))),))
    if not pracownik:
        bledy.append("Wybierz fryzjerkę.")
    uslugi = uslugi_z_cennika(conn, dane.get("uslugi") or [])
    czas = int(liczba(dane.get("czas_min"))) or sum(int(u["czas_min"]) for u in uslugi) or 60
    if czas < 5 or czas > 720:
        bledy.append("Czas wizyty musi mieścić się w przedziale 5–720 minut.")
    if bledy:
        raise BladRezerwacji(" ".join(bledy))
    return {
        "data": data,
        "godzina": godzina,
        "czas_min": czas,
        "pracownik_id": pracownik["id"],
        "imie": imie,
        "nazwisko": nazwisko,
        "telefon": normalizuj_telefon(telefon) if telefon else "",
        "notatki": (dane.get("notatki") or "").strip(),
        "uslugi": uslugi,
        "uslugi_opis": " + ".join(u["nazwa"] for u in uslugi),
    }


def _zapisz_uslugi(conn, rezerwacja_id: int, uslugi: list[dict]) -> None:
    conn.execute("DELETE FROM rezerwacje_uslugi WHERE rezerwacja_id = ?", (rezerwacja_id,))
    for u in uslugi:
        conn.execute(
            "INSERT INTO rezerwacje_uslugi (rezerwacja_id, usluga_id, nazwa, czas_min, cena, kolejnosc) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (rezerwacja_id, u["id"], u["nazwa"], u["czas_min"], u["cena"], u["kolejnosc"]),
        )


def dodaj(conn, dane: dict, uzytkownik: str) -> int:
    d = _sprawdz(conn, dane)
    with transakcja(conn):
        klient_id = zapisz_klienta(conn, d["telefon"], d["imie"], d["nazwisko"], uzytkownik) if d["telefon"] else None
        kursor = conn.execute(
            "INSERT INTO rezerwacje (data, godzina, czas_min, pracownik_id, klient_id, imie, nazwisko, telefon, "
            "uslugi_opis, notatki, status, utworzono, utworzyl) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (d["data"], d["godzina"], d["czas_min"], d["pracownik_id"], klient_id, d["imie"], d["nazwisko"],
             d["telefon"], d["uslugi_opis"], d["notatki"], STATUS_ZAPLANOWANA, teraz_tekst(), uzytkownik),
        )
        rid = kursor.lastrowid
        _zapisz_uslugi(conn, rid, d["uslugi"])
        zapisz_historie(conn, uzytkownik, "rezerwacja", rid, "Nowa rezerwacja",
                        {"data": d["data"], "godzina": d["godzina"], "uslugi": d["uslugi_opis"]})
    return rid


def pobierz(conn, rezerwacja_id) -> dict | None:
    r = wiersz(
        conn,
        "SELECT r.*, p.nazwa AS pracownik, p.kolor AS kolor FROM rezerwacje r "
        "JOIN pracownicy p ON p.id = r.pracownik_id WHERE r.id = ?",
        (int(rezerwacja_id),),
    )
    if r:
        r["uslugi"] = wiersze(
            conn, "SELECT * FROM rezerwacje_uslugi WHERE rezerwacja_id = ? ORDER BY kolejnosc", (r["id"],)
        )
    return r


def aktualizuj(conn, rezerwacja_id: int, dane: dict, uzytkownik: str) -> dict:
    stara = pobierz(conn, rezerwacja_id)
    if not stara:
        raise BladRezerwacji("Nie znaleziono rezerwacji – mogła zostać usunięta.")
    if stara["status"] == STATUS_ROZLICZONA:
        raise BladRezerwacji("Rezerwacja jest już rozliczona – popraw rozliczenie wizyty.")
    d = _sprawdz(conn, dane)
    zmiana_terminu = d["data"] != stara["data"] or d["godzina"] != stara["godzina"]
    with transakcja(conn):
        klient_id = zapisz_klienta(conn, d["telefon"], d["imie"], d["nazwisko"], uzytkownik) if d["telefon"] else None
        conn.execute(
            "UPDATE rezerwacje SET data = ?, godzina = ?, czas_min = ?, pracownik_id = ?, klient_id = ?, imie = ?, "
            "nazwisko = ?, telefon = ?, uslugi_opis = ?, notatki = ?, zmieniono = ?, "
            "sms_wyslany = CASE WHEN ? THEN NULL ELSE sms_wyslany END WHERE id = ?",
            (d["data"], d["godzina"], d["czas_min"], d["pracownik_id"], klient_id, d["imie"], d["nazwisko"],
             d["telefon"], d["uslugi_opis"], d["notatki"], teraz_tekst(), 1 if zmiana_terminu else 0, rezerwacja_id),
        )
        _zapisz_uslugi(conn, rezerwacja_id, d["uslugi"])
        przed = {k: stara[k] for k in ("data", "godzina", "czas_min", "pracownik_id", "imie", "nazwisko", "telefon",
                                         "uslugi_opis", "notatki")}
        po = {k: d[k] for k in przed}
        zapisz_historie(conn, uzytkownik, "rezerwacja", rezerwacja_id, "Zmiana rezerwacji",
                        {"przed": przed, "po": {k: v for k, v in po.items() if przed[k] != v}})
    return {"zmiana_terminu": zmiana_terminu, "zmiana_fryzjerki": d["pracownik_id"] != stara["pracownik_id"]}


def zmien_status(conn, rezerwacja_id: int, status: str, uzytkownik: str) -> None:
    r = pobierz(conn, rezerwacja_id)
    if not r:
        raise BladRezerwacji("Nie znaleziono rezerwacji.")
    if r["status"] == STATUS_ROZLICZONA:
        raise BladRezerwacji("Rozliczonej rezerwacji nie można oznaczyć w ten sposób.")
    with transakcja(conn):
        conn.execute("UPDATE rezerwacje SET status = ?, zmieniono = ? WHERE id = ?", (status, teraz_tekst(), r["id"]))
        zapisz_historie(conn, uzytkownik, "rezerwacja", r["id"], f"Status: {status}", {"poprzedni": r["status"]})


def usun(conn, rezerwacja_id: int, powod: str, uzytkownik: str) -> str:
    r = pobierz(conn, rezerwacja_id)
    if not r:
        raise BladRezerwacji("Nie znaleziono rezerwacji.")
    if r["status"] == STATUS_ROZLICZONA:
        raise BladRezerwacji("Rezerwacja jest rozliczona – najpierw usuń rozliczenie wizyty.")
    opis = {"data": r["data"], "godzina": r["godzina"], "pracownik": r["pracownik"], "uslugi": r["uslugi_opis"]}
    with transakcja(conn):
        if powod == POWOD_ODWOLAL:
            conn.execute(
                "UPDATE rezerwacje SET status = ?, powod = 'Klient odwołał', zmieniono = ? WHERE id = ?",
                (STATUS_ODWOLANA, teraz_tekst(), r["id"]),
            )
            zapisz_historie(conn, uzytkownik, "rezerwacja", r["id"], "Klient odwołał wizytę", opis)
            return "Rezerwacja odwołana – zostaje w historii klienta."
        conn.execute("DELETE FROM rezerwacje WHERE id = ?", (r["id"],))
        zapisz_historie(conn, uzytkownik, "rezerwacja", r["id"], "Usunięto rezerwację (pomyłka przy zapisie)", opis)
    return "Rezerwacja usunięta."


def oznacz_sms(conn, rezerwacja_id: int, uzytkownik: str) -> None:
    with transakcja(conn):
        conn.execute("UPDATE rezerwacje SET sms_wyslany = ? WHERE id = ?", (teraz_tekst(), int(rezerwacja_id)))
        zapisz_historie(conn, uzytkownik, "rezerwacja", int(rezerwacja_id), "Wysłano SMS z przypomnieniem", {})


def rezerwacje_zakresu(conn, od: str, do: str, pracownik_id=None, z_odwolanymi: bool = False) -> list[dict]:
    sql = (
        "SELECT r.*, p.nazwa AS pracownik, p.kolor AS kolor FROM rezerwacje r JOIN pracownicy p ON p.id = r.pracownik_id "
        "WHERE r.data BETWEEN ? AND ?"
    )
    parametry = [od, do]
    if not z_odwolanymi:
        sql += " AND r.status != ?"
        parametry.append(STATUS_ODWOLANA)
    if pracownik_id:
        sql += " AND r.pracownik_id = ?"
        parametry.append(int(pracownik_id))
    return wiersze(conn, sql + " ORDER BY r.data, r.godzina, p.kolejnosc", tuple(parametry))


def oznacz_kolizje(rezerwacje: list[dict]) -> None:
    for r in rezerwacje:
        r["kolizja"] = False
    aktywne = [r for r in rezerwacje if r["status"] not in STATUSY_POZA_KALENDARZEM]
    for i, a in enumerate(aktywne):
        pa = minuty(a["godzina"]) or 0
        ka = pa + int(a["czas_min"] or 0)
        for b in aktywne[i + 1:]:
            if a["pracownik_id"] != b["pracownik_id"] or a["data"] != b["data"]:
                continue
            pb = minuty(b["godzina"]) or 0
            kb = pb + int(b["czas_min"] or 0)
            if pa < kb and pb < ka:
                a["kolizja"] = b["kolizja"] = True


def wolne_okna(rezerwacje: list[dict], od: str, do: str, minimum: int = 30) -> list[tuple[str, str]]:
    start, koniec = minuty(od), minuty(do)
    if start is None or koniec is None or koniec <= start:
        return []
    zajete = sorted(
        (minuty(r["godzina"]) or 0, (minuty(r["godzina"]) or 0) + int(r["czas_min"] or 0))
        for r in rezerwacje if r["status"] not in STATUSY_POZA_KALENDARZEM
    )
    wynik, kursor = [], start
    for p, k in zajete:
        if p - kursor >= minimum:
            wynik.append((godzina_z_minut(kursor), godzina_z_minut(min(p, koniec))))
        kursor = max(kursor, k)
    if koniec - kursor >= minimum:
        wynik.append((godzina_z_minut(kursor), godzina_z_minut(koniec)))
    return [(a, b) for a, b in wynik if minuty(a) < minuty(b)]


def godziny_pracy(conn, pracownik_id, data: str) -> tuple[str, str, bool]:
    ust = ustawienia(conn)
    od, do = ust.get("godzina_otwarcia", "09:00"), ust.get("godzina_zamkniecia", "18:00")
    g = wiersz(conn, "SELECT * FROM grafik WHERE data = ? AND pracownik_id = ?", (data_iso(data), int(liczba(pracownik_id))))
    if g and g["wolne"]:
        return od, do, True
    if g and g["od"] and g["do"]:
        return g["od"], g["do"], False
    return od, do, False


def wolne_godziny(conn, pracownik_id, data, czas_min, pomin_id=None, limit: int = 8) -> dict:
    data = data_iso(data)
    if not data or not pracownik_id:
        return {"od": "09:00", "do": "18:00", "wolne": [], "dzien_wolny": False}
    od, do, wolny = godziny_pracy(conn, pracownik_id, data)
    czas = max(5, int(liczba(czas_min)) or 60)
    zajete = []
    for r in wiersze(conn, "SELECT id, godzina, czas_min FROM rezerwacje WHERE pracownik_id = ? AND data = ? "
                           "AND status NOT IN (?, ?)", (int(liczba(pracownik_id)), data, *STATUSY_POZA_KALENDARZEM)):
        if pomin_id and int(r["id"]) == int(liczba(pomin_id)):
            continue
        p = minuty(r["godzina"])
        if p is not None:
            zajete.append((p, p + int(liczba(r["czas_min"]))))
    start, koniec = minuty(od) or 0, minuty(do) or 24 * 60
    if data == dzisiaj().isoformat():
        teraz_min = minuty(teraz().strftime("%H:%M")) or 0
        start = max(start, (teraz_min + 4) // 5 * 5)
    wolne, ostatnia, poprzednia_wolna = [], None, False
    t = (start + 4) // 5 * 5
    while t + czas <= koniec and len(wolne) < limit:
        wolna = all(not (t < k and p < t + czas) for p, k in zajete)
        if wolna and (not poprzednia_wolna or ostatnia is None or t - ostatnia >= 30):
            wolne.append(godzina_z_minut(t))
            ostatnia = t
        poprzednia_wolna = wolna
        t += 5
    return {"od": od, "do": do, "wolne": wolne, "dzien_wolny": wolny}


def kropki_dni(conn, od: str, do: str, tylko_pracownik=None) -> dict:
    warunek, parametry = "", []
    if tylko_pracownik:
        warunek, parametry = " AND x.pracownik_id = ?", [int(tylko_pracownik)]
    sql = (
        "SELECT x.data, x.pracownik_id, COUNT(*) AS liczba, p.kolor, p.nazwa, p.czy_wlasciciel, p.kolejnosc FROM ("
        "SELECT data, pracownik_id FROM rezerwacje WHERE data BETWEEN ? AND ? AND status NOT IN (?, ?) "
        "UNION ALL SELECT data, pracownik_id FROM wizyty WHERE data BETWEEN ? AND ? AND rezerwacja_id IS NULL"
        ") x JOIN pracownicy p ON p.id = x.pracownik_id WHERE 1 = 1" + warunek +
        " GROUP BY x.data, x.pracownik_id ORDER BY x.data, p.czy_wlasciciel DESC, p.kolejnosc, p.nazwa"
    )
    wynik: dict[str, list] = {}
    for w in wiersze(conn, sql, (od, do, *STATUSY_POZA_KALENDARZEM, od, do, *parametry)):
        wynik.setdefault(w["data"], []).append({"kolor": w["kolor"], "liczba": w["liczba"],
                                                "nazwa": str(w["nazwa"] or "").split(" (")[0]})
    return wynik
