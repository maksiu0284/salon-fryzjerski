import difflib
import copy
import math
from decimal import Decimal, InvalidOperation
import hashlib
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field

from ..baza import transakcja, wartosc, wiersz, wiersze, zapisz_historie
from ..konfiguracja import KATEGORIA_FAKTURY_MATERIALY
from ..narzedzia import data_iso, kwota, liczba, teraz_tekst
from . import magazyn
from .koszty import dokument_istnieje, klucz_faktury, dodaj_koszt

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
    xml: bytes = b""

    @property
    def korekta(self) -> bool:
        return self.rodzaj.upper().startswith("KOR")

    @property
    def suma_pozycji_brutto(self) -> float:
        return kwota(sum((Decimal(str(p.wartosc_brutto)) for p in self.pozycje), Decimal(0)))

    @property
    def roznica_brutto(self) -> float:
        return kwota(Decimal(str(self.kwota_brutto)) - Decimal(str(self.suma_pozycji_brutto)))

    @property
    def wymaga_weryfikacji(self) -> bool:
        return not self.korekta and abs(self.roznica_brutto) > 0.02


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
    tekst = _tekst(element,nazwa).replace(",",".")
    if not tekst:
        return 0.0
    try:
        value=Decimal(tekst)
        if not value.is_finite():
            raise InvalidOperation()
        return float(value)
    except InvalidOperation:
        raise BladFaktury(f"Nieprawidłowa liczba w polu XML {nazwa}.") from None


class _Deklaracja(Exception):
    pass


def _bez_deklaracji(dane: bytes):
    """Odrzuca DOCTYPE i encje niezależnie od kodowania pliku, potem zwykłe wczytanie."""
    from xml.parsers import expat

    def odrzuc(*_):
        raise _Deklaracja()
    kontrola = expat.ParserCreate()
    kontrola.StartDoctypeDeclHandler = odrzuc
    kontrola.EntityDeclHandler = odrzuc
    try:
        kontrola.Parse(dane, True)
    except expat.ExpatError as blad:
        raise ET.ParseError(str(blad)) from None
    return ET.fromstring(dane)


def czytaj_fakture(dane: bytes, nazwa_pliku: str = "") -> Faktura:
    if not dane:
        raise BladFaktury("Plik jest pusty.")
    if len(dane) > MAKS_ROZMIAR_XML:
        raise BladFaktury("Plik jest za duży jak na fakturę XML.")
    if b"<!DOCTYPE" in dane[:2048].upper() or b"<!ENTITY" in dane.upper():
        raise BladFaktury("Plik zawiera niedozwolone deklaracje XML.")
    try:
        korzen = _bez_deklaracji(dane)
    except _Deklaracja:
        raise BladFaktury("Plik zawiera niedozwolone deklaracje XML.") from None
    except ET.ParseError as blad:
        raise BladFaktury(f"To nie jest poprawny plik XML ({blad}).") from None
    if _lokalna(korzen.tag) != "Faktura":
        raise BladFaktury("To nie jest faktura w strukturze KSeF (brak elementu Faktura).")
    fa = _dziecko(korzen, "Fa")
    if fa is None:
        raise BladFaktury("W pliku brakuje sekcji Fa z danymi faktury.")
    f = Faktura()
    f.xml = dane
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
            ilosc=_liczba(w, "P_8B") if _dziecko(w,"P_8B") is not None else 1.0,
            cena_netto=_liczba(w, "P_9A"),
            cena_brutto=_liczba(w, "P_9B"),
            wartosc_netto=_liczba(w, "P_11"),
            wartosc_brutto=_liczba(w, "P_11A"),
            stawka=_tekst(w, "P_12", domyslny="23"),
            stan_przed=_tekst(w, "StanPrzed") == "1",
        )
        _uzupelnij(p,_dziecko(w,"P_11") is not None,_dziecko(w,"P_11A") is not None)
        f.pozycje.append(p)
    if not f.pozycje:
        raise BladFaktury("Faktura nie zawiera pozycji (FaWiersz).")
    if not f.kwota_netto:
        znak = lambda p: -1 if p.stan_przed else 1
        f.kwota_netto = sum(znak(p) * p.wartosc_netto for p in f.pozycje)
    if _dziecko(fa,"P_15") is None:
        znak = lambda p: -1 if p.stan_przed else 1
        f.kwota_brutto = sum(znak(p) * p.wartosc_brutto for p in f.pozycje)
    f.kwota_netto, f.kwota_brutto = kwota(f.kwota_netto), kwota(f.kwota_brutto)
    if len({p.nr for p in f.pozycje}) != len(f.pozycje):
        raise BladFaktury("Powtórzone numery wierszy wymagają osobnego uzgodnienia dokumentu. Ten wariant XML nie jest obsługiwany.")
    if f.rodzaj not in ("VAT","UPR","KOR"):
        raise BladFaktury("Ten wariant faktury (np. zaliczkowy lub rozliczeniowy) nie jest obsługiwany. Nie zapisano kosztu.")
    if not f.korekta:
        roznica=kwota(f.kwota_brutto-sum(p.wartosc_brutto for p in f.pozycje))
        # Większa różnica otwiera podgląd; blokada zapisu jest w przyjmij().
        # Zachowujemy dotychczasową obsługę różnicy do dwóch groszy.
        if roznica and abs(roznica)<=0.02:
            p=f.pozycje[-1]
            p.wartosc_brutto=kwota(p.wartosc_brutto+roznica)
            if p.ilosc:
                p.cena_brutto=p.wartosc_brutto/p.ilosc
    if not f.kwota_vat:
        f.kwota_vat = kwota(f.kwota_brutto - f.kwota_netto)
    return f


