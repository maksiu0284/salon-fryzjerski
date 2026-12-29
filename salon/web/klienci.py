import re

from fastapi import APIRouter, Depends, Request

from ..baza import wiersze
from ..konfiguracja import STATUS_NIEOBECNY, STATUS_ODWOLANA, STATUS_ZAPLANOWANA
from ..logika import klienci
from ..narzedzia import bez_ogonkow, czy_poprawny_telefon, dzisiaj, liczba, normalizuj_telefon
from .wspolne import baza, formularz, fragment, komunikat, przekieruj, strona, wymagaj

trasy = APIRouter()
FILTRY = [("zaplanowane", "Zaplanowane"), ("wszystkie", "Wszystkie"), ("nieobecnosci", "Nieobecności")]


def _warunek_frazy(fraza: str, prefiks: str = "") -> tuple[str, list]:
    cyfry = re.sub(r"\D", "", fraza)
    slowa = [bez_ogonkow(s) for s in fraza.split() if not re.fullmatch(r"[\d +\-]+", s)]
    warunki, parametry = [], []
    for s in slowa:
        warunki.append(f"(bez_ogonkow({prefiks}imie) LIKE ? OR bez_ogonkow({prefiks}nazwisko) LIKE ?)")
        parametry += [f"%{s}%", f"%{s}%"]
    if len(cyfry) >= 3:
        warunki.append(f"{prefiks}telefon LIKE ?")
        parametry.append(f"%{cyfry}%")
    return " AND ".join(warunki), parametry


@trasy.get("/szukaj")
async def szukaj(request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn)
    fraza = (request.query_params.get("q") or "").strip()
    if request.headers.get("HX-Request") and len(fraza) < 2:
        fraza = ""  # podpowiedzi w kalendarzu od dwóch znaków
    filtr = request.query_params.get("filtr") or "zaplanowane"
    if filtr not in dict(FILTRY):
        filtr = "zaplanowane"
    grupy = []
    if fraza:
        warunek, parametry = _warunek_frazy(fraza, "r.")
        if warunek:
            sql = ("SELECT r.*, p.nazwa AS pracownik, p.kolor AS kolor FROM rezerwacje r "
                   "JOIN pracownicy p ON p.id = r.pracownik_id WHERE " + warunek)
            if filtr == "zaplanowane":
                sql += " AND r.status = ? AND r.data >= ?"
                parametry += [STATUS_ZAPLANOWANA, dzisiaj().isoformat()]
            elif filtr == "nieobecnosci":
                sql += " AND r.status = ?"
                parametry.append(STATUS_NIEOBECNY)
            else:
                sql += " AND r.status != ?"
                parametry.append(STATUS_ODWOLANA)
            sql += " ORDER BY r.data " + ("ASC" if filtr == "zaplanowane" else "DESC") + ", r.godzina LIMIT 200"
            mapa = {}
            for r in wiersze(conn, sql, tuple(parametry)):
                klucz = r["telefon"] or f"{r['imie']} {r['nazwisko']}".lower()
                g = mapa.setdefault(klucz, {"imie": r["imie"], "nazwisko": r["nazwisko"], "telefon": r["telefon"],
                                            "klient_id": r["klient_id"], "rezerwacje": []})
                g["rezerwacje"].append(r)
            for k in klienci.szukaj_klientow(conn, fraza, 30):
                if k["telefon"] not in mapa:
                    mapa[k["telefon"]] = {"imie": k["imie"], "nazwisko": k["nazwisko"], "telefon": k["telefon"],
                                          "klient_id": k["id"], "rezerwacje": []}
            grupy = sorted(mapa.values(), key=lambda g: (not g["rezerwacje"], g["nazwisko"].lower(), g["imie"].lower()))
    return strona(request, "szukaj.html", conn, {"uzytkownik": uzytkownik, "fraza": fraza, "filtr": filtr,
                                                 "filtry": FILTRY, "grupy": grupy, "dzis": dzisiaj().isoformat()})


@trasy.get("/klienci")
async def lista(request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn)
    fraza = (request.query_params.get("q") or "").strip()
    wszyscy = klienci.lista_klientow(conn, fraza)
    kontekst = {"uzytkownik": uzytkownik, "fraza": fraza, "klienci": wszyscy[:300], "razem": len(wszyscy)}
    if request.headers.get("hx-request") and request.headers.get("hx-target") == "lista-klientow":
        return fragment(request, "czesci/lista_klientow.html", conn, kontekst)
    return strona(request, "klienci.html", conn, kontekst)


