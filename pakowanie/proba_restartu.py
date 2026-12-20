"""Pełne przejście kreatora na HTTPS i zatrzymanie w trakcie obsługi żądania."""
import asyncio
import http.cookiejar
import os
from pathlib import Path
import queue
import socket
import ssl
import sys
import tempfile
import threading
from types import SimpleNamespace
import urllib.parse
import urllib.request

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
with tempfile.TemporaryDirectory() as tmp:
    os.environ["SALON_DANE"] = tmp
    from salon import serwer, __main__
    from salon.web import aplikacja
    from salon.baza import polaczenie, zapisz_ustawienie, ustawienie
    with socket.socket() as s, socket.socket() as cert:
        s.bind(("127.0.0.1", 0))
        cert.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
        serwer.zapisz_konfiguracje(dict(tryb="https", port=port, port_certyfikatu=cert.getsockname()[1],
                                       adres_nasluchu="127.0.0.1"))
    args = SimpleNamespace(okno=True, port=port, stop=threading.Event(), kolejka=queue.Queue(),
                           bez_https=False, bez_przegladarki=True, nie_ufaj=True, aktualizuj=False, nowe_haslo=False)
    oryginal = aplikacja.utworz_aplikacje
    def fabryka(https):
        app = oryginal(https)
        @app.post("/proba")
        async def proba():
            args.stop.set()
            await asyncio.sleep(1.4)
            with polaczenie() as c:
                zapisz_ustawienie(c, "proba", "zapisano")
            return True
        return app
    aplikacja.utworz_aplikacje = fabryka
    w = threading.Thread(target=__main__.start, args=(args,), daemon=True)
    w.start()
    try:
        adres = args.kolejka.get(timeout=20)[1][0][1]
        assert adres.startswith("http://")
        klient = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        dane = dict(sposob="https", nazwa_salonu="Salon QA", imie="Test", pin="111111",
                    haslo="Testowe-haslo-123!",haslo2="Testowe-haslo-123!")
        klient.open(adres+"/kreator", urllib.parse.urlencode(dane).encode(), timeout=10).read()
        assert b"SHA-256" in klient.open(adres+"/kreator/gotowe", timeout=10).read()
        assert b"/gotowosc" in klient.open(adres+"/kreator/gotowe", b"", timeout=10).read()
        adres = args.kolejka.get(timeout=20)[1][0][1]
        assert adres.startswith("https://")
        ctx = ssl.create_default_context(cafile=str(serwer.plik_ca()))
        assert urllib.request.urlopen(adres+"/gotowosc", context=ctx, timeout=5).read() == b"salon-gotowy"
        assert urllib.request.urlopen(adres+"/proba", b"", context=ctx, timeout=10).read() == b"true"
    finally:
        args.stop.set()
        w.join(15)
    assert not w.is_alive()
    with polaczenie() as c:
        assert ustawienie(c, "proba") == "zapisano"
        assert c.execute("pragma integrity_check").fetchone()[0] == "ok"
    print("OK: kreator HTTP, restart HTTPS, gotowość i zapis podczas zamykania.")
