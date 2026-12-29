from dataclasses import dataclass, field

from ..baza import transakcja, wartosc, wiersz, wiersze, zapisz_historie
from ..konfiguracja import JEDNOSTKI
from ..narzedzia import dzisiaj, ilosc_tekst, kwota, liczba, teraz_tekst

DOKLADNOSC = 1e-9


class BladMagazynu(ValueError):
    pass


@dataclass
class Wydanie:
    produkt_id: int
    ilosc: float
    koszt_netto: float = 0.0
    koszt_brutto: float = 0.0
    niedobor: float = 0.0
    pobrania: list = field(default_factory=list)

    def koszt(self, platnik_vat: bool) -> float:
        return kwota(self.koszt_brutto)


def netto_z_brutto(brutto: float, stawka: float) -> float:
    return liczba(brutto) / (1 + liczba(stawka) / 100)


def brutto_z_netto(netto: float, stawka: float) -> float:
    return liczba(netto) * (1 + liczba(stawka) / 100)


def produkt(conn, produkt_id: int) -> dict:
    p = wiersz(conn, "SELECT * FROM produkty WHERE id = ?", (int(produkt_id),))
    if not p:
        raise BladMagazynu("Nie znaleziono produktu w magazynie.")
    return p


def stan(conn, produkt_id: int) -> float:
    suma = wartosc(conn, "SELECT SUM(pozostalo) FROM partie WHERE produkt_id = ?", (int(produkt_id),), 0.0)
    niedobor = wartosc(conn, "SELECT niedobor FROM produkty WHERE id = ?", (int(produkt_id),), 0.0)
    return round(liczba(suma) - liczba(niedobor), 6)


def cena_karty(p: dict) -> tuple[float, float]:
    pojemnosc = liczba(p.get("pojemnosc"), 1.0) or 1.0
    brutto = liczba(p.get("cena_opakowania")) / pojemnosc
    return netto_z_brutto(brutto, p.get("stawka_vat", 23)), brutto


def ostatnia_cena(conn, produkt_id: int) -> tuple[float, float]:
    ostatnia = wiersz(
        conn,
        "SELECT cena_netto, cena_brutto FROM partie WHERE produkt_id = ? ORDER BY data DESC, id DESC LIMIT 1",
        (int(produkt_id),),
    )
    if ostatnia:
        return liczba(ostatnia["cena_netto"]), liczba(ostatnia["cena_brutto"])
    return cena_karty(produkt(conn, produkt_id))


def przyjmij_partie(
    conn,
    produkt_id: int,
    ilosc: float,
    cena_netto: float,
    cena_brutto: float,
    stawka_vat: float = 23.0,
    data: str | None = None,
    hurtownia: str = "",
    dokument: str = "",
    zrodlo: str = "Dostawa",
    uzytkownik: str = "",
) -> int:
    ilosc = liczba(ilosc)
    if ilosc <= 0:
        raise BladMagazynu("Ilość dostawy musi być większa od zera.")
    with transakcja(conn):
        p = produkt(conn, produkt_id)
        zalegle = min(liczba(p["niedobor"]), ilosc)
        pozostalo = ilosc - zalegle
        if zalegle > 0:
            conn.execute("UPDATE produkty SET niedobor = niedobor - ? WHERE id = ?", (zalegle, p["id"]))
        kursor = conn.execute(
            "INSERT INTO partie (produkt_id, data, ilosc, pozostalo, cena_netto, cena_brutto, stawka_vat, hurtownia, "
            "dokument, zrodlo, utworzono) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                p["id"], data or dzisiaj().isoformat(), ilosc, pozostalo, liczba(cena_netto), liczba(cena_brutto),
                liczba(stawka_vat), hurtownia, dokument, zrodlo, teraz_tekst(),
            ),
        )
        partia_id = kursor.lastrowid
        conn.execute(
            "INSERT INTO ruchy_magazynu (czas, produkt_id, partia_id, ilosc, cena_netto, cena_brutto, typ, opis, "
            "uzytkownik) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                teraz_tekst(), p["id"], partia_id, ilosc, liczba(cena_netto), liczba(cena_brutto),
                "dostawa" if zrodlo == "Dostawa" else zrodlo.lower(),
                (f"{hurtownia} {dokument}".strip() + (f" (pokryto niedobór {zalegle:g})" if zalegle else "")).strip(),
                uzytkownik,
            ),
        )
    return partia_id


