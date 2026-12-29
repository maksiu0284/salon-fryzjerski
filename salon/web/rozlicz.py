from fastapi import APIRouter, Depends, Request
from starlette.datastructures import UploadFile

from ..baza import wiersze
from ..konfiguracja import (
    MAKS_WIELKOSC_PLIKU, PLATNOSC_BLIK, PLATNOSC_DZIELONA, PLATNOSC_GOTOWKA, PLATNOSC_KARTA, RODZAJ_DAMSKA,
    RODZAJ_MESKA, STATUS_ZAPLANOWANA,
)
from ..logika import klienci, magazyn, pracownicy, rezerwacje, wizyty
from ..narzedzia import dzisiaj, liczba, teraz, zl
from .wspolne import baza, komunikat, przekieruj, strona, wymagaj

trasy = APIRouter()
PLATNOSCI = [
    (PLATNOSC_GOTOWKA, "got", "Gotówka"),
    (PLATNOSC_KARTA, "karta", "Karta"),
    (PLATNOSC_BLIK, "tel", "BLIK"),
    (PLATNOSC_DZIELONA, "wiecej", "Dzielona"),
]


def _lista(f: dict, klucz: str) -> list:
    wartosc = f.get(klucz)
    if wartosc is None:
        return []
    return wartosc if isinstance(wartosc, list) else [wartosc]


async def _odczytaj(request: Request) -> tuple[dict, dict]:
    surowe = await request.form()
    pola, zdjecia = {}, {}
    for klucz in surowe.keys():
        wartosci = surowe.getlist(klucz)
        if klucz in ("foto_przed", "foto_po"):
            plik = wartosci[-1]
            if isinstance(plik, UploadFile) and plik.filename:
                tresc = await plik.read(MAKS_WIELKOSC_PLIKU + 1)
                if tresc:
                    zdjecia[klucz[5:]] = tresc
            continue
        wartosci = [w for w in wartosci if not isinstance(w, UploadFile)]
        if klucz.endswith("[]"):
            pola[klucz[:-2]] = wartosci
        elif wartosci:
            pola[klucz] = wartosci[-1]
    return pola, zdjecia


def _dane_z_formularza(f: dict, zdjecia: dict) -> dict:
    uslugi = []
    for i, nazwa in enumerate(_lista(f, "uslugi_nazwa")):
        def z(klucz, domyslna=""):
            lista = _lista(f, klucz)
            return lista[i] if i < len(lista) else domyslna
        uslugi.append({"usluga_id": z("uslugi_id") or None, "nazwa": nazwa, "rodzaj": z("uslugi_rodzaj"),
                       "cena": z("uslugi_cena", "0"), "czas_min": z("uslugi_czas", "0")})
    materialy = [{"produkt_id": pid, "ilosc": il} for pid, il in zip(_lista(f, "mat_id"), _lista(f, "mat_ilosc"))]
    sprzedaz = [{"produkt_id": pid, "ilosc": il, "cena": c}
                for pid, il, c in zip(_lista(f, "spr_id"), _lista(f, "spr_ilosc"), _lista(f, "spr_cena"))]
    return {
        "anonimowy": bool(f.get("anonimowy")),
        "data": f.get("data"), "godzina": f.get("godzina"), "pracownik_id": f.get("pracownik_id"),
        "imie": f.get("imie", ""), "nazwisko": f.get("nazwisko", ""), "telefon": f.get("telefon", ""),
        "uwagi": f.get("uwagi", ""), "rezerwacja_id": f.get("rezerwacja_id") or None,
        "uslugi": uslugi, "materialy": materialy, "sprzedaz": sprzedaz,
        "platnosc": f.get("platnosc") or PLATNOSC_GOTOWKA,
        "kwota_gotowka": f.get("kwota_gotowka"), "kwota_karta": f.get("kwota_karta"),
        "kwota_blik": f.get("kwota_blik"),
        "zgoda_zdjecia": bool(f.get("zgoda_zdjecia")), "sposob_zgody": f.get("sposob_zgody") or "Ustnie w salonie",
        "zdjecia": zdjecia, "usun_zdjecia": _lista(f, "usun_zdjecia"),
        "powod_zmiany": f.get("powod_zmiany", ""),
    }


def _uzupelnij_pozycje(conn, dane: dict, wizyta_id=None) -> dict:
    produkty = {p["id"]: p for p in magazyn.lista_produktow(conn, tylko_aktywne=False)}
    juz = magazyn.zuzycie_wizyty(conn, wizyta_id)
    for lista in ("materialy", "sprzedaz"):
        for poz in dane.get(lista) or []:
            p = produkty.get(int(liczba(poz.get("produkt_id"))))
            poz["nazwa"] = p["nazwa"] if p else poz.get("nazwa", "?")
            poz["jednostka"] = p["jednostka"] if p else "szt."
            poz["stan"] = p["stan"] if p else 0
            poz["dostepne"] = round(liczba(poz["stan"]) + juz.get(p["id"] if p else 0, 0.0), 6)
            if lista == "sprzedaz" and poz.get("cena") in (None, ""):
                poz["cena"] = p["cena_sprzedazy"] if p else 0
    return dane


