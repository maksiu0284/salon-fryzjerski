"""Miesięczne stawki, korekty podstawy oraz rozrachunek pensji."""
from datetime import date
from ..baza import transakcja, wartosc, wiersz, wiersze, zapisz_historie
from ..narzedzia import dzisiaj, kwota, liczba, zakres_miesiaca, teraz_tekst, data_iso


def nastepny_miesiac(dzien=None):
    d = dzien or dzisiaj()
    return f"{d.year + (d.month == 12):04d}-{d.month % 12 + 1:02d}"


def miesiac_poprawny(m):
    import re
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", m or ""):
        raise ValueError("Podaj miesiąc w formacie RRRR-MM.")
    zakres_miesiaca(m)
    return m


def miesiace(od, do):
    a, b = od[:7], do[:7]
    miesiac_poprawny(a); miesiac_poprawny(b)
    if a > b:
        raise ValueError("Początek okresu musi poprzedzać koniec.")
    out = []
    while a <= b:
        out.append(a)
        a = nastepny_miesiac(date.fromisoformat(a + "-01"))
    return out


def stawki(conn, pid, miesiac):
    p = wiersz(conn, "SELECT * FROM pracownicy WHERE id=?", (pid,))
    if not p:
        raise ValueError("Nie znaleziono pracownika.")
    s = wiersz(conn, "SELECT * FROM stawki_historia WHERE pracownik_id=? AND od_miesiaca<=? "
                    "ORDER BY od_miesiaca DESC LIMIT 1", (pid,miesiac))
    if s:
        p.update({k:s[k] for k in ("podstawa","prowizja_damskie","prowizja_meskie","prowizja_sprzedaz")})
    korekta = wiersz(conn, "SELECT kwota FROM podstawy_korekty WHERE pracownik_id=? AND miesiac=?", (pid,miesiac))
    if korekta:
        p["podstawa"] = korekta["kwota"]
    return p


def zapisz_stawki(conn, pid, od, podstawa, damskie, meskie, sprzedaz, kto):
    miesiac_poprawny(od)
    values = [kwota(liczba(v)) for v in (podstawa,damskie,meskie,sprzedaz)]
    if values[0] < 0 or any(not 0 <= v <= 100 for v in values[1:]):
        raise ValueError("Podstawa musi być nieujemna, prowizje od 0 do 100%.")
    with transakcja(conn):
        conn.execute("INSERT INTO stawki_historia(pracownik_id,od_miesiaca,podstawa,prowizja_damskie,"
                     "prowizja_meskie,prowizja_sprzedaz) VALUES(?,?,?,?,?,?) ON CONFLICT(pracownik_id,od_miesiaca)"
                     " DO UPDATE SET podstawa=excluded.podstawa,prowizja_damskie=excluded.prowizja_damskie,"
                     "prowizja_meskie=excluded.prowizja_meskie,prowizja_sprzedaz=excluded.prowizja_sprzedaz",
                     (pid,od,*values))
        conn.execute("UPDATE rozliczenia_miesieczne SET nieaktualne=1 WHERE miesiac>=?", (od,))
        zapisz_historie(conn,kto,"pracownik",pid,"Stawki od miesiąca",{"od":od,"stawki":values})


def pensja(conn, pid, m):
    from .rozliczenia import rozliczenie_pracownikow
    od, do = zakres_miesiaca(m)
    rows = rozliczenie_pracownikow(conn, od, do, m, pid)
    return rows[0] if rows else {"Do wypłaty":0,"Należna pensja":0,"Pozostało do wypłaty":0,"Zaliczki":0,"Wypłacono":0}


