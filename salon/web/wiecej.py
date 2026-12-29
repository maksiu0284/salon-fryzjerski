import csv
import io
import re
import uuid

from fastapi import APIRouter, Depends, Request
from fastapi.responses import FileResponse, Response

from ..baza import ustawienia, wiersze
from ..baza import zapisz_ustawienie
from ..wydania import nowsza
import time
from ..logika import pdf as dokumenty, rozliczenia, wizyty, wynagrodzenia
from ..logika.pracownicy import lista_pracownikow
from ..logika.zdjecia import sciezka_zdjecia
from ..narzedzia import dzisiaj, komorka_csv, nazwa_miesiaca, poprzedni_miesiac, zakres_miesiaca
from .wspolne import baza, formularz, komunikat, pdf, pobranie, przekieruj, strona, wymagaj

trasy = APIRouter()
MOTYWY = [("jasny", "Jasny", "slonce"), ("ciemny", "Ciemny", "ksiezyc"), ("systemowy", "Auto", "tel")]
MENU = [
    ("/finanse", "got", "Finanse i rozliczenia", "Kasa dnia, koszty, raporty, analiza usług, podsumowania", True),
    ("/magazyn", "magazyn", "Magazyn", "Stany, dostawy, faktury KSeF, zamówienia", False),
    ("/grafik", "kal", "Grafik", "Godziny pracy i dni wolne", True),
    ("/kadra", "lud", "Kadra i cennik", "Pracownicy, PIN, stawki, usługi", True),
    ("/rodo", "tarcza", "RODO", "Klauzula, zgody do podpisu, nieaktywni klienci", True),
    ("/ustawienia", "olowek", "Ustawienia salonu", "Godziny, prowizje, SMS (tryb administratora)", True),
    ("/pomoc", "rach", "Pomoc i instrukcje", "Brutto, miesięczne pensje, dostawy i faktury", False),
    ("/uzgodnienie", "tarcza", "Uzgodnienie aktualizacji", "Decyzje dotyczące historycznych danych", True),
    ("/bezpieczenstwo", "tarcza", "Bezpieczeństwo i dostęp", "Hasło, kod odzyskiwania, HTTPS, logowania", True),
    ("/kopie", "dol", "Kopie zapasowe", "Harmonogram, ręczna kopia, przywracanie", True),
]
MIESIAC = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


@trasy.get("/wiecej")
async def wiecej(request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn)
    kontekst = {"uzytkownik": uzytkownik, "motywy": MOTYWY, "menu": MENU,
                "admin_zostalo": uzytkownik["admin_zostalo"]}
    if uzytkownik["admin"]:
        u = ustawienia(conn)
        v = u.get("najnowsze_wydanie", "")
        if u.get("szukaj_wydan") == "1" and nowsza(v) and time.time() >= float(u.get("odloz_wydanie", "0")):
            kontekst["nowe_wydanie"] = v
        biezacy = dzisiaj().isoformat()[:7]
        kontekst.update({
            "biezacy": biezacy, "poprzedni": poprzedni_miesiac(dzisiaj()),
            "zamkniecie_biezacego": rozliczenia.zamkniecie(conn, biezacy),
            "stan": rozliczenia.stan_przycisku_zamkniecia(conn),
            "zamkniecia": rozliczenia.lista_zamkniec(conn)[:12],
        })
    return strona(request, "wiecej.html", conn, kontekst)


@trasy.post("/wydania")
async def wydania(request: Request, conn=Depends(baza)):
    wymagaj(request, conn, wlascicielka=True)
    akcja = (await formularz(request)).get("akcja")
    if akcja == "pozniej":
        zapisz_ustawienie(conn, "odloz_wydanie", str(time.time() + 86400))
    elif akcja in ("0", "1"):
        zapisz_ustawienie(conn, "szukaj_wydan", akcja)
    return przekieruj("/wiecej")


@trasy.post("/motyw")
async def zmien_motyw(request: Request, conn=Depends(baza)):
    wymagaj(request, conn)
    f = await formularz(request)
    if f.get("motyw") in {m[0] for m in MOTYWY}:
        request.session["motyw"] = f["motyw"]
    return przekieruj("/wiecej")


