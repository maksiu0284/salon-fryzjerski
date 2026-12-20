"""Addytywna migracja 4.1, kopia SQLite i jawne uzgodnienie danych historycznych."""
import json
import sqlite3
from pathlib import Path

from ..baza import transakcja, wiersze, wiersz, wartosc, ustawienie, zapisz_ustawienie, zapisz_historie
from ..narzedzia import teraz_tekst, kwota

SQL = """
CREATE TABLE IF NOT EXISTS wizyty_archiwalne (
 id INTEGER PRIMARY KEY, dane_json TEXT NOT NULL, powod TEXT NOT NULL, kto TEXT NOT NULL, czas TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS stawki_historia (
 id INTEGER PRIMARY KEY, pracownik_id INTEGER NOT NULL REFERENCES pracownicy(id),
 od_miesiaca TEXT NOT NULL, podstawa REAL NOT NULL, prowizja_damskie REAL NOT NULL,
 prowizja_meskie REAL NOT NULL, prowizja_sprzedaz REAL NOT NULL,
 UNIQUE(pracownik_id, od_miesiaca));
CREATE TABLE IF NOT EXISTS podstawy_korekty (
 pracownik_id INTEGER NOT NULL REFERENCES pracownicy(id), miesiac TEXT NOT NULL,
 kwota REAL NOT NULL, powod TEXT NOT NULL, PRIMARY KEY(pracownik_id,miesiac));
CREATE TABLE IF NOT EXISTS raporty_wersje (
 miesiac TEXT NOT NULL, wersja INTEGER NOT NULL, raport_json TEXT NOT NULL, czas TEXT NOT NULL,
 PRIMARY KEY(miesiac, wersja));
CREATE TABLE IF NOT EXISTS metody_prowizji (
 od_miesiaca TEXT PRIMARY KEY, metoda TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS uzgodnienia (
 id INTEGER PRIMARY KEY, typ TEXT NOT NULL, obiekt_id INTEGER,
 opis TEXT NOT NULL, decyzja TEXT NOT NULL DEFAULT '', uwagi TEXT NOT NULL DEFAULT '',
 kto TEXT NOT NULL DEFAULT '', czas TEXT NOT NULL DEFAULT '');
CREATE UNIQUE INDEX IF NOT EXISTS dokument_klucz_410 ON dokumenty_zakupu(klucz) WHERE klucz IS NOT NULL;
CREATE UNIQUE INDEX IF NOT EXISTS skladnik_formularz_410 ON skladniki_wynagrodzen(formularz_id) WHERE formularz_id IS NOT NULL;
CREATE TRIGGER IF NOT EXISTS jedna_rezerwacja_410 BEFORE INSERT ON wizyty
 WHEN NEW.rezerwacja_id IS NOT NULL AND EXISTS(SELECT 1 FROM wizyty WHERE rezerwacja_id=NEW.rezerwacja_id)
 BEGIN SELECT RAISE(ABORT, 'Rezerwacja została już rozliczona.'); END;
CREATE TRIGGER IF NOT EXISTS jedna_rezerwacja_update_410 BEFORE UPDATE OF rezerwacja_id ON wizyty
 WHEN NEW.rezerwacja_id IS NOT NULL AND EXISTS(SELECT 1 FROM wizyty WHERE rezerwacja_id=NEW.rezerwacja_id AND id!=NEW.id)
 BEGIN SELECT RAISE(ABORT, 'Rezerwacja została już rozliczona.'); END;
"""


def kopia_przed_migracja(conn, sciezka):
    if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='ustawienia'").fetchone():
        return False
    old = wartosc(conn, "SELECT wartosc FROM ustawienia WHERE klucz='wersja_schematu'", (), "2")
    if int(old or 2) >= 3:
        return False
    path = Path(sciezka)
    backup = path.parent / "kopie" / ("przed-4.1.0-" + teraz_tekst().replace(":", "-").replace(" ", "_") + ".db")
    backup.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(backup) as out:
        conn.backup(out)
    return bool(wartosc(conn, "SELECT COUNT(*) FROM pracownicy", (), 0))


