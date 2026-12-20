import re
from datetime import date, timedelta

from fastapi import APIRouter, Depends, Request

from ..konfiguracja import KATEGORIE_KOSZTOW
from ..logika import koszty, rozliczenia
from ..logika.podatek import platnik_vat
from ..narzedzia import data_iso, dzisiaj, liczba, zakres_miesiaca
from .wspolne import baza, formularz, komunikat, przekieruj, strona, wymagaj

trasy = APIRouter()
ZAKLADKI = [("kasa", "Kasa dnia"), ("koszty", "Koszty"), ("raport", "Raport okresu"), ("uslugi", "Opłacalność usług"),
            ("miesiace", "Podsumowania")]
MIESIAC = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


def _okres(request: Request) -> tuple[str, str]:
    dzis = dzisiaj()
    od = data_iso(request.query_params.get("od")) or dzis.replace(day=1).isoformat()
    do = data_iso(request.query_params.get("do")) or dzis.isoformat()
    if do < od:
        od, do = do, od
    return od, do


@trasy.get("/finanse")
async def finanse(request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn, wlascicielka=True)
    k = request.query_params.get("k") or "kasa"
    if k not in dict(ZAKLADKI):
        k = "kasa"
    dzis = dzisiaj()
    kontekst = {"uzytkownik": uzytkownik, "zakladki": ZAKLADKI, "k": k, "dzis": dzis.isoformat()}
    if k == "kasa":
        dzien = data_iso(request.query_params.get("d")) or dzis.isoformat()
        d = date.fromisoformat(dzien)
        kontekst.update({"dzien": dzien, "r": rozliczenia.raport_dzienny(conn, dzien),
                         "poprzedni": (d - timedelta(days=1)).isoformat(), "nastepny": (d + timedelta(days=1)).isoformat()})
    elif k == "koszty":
        miesiac = request.query_params.get("m") or dzis.isoformat()[:7]
        if not MIESIAC.match(miesiac):
            miesiac = dzis.isoformat()[:7]
        od, do = zakres_miesiaca(miesiac)
        lista = koszty.koszty_zakresu(conn, od, do)
        vat = platnik_vat(conn, miesiac)
        sumy = {}
        for pozycja in lista:
            sumy[pozycja["kategoria"]] = sumy.get(pozycja["kategoria"], 0.0) + liczba(
                pozycja["kwota_netto"] if vat and liczba(pozycja["kwota_netto"]) else pozycja["kwota"])
        kontekst.update({"miesiac": miesiac, "koszty": lista, "kategorie": KATEGORIE_KOSZTOW, "sumy": sumy, "vat": vat,
                         "zamkniety": bool(rozliczenia.zamkniecie(conn, miesiac)),
                         "miesiace": _ostatnie_miesiace(dzis, 15)})
    elif k in ("raport", "uslugi"):
        od, do = _okres(request)
        kontekst.update({"od": od, "do": do, "r": rozliczenia.raport_okresu(conn, od, do,
                                                                            od[:7] if od[:7] == do[:7] else None)})
    else:
        biezacy = dzis.isoformat()[:7]
        kontekst.update({"zamkniecia": rozliczenia.lista_zamkniec(conn), "biezacy": biezacy,
                         "zamkniecie_biezacego": rozliczenia.zamkniecie(conn, biezacy),
                         "stan": rozliczenia.stan_przycisku_zamkniecia(conn)})
    return strona(request, "finanse.html", conn, kontekst)


def _ostatnie_miesiace(dzis: date, ile: int) -> list[str]:
    wynik, rok, mies = [], dzis.year, dzis.month
    for _ in range(ile):
        wynik.append(f"{rok:04d}-{mies:02d}")
        mies -= 1
        if mies == 0:
            rok, mies = rok - 1, 12
    return wynik


@trasy.post("/finanse/koszt")
async def dodaj_koszt(request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn, wlascicielka=True)
    f = await formularz(request)
    miesiac = (data_iso(f.get("data")) or dzisiaj().isoformat())[:7]
    try:
        koszty.dodaj_koszt(conn, f.get("data", ""), f.get("kategoria", ""), f.get("opis", ""), f.get("kwota"),
                           uzytkownik["nazwa"], faktura=bool(f.get("faktura")),numer=f.get("numer",""),
                           wystawca=f.get("wystawca",""),numer_ksef=f.get("numer_ksef",""))
        komunikat(request, "Dodano koszt.")
        if rozliczenia.zamkniecie(conn, miesiac):
            komunikat(request, "Ten miesiąc jest już podsumowany – przelicz go ponownie, aby uwzględnić koszt.", "info")
    except ValueError as blad:
        komunikat(request, str(blad), "blad")
    return przekieruj(f"/finanse?k=koszty&m={miesiac}")


@trasy.post("/finanse/koszt/{koszt_id}/usun")
async def usun_koszt(koszt_id: int, request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn, wlascicielka=True)
    f = await formularz(request)
    try:
        koszty.usun_koszt(conn, koszt_id, uzytkownik["nazwa"])
        komunikat(request, "Usunięto koszt.")
    except ValueError as blad:
        komunikat(request, str(blad), "blad")
    return przekieruj(f"/finanse?k=koszty&m={f.get('miesiac', '')}")
