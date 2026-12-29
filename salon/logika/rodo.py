import csv
import io
import json
import zipfile
from datetime import date

from ..baza import transakcja, ustawienia, wiersz, wiersze, zapisz_historie
from ..konfiguracja import STATUS_ODWOLANA, STATUS_ZAPLANOWANA
from ..narzedzia import dzisiaj, formatuj_telefon, komorka_csv, liczba, teraz_tekst
from .klienci import ZGODY, klient, opis_zgody
from .zdjecia import sciezka_zdjecia, usun_zdjecie

POWOD_ANONIMIZACJI = "anonimizacja"


def dane_administratora(conn) -> dict:
    u = ustawienia(conn)
    return {
        "nazwa": u.get("rodo_administrator") or u.get("nazwa_salonu") or "Salon",
        "adres": u.get("rodo_adres", ""),
        "nip": u.get("rodo_nip", ""),
        "kontakt": u.get("rodo_kontakt", ""),
        "lat": int(liczba(u.get("okres_przechowywania_lat"), 3)) or 3,
    }


def klauzula(conn) -> list[tuple[str, str]]:
    a = dane_administratora(conn)
    adres = f", {a['adres']}" if a["adres"] else ""
    nip = f", NIP {a['nip']}" if a["nip"] else ""
    kontakt = a["kontakt"] or "osobiście w salonie"
    return [
        ("Administrator danych", f"Administratorem Twoich danych osobowych jest {a['nazwa']}{adres}{nip}. "
                                 f"Kontakt w sprawach danych osobowych: {kontakt}."),
        ("Cele i podstawy przetwarzania",
         "Imię, nazwisko i numer telefonu przetwarzamy, aby umówić i wykonać usługę oraz przypomnieć o wizycie "
         "(art. 6 ust. 1 lit. b RODO), wystawić rachunek i prowadzić rozliczenia wymagane prawem "
         "(art. 6 ust. 1 lit. c RODO) oraz dochodzić ewentualnych roszczeń (art. 6 ust. 1 lit. f RODO). "
         "Na podstawie Twojej zgody (art. 6 ust. 1 lit. a RODO) wysyłamy SMS z ofertami i wykonujemy zdjęcia "
         "fryzury, a na podstawie wyraźnej zgody (art. 9 ust. 2 lit. a RODO) zapisujemy informacje o alergiach "
         "i stanie skóry głowy."),
        ("Odbiorcy danych",
         "Dane mogą otrzymać wyłącznie podmioty wspierające salon: biuro rachunkowe, dostawca usług SMS i "
         "serwisant sprzętu komputerowego – na podstawie umów powierzenia. Nie przekazujemy danych poza "
         "Europejski Obszar Gospodarczy."),
        ("Okres przechowywania",
         f"Dane klienta przechowujemy przez {a['lat']} lata od ostatniej wizyty, a dokumenty rozliczeniowe przez "
         "okres wymagany przepisami podatkowymi. Dane przetwarzane na podstawie zgody – do jej wycofania."),
        ("Twoje prawa",
         "Masz prawo dostępu do danych, ich sprostowania, usunięcia, ograniczenia przetwarzania, przenoszenia "
         "oraz wniesienia sprzeciwu. Zgodę możesz wycofać w każdej chwili – nie wpływa to na zgodność z prawem "
         "przetwarzania przed jej wycofaniem. Masz prawo wnieść skargę do Prezesa Urzędu Ochrony Danych "
         "Osobowych (ul. Stawki 2, 00-193 Warszawa)."),
        ("Dobrowolność",
         "Podanie imienia i numeru telefonu jest potrzebne do umówienia wizyty. Zgody na SMS z ofertami, zdjęcia "
         "i zapis informacji o zdrowiu są dobrowolne – bez nich również wykonamy usługę."),
    ]


