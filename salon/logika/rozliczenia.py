import json
from datetime import date, datetime

from ..baza import transakcja, ustawienie, wartosc, wiersz, wiersze, zapisz_historie
from ..konfiguracja import (
    KATEGORIA_FAKTURY_MATERIALY, METODA_PROWIZJI_MARZA, METODA_PROWIZJI_SPRZEDAZ, RODZAJ_MESKA, RODZAJE_PLATNOSCI,
)
from ..narzedzia import (
    dzisiaj, kwota, liczba, minuty, nazwa_miesiaca, ostatni_dzien_miesiaca, poprawna_godzina, teraz, teraz_tekst,
    zakres_miesiaca,
)
from .podatek import netto, platnik_vat

SPOSOB_RECZNY = "Ręczne (przycisk właścicielki)"
SPOSOB_AUTOMATYCZNY = "Automatyczne (1. dzień miesiąca)"
SPOSOB_KOREKTA = "Korekta (przeliczono ponownie)"

OPIS_METODY = (
    "Zysk netto = przychód − wynagrodzenia (podstawa + prowizje + dodatki − potrącenia) − koszty stałe "
    "− faktury za materiały z hurtowni. Zużycie materiałów z wizyt (FIFO) służy do oceny opłacalności usług "
    "i wyników fryzjerek, nie jest odejmowane drugi raz. Koszty stałe oraz podstawy, dodatki i potrącenia "
    "rozdzielane są na usługi proporcjonalnie do czasu pracy. Wynik nie uwzględnia podatku dochodowego."
)


def r2(x) -> float:
    return round(liczba(x), 2)


def metoda_prowizji(conn, miesiac: str) -> str:
    metoda = ustawienie(conn, "metoda_prowizji_sprzedazy", METODA_PROWIZJI_SPRZEDAZ)
    od = ustawienie(conn, "metoda_prowizji_od_miesiaca", "")
    if metoda == METODA_PROWIZJI_MARZA and (not od or miesiac >= od):
        return METODA_PROWIZJI_MARZA
    return METODA_PROWIZJI_SPRZEDAZ


def marza_sprzedazy(pozycje: list[dict], vat: bool) -> float:
    wynik = 0.0
    for p in pozycje:
        wartosc_sprzedazy = netto(p["wartosc"], p["stawka_vat"]) if vat else liczba(p["wartosc"])
        wynik += wartosc_sprzedazy - liczba(p["koszt"])
    return wynik


def _dane_okresu(conn, od: str, do: str, pracownik_id=None) -> list[dict]:
    sql = "SELECT * FROM wizyty WHERE data BETWEEN ? AND ?"
    parametry = [od, do]
    if pracownik_id:
        sql += " AND pracownik_id = ?"
        parametry.append(int(pracownik_id))
    wizyty = wiersze(conn, sql + " ORDER BY data, godzina, id", tuple(parametry))
    if not wizyty:
        return wizyty
    ids = tuple(w["id"] for w in wizyty)
    znaki = ",".join("?" * len(ids))
    uslugi, sprzedaz = {}, {}
    for u in wiersze(conn, f"SELECT * FROM wizyty_uslugi WHERE wizyta_id IN ({znaki}) ORDER BY kolejnosc", ids):
        uslugi.setdefault(u["wizyta_id"], []).append(u)
    for s in wiersze(conn, f"SELECT * FROM wizyty_sprzedaz WHERE wizyta_id IN ({znaki})", ids):
        sprzedaz.setdefault(s["wizyta_id"], []).append(s)
    for w in wizyty:
        w["uslugi"] = uslugi.get(w["id"], [])
        w["sprzedaz"] = sprzedaz.get(w["id"], [])
        w["razem"] = liczba(w["suma_damskie"]) + liczba(w["suma_meskie"]) + liczba(w["suma_sprzedaz"])
    return wizyty


def _baza_sprzedazy(w: dict, metoda: str) -> float:
    if metoda == METODA_PROWIZJI_MARZA:
        return max(0.0, marza_sprzedazy(w["sprzedaz"], bool(w["platnik_vat"])))
    return liczba(w["suma_sprzedaz"])


