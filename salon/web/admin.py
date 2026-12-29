import re

from fastapi import APIRouter, Depends, Request
from fastapi.responses import FileResponse, PlainTextResponse

from .. import serwer
from ..baza import transakcja, ustawienia, zapisz_historie, zapisz_ustawienie
from ..konfiguracja import (
    CZESTOTLIWOSCI_KOPII, MAKS_WIELKOSC_PLIKU, METODA_PROWIZJI_MARZA, METODA_PROWIZJI_SPRZEDAZ, katalog_kopii,
)
from ..logika import bledy, dostep, kopie
from ..logika.kopie import DNI_TYGODNIA_KOPII
from ..logika.pracownicy import BladDanych
from ..narzedzia import liczba, poprawna_godzina
from .wspolne import baza, formularz, komunikat, odswiez_odcisk, przekieruj, strona, wymagaj_admina, zachowaj_kod

trasy = APIRouter()
MIESIAC = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
STAWKI_VAT = ["23", "8", "5", "0"]


@trasy.get("/ustawienia")
async def ustawienia_widok(request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj_admina(request, conn)
    return strona(request, "ustawienia.html", conn, {
        "uzytkownik": uzytkownik, "stawki": STAWKI_VAT, "marza": METODA_PROWIZJI_MARZA,
        "sprzedaz": METODA_PROWIZJI_SPRZEDAZ, "liczba_bledow": len(bledy.ostatnie_bledy(1000)),
    })


@trasy.get("/ustawienia/zglos-blad")
async def zglos_blad(request: Request, conn=Depends(baza)):
    wymagaj_admina(request, conn)
    tresc = bledy.raport(serwer.wczytaj_konfiguracje()["tryb"])
    return PlainTextResponse(tresc, headers={"Content-Disposition": 'attachment; filename="zgloszenie_bledu_salon.txt"'})


@trasy.post("/ustawienia")
async def ustawienia_zapisz(request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj_admina(request, conn)
    f = await formularz(request)
    try:
        nazwa = (f.get("nazwa_salonu") or "").strip()
        if not nazwa:
            raise ValueError("Podaj nazwę salonu.")
        otwarcie, zamkniecie = poprawna_godzina(f.get("godzina_otwarcia")), poprawna_godzina(f.get("godzina_zamkniecia"))
        if not otwarcie or not zamkniecie or zamkniecie <= otwarcie:
            raise ValueError("Godzina zamknięcia musi być późniejsza niż otwarcia.")
        for klucz in ("platnik_vat_od_miesiaca", "metoda_prowizji_od_miesiaca"):
            if f.get(klucz) and not MIESIAC.match(f[klucz]):
                raise ValueError("Miesiąc podaj w formacie RRRR-MM.")
        nip = "".join(z for z in f.get("rodo_nip", "") if z.isdigit())
        if nip and len(nip) != 10:
            raise ValueError("NIP musi mieć 10 cyfr.")
        stare = ustawienia(conn)
        nowe = {
            "nazwa_salonu": nazwa,
            "imie_wlascicielki": (f.get("imie_wlascicielki") or "").strip(),
            "typ_systemu_sms": "iPhone" if f.get("typ_systemu_sms") == "iPhone" else "Android",
            "auto_wylogowanie_min": str(max(0, min(240, int(liczba(f.get("auto_wylogowanie_min"), 15))))),
            "godzina_otwarcia": otwarcie,
            "godzina_zamkniecia": zamkniecie,
            "platnik_vat": "1" if f.get("platnik_vat") else "0",
            "platnik_vat_od_miesiaca": f.get("platnik_vat_od_miesiaca", ""),
            "stawka_vat_uslug": f.get("stawka_vat_uslug") if f.get("stawka_vat_uslug") in STAWKI_VAT else "23",
            "stawka_vat_produktow": f.get("stawka_vat_produktow") if f.get("stawka_vat_produktow") in STAWKI_VAT else "23",
            "metoda_prowizji_sprzedazy": METODA_PROWIZJI_MARZA if f.get("metoda_prowizji_sprzedazy") == METODA_PROWIZJI_MARZA
            else METODA_PROWIZJI_SPRZEDAZ,
            "metoda_prowizji_od_miesiaca": f.get("metoda_prowizji_od_miesiaca", ""),
            "maskowanie_telefonow": "1" if f.get("maskowanie_telefonow") else "0",
            "okres_przechowywania_lat": str(max(1, min(10, int(liczba(f.get("okres_przechowywania_lat"), 3))))),
            "rodo_administrator": (f.get("rodo_administrator") or "").strip(),
            "rodo_adres": (f.get("rodo_adres") or "").strip(),
            "rodo_nip": nip,
            "rodo_kontakt": (f.get("rodo_kontakt") or "").strip(),
        }
        zmiany = {k: v for k, v in nowe.items() if stare.get(k, "") != v}
        with transakcja(conn):
            from ..logika.wynagrodzenia import nastepny_miesiac
            for k in ("platnik_vat","platnik_vat_od_miesiaca","stawka_vat_uslug","stawka_vat_produktow",
                      "metoda_prowizji_od_miesiaca"):
                zmiany.pop(k,None)
            if "metoda_prowizji_sprzedazy" in zmiany:
                conn.execute("INSERT OR IGNORE INTO metody_prowizji(od_miesiaca,metoda) VALUES('0001-01',?)",
                             (stare.get("metoda_prowizji_sprzedazy",METODA_PROWIZJI_SPRZEDAZ),))
                conn.execute("INSERT INTO metody_prowizji(od_miesiaca,metoda) VALUES(?,?) "
                             "ON CONFLICT(od_miesiaca) DO UPDATE SET metoda=excluded.metoda",
                             (nastepny_miesiac(),zmiany["metoda_prowizji_sprzedazy"]))
                zmiany["metoda_prowizji_od_miesiaca"] = nastepny_miesiac()
            for k, v in zmiany.items():
                zapisz_ustawienie(conn, k, v)
            if zmiany:
                zapisz_historie(conn, uzytkownik["nazwa"], "ustawienia", None, "Zmiana ustawień", zmiany)
        komunikat(request, "Zapisano ustawienia." if zmiany else "Bez zmian.")
        if {"platnik_vat", "platnik_vat_od_miesiaca", "metoda_prowizji_sprzedazy",
                "metoda_prowizji_od_miesiaca"} & zmiany.keys():
            komunikat(request, "Zmiana metody prowizji obowiązuje od następnego miesiąca.", "info")
    except ValueError as blad:
        komunikat(request, str(blad), "blad")
    return przekieruj("/ustawienia")


@trasy.get("/bezpieczenstwo")
async def bezpieczenstwo(request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj_admina(request, conn)
    konf = serwer.wczytaj_konfiguracje()
    https = request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https"
    return strona(request, "bezpieczenstwo.html", conn, {
        "uzytkownik": uzytkownik, "blokady": dostep.aktywne_blokady(conn), "logowania": dostep.dziennik_logowan(conn, 60),
        "konf": konf, "tryby": serwer.TRYBY, "cert": serwer.informacje_o_certyfikacie(), "https": https,
        "adresy": [(n, u, None if konf["tryb"] == "lokalny" else serwer.kod_qr_svg(u)) for n, u in serwer.adresy_dostepu(konf, konf["tryb"] == "https")],
        "karty": serwer.lista_adresow(),
        "adres_lan": serwer.adres_lokalny(serwer.adresy_ip(), konf.get("adres_lan", "")),
        "test": serwer.test_polaczenia(konf) if request.query_params.get("test") else None,
    })


@trasy.post("/bezpieczenstwo/adres-lan")
async def zapisz_adres_lan(request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj_admina(request, conn)
    f = await formularz(request)
    adres = (f.get("adres_lan") or "").strip()
    konf = serwer.wczytaj_konfiguracje()
    konf["adres_lan"] = adres if adres in serwer.adresy_ip() else ""
    serwer.zapisz_konfiguracje(konf)
    zapisz_historie(conn, uzytkownik["nazwa"], "system", None, "Adres dla telefonów", {"adres": konf["adres_lan"]})
    komunikat(request, "Zapisano adres dla telefonów." if konf["adres_lan"] else "Adres dla telefonów wybierany automatycznie.")
    return przekieruj("/bezpieczenstwo#adresy")


@trasy.post("/bezpieczenstwo/haslo")
async def zmien_haslo(request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj_admina(request, conn)
    f = await formularz(request)
    try:
        dostep.zmien_haslo_admina(conn, f.get("stare", ""), f.get("nowe", ""), f.get("nowe2", ""), uzytkownik["nazwa"])
        odswiez_odcisk(request, conn)
        komunikat(request, "Zmieniono hasło administratora. Tryb administratora na innych urządzeniach został wyłączony.")
    except BladDanych as blad:
        komunikat(request, str(blad), "blad")
    return przekieruj("/bezpieczenstwo")


@trasy.post("/bezpieczenstwo/kod")
async def nowy_kod(request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj_admina(request, conn)
    kod = dostep.nowy_kod(conn, uzytkownik["nazwa"])
    zachowaj_kod(request, kod)
    return strona(request, "kod_odzyskiwania.html", conn, {"kod": kod, "dalej": "/bezpieczenstwo"})


@trasy.post("/bezpieczenstwo/odblokuj")
async def odblokuj(request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj_admina(request, conn)
    f = await formularz(request)
    if f.get("profil"):
        dostep.odblokuj(conn, f["profil"], uzytkownik["nazwa"])
        komunikat(request, f"Odblokowano: {f['profil']}.")
    return przekieruj("/bezpieczenstwo")


@trasy.post("/bezpieczenstwo/limit-admina")
async def czas_admina(request: Request, conn=Depends(baza)):
    wymagaj_admina(request, conn)
    czas = (await formularz(request)).get("minuty", "")
    if czas in {str(i) for i in range(1,31)}:
        zapisz_ustawienie(conn, "admin_bezczynnosc", czas)
        komunikat(request, "Zapisano limit bezczynności administratora.")
    else:
        komunikat(request, "Wybierz od 1 do 30 minut.", "blad")
    return przekieruj("/bezpieczenstwo")


@trasy.post("/bezpieczenstwo/serwer")
async def zapisz_serwer(request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj_admina(request, conn)
    f = await formularz(request)
    try:
        konf = serwer.wczytaj_konfiguracje()
        konf.update(serwer.sprawdz_konfiguracje(f.get("tryb", ""), f.get("port"), f.get("port_certyfikatu"),
                                                f.get("dodatkowe_nazwy", ""), f.get("adres_publiczny", "")))
        serwer.zapisz_konfiguracje(konf)
        zapisz_historie(conn, uzytkownik["nazwa"], "system", None, "Zmiana udostępniania", konf)
        komunikat(request, "Zapisano. Zmiany zaczną działać po ponownym uruchomieniu programu.")
    except ValueError as blad:
        komunikat(request, str(blad), "blad")
    return przekieruj("/bezpieczenstwo#serwer")


@trasy.post("/bezpieczenstwo/certyfikat")
async def odnow_certyfikat(request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj_admina(request, conn)
    f = await formularz(request)
    try:
        if f.get("akcja") == "nowy":
            serwer.usun_certyfikaty()
            komunikat(request, "Usunięto certyfikaty. Po ponownym uruchomieniu powstanie nowy certyfikat salonu – "
                               "trzeba go będzie zainstalować ponownie na wszystkich telefonach.", "info")
        else:
            serwer.przygotuj_certyfikaty(serwer.wczytaj_konfiguracje(), ustawienia(conn).get("nazwa_salonu", ""), False)
            komunikat(request, "Odświeżono certyfikat serwera (np. po zmianie adresu). Uruchom program ponownie. "
                               "Telefony nie wymagają ponownej instalacji.")
        zapisz_historie(conn, uzytkownik["nazwa"], "system", None, f"Certyfikat: {f.get('akcja', 'odswiez')}", {})
    except Exception as blad:
        komunikat(request, f"Nie udało się przygotować certyfikatu: {blad}", "blad")
    return przekieruj("/bezpieczenstwo#serwer")


@trasy.get("/bezpieczenstwo/certyfikat-salonu.crt")
async def pobierz_ca(request: Request, conn=Depends(baza)):
    wymagaj_admina(request, conn)
    if not serwer.plik_ca().exists():
        komunikat(request, "Certyfikat salonu jeszcze nie istnieje – powstanie przy uruchomieniu w trybie HTTPS.", "info")
        return przekieruj("/bezpieczenstwo")
    return FileResponse(serwer.plik_ca(), media_type="application/x-x509-ca-cert", filename="certyfikat-salonu.crt")


@trasy.get("/kopie")
async def kopie_widok(request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj_admina(request, conn)
    k = kopie.konfiguracja_kopii(conn)
    return strona(request, "kopie.html", conn, {
        "uzytkownik": uzytkownik, "k": k, "lista": kopie.lista_kopii(k["katalog"]), "czestotliwosci": CZESTOTLIWOSCI_KOPII,
        "dni": DNI_TYGODNIA_KOPII, "zalegla": kopie.czy_zalegla(k), "domyslny": str(katalog_kopii()),
    })


@trasy.post("/kopie/ustawienia")
async def kopie_ustawienia(request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj_admina(request, conn)
    f = await formularz(request)
    try:
        kopie.zapisz_konfiguracje_kopii(conn, f.get("katalog", ""), f.get("czestotliwosc", ""), f.get("godzina", ""),
                                        f.get("dzien_tygodnia", "6"), f.get("ile_zachowac", "10"))
        zapisz_historie(conn, uzytkownik["nazwa"], "kopia", None, "Zmiana ustawień kopii", f)
        komunikat(request, "Zapisano ustawienia kopii.")
    except ValueError as blad:
        komunikat(request, str(blad), "blad")
    return przekieruj("/kopie")


@trasy.post("/kopie/teraz")
async def kopia_teraz(request: Request, conn=Depends(baza)):
    wymagaj_admina(request, conn)
    k = kopie.konfiguracja_kopii(conn)
    try:
        plik = kopie.wykonaj_kopie(k["katalog"], k["ile_zachowac"], "Ręczna")
        komunikat(request, f"Utworzono kopię {plik.name}.")
    except Exception as blad:
        zapisz_ustawienie(conn, "kopia_ostatni_blad", str(blad))
        komunikat(request, f"Nie udało się wykonać kopii: {blad}", "blad")
    return przekieruj("/kopie")


@trasy.get("/kopie/pobierz/{nazwa}")
async def kopia_pobierz(nazwa: str, request: Request, conn=Depends(baza)):
    wymagaj_admina(request, conn)
    plik = kopie.plik_kopii(kopie.konfiguracja_kopii(conn)["katalog"], nazwa)
    if not plik:
        komunikat(request, "Nie znaleziono kopii.", "blad")
        return przekieruj("/kopie")
    return FileResponse(plik, media_type="application/zip", filename=plik.name)


@trasy.post("/kopie/przywroc")
async def kopia_przywroc(request: Request, conn=Depends(baza)):
    uzytkownik = wymagaj_admina(request, conn)
    dane = await request.form()
    plik = dane.get("plik")
    if not plik or not getattr(plik, "filename", ""):
        komunikat(request, "Wybierz plik ZIP z kopią.", "blad")
        return przekieruj("/kopie")
    if dane.get("potwierdzenie") != "PRZYWRÓĆ":
        await plik.close()
        komunikat(request, "Aby przywrócić kopię, wpisz słowo PRZYWRÓĆ wielkimi literami.", "blad")
        return przekieruj("/kopie")
    try:
        tresc = await plik.read(MAKS_WIELKOSC_PLIKU * 20 + 1)
    finally:
        await plik.close()
    if len(tresc) > MAKS_WIELKOSC_PLIKU * 20:
        komunikat(request, f"Plik kopii jest za duży (maksymalnie {MAKS_WIELKOSC_PLIKU * 20 // 1024 // 1024} MB). "
                           "Nie zmieniono danych.", "blad")
        return przekieruj("/kopie")

    def zablokuj():
        request.app.state.sesje.clear()
        request.session.clear()

    try:
        zabezpieczenie = kopie.przywroc_kopie(tresc, uzytkownik["nazwa"], przed_zapisem=zablokuj)
    except (kopie.BladPoRozpoczeciuOdtwarzania, kopie.OstrzezenieSprzatania) as blad:
        zablokuj()
        komunikat(request, str(blad), "blad")
        return przekieruj("/logowanie")
    except ValueError as blad:
        komunikat(request, str(blad), "blad")
        return przekieruj("/kopie")
    zablokuj()
    komunikat(request, f"Przywrócono dane z kopii. Poprzedni stan zapisano jako {zabezpieczenie.name}. "
                       "Odśwież program na pozostałych urządzeniach.")
    return przekieruj("/logowanie")