@trasy.post("/miesiac/zamknij")
async def zamknij(request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn, wlascicielka=True)
    f = await formularz(request)
    miesiac = f.get("miesiac") or dzisiaj().isoformat()[:7]
    if not MIESIAC.match(miesiac) or miesiac > dzisiaj().isoformat()[:7]:
        komunikat(request, "Niepoprawny miesiąc.", "blad")
        return przekieruj("/wiecej")
    istnieje = rozliczenia.zamkniecie(conn, miesiac)
    if miesiac == dzisiaj().isoformat()[:7] and not istnieje and not rozliczenia.mozna_zamknac_recznie(conn):
        stan = rozliczenia.stan_przycisku_zamkniecia(conn)
        if stan["ostatni_dzien"]:
            tekst = f"Bieżący miesiąc można podsumować po zamknięciu salonu o {stan['godzina']} (według grafiku)."
        else:
            tekst = ("Bieżący miesiąc można podsumować ostatniego dnia miesiąca po zamknięciu salonu według grafiku. "
                     "Jeśli tego nie zrobisz, program zrobi to sam 1. dnia następnego miesiąca.")
        komunikat(request, tekst, "info")
        return przekieruj("/wiecej")
    sposob = rozliczenia.SPOSOB_KOREKTA if istnieje else rozliczenia.SPOSOB_RECZNY
    raport = rozliczenia.zamknij_miesiac(conn, miesiac, sposob, uzytkownik["nazwa"])
    komunikat(request, f"Podsumowano {nazwa_miesiaca(miesiac).lower()} (wersja {raport['Wersja']}).")
    return przekieruj(f"/miesiac/{miesiac}")


@trasy.get("/miesiac/{miesiac}/pdf")
async def raport_pdf(miesiac: str, request: Request, conn=Depends(baza)):
    wymagaj(request, conn, wlascicielka=True)
    if not MIESIAC.match(miesiac):
        return przekieruj("/wiecej")
    z = rozliczenia.zamkniecie(conn, miesiac)
    if z and z["nieaktualne"]:
        komunikat(request,"Raport jest nieaktualny. Przelicz go przed eksportem.","blad")
        return przekieruj(f"/miesiac/{miesiac}")
    raport = z["raport"] if z and z.get("raport") else rozliczenia.raport_miesiaca(conn, miesiac)
    salon = ustawienia(conn).get("nazwa_salonu", "Salon")
    return pdf(dokumenty.raport_miesiaca(raport, salon, z), f"podsumowanie_{miesiac}.pdf")


@trasy.get("/miesiac/{miesiac}/csv")
async def raport_csv(miesiac: str, request: Request, conn=Depends(baza)):
    wymagaj(request, conn, wlascicielka=True)
    if not MIESIAC.match(miesiac):
        return przekieruj("/wiecej")
    z = rozliczenia.zamkniecie(conn, miesiac)
    if z and z["nieaktualne"]:
        komunikat(request,"Raport jest nieaktualny. Przelicz go przed eksportem.","blad")
        return przekieruj(f"/miesiac/{miesiac}")
    raport = z["raport"] if z and z.get("raport") else rozliczenia.raport_miesiaca(conn, miesiac)
    return pobranie(csv_raportu(raport), f"podsumowanie_{miesiac}.csv", "text/csv; charset=utf-8")


def _kwota_csv(v) -> str:
    return f"{v:.2f}".replace(".", ",") if isinstance(v, float) else str(v).replace(".", ",")


def csv_raportu(r: dict) -> bytes:
    bufor = io.StringIO()
    surowy = csv.writer(bufor, delimiter=";")

    class _Zapis:
        @staticmethod
        def writerow(wiersz):
            surowy.writerow([komorka_csv(x) for x in wiersz])
    zapis = _Zapis()
    zapis.writerow(["Podsumowanie", r["Nazwa miesiąca"]])
    zapis.writerow(["Model rozliczeń", r["Tryb VAT"]])
    zapis.writerow(["Prowizja od sprzedaży", r["Metoda prowizji od sprzedaży"]])
    zapis.writerow([])
    zapis.writerow(["Salon", "Wartość"])
    for k, v in r["Salon"].items():
        zapis.writerow([k, _kwota_csv(v)])
    zapis.writerow([])
    zapis.writerow(["Płatności", "Kwota"])
    for k, v in r["Płatności"].items():
        zapis.writerow([k, _kwota_csv(v)])
    zapis.writerow([])
    kolumny = ["Fryzjer", "Liczba wizyt", "Łączny obrót", "Podstawa", "Prowizja razem", "Dodatki", "Potrącenia",
               "Należna pensja", "Zaliczki", "Wypłacono", "Pozostało do wypłaty"]
    zapis.writerow(kolumny)
    for p in r["Pracownicy"]:
        zapis.writerow([_kwota_csv(p.get(k, "")) if k != "Fryzjer" else p[k] for k in kolumny])
    zapis.writerow([])
    zapis.writerow(["Data", "Kategoria", "Opis", "Kwota"])
    for k in r["Pozycje kosztów"]:
        zapis.writerow([k["Data"], k["Kategoria"], k["Opis"], _kwota_csv(k["Kwota"])])
    return ("\ufeff" + bufor.getvalue()).encode("utf-8")


