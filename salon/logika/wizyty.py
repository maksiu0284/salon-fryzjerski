from datetime import date

from ..baza import transakcja, wartosc, wiersz, wiersze, zapisz_historie
from ..konfiguracja import (
    PLATNOSC_BLIK, PLATNOSC_DZIELONA, PLATNOSC_GOTOWKA, PLATNOSC_KARTA, RODZAJ_DAMSKA, RODZAJ_MESKA,
    STATUS_ROZLICZONA, STATUS_ZAPLANOWANA,
)
from ..narzedzia import (
    czy_poprawny_telefon, data_iso, dzisiaj, kwota, liczba, normalizuj_telefon, poprawna_godzina, teraz,
    teraz_tekst,
)
from . import magazyn
from .klienci import klient as pobierz_klienta, ustaw_zgode, zapisz_klienta
from .podatek import platnik_vat, stawka_produktow
from .zdjecia import BladZdjecia, usun_zdjecie, zapisz_zdjecie

KLIENT_ANONIMOWY = "Klient anonimowy"
PLATNOSCI = [PLATNOSC_GOTOWKA, PLATNOSC_KARTA, PLATNOSC_BLIK, PLATNOSC_DZIELONA]


class BladWizyty(ValueError):
    pass


def czy_miesiac_zamkniety(conn, miesiac: str) -> bool:
    return wartosc(conn, "SELECT 1 FROM rozliczenia_miesieczne WHERE miesiac = ?", (miesiac,)) is not None


def uprawnienia_edycji(conn, wizyta: dict, uzytkownik: dict, dzien: date | None = None) -> tuple[bool, str]:
    dzien = dzien or dzisiaj()
    miesiac = wizyta["data"][:7]
    if uzytkownik.get("czy_wlasciciel"):
        if uzytkownik.get("admin"):
            if miesiac != dzien.isoformat()[:7]:
                return False, "Poprawiać można tylko wizyty z bieżącego miesiąca."
            return True, ""
        if wizyta["data"] != dzien.isoformat():
            return False, "Po zalogowaniu PIN-em poprawiasz wizyty z dzisiaj. Starsze wizyty z tego miesiąca poprawisz w trybie administratora."
        return True, ""
    if int(wizyta["pracownik_id"]) != int(uzytkownik["id"]):
        return False, "Możesz poprawiać tylko swoje wizyty."
    if wizyta["data"] != dzien.isoformat():
        return False, "Możesz poprawiać tylko wizyty z dzisiaj. Starsze poprawia właścicielka."
    if czy_miesiac_zamkniety(conn, miesiac):
        return False, "Miesiąc jest już zamknięty – poprawkę może zrobić właścicielka."
    return True, ""


def _pozycje_uslug(conn, dane: dict) -> list[dict]:
    wynik = []
    for nr, u in enumerate(dane.get("uslugi") or []):
        nazwa = (u.get("nazwa") or "").strip()
        if not nazwa:
            continue
        rodzaj = u.get("rodzaj")
        if not rodzaj and u.get("usluga_id"):
            rodzaj = wartosc(conn,"SELECT rodzaj FROM uslugi WHERE id=?", (int(u["usluga_id"]),))
        if rodzaj not in (RODZAJ_DAMSKA,RODZAJ_MESKA):
            raise BladWizyty(f"Wybierz rodzaj usługi: {nazwa}.")
        wynik.append({
            "usluga_id": int(u["usluga_id"]) if u.get("usluga_id") else None,
            "nazwa": nazwa,
            "rodzaj": rodzaj,
            "cena": kwota(max(0.0, liczba(u.get("cena")))),
            "czas_min": int(liczba(u.get("czas_min"))),
            "kolejnosc": nr,
        })
    return wynik


def _pozycje_magazynu(conn, lista, ze_sprzedaza: bool) -> list[dict]:
    wynik = []
    for p in lista or []:
        ilosc = liczba(p.get("ilosc"))
        if not p.get("produkt_id") or ilosc <= 0:
            continue
        produkt = magazyn.produkt(conn, int(p["produkt_id"]))
        poz = {"produkt_id": produkt["id"], "nazwa": produkt["nazwa"], "ilosc": ilosc,
               "stawka_vat": liczba(produkt["stawka_vat"], 23.0)}
        if ze_sprzedaza:
            cena = liczba(p.get("cena"), liczba(produkt["cena_sprzedazy"]))
            poz["cena"] = kwota(max(0.0, cena))
            poz["wartosc"] = kwota(poz["cena"] * ilosc)
        wynik.append(poz)
    return wynik


