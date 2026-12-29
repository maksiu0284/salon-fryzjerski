"""Próba gotowych paczek na jednorazowej maszynie (GitHub Actions). Dane wyłącznie fikcyjne.

Instalacja poprzedniej wersji, kreator z HTTPS i dane testowe, aktualizacja do nowej wersji z zachowaniem danych,
kopia przed aktualizacją, HTTPS bez przejścia na HTTP, restart bez zalogowanych osób, ponowna instalacja
i odinstalowanie z pozostawieniem danych.

Użycie:
  python pakowanie/proba_aktualizacji.py windows NOWY-Setup.exe STARY-Setup.exe
  python pakowanie/proba_aktualizacji.py deb NOWY.deb STARY.deb          (wymaga sudo)
  python pakowanie/proba_aktualizacji.py appimage NOWY.AppImage STARY.AppImage
Katalog domowy programu jest tymczasowy (HOME / USERPROFILE), więc prawdziwe dane nie są używane.
"""
import http.cookiejar
import os
import re
import shutil
import signal
import socket
import sqlite3
import ssl
import stat
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRYB, NOWY, STARY = sys.argv[1], str(Path(sys.argv[2]).resolve()), str(Path(sys.argv[3]).resolve())
WERSJA = re.search(r'^WERSJA = "(.+)"$', (ROOT / "salon/__init__.py").read_text(encoding="utf-8"), re.M)[1]
PIN, HASLO = "111111", "Testowe-haslo-123!"
DOM = Path(tempfile.mkdtemp(prefix="salon-proba-"))
DANE = DOM / "SalonFryzjerski"
INSTALACJA = DOM / "Program"
ENV = dict(os.environ, HOME=str(DOM), USERPROFILE=str(DOM))
ENV.pop("SALON_DANE", None)


def krok(opis):
    print(f"== {opis}", flush=True)


def wolny_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


PORT, PORT_CERT = wolny_port(), 8502


def uruchom_polecenie(polecenie, **kw):
    print("$", " ".join(map(str, polecenie)), flush=True)
    wynik = subprocess.run(polecenie, **kw)
    if wynik.returncode:
        raise SystemExit(f"Kod {wynik.returncode}: {polecenie}")
    return wynik


def instaluj(paczka):
    if TRYB == "windows":
        uruchom_polecenie([paczka, "/VERYSILENT", "/NORESTART", "/SUPPRESSMSGBOXES", f"/DIR={INSTALACJA}"])
        subprocess.run(["taskkill", "/IM", "Salon.exe", "/T", "/F"], capture_output=True)
        return INSTALACJA / "Salon.exe"
    if TRYB == "deb":
        uruchom_polecenie(["sudo", "apt-get", "install", "-y", "--allow-downgrades", paczka])
        return Path("/opt/salon-fryzjerski/AppRun")
    cel = DOM / "Salon.AppImage"
    shutil.copy2(paczka, cel)
    cel.chmod(0o755)
    return cel


def odinstaluj(program):
    if TRYB == "windows":
        uruchom_polecenie([str(INSTALACJA / "unins000.exe"), "/VERYSILENT", "/NORESTART", "/SUPPRESSMSGBOXES"])
        for _ in range(60):
            if not program.exists():
                break
            time.sleep(1)
    elif TRYB == "deb":
        uruchom_polecenie(["sudo", "dpkg", "-r", "salon-fryzjerski"])
    else:
        program.unlink()
    if program.exists():
        raise SystemExit("Program nie został usunięty")


def start(program, *opcje):
    polecenie = [str(program), "--konsola", "--bez-przegladarki", "--nie-ufaj", "--port", str(PORT), *opcje]
    if TRYB == "appimage":
        polecenie.insert(1, "--appimage-extract-and-run")
    print("$", " ".join(polecenie), flush=True)
    if TRYB == "windows":
        return subprocess.Popen(polecenie, env=ENV)
    return subprocess.Popen(polecenie, env=ENV, start_new_session=True)


