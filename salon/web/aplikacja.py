import secrets
from urllib.parse import urlsplit

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, PlainTextResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.middleware.sessions import SessionMiddleware

from .. import WERSJA
from ..baza import polaczenie, przygotuj_baze
from ..konfiguracja import KATALOG_STATYCZNY, MAKS_WIELKOSC_PLIKU
from ..logika.bledy import zapisz_blad
from ..logika.rozliczenia import automatyczne_zamkniecie_zaleglych
from ..narzedzia import dzisiaj
from . import admin, finanse, grafik, kadra, kalendarz, klienci, logowanie, magazyn, rodo, rozlicz, wiecej, uzgodnienie
from .wspolne import Przekierowanie

METODY_ZAPISU = {"POST", "PUT", "PATCH", "DELETE"}
# Skrypty i style w szablonach są częściowo wbudowane, dlatego 'unsafe-inline'. Polityka blokuje obce źródła,
# osadzanie w ramkach, wysyłanie formularzy na inne strony i połączenia z innymi serwerami.
POLITYKA_TRESCI = ("default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
                   "img-src 'self' data: blob:; font-src 'self'; connect-src 'self'; object-src 'none'; "
                   "base-uri 'none'; form-action 'self'; frame-ancestors 'none'")


class StraznikZrodla(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        if request.method in METODY_ZAPISU:
            zrodlo = request.headers.get("origin") or request.headers.get("referer")
            if zrodlo == "null":
                return PlainTextResponse("Żądanie z obcej strony zostało zablokowane.", status_code=403)
            if zrodlo:
                host = urlsplit(zrodlo).netloc
                if host and host != request.headers.get("host"):
                    return PlainTextResponse("Żądanie z obcej strony zostało zablokowane.", status_code=403)
        odpowiedz = await call_next(request)
        odpowiedz.headers.setdefault("X-Content-Type-Options", "nosniff")
        odpowiedz.headers.setdefault("X-Frame-Options", "DENY")
        odpowiedz.headers.setdefault("Referrer-Policy", "same-origin")
        odpowiedz.headers.setdefault("Content-Security-Policy", POLITYKA_TRESCI)
        if request.url.path.startswith(("/zdjecie/",)) or request.method == "GET" and not request.url.path.startswith(
                ("/statyczne/", "/sw.js", "/manifest")):
            odpowiedz.headers.setdefault("Cache-Control", "no-store")
        return odpowiedz


MB = 1024 * 1024
BEZ_LOGOWANIA = ("/logowanie", "/odzyskiwanie", "/kreator", "/wyloguj", "/tryb-administratora", "/sesja/")


def limit_zadania(sciezka: str) -> int:
    if sciezka == "/kopie/przywroc":
        return MAKS_WIELKOSC_PLIKU * 20 + MB
    if sciezka == "/rozlicz" or sciezka.startswith("/wizyta/"):
        return 2 * MAKS_WIELKOSC_PLIKU + 2 * MB
    if sciezka == "/magazyn/ksef":
        return 6 * MB
    if sciezka.startswith(BEZ_LOGOWANIA):
        return 64 * 1024
    return 4 * MB


class ZbytDuzeZadanie(Exception):
    pass


class LimitWielkosci:
    """Odrzuca zbyt duże żądania, zanim zostaną zapisane na dysku."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] not in METODY_ZAPISU:
            return await self.app(scope, receive, send)
        limit = limit_zadania(scope["path"])
        dlugosc = dict(scope["headers"]).get(b"content-length")
        if dlugosc is not None:
            try:
                za_duze = int(dlugosc) > limit
            except ValueError:
                za_duze = True
            if za_duze:
                return await PlainTextResponse("Przesłany plik jest za duży.", status_code=413)(scope, receive, send)
        odebrano = 0
        rozpoczeto = False

        async def odbierz():
            nonlocal odebrano
            wiadomosc = await receive()
            if wiadomosc["type"] == "http.request":
                odebrano += len(wiadomosc.get("body", b""))
                if odebrano > limit:
                    raise ZbytDuzeZadanie()
            return wiadomosc

        async def wyslij(wiadomosc):
            nonlocal rozpoczeto
            rozpoczeto = rozpoczeto or wiadomosc["type"] == "http.response.start"
            await send(wiadomosc)

        try:
            await self.app(scope, odbierz, wyslij)
        except ZbytDuzeZadanie:
            if not rozpoczeto:
                await PlainTextResponse("Przesłany plik jest za duży.", status_code=413)(scope, receive, send)


class ZapisBledow(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        try:
            return await call_next(request)
        except ZbytDuzeZadanie:
            raise
        except Exception as wyjatek:
            zapisz_blad(request.method, request.url.path, wyjatek)
            raise


class ZamykanieMiesiecy(BaseHTTPMiddleware):
    sprawdzono = None

    async def dispatch(self, request: Request, call_next):
        dzis = dzisiaj().isoformat()
        if ZamykanieMiesiecy.sprawdzono != dzis:
            ZamykanieMiesiecy.sprawdzono = dzis
            with polaczenie() as conn:
                automatyczne_zamkniecie_zaleglych(conn)
        return await call_next(request)


def utworz_aplikacje(https: bool = False) -> FastAPI:
    przygotuj_baze()
    app = FastAPI(title="Salon Fryzjerski", version=WERSJA, docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(ZamykanieMiesiecy)
    app.add_middleware(ZapisBledow)
    app.add_middleware(StraznikZrodla)
    app.add_middleware(LimitWielkosci)
    app.state.sesje = {}
    app.state.kody_do_wydruku = {}
    app.state.gotowy = False
    app.add_middleware(SessionMiddleware, secret_key=secrets.token_urlsafe(48), session_cookie="salon_sesja",
                       max_age=None, same_site="strict", https_only=https)

    @app.get("/gotowosc")
    async def gotowosc():
        return PlainTextResponse("salon-gotowy" if app.state.gotowy else "start",
                                 status_code=200 if app.state.gotowy else 503,
                                 headers={"Access-Control-Allow-Origin": "*", "Cache-Control": "no-store"})
    app.mount("/statyczne", StaticFiles(directory=str(KATALOG_STATYCZNY)), name="statyczne")

    @app.exception_handler(Przekierowanie)
    async def obsluz_przekierowanie(request: Request, wyjatek: Przekierowanie):
        if request.headers.get("hx-request"):
            return Response(status_code=204, headers={"HX-Redirect": wyjatek.adres})
        return RedirectResponse(wyjatek.adres, status_code=303)

    @app.get("/")
    async def start():
        return RedirectResponse("/kalendarz", status_code=303)

    @app.get("/manifest.webmanifest")
    async def manifest():
        return FileResponse(KATALOG_STATYCZNY / "manifest.webmanifest", media_type="application/manifest+json")

    @app.get("/sw.js")
    async def service_worker():
        tresc = (KATALOG_STATYCZNY / "sw.js").read_text(encoding="utf-8").replace("__WERSJA__", WERSJA)
        return Response(tresc, media_type="text/javascript",
                        headers={"Service-Worker-Allowed": "/", "Cache-Control": "no-cache"})

    for modul in (logowanie, kalendarz, rozlicz, klienci, wiecej, finanse, magazyn, grafik, kadra, admin, rodo, uzgodnienie):
        app.include_router(modul.trasy)
    return app
