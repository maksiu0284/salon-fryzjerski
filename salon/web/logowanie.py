import time
from urllib.parse import quote

from fastapi import APIRouter, Depends, Request, Response

from .. import serwer
from ..baza import ustawienia
from ..logika import dostep, pdf as dokumenty
from ..logika.pracownicy import BladDanych, lista_pracownikow
from .wspolne import (
    wymagaj_pinu_wlascicielki, skrot_sekretu, zachowaj_kod, odbierz_kod,
    adres_klienta, baza, biezacy, formularz, komunikat, pdf, przekieruj, strona, wyloguj, wymagaj, zaloguj,
)

trasy = APIRouter()
CZAS_TRYBU_ADMINA = 30 * 60


@trasy.get("/logowanie")
async def logowanie(request: Request, conn=Depends(baza)):
    if not dostep.czy_skonfigurowany(conn):
        return przekieruj("/kreator")
    if biezacy(request, conn):
        return przekieruj("/kalendarz")
    lokalny = (request.client.host if request.client else "") in ("127.0.0.1", "::1", "localhost")
    konf = serwer.wczytaj_konfiguracje()
    kody = serwer.kody_dla_telefonow(konf) if lokalny and konf["tryb"] != "lokalny" else []
    return strona(request, "logowanie.html", conn, {"profile": lista_pracownikow(conn), "kody": kody,
                                                     "wybrany": request.query_params.get("profil")})


@trasy.post("/logowanie")
async def zaloguj_sie(request: Request, conn=Depends(baza)):
    dane = await formularz(request)
    try:
        profil_id = int(dane.get("profil") or 0)
    except ValueError:
        profil_id = 0
    if not profil_id:
        komunikat(request, "Wybierz swój profil.", "blad")
        return przekieruj("/logowanie")
    pracownik, blad = dostep.zaloguj_pinem(conn, profil_id, (dane.get("pin") or "").strip(), adres_klienta(request))
    if not pracownik:
        komunikat(request, blad, "blad")
        return przekieruj(f"/logowanie?profil={profil_id}")
    motyw = request.session.get("motyw")
    zaloguj(request, pracownik)
    if motyw:
        request.session["motyw"] = motyw
    return przekieruj("/kalendarz")


@trasy.post("/wyloguj")
async def wyloguj_sie(request: Request):
    wyloguj(request)
    return przekieruj("/logowanie")


def _adres_tego_komputera(request: Request) -> bool:
    """Kreator działa tylko pod adresem localhost/127.0.0.1, także gdy obca strona podszywa się pod nazwę hosta."""
    host = (request.headers.get("host") or "").lower()
    host = host[1:].split("]")[0] if host.startswith("[") else host.rsplit(":", 1)[0] if host.count(":") == 1 else host
    return host in ("localhost", "127.0.0.1", "::1")


@trasy.get("/kreator")
async def kreator(request: Request, conn=Depends(baza)):
    if not _adres_tego_komputera(request):
        return Response("Kreator otwórz na komputerze salonu pod adresem http://localhost.", status_code=400)
    if dostep.czy_skonfigurowany(conn):
        return przekieruj("/logowanie")
    return strona(request, "kreator.html", conn, {"dane": {}})


@trasy.post("/kreator")
async def kreator_zapisz(request: Request, conn=Depends(baza)):
    if not _adres_tego_komputera(request):
        return Response("Kreator otwórz na komputerze salonu pod adresem http://localhost.", status_code=400)
    if dostep.czy_skonfigurowany(conn):
        return przekieruj("/logowanie")
    dane = await formularz(request)
    tryb = dane.get("sposob")
    if tryb and tryb not in ("lokalny", "https", "serwer"):
        return Response(status_code=400)
    if tryb:
        konf = serwer.wczytaj_konfiguracje()
        konf["tryb"] = tryb
        if tryb == "serwer":
            try:
                port = int(dane.get("port") or "8501")
                konf.update(serwer.sprawdz_konfiguracje(tryb, port, konf["port_certyfikatu"], "",
                                                        dane.get("publiczny", "")))
            except ValueError as e:
                return strona(request, "kreator.html", conn, {"dane":dane,"blad":str(e)}, 400)
        serwer.zapisz_konfiguracje(konf)
    try:
        kod = dostep.kreator(conn, dane.get("nazwa_salonu", ""), dane.get("imie", ""), dane.get("pin", ""),
                             dane.get("haslo", ""), dane.get("haslo2", ""))
    except BladDanych as blad:
        return strona(request, "kreator.html", conn, {"dane": dane, "blad": str(blad)}, 400)
    zachowaj_kod(request, kod)
    request.session["kreator_zakonczony"] = True
    return strona(request, "kod_odzyskiwania.html", conn, {"kod": kod, "dalej": "/kreator/gotowe"})