def sprawdz_salda(conn, pid=None, m=None):
    if m and pid:
        pary = [(pid,m)]
    else:
        pary = [(r[0],r[1]) for r in conn.execute(
            "SELECT pracownik_id,miesiac FROM skladniki_wynagrodzen UNION SELECT pracownik_id,miesiac FROM podstawy_korekty "
            "UNION SELECT pracownik_id,substr(data,1,7) FROM wizyty")]
    for pracownik, mies in pary:
        p = pensja(conn,pracownik,mies)
        if p["Należna pensja"] < 0 or p["Pozostało do wypłaty"] < 0:
            raise ValueError(f"Zmiana spowodowałaby ujemną pensję lub nadpłatę ({mies}). Cofnij ją albo skoryguj rozrachunek.")


def korekta_podstawy(conn, pid, m, value, powod, kto):
    miesiac_poprawny(m)
    if kwota(value) < 0 or not (powod or "").strip():
        raise ValueError("Podaj nieujemną podstawę i powód korekty.")
    with transakcja(conn):
        conn.execute("INSERT INTO podstawy_korekty(pracownik_id,miesiac,kwota,powod) VALUES(?,?,?,?) "
                     "ON CONFLICT(pracownik_id,miesiac) DO UPDATE SET kwota=excluded.kwota,powod=excluded.powod",
                     (pid,m,kwota(value),powod.strip()))
        sprawdz_salda(conn,pid,m)
        zapisz_historie(conn,kto,"pracownik",pid,"Korekta podstawy tylko za miesiąc",{"miesiac":m,"kwota":kwota(value),"powod":powod})


def dodaj_skladnik(conn, pid, m, typ, value, opis, kto, *, formularz_id=None, data_platnosci=None):
    miesiac_poprawny(m)
    if typ not in ("Dodatek","Potrącenie","Zaliczka","Wypłata") or kwota(value) <= 0:
        raise ValueError("Wybierz rodzaj i dodatnią kwotę.")
    if typ == "Wypłata" and m >= dzisiaj().isoformat()[:7]:
        raise ValueError("Końcową wypłatę zapisujesz po zakończeniu miesiąca. W trakcie miesiąca użyj zaliczki.")
    if not wiersz(conn,"SELECT id FROM pracownicy WHERE id=?", (pid,)):
        raise ValueError("Wybierz pracownika.")
    dt = None
    if typ in ("Zaliczka","Wypłata"):
        dt = data_iso(data_platnosci or dzisiaj().isoformat())
        if not dt or dt > dzisiaj().isoformat() or (typ=="Wypłata" and dt[:7]<=m):
            raise ValueError("Sprawdź datę płatności. Wypłata końcowa musi nastąpić po miesiącu pensji, nie w przyszłości.")
    with transakcja(conn):
        if formularz_id:
            old=wiersz(conn,"SELECT * FROM skladniki_wynagrodzen WHERE formularz_id=?", (formularz_id,))
            if old:
                if (old["pracownik_id"],old["miesiac"],old["typ"],old["kwota"]) != (pid,m,typ,kwota(value)):
                    raise ValueError("Formularz został już użyty do innego zapisu. Odśwież stronę.")
                return old["id"]
        kid = conn.execute("INSERT INTO skladniki_wynagrodzen(miesiac,pracownik_id,typ,opis,kwota,utworzono)"
                           " VALUES(?,?,?,?,?,?)",(m,pid,typ,opis or "",kwota(value),teraz_tekst())).lastrowid
        conn.execute("UPDATE skladniki_wynagrodzen SET formularz_id=?,data_platnosci=? WHERE id=?", (formularz_id,dt,kid))
        sprawdz_salda(conn,pid,m)
        zapisz_historie(conn,kto,"skladnik",kid,"Dodano składnik",{"miesiac":m,"typ":typ,"kwota":kwota(value)})
    return kid


def wyplac_pozostale(conn,pid,m,kto):
    with transakcja(conn):
        pozostalo = pensja(conn,pid,m)["Pozostało do wypłaty"]
        if pozostalo <= 0:
            raise ValueError("Ta pensja jest już wypłacona lub brak kwoty do wypłaty.")
        return dodaj_skladnik(conn,pid,m,"Wypłata",pozostalo,"Wypłata pozostałej pensji",kto)
