import re
import secrets
import time
from pathlib import Path

from fastapi import APIRouter, Depends, Request

from ..baza import ustawienia, wiersze
from ..konfiguracja import JEDNOSTKI, KATEGORIA_FAKTURY_MATERIALY, KATEGORIE_KOSZTOW, katalog_danych
from ..logika import ksef, magazyn
from ..logika.koszty import dodaj_koszt
from ..logika.magazyn import BladMagazynu
from ..logika.podatek import platnik_vat
from ..narzedzia import data_iso, dzisiaj, liczba
from .wspolne import baza, formularz, komunikat, liczba_calkowita, pobranie, przekieruj, strona, wymagaj

trasy = APIRouter()
ZAKLADKI = [("stany", "Stany"), ("dostawa", "Dostawa"), ("ksef", "Faktura KSeF"), ("zamowienie", "Do zamówienia"),
            ("hurtownie", "Hurtownie"), ("import", "Import listy")]
TOKEN = re.compile(r"^[A-Za-z0-9_-]{16,64}$")
STAWKI_VAT = [23, 8, 5, 0]


def katalog_importu() -> Path:
    katalog = katalog_danych() / "import_faktur"
    katalog.mkdir(parents=True, exist_ok=True)
    return katalog


def _sprzatnij_import() -> None:
    for plik in list(katalog_importu().glob("*.xml")) + list(katalog_importu().glob("*.nazwa")):
        try:
            if time.time() - plik.stat().st_mtime > 24 * 3600:
                plik.unlink()
        except OSError:
            pass


@trasy.get("/magazyn")
async def widok(request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn)
    k = request.query_params.get("k") or "stany"
    if k not in dict(ZAKLADKI) or (k != "stany" and not uzytkownik["admin"]):
        k = "stany"
    vat = platnik_vat(conn)
    fraza = (request.query_params.get("q") or "").strip()
    produkty = magazyn.lista_produktow(conn)
    kontekst = {"uzytkownik": uzytkownik, "zakladki": ZAKLADKI, "k": k, "vat": vat, "produkty": produkty,
                "fraza": fraza, "jednostki": JEDNOSTKI, "stawki": STAWKI_VAT, "dzis": dzisiaj().isoformat()}
    if k == "stany":
        if fraza:
            kontekst["produkty"] = [p for p in produkty if fraza.lower() in p["nazwa"].lower()]
        kontekst["niskie"] = len(magazyn.do_zamowienia(conn))
        if uzytkownik["admin"]:
            kontekst["wartosc"] = magazyn.wartosc_magazynu(conn, vat)
    elif k == "dostawa":
        kontekst.update({"hurtownie": magazyn.lista_hurtowni(conn),
                         "wybrany": liczba_calkowita(request.query_params.get("p"))})
    elif k == "ksef":
        kontekst.update({"dokumenty": ksef.lista_dokumentow(conn), "mapowania": ksef.lista_mapowan(conn)})
    elif k == "zamowienie":
        nazwa = ustawienia(conn).get("nazwa_salonu", "")
        kontekst.update({"pozycje": magazyn.pozycje_zamowienia(conn), "naglowek": magazyn.naglowek_zamowienia(nazwa),
                         "tekst": magazyn.tekst_zamowienia(conn, nazwa)})
    elif k == "hurtownie":
        kontekst["hurtownie"] = magazyn.lista_hurtowni(conn)
    return strona(request, "magazyn.html", conn, kontekst)


@trasy.get("/magazyn/produkt/{produkt_id}")
async def produkt(produkt_id: int, request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn)
    try:
        p = magazyn.produkt(conn, produkt_id)
    except BladMagazynu as blad:
        komunikat(request, str(blad), "blad")
        return przekieruj("/magazyn")
    p["stan"] = magazyn.stan(conn, produkt_id)
    kontekst = {"uzytkownik": uzytkownik, "p": p, "jednostki": JEDNOSTKI, "stawki": STAWKI_VAT,
                "vat": platnik_vat(conn)}
    if uzytkownik["admin"]:
        kontekst.update({"partie": magazyn.partie_produktu(conn, produkt_id),
                         "ruchy": magazyn.ruchy_produktu(conn, produkt_id, 60)})
    return strona(request, "produkt.html", conn, kontekst)