def _strona_nowego(request, conn, uzytkownik, dane: dict, blad: str = "", istniejacy: dict | None = None):
    return strona(request, "klient_nowy.html", conn, {
        "uzytkownik": uzytkownik, "dane": dane, "blad": blad, "istniejacy": istniejacy,
        "zgody": klienci.ZGODY, "sposoby": klienci.SPOSOBY_ZGODY,
    })


@trasy.get("/klienci/nowy")
async def nowy_klient(request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn)
    return _strona_nowego(request, conn, uzytkownik, {"telefon": request.query_params.get("t", "")})


@trasy.post("/klienci/nowy")
async def zapisz_nowego(request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn)
    f = await formularz(request)
    dane = {k: (f.get(k) or "").strip() for k in ("telefon", "imie", "nazwisko", "notatka", "sposob")}
    dane["zgody"] = [r for r in klienci.ZGODY if f.get("zgoda_" + r)]
    if not czy_poprawny_telefon(dane["telefon"]):
        return _strona_nowego(request, conn, uzytkownik, dane, "Podaj prawidłowy numer telefonu (9 cyfr).")
    if not dane["imie"]:
        return _strona_nowego(request, conn, uzytkownik, dane, "Podaj imię klienta.")
    istniejacy = klienci.znajdz_po_telefonie(conn, normalizuj_telefon(dane["telefon"]))
    if istniejacy and not istniejacy["anonimizowano"]:
        return _strona_nowego(request, conn, uzytkownik, dane, "Klient z tym numerem telefonu już istnieje.", istniejacy)
    kid = klienci.zapisz_klienta(conn, dane["telefon"], dane["imie"], dane["nazwisko"], uzytkownik["nazwa"])
    if not kid:
        return _strona_nowego(request, conn, uzytkownik, dane, "Nie udało się zapisać klienta.")
    if dane["notatka"]:
        klienci.ustaw_notatke(conn, kid, dane["notatka"])
    sposob = dane["sposob"] if dane["sposob"] in klienci.SPOSOBY_ZGODY else klienci.SPOSOBY_ZGODY[0]
    for rodzaj in dane["zgody"]:
        klienci.ustaw_zgode(conn, kid, rodzaj, True, uzytkownik["nazwa"], sposob)
    komunikat(request, "Dodano klienta.")
    return przekieruj(f"/klient/{kid}")


@trasy.get("/klienci/ostatnia-wizyta")
async def ostatnia_wizyta(request: Request, conn=Depends(baza)):
    """Ostatnia wizyta i zdjęcia stałego klienta przy nowej rezerwacji (R12, K7)."""
    uzytkownik = wymagaj(request, conn)
    telefon = re.sub(r"\D", "", request.query_params.get("telefon") or "")[-9:]
    w = klienci.ostatnia_wizyta(conn, telefon) if len(telefon) == 9 else None
    z = klienci.ostatnie_zdjecia(conn, telefon) if w else None
    return fragment(request, "czesci/ostatnia_wizyta.html", conn, {"w": w, "z": z, "uzytkownik": uzytkownik})


@trasy.get("/klienci/podpowiedz")
async def podpowiedz(request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn)
    q = request.query_params
    if q.get("po_nazwisku"):
        fraza = f"{q.get('imie') or ''} {q.get('nazwisko') or ''}".strip()
        litery = re.sub(r"[^\w]|\d", "", fraza)
        wyniki = klienci.szukaj_klientow(conn, fraza, 6) if len(litery) >= 2 else []
        if q.get("telefon") and any(k["telefon"] == re.sub(r"\D", "", q.get("telefon"))[-9:] for k in wyniki):
            wyniki = []
    else:
        fraza = (q.get("q") or q.get("telefon") or "").strip()
        wyniki = klienci.szukaj_klientow(conn, fraza, 5) if len(re.sub(r"\D", "", fraza)) >= 3 else []
        if len(wyniki) == 1 and wyniki[0]["telefon"] == re.sub(r"\D", "", fraza)[-9:] and q.get("telefon"):
            wyniki[0]["dokladny"] = True
    return fragment(request, "czesci/podpowiedzi.html", conn, {"wyniki": wyniki, "uzytkownik": uzytkownik})