def wydaj(conn, produkt_id: int, ilosc: float, typ: str, wizyta_id: int | None = None,
          uzytkownik: str = "", opis: str = "") -> Wydanie:
    ilosc = liczba(ilosc)
    if ilosc <= 0:
        raise BladMagazynu("Ilość musi być większa od zera.")
    wynik = Wydanie(produkt_id=int(produkt_id), ilosc=ilosc)
    with transakcja(conn):
        produkt(conn, produkt_id)
        do_pobrania = ilosc
        partie = wiersze(
            conn,
            "SELECT id, pozostalo, cena_netto, cena_brutto FROM partie WHERE produkt_id = ? AND pozostalo > 0 "
            "ORDER BY data, id",
            (int(produkt_id),),
        )
        for partia in partie:
            if do_pobrania <= DOKLADNOSC:
                break
            ile = min(do_pobrania, liczba(partia["pozostalo"]))
            conn.execute("UPDATE partie SET pozostalo = pozostalo - ? WHERE id = ?", (ile, partia["id"]))
            conn.execute(
                "INSERT INTO ruchy_magazynu (czas, produkt_id, partia_id, ilosc, cena_netto, cena_brutto, typ, "
                "wizyta_id, opis, uzytkownik) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (teraz_tekst(), int(produkt_id), partia["id"], -ile, partia["cena_netto"], partia["cena_brutto"],
                 typ, wizyta_id, opis, uzytkownik),
            )
            wynik.koszt_netto += ile * liczba(partia["cena_netto"])
            wynik.koszt_brutto += ile * liczba(partia["cena_brutto"])
            wynik.pobrania.append((partia["id"], ile))
            do_pobrania -= ile
        if do_pobrania > DOKLADNOSC:
            cena_n, cena_b = ostatnia_cena(conn, produkt_id)
            conn.execute("UPDATE produkty SET niedobor = niedobor + ? WHERE id = ?", (do_pobrania, int(produkt_id)))
            conn.execute(
                "INSERT INTO ruchy_magazynu (czas, produkt_id, partia_id, ilosc, cena_netto, cena_brutto, typ, "
                "wizyta_id, opis, uzytkownik) VALUES (?, ?, NULL, ?, ?, ?, ?, ?, ?, ?)",
                (teraz_tekst(), int(produkt_id), -do_pobrania, cena_n, cena_b, typ, wizyta_id,
                 (opis + " (ponad stan)").strip(), uzytkownik),
            )
            wynik.koszt_netto += do_pobrania * cena_n
            wynik.koszt_brutto += do_pobrania * cena_b
            wynik.niedobor = do_pobrania
            wynik.pobrania.append((None, do_pobrania))
    wynik.koszt_netto = round(wynik.koszt_netto, 4)
    wynik.koszt_brutto = round(wynik.koszt_brutto, 4)
    return wynik


def zuzycie_wizyty(conn, wizyta_id) -> dict[int, float]:
    """Ilości, które rozliczona wizyta już pobrała z magazynu (bez cofniętych ruchów)."""
    if not wizyta_id:
        return {}
    return {int(r["produkt_id"]): -liczba(r["ilosc"]) for r in wiersze(
        conn, "SELECT produkt_id, SUM(ilosc) AS ilosc FROM ruchy_magazynu WHERE wizyta_id = ? AND cofniety = 0 "
              "AND ilosc < 0 GROUP BY produkt_id", (int(wizyta_id),))}


