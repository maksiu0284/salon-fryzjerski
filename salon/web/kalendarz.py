import calendar
from datetime import date, timedelta

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse

from ..konfiguracja import STATUS_NIEOBECNY, STATUS_ODWOLANA, STATUS_ROZLICZONA, STATUS_ZAPLANOWANA
from ..logika import klienci, pracownicy, rezerwacje
from ..logika.wizyty import sumy_platnosci, wizyty_zakresu
from ..narzedzia import (
    DNI_TYGODNIA_SKROT, data_iso, dzisiaj, godzina_z_minut, link_sms, liczba, minuty, nazwa_miesiaca,
    poczatek_tygodnia, teraz, data_slownie, poprawna_godzina,
)
from .wspolne import baza, formularz, fragment, komunikat, przekieruj, strona, wymagaj

trasy = APIRouter()
WYSOKOSC_GODZINY = 78


def _dzien(tekst) -> date:
    iso = data_iso(tekst)
    return date.fromisoformat(iso) if iso else dzisiaj()


def _pasy(lista: list[dict]) -> None:
    aktywne = sorted((r for r in lista if r["status"] != STATUS_ODWOLANA), key=lambda r: minuty(r["godzina"]) or 0)
    grupa, koniec_grupy = [], -1
    def zamknij(g):
        konce = []
        for r in g:
            p = minuty(r["godzina"]) or 0
            for i, k in enumerate(konce):
                if k <= p:
                    r["pas"] = i
                    konce[i] = p + int(r["czas_min"] or 0)
                    break
            else:
                r["pas"] = len(konce)
                konce.append(p + int(r["czas_min"] or 0))
        for r in g:
            r["pasow"] = len(konce)
    for r in aktywne:
        p = minuty(r["godzina"]) or 0
        if grupa and p >= koniec_grupy:
            zamknij(grupa)
            grupa, koniec_grupy = [], -1
        grupa.append(r)
        koniec_grupy = max(koniec_grupy, p + int(r["czas_min"] or 0))
    if grupa:
        zamknij(grupa)


def _mini_kalendarz(dzien: date) -> dict:
    tygodnie = calendar.Calendar(0).monthdatescalendar(dzien.year, dzien.month)
    poprzedni = (dzien.replace(day=1) - timedelta(days=1)).replace(day=1)
    nastepny = (dzien.replace(day=28) + timedelta(days=4)).replace(day=1)
    return {"tygodnie": tygodnie, "nazwa": nazwa_miesiaca(dzien.strftime("%Y-%m")), "miesiac": dzien.month,
            "poprzedni": poprzedni.isoformat(), "nastepny": nastepny.isoformat()}


def _opis_rezerwacji(conn, r: dict) -> dict:
    r["koniec"] = godzina_z_minut((minuty(r["godzina"]) or 0) + int(r["czas_min"] or 0))
    r["nieobecnosci"] = klienci.nieobecnosci_klienta(conn, r["telefon"])
    r["klient"] = klienci.znajdz_po_telefonie(conn, r["telefon"]) if r["telefon"] else None
    r["poprzednia"] = klienci.ostatnia_wizyta(conn, r["telefon"], r.get("wizyta_id")) if r["telefon"] else None
    r["kolizje"] = rezerwacje.kolizje(conn, r["pracownik_id"], r["data"], r["godzina"], r["czas_min"], r["id"])
    r["poza_godzinami"] = rezerwacje.poza_godzinami(conn, r["data"], r["godzina"], r["czas_min"])
    return r


def _ostrzezenia_po_zapisie(request: Request, conn, r: dict) -> None:
    kol = rezerwacje.kolizje(conn, r["pracownik_id"], r["data"], r["godzina"], r["czas_min"], r["id"])
    if kol:
        komunikat(request, "Uwaga: wizyta koliduje z: " + "; ".join(kol) + ". Zapisano mimo to.", "info")
    poza = rezerwacje.poza_godzinami(conn, r["data"], r["godzina"], r["czas_min"])
    if poza:
        komunikat(request, "Uwaga: " + poza.replace(" Możesz ją mimo to zapisać.", " Zapisano mimo to."), "info")