def przygotuj_410(conn, stara=False):
    conn.executescript(SQL)
    # Triggery działają również dla zapisów wykonywanych przez starsze ścieżki programu.
    for tabela, pole in (("wizyty", "data"), ("koszty", "data"), ("skladniki_wynagrodzen", "miesiac"),
                         ("podstawy_korekty", "miesiac")):
        for operacja in ("INSERT", "UPDATE", "DELETE"):
            refs = ["NEW"] if operacja == "INSERT" else ["OLD"] if operacja == "DELETE" else ["OLD", "NEW"]
            warunek = " OR ".join(f"miesiac=substr({r}.{pole},1,7)" for r in refs)
            conn.executescript(f"""CREATE TRIGGER IF NOT EXISTS brudny_{tabela}_{operacja}
                AFTER {operacja} ON {tabela} BEGIN
                UPDATE rozliczenia_miesieczne SET nieaktualne=1 WHERE {warunek}; END;""")
    with transakcja(conn):
        for p in wiersze(conn, "SELECT * FROM pracownicy"):
            conn.execute("INSERT OR IGNORE INTO stawki_historia "
                         "(pracownik_id,od_miesiaca,podstawa,prowizja_damskie,prowizja_meskie,prowizja_sprzedaz)"
                         " VALUES (?, '0001-01', ?, ?, ?, ?)",
                         (p["id"],p["podstawa"],p["prowizja_damskie"],p["prowizja_meskie"],p["prowizja_sprzedaz"]))
        if stara and not ustawienie(conn, "uzgodnienie_410", ""):
            zapisz_ustawienie(conn, "uzgodnienie_410", "wymagane")
            for typ, sql, opis in (
                ("usluga", "SELECT id FROM wizyty_uslugi", "Potwierdź rodzaj historycznej usługi i jej kwotę."),
                ("koszt", "SELECT id FROM koszty", "Potwierdź koszt; sprawdź duplikaty dostaw/faktur i wypłaty."),
                ("skladnik", "SELECT id FROM skladniki_wynagrodzen", "Potwierdź dodatek/potrącenie lub oznacz zaliczkę."),
                ("pracownik", "SELECT id FROM pracownicy", "Uzgodnij podstawę i procenty dla historycznych miesięcy."),
                ("fifo", "SELECT id FROM wizyty", "Uzgodnij historyczne koszty materiałów i towarów brutto."),
                ("partia", "SELECT id FROM partie", "Potwierdź pozostały zapas i cenę brutto, szczególnie przy duplikatach dostaw."),
                ("rezerwacja", "SELECT rezerwacja_id AS id FROM wizyty WHERE rezerwacja_id IS NOT NULL GROUP BY rezerwacja_id HAVING COUNT(*)>1",
                 "Wybierz właściwe rozliczenie rezerwacji. Pozostałe odłącz jako odrębne wizyty albo zarchiwizuj jako duplikaty."),
                ("faktura", "SELECT id FROM dokumenty_zakupu", "Powiąż dokument z kosztem i potwierdź wystawcę oraz numer."),
                ("raport", "SELECT rowid AS id FROM rozliczenia_miesieczne", "Zachowaj raport historyczny; zatwierdź przeliczenie po uzgodnieniu."),
            ):
                for row in conn.execute(sql):
                    conn.execute("INSERT INTO uzgodnienia(typ,obiekt_id,opis) VALUES (?,?,?)", (typ,row["id"],opis))
            conn.execute("INSERT INTO uzgodnienia(typ,opis) VALUES ('zasady', ?)",
                         ("Potwierdź model brutto, kompletność uzgodnionych danych oraz kopię przed aktualizacją.",))
        elif not ustawienie(conn, "uzgodnienie_410", ""):
            zapisz_ustawienie(conn, "uzgodnienie_410", "gotowe")


def wymagane(conn):
    return ustawienie(conn, "uzgodnienie_410", "") == "wymagane"


def zakoncz(conn, kto):
    with transakcja(conn):
        if wartosc(conn, "SELECT COUNT(*) FROM uzgodnienia WHERE decyzja=''", (), 0):
            raise ValueError("Rozstrzygnij wszystkie pozycje przed zakończeniem kreatora.")
        if conn.execute("SELECT rezerwacja_id FROM wizyty WHERE rezerwacja_id IS NOT NULL GROUP BY rezerwacja_id HAVING COUNT(*)>1").fetchone():
            raise ValueError("Pozostały wielokrotne rozliczenia tej samej rezerwacji.")
        from .wynagrodzenia import sprawdz_salda
        sprawdz_salda(conn)
        zapisz_ustawienie(conn, "uzgodnienie_410", "gotowe")
        zapisz_historie(conn, kto, "aktualizacja", None, "Zakończono uzgodnienie 4.1.0")