@trasy.get("/magazyn/nowy")
async def nowy(request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn, wlascicielka=True)
    return strona(request, "produkt.html", conn, {"uzytkownik": uzytkownik, "p": None, "jednostki": JEDNOSTKI,
                                                   "stawki": STAWKI_VAT, "vat": platnik_vat(conn)})


@trasy.post("/magazyn/produkt")
async def zapisz(request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn, wlascicielka=True)
    f = await formularz(request)
    produkt_id = liczba_calkowita(f.get("id")) or None
    try:
        nowy_id = magazyn.zapisz_produkt(conn, f, uzytkownik["nazwa"], produkt_id)
        komunikat(request, "Zapisano produkt.")
        return przekieruj(f"/magazyn/produkt/{nowy_id}")
    except BladMagazynu as blad:
        komunikat(request, str(blad), "blad")
        return przekieruj(f"/magazyn/produkt/{produkt_id}" if produkt_id else "/magazyn/nowy")


@trasy.post("/magazyn/produkt/{produkt_id}/usun")
async def usun(produkt_id: int, request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn, wlascicielka=True)
    try:
        komunikat(request, magazyn.usun_produkt(conn, produkt_id, uzytkownik["nazwa"]))
    except BladMagazynu as blad:
        komunikat(request, str(blad), "blad")
    return przekieruj("/magazyn")


@trasy.post("/magazyn/produkt/{produkt_id}/korekta")
async def korekta(produkt_id: int, request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn, wlascicielka=True)
    f = await formularz(request)
    if str(f.get("stan", "")).strip() == "":
        komunikat(request, "Podaj stan po przeliczeniu.", "blad")
        return przekieruj(f"/magazyn/produkt/{produkt_id}")
    try:
        roznica = magazyn.korekta_stanu(conn, produkt_id, liczba(f.get("stan")), uzytkownik["nazwa"])
        komunikat(request, f"Skorygowano stan o {roznica:+g} {magazyn.produkt(conn, produkt_id)['jednostka']}."
                  if roznica else "Stan się zgadza – bez zmian.")
    except BladMagazynu as blad:
        komunikat(request, str(blad), "blad")
    return przekieruj(f"/magazyn/produkt/{produkt_id}")


@trasy.post("/magazyn/dostawa")
async def dostawa(request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn, wlascicielka=True)
    f = await formularz(request)
    try:
        p = magazyn.produkt(conn, liczba_calkowita(f.get("produkt_id")))
        opakowan = liczba(f.get("opakowan"))
        if opakowan <= 0:
            raise BladMagazynu("Podaj liczbę opakowań większą od zera.")
        pojemnosc = liczba(p["pojemnosc"], 1.0) or 1.0
        stawka = liczba(f.get("stawka_vat"), liczba(p["stawka_vat"], 23.0))
        cena = liczba(f.get("cena"))
        if cena < 0:
            raise BladMagazynu("Cena nie może być ujemna.")
        cena_n, cena_b = cena / pojemnosc, cena / pojemnosc
        magazyn.przyjmij_partie(conn, p["id"], opakowan * pojemnosc, cena_n, cena_b, stawka,
                                data_iso(f.get("data")) or None, (f.get("hurtownia") or "").strip(),
                                (f.get("dokument") or "").strip(), "Dostawa", uzytkownik["nazwa"])
        komunikat(request, f"Przyjęto {opakowan:g} op. – {p['nazwa']}.")
        komunikat(request, "Dostawa nie tworzy kosztu. Fakturę wpisz raz w Finansach albo zaimportuj z KSeF.", "info")
    except (BladMagazynu, ValueError) as blad:
        komunikat(request, str(blad), "blad")
    return przekieruj("/magazyn?k=dostawa")


@trasy.post("/magazyn/ksef")
async def ksef_wczytaj(request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn, wlascicielka=True)
    dane = await request.form()
    plik = dane.get("plik")
    if not plik or not getattr(plik, "filename", ""):
        komunikat(request, "Wybierz plik XML faktury pobranej z KSeF.", "blad")
        return przekieruj("/magazyn?k=ksef")
    tresc = await plik.read(ksef.MAKS_ROZMIAR_XML + 1)
    try:
        f = ksef.czytaj_fakture(tresc, plik.filename)
    except ksef.BladFaktury as blad:
        komunikat(request, str(blad), "blad")
        return przekieruj("/magazyn?k=ksef")
    _sprzatnij_import()
    token = secrets.token_urlsafe(18)
    (katalog_importu() / f"{token}.xml").write_bytes(tresc)
    (katalog_importu() / f"{token}.nazwa").write_text(plik.filename, encoding="utf-8")
    return przekieruj(f"/magazyn/ksef/{token}")