def ostrzezenia_stanu(conn, materialy, sprzedaz, wizyta_id=None) -> list[str]:
    """Ostrzeżenia o zużyciu ponad stan (M8). Nie blokują zapisu i nie zmieniają FIFO ani kosztów.

    Ten sam produkt z materiałów i sprzedaży jest sumowany. Przy poprawianiu wizyty do stanu doliczane jest to,
    co ta wizyta już pobrała, więc ostrzeżenie nie jest fałszywe.
    """
    wpisano: dict[int, float] = {}
    for poz in list(materialy or []) + list(sprzedaz or []):
        ilosc = liczba(poz.get("ilosc"))
        if poz.get("produkt_id") and ilosc > 0:
            pid = int(liczba(poz["produkt_id"]))
            wpisano[pid] = wpisano.get(pid, 0.0) + ilosc
    juz = zuzycie_wizyty(conn, wizyta_id)
    wynik = []
    for pid, suma in wpisano.items():
        p = wiersz(conn, "SELECT nazwa, jednostka FROM produkty WHERE id = ?", (pid,))
        if not p:
            continue
        dostepne = round(stan(conn, pid) + juz.get(pid, 0.0), 6)
        if suma > dostepne + 1e-6:
            j = f" {p['jednostka']}" if p["jednostka"] else ""
            wynik.append(f"{p['nazwa']}: na stanie {ilosc_tekst(dostepne)}{j}, wpisano {ilosc_tekst(round(suma, 6))}{j}. "
                         "Możesz zapisać, stan będzie ujemny.")
    return wynik


def cofnij_wydania_wizyty(conn, wizyta_id: int, uzytkownik: str = "") -> int:
    licznik = 0
    with transakcja(conn):
        ruchy = wiersze(
            conn,
            "SELECT * FROM ruchy_magazynu WHERE wizyta_id = ? AND cofniety = 0 AND ilosc < 0 ORDER BY id DESC",
            (int(wizyta_id),),
        )
        for r in ruchy:
            ile = -liczba(r["ilosc"])
            if r["partia_id"] is not None:
                conn.execute("UPDATE partie SET pozostalo = pozostalo + ? WHERE id = ?", (ile, r["partia_id"]))
            else:
                niedobor = liczba(wartosc(conn, "SELECT niedobor FROM produkty WHERE id = ?", (r["produkt_id"],), 0.0))
                zdejmij = min(niedobor, ile)
                if zdejmij > 0:
                    conn.execute("UPDATE produkty SET niedobor = niedobor - ? WHERE id = ?", (zdejmij, r["produkt_id"]))
                reszta = ile - zdejmij
                if reszta > DOKLADNOSC:
                    conn.execute(
                        "INSERT INTO partie (produkt_id, data, ilosc, pozostalo, cena_netto, cena_brutto, zrodlo, "
                        "utworzono) VALUES (?, ?, ?, ?, ?, ?, 'Zwrot', ?)",
                        (r["produkt_id"], dzisiaj().isoformat(), reszta, reszta, r["cena_netto"], r["cena_brutto"],
                         teraz_tekst()),
                    )
            conn.execute("UPDATE ruchy_magazynu SET cofniety = 1 WHERE id = ?", (r["id"],))
            conn.execute(
                "INSERT INTO ruchy_magazynu (czas, produkt_id, partia_id, ilosc, cena_netto, cena_brutto, typ, "
                "wizyta_id, opis, uzytkownik, cofniety) VALUES (?, ?, ?, ?, ?, ?, 'zwrot', ?, ?, ?, 1)",
                (teraz_tekst(), r["produkt_id"], r["partia_id"], ile, r["cena_netto"], r["cena_brutto"], wizyta_id,
                 f"Cofnięcie: {r['typ']}", uzytkownik),
            )
            licznik += 1
    return licznik


def korekta_stanu(conn, produkt_id: int, nowy_stan: float, uzytkownik: str = "") -> float:
    roznica = round(liczba(nowy_stan) - stan(conn, produkt_id), 6)
    if abs(roznica) < 1e-6:
        return 0.0
    if roznica > 0:
        cena_n, cena_b = ostatnia_cena(conn, produkt_id)
        p = produkt(conn, produkt_id)
        przyjmij_partie(conn, produkt_id, roznica, cena_n, cena_b, p["stawka_vat"], zrodlo="Korekta",
                        uzytkownik=uzytkownik)
    else:
        wydaj(conn, produkt_id, -roznica, "korekta", uzytkownik=uzytkownik, opis="Inwentaryzacja")
    return roznica


