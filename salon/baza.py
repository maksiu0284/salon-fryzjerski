import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from .konfiguracja import DOMYSLNE_USTAWIENIA, plik_bazy
from .narzedzia import bez_ogonkow, teraz_tekst

WERSJA_SCHEMATU = 3

SCHEMAT = """
CREATE TABLE IF NOT EXISTS ustawienia (
    klucz TEXT PRIMARY KEY,
    wartosc TEXT
);
CREATE TABLE IF NOT EXISTS pracownicy (
    id INTEGER PRIMARY KEY,
    nazwa TEXT NOT NULL UNIQUE,
    pin TEXT,
    czy_wlasciciel INTEGER NOT NULL DEFAULT 0,
    aktywny INTEGER NOT NULL DEFAULT 1,
    kolor TEXT NOT NULL DEFAULT 'c1',
    podstawa REAL NOT NULL DEFAULT 0,
    prowizja_damskie REAL NOT NULL DEFAULT 30,
    prowizja_meskie REAL NOT NULL DEFAULT 30,
    prowizja_sprzedaz REAL NOT NULL DEFAULT 10,
    kolejnosc INTEGER NOT NULL DEFAULT 0,
    utworzono TEXT
);
CREATE TABLE IF NOT EXISTS uslugi (
    id INTEGER PRIMARY KEY,
    nazwa TEXT NOT NULL UNIQUE,
    kategoria TEXT NOT NULL DEFAULT 'Inne',
    rodzaj TEXT NOT NULL DEFAULT 'Damska',
    cena REAL NOT NULL DEFAULT 0,
    czas_min INTEGER NOT NULL DEFAULT 30,
    aktywna INTEGER NOT NULL DEFAULT 1,
    kolejnosc INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS klienci (
    id INTEGER PRIMARY KEY,
    telefon TEXT UNIQUE,
    imie TEXT NOT NULL DEFAULT '',
    nazwisko TEXT NOT NULL DEFAULT '',
    notatka TEXT NOT NULL DEFAULT '',
    dane_zdrowotne TEXT NOT NULL DEFAULT '',
    zgoda_sms_przypomnienia INTEGER,
    zgoda_sms_marketing INTEGER,
    zgoda_zdjecia INTEGER,
    zgoda_dane_zdrowotne INTEGER,
    zgody_zmieniono TEXT,
    anonimizowano TEXT,
    utworzono TEXT
);
CREATE TABLE IF NOT EXISTS zgody_historia (
    id INTEGER PRIMARY KEY,
    klient_id INTEGER NOT NULL REFERENCES klienci(id) ON DELETE CASCADE,
    rodzaj TEXT NOT NULL,
    wartosc INTEGER,
    czas TEXT NOT NULL,
    kto TEXT NOT NULL DEFAULT '',
    sposob TEXT NOT NULL DEFAULT '',
    tresc TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS rezerwacje (
    id INTEGER PRIMARY KEY,
    data TEXT NOT NULL,
    godzina TEXT NOT NULL,
    czas_min INTEGER NOT NULL DEFAULT 60,
    pracownik_id INTEGER NOT NULL REFERENCES pracownicy(id),
    klient_id INTEGER REFERENCES klienci(id),
    imie TEXT NOT NULL DEFAULT '',
    nazwisko TEXT NOT NULL DEFAULT '',
    telefon TEXT NOT NULL DEFAULT '',
    uslugi_opis TEXT NOT NULL DEFAULT '',
    notatki TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'Zaplanowana',
    powod TEXT NOT NULL DEFAULT '',
    wizyta_id INTEGER,
    sms_wyslany TEXT,
    utworzono TEXT,
    zmieniono TEXT,
    utworzyl TEXT
);
CREATE INDEX IF NOT EXISTS rezerwacje_data ON rezerwacje(data, pracownik_id);
CREATE INDEX IF NOT EXISTS rezerwacje_telefon ON rezerwacje(telefon);
CREATE TABLE IF NOT EXISTS rezerwacje_uslugi (
    id INTEGER PRIMARY KEY,
    rezerwacja_id INTEGER NOT NULL REFERENCES rezerwacje(id) ON DELETE CASCADE,
    usluga_id INTEGER REFERENCES uslugi(id),
    nazwa TEXT NOT NULL,
    czas_min INTEGER NOT NULL DEFAULT 0,
    cena REAL NOT NULL DEFAULT 0,
    kolejnosc INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS wizyty (
    id INTEGER PRIMARY KEY,
    data TEXT NOT NULL,
    godzina TEXT NOT NULL DEFAULT '',
    czas_min INTEGER NOT NULL DEFAULT 0,
    pracownik_id INTEGER NOT NULL REFERENCES pracownicy(id),
    klient_id INTEGER REFERENCES klienci(id),
    anonimowy INTEGER NOT NULL DEFAULT 0,
    imie TEXT NOT NULL DEFAULT '',
    nazwisko TEXT NOT NULL DEFAULT '',
    telefon TEXT NOT NULL DEFAULT '',
    rezerwacja_id INTEGER,
    uwagi TEXT NOT NULL DEFAULT '',
    platnosc TEXT NOT NULL DEFAULT 'Gotówka',
    kwota_gotowka REAL NOT NULL DEFAULT 0,
    kwota_karta REAL NOT NULL DEFAULT 0,
    kwota_blik REAL NOT NULL DEFAULT 0,
    suma_damskie REAL NOT NULL DEFAULT 0,
    suma_meskie REAL NOT NULL DEFAULT 0,
    suma_sprzedaz REAL NOT NULL DEFAULT 0,
    koszt_materialow REAL NOT NULL DEFAULT 0,
    koszt_sprzedanych REAL NOT NULL DEFAULT 0,
    platnik_vat INTEGER NOT NULL DEFAULT 0,
    foto_przed TEXT,
    foto_po TEXT,
    utworzono TEXT,
    zmieniono TEXT,
    utworzyl TEXT
);
CREATE INDEX IF NOT EXISTS wizyty_data ON wizyty(data, pracownik_id);
CREATE INDEX IF NOT EXISTS wizyty_telefon ON wizyty(telefon);
CREATE TABLE IF NOT EXISTS wizyty_uslugi (
    id INTEGER PRIMARY KEY,
    wizyta_id INTEGER NOT NULL REFERENCES wizyty(id) ON DELETE CASCADE,
    usluga_id INTEGER REFERENCES uslugi(id),
    nazwa TEXT NOT NULL,
    rodzaj TEXT NOT NULL DEFAULT 'Damska',
    cena REAL NOT NULL DEFAULT 0,
    czas_min INTEGER NOT NULL DEFAULT 0,
    kolejnosc INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS produkty (
    id INTEGER PRIMARY KEY,
    nazwa TEXT NOT NULL UNIQUE,
    jednostka TEXT NOT NULL DEFAULT 'ml',
    min_stan REAL NOT NULL DEFAULT 0,
    pojemnosc REAL NOT NULL DEFAULT 1,
    cena_opakowania REAL NOT NULL DEFAULT 0,
    stawka_vat REAL NOT NULL DEFAULT 23,
    do_sprzedazy INTEGER NOT NULL DEFAULT 0,
    cena_sprzedazy REAL NOT NULL DEFAULT 0,
    niedobor REAL NOT NULL DEFAULT 0,
    aktywny INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS partie (
    id INTEGER PRIMARY KEY,
    produkt_id INTEGER NOT NULL REFERENCES produkty(id),
    data TEXT NOT NULL,
    ilosc REAL NOT NULL,
    pozostalo REAL NOT NULL,
    cena_netto REAL NOT NULL DEFAULT 0,
    cena_brutto REAL NOT NULL DEFAULT 0,
    stawka_vat REAL NOT NULL DEFAULT 23,
    hurtownia TEXT NOT NULL DEFAULT '',
    dokument TEXT NOT NULL DEFAULT '',
    zrodlo TEXT NOT NULL DEFAULT 'Dostawa',
    utworzono TEXT
);
CREATE INDEX IF NOT EXISTS partie_produkt ON partie(produkt_id, data, id);
CREATE TABLE IF NOT EXISTS ruchy_magazynu (
    id INTEGER PRIMARY KEY,
    czas TEXT NOT NULL,
    produkt_id INTEGER NOT NULL REFERENCES produkty(id),
    partia_id INTEGER REFERENCES partie(id),
    ilosc REAL NOT NULL,
    cena_netto REAL NOT NULL DEFAULT 0,
    cena_brutto REAL NOT NULL DEFAULT 0,
    typ TEXT NOT NULL,
    wizyta_id INTEGER,
    opis TEXT NOT NULL DEFAULT '',
    uzytkownik TEXT NOT NULL DEFAULT '',
    cofniety INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS ruchy_wizyta ON ruchy_magazynu(wizyta_id);
CREATE TABLE IF NOT EXISTS wizyty_materialy (
    id INTEGER PRIMARY KEY,
    wizyta_id INTEGER NOT NULL REFERENCES wizyty(id) ON DELETE CASCADE,
    produkt_id INTEGER REFERENCES produkty(id),
    nazwa TEXT NOT NULL,
    ilosc REAL NOT NULL,
    koszt REAL NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS wizyty_sprzedaz (
    id INTEGER PRIMARY KEY,
    wizyta_id INTEGER NOT NULL REFERENCES wizyty(id) ON DELETE CASCADE,
    produkt_id INTEGER REFERENCES produkty(id),
    nazwa TEXT NOT NULL,
    ilosc REAL NOT NULL,
    cena REAL NOT NULL DEFAULT 0,
    wartosc REAL NOT NULL DEFAULT 0,
    stawka_vat REAL NOT NULL DEFAULT 23,
    koszt REAL NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS koszty (
    id INTEGER PRIMARY KEY,
    data TEXT NOT NULL,
    kategoria TEXT NOT NULL,
    opis TEXT NOT NULL DEFAULT '',
    kwota REAL NOT NULL DEFAULT 0,
    kwota_netto REAL NOT NULL DEFAULT 0,
    zrodlo TEXT NOT NULL DEFAULT '',
    utworzono TEXT
);
CREATE TABLE IF NOT EXISTS grafik (
    data TEXT NOT NULL,
    pracownik_id INTEGER NOT NULL REFERENCES pracownicy(id),
    od TEXT NOT NULL DEFAULT '',
    do TEXT NOT NULL DEFAULT '',
    wolne INTEGER NOT NULL DEFAULT 0,
    opis TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (data, pracownik_id)
);
CREATE TABLE IF NOT EXISTS hurtownie (
    id INTEGER PRIMARY KEY,
    nazwa TEXT NOT NULL UNIQUE,
    nip TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS skladniki_wynagrodzen (
    id INTEGER PRIMARY KEY,
    miesiac TEXT NOT NULL,
    pracownik_id INTEGER NOT NULL REFERENCES pracownicy(id),
    typ TEXT NOT NULL,
    opis TEXT NOT NULL DEFAULT '',
    kwota REAL NOT NULL DEFAULT 0,
    utworzono TEXT
);
CREATE TABLE IF NOT EXISTS rozliczenia_miesieczne (
    miesiac TEXT PRIMARY KEY,
    data_zamkniecia TEXT NOT NULL,
    sposob TEXT NOT NULL,
    wersja INTEGER NOT NULL DEFAULT 1,
    raport_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS historia_zmian (
    id INTEGER PRIMARY KEY,
    czas TEXT NOT NULL,
    uzytkownik TEXT NOT NULL DEFAULT '',
    obiekt TEXT NOT NULL,
    obiekt_id INTEGER,
    akcja TEXT NOT NULL,
    szczegoly TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS historia_obiekt ON historia_zmian(obiekt, obiekt_id);
CREATE TABLE IF NOT EXISTS logowania (
    id INTEGER PRIMARY KEY,
    czas TEXT NOT NULL,
    profil TEXT NOT NULL,
    adres TEXT NOT NULL DEFAULT '',
    wynik TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS logowania_profil ON logowania(profil, adres, czas);
CREATE TABLE IF NOT EXISTS mapowanie_nazw (
    id INTEGER PRIMARY KEY,
    nazwa_faktury TEXT NOT NULL,
    hurtownia TEXT NOT NULL DEFAULT '',
    produkt_id INTEGER NOT NULL REFERENCES produkty(id),
    przelicznik REAL NOT NULL DEFAULT 1,
    UNIQUE (nazwa_faktury, hurtownia)
);
CREATE TABLE IF NOT EXISTS dokumenty_zakupu (
    id INTEGER PRIMARY KEY,
    numer_ksef TEXT UNIQUE,
    numer TEXT NOT NULL DEFAULT '',
    nip_sprzedawcy TEXT NOT NULL DEFAULT '',
    sprzedawca TEXT NOT NULL DEFAULT '',
    data TEXT NOT NULL DEFAULT '',
    rodzaj TEXT NOT NULL DEFAULT 'VAT',
    kwota_netto REAL NOT NULL DEFAULT 0,
    kwota_brutto REAL NOT NULL DEFAULT 0,
    skrot TEXT UNIQUE,
    przyjeto TEXT
);
"""


