import io
import sys
import traceback
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fastapi.testclient import TestClient

from salon.baza import polaczenie
from salon.narzedzia import dzisiaj
from salon.web.aplikacja import utworz_aplikacje

app = utworz_aplikacje()
HASLO = "Bardzo-dobre-haslo1"
bledy = 0


def zaloguj(pid, pin):
    c = TestClient(app, raise_server_exceptions=True)
    r = c.post("/logowanie", data={"profil": pid, "pin": pin}, follow_redirects=False)
    assert r.status_code == 303, r.status_code
    return c


def sprawdz(opis, r, kody=(200, 303), typ=None):
    global bledy
    ok = r.status_code in kody and (typ is None or typ in r.headers.get("content-type", ""))
    if not ok:
        bledy += 1
    print("OK " if ok else "!! ", r.status_code, opis, r.headers.get("location", ""), r.headers.get("content-type", "")[:30])
    return r


with polaczenie() as conn:
    kl = [r[0] for r in conn.execute("SELECT id FROM klienci ORDER BY id")]
d = dzisiaj().isoformat()
m = d[:7]

wl = zaloguj(1, "111111")
r = sprawdz("ustawienia bez admina", wl.get("/ustawienia", follow_redirects=False), (303,))
assert "/administrator" in r.headers["location"]
sprawdz("strona administratora", wl.get(r.headers["location"]))
sprawdz("tryb admina", wl.post("/tryb-administratora", data={"haslo": HASLO, "powrot": "/ustawienia"}, follow_redirects=False), (303,))

for t in ["/ustawienia", "/bezpieczenstwo", "/kopie", "/rodo", "/finanse", "/finanse?k=koszty", "/finanse?k=raport",
          "/finanse?k=uslugi", "/finanse?k=miesiace", "/magazyn", "/magazyn?k=dostawa", "/magazyn?k=ksef",
          "/magazyn?k=zamowienie", "/magazyn?k=hurtownie", "/magazyn?k=import", "/magazyn/nowy", "/grafik",
          "/kadra", "/kadra?k=cennik", "/wiecej", f"/miesiac/{m}", f"/klient/{kl[0]}", "/magazyn/zamowienie.txt"]:
    try:
        sprawdz(t, wl.get(t, follow_redirects=False))
    except Exception:
        bledy += 1
        print("EXC", t)
        traceback.print_exc(limit=-4)

for t in ["/rodo/klauzula.pdf", "/rodo/zgody.pdf", f"/klient/{kl[0]}/zgody.pdf", f"/miesiac/{m}/pdf"]:
    try:
        sprawdz(t, wl.get(t, follow_redirects=False), (200,), "pdf")
    except Exception:
        bledy += 1
        print("EXC", t)
        traceback.print_exc(limit=-4)
sprawdz("csv miesiąca", wl.get(f"/miesiac/{m}/csv"), (200,))
r = sprawdz("eksport klienta", wl.get(f"/klient/{kl[0]}/eksport"), (200,), "zip")
print("   ZIP:", zipfile.ZipFile(io.BytesIO(r.content)).namelist()[:8])

u = {"nazwa_salonu": "Salon Ilona", "imie_wlascicielki": "Ilona", "godzina_otwarcia": "09:00",
     "godzina_zamkniecia": "18:00", "typ_systemu_sms": "Android", "auto_wylogowanie_min": "15", "platnik_vat": "1",
     "platnik_vat_od_miesiaca": m, "stawka_vat_uslug": "23", "stawka_vat_produktow": "23",
     "metoda_prowizji_sprzedazy": "od_marzy", "metoda_prowizji_od_miesiaca": m, "okres_przechowywania_lat": "3",
     "rodo_administrator": "Ilona Kowalska Salon", "rodo_adres": "ul. Przykładowa 1, Wrocław", "rodo_nip": "1234567890",
     "rodo_kontakt": "500 000 009", "maskowanie_telefonow": "1"}
sprawdz("zapis ustawień", wl.post("/ustawienia", data=u, follow_redirects=False), (303,))
sprawdz("kopia teraz", wl.post("/kopie/teraz", follow_redirects=False), (303,))
strona = wl.get("/kopie").text
print("   kopia na liście:", "kopia_salon_" in strona)
r = sprawdz("nowy kod", wl.post("/bezpieczenstwo/kod"), (200,))
sprawdz("kod pdf", wl.get("/kod-odzyskiwania.pdf"), (200,), "pdf")
sprawdz("kod pdf drugi raz", wl.get("/kod-odzyskiwania.pdf", follow_redirects=False), (303,))
sprawdz("zapis serwera", wl.post("/bezpieczenstwo/serwer", data={"tryb": "https", "port": "8501", "port_certyfikatu": "8502",
                                                                 "dodatkowe_nazwy": "", "adres_publiczny": ""}, follow_redirects=False), (303,))
sprawdz("dane zdrowotne bez zgody", wl.post(f"/klient/{kl[0]}/dane-zdrowotne", data={"dane_zdrowotne": "alergia"}, follow_redirects=False), (303,))

an = zaloguj(2, "222222")
for t in ["/ustawienia", "/rodo", "/finanse", "/kadra", "/grafik", "/magazyn", "/klienci", "/szukaj?q=a&filtr=wszystkie"]:
    sprawdz("Anna " + t, an.get(t, follow_redirects=False))
tekst = an.get("/klienci").text
print("   maskowanie w liście klientów:", "•" in tekst)
print("BLEDY", bledy)