def lista_produktow(conn, tylko_aktywne: bool = True) -> list[dict]:
    warunek = "WHERE p.aktywny = 1" if tylko_aktywne else ""
    produkty = wiersze(
        conn,
        f"SELECT p.*, COALESCE((SELECT SUM(pozostalo) FROM partie WHERE produkt_id = p.id), 0) - p.niedobor AS stan "
        f"FROM produkty p {warunek} ORDER BY p.nazwa COLLATE NOCASE",
    )
    for p in produkty:
        p["stan"] = round(liczba(p["stan"]), 6)
        p["cena_jedn_netto"], p["cena_jedn_brutto"] = ostatnia_cena(conn, p["id"])
    return produkty


def zapisz_produkt(conn, dane: dict, kto: str, produkt_id: int | None = None) -> int:
    nazwa = (dane.get("nazwa") or "").strip()
    if not nazwa:
        raise BladMagazynu("Podaj nazwę produktu.")
    jednostka = dane.get("jednostka") if dane.get("jednostka") in JEDNOSTKI else "ml"
    pojemnosc = liczba(dane.get("pojemnosc"), 1.0)
    if pojemnosc <= 0:
        raise BladMagazynu("Pojemność opakowania musi być większa od zera.")
    wartosci = (
        nazwa, jednostka, max(0.0, liczba(dane.get("min_stan"))), pojemnosc,
        kwota(max(0.0, liczba(dane.get("cena_opakowania")))), liczba(dane.get("stawka_vat"), 23.0),
        1 if dane.get("do_sprzedazy") in ("1", "on", True, 1) else 0, kwota(max(0.0, liczba(dane.get("cena_sprzedazy")))),
    )
    with transakcja(conn):
        if wartosc(conn, "SELECT 1 FROM produkty WHERE nazwa = ? COLLATE NOCASE AND id != ?", (nazwa, produkt_id or 0)):
            raise BladMagazynu("Produkt o takiej nazwie już istnieje.")
        if produkt_id:
            conn.execute(
                "UPDATE produkty SET nazwa = ?, jednostka = ?, min_stan = ?, pojemnosc = ?, cena_opakowania = ?, "
                "stawka_vat = ?, do_sprzedazy = ?, cena_sprzedazy = ?, aktywny = 1 WHERE id = ?",
                wartosci + (int(produkt_id),),
            )
            zapisz_historie(conn, kto, "produkt", int(produkt_id), "Zmiana produktu", {"nazwa": nazwa})
            if "czasowo_nieuzywany" in dane:
                conn.execute("UPDATE produkty SET czasowo_nieuzywany=? WHERE id=?",
                             (int(str(dane["czasowo_nieuzywany"]) in ("1","on","True")),int(produkt_id)))
            return int(produkt_id)
        kursor = conn.execute(
            "INSERT INTO produkty (nazwa, jednostka, min_stan, pojemnosc, cena_opakowania, stawka_vat, do_sprzedazy, "
            "cena_sprzedazy) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            wartosci,
        )
        zapisz_historie(conn, kto, "produkt", kursor.lastrowid, "Dodano produkt", {"nazwa": nazwa})
        conn.execute("UPDATE produkty SET czasowo_nieuzywany=? WHERE id=?",
                     (int(str(dane.get("czasowo_nieuzywany","0")) in ("1","on","True")),kursor.lastrowid))
        return kursor.lastrowid


def usun_produkt(conn, produkt_id: int, kto: str) -> str:
    p = produkt(conn, produkt_id)
    with transakcja(conn):
        uzywany = wartosc(conn, "SELECT 1 FROM ruchy_magazynu WHERE produkt_id = ? LIMIT 1", (p["id"],))
        if uzywany:
            conn.execute("UPDATE produkty SET aktywny = 0 WHERE id = ?", (p["id"],))
            komunikat = f"Produkt {p['nazwa']} ukryto – ma historię ruchów, więc zostaje w raportach."
        else:
            conn.execute("DELETE FROM mapowanie_nazw WHERE produkt_id = ?", (p["id"],))
            conn.execute("DELETE FROM partie WHERE produkt_id = ?", (p["id"],))
            conn.execute("DELETE FROM produkty WHERE id = ?", (p["id"],))
            komunikat = f"Usunięto produkt {p['nazwa']}."
        zapisz_historie(conn, kto, "produkt", p["id"], "Usunięto produkt", {"nazwa": p["nazwa"]})
    return komunikat


