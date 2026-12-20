import secrets
from urllib.parse import urlsplit

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, PlainTextResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.middleware.sessions import SessionMiddleware

from .. import WERSJA
from ..baza import polaczenie, przygotuj_baze
from ..konfiguracja import KATALOG_STATYCZNY
from ..logika.bledy import zapisz_blad
from ..logika.rozliczenia import automatyczne_zamkniecie_zaleglych
from ..narzedzia import dzisiaj
from . import admin, finanse, grafik, kadra, kalendarz, klienci, logowanie, magazyn, rodo, rozlicz, wiecej, uzgodnienie
from .wspolne import Przekierowanie

METODY_ZAPISU = {"POST", "PUT", "PATCH", "DELETE"}


class StraznikZrodla(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        if request.method in METODY_ZAPISU:
            zrodlo = request.headers.get("origin") or request.headers.get("referer")
            if zrodlo:
                host = urlsplit(zrodlo).netloc
                if host and host != request.headers.get("host"):
                    return PlainTextResponse("Żądanie z obcej strony zostało zablokowane.", status_code=403)
        odpowiedz = await call_next(request)
        odpowiedz.headers.setdefault("X-Content-Type-Options", "nosniff")
        odpowiedz.headers.setdefault("X-Frame-Options", "DENY")
        odpowiedz.headers.setdefault("Referrer-Policy", "same-origin")
        if request.url.path.startswith(("/zdjecie/",)) or request.method == "GET" and not request.url.path.startswith(
                ("/statyczne/", "/sw.js", "/manifest")):
            odpowiedz.headers.setdefault("Cache-Control", "no-store")
        return odpowiedz


class ZapisBledow(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        try:
            return await call_next(request)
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
    app.state.sesje = {}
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