def eksport_klienta(conn, klient_id: int) -> dict:
    k = klient(conn, klient_id)
    if not k or k["anonimizowano"]:
        raise ValueError("Nie znaleziono klienta.")
    tel = k["telefon"] or "-"
    wizyty = wiersze(
        conn,
        "SELECT w.id, w.data, w.godzina, p.nazwa AS fryzjerka, w.uwagi, w.foto_przed, w.foto_po, "
        "(SELECT group_concat(nazwa, ' + ') FROM wizyty_uslugi WHERE wizyta_id = w.id) AS uslugi, "
        "w.suma_damskie + w.suma_meskie + w.suma_sprzedaz AS kwota, w.platnosc "
        "FROM wizyty w JOIN pracownicy p ON p.id = w.pracownik_id "
        "WHERE (w.telefon = ? OR w.klient_id = ?) AND w.anonimowy = 0 ORDER BY w.data, w.godzina",
        (tel, k["id"]),
    )
    rezerwacje = wiersze(
        conn,
        "SELECT r.data, r.godzina, p.nazwa AS fryzjerka, r.uslugi_opis AS uslugi, r.status, r.sms_wyslany "
        "FROM rezerwacje r JOIN pracownicy p ON p.id = r.pracownik_id WHERE r.telefon = ? OR r.klient_id = ? "
        "ORDER BY r.data, r.godzina",
        (tel, k["id"]),
    )
    zgody = wiersze(conn, "SELECT rodzaj, wartosc, czas, kto, sposob, tresc FROM zgody_historia WHERE klient_id = ? "
                          "ORDER BY id", (k["id"],))
    archiwalne=[]
    for row in wiersze(conn,"SELECT dane_json FROM wizyty_archiwalne"):
        w=json.loads(row["dane_json"])
        if w.get("klient_id")==k["id"] or (tel!="-" and w.get("telefon")==tel):
            archiwalne.append(w)
    return {
        "Wygenerowano": teraz_tekst(),
        "Administrator": dane_administratora(conn),
        "Klient": {
            "Imię": k["imie"], "Nazwisko": k["nazwisko"], "Telefon": formatuj_telefon(k["telefon"]),
            "Notatka": k["notatka"], "Informacje o zdrowiu": k["dane_zdrowotne"], "Dodano": k["utworzono"],
            "Zgody": {ZGODY[r][1]: opis_zgody(k[ZGODY[r][0]]) for r in ZGODY},
        },
        "Wizyty": wizyty,
        "Wizyty archiwalne": archiwalne,
        "Rezerwacje": rezerwacje,
        "Historia zgód": [{**z, "rodzaj": ZGODY.get(z["rodzaj"], (None, z["rodzaj"]))[1],
                           "wartosc": opis_zgody(z["wartosc"])} for z in zgody],
    }


def _csv(wiersze_csv: list[dict]) -> bytes:
    if not wiersze_csv:
        return "\ufeffBrak danych\n".encode()
    bufor = io.StringIO()
    zapis = csv.DictWriter(bufor, fieldnames=list(wiersze_csv[0].keys()), delimiter=";")
    zapis.writeheader()
    zapis.writerows({k: komorka_csv(v) for k, v in w.items()} for w in wiersze_csv)
    return ("\ufeff" + bufor.getvalue()).encode()


