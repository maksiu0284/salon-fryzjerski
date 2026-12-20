"""Test prawdziwego AppImage, bez FUSE, w nowym katalogu tymczasowym.

Nie wymaga modułów zewnętrznych na komputerze testującym i nie dotyka bazy salonu.
Opcja --stara-baza przyjmuje wyłącznie syntetyczny fixture 4.0.1 z poprzedniego testu.
"""
import argparse
import contextlib
import datetime
import http.cookiejar
import json
import os
from pathlib import Path
import shutil
import signal
import socket
import sqlite3
import ssl
import subprocess
import tempfile
import time
import urllib.parse
import urllib.request
import zipfile


def port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def sql(db, statement):
    with sqlite3.connect(db) as c:
        return c.execute(statement).fetchall()


def historyczne(db, kolumny=None):
    """Porównanie wszystkich starych kolumn, bez ustawień wersji i kopii."""
    with sqlite3.connect(db) as c:
        if kolumny is None:
            tabele = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")
                      if not r[0].startswith("sqlite_") and r[0] != "ustawienia"]
            kolumny = {t: [r[1] for r in c.execute(f'PRAGMA table_info("{t}")')] for t in tabele}
        dane = {}
        for t, pola in kolumny.items():
            lista = ", ".join('"' + p.replace('"', '""') + '"' for p in pola)
            dane[t] = sorted(c.execute(f'SELECT {lista} FROM "{t}"').fetchall(), key=repr)
        return kolumny, dane


class Klient:
    def __init__(self, root, ca=None):
        self.root = root
        handlers = [urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()),
                    urllib.request.ProxyHandler({})]
        if ca:
            handlers.append(urllib.request.HTTPSHandler(context=ssl.create_default_context(cafile=str(ca))))
        self.opener = urllib.request.build_opener(*handlers)

    def request(self, path, data=None):
        body = urllib.parse.urlencode(data).encode() if data is not None else None
        with self.opener.open(self.root + path, data=body, timeout=4) as response:
            return response.geturl(), response.read()

    def login(self, password):
        self.request("/logowanie", {"profil": "1", "pin": "111111"})
        self.request("/tryb-administratora", {"haslo": password, "powrot": "/wiecej"})


