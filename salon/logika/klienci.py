import re

from ..baza import transakcja, wiersz, wiersze, zapisz_historie
from ..konfiguracja import STATUS_NIEOBECNY
from ..narzedzia import bez_ogonkow, czy_poprawny_telefon, normalizuj_telefon, teraz_tekst

ZGODY = {
    "sms_przypomnienia": (
        "zgoda_sms_przypomnienia",
        "Przypomnienia SMS",
        "Zgadzam się na otrzymywanie SMS z przypomnieniem i potwierdzeniem umówionej wizyty.",
    ),
    "sms_marketing": (
        "zgoda_sms_marketing",
        "SMS z ofertami",
        "Zgadzam się na otrzymywanie SMS z informacjami handlowymi salonu (promocje, rabaty, nowe usługi) "
        "zgodnie z art. 398 Prawa komunikacji elektronicznej.",
    ),
    "zdjecia": (
        "zgoda_zdjecia",
        "Zdjęcia przed i po",
        "Zgadzam się na wykonanie i przechowywanie zdjęć fryzury przed i po usłudze w celu dokumentowania usługi.",
    ),
    "dane_zdrowotne": (
        "zgoda_dane_zdrowotne",
        "Informacje o zdrowiu",
        "Wyrażam wyraźną zgodę na zapisanie informacji o alergiach i stanie skóry głowy w celu bezpiecznego "
        "wykonania usługi (art. 9 ust. 2 lit. a RODO).",
    ),
}
SPOSOBY_ZGODY = ["Ustnie w salonie", "Telefonicznie", "Podpis na papierze"]


def opis_zgody(wartosc) -> str:
    if wartosc is None:
        return "brak informacji"
    return "tak" if int(wartosc) else "nie"


def znajdz_po_telefonie(conn, telefon) -> dict | None:
    if not telefon:
        return None
    return wiersz(conn, "SELECT * FROM klienci WHERE telefon = ?", (normalizuj_telefon(telefon),))


def klient(conn, klient_id) -> dict | None:
    if not klient_id:
        return None
    return wiersz(conn, "SELECT * FROM klienci WHERE id = ?", (int(klient_id),))


def zapisz_klienta(conn, telefon, imie: str, nazwisko: str, uzytkownik: str = "") -> int | None:
    if not telefon or not czy_poprawny_telefon(telefon):
        return None
    numer = normalizuj_telefon(telefon)
    imie, nazwisko = (imie or "").strip(), (nazwisko or "").strip()
    with transakcja(conn):
        istnieje = znajdz_po_telefonie(conn, numer)
        if istnieje:
            zmiany = {}
            if imie and imie != istnieje["imie"] and not istnieje["imie"]:
                zmiany["imie"] = imie
            if nazwisko and nazwisko != istnieje["nazwisko"] and not istnieje["nazwisko"]:
                zmiany["nazwisko"] = nazwisko
            if zmiany:
                conn.execute(
                    "UPDATE klienci SET " + ", ".join(f"{k} = ?" for k in zmiany) + " WHERE id = ?",
                    (*zmiany.values(), istnieje["id"]),
                )
            return istnieje["id"]
        kursor = conn.execute(
            "INSERT INTO klienci (telefon, imie, nazwisko, utworzono) VALUES (?, ?, ?, ?)",
            (numer, imie, nazwisko, teraz_tekst()),
        )
        zapisz_historie(conn, uzytkownik, "klient", kursor.lastrowid, "Dodano klienta", {})
        return kursor.lastrowid


def ustaw_zgode(conn, klient_id: int, rodzaj: str, wartosc, kto: str, sposob: str = "Ustnie w salonie") -> None:
    if rodzaj not in ZGODY:
        raise ValueError("Nieznany rodzaj zgody.")
    kolumna, nazwa, tresc = ZGODY[rodzaj]
    wartosc = None if wartosc is None else (1 if wartosc else 0)
    with transakcja(conn):
        conn.execute(
            f"UPDATE klienci SET {kolumna} = ?, zgody_zmieniono = ? WHERE id = ?",
            (wartosc, teraz_tekst(), int(klient_id)),
        )
        if rodzaj == "dane_zdrowotne" and wartosc != 1:
            conn.execute("UPDATE klienci SET dane_zdrowotne = '' WHERE id = ?", (int(klient_id),))
        conn.execute(
            "INSERT INTO zgody_historia (klient_id, rodzaj, wartosc, czas, kto, sposob, tresc) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (int(klient_id), rodzaj, wartosc, teraz_tekst(), kto, sposob, tresc),
        )
        zapisz_historie(
            conn, kto, "klient", int(klient_id),
            "Wyrażono zgodę" if wartosc else "Wycofano zgodę", {"zgoda": nazwa, "sposob": sposob},
        )


def mapa_nieobecnosci(conn) -> dict:
    return {
        w["telefon"]: w["ile"]
        for w in wiersze(
            conn,
            "SELECT telefon, COUNT(*) AS ile FROM rezerwacje WHERE status = ? AND telefon != '' GROUP BY telefon",
            (STATUS_NIEOBECNY,),
        )
    }


def nieobecnosci_klienta(conn, telefon) -> int:
    if not telefon:
        return 0
    w = wiersz(
        conn, "SELECT COUNT(*) AS ile FROM rezerwacje WHERE status = ? AND telefon = ?",
        (STATUS_NIEOBECNY, normalizuj_telefon(telefon)),
    )
    return int(w["ile"]) if w else 0