def _skladniki(conn, miesiac: str | None) -> dict:
    wynik = {}
    if not miesiac:
        return wynik
    for s in wiersze(conn, "SELECT * FROM skladniki_wynagrodzen WHERE miesiac = ? ORDER BY typ, id", (miesiac,)):
        wynik.setdefault(s["pracownik_id"], []).append(s)
    return wynik


def rozliczenie_pracownikow(conn, od: str, do: str, miesiac: str | None = None, pracownik_id=None) -> list[dict]:
    wizyty = _dane_okresu(conn, od, do, pracownik_id)
    metoda = metoda_prowizji(conn, (miesiac or od[:7]))
    skladniki = _skladniki(conn, miesiac)
    pracownicy = wiersze(conn, "SELECT * FROM pracownicy ORDER BY czy_wlasciciel DESC, kolejnosc, nazwa")
    wyniki = []
    for p in pracownicy:
        if pracownik_id and int(p["id"]) != int(pracownik_id):
            continue
        moje = [w for w in wizyty if w["pracownik_id"] == p["id"]]
        lista_skl = skladniki.get(p["id"], [])
        zatrudniony = bool(miesiac) and p["aktywny"] and (p["utworzono"] or "")[:7] <= miesiac
        if not moje and not lista_skl and not (zatrudniony and liczba(p["podstawa"]) > 0):
            continue
        pct_d, pct_m, pct_s = (liczba(p["prowizja_damskie"]) / 100, liczba(p["prowizja_meskie"]) / 100,
                               liczba(p["prowizja_sprzedaz"]) / 100)
        ob_d = sum(liczba(w["suma_damskie"]) for w in moje)
        ob_m = sum(liczba(w["suma_meskie"]) for w in moje)
        ob_s = sum(liczba(w["suma_sprzedaz"]) for w in moje)
        baza_s = sum(_baza_sprzedazy(w, metoda) for w in moje)
        marza = sum(marza_sprzedazy(w["sprzedaz"], bool(w["platnik_vat"])) for w in moje)
        prow_d, prow_m, prow_s = ob_d * pct_d, ob_m * pct_m, baza_s * pct_s
        prowizja = prow_d + prow_m + prow_s
        materialy = sum(liczba(w["koszt_materialow"]) for w in moje)
        godziny = sum(int(w["czas_min"] or 0) for w in moje) / 60
        obrot = ob_d + ob_m + ob_s
        podstawa = liczba(p["podstawa"]) if (zatrudniony or moje) and miesiac else 0.0
        dodatki = sum(liczba(s["kwota"]) for s in lista_skl if s["typ"] == "Dodatek")
        potracenia = sum(liczba(s["kwota"]) for s in lista_skl if s["typ"] != "Dodatek")
        do_wyplaty = podstawa + prowizja + dodatki - potracenia
        zysk = obrot - do_wyplaty - materialy
        uslugi = {}
        for w in moje:
            for linia in _linie_wizyty(w):
                u = uslugi.setdefault(linia["nazwa"], {"Usługa": linia["nazwa"], "Liczba": 0, "Obrót": 0.0,
                                                        "Materiały": 0.0, "Prowizja": 0.0})
                u["Liczba"] += 1 if linia["uslugowa"] else 0
                u["Obrót"] += linia["przychod"]
                u["Materiały"] += linia["materialy"]
                u["Prowizja"] += (linia["przychod"] * (pct_m if linia["rodzaj"] == RODZAJ_MESKA else pct_d)
                                  if linia["uslugowa"] else _baza_sprzedazy(w, metoda) * pct_s)
        lista_uslug = []
        for u in uslugi.values():
            u = {k: (r2(v) if isinstance(v, float) else v) for k, v in u.items()}
            u["Obrót po materiałach"] = r2(u["Obrót"] - u["Materiały"])
            u["Zysk dla salonu"] = r2(u["Obrót"] - u["Materiały"] - u["Prowizja"])
            lista_uslug.append(u)
        lista_uslug.sort(key=lambda u: u["Obrót"], reverse=True)
        wyniki.append({
            "id": p["id"],
            "Fryzjer": p["nazwa"],
            "Obrót damskie": r2(ob_d),
            "Obrót męskie": r2(ob_m),
            "Obrót sprzedaż": r2(ob_s),
            "Marża sprzedaży": r2(marza),
            "Podstawa prowizji od sprzedaży": r2(baza_s),
            "Łączny obrót": r2(obrot),
            "Koszt materiałów": r2(materialy),
            "Obrót po materiałach": r2(obrot - materialy),
            "Prowizja damskie": r2(prow_d),
            "Prowizja męskie": r2(prow_m),
            "Prowizja sprzedaż": r2(prow_s),
            "Prowizja razem": r2(prowizja),
            "Podstawa": r2(podstawa),
            "Dodatki": r2(dodatki),
            "Potrącenia": r2(potracenia),
            "Do wypłaty": r2(do_wyplaty),
            "Zysk dla salonu": r2(zysk),
            "Liczba wizyt": len(moje),
            "Czas pracy (h)": round(godziny, 1),
            "Obrót / h": r2(obrot / godziny) if godziny else 0.0,
            "Wynagrodzenie / h": r2(do_wyplaty / godziny) if godziny else 0.0,
            "Zysk salonu / h": r2(zysk / godziny) if godziny else 0.0,
            "Stawki (%)": {"Damskie": r2(pct_d * 100), "Męskie": r2(pct_m * 100), "Sprzedaż": r2(pct_s * 100)},
            "Usługi": lista_uslug,
            "Składniki": [{"id": s["id"], "Typ": s["typ"], "Opis": s["opis"], "Kwota": r2(s["kwota"])}
                          for s in lista_skl],
        })
    return wyniki