def waliduj(conn, dane: dict, uzytkownik: dict, wizyta_id: int | None = None) -> dict:
    bledy = []
    anonimowy = bool(dane.get("anonimowy"))
    data = data_iso(dane.get("data")) or dzisiaj().isoformat()
    godzina = poprawna_godzina(dane.get("godzina")) or teraz().strftime("%H:%M")
    imie = (dane.get("imie") or "").strip()
    nazwisko = (dane.get("nazwisko") or "").strip()
    telefon = (dane.get("telefon") or "").strip()
    if anonimowy:
        imie, nazwisko, telefon = KLIENT_ANONIMOWY, "", ""
    else:
        if not imie or not nazwisko:
            bledy.append("Podaj imię i nazwisko klienta albo zaznacz, że klient nie podaje danych.")
        if not czy_poprawny_telefon(telefon):
            bledy.append("Podaj poprawny numer telefonu (9 cyfr) albo zaznacz, że klient nie podaje danych.")
    if data > dzisiaj().isoformat():
        bledy.append("Nie można rozliczyć wizyty z przyszłą datą.")
    pracownik = wiersz(conn, "SELECT * FROM pracownicy WHERE id = ?", (int(liczba(dane.get("pracownik_id"))),))
    if not pracownik:
        bledy.append("Wybierz fryzjerkę.")
    if not uzytkownik.get("czy_wlasciciel"):
        if pracownik and int(pracownik["id"]) != int(uzytkownik["id"]):
            bledy.append("Możesz rozliczać tylko swoje wizyty. Wizytę innej fryzjerki rozlicza właścicielka.")
    if not uzytkownik.get("admin") and data != dzisiaj().isoformat() and wizyta_id is None:
        bledy.append("Możesz rozliczać tylko dzisiejsze wizyty. Starsze rozlicza się w trybie administratora.")
    if wizyta_id is None and czy_miesiac_zamkniety(conn, data[:7]):
        bledy.append("Ten miesiąc jest już zamknięty – nie można dodać do niego wizyty.")
    uslugi = _pozycje_uslug(conn, dane)
    materialy = _pozycje_magazynu(conn, dane.get("materialy"), False)
    sprzedaz = _pozycje_magazynu(conn, dane.get("sprzedaz"), True)
    suma_uslug = kwota(sum(u["cena"] for u in uslugi))
    suma_sprzedazy = kwota(sum(s["wartosc"] for s in sprzedaz))
    razem = kwota(suma_uslug + suma_sprzedazy)
    if razem <= 0:
        bledy.append("Dodaj co najmniej jedną usługę z ceną albo sprzedaż produktu.")
    platnosc = dane.get("platnosc") or PLATNOSC_GOTOWKA
    if platnosc not in PLATNOSCI:
        bledy.append("Wybierz sposób płatności.")
    kwoty = {"gotowka": 0.0, "karta": 0.0, "blik": 0.0}
    if platnosc == PLATNOSC_DZIELONA:
        for klucz in kwoty:
            kwoty[klucz] = kwota(max(0.0, liczba(dane.get(f"kwota_{klucz}"))))
        if abs(sum(kwoty.values()) - razem) > 0.009:
            bledy.append(f"Płatność dzielona: części muszą dać razem {razem:.2f} zł.".replace(".", ","))
    elif platnosc == PLATNOSC_KARTA:
        kwoty["karta"] = razem
    elif platnosc == PLATNOSC_BLIK:
        kwoty["blik"] = razem
    else:
        kwoty["gotowka"] = razem
    if bledy:
        raise BladWizyty(" ".join(bledy))
    return {
        "anonimowy": 1 if anonimowy else 0,
        "data": data,
        "godzina": godzina,
        "pracownik_id": pracownik["id"],
        "pracownik": pracownik["nazwa"],
        "imie": imie,
        "nazwisko": nazwisko,
        "telefon": "" if anonimowy else normalizuj_telefon(telefon),
        "uwagi": (dane.get("uwagi") or "").strip(),
        "rezerwacja_id": int(dane["rezerwacja_id"]) if dane.get("rezerwacja_id") else None,
        "uslugi": uslugi,
        "materialy": materialy,
        "sprzedaz": sprzedaz,
        "platnosc": platnosc,
        "kwoty": kwoty,
        "razem": razem,
        "czas_min": sum(u["czas_min"] for u in uslugi),
        "suma_damskie": kwota(sum(u["cena"] for u in uslugi if u["rodzaj"] == RODZAJ_DAMSKA)),
        "suma_meskie": kwota(sum(u["cena"] for u in uslugi if u["rodzaj"] == RODZAJ_MESKA)),
        "suma_sprzedaz": suma_sprzedazy,
    }