def paczka_eksportu(conn, klient_id: int, pdf: bytes | None = None) -> bytes:
    dane = eksport_klienta(conn, klient_id)
    bufor = io.BytesIO()
    with zipfile.ZipFile(bufor, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("dane_klienta.json", json.dumps(dane, ensure_ascii=False, indent=2, default=str))
        z.writestr("klient.csv", _csv([{k: v for k, v in dane["Klient"].items() if k != "Zgody"} | dane["Klient"]["Zgody"]]))
        z.writestr("wizyty.csv", _csv([{k: v for k, v in w.items() if not k.startswith("foto")} for w in dane["Wizyty"]]))
        z.writestr("rezerwacje.csv", _csv(dane["Rezerwacje"]))
        z.writestr("historia_zgod.csv", _csv(dane["Historia zgód"]))
        if pdf:
            z.writestr("dane_klienta.pdf", pdf)
        for w in dane["Wizyty"]+dane.get("Wizyty archiwalne",[]):
            for rodzaj in ("przed", "po"):
                sciezka = sciezka_zdjecia(w.get(f"foto_{rodzaj}"))
                if sciezka:
                    z.write(sciezka, f"zdjecia/{w['data']}_wizyta_{w['id']}_{rodzaj}.jpg")
    return bufor.getvalue()


def _zastap(tekst: str, frazy: list[str], na: str) -> str:
    for f in frazy:
        if f and len(f) >= 3:
            tekst = tekst.replace(f, na)
    return tekst


def anonimizuj(conn, klient_id: int, kto: str) -> dict:
    k = klient(conn, klient_id)
    if not k or k["anonimizowano"]:
        raise ValueError("Nie znaleziono klienta albo został już zanonimizowany.")
    tel = k["telefon"] or ""
    zastepstwo = f"Klient zanonimizowany #{k['id']}"
    frazy = sorted({f"{k['imie']} {k['nazwisko']}".strip(), f"{k['nazwisko']} {k['imie']}".strip(), tel,
                    formatuj_telefon(tel)} - {""}, key=len, reverse=True)
    wynik = {"wizyty": 0, "rezerwacje": 0, "odwolane": 0, "zdjecia": 0, "raporty": 0}
    with transakcja(conn):
        wizyty = wiersze(conn, "SELECT id, foto_przed, foto_po FROM wizyty WHERE (telefon = ? AND telefon != '') "
                               "OR klient_id = ?", (tel, k["id"]))
        for w in wizyty:
            for rodzaj in ("przed", "po"):
                if w[f"foto_{rodzaj}"]:
                    usun_zdjecie(w[f"foto_{rodzaj}"])
                    wynik["zdjecia"] += 1
            conn.execute("UPDATE wizyty SET imie = ?, nazwisko = '', telefon = '', uwagi = '', foto_przed = NULL, "
                         "foto_po = NULL WHERE id = ?", (zastepstwo, w["id"]))
        wynik["wizyty"] = len(wizyty)
        for row in wiersze(conn,"SELECT * FROM wizyty_archiwalne"):
            w=json.loads(row["dane_json"])
            if w.get("klient_id")==k["id"] or (tel and w.get("telefon")==tel):
                for rodzaj in ("przed","po"):
                    if w.get(f"foto_{rodzaj}"):
                        usun_zdjecie(w[f"foto_{rodzaj}"])
                        wynik["zdjecia"]+=1
                w.update(imie=zastepstwo,nazwisko="",telefon="",uwagi="",foto_przed=None,foto_po=None)
                conn.execute("UPDATE wizyty_archiwalne SET dane_json=?,powod=? WHERE id=?",
                             (json.dumps(w,ensure_ascii=False),_zastap(row["powod"],frazy,zastepstwo),row["id"]))
                wynik["wizyty"]+=1
        przyszle = conn.execute(
            "UPDATE rezerwacje SET status = ?, powod = ? WHERE ((telefon = ? AND telefon != '') OR klient_id = ?) "
            "AND status = ? AND data >= ?",
            (STATUS_ODWOLANA, POWOD_ANONIMIZACJI, tel, k["id"], STATUS_ZAPLANOWANA, dzisiaj().isoformat()),
        )
        wynik["odwolane"] = przyszle.rowcount
        rez = conn.execute("UPDATE rezerwacje SET imie = ?, nazwisko = '', telefon = '', notatki = '' "
                           "WHERE (telefon = ? AND telefon != '') OR klient_id = ?", (zastepstwo, tel, k["id"]))
        wynik["rezerwacje"] = rez.rowcount
        conn.execute("UPDATE klienci SET telefon = NULL, imie = ?, nazwisko = '', notatka = '', dane_zdrowotne = '', "
                     "zgoda_sms_przypomnienia = NULL, zgoda_sms_marketing = NULL, zgoda_zdjecia = NULL, "
                     "zgoda_dane_zdrowotne = NULL, anonimizowano = ? WHERE id = ?",
                     (zastepstwo, teraz_tekst(), k["id"]))
        for r in wiersze(conn, "SELECT miesiac, raport_json FROM rozliczenia_miesieczne"):
            nowy = _zastap(r["raport_json"], frazy, zastepstwo)
            if nowy != r["raport_json"]:
                conn.execute("UPDATE rozliczenia_miesieczne SET raport_json = ? WHERE miesiac = ?", (nowy, r["miesiac"]))
                wynik["raporty"] += 1
        for h in wiersze(conn, "SELECT id, szczegoly FROM historia_zmian"):
            nowy = _zastap(h["szczegoly"] or "", frazy, zastepstwo)
            if nowy != (h["szczegoly"] or ""):
                conn.execute("UPDATE historia_zmian SET szczegoly = ? WHERE id = ?", (nowy, h["id"]))
        for r in wiersze(conn,"SELECT miesiac,wersja,raport_json FROM raporty_wersje"):
            nowy=_zastap(r["raport_json"],frazy,zastepstwo)
            conn.execute("UPDATE raporty_wersje SET raport_json=? WHERE miesiac=? AND wersja=?",
                         (nowy,r["miesiac"],r["wersja"]))
        for r in wiersze(conn,"SELECT id,uwagi FROM uzgodnienia"):
            conn.execute("UPDATE uzgodnienia SET uwagi=? WHERE id=?", (_zastap(r["uwagi"],frazy,zastepstwo),r["id"]))
        zapisz_historie(conn, kto, "klient", k["id"], "Anonimizacja danych klienta (RODO)", wynik)
    return wynik


def nieaktywni(conn, lat: int | None = None) -> list[dict]:
    lat = int(lat or dane_administratora(conn)["lat"])
    granica = dzisiaj()
    try:
        granica = granica.replace(year=granica.year - lat)
    except ValueError:
        granica = granica.replace(year=granica.year - lat, day=28)
    wynik = wiersze(
        conn,
        "SELECT k.*, MAX(COALESCE((SELECT MAX(data) FROM wizyty w WHERE w.telefon = k.telefon), ''), "
        "COALESCE((SELECT MAX(data) FROM rezerwacje r WHERE r.telefon = k.telefon), '')) AS ostatnia "
        "FROM klienci k WHERE k.anonimizowano IS NULL",
    )
    return [k for k in wynik if (k["ostatnia"] or (k["utworzono"] or "")[:10] or "0000") < granica.isoformat()]