def _kontekst(conn, uzytkownik: dict, dane: dict, wizyta=None, blad: str = "") -> dict:
    produkty = magazyn.lista_produktow(conn)
    juz = magazyn.zuzycie_wizyty(conn, wizyta["id"] if wizyta else None)
    for p in produkty:
        p["dostepne"] = round(p["stan"] + juz.get(p["id"], 0.0), 6)
    k = None if dane.get("anonimowy") else klienci.znajdz_po_telefonie(conn, dane.get("telefon"))
    return {
        "uzytkownik": uzytkownik, "dane": _uzupelnij_pozycje(conn, dane, wizyta["id"] if wizyta else None),
        "wizyta": wizyta, "blad": blad,
        "zespol": pracownicy.lista_pracownikow(conn), "kategorie": pracownicy.uslugi_wg_kategorii(conn),
        "najczestsze": pracownicy.najczestsze_uslugi(conn, dane.get("pracownik_id") or uzytkownik["id"]),
        "materialy": [p for p in produkty if not p["do_sprzedazy"] or p["pojemnosc"] > 1],
        "do_sprzedazy": [p for p in produkty if p["do_sprzedazy"]],
        "platnosci": PLATNOSCI, "dzis": dzisiaj().isoformat(), "klient": k,
        "rodzaje": (RODZAJ_DAMSKA, RODZAJ_MESKA), "zgody": klienci.ZGODY,
    }


def _dane_z_rezerwacji(conn, r: dict) -> dict:
    cennik = {u["id"]: u for u in pracownicy.lista_uslug(conn, tylko_aktywne=False)}
    uslugi = []
    for u in r["uslugi"]:
        c = cennik.get(u["usluga_id"]) or {}
        uslugi.append({"usluga_id": u["usluga_id"], "nazwa": u["nazwa"], "rodzaj": c.get("rodzaj", RODZAJ_DAMSKA),
                       "cena": u["cena"], "czas_min": u["czas_min"]})
    return {
        "rezerwacja_id": r["id"], "data": r["data"] if r["data"] <= dzisiaj().isoformat() else dzisiaj().isoformat(),
        "godzina": r["godzina"], "pracownik_id": r["pracownik_id"], "imie": r["imie"], "nazwisko": r["nazwisko"],
        "telefon": r["telefon"], "uwagi": "", "uslugi": uslugi, "materialy": [], "sprzedaz": [],
        "platnosc": PLATNOSC_GOTOWKA, "anonimowy": False, "notatki_rezerwacji": r["notatki"],
    }


def _dane_z_wizyty(w: dict) -> dict:
    return {
        "rezerwacja_id": w["rezerwacja_id"], "data": w["data"], "godzina": w["godzina"],
        "pracownik_id": w["pracownik_id"], "imie": "" if w["anonimowy"] else w["imie"],
        "nazwisko": w["nazwisko"], "telefon": w["telefon"], "uwagi": w["uwagi"], "anonimowy": bool(w["anonimowy"]),
        "uslugi": [dict(u) for u in w["uslugi"]],
        "materialy": [{"produkt_id": m["produkt_id"], "ilosc": m["ilosc"]} for m in w["materialy"] if m["produkt_id"]],
        "sprzedaz": [{"produkt_id": s["produkt_id"], "ilosc": s["ilosc"], "cena": s["cena"]}
                     for s in w["sprzedaz"] if s["produkt_id"]],
        "platnosc": w["platnosc"], "kwota_gotowka": w["kwota_gotowka"], "kwota_karta": w["kwota_karta"],
        "kwota_blik": w["kwota_blik"],
    }


def _lista_dnia(conn, uzytkownik: dict) -> dict:
    dzis = dzisiaj().isoformat()
    pracownik_id = None if uzytkownik["czy_wlasciciel"] else uzytkownik["id"]
    do_rozliczenia = [r for r in rezerwacje.rezerwacje_zakresu(conn, dzis, dzis, pracownik_id)
                      if r["status"] == STATUS_ZAPLANOWANA]
    rozliczone = wizyty.wizyty_zakresu(conn, dzis, dzis, pracownik_id)
    return {"do_rozliczenia": do_rozliczenia, "rozliczone": rozliczone,
            "sumy": wizyty.sumy_platnosci(rozliczone) if uzytkownik["admin"] else None}