def _wydaj_pozycje(conn, wizyta_id: int, d: dict, vat: bool, kto: str) -> tuple[float, float]:
    koszt_materialow = 0.0
    for m in d["materialy"]:
        wyd = magazyn.wydaj(conn, m["produkt_id"], m["ilosc"], "zuzycie", wizyta_id, kto, m["nazwa"])
        koszt = wyd.koszt(vat)
        koszt_materialow += koszt
        conn.execute(
            "INSERT INTO wizyty_materialy (wizyta_id, produkt_id, nazwa, ilosc, koszt) VALUES (?, ?, ?, ?, ?)",
            (wizyta_id, m["produkt_id"], m["nazwa"], m["ilosc"], koszt),
        )
    koszt_sprzedanych = 0.0
    for s in d["sprzedaz"]:
        wyd = magazyn.wydaj(conn, s["produkt_id"], s["ilosc"], "sprzedaz", wizyta_id, kto, s["nazwa"])
        koszt = wyd.koszt(vat)
        koszt_sprzedanych += koszt
        conn.execute(
            "INSERT INTO wizyty_sprzedaz (wizyta_id, produkt_id, nazwa, ilosc, cena, wartosc, stawka_vat, koszt) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (wizyta_id, s["produkt_id"], s["nazwa"], s["ilosc"], s["cena"], s["wartosc"], s["stawka_vat"], koszt),
        )
    return kwota(koszt_materialow), kwota(koszt_sprzedanych)


def _zapisz_uslugi(conn, wizyta_id: int, uslugi: list[dict]) -> None:
    conn.execute("DELETE FROM wizyty_uslugi WHERE wizyta_id = ?", (wizyta_id,))
    for u in uslugi:
        conn.execute(
            "INSERT INTO wizyty_uslugi (wizyta_id, usluga_id, nazwa, rodzaj, cena, czas_min, kolejnosc) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (wizyta_id, u["usluga_id"], u["nazwa"], u["rodzaj"], u["cena"], u["czas_min"], u["kolejnosc"]),
        )


def _zgoda_na_zdjecia(conn, klient_id, dane: dict, kto: str) -> bool:
    if not klient_id:
        return False
    k = pobierz_klienta(conn, klient_id)
    if k and k["zgoda_zdjecia"] == 1:
        return True
    if dane.get("zgoda_zdjecia"):
        ustaw_zgode(conn, klient_id, "zdjecia", True, kto, dane.get("sposob_zgody") or "Ustnie w salonie")
        return True
    return False


def _obsluz_zdjecia(conn, wizyta_id: int, d: dict, klient_id, dane: dict, kto: str) -> list[str]:
    uwagi = []
    zdjecia = {k: v for k, v in (dane.get("zdjecia") or {}).items() if v}
    if not zdjecia:
        return uwagi
    if d["anonimowy"]:
        return ["Przy kliencie anonimowym zdjęcia nie są zapisywane."]
    if not _zgoda_na_zdjecia(conn, klient_id, dane, kto):
        return ["Zdjęcia nie zostały zapisane – brak zgody klienta na zdjęcia."]
    for rodzaj, tresc in zdjecia.items():
        if rodzaj not in ("przed", "po"):
            continue
        try:
            sciezka = zapisz_zdjecie(tresc, d["data"], wizyta_id, rodzaj)
        except BladZdjecia as blad:
            uwagi.append(f"Zdjęcie {rodzaj}: {blad}")
            continue
        conn.execute(f"UPDATE wizyty SET foto_{rodzaj} = ? WHERE id = ?", (sciezka, wizyta_id))
    return uwagi