@trasy.get("/miesiac/{miesiac}")
async def raport_miesiaca(miesiac: str, request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn, wlascicielka=True)
    if not MIESIAC.match(miesiac):
        return przekieruj("/wiecej")
    z = rozliczenia.zamkniecie(conn, miesiac)
    raport = z["raport"] if z and z.get("raport") else rozliczenia.raport_miesiaca(conn, miesiac)
    skladniki = wiersze(conn, "SELECT * FROM skladniki_wynagrodzen WHERE miesiac = ? ORDER BY id", (miesiac,))
    return strona(request, "miesiac.html", conn, {
        "uzytkownik": uzytkownik, "miesiac": miesiac, "z": z, "r": raport, "skladniki": skladniki,
        "zespol": lista_pracownikow(conn), "biezacy": dzisiaj().isoformat()[:7],
        "stan": rozliczenia.stan_przycisku_zamkniecia(conn), "zamkniety": wizyty.czy_miesiac_zamkniety(conn, miesiac),
        "rozrachunki": rozliczenia.rozliczenie_pracownikow(conn, *zakres_miesiaca(miesiac), miesiac),
        "formularz_id": str(uuid.uuid4()), "dzis":dzisiaj().isoformat(),
    })


@trasy.get("/pomoc")
async def pomoc(request: Request, conn=Depends(baza)):
    u = wymagaj(request,conn)
    return strona(request,"pomoc.html",conn,{"uzytkownik":u})


@trasy.get("/miesiac/{miesiac}/wersje")
async def wersje(miesiac: str, request: Request, conn=Depends(baza)):
    wymagaj(request,conn,wlascicielka=True)
    wynagrodzenia.miesiac_poprawny(miesiac)
    import json
    rows = wiersze(conn,"SELECT * FROM raporty_wersje WHERE miesiac=? ORDER BY wersja", (miesiac,))
    return pobranie(json.dumps(rows,ensure_ascii=False,indent=2).encode("utf-8"),
                    f"archiwum-raportow-{miesiac}.json","application/json")


@trasy.post("/miesiac/{miesiac}/wyplata")
async def wyplata(miesiac: str, request: Request, conn=Depends(baza)):
    u = wymagaj(request,conn,wlascicielka=True)
    f = await formularz(request)
    try:
        wynagrodzenia.miesiac_poprawny(miesiac)
        wynagrodzenia.wyplac_pozostale(conn,int(f.get("pracownik_id") or 0),miesiac,u["nazwa"])
        komunikat(request,"Zapisano wypłatę. Koszt wynagrodzenia nie zmienił się.")
    except ValueError as e:
        komunikat(request,str(e),"blad")
    return przekieruj(f"/miesiac/{miesiac}")


@trasy.post("/miesiac/{miesiac}/podstawa")
async def podstawa(miesiac: str, request: Request, conn=Depends(baza)):
    u = wymagaj(request,conn,wlascicielka=True)
    f = await formularz(request)
    try:
        from ..narzedzia import liczba
        wynagrodzenia.korekta_podstawy(conn,int(f.get("pracownik_id") or 0),miesiac,
                                     liczba(f.get("kwota")),f.get("powod"),u["nazwa"])
        komunikat(request,"Zmieniono podstawę tylko za wskazany miesiąc.")
    except ValueError as e:
        komunikat(request,str(e),"blad")
    return przekieruj(f"/miesiac/{miesiac}")


@trasy.post("/miesiac/{miesiac}/skladnik")
async def dodaj_skladnik(miesiac: str, request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn, wlascicielka=True)
    f = await formularz(request)
    if not MIESIAC.match(miesiac):
        return przekieruj("/wiecej")
    try:
        if f.get("usun"):
            rozliczenia.usun_skladnik(conn, int(f["usun"]), uzytkownik["nazwa"])
            komunikat(request, "Usunięto składnik wynagrodzenia.")
        else:
            wynagrodzenia.dodaj_skladnik(conn,int(f.get("pracownik_id") or 0),miesiac,f.get("typ",""),
                                        f.get("kwota"),f.get("opis",""),uzytkownik["nazwa"],
                                        formularz_id=f.get("formularz_id") or None,data_platnosci=f.get("data_platnosci"))
            komunikat(request, f"Dodano: {f.get('typ', '').lower()}.")
        if wizyty.czy_miesiac_zamkniety(conn, miesiac):
            komunikat(request, "Miesiąc był już podsumowany – użyj przycisku Przelicz ponownie, aby uwzględnić zmianę.",
                      "info")
    except (ValueError, KeyError) as blad:
        komunikat(request, str(blad), "blad")
    return przekieruj(f"/miesiac/{miesiac}#skladniki")


@trasy.get("/zdjecie/{wizyta_id}/{rodzaj}")
async def zdjecie(wizyta_id: int, rodzaj: str, request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj(request, conn)
    w = wizyty.pobierz(conn, wizyta_id)
    if not w or rodzaj not in ("przed", "po"):
        return Response(status_code=404)
    sciezka = sciezka_zdjecia(w[f"foto_{rodzaj}"])
    if not sciezka:
        return Response(status_code=404)
    return FileResponse(sciezka, media_type="image/jpeg", headers={"Cache-Control": "private, no-store"})