def zatrzymaj(p):
    if TRYB == "windows":
        subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True)
    else:
        # Cała grupa: AppImage i ponowne uruchomienie z HTTPS tworzą procesy potomne.
        try:
            os.killpg(p.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
    try:
        p.wait(30)
    except subprocess.TimeoutExpired:
        p.kill()
        p.wait(10)
    if TRYB != "windows":
        for _ in range(30):
            try:
                os.killpg(p.pid, 0)
            except ProcessLookupError:
                break
            time.sleep(1)
        else:
            os.killpg(p.pid, signal.SIGKILL)
    time.sleep(2)


def kontekst():
    ctx = ssl.create_default_context(cafile=str(DANE / "certyfikaty" / "certyfikat-salonu.crt"))
    return ctx


class Klient:
    def __init__(self, baza, ctx=None):
        self.baza, self.jar = baza, http.cookiejar.CookieJar()
        uchwyty = [urllib.request.HTTPCookieProcessor(self.jar), BezPrzekierowan()]
        if ctx:
            uchwyty.append(urllib.request.HTTPSHandler(context=ctx))
        self.op = urllib.request.build_opener(*uchwyty)

    def get(self, sciezka):
        try:
            with self.op.open(self.baza + sciezka, timeout=20) as r:
                return r.status, r.headers, r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            return e.code, e.headers, e.read().decode("utf-8", "replace")

    def post(self, sciezka, dane):
        zad = urllib.request.Request(self.baza + sciezka, urllib.parse.urlencode(dane, doseq=True).encode(),
                                     headers={"Origin": self.baza})
        try:
            with self.op.open(zad, timeout=60) as r:
                return r.status, r.headers, r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            return e.code, e.headers, e.read().decode("utf-8", "replace")


class BezPrzekierowan(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **kw):
        return None


def czekaj(adres, ctx=None, proces=None, oczekiwane=b"salon-gotowy", sekundy=180):
    uchwyty = [urllib.request.HTTPSHandler(context=ctx)] if ctx else []
    op = urllib.request.build_opener(*uchwyty)
    for _ in range(sekundy * 2):
        if proces is not None and proces.poll() is not None:
            raise SystemExit(f"Program zakończył pracę: {proces.returncode}")
        try:
            with op.open(adres, timeout=3) as r:
                if oczekiwane in r.read():
                    return
        except (OSError, ssl.SSLError):
            pass
        time.sleep(.5)
    raise SystemExit(f"Brak odpowiedzi: {adres}")


def liczby():
    with closing(sqlite3.connect(DANE / "salon4.db")) as c:
        assert c.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        return {t: c.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]  # nosec B608 – stała lista tabel
                for t in ("pracownicy", "uslugi", "rezerwacje", "klienci")}


HTTP = f"http://127.0.0.1:{PORT}"
HTTPS = f"https://127.0.0.1:{PORT}"

krok(f"Poprzednia wersja: instalacja i kreator ({TRYB})")
program = instaluj(STARY)
p = start(program)
try:
    czekaj(HTTP + "/kreator", proces=p, oczekiwane=b"Pierwsze uruchomienie")
    k = Klient(HTTP)
    k.get("/kreator")
    kod, _, _ = k.post("/kreator", {"sposob": "https", "nazwa_salonu": "Salon Próbny", "imie": "Ilona", "pin": PIN,
                                    "haslo": HASLO, "haslo2": HASLO})
    assert kod == 200, kod
    assert k.get("/kreator/gotowe")[0] == 200
    k.post("/kreator/gotowe", {})
    czekaj(HTTPS + "/gotowosc", kontekst(), p)
    k = Klient(HTTPS, kontekst())
    kod, h, _ = k.post("/logowanie", {"profil": "1", "pin": PIN})
    assert kod == 303 and h["location"] == "/kalendarz", (kod, h)
    k.post("/tryb-administratora", {"haslo": HASLO, "powrot": "/wiecej"})
    k.post("/kadra/pracownik", {"nazwa": "Anna Próbna", "pin": "222222", "podstawa": "1000",
                                "prowizja_damskie": "40", "prowizja_meskie": "30", "prowizja_sprzedaz": "10"})
    k.post("/kadra/usluga", {"nazwa": "Strzyżenie próbne", "kategoria": "Strzyżenie", "rodzaj": "Damska",
                             "cena": "80", "czas_min": "45"})
    with closing(sqlite3.connect(DANE / "salon4.db")) as c:
        usluga = c.execute("SELECT id FROM uslugi LIMIT 1").fetchone()[0]
    for n, godz in enumerate(("10:00", "12:00", "14:00")):
        k.post("/rezerwacja/nowa", {"data": time.strftime("%Y-%m-%d", time.localtime(time.time() + 86400)),
                                    "godzina": godz, "pracownik_id": "1", "imie": "Jan", "nazwisko": f"Próbny{n}",
                                    "telefon": f"11111111{n + 1}", "uslugi[]": [str(usluga)]})