def zapisz_wizyte(conn, dane: dict, uzytkownik: dict) -> tuple[int, list[str]]:
    d = waliduj(conn, dane, uzytkownik)
    kto = uzytkownik["nazwa"]
    vat = platnik_vat(conn, d["data"][:7])
    with transakcja(conn):
        if d["rezerwacja_id"]:
            rez = wiersz(conn,"SELECT * FROM rezerwacje WHERE id=?", (d["rezerwacja_id"],))
            if not rez:
                raise BladWizyty("Nie znaleziono rezerwacji.")
            if rez["wizyta_id"] or wartosc(conn,"SELECT id FROM wizyty WHERE rezerwacja_id=?", (rez["id"],)):
                raise BladWizyty("Ta rezerwacja została już rozliczona.")
            if rez["status"] != STATUS_ZAPLANOWANA:
                raise BladWizyty("Ta rezerwacja jest odwołana lub oznaczona jako nieobecność. Przywróć ją w kalendarzu "
                                 "albo rozlicz wizytę bez rezerwacji.")
            if not uzytkownik.get("czy_wlasciciel") and int(rez["pracownik_id"]) != int(uzytkownik["id"]):
                raise BladWizyty("To rezerwacja innej fryzjerki. Przenieś ją na siebie w kalendarzu albo poproś "
                                 "właścicielkę o rozliczenie.")
        klient_id = None if d["anonimowy"] else zapisz_klienta(conn, d["telefon"], d["imie"], d["nazwisko"], kto)
        kursor = conn.execute(
            "INSERT INTO wizyty (id, data, godzina, czas_min, pracownik_id, klient_id, anonimowy, imie, nazwisko, telefon, "
            "rezerwacja_id, uwagi, platnosc, kwota_gotowka, kwota_karta, kwota_blik, suma_damskie, suma_meskie, "
            "suma_sprzedaz, platnik_vat, utworzono, utworzyl) VALUES "
            "((SELECT COALESCE(MAX(id),0)+1 FROM (SELECT id FROM wizyty UNION ALL SELECT id FROM wizyty_archiwalne)),"
            " ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (d["data"], d["godzina"], d["czas_min"], d["pracownik_id"], klient_id, d["anonimowy"], d["imie"],
             d["nazwisko"], d["telefon"], d["rezerwacja_id"], d["uwagi"], d["platnosc"], d["kwoty"]["gotowka"],
             d["kwoty"]["karta"], d["kwoty"]["blik"], d["suma_damskie"], d["suma_meskie"], d["suma_sprzedaz"],
             1 if vat else 0, teraz_tekst(), kto),
        )
        wid = kursor.lastrowid
        _zapisz_uslugi(conn, wid, d["uslugi"])
        ponad_stan = magazyn.ostrzezenia_stanu(conn, d["materialy"], d["sprzedaz"])
        k_mat, k_spr = _wydaj_pozycje(conn, wid, d, vat, kto)
        conn.execute("UPDATE wizyty SET koszt_materialow = ?, koszt_sprzedanych = ? WHERE id = ?", (k_mat, k_spr, wid))
        if d["rezerwacja_id"]:
            conn.execute(
                "UPDATE rezerwacje SET status = ?, wizyta_id = ?, zmieniono = ? WHERE id = ?",
                (STATUS_ROZLICZONA, wid, teraz_tekst(), d["rezerwacja_id"]),
            )
        uwagi = ponad_stan + _obsluz_zdjecia(conn, wid, d, klient_id, dane, kto)
        zapisz_historie(conn, kto, "wizyta", wid, "Rozliczono wizytę",
                        {"klient": f"{d['imie']} {d['nazwisko']}".strip(), "razem": d["razem"],
                         "platnosc": d["platnosc"]})
        from .wynagrodzenia import sprawdz_salda
        try:
            sprawdz_salda(conn)
        except ValueError as blad:
            raise BladWizyty(str(blad)) from blad
    return wid, uwagi


def pobierz(conn, wizyta_id) -> dict | None:
    w = wiersz(
        conn,
        "SELECT w.*, p.nazwa AS pracownik, p.kolor AS kolor FROM wizyty w JOIN pracownicy p ON p.id = w.pracownik_id "
        "WHERE w.id = ?",
        (int(wizyta_id),),
    )
    if not w:
        return None
    w["uslugi"] = wiersze(conn, "SELECT * FROM wizyty_uslugi WHERE wizyta_id = ? ORDER BY kolejnosc", (w["id"],))
    w["materialy"] = wiersze(conn, "SELECT * FROM wizyty_materialy WHERE wizyta_id = ? ORDER BY id", (w["id"],))
    w["sprzedaz"] = wiersze(conn, "SELECT * FROM wizyty_sprzedaz WHERE wizyta_id = ? ORDER BY id", (w["id"],))
    w["razem"] = kwota(w["suma_damskie"] + w["suma_meskie"] + w["suma_sprzedaz"])
    return w