@trasy.get("/kreator/gotowe")
async def kreator_gotowe(request: Request, conn=Depends(baza)):
    if not dostep.czy_skonfigurowany(conn):
        return przekieruj("/kreator")
    if not request.session.get("kreator_zakonczony"):
        return przekieruj("/logowanie")
    konf = serwer.wczytaj_konfiguracje()
    cert = {}
    if konf["tryb"] == "https":
        serwer.przygotuj_certyfikaty(konf, ustawienia(conn)["nazwa_salonu"], zaufaj=False)
        cert = serwer.informacje_o_certyfikacie()
    return strona(request, "kreator_gotowe.html", conn, {"https": konf["tryb"] == "https", "cert":cert})


@trasy.post("/kreator/gotowe")
async def kreator_uruchom(request: Request, conn=Depends(baza)):
    if not dostep.czy_skonfigurowany(conn) or not request.session.pop("kreator_zakonczony", None):
        return przekieruj("/logowanie")
    konf = serwer.wczytaj_konfiguracje()
    schemat = "https" if konf["tryb"] == "https" else "http"
    port = getattr(request.app.state, "port_wymuszony", None) or konf["port"]
    request.app.state.gotowy = False
    serwer.PONOWNE_URUCHOMIENIE.set()
    return strona(request, "kreator_restart.html", conn, {"adres": f"{schemat}://localhost:{port}", "https":schemat=="https"})


@trasy.get("/odzyskiwanie")
async def odzyskiwanie(request: Request, conn=Depends(baza)):
    return strona(request, "odzyskiwanie.html", conn, {})


@trasy.post("/odzyskiwanie")
async def odzyskiwanie_zapisz(request: Request, conn=Depends(baza)):
    dane = await formularz(request)
    try:
        kod, blad = dostep.odzyskaj_haslo(conn, dane.get("kod", ""), dane.get("haslo", ""), dane.get("haslo2", ""),
                                          adres_klienta(request), dane.get("pin", ""))
    except BladDanych as wyjatek:
        kod, blad = None, str(wyjatek)
    if not kod:
        return strona(request, "odzyskiwanie.html", conn, {"blad": blad}, 400)
    komunikat(request, "Nowe hasło administratora zostało zapisane.")
    zachowaj_kod(request, kod)
    request.session["kreator_zakonczony"] = True
    return strona(request, "kod_odzyskiwania.html", conn, {"kod": kod, "dalej": "/kreator/gotowe"})




@trasy.get("/administrator")
async def administrator(request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj_pinu_wlascicielki(request, conn)
    powrot = request.query_params.get("powrot") or "/wiecej"
    if not powrot.startswith("/") or powrot.startswith("//"):
        powrot = "/wiecej"
    if uzytkownik["admin"]:
        return przekieruj(powrot)
    return strona(request, "administrator.html", conn, {"uzytkownik": uzytkownik, "powrot": powrot})


@trasy.post("/tryb-administratora")
async def tryb_administratora(request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj_pinu_wlascicielki(request, conn)
    dane = await formularz(request)
    powrot = dane.get("powrot") or "/wiecej"
    if not powrot.startswith("/") or powrot.startswith("//"):
        powrot = "/wiecej"
    ok, blad = dostep.sprawdz_haslo_admina(conn, dane.get("haslo", ""), adres_klienta(request))
    if not ok:
        komunikat(request, blad, "blad")
        return przekieruj(f"/administrator?powrot={quote(powrot)}" if powrot != "/wiecej" else powrot)
    stan = request.app.state.sesje[request.session["sid"]]
    stan["admin_do"] = int(time.time()) + CZAS_TRYBU_ADMINA
    stan["haslo"] = skrot_sekretu(ustawienia(conn).get("haslo_admina"))
    komunikat(request, f"Tryb administratora włączony na maksymalnie 30 minut ({uzytkownik['nazwa']}).")
    return przekieruj(powrot)


@trasy.post("/tryb-administratora/wylacz")
async def tryb_administratora_wylacz(request: Request):
    request.app.state.sesje.get(request.session.get("sid"), {}).pop("admin_do", None)
    return przekieruj("/wiecej")


@trasy.post("/sesja/aktywnosc")
@trasy.post("/sesja/stan")
async def stan_sesji(request: Request, conn=Depends(baza)):
    p = biezacy(request, conn)
    if not p:
        return Response(status_code=401)
    return {"admin": p["admin_sekundy"], "sesja": p["sesja_sekundy"]}


@trasy.get("/kod-odzyskiwania.pdf")
async def kod_pdf(request: Request, conn=Depends(baza)):
    kod = odbierz_kod(request)
    if not kod:
        komunikat(request, "Kartkę z kodem można pobrać tylko raz, zaraz po jego utworzeniu.", "info")
        return przekieruj("/logowanie")
    return pdf(dokumenty.kod_odzyskiwania(kod, ustawienia(conn).get("nazwa_salonu", "")), "kod_odzyskiwania.pdf")
