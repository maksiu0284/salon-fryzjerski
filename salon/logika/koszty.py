from ..baza import transakcja, wiersz, wiersze, zapisz_historie
from ..konfiguracja import KATEGORIE_KOSZTOW
from ..narzedzia import data_iso, kwota, liczba, teraz_tekst
from .podatek import netto


def klucz_faktury(wystawca, numer):
    import re, unicodedata
    wystawca = unicodedata.normalize("NFKC", str(wystawca or "")).strip().casefold()
    numer = unicodedata.normalize("NFKC", str(numer or "")).strip().casefold()
    if not wystawca or not numer:
        raise ValueError("Faktura wymaga wystawcy (najlepiej NIP) i numeru.")
    cyfry = re.sub(r"\D", "", wystawca)
    if len(cyfry) == 10:
        wystawca = cyfry
    return wystawca + "|" + numer


def dokument_istnieje(conn, wystawca, numer, numer_ksef=""):
    key = klucz_faktury(wystawca,numer)
    for d in wiersze(conn,"SELECT * FROM dokumenty_zakupu"):
        if d["rodzaj"]=="DUPLIKAT_ARCHIWALNY":
            continue
        if d["klucz"] == key or (numer_ksef and (d["numer_ksef"] or "").upper() == numer_ksef.strip().upper()):
            return d
        for wyst in (d["nip_sprzedawcy"],d["sprzedawca"]):
            if wyst and d["numer"] and klucz_faktury(wyst,d["numer"]) == key:
                return d
    return None


def dodaj_koszt(conn, data: str, kategoria: str, opis: str, kwota_brutto, kto: str, stawka_vat=23.0,
                kwota_netto=None, zrodlo: str = "Ręcznie", *, numer="", wystawca="", numer_ksef="",
                faktura=False, korekta=False, dokument_id=None) -> int:
    dzien = data_iso(data)
    if not dzien:
        raise ValueError("Podaj poprawną datę kosztu.")
    if kategoria not in KATEGORIE_KOSZTOW:
        raise ValueError("Wybierz kategorię z listy.")
    brutto = kwota(liczba(kwota_brutto))
    if brutto <= 0 and not korekta:
        raise ValueError("Kwota musi być większa od zera.")
    wartosc_netto = brutto  # Pole zgodności; model operacyjny jest wyłącznie brutto.
    with transakcja(conn):
        did = dokument_id
        if faktura:
            key = klucz_faktury(wystawca,numer)
            if dokument_istnieje(conn,wystawca,numer,numer_ksef):
                raise ValueError("Ta faktura jest już w Finansach. Nie dodano drugiego kosztu.")
            did = conn.execute("INSERT INTO dokumenty_zakupu(numer,nip_sprzedawcy,sprzedawca,numer_ksef,data,"
                               "kwota_netto,kwota_brutto,klucz,przyjeto) VALUES(?,?,?,?,?,?,?,?,?)",
                               (numer.strip(),wystawca.strip(),wystawca.strip(),numer_ksef.strip() or None,dzien,
                                brutto,brutto,key,teraz_tekst())).lastrowid
        kursor = conn.execute(
            "INSERT INTO koszty (data, kategoria, opis, kwota, kwota_netto, zrodlo, utworzono) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (dzien, kategoria, (opis or "").strip(), brutto, wartosc_netto, zrodlo, teraz_tekst()),
        )
        if did:
            conn.execute("UPDATE koszty SET dokument_id=? WHERE id=?", (did,kursor.lastrowid))
            conn.execute("UPDATE dokumenty_zakupu SET koszt_id=? WHERE id=?", (kursor.lastrowid,did))
        zapisz_historie(conn, kto, "koszt", kursor.lastrowid, "Dodano koszt",
                        {"kategoria": kategoria, "kwota": brutto, "opis": opis})
        return kursor.lastrowid


def usun_koszt(conn, koszt_id: int, kto: str) -> None:
    k = wiersz(conn, "SELECT * FROM koszty WHERE id = ?", (int(koszt_id),))
    if not k:
        raise ValueError("Nie znaleziono kosztu.")
    if k["dokument_id"] or k["zrodlo"] == "KSeF":
        raise ValueError("Koszt pochodzi z faktury. Użyj powiązanej korekty, nie kasuj samego kosztu.")
    with transakcja(conn):
        conn.execute("DELETE FROM koszty WHERE id = ?", (k["id"],))
        zapisz_historie(conn, kto, "koszt", k["id"], "Usunięto koszt", k)


def koszty_zakresu(conn, od: str, do: str) -> list[dict]:
    return wiersze(conn, "SELECT * FROM koszty WHERE anulowany=0 AND data BETWEEN ? AND ? ORDER BY data DESC, id DESC", (od, do))
