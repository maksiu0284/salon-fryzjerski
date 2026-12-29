from datetime import datetime, timedelta

from ..baza import transakcja, ustawienie, wartosc, wiersz, zapisz_historie, zapisz_ustawienie
from ..konfiguracja import (
    LIMIT_PROB_LOGOWANIA, LIMIT_PROB_PROFILU, LIMIT_PROB_Z_ADRESU, OKNO_BLOKADY_MIN, PROFIL_ADMINA, PROFIL_ODZYSKIWANIA,
)
from ..narzedzia import (
    czy_poprawny_pin, hash_sekretu, nowy_kod_odzyskiwania, ocena_hasla, oczysc_kod, sprawdz_sekret, teraz,
    teraz_tekst,
)
from .pracownicy import BladDanych, dodaj_pracownika, wlascicielka, zmien_pin

WYNIK_OK = "Udane"
WYNIK_BLAD = "Błędny PIN lub hasło"
WYNIK_BLOKADA = "Zablokowane"


def czy_skonfigurowany(conn) -> bool:
    return bool(ustawienie(conn, "haslo_admina", "")) and wartosc(
        conn, "SELECT 1 FROM pracownicy WHERE czy_wlasciciel = 1 LIMIT 1") is not None


def kreator(conn, nazwa_salonu: str, imie_wlascicielki: str, pin: str, haslo: str, haslo2: str) -> str:
    if czy_skonfigurowany(conn):
        raise BladDanych("Program jest już skonfigurowany.")
    if not (nazwa_salonu or "").strip() or not (imie_wlascicielki or "").strip():
        raise BladDanych("Podaj nazwę salonu i imię właścicielki.")
    if not czy_poprawny_pin(pin):
        raise BladDanych("PIN musi mieć dokładnie 6 cyfr.")
    if haslo != haslo2:
        raise BladDanych("Hasła administratora nie są takie same.")
    blad = ocena_hasla(haslo)
    if blad:
        raise BladDanych(blad)
    kod, surowy = nowy_kod_odzyskiwania()
    with transakcja(conn):
        zapisz_ustawienie(conn, "nazwa_salonu", nazwa_salonu.strip())
        zapisz_ustawienie(conn, "imie_wlascicielki", imie_wlascicielki.strip())
        zapisz_ustawienie(conn, "haslo_admina", hash_sekretu(haslo))
        zapisz_ustawienie(conn, "kod_odzyskiwania", hash_sekretu(surowy))
        dodaj_pracownika(conn, imie_wlascicielki.strip(), pin, "Kreator", czy_wlasciciel=True, prowizja_damskie=0,
                         prowizja_meskie=0, prowizja_sprzedaz=0)
        zapisz_historie(conn, "Kreator", "system", None, "Pierwsze uruchomienie – konfiguracja salonu", {})
    return kod


def _proby(conn, profil: str | None, adres: str) -> int:
    granica = (teraz() - timedelta(minutes=OKNO_BLOKADY_MIN)).strftime("%Y-%m-%d %H:%M:%S")
    if profil is None:
        return int(wartosc(
            conn,
            "SELECT COUNT(*) FROM logowania WHERE adres = ? AND wynik = ? AND czas >= ? AND id > COALESCE("
            "(SELECT MAX(id) FROM logowania WHERE wynik = 'Odblokowano' AND (adres = ? OR adres = '')), 0)",
            (adres, WYNIK_BLAD, granica, adres), 0))
    return int(wartosc(
        conn,
        "SELECT COUNT(*) FROM logowania WHERE profil = ? AND adres = ? AND wynik = ? AND czas >= ? AND id > COALESCE("
        "(SELECT MAX(id) FROM logowania WHERE profil = ? AND wynik IN ('Udane', 'Odblokowano')), 0)",
        (profil, adres, WYNIK_BLAD, granica, profil), 0))


def _proby_profilu(conn, profil: str) -> int:
    """Błędne próby dla profilu ze wszystkich adresów. Zeruje je tylko odblokowanie, nie udane logowanie."""
    granica = (teraz() - timedelta(minutes=OKNO_BLOKADY_MIN)).strftime("%Y-%m-%d %H:%M:%S")
    return int(wartosc(
        conn,
        "SELECT COUNT(*) FROM logowania WHERE profil = ? AND wynik = ? AND czas >= ? AND id > COALESCE("
        "(SELECT MAX(id) FROM logowania WHERE profil = ? AND wynik = 'Odblokowano'), 0)",
        (profil, WYNIK_BLAD, granica, profil), 0))


def zablokowane(conn, profil: str, adres: str) -> bool:
    return (_proby(conn, profil, adres) >= LIMIT_PROB_LOGOWANIA or _proby(conn, None, adres) >= LIMIT_PROB_Z_ADRESU
            or _proby_profilu(conn, profil) >= LIMIT_PROB_PROFILU)


def zapisz_logowanie(conn, profil: str, adres: str, wynik: str) -> None:
    conn.execute("INSERT INTO logowania (czas, profil, adres, wynik) VALUES (?, ?, ?, ?)",
                 (teraz_tekst(), profil, adres or "", wynik))


