import hashlib
import json
import re
import time
import secrets
from urllib.parse import quote, urlsplit

from fastapi import Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.templating import Jinja2Templates
from markupsafe import Markup, escape

from .. import AUTOR, EMAIL_AUTORA, LICENCJA, NAZWA_PROGRAMU, STRONA_PROJEKTU, STRONA_WSPARCIA, WERSJA
from ..baza import polaczenie, ustawienia, wiersz
from ..ikony import ikona
from ..konfiguracja import KATALOG_SZABLONOW, PRZYPISEK_WLASCICIELA
from ..narzedzia import (
    data_dlugo, data_krotko, godzina_z_minut, minuty, data_pl, formatuj_telefon, ilosc_tekst, imie_z_nazwy, inicjaly, liczba, maskuj_telefon,
    nazwa_miesiaca, procent, zl, bez_ogonkow, data_slownie,
)

def podswietl(tekst, fraza) -> Markup:
    tekst = str(tekst or "")
    slowa = [re.escape(s) for s in str(fraza or "").split() if len(s) >= 2]
    if not slowa:
        return escape(tekst)
    wzor = re.compile("(" + "|".join(slowa) + ")", re.IGNORECASE)
    czesci = wzor.split(tekst)
    return Markup("").join(Markup("<mark>%s</mark>") % c if i % 2 else escape(c) for i, c in enumerate(czesci))


def odmiana(n, jeden: str, kilka: str, wiele: str) -> str:
    n = int(n or 0)
    if n == 1:
        slowo = jeden
    elif n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14):
        slowo = kilka
    else:
        slowo = wiele
    return f"{n} {slowo}"


szablony = Jinja2Templates(directory=str(KATALOG_SZABLONOW))
szablony.env.globals.update(
    ikona=ikona, WERSJA=WERSJA, NAZWA_PROGRAMU=NAZWA_PROGRAMU, AUTOR=AUTOR, EMAIL_AUTORA=EMAIL_AUTORA,
    LICENCJA=LICENCJA, STRONA_PROJEKTU=STRONA_PROJEKTU, STRONA_WSPARCIA=STRONA_WSPARCIA, minuty=minuty, godzina_z_minut=godzina_z_minut,
)
szablony.env.filters.update(
    zl=zl, data_pl=data_pl, data_dlugo=data_dlugo, data_krotko=data_krotko, telefon=formatuj_telefon,
    maskuj=maskuj_telefon, inicjaly=inicjaly, imie=imie_z_nazwy, ilosc=ilosc_tekst, procent=procent,
    miesiac=nazwa_miesiaca, url=quote, liczba=liczba,
    bez_przypisku=lambda n: str(n or "").replace(PRZYPISEK_WLASCICIELA, ""),
    json=lambda v: json.dumps(v, ensure_ascii=False), podswietl=podswietl,
    wizyt=lambda n: odmiana(n, "wizyta", "wizyty", "wizyt"),
    bez_ogonkow=bez_ogonkow, data_slownie=data_slownie,
)


class Przekierowanie(Exception):
    def __init__(self, adres: str):
        self.adres = adres


async def baza():
    with polaczenie() as conn:
        yield conn


def adres_klienta(request: Request) -> str:
    return request.client.host if request.client else ""


def komunikat(request: Request, tresc: str, rodzaj: str = "ok") -> None:
    lista = request.session.get("komunikaty", [])
    lista.append({"tresc": tresc, "rodzaj": rodzaj})
    request.session["komunikaty"] = lista[-4:]


def skrot_sekretu(wartosc) -> str:
    """Odcisk zapisanego PIN-u lub hasła. Zmiana sekretu kończy sesje otwarte wcześniej."""
    return hashlib.sha256(str(wartosc or "").encode("utf-8")).hexdigest()