def _linie_wizyty(w: dict) -> list[dict]:
    linie = []
    uslugi = w["uslugi"]
    suma_cen = sum(liczba(u["cena"]) for u in uslugi)
    for u in uslugi:
        udzial = (liczba(u["cena"]) / suma_cen) if suma_cen else (1 / len(uslugi))
        linie.append({
            "nazwa": u["nazwa"], "rodzaj": u["rodzaj"], "uslugowa": True, "przychod": liczba(u["cena"]),
            "materialy": liczba(w["koszt_materialow"]) * udzial,
            "czas": int(u["czas_min"] or 0) or (int(w["czas_min"] or 0) * udzial),
        })
    if not uslugi and liczba(w["koszt_materialow"]):
        linie.append({"nazwa": "Bez usługi", "rodzaj": "", "uslugowa": True, "przychod": 0.0,
                      "materialy": liczba(w["koszt_materialow"]), "czas": int(w["czas_min"] or 0)})
    if liczba(w["suma_sprzedaz"]):
        linie.append({"nazwa": "Sprzedaż produktów", "rodzaj": "", "uslugowa": False,
                      "przychod": liczba(w["suma_sprzedaz"]), "materialy": 0.0, "czas": 0})
    return linie


def analiza_uslug(conn, od: str, do: str, koszty_do_alokacji: float = 0.0) -> list[dict]:
    wizyty = _dane_okresu(conn, od, do)
    if not wizyty:
        return []
    metoda = metoda_prowizji(conn, od[:7])
    stawki = {p["id"]: (liczba(p["prowizja_damskie"]) / 100, liczba(p["prowizja_meskie"]) / 100,
                        liczba(p["prowizja_sprzedaz"]) / 100) for p in wiersze(conn, "SELECT * FROM pracownicy")}
    grupy = {}
    for w in wizyty:
        pct_d, pct_m, pct_s = stawki.get(w["pracownik_id"], (0, 0, 0))
        for linia in _linie_wizyty(w):
            g = grupy.setdefault(linia["nazwa"], {"liczba": 0, "przychod": 0.0, "materialy": 0.0, "prowizje": 0.0,
                                                  "czas": 0.0})
            g["liczba"] += 1
            g["przychod"] += linia["przychod"]
            g["materialy"] += linia["materialy"]
            g["czas"] += linia["czas"]
            if linia["uslugowa"]:
                g["prowizje"] += linia["przychod"] * (pct_m if linia["rodzaj"] == RODZAJ_MESKA else pct_d)
            else:
                g["prowizje"] += _baza_sprzedazy(w, metoda) * pct_s
    czas_razem = sum(g["czas"] for g in grupy.values())
    przychod_razem = sum(g["przychod"] for g in grupy.values())
    wyniki = []
    for nazwa, g in grupy.items():
        bezposredni = g["przychod"] - g["materialy"] - g["prowizje"]
        if czas_razem > 0:
            udzial = g["czas"] / czas_razem
        elif przychod_razem > 0:
            udzial = g["przychod"] / przychod_razem
        else:
            udzial = 0.0
        alokowane = koszty_do_alokacji * udzial
        pelny = bezposredni - alokowane
        godziny = g["czas"] / 60
        n = g["liczba"]
        wyniki.append({
            "Usługa": nazwa,
            "Liczba wykonań": n,
            "Przychód": r2(g["przychod"]),
            "Średni przychód": r2(g["przychod"] / n) if n else 0.0,
            "Koszt materiałów": r2(g["materialy"]),
            "Średni koszt mat.": r2(g["materialy"] / n) if n else 0.0,
            "Prowizje": r2(g["prowizje"]),
            "Zysk bezpośredni": r2(bezposredni),
            "Marża bezpośrednia (%)": round(bezposredni / g["przychod"] * 100, 1) if g["przychod"] > 0 else 0.0,
            "Czas (h)": round(godziny, 1),
            "Średni czas (min)": round(g["czas"] / n, 1) if n else 0.0,
            "Zysk salonu / h": r2(bezposredni / godziny) if godziny else 0.0,
            "Alokowane koszty stałe": r2(alokowane),
            "Zysk pełny": r2(pelny),
            "Opłacalność pełna (%)": round(pelny / g["przychod"] * 100, 1) if g["przychod"] > 0 else 0.0,
        })
    wyniki.sort(key=lambda u: u["Zysk pełny"], reverse=True)
    return wyniki