def aktualizuj_wizyte(conn, wizyta_id: int, dane: dict, uzytkownik: dict) -> list[str]:
    stara = pobierz(conn, wizyta_id)
    if not stara:
        raise BladWizyty("Nie znaleziono wizyty – mogła zostać usunięta.")
    mozna, powod = uprawnienia_edycji(conn, stara, uzytkownik)
    if not mozna:
        raise BladWizyty(powod)
    dane = dict(dane)
    dane.setdefault("data", stara["data"])
    dane.setdefault("rezerwacja_id", stara["rezerwacja_id"])
    if not uzytkownik.get("admin"):
        dane["data"] = stara["data"]
    if dane["data"][:7] != stara["data"][:7]:
        raise BladWizyty("Wizytę można przenieść tylko na dzień z tego samego miesiąca.")
    d = waliduj(conn, dane, uzytkownik, wizyta_id=stara["id"])
    kto = uzytkownik["nazwa"]
    vat = platnik_vat(conn, d["data"][:7])
    with transakcja(conn):
        ponad_stan = magazyn.ostrzezenia_stanu(conn, d["materialy"], d["sprzedaz"], stara["id"])
        def pozycje(lista, klucze):
            return sorted(tuple(x.get(k) for k in klucze) for x in lista)
        zmiana_mag = (pozycje(stara["materialy"],("produkt_id","ilosc")) != pozycje(d["materialy"],("produkt_id","ilosc")) or
                      pozycje(stara["sprzedaz"],("produkt_id","ilosc")) != pozycje(d["sprzedaz"],("produkt_id","ilosc")))
        if zmiana_mag:
            magazyn.cofnij_wydania_wizyty(conn, stara["id"], kto)
            conn.execute("DELETE FROM wizyty_materialy WHERE wizyta_id = ?", (stara["id"],))
            conn.execute("DELETE FROM wizyty_sprzedaz WHERE wizyta_id = ?", (stara["id"],))
        klient_id = None if d["anonimowy"] else zapisz_klienta(conn, d["telefon"], d["imie"], d["nazwisko"], kto)
        conn.execute(
            "UPDATE wizyty SET data = ?, godzina = ?, czas_min = ?, pracownik_id = ?, klient_id = ?, anonimowy = ?, "
            "imie = ?, nazwisko = ?, telefon = ?, uwagi = ?, platnosc = ?, kwota_gotowka = ?, kwota_karta = ?, "
            "kwota_blik = ?, suma_damskie = ?, suma_meskie = ?, suma_sprzedaz = ?, platnik_vat = ?, zmieniono = ? "
            "WHERE id = ?",
            (d["data"], d["godzina"], d["czas_min"], d["pracownik_id"], klient_id, d["anonimowy"], d["imie"],
             d["nazwisko"], d["telefon"], d["uwagi"], d["platnosc"], d["kwoty"]["gotowka"], d["kwoty"]["karta"],
             d["kwoty"]["blik"], d["suma_damskie"], d["suma_meskie"], d["suma_sprzedaz"], 1 if vat else 0,
             teraz_tekst(), stara["id"]),
        )
        _zapisz_uslugi(conn, stara["id"], d["uslugi"])
        if zmiana_mag:
            k_mat, k_spr = _wydaj_pozycje(conn, stara["id"], d, vat, kto)
        else:
            k_mat,k_spr = stara["koszt_materialow"],stara["koszt_sprzedanych"]
            for old,new in zip(sorted(stara["sprzedaz"],key=lambda x:(x["produkt_id"],x["ilosc"])),
                               sorted(d["sprzedaz"],key=lambda x:(x["produkt_id"],x["ilosc"]))):
                conn.execute("UPDATE wizyty_sprzedaz SET cena=?,wartosc=? WHERE id=?", (new["cena"],new["wartosc"],old["id"]))
        conn.execute("UPDATE wizyty SET koszt_materialow = ?, koszt_sprzedanych = ? WHERE id = ?",
                     (k_mat, k_spr, stara["id"]))
        if d["anonimowy"]:
            for rodzaj in ("przed", "po"):
                usun_zdjecie(stara[f"foto_{rodzaj}"])
            conn.execute("UPDATE wizyty SET foto_przed = NULL, foto_po = NULL WHERE id = ?", (stara["id"],))
        for rodzaj in dane.get("usun_zdjecia") or []:
            if rodzaj in ("przed", "po"):
                usun_zdjecie(stara[f"foto_{rodzaj}"])
                conn.execute(f"UPDATE wizyty SET foto_{rodzaj} = NULL WHERE id = ?", (stara["id"],))
        uwagi = ponad_stan + _obsluz_zdjecia(conn, stara["id"], d, klient_id, dane, kto)
        zapisz_historie(conn, kto, "wizyta", stara["id"], "Poprawiono rozliczenie wizyty",
                        {"przed": stara["razem"], "po": d["razem"], "platnosc_przed": stara["platnosc"],
                         "platnosc_po": d["platnosc"], "powod": (dane.get("powod_zmiany") or "").strip()})
        if czy_miesiac_zamkniety(conn, d["data"][:7]):
            uwagi.append("Ten miesiąc był już zamknięty – w Rozliczeniu miesiąca użyj przycisku Przelicz ponownie.")
        from .wynagrodzenia import sprawdz_salda
        try:
            sprawdz_salda(conn)
        except ValueError as blad:
            raise BladWizyty(str(blad)) from blad
    return uwagi