finally:
    zatrzymaj(p)
przed = liczby()
print("Dane przed aktualizacją:", przed)
assert przed["rezerwacje"] == 3 and przed["pracownicy"] == 2, przed

krok(f"Aktualizacja do {WERSJA}")
program = instaluj(NOWY)
p = start(program, "--aktualizuj")
try:
    czekaj(HTTPS + "/gotowosc", kontekst(), p)
    k = Klient(HTTPS, kontekst())
    assert WERSJA in k.get("/sw.js")[2], "Zainstalowana wersja nie jest " + WERSJA
    try:
        with urllib.request.urlopen(HTTP + "/logowanie", timeout=5) as r:
            raise SystemExit(f"Program odpowiada przez HTTP ({r.status}) mimo trybu HTTPS")
    except (urllib.error.URLError, ConnectionError, OSError):
        pass
    kod, h, _ = k.post("/logowanie", {"profil": "1", "pin": PIN})
    assert kod == 303 and h["location"] == "/kalendarz", (kod, h)
    ciastko = h.get("set-cookie", "").lower()
    assert "secure" in ciastko and "httponly" in ciastko and "samesite=strict" in ciastko, ciastko
    assert "content-security-policy" in {x.lower() for x in h.keys()}
    assert k.get("/kalendarz")[0] == 200
finally:
    zatrzymaj(p)
po = liczby()
print("Dane po aktualizacji:", po)
assert po == przed, "Aktualizacja zmieniła liczbę rekordów"
kopie = list((DANE / "kopie" / "aktualizacje").glob(f"{WERSJA}-*/*.zip"))
assert len(kopie) == 1, kopie
if TRYB != "windows":
    for klucz in (DANE / "certyfikaty").glob("*.key"):
        assert stat.S_IMODE(klucz.stat().st_mode) == 0o600, klucz

krok("Restart: nikt nie jest zalogowany, bez drugiej kopii aktualizacyjnej")
p = start(program, "--aktualizuj")
try:
    czekaj(HTTPS + "/gotowosc", kontekst(), p)
    kod, h, _ = k.get("/kalendarz")
    assert kod == 303 and h["location"] == "/logowanie", (kod, h.get("location"))
finally:
    zatrzymaj(p)
assert len(list((DANE / "kopie" / "aktualizacje").glob(f"{WERSJA}-*/*.zip"))) == 1

if TRYB != "appimage":
    krok("Ponowna instalacja tej samej wersji")
    program = instaluj(NOWY)
    p = start(program, "--aktualizuj")
    try:
        czekaj(HTTPS + "/gotowosc", kontekst(), p)
    finally:
        zatrzymaj(p)
    assert liczby() == przed

krok("Odinstalowanie: program usunięty, dane zostają")
odinstaluj(program)
assert (DANE / "salon4.db").is_file() and liczby() == przed
assert (DANE / "certyfikaty" / "certyfikat-salonu.crt").is_file()
print(f"OK ({TRYB}): instalacja poprzedniej wersji, aktualizacja do {WERSJA} z zachowaniem danych i kopią, HTTPS bez "
      "HTTP, restart bez sesji, ponowna instalacja, odinstalowanie z pozostawieniem danych.", flush=True)