def ostatnia_wizyta(conn, telefon, pomin_id=None) -> dict | None:
    if not telefon:
        return None
    w = wiersz(
        conn,
        "SELECT w.*, p.nazwa AS pracownik FROM wizyty w JOIN pracownicy p ON p.id = w.pracownik_id "
        "WHERE w.telefon = ? AND w.anonimowy = 0 AND w.id != ? ORDER BY w.data DESC, w.godzina DESC LIMIT 1",
        (normalizuj_telefon(telefon), int(pomin_id or 0)),
    )
    if w:
        w["uslugi"] = wiersze(conn, "SELECT nazwa FROM wizyty_uslugi WHERE wizyta_id = ? ORDER BY kolejnosc", (w["id"],))
        w["materialy"] = wiersze(conn, "SELECT nazwa, ilosc FROM wizyty_materialy WHERE wizyta_id = ?", (w["id"],))
    return w


def ostatnie_zdjecia(conn, telefon) -> dict | None:
    if not telefon:
        return None
    return wiersz(
        conn,
        "SELECT id, data, foto_przed, foto_po FROM wizyty WHERE telefon = ? AND anonimowy = 0 "
        "AND (foto_przed IS NOT NULL OR foto_po IS NOT NULL) ORDER BY data DESC, godzina DESC LIMIT 1",
        (normalizuj_telefon(telefon),),
    )


def szukaj_klientow(conn, fraza: str, limit: int = 20) -> list[dict]:
    fraza = (fraza or "").strip()
    if not fraza:
        return []
    cyfry = re.sub(r"\D", "", fraza)
    slowa = [bez_ogonkow(s) for s in fraza.split() if not re.fullmatch(r"[\d +\-]+", s)]
    warunki, parametry = [], []
    for s in slowa:
        warunki.append("(bez_ogonkow(imie) LIKE ? OR bez_ogonkow(nazwisko) LIKE ?)")
        parametry += [f"%{s}%", f"%{s}%"]
    if cyfry and len(cyfry) >= 3:
        warunki.append("telefon LIKE ?")
        parametry.append(f"%{cyfry}%")
    if not warunki:
        return []
    return wiersze(
        conn,
        "SELECT * FROM klienci WHERE anonimizowano IS NULL AND " + " AND ".join(warunki)
        + " ORDER BY nazwisko COLLATE NOCASE, imie COLLATE NOCASE LIMIT ?",
        (*parametry, limit),
    )


def lista_klientow(conn, fraza: str = "") -> list[dict]:
    sql = (
        "SELECT k.*, "
        "(SELECT COUNT(*) FROM wizyty w WHERE w.telefon = k.telefon AND w.anonimowy = 0) AS wizyty, "
        "(SELECT MAX(data) FROM wizyty w WHERE w.telefon = k.telefon AND w.anonimowy = 0) AS ostatnia, "
        "(SELECT COUNT(*) FROM rezerwacje r WHERE r.telefon = k.telefon AND r.status = ?) AS nieobecnosci "
        "FROM klienci k WHERE k.anonimizowano IS NULL"
    )
    klienci = wiersze(conn, sql + " ORDER BY k.nazwisko COLLATE NOCASE, k.imie COLLATE NOCASE", (STATUS_NIEOBECNY,))
    fraza = bez_ogonkow((fraza or "").strip())
    if fraza:
        cyfry = re.sub(r"\D", "", fraza)
        klienci = [
            k for k in klienci
            if fraza in bez_ogonkow(f"{k['imie']} {k['nazwisko']}") or fraza in bez_ogonkow(f"{k['nazwisko']} {k['imie']}")
            or (cyfry and cyfry in (k["telefon"] or ""))
        ]
    return klienci


def ustaw_notatke(conn, klient_id: int, notatka: str) -> None:
    with transakcja(conn):
        conn.execute("UPDATE klienci SET notatka = ? WHERE id = ?", (notatka.strip(), klient_id))


def zmien_dane_klienta(conn, klient_id: int, imie: str, nazwisko: str, telefon: str, notatka: str,
                       uzytkownik: str) -> None:
    stary = klient(conn, klient_id)
    if not stary:
        raise ValueError("Nie znaleziono klienta.")
    if not imie.strip() or not czy_poprawny_telefon(telefon):
        raise ValueError("Podaj imię i poprawny numer telefonu.")
    nowy = normalizuj_telefon(telefon)
    with transakcja(conn):
        inny = znajdz_po_telefonie(conn, nowy)
        if inny and inny["id"] != stary["id"]:
            raise ValueError("Ten numer telefonu ma już inny klient.")
        conn.execute(
            "UPDATE klienci SET telefon = ?, imie = ?, nazwisko = ?, notatka = ? WHERE id = ?",
            (nowy, imie.strip(), nazwisko.strip(), notatka.strip(), stary["id"]),
        )
        for tabela in ("wizyty", "rezerwacje"):
            conn.execute(
                f"UPDATE {tabela} SET telefon = ?, imie = ?, nazwisko = ?, klient_id = ? "
                f"WHERE (telefon = ? AND telefon != '') OR klient_id = ?",
                (nowy, imie.strip(), nazwisko.strip(), stary["id"], stary["telefon"] or "-", stary["id"]),
            )
        zapisz_historie(conn, uzytkownik, "klient", stary["id"], "Zmiana danych klienta", {})


def zapisz_dane_zdrowotne(conn, klient_id: int, tekst: str, kto: str) -> None:
    k = klient(conn, klient_id)
    if not k:
        raise ValueError("Nie znaleziono klienta.")
    tekst = (tekst or "").strip()
    if tekst and k["zgoda_dane_zdrowotne"] != 1:
        raise ValueError("Informacje o zdrowiu można zapisać tylko po wyraźnej zgodzie klienta.")
    with transakcja(conn):
        conn.execute("UPDATE klienci SET dane_zdrowotne = ? WHERE id = ?", (tekst, k["id"]))
        zapisz_historie(conn, kto, "klient", k["id"], "Zmiana informacji o zdrowiu", {})