def _uzupelnij(p: Pozycja, ma_netto=False, ma_brutto=False) -> None:
    mnoznik = 1 + p.stawka_liczba / 100
    if not ma_netto:
        p.wartosc_netto = p.cena_netto * p.ilosc if p.cena_netto else (p.wartosc_brutto or p.cena_brutto * p.ilosc) / mnoznik
    if not ma_brutto:
        p.wartosc_brutto = p.wartosc_netto * mnoznik if ma_netto else (
            p.cena_brutto * p.ilosc if p.cena_brutto else p.wartosc_netto * mnoznik)
    p.wartosc_netto, p.wartosc_brutto = kwota(p.wartosc_netto), kwota(p.wartosc_brutto)
    if p.ilosc:
        p.cena_netto = p.wartosc_netto/p.ilosc
        p.cena_brutto = p.wartosc_brutto/p.ilosc


def czy_przyjeta(conn, f: Faktura) -> dict | None:
    if f.numer and (f.nip_sprzedawcy or f.sprzedawca):
        d = dokument_istnieje(conn,klucz_hurtowni(f),f.numer,f.numer_ksef)
        if not d and f.sprzedawca:
            d = dokument_istnieje(conn,f.sprzedawca,f.numer,f.numer_ksef)
        if d:
            return d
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
    f = copy.deepcopy(f)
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


def _kwota_weryfikacji(value, opis: str) -> float:
    tekst = str(value if value is not None else "").strip().replace(" ", "").replace("\u00a0", "").replace(",", ".")
    try:
        d = Decimal(tekst)
        if not d.is_finite() or abs(d) > Decimal("1000000000000"):
            raise InvalidOperation()
        return kwota(d)
    except (InvalidOperation, ValueError):
        raise BladFaktury(f"Podaj prawidłową kwotę: {opis}.") from None