def _polacz(sciezka: Path | None = None) -> sqlite3.Connection:
    conn = sqlite3.connect(str(sciezka or plik_bazy()), timeout=15, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 15000")
    conn.execute("PRAGMA secure_delete = ON")  # usunięte i zmienione dane (np. po anonimizacji) nie zostają w pliku
    conn.create_function("bez_ogonkow", 1, bez_ogonkow, deterministic=True)
    return conn


@contextmanager
def polaczenie(sciezka: Path | None = None):
    conn = _polacz(sciezka)
    try:
        yield conn
    finally:
        conn.close()


@contextmanager
def transakcja(conn: sqlite3.Connection):
    if conn.in_transaction:
        yield conn
        return
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield conn
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    else:
        conn.execute("COMMIT")


def przygotuj_baze(sciezka: Path | None = None) -> None:
    with polaczenie(sciezka) as conn:
        conn.execute("PRAGMA journal_mode = WAL")
        from .logika.aktualizacja import kopia_przed_migracja, przygotuj_410
        stara = kopia_przed_migracja(conn, sciezka or plik_bazy())
        conn.executescript(SCHEMAT)
        _uzupelnij_kolumny(conn)
        przygotuj_410(conn, stara)
        with transakcja(conn):
            for klucz, wartosc in DOMYSLNE_USTAWIENIA.items():
                conn.execute("INSERT OR IGNORE INTO ustawienia (klucz, wartosc) VALUES (?, ?)", (klucz, wartosc))
            conn.execute(
                "INSERT INTO ustawienia (klucz, wartosc) VALUES ('wersja_schematu', ?) "
                "ON CONFLICT(klucz) DO UPDATE SET wartosc=excluded.wartosc",
                (str(WERSJA_SCHEMATU),),
            )


DODATKOWE_KOLUMNY = {
    "klienci": {"dane_zdrowotne": "TEXT NOT NULL DEFAULT ''"},
    "produkty": {"czasowo_nieuzywany": "INTEGER NOT NULL DEFAULT 0"},
    "pracownicy": {"nieaktywny_od": "TEXT NOT NULL DEFAULT ''"},
    "koszty": {"dokument_id": "INTEGER", "anulowany": "INTEGER NOT NULL DEFAULT 0"},
    "skladniki_wynagrodzen": {"formularz_id":"TEXT", "data_platnosci":"TEXT"},
    "dokumenty_zakupu": {"klucz": "TEXT", "koszt_id": "INTEGER", "pierwotna_id": "INTEGER",
                         "oryginal_xml": "BLOB", "magazyn_przyjety": "INTEGER NOT NULL DEFAULT 0"},
    "partie": {"dokument_id": "INTEGER"},
    "rozliczenia_miesieczne": {"nieaktualne": "INTEGER NOT NULL DEFAULT 0"},
}


def _uzupelnij_kolumny(conn) -> None:
    for tabela, kolumny in DODATKOWE_KOLUMNY.items():
        istniejace = {w[1] for w in conn.execute(f"PRAGMA table_info({tabela})").fetchall()}
        for nazwa, typ in kolumny.items():
            if nazwa not in istniejace:
                conn.execute(f"ALTER TABLE {tabela} ADD COLUMN {nazwa} {typ}")


def wiersze(conn, sql: str, parametry=()) -> list[dict]:
    return [dict(w) for w in conn.execute(sql, parametry).fetchall()]


def wiersz(conn, sql: str, parametry=()) -> dict | None:
    w = conn.execute(sql, parametry).fetchone()
    return dict(w) if w else None


def wartosc(conn, sql: str, parametry=(), domyslna=None):
    w = conn.execute(sql, parametry).fetchone()
    if not w or w[0] is None:
        return domyslna
    return w[0]


def ustawienia(conn) -> dict:
    slownik = dict(DOMYSLNE_USTAWIENIA)
    slownik.update({w["klucz"]: w["wartosc"] for w in conn.execute("SELECT klucz, wartosc FROM ustawienia")})
    return slownik


def ustawienie(conn, klucz: str, domyslna: str = "") -> str:
    w = wartosc(conn, "SELECT wartosc FROM ustawienia WHERE klucz = ?", (klucz,))
    if w is None:
        return DOMYSLNE_USTAWIENIA.get(klucz, domyslna)
    return w


def zapisz_ustawienie(conn, klucz: str, wartosc_ustawienia) -> None:
    conn.execute(
        "INSERT INTO ustawienia (klucz, wartosc) VALUES (?, ?) "
        "ON CONFLICT(klucz) DO UPDATE SET wartosc = excluded.wartosc",
        (klucz, "" if wartosc_ustawienia is None else str(wartosc_ustawienia)),
    )


def zapisz_historie(conn, uzytkownik: str, obiekt: str, obiekt_id, akcja: str, szczegoly=None) -> None:
    tekst = szczegoly if isinstance(szczegoly, str) else json.dumps(szczegoly or {}, ensure_ascii=False, default=str)
    conn.execute(
        "INSERT INTO historia_zmian (czas, uzytkownik, obiekt, obiekt_id, akcja, szczegoly) VALUES (?, ?, ?, ?, ?, ?)",
        (teraz_tekst(), uzytkownik or "", obiekt, obiekt_id, akcja, tekst),
    )