def odswiez_odcisk(request: Request, conn) -> None:
    """Zmieniająca własny PIN lub hasło nie traci bieżącej sesji."""
    stan = request.app.state.sesje.get(request.session.get("sid"))
    if not stan:
        return
    pin = wiersz(conn, "SELECT pin FROM pracownicy WHERE id = ?", (int(stan["uid"]),))
    stan["pin"] = skrot_sekretu(pin["pin"] if pin else "")
    if "admin_do" in stan:
        stan["haslo"] = skrot_sekretu(ustawienia(conn).get("haslo_admina"))


CZAS_KARTKI_Z_KODEM = 30 * 60


def zachowaj_kod(request: Request, kod: str) -> None:
    """Kod do jednorazowego wydruku zostaje w pamięci programu. Ciasteczko zawiera tylko losowy numer."""
    kody = request.app.state.kody_do_wydruku
    teraz = time.time()
    for numer, (_, czas) in list(kody.items()):
        if teraz - czas > CZAS_KARTKI_Z_KODEM:
            kody.pop(numer, None)
    numer = secrets.token_urlsafe(24)
    kody[numer] = (kod, teraz)
    request.session["kod_do_wydruku"] = numer


def odbierz_kod(request: Request) -> str | None:
    kody = request.app.state.kody_do_wydruku
    wpis = kody.pop(request.session.pop("kod_do_wydruku", None) or "", None)
    if not wpis or time.time() - wpis[1] > CZAS_KARTKI_Z_KODEM:
        return None
    return wpis[0]


def zaloguj(request: Request, pracownik: dict) -> None:
    wyloguj(request)
    sid = secrets.token_urlsafe(32)
    request.session["sid"] = sid
    teraz = int(time.time())
    sesje = request.app.state.sesje
    for stary, stan in list(sesje.items()):
        if teraz - stan["aktywnosc"] > 86400:
            sesje.pop(stary, None)
    sesje[sid] = dict(uid=int(pracownik["id"]), aktywnosc=teraz, pin=skrot_sekretu(pracownik.get("pin")))


def wyloguj(request: Request) -> None:
    request.app.state.sesje.pop(request.session.get("sid"), None)
    motyw = request.session.get("motyw")
    request.session.clear()
    if motyw:
        request.session["motyw"] = motyw