def koszty_okresu(conn, od: str, do: str, vat: bool) -> tuple[dict, list[dict], float, float]:
    wg_kategorii, pozycje = {}, []
    for k in wiersze(conn, "SELECT * FROM koszty WHERE data BETWEEN ? AND ? ORDER BY data, id", (od, do)):
        suma = liczba(k["kwota_netto"]) if vat and liczba(k["kwota_netto"]) else liczba(k["kwota"])
        wg_kategorii[k["kategoria"]] = wg_kategorii.get(k["kategoria"], 0.0) + suma
        pozycje.append({"id": k["id"], "Data": k["data"], "Kategoria": k["kategoria"], "Opis": k["opis"],
                        "Kwota": r2(suma)})
    faktury = wg_kategorii.get(KATEGORIA_FAKTURY_MATERIALY, 0.0)
    stale = sum(v for kat, v in wg_kategorii.items() if kat != KATEGORIA_FAKTURY_MATERIALY)
    return wg_kategorii, pozycje, stale, faktury


def raport_okresu(conn, od: str, do: str, miesiac: str | None = None) -> dict:
    vat = platnik_vat(conn, miesiac or od[:7])
    wizyty = _dane_okresu(conn, od, do)
    pracownicy = rozliczenie_pracownikow(conn, od, do, miesiac)
    przychod_d = sum(liczba(w["suma_damskie"]) for w in wizyty)
    przychod_m = sum(liczba(w["suma_meskie"]) for w in wizyty)
    przychod_s = sum(liczba(w["suma_sprzedaz"]) for w in wizyty)
    przychod = przychod_d + przychod_m + przychod_s
    zuzycie = sum(liczba(w["koszt_materialow"]) for w in wizyty)
    koszt_sprzedanych = sum(liczba(w["koszt_sprzedanych"]) for w in wizyty)
    marza = sum(marza_sprzedazy(w["sprzedaz"], bool(w["platnik_vat"])) for w in wizyty)
    godziny = sum(int(w["czas_min"] or 0) for w in wizyty) / 60
    prowizje = sum(p["Prowizja razem"] for p in pracownicy)
    podstawy = sum(p["Podstawa"] for p in pracownicy)
    dodatki = sum(p["Dodatki"] for p in pracownicy)
    potracenia = sum(p["Potrącenia"] for p in pracownicy)
    wynagrodzenia = sum(p["Do wypłaty"] for p in pracownicy)
    wg_kategorii, pozycje, stale, faktury = koszty_okresu(conn, od, do, vat)
    uslugi = analiza_uslug(conn, od, do, stale + podstawy + dodatki - potracenia)
    koszty_razem = wynagrodzenia + stale + faktury
    zysk = przychod - koszty_razem
    platnosci = {r: 0.0 for r in RODZAJE_PLATNOSCI}
    for w in wizyty:
        platnosci["Gotówka"] += liczba(w["kwota_gotowka"])
        platnosci["Karta"] += liczba(w["kwota_karta"])
        platnosci["Blik"] += liczba(w["kwota_blik"])
    procent = (lambda x: round(x / przychod * 100, 1) if przychod > 0 else 0.0)
    return {
        "Miesiąc": miesiac or "",
        "Nazwa miesiąca": nazwa_miesiaca(miesiac) if miesiac else f"{od} – {do}",
        "Od": od,
        "Do": do,
        "Wygenerowano": teraz_tekst(),
        "Tryb VAT": ("Salon jest płatnikiem VAT – koszty materiałów, faktur i marża sprzedaży liczone od cen netto."
                     if vat else "Salon nie jest płatnikiem VAT – wszystkie kwoty liczone w cenach brutto."),
        "Metoda prowizji od sprzedaży": ("od marży (sprzedaż minus koszt zakupu FIFO)"
                                         if metoda_prowizji(conn, miesiac or od[:7]) == METODA_PROWIZJI_MARZA
                                         else "od kwoty sprzedaży"),
        "Salon": {
            "Przychód damskie": r2(przychod_d),
            "Przychód męskie": r2(przychod_m),
            "Przychód sprzedaż": r2(przychod_s),
            "Przychód brutto": r2(przychod),
            "Koszt sprzedanych produktów (FIFO)": r2(koszt_sprzedanych),
            "Marża na sprzedaży": r2(marza),
            "Zużycie materiałów (wg wizyt)": r2(zuzycie),
            "Zakupy materiałów (faktury)": r2(faktury),
            "Różnica zakupy − zużycie": r2(faktury - zuzycie - koszt_sprzedanych),
            "Prowizje": r2(prowizje),
            "Podstawy": r2(podstawy),
            "Dodatki": r2(dodatki),
            "Potrącenia": r2(potracenia),
            "Wynagrodzenia razem": r2(wynagrodzenia),
            "Koszty stałe": r2(stale),
            "Koszty razem": r2(koszty_razem),
            "Zysk netto": r2(zysk),
            "Rentowność (%)": procent(zysk),
            "Udział materiałów (%)": procent(faktury),
            "Udział wynagrodzeń (%)": procent(wynagrodzenia),
            "Udział kosztów stałych (%)": procent(stale),
            "Liczba wizyt": len(wizyty),
            "Wizyty anonimowe": sum(1 for w in wizyty if w["anonimowy"]),
            "Godziny pracy": round(godziny, 1),
            "Przychód / h": r2(przychod / godziny) if godziny else 0.0,
            "Zysk netto / h": r2(zysk / godziny) if godziny else 0.0,
        },
        "Płatności": {k: r2(v) for k, v in platnosci.items()},
        "Koszty stałe wg kategorii": {k: r2(v) for k, v in sorted(wg_kategorii.items())},
        "Pozycje kosztów": pozycje,
        "Pracownicy": pracownicy,
        "Usługi": uslugi,
        "Metoda": OPIS_METODY,
    }