def _wczytaj_import(token: str):
    if not TOKEN.match(token or ""):
        return None
    plik = katalog_importu() / f"{token}.xml"
    if not plik.exists():
        return None
    nazwa = katalog_importu() / f"{token}.nazwa"
    return ksef.czytaj_fakture(plik.read_bytes(), nazwa.read_text(encoding="utf-8") if nazwa.exists() else "")


def _usun_import(token: str) -> None:
    for rozszerzenie in (".xml", ".nazwa"):
        (katalog_importu() / f"{token}{rozszerzenie}").unlink(missing_ok=True)


@trasy.get("/magazyn/ksef/{token}")
async def ksef_podglad(token: str, request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn, wlascicielka=True)
    try:
        f = _wczytaj_import(token)
    except ksef.BladFaktury as blad:
        komunikat(request, str(blad), "blad")
        f = None
    if not f:
        komunikat(request, "Podgląd faktury wygasł. Wczytaj plik ponownie.", "info")
        return przekieruj("/magazyn?k=ksef")
    return _pokaz_fakture(request, conn, uzytkownik, f, token)


def _pokaz_fakture(request, conn, uzytkownik, f, token, dane=None):
    ksef.zaproponuj(conn, f)
    return strona(request, "faktura.html", conn, {
        "uzytkownik": uzytkownik, "f": f, "token": token, "dane_importu": dane or {},
        "przyjeta": ksef.czy_przyjeta(conn, f),
        "produkty": magazyn.lista_produktow(conn), "vat": platnik_vat(conn, (f.data or dzisiaj().isoformat())[:7]),
        "kategorie": KATEGORIE_KOSZTOW,
        "dokumenty": wiersze(conn,"SELECT * FROM dokumenty_zakupu ORDER BY data DESC"),
        "partie_korekty": wiersze(conn,"SELECT b.*,p.nazwa FROM partie b JOIN produkty p ON p.id=b.produkt_id WHERE b.dokument_id IS NOT NULL ORDER BY b.id"),
    })


@trasy.post("/magazyn/ksef/{token}")
async def ksef_przyjmij(token: str, request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn, wlascicielka=True)
    dane = await formularz(request)
    if dane.get("anuluj"):
        _usun_import(token)
        komunikat(request, "Anulowano import faktury.", "info")
        return przekieruj("/magazyn?k=ksef")
    f = None
    try:
        f = _wczytaj_import(token)
        if not f:
            komunikat(request, "Podgląd faktury wygasł. Wczytaj plik ponownie.", "info")
            return przekieruj("/magazyn?k=ksef")
        if dane.get("wroc_do_faktury"):
            dane.pop("potwierdz_podglad", None)
            dane.pop("wroc_do_faktury", None)
            return _pokaz_fakture(request, conn, uzytkownik, f, token, dane)
        decyzje = {}
        for p in f.pozycje:
            decyzje[p.nr] = {"produkt_id": dane.get(f"produkt_{p.nr}") or "pomin",
                             "przelicznik": dane.get(f"przelicznik_{p.nr}") or 1,
                             "zapamietaj": bool(dane.get(f"zapamietaj_{p.nr}"))}
            decyzje[p.nr].update({k:dane.get(f"{k}_{p.nr}") for k in ("partia_id","zmiana_ilosci","cena_po")})
        weryfikacja = None
        if dane.get("weryfikacja_brutto") or f.wymaga_weryfikacji:
            weryfikacja = {
                "potwierdzono": dane.get("weryfikacja_brutto") == "1",
                "tryb": dane.get("weryfikacja_tryb"),
                "powod": dane.get("weryfikacja_powod"),
                "poza_pozycjami": dane.get("weryfikacja_poza", "0"),
                "wartosci": {p.nr: dane.get(f"brutto_{p.nr}") for p in f.pozycje},
            }
        def zapisz():
            return ksef.przyjmij(conn, f, decyzje, uzytkownik["nazwa"],
                                kategoria=dane.get("kategoria"),pierwotna_id=dane.get("pierwotna_id") or None,
                                uzgodniono=bool(dane.get("uzgodniono")),powiaz=bool(dane.get("powiaz")),
                                weryfikacja=weryfikacja)
        if not dane.get("potwierdz_podglad"):
            from ..logika.podglad import zapisu
            zmiany=zapisu(conn,zapisz)
            return strona(request,"podglad_zmian.html",conn,{"uzytkownik":uzytkownik,
                          "tytul":f"Dokument {f.numer}: koszt brutto {f.kwota_brutto:.2f} zł",
                          "dane":dane,"zmiany":zmiany,"akcja":f"/magazyn/ksef/{token}","powrot":f"/magazyn/ksef/{token}",
                          "weryfikacja_faktury": ksef.zweryfikuj_brutto(f,decyzje,weryfikacja)[1],
                          "powrot_do_faktury": True})
        wynik = zapisz()
    except (ksef.BladFaktury, BladMagazynu, ValueError) as blad:
        komunikat(request, str(blad), "blad")
        if f:
            return _pokaz_fakture(request, conn, uzytkownik, f, token, dane)
        return przekieruj(f"/magazyn/ksef/{token}")
    _usun_import(token)
    tekst = f"Przyjęto fakturę {f.numer}: {wynik['przyjete']} pozycji na stan"
    if wynik["wydane"]:
        tekst += f", {wynik['wydane']} zmniejszeń z korekty"
    if wynik["pominiete"]:
        tekst += f", {wynik['pominiete']} pominięto"
    komunikat(request, tekst + ". Koszt dopisano w Finansach.")
    return przekieruj("/magazyn?k=ksef")