def partie_produktu(conn, produkt_id: int, tylko_z_zapasem: bool = False) -> list[dict]:
    warunek = " AND pozostalo > 0" if tylko_z_zapasem else ""
    return wiersze(conn, f"SELECT * FROM partie WHERE produkt_id = ?{warunek} ORDER BY data DESC, id DESC LIMIT 200",
                   (int(produkt_id),))


def ruchy_produktu(conn, produkt_id: int, limit: int = 100) -> list[dict]:
    return wiersze(conn, "SELECT * FROM ruchy_magazynu WHERE produkt_id = ? ORDER BY id DESC LIMIT ?",
                   (int(produkt_id), limit))


def wartosc_magazynu(conn, platnik_vat: bool) -> float:
    kolumna = "cena_brutto"
    return kwota(wartosc(conn, f"SELECT SUM(pozostalo * {kolumna}) FROM partie p JOIN produkty x ON x.id = p.produkt_id "
                               f"WHERE x.aktywny = 1 AND pozostalo > 0", (), 0.0))


def do_zamowienia(conn) -> list[dict]:
    wynik = []
    for p in lista_produktow(conn):
        if p["czasowo_nieuzywany"]:
            continue
        if liczba(p["min_stan"]) > 0 and p["stan"] < liczba(p["min_stan"]):
            brak = liczba(p["min_stan"]) - p["stan"]
            pojemnosc = liczba(p["pojemnosc"], 1.0) or 1.0
            p["opakowan"] = max(1, int(-(-brak // pojemnosc)))
            wynik.append(p)
    return wynik


KOLORY_STANU = {
    "czerwony": (0, "Brak na stanie"),
    "pomaranczowy": (1, "Poniżej minimum"),
    "zolty": (2, "Równo z minimum"),
    "zielony": (3, "Powyżej minimum"),
}


def kolor_stanu(p: dict) -> str:
    """M9: czerwony przy zerze lub stanie ujemnym (pierwszeństwo), dalej względem minimum."""
    stan_p, minimum = round(liczba(p["stan"]), 6), round(liczba(p["min_stan"]), 6)
    if stan_p <= 0:
        return "czerwony"
    if stan_p < minimum:
        return "pomaranczowy"
    if stan_p == minimum and minimum > 0:
        return "zolty"
    return "zielony"


def _opakowan_do_minimum(p: dict) -> int:
    brak = liczba(p["min_stan"]) - p["stan"]
    pojemnosc = liczba(p["pojemnosc"], 1.0) or 1.0
    return max(1, int(-(-brak // pojemnosc)))


def pozycje_zamowienia(conn) -> list[dict]:
    """Wszystkie aktywne produkty oprócz czasowo nieużywanych, od czerwonych do zielonych.

    Domyślnie zaznaczone są tylko produkty poniżej ustawionego minimum (jak w do_zamowienia), z liczbą opakowań
    uzupełniającą do minimum. Dla pozostałych proponowane jest 1 opakowanie.
    """
    wynik = []
    for nr, p in enumerate(lista_produktow(conn)):
        if p["czasowo_nieuzywany"]:
            continue
        p["nr"] = nr
        p["kolor"] = kolor_stanu(p)
        p["opis_stanu"] = KOLORY_STANU[p["kolor"]][1]
        if p["kolor"] == "zielony" and liczba(p["min_stan"]) <= 0:
            p["opis_stanu"] = "Bez minimum"
        p["domyslnie"] = liczba(p["min_stan"]) > 0 and p["stan"] < liczba(p["min_stan"])
        p["opakowan"] = _opakowan_do_minimum(p) if p["domyslnie"] else 1
        p["po"] = f"(po {p['pojemnosc']:g} {p['jednostka']})"
        wynik.append(p)
    wynik.sort(key=lambda p: (KOLORY_STANU[p["kolor"]][0], p["nr"]))
    return wynik


def naglowek_zamowienia(nazwa_salonu: str) -> str:
    return f"Zamówienie – {nazwa_salonu}, {dzisiaj().strftime('%d.%m.%Y')}"


def tekst_zamowienia(conn, nazwa_salonu: str, wybor: dict | None = None) -> str:
    """Tekst zamówienia. Bez wyboru jak dotąd: produkty poniżej minimum. Z wyborem: tylko zaznaczone,
    z wpisanymi liczbami opakowań, w kolejności nazw."""
    if wybor is None:
        pozycje = do_zamowienia(conn)
    else:
        pozycje = []
        for p in sorted(pozycje_zamowienia(conn), key=lambda p: p["nr"]):
            if p["id"] in wybor and int(wybor[p["id"]]) >= 1:
                p["opakowan"] = int(wybor[p["id"]])
                pozycje.append(p)
    if not pozycje:
        return ""
    linie = [naglowek_zamowienia(nazwa_salonu), ""]
    for i, p in enumerate(pozycje, 1):
        linie.append(f"{i}. {p['nazwa']} – {p['opakowan']} op. (po {p['pojemnosc']:g} {p['jednostka']})")
    return "\n".join(linie)


def import_zbiorczy(conn, tekst: str, kto: str) -> tuple[int, list[str]]:
    dodane, bledy = 0, []
    for nr, linia in enumerate((tekst or "").splitlines(), 1):
        if not linia.strip():
            continue
        pola = [p.strip() for p in linia.replace("\t", ";").split(";")]
        if len(pola) < 2:
            bledy.append(f"Wiersz {nr}: podaj co najmniej nazwę i jednostkę oddzielone średnikiem.")
            continue
        pola += [""] * (8 - len(pola))
        dane = {"nazwa": pola[0], "jednostka": pola[1], "pojemnosc": pola[2] or 1, "cena_opakowania": pola[3],
                "min_stan": pola[4], "stawka_vat": pola[5] or 23, "do_sprzedazy": "1" if pola[6].lower() in
                ("1", "tak", "t", "x") else "0", "cena_sprzedazy": pola[7]}
        try:
            istniejacy = wiersz(conn, "SELECT id FROM produkty WHERE nazwa = ? COLLATE NOCASE", (pola[0],))
            zapisz_produkt(conn, dane, kto, istniejacy["id"] if istniejacy else None)
            dodane += 1
        except BladMagazynu as blad:
            bledy.append(f"Wiersz {nr}: {blad}")
    return dodane, bledy


def lista_hurtowni(conn) -> list[dict]:
    return wiersze(conn, "SELECT * FROM hurtownie ORDER BY nazwa COLLATE NOCASE")


def zapisz_hurtownie(conn, nazwa: str, nip: str, kto: str, hurtownia_id: int | None = None) -> int:
    nazwa = (nazwa or "").strip()
    nip = "".join(z for z in str(nip or "") if z.isdigit())
    if not nazwa:
        raise BladMagazynu("Podaj nazwę hurtowni.")
    if nip and len(nip) != 10:
        raise BladMagazynu("NIP musi mieć 10 cyfr.")
    with transakcja(conn):
        if wartosc(conn, "SELECT 1 FROM hurtownie WHERE nazwa = ? COLLATE NOCASE AND id != ?", (nazwa, hurtownia_id or 0)):
            raise BladMagazynu("Hurtownia o takiej nazwie już istnieje.")
        if hurtownia_id:
            conn.execute("UPDATE hurtownie SET nazwa = ?, nip = ? WHERE id = ?", (nazwa, nip, int(hurtownia_id)))
            return int(hurtownia_id)
        kursor = conn.execute("INSERT INTO hurtownie (nazwa, nip) VALUES (?, ?)", (nazwa, nip))
        zapisz_historie(conn, kto, "hurtownia", kursor.lastrowid, "Dodano hurtownię", {"nazwa": nazwa})
        return kursor.lastrowid


def usun_hurtownie(conn, hurtownia_id: int, kto: str) -> None:
    with transakcja(conn):
        conn.execute("DELETE FROM hurtownie WHERE id = ?", (int(hurtownia_id),))
        zapisz_historie(conn, kto, "hurtownia", int(hurtownia_id), "Usunięto hurtownię", {})