def _historia(conn, k: dict) -> dict:
    tel = k["telefon"]
    wizyty = wiersze(
        conn,
        "SELECT w.*, p.nazwa AS pracownik, p.kolor AS kolor, (SELECT group_concat(nazwa, ' + ') FROM "
        "(SELECT nazwa FROM wizyty_uslugi WHERE wizyta_id = w.id ORDER BY kolejnosc)) AS uslugi_opis, "
        "(SELECT group_concat(nazwa || ' ' || ilosc, ', ') FROM wizyty_materialy WHERE wizyta_id = w.id) AS materialy "
        "FROM wizyty w JOIN pracownicy p ON p.id = w.pracownik_id WHERE w.telefon = ? AND w.anonimowy = 0 "
        "ORDER BY w.data DESC, w.godzina DESC LIMIT 100",
        (tel,),
    ) if tel else []
    for w in wizyty:
        w["razem"] = liczba(w["suma_damskie"]) + liczba(w["suma_meskie"]) + liczba(w["suma_sprzedaz"])
    rezerwacje = wiersze(
        conn,
        "SELECT r.*, p.nazwa AS pracownik, p.kolor AS kolor FROM rezerwacje r JOIN pracownicy p ON p.id = r.pracownik_id "
        "WHERE r.telefon = ? AND ((r.status = ? AND r.data >= ?) OR r.status IN (?, ?)) ORDER BY r.data DESC, r.godzina",
        (tel, STATUS_ZAPLANOWANA, dzisiaj().isoformat(), STATUS_NIEOBECNY, STATUS_ODWOLANA),
    ) if tel else []
    return {
        "wizyty": wizyty,
        "zaplanowane": sorted([r for r in rezerwacje if r["status"] == STATUS_ZAPLANOWANA],
                              key=lambda r: (r["data"], r["godzina"])),
        "nieobecne": [r for r in rezerwacje if r["status"] == STATUS_NIEOBECNY],
        "odwolane": [r for r in rezerwacje if r["status"] == STATUS_ODWOLANA],
    }


@trasy.get("/klient/{kid}")
async def karta_klienta(kid: int, request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn)
    k = klienci.klient(conn, kid)
    if not k or k["anonimizowano"]:
        komunikat(request, "Nie znaleziono klienta.", "blad")
        return przekieruj("/klienci")
    historia_zgod = wiersze(conn, "SELECT * FROM zgody_historia WHERE klient_id = ? ORDER BY id DESC LIMIT 50", (kid,))
    return strona(request, "klient.html", conn, {
        "uzytkownik": uzytkownik, "k": k, "zgody": klienci.ZGODY, "sposoby": klienci.SPOSOBY_ZGODY,
        "historia_zgod": historia_zgod, **_historia(conn, k),
    })


@trasy.post("/klient/{kid}/zgoda")
async def zmien_zgode(kid: int, request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn)
    f = await formularz(request)
    rodzaj = f.get("rodzaj")
    wartosc = {"tak": True, "nie": False}.get(f.get("wartosc"))
    sposob = f.get("sposob") if f.get("sposob") in klienci.SPOSOBY_ZGODY else klienci.SPOSOBY_ZGODY[0]
    try:
        klienci.ustaw_zgode(conn, kid, rodzaj, wartosc, uzytkownik["nazwa"], sposob)
        nazwa = klienci.ZGODY[rodzaj][1]
        komunikat(request, f"Zapisano: {nazwa} – {klienci.opis_zgody(None if wartosc is None else int(wartosc))}.")
    except (ValueError, KeyError) as blad:
        komunikat(request, str(blad), "blad")
    return przekieruj(f"/klient/{kid}#zgody")


@trasy.post("/klient/{kid}/dane")
async def zmien_dane(kid: int, request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn)
    f = await formularz(request)
    try:
        klienci.zmien_dane_klienta(conn, kid, f.get("imie", ""), f.get("nazwisko", ""), f.get("telefon", ""),
                                   f.get("notatka", ""), uzytkownik["nazwa"])
        komunikat(request, "Zapisano dane klienta. Zmiana objęła też jego wizyty i rezerwacje.")
    except ValueError as blad:
        komunikat(request, str(blad), "blad")
    return przekieruj(f"/klient/{kid}")
