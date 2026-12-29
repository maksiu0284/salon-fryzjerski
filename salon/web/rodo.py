from fastapi import APIRouter, Depends, Request

from ..baza import ustawienia
from ..logika import klienci, pdf as dokumenty, rodo
from ..narzedzia import bezpieczna_nazwa_pliku, dzisiaj
from .wspolne import baza, formularz, komunikat, pdf, pobranie, przekieruj, strona, wymagaj

trasy = APIRouter()


def _salon(conn) -> str:
    return ustawienia(conn).get("nazwa_salonu", "")


@trasy.get("/rodo")
async def widok(request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn, wlascicielka=True)
    a = rodo.dane_administratora(conn)
    return strona(request, "rodo.html", conn, {
        "uzytkownik": uzytkownik, "klauzula": rodo.klauzula(conn), "a": a, "nieaktywni": rodo.nieaktywni(conn),
        "brak_danych": not (a["adres"] and a["kontakt"]),
    })


@trasy.get("/rodo/klauzula.pdf")
async def klauzula_pdf(request: Request, conn=Depends(baza)):
    wymagaj(request, conn, wlascicielka=True)
    return pdf(dokumenty.klauzula_informacyjna(rodo.klauzula(conn), _salon(conn)), "klauzula_rodo.pdf")


@trasy.get("/rodo/zgody.pdf")
async def zgody_pdf(request: Request, conn=Depends(baza)):
    wymagaj(request, conn, wlascicielka=True)
    return pdf(dokumenty.formularz_zgod(klienci.ZGODY, _salon(conn)), "formularz_zgod.pdf")


@trasy.get("/klient/{kid}/zgody.pdf")
async def zgody_klienta_pdf(kid: int, request: Request, conn=Depends(baza)):
    wymagaj(request, conn)
    k = klienci.klient(conn, kid)
    if not k or k["anonimizowano"]:
        komunikat(request, "Nie znaleziono klienta.", "blad")
        return przekieruj("/klienci")
    return pdf(dokumenty.formularz_zgod(klienci.ZGODY, _salon(conn), k), f"zgody_{bezpieczna_nazwa_pliku(k['imie'])}.pdf")


@trasy.get("/klient/{kid}/eksport")
async def eksport(kid: int, request: Request, conn=Depends(baza)):
    wymagaj(request, conn, wlascicielka=True)
    try:
        dane = rodo.eksport_klienta(conn, kid)
        paczka = rodo.paczka_eksportu(conn, kid, dokumenty.dane_klienta(dane, _salon(conn)))
    except ValueError as blad:
        komunikat(request, str(blad), "blad")
        return przekieruj("/klienci")
    nazwa = bezpieczna_nazwa_pliku(f"{dane['Klient']['Imię']}_{dane['Klient']['Nazwisko']}")
    return pobranie(paczka, f"dane_{nazwa}_{dzisiaj().isoformat()}.zip", "application/zip")


@trasy.post("/klient/{kid}/anonimizuj")
async def anonimizuj(kid: int, request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn, wlascicielka=True)
    f = await formularz(request)
    powrot = "/rodo" if f.get("powrot") == "rodo" else f"/klient/{kid}"
    if f.get("potwierdzenie", "").strip().upper() != "USUŃ":
        komunikat(request, "Aby usunąć dane, wpisz słowo USUŃ.", "blad")
        return przekieruj(powrot)
    try:
        w = rodo.anonimizuj(conn, kid, uzytkownik["nazwa"])
    except ValueError as blad:
        komunikat(request, str(blad), "blad")
        return przekieruj(powrot)
    komunikat(request, f"Usunięto dane osobowe klienta. Wizyty ({w['wizyty']}) zostały w rozliczeniach bez danych "
                       f"osobowych, odwołano {w['odwolane']} przyszłych rezerwacji, usunięto {w['zdjecia']} zdjęć.")
    return przekieruj("/rodo" if powrot == "/rodo" else "/klienci")


@trasy.post("/rodo/anonimizuj-nieaktywnych")
async def anonimizuj_nieaktywnych(request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn, wlascicielka=True)
    f = await formularz(request)
    wybrani = [int(x) for x in f.get("klienci", []) if str(x).isdigit()]
    if f.get("potwierdzenie", "").strip().upper() != "USUŃ" or not wybrani:
        komunikat(request, "Zaznacz klientów i wpisz słowo USUŃ, aby potwierdzić.", "blad")
        return przekieruj("/rodo#nieaktywni")
    dozwoleni = {k["id"] for k in rodo.nieaktywni(conn)}
    ile = 0
    for kid in wybrani:
        if kid in dozwoleni:
            rodo.anonimizuj(conn, kid, uzytkownik["nazwa"])
            ile += 1
    komunikat(request, f"Zanonimizowano dane {ile} klientów.")
    return przekieruj("/rodo#nieaktywni")


@trasy.post("/klient/{kid}/dane-zdrowotne")
async def dane_zdrowotne(kid: int, request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn)
    f = await formularz(request)
    try:
        klienci.zapisz_dane_zdrowotne(conn, kid, f.get("dane_zdrowotne", ""), uzytkownik["nazwa"])
        komunikat(request, "Zapisano informacje o zdrowiu.")
    except ValueError as blad:
        komunikat(request, str(blad), "blad")
    return przekieruj(f"/klient/{kid}#zdrowie")