@trasy.post("/magazyn/mapowanie/{mapowanie_id}/usun")
async def mapowanie_usun(mapowanie_id: int, request: Request, conn=Depends(baza)):
    wymagaj(request, conn, wlascicielka=True)
    ksef.usun_mapowanie(conn, mapowanie_id)
    komunikat(request, "Usunięto zapamiętane dopasowanie.")
    return przekieruj("/magazyn?k=ksef#mapowania")


@trasy.post("/magazyn/hurtownia")
async def hurtownia(request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn, wlascicielka=True)
    f = await formularz(request)
    try:
        if f.get("usun"):
            magazyn.usun_hurtownie(conn, liczba_calkowita(f["usun"]), uzytkownik["nazwa"])
            komunikat(request, "Usunięto hurtownię.")
        else:
            magazyn.zapisz_hurtownie(conn, f.get("nazwa", ""), f.get("nip", ""), uzytkownik["nazwa"],
                                     liczba_calkowita(f.get("id")) or None)
            komunikat(request, "Zapisano hurtownię.")
    except BladMagazynu as blad:
        komunikat(request, str(blad), "blad")
    return przekieruj("/magazyn?k=hurtownie")


@trasy.post("/magazyn/import")
async def import_listy(request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn, wlascicielka=True)
    f = await formularz(request)
    dodane, bledy = magazyn.import_zbiorczy(conn, f.get("tekst", ""), uzytkownik["nazwa"])
    komunikat(request, f"Zapisano {dodane} produktów.")
    for b in bledy[:3]:
        komunikat(request, b, "blad")
    return przekieruj("/magazyn?k=import" if bledy else "/magazyn")


@trasy.get("/magazyn/zamowienie.txt")
async def zamowienie_txt(request: Request, conn=Depends(baza)):
    wymagaj(request, conn, wlascicielka=True)
    q = request.query_params
    wybor = None
    if q.get("wybor"):
        wybor = {}
        for pid in q.getlist("p"):
            nr = liczba_calkowita(pid)
            if nr > 0:
                wybor[nr] = max(0, min(9999, liczba_calkowita(q.get(f"op_{nr}"), 1)))
    tekst = magazyn.tekst_zamowienia(conn, ustawienia(conn).get("nazwa_salonu", ""), wybor) or "Brak pozycji do zamówienia."
    return pobranie(tekst.encode("utf-8"), f"zamowienie_{dzisiaj().isoformat()}.txt", "text/plain; charset=utf-8")