def raport_miesiaca(conn, miesiac: str) -> dict:
    od, do = zakres_miesiaca(miesiac)
    return raport_okresu(conn, od, do, miesiac)


def zamkniecie(conn, miesiac: str) -> dict | None:
    w = wiersz(conn, "SELECT * FROM rozliczenia_miesieczne WHERE miesiac = ?", (miesiac,))
    if not w:
        return None
    try:
        w["raport"] = json.loads(w["raport_json"])
    except (TypeError, ValueError):
        w["raport"] = None
    return w


def lista_zamkniec(conn) -> list[dict]:
    wynik = wiersze(conn, "SELECT miesiac, data_zamkniecia, sposob, wersja, raport_json FROM rozliczenia_miesieczne "
                          "ORDER BY miesiac DESC")
    for w in wynik:
        try:
            s = json.loads(w.pop("raport_json"))["Salon"]
        except (TypeError, ValueError, KeyError):
            s = {}
        w["przychod"] = s.get("Przychód brutto", 0.0)
        w["wynagrodzenia"] = s.get("Wynagrodzenia razem", 0.0)
        w["zysk"] = s.get("Zysk netto", 0.0)
    return wynik


def zamknij_miesiac(conn, miesiac: str, sposob: str, uzytkownik: str = "") -> dict:
    with transakcja(conn):
        raport = raport_miesiaca(conn, miesiac)
        stare = wartosc(conn, "SELECT wersja FROM rozliczenia_miesieczne WHERE miesiac = ?", (miesiac,))
        wersja = int(stare) + 1 if stare else 1
        raport["Sposób zamknięcia"] = sposob
        raport["Wersja"] = wersja
        conn.execute(
            "INSERT INTO rozliczenia_miesieczne (miesiac, data_zamkniecia, sposob, wersja, raport_json) "
            "VALUES (?, ?, ?, ?, ?) ON CONFLICT(miesiac) DO UPDATE SET data_zamkniecia = excluded.data_zamkniecia, "
            "sposob = excluded.sposob, wersja = excluded.wersja, raport_json = excluded.raport_json",
            (miesiac, teraz_tekst(), sposob, wersja, json.dumps(raport, ensure_ascii=False)),
        )
        zapisz_historie(conn, uzytkownik or "System", "miesiac", None,
                        f"Zamknięto miesiąc {miesiac} (wersja {wersja})", {"sposob": sposob})
    return raport


