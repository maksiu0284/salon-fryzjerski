import difflib
import hashlib
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field

from ..baza import transakcja, wartosc, wiersz, wiersze, zapisz_historie
from ..konfiguracja import KATEGORIA_FAKTURY_MATERIALY
from ..narzedzia import data_iso, kwota, liczba, teraz_tekst
from . import magazyn

WZOR_NUMERU_KSEF = re.compile(r"\d{10}-\d{8}-[0-9A-F]{12}-[0-9A-F]{2}", re.IGNORECASE)
MAKS_ROZMIAR_XML = 5 * 1024 * 1024


class BladFaktury(ValueError):
    pass


@dataclass
class Pozycja:
    nr: int
    nazwa: str
    indeks: str = ""
    gtin: str = ""
    jednostka: str = ""
    ilosc: float = 0.0
    cena_netto: float = 0.0
    cena_brutto: float = 0.0
    wartosc_netto: float = 0.0
    wartosc_brutto: float = 0.0
    stawka: str = "23"
    stan_przed: bool = False
    propozycja_id: int | None = None
    propozycja_nazwa: str = ""
    przelicznik: float = 1.0
    zapamietane: bool = False
    pewnosc: float = 0.0

    @property
    def stawka_liczba(self) -> float:
        return liczba(re.sub(r"[^\d,.]", "", self.stawka), 0.0) if re.match(r"^\d", self.stawka or "") else 0.0


@dataclass
class Faktura:
    numer: str = ""
    numer_ksef: str = ""
    data: str = ""
    rodzaj: str = "VAT"
    waluta: str = "PLN"
    nip_sprzedawcy: str = ""
    sprzedawca: str = ""
    kwota_netto: float = 0.0
    kwota_vat: float = 0.0
    kwota_brutto: float = 0.0
    skrot: str = ""
    pozycje: list[Pozycja] = field(default_factory=list)

    @property
    def korekta(self) -> bool:
        return self.rodzaj.upper().startswith("KOR")