def usun_wizyte(conn, wizyta_id: int, powod: str, uzytkownik: dict) -> None:
    w = pobierz(conn, wizyta_id)
    if not w:
        raise BladWizyty("Nie znaleziono wizyty.")
    mozna, przyczyna = uprawnienia_edycji(conn, w, uzytkownik)
    if not mozna:
        raise BladWizyty(przyczyna)
    if not (powod or "").strip():
        raise BladWizyty("Podaj powód usunięcia rozliczenia.")
    kto = uzytkownik["nazwa"]
    with transakcja(conn):
        magazyn.cofnij_wydania_wizyty(conn, w["id"], kto)
        conn.execute(
            "UPDATE rezerwacje SET status = ?, wizyta_id = NULL, zmieniono = ? WHERE wizyta_id = ? OR id = ?",
            (STATUS_ZAPLANOWANA, teraz_tekst(), w["id"], w["rezerwacja_id"] or 0),
        )
        conn.execute("UPDATE ruchy_magazynu SET wizyta_id = NULL WHERE wizyta_id = ?", (w["id"],))
        conn.execute("DELETE FROM wizyty WHERE id = ?", (w["id"],))
        from .wynagrodzenia import sprawdz_salda
        try:
            sprawdz_salda(conn)
        except ValueError as blad:
            raise BladWizyty(str(blad)) from blad
        zapisz_historie(conn, kto, "wizyta", w["id"], "Usunięto rozliczenie wizyty",
                        {"powod": powod.strip(), "data": w["data"], "klient": f"{w['imie']} {w['nazwisko']}".strip(),
                         "razem": w["razem"], "platnosc": w["platnosc"], "pracownik": w["pracownik"]})
    for rodzaj in ("przed", "po"):
        usun_zdjecie(w[f"foto_{rodzaj}"])


def wizyty_zakresu(conn, od: str, do: str, pracownik_id=None) -> list[dict]:
    sql = (
        "SELECT w.*, p.nazwa AS pracownik, p.kolor AS kolor, "
        "(SELECT group_concat(nazwa, ' + ') FROM (SELECT nazwa FROM wizyty_uslugi WHERE wizyta_id = w.id "
        "ORDER BY kolejnosc)) AS uslugi_opis FROM wizyty w JOIN pracownicy p ON p.id = w.pracownik_id "
        "WHERE w.data BETWEEN ? AND ?"
    )
    parametry = [od, do]
    if pracownik_id:
        sql += " AND w.pracownik_id = ?"
        parametry.append(int(pracownik_id))
    wynik = wiersze(conn, sql + " ORDER BY w.data, w.godzina, w.id", tuple(parametry))
    for w in wynik:
        w["razem"] = kwota(w["suma_damskie"] + w["suma_meskie"] + w["suma_sprzedaz"])
    return wynik


def sumy_platnosci(wizyty: list[dict]) -> dict:
    return {
        "gotowka": kwota(sum(w["kwota_gotowka"] for w in wizyty)),
        "karta": kwota(sum(w["kwota_karta"] for w in wizyty)),
        "blik": kwota(sum(w["kwota_blik"] for w in wizyty)),
        "razem": kwota(sum(w["razem"] for w in wizyty)),
        "liczba": len(wizyty),
    }


def domyslna_stawka_sprzedazy(conn) -> float:
    return stawka_produktow(conn)