def miesiace_z_danymi(conn) -> list[str]:
    miesiace = set()
    for sql in ("SELECT DISTINCT substr(data, 1, 7) FROM wizyty", "SELECT DISTINCT substr(data, 1, 7) FROM koszty",
                "SELECT DISTINCT miesiac FROM skladniki_wynagrodzen"):
        miesiace.update(r[0] for r in conn.execute(sql).fetchall() if r[0] and len(r[0]) == 7)
    return sorted(miesiace)


def automatyczne_zamkniecie_zaleglych(conn) -> list[str]:
    biezacy = dzisiaj().isoformat()[:7]
    zamkniete = {r[0] for r in conn.execute("SELECT miesiac FROM rozliczenia_miesieczne").fetchall()}
    wynik = []
    for miesiac in miesiace_z_danymi(conn):
        if miesiac < biezacy and miesiac not in zamkniete:
            zamknij_miesiac(conn, miesiac, SPOSOB_AUTOMATYCZNY)
            wynik.append(miesiac)
    return wynik


def godzina_zamkniecia_salonu(conn, dzien: date) -> str | None:
    iso = dzien.isoformat()
    grafik = wiersze(conn, "SELECT g.* FROM grafik g JOIN pracownicy p ON p.id = g.pracownik_id "
                           "WHERE g.data = ? AND p.aktywny = 1", (iso,))
    pracujacy = [g for g in grafik if not g["wolne"] and g["do"]]
    if pracujacy:
        return max(pracujacy, key=lambda g: minuty(g["do"]) or 0)["do"]
    if grafik and len(grafik) >= int(wartosc(conn, "SELECT COUNT(*) FROM pracownicy WHERE aktywny = 1", (), 0)):
        return None
    return poprawna_godzina(ustawienie(conn, "godzina_zamkniecia", "18:00")) or "18:00"


