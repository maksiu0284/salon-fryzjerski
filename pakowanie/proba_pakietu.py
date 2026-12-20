"""Test startu i ponownego otwarcia zainstalowanej aplikacji bez pracy na danych użytkownika."""
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
import urllib.request
from contextlib import closing

exe = str(Path(sys.argv[1]).resolve())
with TemporaryDirectory() as tmp:
    env = dict(os.environ, SALON_DANE=tmp)
    for opcje in [[], ["--aktualizuj"]]:
        p = subprocess.Popen([exe, "--nie-ufaj", "--bez-przegladarki", "--port", "18545", *opcje], env=env)
        try:
            for _ in range(80):
                if p.poll() is not None:
                    raise RuntimeError(f"Serwer zakończył pracę: {p.returncode}")
                try:
                    with urllib.request.urlopen("http://127.0.0.1:18545/kreator", timeout=3) as r:
                        assert "Pierwsze uruchomienie" in r.read().decode()
                    break
                except OSError:
                    time.sleep(.5)
            else:
                raise RuntimeError("Nie można otworzyć kreatora")
        finally:
            p.terminate()
            p.wait(timeout=15)
        with closing(sqlite3.connect(Path(tmp)/"salon4.db")) as c:
            assert c.execute("pragma integrity_check").fetchone()[0] == "ok"
            assert c.execute("select count(*) from pracownicy").fetchone()[0] == 0
    print("OK: pierwsze uruchomienie i ponowny start")