def biezacy(request: Request, conn) -> dict | None:
    stan = request.app.state.sesje.get(request.session.get("sid"))
    if not stan:
        return None
    uid = stan["uid"]
    p = wiersz(conn, "SELECT * FROM pracownicy WHERE id = ? AND aktywny = 1", (int(uid),))
    if not p or stan.get("pin") != skrot_sekretu(p["pin"]):
        wyloguj(request)
        return None
    u = ustawienia(conn)
    if "admin_do" in stan and stan.get("haslo") != skrot_sekretu(u.get("haslo_admina")):
        stan.pop("admin_do", None)
    limit = int(liczba(u.get("auto_wylogowanie_min"), 15))
    teraz = int(time.time())
    if limit > 0 and teraz - stan["aktywnosc"] >= limit * 60:
        wyloguj(request)
        komunikat(request, "Wylogowano po okresie bezczynności.", "info")
        return None
    idle = max(1, min(30, int(liczba(u.get("admin_bezczynnosc"), 5)))) * 60
    if teraz >= min(stan.get("admin_do", 0), stan["aktywnosc"] + idle):
        stan.pop("admin_do", None)
    if request.method == "POST" and request.url.path != "/sesja/stan":
        stan["aktywnosc"] = teraz
    p["czy_wlasciciel"] = int(p["czy_wlasciciel"])
    admin_do = min(stan.get("admin_do", 0), stan["aktywnosc"] + idle)
    p["admin"] = bool(admin_do > teraz and p["czy_wlasciciel"])
    p["admin_zostalo"] = max(1, (admin_do - teraz + 59) // 60) if p["admin"] else 0
    p["admin_sekundy"] = max(0, admin_do - teraz)
    p["sesja_sekundy"] = max(0, limit * 60 - teraz + stan["aktywnosc"]) if limit > 0 else -1
    return p


def wymagaj(request: Request, conn, wlascicielka: bool = False) -> dict:
    p = biezacy(request, conn)
    if not p:
        raise Przekierowanie("/logowanie")
    if wlascicielka and not p["czy_wlasciciel"]:
        komunikat(request, "Ta część programu jest dostępna tylko dla właścicielki.", "blad")
        raise Przekierowanie("/kalendarz")
    if wlascicielka and not p["admin"]:
        raise Przekierowanie(adres_administratora(request))
    from ..logika.aktualizacja import wymagane
    if wymagane(conn) and request.url.path.startswith(("/finanse","/miesiac","/rozlicz","/wizyta","/magazyn","/kadra","/ustawienia")):
        komunikat(request,"Właścicielka musi zakończyć uzgodnienie danych po aktualizacji.", "info")
        raise Przekierowanie("/uzgodnienie")
    return p


def adres_administratora(request: Request) -> str:
    sciezka = request.url.path + ("?" + request.url.query if request.url.query else "")
    if request.method != "GET" or request.headers.get("hx-request"):
        sciezka = urlsplit(request.headers.get("referer") or "").path or "/wiecej"
    return f"/administrator?powrot={quote(sciezka)}"


def wymagaj_pinu_wlascicielki(request: Request, conn) -> dict:
    p = wymagaj(request, conn)
    if not p["czy_wlasciciel"]:
        komunikat(request, "Ta część programu jest dostępna tylko dla właścicielki.", "blad")
        raise Przekierowanie("/kalendarz")
    return p


def strona(request: Request, szablon: str, conn, kontekst: dict | None = None, kod: int = 200) -> HTMLResponse:
    dane = dict(kontekst or {})
    dane.setdefault("uzytkownik", None)
    dane["ustawienia"] = ustawienia(conn)
    dane["motyw"] = request.session.get("motyw", "jasny")
    dane["komunikaty"] = request.session.pop("komunikaty", [])
    dane["sciezka"] = request.url.path
    return szablony.TemplateResponse(request, szablon, dane, status_code=kod)


def fragment(request: Request, szablon: str, conn, kontekst: dict | None = None, kod: int = 200) -> HTMLResponse:
    if not request.headers.get("hx-request") and szablon.startswith("czesci/rezerwacja_"):
        return strona(request, "strona_fragmentu.html", conn, {**(kontekst or {}), "szablon_fragmentu": szablon}, kod)
    dane = dict(kontekst or {})
    dane["ustawienia"] = ustawienia(conn)
    dane["sciezka"] = request.url.path
    return szablony.TemplateResponse(request, szablon, dane, status_code=kod)


def przekieruj(adres: str) -> RedirectResponse:
    return RedirectResponse(adres, status_code=303)


async def formularz(request: Request) -> dict:
    dane = await request.form()
    wynik = {}
    for klucz in dane.keys():
        wartosci = dane.getlist(klucz)
        if klucz.endswith("[]"):
            wynik[klucz[:-2]] = wartosci
        else:
            wynik[klucz] = wartosci[-1]
    return wynik


def wymagaj_admina(request: Request, conn) -> dict:
    return wymagaj(request, conn, wlascicielka=True)


def pobranie(dane: bytes, nazwa: str, typ: str = "application/octet-stream") -> Response:
    return Response(dane, media_type=typ, headers={
        "Content-Disposition": f"attachment; filename*=UTF-8''{quote(nazwa)}", "Cache-Control": "no-store"})


def pdf(dane: bytes, nazwa: str) -> Response:
    return Response(dane, media_type="application/pdf", headers={
        "Content-Disposition": f"inline; filename*=UTF-8''{quote(nazwa)}", "Cache-Control": "no-store"})


def liczba_calkowita(wartosc, domyslna: int = 0) -> int:
    try:
        return int(str(wartosc).strip())
    except (TypeError, ValueError):
        return domyslna