@trasy.get("/kalendarz")
async def kalendarz(request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn)
    dzien = _dzien(request.query_params.get("d"))
    widok = request.query_params.get("widok") or ("salon" if uzytkownik["czy_wlasciciel"] else "moj")
    poczatek = poczatek_tygodnia(dzien)
    tydzien = [poczatek + timedelta(days=i) for i in range(7)]
    iso = dzien.isoformat()
    wszystkie = rezerwacje.rezerwacje_zakresu(conn, iso, iso)
    rezerwacje.oznacz_kolizje(wszystkie)
    zespol = pracownicy.lista_pracownikow(conn)
    grafik = pracownicy.grafik_dnia(conn, iso)
    ust = {"od": "09:00", "do": "18:00"}
    from ..baza import ustawienia
    u = ustawienia(conn)
    ust["od"], ust["do"] = u.get("godzina_otwarcia", "09:00"), u.get("godzina_zamkniecia", "18:00")
    kolumny = []
    for p in zespol:
        g = grafik.get(p["id"])
        moje = [r for r in wszystkie if r["pracownik_id"] == p["id"]]
        if g and g["wolne"] and not moje:
            continue
        od = g["od"] if g and not g["wolne"] and g["od"] else ust["od"]
        do = g["do"] if g and not g["wolne"] and g["do"] else ust["do"]
        okna = rezerwacje.wolne_okna(moje, od, do) if iso >= dzisiaj().isoformat() else []
        if iso == dzisiaj().isoformat():
            teraz_txt = teraz().strftime("%H:%M")
            okna = [(max(a, teraz_txt), b) for a, b in okna if b > teraz_txt and (minuty(b) - max(minuty(a), minuty(teraz_txt))) >= 30]
        _pasy(moje)
        for r in moje:
            r["koniec"] = godzina_z_minut((minuty(r["godzina"]) or 0) + int(r["czas_min"] or 0))
        pozycje = [{"typ": "r", "godzina": r["godzina"], "r": r} for r in moje if r["status"] != STATUS_ODWOLANA]
        pozycje += [{"typ": "wolne", "godzina": a, "do": b} for a, b in okna]
        pozycje.sort(key=lambda x: (x["godzina"], 0 if x["typ"] == "r" else 1))
        kolumny.append({"p": p, "grafik": g, "od": od, "do": do, "rezerwacje": moje, "okna": okna, "pozycje": pozycje,
                        "opis_grafiku": ("Wolne" if g and g["wolne"] else f"{od}–{do}" + ("" if g else " (godziny salonu)"))})
    starty = [minuty(k["od"]) for k in kolumny] + [minuty(r["godzina"]) for r in wszystkie] + [minuty(ust["od"])]
    konce = [minuty(k["do"]) for k in kolumny] + [(minuty(r["godzina"]) or 0) + int(r["czas_min"] or 0) for r in wszystkie] + [minuty(ust["do"])]
    godz_od = max(0, min(s for s in starty if s is not None) // 60)
    godz_do = min(24, -(-max(k for k in konce if k is not None) // 60))
    wybrana = None
    if request.query_params.get("r"):
        wybrana = rezerwacje.pobierz(conn, request.query_params.get("r"))
        if wybrana:
            _opis_rezerwacji(conn, wybrana)
    dnia_wizyty = wizyty_zakresu(conn, iso, iso)
    if not uzytkownik["czy_wlasciciel"]:
        dnia_wizyty_moje = [w for w in dnia_wizyty if w["pracownik_id"] == uzytkownik["id"]]
    else:
        dnia_wizyty_moje = dnia_wizyty
    aktywne = [r for r in wszystkie if r["status"] not in (STATUS_ODWOLANA,)]
    podsumowanie = {
        "wizyt": len([r for r in aktywne if r["status"] != STATUS_NIEOBECNY]),
        "rozliczone": len([r for r in aktywne if r["status"] == STATUS_ROZLICZONA]),
        "nieobecne": len([r for r in aktywne if r["status"] == STATUS_NIEOBECNY]),
        "sumy": sumy_platnosci(dnia_wizyty) if uzytkownik["admin"] else None,
        "bez_rezerwacji": len([w for w in dnia_wizyty_moje if not w["rezerwacja_id"]]),
    }
    teraz_min = minuty(teraz().strftime("%H:%M")) if iso == dzisiaj().isoformat() else None
    mini = _mini_kalendarz(dzien)
    zakres = [d for t in mini["tygodnie"] for d in t] + tydzien
    kropki = rezerwacje.kropki_dni(conn, min(zakres).isoformat(), max(zakres).isoformat(),
                                   uzytkownik["id"] if widok == "moj" else None)
    return strona(request, "kalendarz.html", conn, {
        "uzytkownik": uzytkownik, "dzien": dzien, "iso": iso, "widok": widok, "tydzien": tydzien,
        "dzis": dzisiaj(), "skroty": DNI_TYGODNIA_SKROT, "kolumny": kolumny,
        "moja_kolumna": next((k for k in kolumny if k["p"]["id"] == uzytkownik["id"]), None),
        "godz_od": godz_od, "godz_do": godz_do, "H": WYSOKOSC_GODZINY, "teraz_min": teraz_min,
        "wybrana": wybrana, "mini": mini, "podsumowanie": podsumowanie, "kropki": kropki,
        "poprzedni_dzien": (dzien - timedelta(days=1)).isoformat(),
        "nastepny_dzien": (dzien + timedelta(days=1)).isoformat(),
        "poprzedni_tydzien": (dzien - timedelta(days=7)).isoformat(),
        "nastepny_tydzien": (dzien + timedelta(days=7)).isoformat(),
        "minuty": minuty,
    })


def _kontekst_formularza(conn, uzytkownik, dane: dict, rezerwacja=None) -> dict:
    return {
        "uzytkownik": uzytkownik, "dane": dane, "rezerwacja": rezerwacja,
        "zespol": pracownicy.lista_pracownikow(conn),
        "kategorie": pracownicy.uslugi_wg_kategorii(conn),
        "najczestsze": pracownicy.najczestsze_uslugi(conn, uzytkownik["id"]),
    }


@trasy.get("/rezerwacja/nowa")
async def nowa_rezerwacja(request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn)
    q = request.query_params
    data = data_iso(q.get("d")) or dzisiaj().isoformat()
    godzina = q.get("g") or ""
    if not godzina and data == dzisiaj().isoformat():
        teraz_min = minuty(teraz().strftime("%H:%M")) or 0
        godzina = godzina_z_minut(min((teraz_min // 30 + 1) * 30, 23 * 60 + 30))
    dane = {"data": data, "godzina": godzina,
            "pracownik_id": int(liczba(q.get("p"))) or uzytkownik["id"], "uslugi": [], "czas_min": "",
            "telefon": q.get("t") or "", "imie": q.get("i") or "", "nazwisko": q.get("n") or ""}
    return fragment(request, "czesci/rezerwacja_formularz.html", conn, _kontekst_formularza(conn, uzytkownik, dane))


@trasy.get("/rezerwacja/godziny")
async def godziny(request: Request, conn=Depends(baza)):
    wymagaj(request, conn)
    q = request.query_params
    data = data_iso(q.get("data")) or dzisiaj().isoformat()
    if q.get("bez_wolnych") or not q.get("pracownik_id"):
        od, do, wolny = rezerwacje.godziny_pracy(conn, q.get("pracownik_id") or 0, data)
        return JSONResponse({"od": od, "do": do, "wolne": [], "dzien_wolny": bool(q.get("pracownik_id")) and wolny})
    return JSONResponse(rezerwacje.wolne_godziny(conn, q.get("pracownik_id"), data, q.get("czas_min") or 60,
                                                 q.get("rezerwacja_id") or None))


@trasy.get("/rezerwacja/{rid}/przenies")
async def przenies_formularz(rid: int, request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn)
    r = rezerwacje.pobierz(conn, rid)
    if not r or r["status"] != STATUS_ZAPLANOWANA:
        return fragment(request, "czesci/brak.html", conn, {"tresc": "Przenieść można tylko zaplanowaną rezerwację."})
    _opis_rezerwacji(conn, r)
    return fragment(request, "czesci/rezerwacja_przenies.html", conn,
                    {"r": r, "uzytkownik": uzytkownik, "zespol": pracownicy.lista_pracownikow(conn)})


@trasy.post("/rezerwacja/{rid}/przenies")
async def przenies_zapisz(rid: int, request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn)
    f = await formularz(request)
    r = rezerwacje.pobierz(conn, rid)
    if not r:
        komunikat(request, "Nie znaleziono rezerwacji.", "blad")
        return przekieruj("/kalendarz")
    dane = {"data": f.get("data") or r["data"], "godzina": f.get("godzina") or r["godzina"],
            "pracownik_id": f.get("pracownik_id") or r["pracownik_id"], "imie": r["imie"], "nazwisko": r["nazwisko"],
            "telefon": r["telefon"], "notatki": r["notatki"], "czas_min": r["czas_min"],
            "uslugi": [u["usluga_id"] for u in r["uslugi"] if u["usluga_id"]]}
    try:
        wynik = rezerwacje.aktualizuj(conn, rid, dane, uzytkownik["nazwa"])
    except rezerwacje.BladRezerwacji as blad:
        komunikat(request, str(blad), "blad")
        return przekieruj(f"/kalendarz?d={r['data']}&r={rid}")
    n = rezerwacje.pobierz(conn, rid)
    komunikat(request, f"Przeniesiono wizytę na {data_slownie(n['data'], n['godzina'])}.")
    if wynik["zmiana_terminu"] and r["sms_wyslany"]:
        komunikat(request, "Zmienił się termin – wyślij klientowi nowe przypomnienie SMS.", "info")
    _ostrzezenia_po_zapisie(request, conn, n)
    return przekieruj(f"/kalendarz?d={n['data']}&r={rid}")


@trasy.get("/rezerwacja/{rid}/usun")
async def usun_potwierdzenie(rid: int, request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn)
    r = rezerwacje.pobierz(conn, rid)
    if not r:
        komunikat(request, "Nie znaleziono rezerwacji – mogła zostać usunięta.", "blad")
        return przekieruj("/kalendarz")
    _opis_rezerwacji(conn, r)
    return strona(request, "rezerwacja_usun.html", conn, {"r": r, "uzytkownik": uzytkownik})


def _dane_rezerwacji(f: dict) -> dict:
    return {
        "data": f.get("data"), "godzina": f.get("godzina"), "pracownik_id": f.get("pracownik_id"),
        "imie": f.get("imie", ""), "nazwisko": f.get("nazwisko", ""), "telefon": f.get("telefon", ""),
        "notatki": f.get("notatki", ""), "czas_min": f.get("czas_min"),
        "uslugi": [int(u) for u in f.get("uslugi", []) if str(u).isdigit()],
    }


@trasy.post("/rezerwacja/nowa")
async def zapisz_rezerwacje(request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn)
    dane = _dane_rezerwacji(await formularz(request))
    try:
        rid = rezerwacje.dodaj(conn, dane, uzytkownik["nazwa"])
    except rezerwacje.BladRezerwacji as blad:
        komunikat(request, str(blad), "blad")
        return przekieruj(f"/kalendarz?d={dane['data'] or ''}")
    r = rezerwacje.pobierz(conn, rid)
    klient = f"{r['imie']} {r['nazwisko']}".strip()
    komunikat(request, f"Zapisano rezerwację: {data_slownie(r['data'], r['godzina'])}" + (f", {klient}" if klient else "") + ".")
    _ostrzezenia_po_zapisie(request, conn, r)
    return przekieruj(f"/kalendarz?d={r['data']}&r={rid}")


@trasy.post("/rezerwacja/kolizje")
async def sprawdz_kolizje(request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn)
    f = await formularz(request)
    czas = int(liczba(f.get("czas_min")))
    if not czas:
        czas = sum(int(u["czas_min"]) for u in rezerwacje.uslugi_z_cennika(conn, f.get("uslugi", []))) or 60
    kol = rezerwacje.kolizje(conn, f.get("pracownik_id"), f.get("data"), f.get("godzina"), czas,
                             f.get("rezerwacja_id") or None)
    poza = rezerwacje.poza_godzinami(conn, f.get("data"), f.get("godzina"), czas)
    return fragment(request, "czesci/kolizje.html", conn, {"kolizje": kol, "poza_godzinami": poza,
                                                            "uzytkownik": uzytkownik})


@trasy.get("/rezerwacja/{rid}")
async def szczegoly_rezerwacji(rid: int, request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn)
    r = rezerwacje.pobierz(conn, rid)
    if not r:
        return fragment(request, "czesci/brak.html", conn, {"tresc": "Nie znaleziono rezerwacji – mogła zostać usunięta."})
    _opis_rezerwacji(conn, r)
    from ..baza import ustawienia
    u = ustawienia(conn)
    sms = link_sms(r["telefon"], r["imie"] or "", r["data"], r["godzina"], u["nazwa_salonu"], u["typ_systemu_sms"]) \
        if r["telefon"] else None
    return fragment(request, "czesci/rezerwacja_szczegoly.html", conn,
                    {"r": r, "uzytkownik": uzytkownik, "sms": sms, "dzis": dzisiaj().isoformat(),
                     "panel": request.query_params.get("panel") == "1"})


@trasy.get("/rezerwacja/{rid}/edycja")
async def edycja_rezerwacji(rid: int, request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn)
    r = rezerwacje.pobierz(conn, rid)
    if not r:
        return fragment(request, "czesci/brak.html", conn, {"tresc": "Nie znaleziono rezerwacji."})
    dane = dict(r)
    dane["uslugi"] = [u["usluga_id"] for u in r["uslugi"] if u["usluga_id"]]
    return fragment(request, "czesci/rezerwacja_formularz.html", conn, _kontekst_formularza(conn, uzytkownik, dane, r))


@trasy.post("/rezerwacja/{rid}/edycja")
async def zapisz_edycje_rezerwacji(rid: int, request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn)
    dane = _dane_rezerwacji(await formularz(request))
    try:
        wynik = rezerwacje.aktualizuj(conn, rid, dane, uzytkownik["nazwa"])
    except rezerwacje.BladRezerwacji as blad:
        komunikat(request, str(blad), "blad")
        return przekieruj(f"/kalendarz?d={dane['data'] or ''}&r={rid}")
    komunikat(request, f"Zapisano zmiany rezerwacji: {data_slownie(dane['data'], poprawna_godzina(dane['godzina']) or '')}.")
    if wynik["zmiana_terminu"]:
        komunikat(request, "Zmienił się termin – oznaczenie wysłanego SMS zostało skasowane. Wyślij nowe przypomnienie.",
                  "info")
    r = rezerwacje.pobierz(conn, rid)
    _ostrzezenia_po_zapisie(request, conn, r)
    return przekieruj(f"/kalendarz?d={r['data']}&r={rid}")


@trasy.post("/rezerwacja/{rid}/status")
async def zmien_status(rid: int, request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn)
    f = await formularz(request)
    status = STATUS_NIEOBECNY if f.get("status") == "nieobecny" else STATUS_ZAPLANOWANA
    r = rezerwacje.pobierz(conn, rid)
    try:
        rezerwacje.zmien_status(conn, rid, status, uzytkownik["nazwa"])
        komunikat(request, "Oznaczono: klient nie przyszedł." if status == STATUS_NIEOBECNY
                  else "Przywrócono rezerwację jako zaplanowaną.")
    except rezerwacje.BladRezerwacji as blad:
        komunikat(request, str(blad), "blad")
    return przekieruj(f"/kalendarz?d={r['data'] if r else ''}&r={rid}")


@trasy.post("/rezerwacja/{rid}/sms")
async def oznacz_sms(rid: int, request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn)
    rezerwacje.oznacz_sms(conn, rid, uzytkownik["nazwa"])
    return fragment(request, "czesci/brak.html", conn, {"tresc": ""})


@trasy.post("/rezerwacja/{rid}/usun")
async def usun_rezerwacje(rid: int, request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn)
    f = await formularz(request)
    r = rezerwacje.pobierz(conn, rid)
    powod = rezerwacje.POWOD_ODWOLAL if f.get("powod") == rezerwacje.POWOD_ODWOLAL else rezerwacje.POWOD_POMYLKA
    try:
        komunikat(request, rezerwacje.usun(conn, rid, powod, uzytkownik["nazwa"]))
    except rezerwacje.BladRezerwacji as blad:
        komunikat(request, str(blad), "blad")
    return przekieruj(f"/kalendarz?d={r['data'] if r else ''}")