@contextlib.contextmanager
def serwer(image, home, config, dane=None):
    data = dane or home / "SalonFryzjerski"
    data.mkdir(parents=True, exist_ok=True)
    (data / "serwer.json").write_text(json.dumps(config), encoding="utf-8")
    p = port()
    env = {k: v for k, v in os.environ.items() if not k.startswith(("PYTHON", "SALON_"))}
    env.update(HOME=str(home), PATH="/usr/bin:/bin")
    if dane:
        env["SALON_DANE"] = str(dane)
    log_path = home / f"serwer-{p}.log"
    with log_path.open("w") as log:
        proc = subprocess.Popen(
            [str(image), "--appimage-extract-and-run", "--bez-przegladarki", "--nie-ufaj", "--port", str(p)]
            + (["--aktualizuj"] if (data / "salon4.db").is_file() else []),
            env=env, cwd=home, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            root = f"http://127.0.0.1:{p}"
            if config["tryb"] == "https":
                root = f"https://localhost:{p}"
            deadline = time.monotonic() + 60
            while True:
                if proc.poll() is not None:
                    raise AssertionError(log_path.read_text())
                try:
                    client = Klient(root, data / "certyfikaty/certyfikat-salonu.crt"
                                    if config["tryb"] == "https" else None)
                    client.request("/")
                    break
                except (OSError, ssl.SSLError):
                    if time.monotonic() >= deadline:
                        raise AssertionError(log_path.read_text())
                    time.sleep(0.1)
            yield client, data
        finally:
            if proc.poll() is None:
                os.killpg(proc.pid, signal.SIGINT)
            try:
                proc.wait(timeout=15)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.wait()
                raise AssertionError("Proces nie zakończył się po Ctrl+C.")
        assert "Traceback (most recent call last)" not in log_path.read_text(), log_path.read_text()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("appimage", type=Path)
    ap.add_argument("--stara-baza", type=Path)
    args = ap.parse_args()
    image = args.appimage.resolve()
    with tempfile.TemporaryDirectory(prefix="salon-appimage-qa-") as tmp:
        home = Path(tmp)
        missing = home / "brak-bazy"
        env = dict(os.environ, HOME=str(home), SALON_DANE=str(missing))
        refused = subprocess.run([str(image), "--appimage-extract-and-run", "--aktualizuj"],
                                 env=env, capture_output=True, text=True, timeout=30)
        assert refused.returncode == 2 and "Brak istniejącej bazy" in refused.stderr
        assert not (missing / "salon4.db").exists()
        print("OK: --aktualizuj odmawia startu bez istniejącej bazy.")
        with serwer(image, home, {"tryb": "serwer"}) as (client, data):
            assert "Pierwsze uruchomienie" in client.request("/kreator")[1].decode()
            assert client.request("/statyczne/ikony/ikona-192.png")[1].startswith(b"\x89PNG")
            assert len(client.request("/statyczne/salon.css")[1]) > 1000
            assert len(client.request("/statyczne/czcionki/Roboto-Regular.ttf")[1]) > 10000
            client.request("/kreator", {
                "nazwa_salonu": "Test binarnego AppImage", "imie": "Test", "pin": "111111",
                "haslo": "Testowe-haslo-123!", "haslo2": "Testowe-haslo-123!"})
            client.login("Testowe-haslo-123!")
            assert "Pomoc i instrukcje" in client.request("/pomoc")[1].decode()
            month = datetime.date.today().isoformat()[:7]
            assert client.request(f"/miesiac/{month}/pdf")[1].startswith(b"%PDF")
            assert sql(data / "salon4.db", "PRAGMA integrity_check") == [("ok",)]
            assert data == home / "SalonFryzjerski"
            assert b"4.1.0-rc1" not in client.request("/pomoc")[1]
            print("OK: start z własnym Pythonem, katalog SalonFryzjerski, kreator, PIN, admin, zasoby i PDF.")
        with serwer(image, home, {"tryb": "https", "adres_nasluchu": "127.0.0.1",
                                 "port_certyfikatu": port()}) as (client, data):
            client.login("Testowe-haslo-123!")
            assert "Pomoc i instrukcje" in client.request("/pomoc")[1].decode()
            assert not (data / "certyfikaty/.zainstalowany_lokalnie").exists()
            print("OK: restart, HTTPS, certyfikat lokalny, bez instalacji CA na komputerze.")
        if args.stara_baza:
            blocked = home / "blad-kopii"
            blocked.mkdir()
            shutil.copy2(args.stara_baza, blocked / "salon4.db")
            (blocked / "kopie").write_text("Plik blokujący utworzenie katalogu kopii.", encoding="utf-8")
            env["SALON_DANE"] = str(blocked)
            refused = subprocess.run([str(image), "--appimage-extract-and-run", "--aktualizuj"],
                                     env=env, capture_output=True, text=True, timeout=30)
            assert refused.returncode == 2 and "kopii przed aktualizacją" in refused.stderr
            assert sql(blocked / "salon4.db",
                       "SELECT wartosc FROM ustawienia WHERE klucz='wersja_schematu'") == [("2",)]
            assert historyczne(blocked / "salon4.db")[1] == historyczne(args.stara_baza)[1]
            print("OK: gotowy AppImage zatrzymuje aktualizację po błędzie kopii; baza pozostaje w schemacie 2.")
            old = home / "kopia-starej-bazy"
            old.mkdir()
            shutil.copy2(args.stara_baza, old / "salon4.db")
            before = sql(old / "salon4.db", "SELECT COUNT(*) FROM wizyty")
            stock = sql(old / "salon4.db", "SELECT SUM(pozostalo) FROM partie")
            kolumny, records = historyczne(old / "salon4.db")
            with serwer(image, home, {"tryb": "serwer"}, dane=old) as (client, data):
                assert sql(data / "salon4.db", "SELECT COUNT(*) FROM wizyty") == before
                assert sql(data / "salon4.db", "SELECT SUM(pozostalo) FROM partie") == stock
                assert sql(data / "salon4.db", "PRAGMA integrity_check") == [("ok",)]
                assert not sql(data / "salon4.db", "PRAGMA foreign_key_check")
                assert list((data / "kopie").glob("przed-4.1.0-*.db"))
                assert historyczne(data / "salon4.db", kolumny)[1] == records
                backups = list((data / "kopie/aktualizacje").glob("*/*.zip"))
                assert len(backups) == 1
                with zipfile.ZipFile(backups[0]) as z:
                    assert z.testzip() is None
                    z.extract("salon4.db", home / "sprawdzenie-kopii")
                assert historyczne(home / "sprawdzenie-kopii/salon4.db", kolumny)[1] == records
                assert sql(home / "sprawdzenie-kopii/salon4.db",
                           "SELECT wartosc FROM ustawienia WHERE klucz='wersja_schematu'") == [("2",)]
                client.login("Bardzo-dobre-haslo1")
                url, body = client.request("/finanse")
                assert url.endswith("/uzgodnienie") and b"Uzgodnienie" in body
                uzgodnienia = sql(data / "salon4.db", "SELECT * FROM uzgodnienia")
                # Logowanie świadomie dopisuje dziennik logowań; restart porównujemy
                # ze stanem już po tym logowaniu, nie ze stanem sprzed niego.
                po_logowaniu = historyczne(data / "salon4.db", kolumny)[1]
                print(f"OK: migracja 4.0.1, kopia ZIP schematu 2, {len(records)} tabel historycznych bez zmiany rekordów, kreator.")
            with serwer(image, home, {"tryb": "serwer"}, dane=old) as (client, data):
                assert sql(data / "salon4.db", "SELECT * FROM uzgodnienia") == uzgodnienia
                assert len(list((data / "kopie/aktualizacje").glob("*/*.zip"))) == 1
                assert historyczne(data / "salon4.db", kolumny)[1] == po_logowaniu
                print("OK: ponowne uruchomienie nie powiela uzgodnień ani kopii aktualizacyjnej.")
        print("OK: wszystkie procesy AppImage zakończone po SIGINT.")


if __name__ == "__main__":
    main()
