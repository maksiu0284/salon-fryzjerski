import calendar
import re
from datetime import date

from fastapi import APIRouter, Depends, Request

from ..logika.pracownicy import BladDanych, grafik_zakresu, lista_pracownikow, usun_grafik, zapisz_grafik
from ..logika.rozliczenia import godzina_zamkniecia_salonu
from ..narzedzia import data_iso, dzisiaj, nazwa_miesiaca, zakres_miesiaca
from .wspolne import baza, formularz, komunikat, przekieruj, strona, wymagaj

trasy = APIRouter()
MIESIAC = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
DNI = ["Pn", "Wt", "Śr", "Cz", "Pt", "So", "Nd"]


def _przesun(miesiac: str, o: int) -> str:
    rok, mies = int(miesiac[:4]), int(miesiac[5:7]) + o
    while mies < 1:
        rok, mies = rok - 1, mies + 12
    while mies > 12:
        rok, mies = rok + 1, mies - 12
    return f"{rok:04d}-{mies:02d}"


@trasy.get("/grafik")
async def grafik(request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn, wlascicielka=True)
    miesiac = request.query_params.get("m") or dzisiaj().isoformat()[:7]
    if not MIESIAC.match(miesiac):
        miesiac = dzisiaj().isoformat()[:7]
    rok, mies = int(miesiac[:4]), int(miesiac[5:7])
    tygodnie = calendar.Calendar(0).monthdatescalendar(rok, mies)
    od, do = tygodnie[0][0].isoformat(), tygodnie[-1][-1].isoformat()
    wpisy = {}
    for g in grafik_zakresu(conn, od, do):
        wpisy.setdefault(g["data"], []).append(g)
    zespol = lista_pracownikow(conn)
    kolory = {p["id"]: p["kolor"] for p in zespol}
    zamkniecia = {d.isoformat(): godzina_zamkniecia_salonu(conn, d) for t in tygodnie for d in t if d.month == mies}
    return strona(request, "grafik.html", conn, {
        "uzytkownik": uzytkownik, "miesiac": miesiac, "tygodnie": tygodnie, "wpisy": wpisy, "zespol": zespol,
        "kolory": kolory, "dni": DNI, "mies": mies, "dzis": dzisiaj().isoformat(), "poprzedni": _przesun(miesiac, -1),
        "nastepny": _przesun(miesiac, 1), "zamkniecia": zamkniecia, "wyczysc": request.query_params.get("zapisano"),
        "ostatni": date(rok, mies, calendar.monthrange(rok, mies)[1]).isoformat(),
    })


@trasy.post("/grafik")
async def grafik_zapisz(request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn, wlascicielka=True)
    f = await formularz(request)
    powrot = f.get("miesiac") if MIESIAC.match(f.get("miesiac") or "") else dzisiaj().isoformat()[:7]
    daty = sorted({d for d in (data_iso(x) for x in f.get("daty", [])) if d})
    try:
        pracownicy = [int(x) for x in (f.get("pracownicy") or []) if str(x).isdigit()]
        if not pracownicy:
            raise BladDanych("Wybierz co najmniej jedną osobę.")
        if not daty:
            raise BladDanych("Zaznacz dni w kalendarzu.")
        if f.get("akcja") == "usun":
            for pid in pracownicy:
                for d in daty:
                    usun_grafik(conn, d, pid, uzytkownik["nazwa"])
            komunikat(request, f"Usunięto wpisy grafiku z {len(daty)} dni.")
        else:
            for pid in pracownicy:
                zapisz_grafik(conn, daty, pid, f.get("od", ""), f.get("do", ""), bool(f.get("wolne")), f.get("opis", ""),
                              uzytkownik["nazwa"])
            miesiace = sorted({nazwa_miesiaca(d[:7]).lower() for d in daty})
            komunikat(request, f"Zapisano grafik: {len(daty)} dni ({', '.join(miesiace)}).")
    except BladDanych as blad:
        komunikat(request, str(blad), "blad")
        return przekieruj(f"/grafik?m={powrot}")
    return przekieruj(f"/grafik?m={powrot}&zapisano=1")