@trasy.get("/rozlicz")
async def rozlicz(request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn)
    q = request.query_params
    if q.get("rezerwacja"):
        r = rezerwacje.pobierz(conn, int(liczba(q.get("rezerwacja"))))
        if not r:
            komunikat(request, "Nie znaleziono rezerwacji – mogła zostać usunięta.", "blad")
            return przekieruj("/rozlicz")
        if r["status"] != STATUS_ZAPLANOWANA:
            komunikat(request, "Ta rezerwacja jest już rozliczona lub oznaczona jako nieobecność.", "info")
            return przekieruj(f"/wizyta/{r['wizyta_id']}" if r["wizyta_id"] else f"/kalendarz?d={r['data']}")
        dane = _dane_z_rezerwacji(conn, r)
        return strona(request, "rozlicz.html", conn, _kontekst(conn, uzytkownik, dane))
    if q.get("nowa"):
        dane = {"data": dzisiaj().isoformat(), "godzina": teraz().strftime("%H:%M"), "pracownik_id": uzytkownik["id"],
                "uslugi": [], "materialy": [], "sprzedaz": [], "platnosc": PLATNOSC_GOTOWKA}
        return strona(request, "rozlicz.html", conn, _kontekst(conn, uzytkownik, dane))
    return strona(request, "rozlicz_lista.html", conn, {"uzytkownik": uzytkownik, **_lista_dnia(conn, uzytkownik)})


@trasy.post("/rozlicz")
async def zapisz_rozliczenie(request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn)
    pola, zdjecia = await _odczytaj(request)
    dane = _dane_z_formularza(pola, zdjecia)
    try:
        wid, uwagi = wizyty.zapisz_wizyte(conn, dane, uzytkownik)
    except (wizyty.BladWizyty, magazyn.BladMagazynu) as blad:
        dane["zdjecia"] = {}
        tekst = str(blad) + (" Zdjęcia trzeba wybrać ponownie." if zdjecia else "")
        return strona(request, "rozlicz.html", conn, _kontekst(conn, uzytkownik, dane, blad=tekst), kod=422)
    w = wizyty.pobierz(conn, wid)
    komunikat(request, f"Rozliczono wizytę: {w['imie']} {w['nazwisko']}".strip() + f", razem {zl(w['razem'])}.")
    for u in uwagi:
        komunikat(request, u, "info")
    return przekieruj(f"/kalendarz?d={w['data']}")


@trasy.get("/wizyta/{wid}")
async def wizyta(wid: int, request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn)
    w = wizyty.pobierz(conn, wid)
    if not w or (not uzytkownik["czy_wlasciciel"] and w["pracownik_id"] != uzytkownik["id"]):
        komunikat(request, "Nie znaleziono wizyty albo nie masz do niej dostępu.", "blad")
        return przekieruj("/rozlicz")
    mozna, powod = wizyty.uprawnienia_edycji(conn, w, uzytkownik)
    historia = wiersze(conn, "SELECT * FROM historia_zmian WHERE obiekt = 'wizyta' AND obiekt_id = ? ORDER BY id DESC",
                       (wid,)) if uzytkownik["admin"] else []
    return strona(request, "wizyta.html", conn, {"uzytkownik": uzytkownik, "w": w, "mozna": mozna, "powod": powod,
                                                  "historia": historia})


@trasy.get("/wizyta/{wid}/edycja")
async def edycja_wizyty(wid: int, request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn)
    w = wizyty.pobierz(conn, wid)
    if not w:
        komunikat(request, "Nie znaleziono wizyty.", "blad")
        return przekieruj("/rozlicz")
    mozna, powod = wizyty.uprawnienia_edycji(conn, w, uzytkownik)
    if not mozna:
        komunikat(request, powod, "blad")
        return przekieruj(f"/wizyta/{wid}")
    return strona(request, "rozlicz.html", conn, _kontekst(conn, uzytkownik, _dane_z_wizyty(w), wizyta=w))


@trasy.post("/wizyta/{wid}/edycja")
async def zapisz_edycje_wizyty(wid: int, request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn)
    w = wizyty.pobierz(conn, wid)
    if not w:
        komunikat(request, "Nie znaleziono wizyty.", "blad")
        return przekieruj("/rozlicz")
    pola, zdjecia = await _odczytaj(request)
    dane = _dane_z_formularza(pola, zdjecia)
    try:
        uwagi = wizyty.aktualizuj_wizyte(conn, wid, dane, uzytkownik)
    except (wizyty.BladWizyty, magazyn.BladMagazynu) as blad:
        dane["zdjecia"] = {}
        return strona(request, "rozlicz.html", conn, _kontekst(conn, uzytkownik, dane, wizyta=w, blad=str(blad)), kod=422)
    komunikat(request, "Zapisano poprawione rozliczenie.")
    for u in uwagi:
        komunikat(request, u, "info")
    return przekieruj(f"/wizyta/{wid}")


@trasy.post("/wizyta/{wid}/usun")
async def usun_wizyte(wid: int, request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn)
    pola, _ = await _odczytaj(request)
    w = wizyty.pobierz(conn, wid)
    powod = (pola.get("powod") or "").strip()
    if powod == "inny":
        powod = (pola.get("powod_opis") or "").strip()
    try:
        wizyty.usun_wizyte(conn, wid, powod, uzytkownik)
    except wizyty.BladWizyty as blad:
        komunikat(request, str(blad), "blad")
        return przekieruj(f"/wizyta/{wid}")
    komunikat(request, "Usunięto rozliczenie. Materiały wróciły do magazynu, a rezerwacja znów jest do rozliczenia.")
    return przekieruj(f"/kalendarz?d={w['data'] if w else ''}")