def stan_przycisku_zamkniecia(conn, chwila: datetime | None = None) -> dict:
    chwila = chwila or teraz()
    dzien = chwila.date()
    ostatni = dzien == ostatni_dzien_miesiaca(dzien)
    godzina = godzina_zamkniecia_salonu(conn, dzien) if ostatni else None
    po_zamknieciu = ostatni and (godzina is None or chwila.hour * 60 + chwila.minute >= (minuty(godzina) or 0))
    return {"ostatni_dzien": ostatni, "godzina": godzina, "mozna": po_zamknieciu}


def mozna_zamknac_recznie(conn, chwila: datetime | None = None) -> bool:
    return stan_przycisku_zamkniecia(conn, chwila)["mozna"]


def raport_dzienny(conn, dzien: str) -> dict:
    wizyty = _dane_okresu(conn, dzien, dzien)
    pracownicy = {p["id"]: p["nazwa"] for p in wiersze(conn, "SELECT id, nazwa FROM pracownicy")}
    osoby = {}
    for w in wizyty:
        o = osoby.setdefault(w["pracownik_id"], {"Pracownik": pracownicy.get(w["pracownik_id"], "?"), "Wizyty": 0,
                                                 "Damskie": 0.0, "Męskie": 0.0, "Sprzedaż": 0.0, "Razem": 0.0,
                                                 "Materiały": 0.0})
        o["Wizyty"] += 1
        o["Damskie"] += liczba(w["suma_damskie"])
        o["Męskie"] += liczba(w["suma_meskie"])
        o["Sprzedaż"] += liczba(w["suma_sprzedaz"])
        o["Razem"] += w["razem"]
        o["Materiały"] += liczba(w["koszt_materialow"])
        w["pracownik"] = pracownicy.get(w["pracownik_id"], "?")
        w["uslugi_opis"] = " + ".join(u["nazwa"] for u in w["uslugi"])
    return {
        "Dzień": dzien,
        "Utarg": r2(sum(w["razem"] for w in wizyty)),
        "Liczba wizyt": len(wizyty),
        "Płatności": {
            "Gotówka": r2(sum(liczba(w["kwota_gotowka"]) for w in wizyty)),
            "Karta": r2(sum(liczba(w["kwota_karta"]) for w in wizyty)),
            "Blik": r2(sum(liczba(w["kwota_blik"]) for w in wizyty)),
        },
        "Osoby": sorted(({k: (r2(v) if isinstance(v, float) else v) for k, v in o.items()} for o in osoby.values()),
                        key=lambda o: o["Razem"], reverse=True),
        "Wizyty": wizyty,
    }


def dodaj_skladnik(conn, miesiac: str, pracownik_id: int, typ: str, opis: str, kwota_skladnika, kto: str) -> None:
    if typ not in ("Dodatek", "Potrącenie"):
        raise ValueError("Wybierz: dodatek albo potrącenie.")
    suma = kwota(liczba(kwota_skladnika))
    if suma <= 0:
        raise ValueError("Kwota musi być większa od zera.")
    with transakcja(conn):
        conn.execute(
            "INSERT INTO skladniki_wynagrodzen (miesiac, pracownik_id, typ, opis, kwota, utworzono) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (miesiac, int(pracownik_id), typ, (opis or "").strip(), suma, teraz_tekst()),
        )
        zapisz_historie(conn, kto, "skladnik", int(pracownik_id), f"Dodano: {typ}", {"miesiac": miesiac,
                                                                                    "kwota": suma, "opis": opis})


def usun_skladnik(conn, skladnik_id: int, kto: str) -> None:
    with transakcja(conn):
        conn.execute("DELETE FROM skladniki_wynagrodzen WHERE id = ?", (int(skladnik_id),))
        zapisz_historie(conn, kto, "skladnik", int(skladnik_id), "Usunięto składnik wynagrodzenia", {})
