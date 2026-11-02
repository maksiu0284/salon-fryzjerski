import sys, io
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fastapi.testclient import TestClient
from PIL import Image
from salon.web.aplikacja import utworz_aplikacje
from salon.baza import polaczenie
from salon.narzedzia import dzisiaj

app = utworz_aplikacje()
def klient(pid, pin):
    c = TestClient(app)
    c.post("/logowanie", data={"profil": pid, "pin": pin}, follow_redirects=False)
    return c
def kom(c):
    r = c.get("/wiecej"); import re
    bloki = re.findall(r'<div class="komunikat[^"]*"[^>]*>(.*?)</div>', r.text, re.S)
    return [re.sub(r"<[^>]+>|\s+", " ", b).strip() for b in bloki]
d = dzisiaj().isoformat()
anna = klient(2, "222222"); ilona = klient(1, "111111")
def pokaz(etap, r):
    print(etap, r.status_code, r.headers.get("location", ""))
r = anna.post("/rezerwacja/kolizje", data={"data": d, "godzina": "10:15", "pracownik_id": "2", "uslugi[]": ["1"]}); print("kolizje", r.status_code, r.text.strip()[:200])
r = anna.post("/rezerwacja/nowa", data={"data": d, "godzina": "10:15", "pracownik_id": "2", "imie": "Ola", "nazwisko": "Test",
                                        "telefon": "500000010", "uslugi[]": ["1", "4"]}, follow_redirects=False); pokaz("nowa rez", r)
with polaczenie() as conn:
    rid = conn.execute("SELECT max(id) FROM rezerwacje").fetchone()[0]
    print(dict(conn.execute("SELECT status, czas_min FROM rezerwacje WHERE id=?", (rid,)).fetchone()))
r = anna.post(f"/rezerwacja/{rid}/edycja", data={"data": d, "godzina": "16:30", "pracownik_id": "2", "imie": "Ola", "nazwisko": "Test",
                                        "telefon": "500000010", "uslugi[]": ["1"]}, follow_redirects=False); pokaz("edycja rez", r)
buf = io.BytesIO(); Image.new("RGB", (800, 600), "#a87").save(buf, "JPEG"); buf.seek(0)
r = anna.post("/rozlicz", data={"rezerwacja_id": rid, "data": d, "godzina": "16:30", "pracownik_id": "2", "imie": "Ola", "nazwisko": "Test",
              "telefon": "500000010", "uslugi_id[]": ["1"], "uslugi_nazwa[]": ["Strzyżenie damskie"], "uslugi_rodzaj[]": ["Damska"],
              "uslugi_cena[]": ["70"], "uslugi_czas[]": ["45"], "mat_id[]": ["1"], "mat_ilosc[]": ["20"], "spr_id[]": ["4"], "spr_ilosc[]": ["1"],
              "spr_cena[]": ["45"], "platnosc": "Dzielona", "kwota_gotowka": "50", "kwota_karta": "65", "kwota_blik": "0",
              "zgoda_zdjecia": "1"}, files={"foto_po": ("po.jpg", buf, "image/jpeg")}, follow_redirects=False); pokaz("rozlicz", r)
if r.status_code != 303: print(r.text[:3000])
with polaczenie() as conn:
    w = dict(conn.execute("SELECT * FROM wizyty ORDER BY id DESC LIMIT 1").fetchone()); print({k: w[k] for k in list(w)[:20]})
    wid = w["id"]
r = anna.get(f"/wizyta/{wid}"); print("wizyta", r.status_code, "zdjecie" in r.text)
r = anna.get(f"/zdjecie/{wid}/po"); print("foto", r.status_code, r.headers.get("content-type"))
r = anna.post(f"/wizyta/{wid}/edycja", data={"rezerwacja_id": rid, "data": d, "godzina": "16:30", "pracownik_id": "2", "imie": "Ola", "nazwisko": "Test",
              "telefon": "500000010", "uslugi_id[]": ["1"], "uslugi_nazwa[]": ["Strzyżenie damskie"], "uslugi_rodzaj[]": ["Damska"],
              "uslugi_cena[]": ["80"], "uslugi_czas[]": ["45"], "platnosc": "Karta", "powod_zmiany": "Zła cena"}, follow_redirects=False); pokaz("edycja wizyty", r)
print(kom(anna))
r = anna.post(f"/wizyta/{wid}/usun", data={"powod": "inny", "powod_opis": "Test usuwania"}, follow_redirects=False); pokaz("usun wizyte", r); print(kom(anna))
r = anna.post(f"/rezerwacja/{rid}/status", data={"status": "nieobecny"}, follow_redirects=False); pokaz("nieobecny", r)
r = anna.post(f"/rezerwacja/{rid}/sms", follow_redirects=False); pokaz("sms", r)
r = anna.post(f"/rezerwacja/{rid}/usun", data={"powod": "odwolal"}, follow_redirects=False); pokaz("usun rez", r); print(kom(anna))
r = anna.post("/rozlicz", data={"anonimowy": "1", "data": d, "godzina": "17:00", "pracownik_id": "2",
              "uslugi_id[]": ["2"], "uslugi_nazwa[]": ["Strzyżenie męskie"], "uslugi_rodzaj[]": ["Męska"], "uslugi_cena[]": ["45"],
              "uslugi_czas[]": ["30"], "platnosc": "Blik"}, follow_redirects=False); pokaz("anonim", r)
r = anna.post("/klient/1/zgoda", data={"rodzaj": "sms_przypomnienia", "wartosc": "tak", "sposob": "Ustnie w salonie"}, follow_redirects=False); pokaz("zgoda", r); print(kom(anna))
r = anna.post("/motyw", data={"motyw": "ciemny"}, follow_redirects=False); pokaz("motyw", r)
r = ilona.post("/miesiac/2026-10/skladnik", data={"pracownik_id": "2", "typ": "Dodatek", "opis": "Premia", "kwota": "200"}, follow_redirects=False); pokaz("skladnik", r); print(kom(ilona))
r = ilona.post("/miesiac/zamknij", data={"miesiac": "2026-10"}, follow_redirects=False); pokaz("zamknij", r); print(kom(ilona))
r = ilona.get("/miesiac/2026-10"); print("raport", r.status_code, "Anna" in r.text)
r = anna.post("/rozlicz", data={"anonimowy": "1", "data": d, "godzina": "18:00", "pracownik_id": "2", "uslugi_id[]": ["2"],
              "uslugi_nazwa[]": ["Strzyżenie męskie"], "uslugi_rodzaj[]": ["Męska"], "uslugi_cena[]": ["45"], "uslugi_czas[]": ["30"],
              "platnosc": "Blik"}, follow_redirects=False); pokaz("po zamknieciu", r); import re; print(re.findall(r'class="blad[^"]*"[^>]*>(.*?)<', r.text, re.S)[:2])
r = anna.post("/rozlicz", data={}, headers={"origin": "http://zly.pl"}, follow_redirects=False); pokaz("obce zrodlo", r)