def zweryfikuj_brutto(f: Faktura, decyzje: dict, weryfikacja: dict | None):
    """Bez zapisu i bez mutowania oryginału; powtarzalne dla podglądu i zatwierdzenia."""
    if not weryfikacja:
        if f.wymaga_weryfikacji:
            raise BladFaktury("Kwoty wymagają weryfikacji właścicielki. Wybierz tryb, podaj uzasadnienie i potwierdź uzgodnienie.")
        return f, None
    if f.korekta:
        raise BladFaktury("Korektę rozlicz w osobnej sekcji uzgodnienia korekty.")
    if not weryfikacja.get("potwierdzono"):
        raise BladFaktury("Potwierdź ręczne uzgodnienie kwot faktury.")
    powod = str(weryfikacja.get("powod") or "").strip()
    if not powod:
        raise BladFaktury("Podaj uzasadnienie ręcznego uzgodnienia kwot.")
    tryb = weryfikacja.get("tryb")
    if tryb not in ("pozycje", "koszt"):
        raise BladFaktury("Wybierz tryb ręcznej weryfikacji.")
    if not math.isfinite(f.kwota_brutto) or f.kwota_brutto < 0:
        raise BladFaktury("Nieprawidłowa pełna kwota brutto. Ujemny koszt wymaga faktury korygującej.")
    raport = {"tryb": tryb, "powod": powod, "pelna_kwota_brutto": f.kwota_brutto,
              "suma_pozycji_przed": f.suma_pozycji_brutto, "roznica_przed": f.roznica_brutto,
              "pozycje": [], "poza_pozycjami": 0.0}
    f = copy.deepcopy(f)
    if tryb == "koszt":
        if any(d.get("produkt_id") not in (None, "", "pomin") for d in decyzje.values()):
            raise BladFaktury("Tryb „Tylko koszt” wymaga pominięcia wszystkich produktów w magazynie.")
        return f, raport
    wartosci = weryfikacja.get("wartosci") or {}
    for p in f.pozycje:
        val = _kwota_weryfikacji(wartosci.get(p.nr), f"brutto pozycji {p.nr}")
        d = decyzje.get(p.nr) or {}
        if d.get("produkt_id") not in (None, "", "pomin"):
            if val < 0 or not math.isfinite(p.ilosc) or p.ilosc <= 0:
                raise BladFaktury(f"Pozycja {p.nr} przyjmowana do magazynu musi mieć dodatnią ilość i nieujemną wartość brutto.")
        raport["pozycje"].append({"nr": p.nr, "nazwa": p.nazwa, "brutto_przed": p.wartosc_brutto,
                                 "brutto_po": val, "produkt_id": d.get("produkt_id") or "pomin",
                                 "przelicznik": d.get("przelicznik") or 1})
        p.wartosc_brutto = val
        p.cena_brutto = val / p.ilosc if p.ilosc else 0.0
    poza = _kwota_weryfikacji(weryfikacja.get("poza_pozycjami", "0"), "kwota poza pozycjami")
    raport["poza_pozycjami"] = poza
    raport["suma_pozycji_po"] = f.suma_pozycji_brutto
    saldo = kwota(Decimal(str(f.kwota_brutto)) - Decimal(str(f.suma_pozycji_brutto)) - Decimal(str(poza)))
    if saldo:
        raise BladFaktury(f"Po uzgodnieniu pozostaje różnica {saldo:.2f} zł. Popraw wartości pozycji lub wyjaśnioną kwotę poza pozycjami.")
    return f, raport


