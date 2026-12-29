from fastapi import APIRouter, Depends, Request

from ..konfiguracja import RODZAJE_USLUGI
from ..logika import pracownicy as kadra
from ..logika.pracownicy import BladDanych
from .wspolne import baza, formularz, komunikat, liczba_calkowita, odswiez_odcisk, przekieruj, strona, wymagaj

trasy = APIRouter()
ZAKLADKI = [("zespol", "Zespół"), ("cennik", "Cennik usług")]


@trasy.get("/kadra")
async def widok(request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn, wlascicielka=True)
    k = request.query_params.get("k") if request.query_params.get("k") in dict(ZAKLADKI) else "zespol"
    uslugi = kadra.lista_uslug(conn)
    return strona(request, "kadra.html", conn, {
        "uzytkownik": uzytkownik, "zakladki": ZAKLADKI, "k": k, "zespol": kadra.lista_pracownikow(conn),
        "nieaktywni": [p for p in kadra.lista_pracownikow(conn, False) if not p["aktywny"]],
        "grupy": kadra.uslugi_wg_kategorii(conn), "rodzaje": RODZAJE_USLUGI,
        "kategorie": sorted({u["kategoria"] for u in uslugi}), "liczba_uslug": len(uslugi),
    })


@trasy.post("/kadra/pracownik")
async def pracownik(request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn, wlascicielka=True)
    f = await formularz(request)
    kto = uzytkownik["nazwa"]
    pid = liczba_calkowita(f.get("id"))
    try:
        if not pid:
            kadra.dodaj_pracownika(conn, f.get("nazwa", ""), f.get("pin", ""), kto, False, f.get("podstawa"),
                                   f.get("prowizja_damskie"), f.get("prowizja_meskie"), f.get("prowizja_sprzedaz"))
            komunikat(request, "Dodano pracownika. Przekaż jej PIN osobiście.")
        elif f.get("akcja") == "usun":
            komunikat(request, kadra.usun_pracownika(conn, pid, kto))
        elif f.get("akcja") == "pin":
            kadra.zmien_pin(conn, pid, f.get("pin", ""), kto)
            if pid == uzytkownik["id"]:
                odswiez_odcisk(request, conn)
            komunikat(request, "Zmieniono PIN. Na innych urządzeniach trzeba zalogować się ponownie.")
        else:
            p = kadra.pracownik(conn, pid)
            if not p:
                raise BladDanych("Nie znaleziono pracownika.")
            if (f.get("nazwa") or "").strip() and f["nazwa"].strip() != p["nazwa"].replace(" (Właściciel)", ""):
                kadra.zmien_nazwe(conn, pid, f["nazwa"], kto)
            kadra.zmien_stawki(conn, pid, f.get("podstawa"), f.get("prowizja_damskie"), f.get("prowizja_meskie"),
                               f.get("prowizja_sprzedaz"), kto)
            komunikat(request, "Zapisano zmiany. Nowe stawki obowiązują w niepodsumowanych miesiącach.")
    except BladDanych as blad:
        komunikat(request, str(blad), "blad")
    return przekieruj("/kadra")


@trasy.post("/kadra/usluga")
async def usluga(request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn, wlascicielka=True)
    f = await formularz(request)
    uid = liczba_calkowita(f.get("id")) or None
    try:
        if uid and f.get("akcja") == "usun":
            kadra.usun_usluge(conn, uid, uzytkownik["nazwa"])
            komunikat(request, "Usunięto usługę z cennika.")
        else:
            kadra.zapisz_usluge(conn, f, uzytkownik["nazwa"], uid)
            komunikat(request, "Zapisano usługę.")
    except BladDanych as blad:
        komunikat(request, str(blad), "blad")
    return przekieruj("/kadra?k=cennik")