def _lokalna(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _dziecko(element, *sciezka):
    for nazwa in sciezka:
        if element is None:
            return None
        element = next((e for e in element if _lokalna(e.tag) == nazwa), None)
    return element


def _tekst(element, *sciezka, domyslny: str = "") -> str:
    e = _dziecko(element, *sciezka)
    return (e.text or "").strip() if e is not None and e.text else domyslny


def _liczba(element, nazwa: str) -> float:
    return liczba(_tekst(element, nazwa).replace(",", "."), 0.0)


def czytaj_fakture(dane: bytes, nazwa_pliku: str = "") -> Faktura:
    if not dane:
        raise BladFaktury("Plik jest pusty.")
    if len(dane) > MAKS_ROZMIAR_XML:
        raise BladFaktury("Plik jest za duży jak na fakturę XML.")
    if b"<!DOCTYPE" in dane[:2048].upper() or b"<!ENTITY" in dane.upper():
        raise BladFaktury("Plik zawiera niedozwolone deklaracje XML.")
    try:
        korzen = ET.fromstring(dane)
    except ET.ParseError as blad:
        raise BladFaktury(f"To nie jest poprawny plik XML ({blad}).") from None
    if _lokalna(korzen.tag) != "Faktura":
        raise BladFaktury("To nie jest faktura w strukturze KSeF (brak elementu Faktura).")
    fa = _dziecko(korzen, "Fa")
    if fa is None:
        raise BladFaktury("W pliku brakuje sekcji Fa z danymi faktury.")
    f = Faktura()
    f.skrot = hashlib.sha256(dane).hexdigest()
    f.nip_sprzedawcy = _tekst(korzen, "Podmiot1", "DaneIdentyfikacyjne", "NIP")
    f.sprzedawca = _tekst(korzen, "Podmiot1", "DaneIdentyfikacyjne", "Nazwa") or f.nip_sprzedawcy
    f.numer = _tekst(fa, "P_2")
    f.data = data_iso(_tekst(fa, "P_1")) or ""
    f.rodzaj = _tekst(fa, "RodzajFaktury", domyslny="VAT")
    f.waluta = _tekst(fa, "KodWaluty", domyslny="PLN")
    f.kwota_brutto = _liczba(fa, "P_15")
    trafienie = WZOR_NUMERU_KSEF.search(nazwa_pliku or "")
    f.numer_ksef = trafienie.group(0).upper() if trafienie else ""
    for e in fa:
        nazwa = _lokalna(e.tag)
        if re.fullmatch(r"P_13_\d+[A-Z]?", nazwa):
            f.kwota_netto += liczba((e.text or "").replace(",", "."), 0.0)
        elif re.fullmatch(r"P_14_\d+[A-Z]?", nazwa) and not nazwa.endswith("W"):
            f.kwota_vat += liczba((e.text or "").replace(",", "."), 0.0)
    for nr, w in enumerate((e for e in fa if _lokalna(e.tag) == "FaWiersz"), 1):
        p = Pozycja(
            nr=int(liczba(_tekst(w, "NrWierszaFa"), nr)) or nr,
            nazwa=_tekst(w, "P_7") or f"Pozycja {nr}",
            indeks=_tekst(w, "Indeks"),
            gtin=_tekst(w, "GTIN"),
            jednostka=_tekst(w, "P_8A"),
            ilosc=_liczba(w, "P_8B") or 1.0,
            cena_netto=_liczba(w, "P_9A"),
            cena_brutto=_liczba(w, "P_9B"),
            wartosc_netto=_liczba(w, "P_11"),
            wartosc_brutto=_liczba(w, "P_11A"),
            stawka=_tekst(w, "P_12", domyslny="23"),
            stan_przed=_tekst(w, "StanPrzed") == "1",
        )
        _uzupelnij(p)
        f.pozycje.append(p)
    if not f.pozycje:
        raise BladFaktury("Faktura nie zawiera pozycji (FaWiersz).")
    if not f.kwota_netto:
        znak = lambda p: -1 if p.stan_przed else 1
        f.kwota_netto = sum(znak(p) * p.wartosc_netto for p in f.pozycje)
    if not f.kwota_brutto:
        znak = lambda p: -1 if p.stan_przed else 1
        f.kwota_brutto = sum(znak(p) * p.wartosc_brutto for p in f.pozycje)
    f.kwota_netto, f.kwota_brutto = kwota(f.kwota_netto), kwota(f.kwota_brutto)
    if not f.kwota_vat:
        f.kwota_vat = kwota(f.kwota_brutto - f.kwota_netto)
    return f


def _uzupelnij(p: Pozycja) -> None:
    mnoznik = 1 + p.stawka_liczba / 100
    if not p.wartosc_netto:
        p.wartosc_netto = p.cena_netto * p.ilosc if p.cena_netto else (p.wartosc_brutto or p.cena_brutto * p.ilosc) / mnoznik
    if not p.wartosc_brutto:
        p.wartosc_brutto = p.cena_brutto * p.ilosc if p.cena_brutto else p.wartosc_netto * mnoznik
    p.wartosc_netto, p.wartosc_brutto = kwota(p.wartosc_netto), kwota(p.wartosc_brutto)


def czy_przyjeta(conn, f: Faktura) -> dict | None:
    return wiersz(
        conn,
        "SELECT * FROM dokumenty_zakupu WHERE skrot = ? OR (numer_ksef != '' AND numer_ksef = ?) "
        "OR (numer = ? AND nip_sprzedawcy = ? AND numer != '')",
        (f.skrot, f.numer_ksef or "-", f.numer, f.nip_sprzedawcy),
    )


def klucz_hurtowni(f: Faktura) -> str:
    return f.nip_sprzedawcy or f.sprzedawca


def _uproszczona(tekst: str) -> str:
    return re.sub(r"[^0-9a-ząćęłńóśźż]+", " ", (tekst or "").lower()).strip()


def zaproponuj(conn, f: Faktura) -> None:
    produkty = magazyn.lista_produktow(conn)
    mapa = {(m["nazwa_faktury"], m["hurtownia"]): m for m in wiersze(conn, "SELECT * FROM mapowanie_nazw")}
    hurtownia = klucz_hurtowni(f)
    for p in f.pozycje:
        zapis = mapa.get((p.nazwa, hurtownia)) or mapa.get((p.nazwa, ""))
        if zapis and any(x["id"] == zapis["produkt_id"] for x in produkty):
            p.propozycja_id, p.przelicznik, p.zapamietane, p.pewnosc = zapis["produkt_id"], zapis["przelicznik"], True, 1.0
            continue
        najlepszy, wynik = None, 0.0
        for x in produkty:
            ocena = difflib.SequenceMatcher(None, _uproszczona(p.nazwa), _uproszczona(x["nazwa"])).ratio()
            if p.indeks and p.indeks.lower() in x["nazwa"].lower():
                ocena = max(ocena, 0.9)
            if ocena > wynik:
                najlepszy, wynik = x, ocena
        if najlepszy and wynik >= 0.55:
            p.propozycja_id, p.pewnosc = najlepszy["id"], round(wynik, 2)
            p.przelicznik = liczba(najlepszy["pojemnosc"], 1.0) if najlepszy["jednostka"] != "szt" else 1.0
    nazwy = {x["id"]: x["nazwa"] for x in produkty}
    for p in f.pozycje:
        p.propozycja_nazwa = nazwy.get(p.propozycja_id, "")


def _roznice(f: Faktura) -> list[Pozycja]:
    if not f.korekta:
        return [p for p in f.pozycje if not p.stan_przed]
    przed = {p.nr: p for p in f.pozycje if p.stan_przed}
    wynik = []
    for p in f.pozycje:
        if p.stan_przed:
            continue
        stara = przed.pop(p.nr, None) or next((q for q in list(przed.values()) if q.nazwa == p.nazwa), None)
        if stara and stara.nr in przed:
            przed.pop(stara.nr)
        if stara:
            p.ilosc -= stara.ilosc
            p.wartosc_netto = kwota(p.wartosc_netto - stara.wartosc_netto)
            p.wartosc_brutto = kwota(p.wartosc_brutto - stara.wartosc_brutto)
        wynik.append(p)
    for stara in przed.values():
        stara.ilosc, stara.wartosc_netto, stara.wartosc_brutto = -stara.ilosc, -stara.wartosc_netto, -stara.wartosc_brutto
        stara.stan_przed = False
        wynik.append(stara)
    return wynik


def przyjmij(conn, f: Faktura, decyzje: dict[int, dict], kto: str) -> dict:
    if f.waluta and f.waluta.upper() != "PLN":
        raise BladFaktury(f"Faktura jest w walucie {f.waluta}. Program przyjmuje faktury w złotych.")
    if czy_przyjeta(conn, f):
        raise BladFaktury("Ta faktura została już przyjęta – nie dodaję jej drugi raz.")
    hurtownia = klucz_hurtowni(f)
    przyjete, pominiete, wydane = 0, 0, 0
    dokument = f.numer_ksef or f.numer
    with transakcja(conn):
        for p in _roznice(f):
            d = decyzje.get(p.nr) or {}
            produkt_id = int(liczba(d.get("produkt_id"))) if d.get("produkt_id") not in (None, "", "pomin") else None
            if not produkt_id:
                pominiete += 1
                continue
            przelicznik = liczba(d.get("przelicznik"), 1.0) or 1.0
            ilosc = p.ilosc * przelicznik
            if abs(ilosc) < 1e-9:
                continue
            cena_n = abs(p.wartosc_netto / ilosc) if ilosc else 0.0
            cena_b = abs(p.wartosc_brutto / ilosc) if ilosc else 0.0
            if ilosc > 0:
                magazyn.przyjmij_partie(conn, produkt_id, ilosc, cena_n, cena_b, p.stawka_liczba, f.data or None,
                                        f.sprzedawca, dokument, "Dostawa", kto)
                przyjete += 1
            else:
                magazyn.wydaj(conn, produkt_id, -ilosc, "korekta faktury", uzytkownik=kto, opis=f"Korekta {dokument}")
                wydane += 1
            if d.get("zapamietaj"):
                conn.execute(
                    "INSERT INTO mapowanie_nazw (nazwa_faktury, hurtownia, produkt_id, przelicznik) VALUES (?, ?, ?, ?) "
                    "ON CONFLICT(nazwa_faktury, hurtownia) DO UPDATE SET produkt_id = excluded.produkt_id, "
                    "przelicznik = excluded.przelicznik",
                    (p.nazwa, hurtownia, produkt_id, przelicznik),
                )
        if f.kwota_brutto:
            conn.execute(
                "INSERT INTO koszty (data, kategoria, opis, kwota, kwota_netto, zrodlo, utworzono) "
                "VALUES (?, ?, ?, ?, ?, 'KSeF', ?)",
                (f.data or teraz_tekst()[:10], KATEGORIA_FAKTURY_MATERIALY,
                 f"{'Korekta' if f.korekta else 'Faktura'} {f.numer} – {f.sprzedawca}", f.kwota_brutto, f.kwota_netto,
                 teraz_tekst()),
            )
        conn.execute(
            "INSERT INTO dokumenty_zakupu (numer_ksef, numer, nip_sprzedawcy, sprzedawca, data, rodzaj, kwota_netto, "
            "kwota_brutto, skrot, przyjeto) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (f.numer_ksef or None, f.numer, f.nip_sprzedawcy, f.sprzedawca, f.data, f.rodzaj, f.kwota_netto,
             f.kwota_brutto, f.skrot, teraz_tekst()),
        )
        if f.nip_sprzedawcy and not wartosc(conn, "SELECT 1 FROM hurtownie WHERE nip = ? OR nazwa = ?",
                                             (f.nip_sprzedawcy, f.sprzedawca)):
            conn.execute("INSERT OR IGNORE INTO hurtownie (nazwa, nip) VALUES (?, ?)", (f.sprzedawca, f.nip_sprzedawcy))
        zapisz_historie(conn, kto, "faktura", None, "Przyjęto fakturę KSeF",
                        {"numer": f.numer, "ksef": f.numer_ksef, "brutto": f.kwota_brutto, "pozycje": przyjete})
    return {"przyjete": przyjete, "pominiete": pominiete, "wydane": wydane}


def lista_dokumentow(conn, limit: int = 50) -> list[dict]:
    return wiersze(conn, "SELECT * FROM dokumenty_zakupu ORDER BY id DESC LIMIT ?", (limit,))


def lista_mapowan(conn) -> list[dict]:
    return wiersze(conn, "SELECT m.*, p.nazwa AS produkt FROM mapowanie_nazw m JOIN produkty p ON p.id = m.produkt_id "
                         "ORDER BY m.hurtownia, m.nazwa_faktury")


def usun_mapowanie(conn, mapowanie_id: int) -> None:
    conn.execute("DELETE FROM mapowanie_nazw WHERE id = ?", (int(mapowanie_id),))
