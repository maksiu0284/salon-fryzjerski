import os, sys, traceback
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fastapi.testclient import TestClient
from salon.web.aplikacja import utworz_aplikacje
from salon.baza import polaczenie
from salon.narzedzia import dzisiaj

app = utworz_aplikacje()
def klient(pid, pin):
    c = TestClient(app, raise_server_exceptions=True)
    r = c.post("/logowanie", data={"profil": pid, "pin": pin}, follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/kalendarz", (r.status_code, r.headers.get("location"))
    return c
with polaczenie() as conn:
    rez = [r[0] for r in conn.execute("SELECT id FROM rezerwacje ORDER BY id")]
    wiz = [r[0] for r in conn.execute("SELECT id FROM wizyty ORDER BY id")]
    kl = [r[0] for r in conn.execute("SELECT id FROM klienci ORDER BY id")]
d = dzisiaj().isoformat(); m = d[:7]
trasy = ["/kalendarz", f"/kalendarz?d={d}&widok=tydzien", "/kalendarz?p=2", f"/rezerwacja/{rez[0]}", f"/rezerwacja/{rez[0]}?panel=1",
         f"/rezerwacja/{rez[0]}/edycja", "/rezerwacja/nowa", f"/rezerwacja/nowa?d={d}&g=13:00&p=2&t=500000001",
         "/rozlicz", f"/rozlicz?rezerwacja={rez[-1]}", "/rozlicz?nowa=1", f"/wizyta/{wiz[0]}", f"/wizyta/{wiz[0]}/edycja",
         "/klienci", f"/klient/{kl[0]}", "/szukaj?q=nowak", "/szukaj?q=601&filtr=wszystkie", "/szukaj?q=&filtr=nieobecnosci",
         "/klienci/podpowiedz?telefon=601", "/wiecej", f"/miesiac/{m}", "/finanse", "/magazyn", "/grafik", "/kadra",
         "/manifest.webmanifest", "/sw.js"]
bledy = 0
for nazwa, c in (("Ilona", klient(1, "111111")), ("Anna", klient(2, "222222"))):
    for t in trasy:
        try:
            r = c.get(t, follow_redirects=False)
            znak = "OK " if r.status_code in (200, 303) else "!! "
            if znak == "!! ": bledy += 1
            print(znak, nazwa, r.status_code, t, r.headers.get("location", ""))
        except Exception:
            bledy += 1
            print("EXC", nazwa, t); traceback.print_exc(limit=-3)
print("BLEDY", bledy)