def przyjmij(conn, f: Faktura, decyzje: dict[int, dict], kto: str, *,
             kategoria=KATEGORIA_FAKTURY_MATERIALY, pierwotna_id=None, uzgodniono=False, powiaz=False,
             weryfikacja=None) -> dict:
    f, weryfikacja_raport = zweryfikuj_brutto(f, decyzje, weryfikacja)
    if f.waluta and f.waluta.upper() != "PLN":
        raise BladFaktury(f"Faktura jest w walucie {f.waluta}. Program przyjmuje faktury w złotych.")
    if not data_iso(f.data):
        raise BladFaktury("Faktura musi mieć poprawną datę dokumentu.")
    try:
        key = klucz_faktury(klucz_hurtowni(f),f.numer)
    except ValueError as e:
        raise BladFaktury(str(e)) from e
    hurtownia = klucz_hurtowni(f)
    przyjete, pominiete, wydane = 0, 0, 0
    dokument = f.numer_ksef or f.numer
    with transakcja(conn):
        istnieje = czy_przyjeta(conn,f)
        if istnieje and (istnieje["magazyn_przyjety"] or not powiaz or f.korekta):
            raise BladFaktury("Ta faktura została już zapisana. Nie dodano jej drugi raz.")
        if istnieje:
            koszt = wiersz(conn,"SELECT * FROM koszty WHERE id=? AND anulowany=0", (istnieje["koszt_id"],))
            if not koszt or kwota(koszt["kwota"]) != f.kwota_brutto or koszt["data"] != f.data:
                raise BladFaktury("Istniejący koszt różni się kwotą/datą lub brakuje powiązania. Uzgodnij go w kreatorze.")
            did = istnieje["id"]
        else:
            did = conn.execute("INSERT INTO dokumenty_zakupu(numer_ksef,numer,nip_sprzedawcy,sprzedawca,data,rodzaj,"
                               "kwota_netto,kwota_brutto,skrot,przyjeto,klucz,oryginal_xml,pierwotna_id)"
                               " VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                               (f.numer_ksef or None,f.numer,f.nip_sprzedawcy,f.sprzedawca,f.data,f.rodzaj,
                                f.kwota_netto,f.kwota_brutto,f.skrot or None,teraz_tekst(),key,f.xml,pierwotna_id)).lastrowid
            try:
                dodaj_koszt(conn,f.data,kategoria,f"{'Korekta' if f.korekta else 'Faktura'} {f.numer} · {f.sprzedawca}",
                            f.kwota_brutto,kto,zrodlo="KSeF",korekta=f.korekta,dokument_id=did)
            except ValueError as e:
                raise BladFaktury(str(e)) from e
        if f.korekta:
            pierwotna = wiersz(conn,"SELECT * FROM dokumenty_zakupu WHERE id=?", (pierwotna_id,))
            if not uzgodniono or not pierwotna or pierwotna["id"] == did:
                raise BladFaktury("Wskaż fakturę pierwotną i potwierdź uzgodnienie korekty.")
            if klucz_hurtowni(f).strip().casefold() != (pierwotna["nip_sprzedawcy"] or pierwotna["sprzedawca"]).strip().casefold():
                raise BladFaktury("Korekta i dokument pierwotny muszą mieć tego samego wystawcę.")
            zmienione_partie = set()
            for nr,d in decyzje.items():
                if d.get("produkt_id") in (None,"","pomin"):
                    pominiete += 1
                    continue
                partia = wiersz(conn,"SELECT * FROM partie WHERE id=? AND dokument_id=?",
                               (int(liczba(d.get("partia_id"))),int(pierwotna_id)))
                if not partia or partia["produkt_id"] != int(d["produkt_id"]):
                    raise BladFaktury("Wybierz właściwą partię faktury pierwotnej dla każdej korekty magazynowej.")
                if partia["id"] in zmienione_partie:
                    raise BladFaktury("Tę samą partię można uzgodnić tylko w jednej pozycji korekty; pozostałe pomiń.")
                zmienione_partie.add(partia["id"])
                delta = liczba(d.get("zmiana_ilosci"))
                cena = liczba(d.get("cena_po"),partia["cena_brutto"])
                if not all(math.isfinite(v) for v in (delta,cena)) or cena < 0:
                    raise BladFaktury("Podaj prawidłową zmianę ilości i nieujemną cenę brutto.")
                if partia["pozostalo"] + delta < -1e-8 or partia["ilosc"] + delta < -1e-8:
                    raise BladFaktury("Zwrot przekracza pozostałą ilość wskazanej partii.")
                conn.execute("UPDATE partie SET ilosc=ilosc+?,pozostalo=pozostalo+?,cena_brutto=? WHERE id=?",
                             (delta,delta,cena,partia["id"]))
                conn.execute("INSERT INTO ruchy_magazynu(czas,produkt_id,partia_id,ilosc,cena_netto,cena_brutto,"
                             "typ,opis,uzytkownik) VALUES(?,?,?,?,?,?,?,?,?)",
                             (teraz_tekst(),partia["produkt_id"],partia["id"],delta,cena,cena,"korekta faktury",
                              f"Korekta {f.numer}; poprzednia cena {partia['cena_brutto']}",kto))
                przyjete += int(delta >= 0); wydane += int(delta < 0)
            conn.execute("UPDATE dokumenty_zakupu SET magazyn_przyjety=1 WHERE id=?", (did,))
            zapisz_historie(conn,kto,"faktura",did,"Uzgodniona korekta",{"pierwotna":pierwotna_id,"decyzje":decyzje,"brutto":f.kwota_brutto})
            return {"przyjete":przyjete,"pominiete":pominiete,"wydane":wydane}
        for p in _roznice(f):
            d = decyzje.get(p.nr) or {}
            produkt_id = int(liczba(d.get("produkt_id"))) if d.get("produkt_id") not in (None, "", "pomin") else None
            if not produkt_id:
                pominiete += 1
                continue
            przelicznik = liczba(d.get("przelicznik"), 1.0)
            if not math.isfinite(przelicznik) or przelicznik <= 0:
                raise BladFaktury("Przelicznik musi być dodatnią, skończoną liczbą.")
            ilosc = p.ilosc * przelicznik
            if abs(ilosc) < 1e-9:
                continue
            cena_n = abs(p.wartosc_netto / ilosc) if ilosc else 0.0
            cena_b = abs(p.wartosc_brutto / ilosc) if ilosc else 0.0
            if ilosc > 0:
                partia_id = magazyn.przyjmij_partie(conn, produkt_id, ilosc, cena_n, cena_b, p.stawka_liczba, f.data or None,
                                        f.sprzedawca, dokument, "Dostawa", kto)
                conn.execute("UPDATE partie SET dokument_id=? WHERE id=?", (did,partia_id))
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
        conn.execute("UPDATE dokumenty_zakupu SET magazyn_przyjety=1,oryginal_xml=?,numer_ksef=?,skrot=? WHERE id=?",
                     (f.xml,f.numer_ksef or None,f.skrot or None,did))
        if f.nip_sprzedawcy and not wartosc(conn, "SELECT 1 FROM hurtownie WHERE nip = ? OR nazwa = ?",
                                             (f.nip_sprzedawcy, f.sprzedawca)):
            conn.execute("INSERT OR IGNORE INTO hurtownie (nazwa, nip) VALUES (?, ?)", (f.sprzedawca, f.nip_sprzedawcy))
        zapisz_historie(conn, kto, "faktura", None, "Przyjęto fakturę KSeF",
                        {"numer": f.numer, "ksef": f.numer_ksef, "brutto": f.kwota_brutto, "pozycje": przyjete})
        if weryfikacja_raport:
            zapisz_historie(conn, kto, "faktura", did, "Ręczna weryfikacja kwot brutto", weryfikacja_raport)
    return {"przyjete": przyjete, "pominiete": pominiete, "wydane": wydane}


def lista_dokumentow(conn, limit: int = 50) -> list[dict]:
    return wiersze(conn, "SELECT * FROM dokumenty_zakupu ORDER BY id DESC LIMIT ?", (limit,))


def lista_mapowan(conn) -> list[dict]:
    return wiersze(conn, "SELECT m.*, p.nazwa AS produkt FROM mapowanie_nazw m JOIN produkty p ON p.id = m.produkt_id "
                         "ORDER BY m.hurtownia, m.nazwa_faktury")


def usun_mapowanie(conn, mapowanie_id: int) -> None:
    conn.execute("DELETE FROM mapowanie_nazw WHERE id = ?", (int(mapowanie_id),))