def _sprawdz(conn, profil: str, adres: str, sprawdz) -> tuple[bool, str]:
    """`sprawdz` liczy skrót sekretu dopiero, gdy profil nie jest zablokowany."""
    if zablokowane(conn, profil, adres):
        zapisz_logowanie(conn, profil, adres, WYNIK_BLOKADA)
        return False, f"Zbyt wiele błędnych prób. Spróbuj ponownie za {OKNO_BLOKADY_MIN} minut."
    poprawny = bool(sprawdz())
    zapisz_logowanie(conn, profil, adres, WYNIK_OK if poprawny else WYNIK_BLAD)
    if poprawny:
        return True, ""
    zostalo = LIMIT_PROB_LOGOWANIA - _proby(conn, profil, adres)
    if zostalo <= 0:
        return False, f"Zbyt wiele błędnych prób. Spróbuj ponownie za {OKNO_BLOKADY_MIN} minut."
    return False, f"Nieprawidłowy PIN lub hasło. Pozostało prób: {zostalo}."


def zaloguj_pinem(conn, pracownik_id: int, pin: str, adres: str) -> tuple[dict | None, str]:
    p = wiersz(conn, "SELECT * FROM pracownicy WHERE id = ? AND aktywny = 1", (int(pracownik_id),))
    if not p:
        return None, "Nie znaleziono profilu."
    ok, komunikat = _sprawdz(conn, p["nazwa"], adres, lambda: sprawdz_sekret(pin, p["pin"]))
    if ok and p["pin"] and not p["pin"].startswith("pbkdf2_sha256$"):
        p["pin"] = hash_sekretu(pin)
        conn.execute("UPDATE pracownicy SET pin = ? WHERE id = ?", (p["pin"], p["id"]))
    return (p if ok else None), komunikat


def sprawdz_haslo_admina(conn, haslo: str, adres: str) -> tuple[bool, str]:
    return _sprawdz(conn, PROFIL_ADMINA, adres, lambda: sprawdz_sekret(haslo, ustawienie(conn, "haslo_admina", "")))


def zmien_haslo_admina(conn, stare: str, nowe: str, nowe2: str, kto: str) -> None:
    if not sprawdz_sekret(stare, ustawienie(conn, "haslo_admina", "")):
        raise BladDanych("Obecne hasło jest nieprawidłowe.")
    _ustaw_haslo(conn, nowe, nowe2, kto)


def _ustaw_haslo(conn, nowe: str, nowe2: str, kto: str) -> None:
    if nowe != nowe2:
        raise BladDanych("Nowe hasła nie są takie same.")
    blad = ocena_hasla(nowe)
    if blad:
        raise BladDanych(blad)
    with transakcja(conn):
        zapisz_ustawienie(conn, "haslo_admina", hash_sekretu(nowe))
        zapisz_historie(conn, kto, "system", None, "Zmiana hasła administratora", {})


def odzyskaj_haslo(conn, kod: str, nowe: str, nowe2: str, adres: str, pin: str = "") -> tuple[str | None, str]:
    pin = (pin or "").strip()
    if pin and not czy_poprawny_pin(pin):
        raise BladDanych("PIN musi mieć dokładnie 6 cyfr.")
    ok, komunikat = _sprawdz(conn, PROFIL_ODZYSKIWANIA, adres,
                             lambda: sprawdz_sekret(oczysc_kod(kod), ustawienie(conn, "kod_odzyskiwania", "")))
    if not ok:
        return None, komunikat.replace("PIN lub hasło", "kod odzyskiwania")
    _ustaw_haslo(conn, nowe, nowe2, PROFIL_ODZYSKIWANIA)
    ustaw_pin_wlascicielki(conn, pin, PROFIL_ODZYSKIWANIA)
    return nowy_kod(conn, PROFIL_ODZYSKIWANIA), ""


def ustaw_pin_wlascicielki(conn, pin: str, kto: str) -> bool:
    w = wlascicielka(conn)
    if not pin or not w:
        return False
    zmien_pin(conn, w["id"], pin, kto)
    odblokuj(conn, w["nazwa"], kto)
    return True


def nowy_kod(conn, kto: str) -> str:
    kod, surowy = nowy_kod_odzyskiwania()
    with transakcja(conn):
        zapisz_ustawienie(conn, "kod_odzyskiwania", hash_sekretu(surowy))
        zapisz_historie(conn, kto, "system", None, "Wygenerowano nowy kod odzyskiwania", {})
    return kod


def odblokuj(conn, profil: str, kto: str) -> None:
    zapisz_logowanie(conn, profil, "", "Odblokowano")
    zapisz_historie(conn, kto, "system", None, f"Odblokowano logowanie: {profil}", {})


def aktywne_blokady(conn) -> list[dict]:
    granica = (teraz() - timedelta(minutes=OKNO_BLOKADY_MIN)).strftime("%Y-%m-%d %H:%M:%S")
    wynik = []
    for r in conn.execute("SELECT DISTINCT profil, adres FROM logowania WHERE czas >= ? AND wynik = ?",
                          (granica, WYNIK_BLAD)).fetchall():
        if zablokowane(conn, r[0], r[1]):
            wynik.append({"profil": r[0], "adres": r[1]})
    return wynik


def dziennik_logowan(conn, limit: int = 100) -> list[dict]:
    from ..baza import wiersze
    return wiersze(conn, "SELECT * FROM logowania ORDER BY id DESC LIMIT ?", (limit,))


def czas_z_tekstu(tekst: str) -> datetime | None:
    try:
        return datetime.strptime(tekst, "%Y-%m-%d %H:%M:%S")
    except (TypeError, ValueError):
        return None
