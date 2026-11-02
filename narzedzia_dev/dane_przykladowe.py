import sys
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from salon.baza import polaczenie, przygotuj_baze
from salon.logika import dostep, magazyn, pracownicy, rezerwacje, wizyty
from salon.narzedzia import dzisiaj, poczatek_tygodnia

USLUGI = [
    ("Strzyżenie damskie", "Strzyżenie", "Damska", 70, 45), ("Strzyżenie męskie", "Strzyżenie", "Męska", 45, 30),
    ("Strzyżenie dziecięce", "Strzyżenie", "Damska", 35, 30), ("Grzywka", "Strzyżenie", "Damska", 20, 15),
    ("Koloryzacja", "Koloryzacja", "Damska", 180, 90), ("Odrost", "Koloryzacja", "Damska", 140, 75),
    ("Baleyage", "Koloryzacja", "Damska", 380, 180), ("Pasemka", "Koloryzacja", "Damska", 260, 120),
    ("Tonowanie", "Koloryzacja", "Damska", 90, 45), ("Modelowanie", "Stylizacja", "Damska", 60, 45),
    ("Upięcie okolicznościowe", "Stylizacja", "Damska", 150, 60), ("Prostowanie", "Stylizacja", "Damska", 80, 45),
    ("Regeneracja Olaplex", "Pielęgnacja", "Damska", 120, 30), ("Mycie i masaż", "Pielęgnacja", "Damska", 30, 15),
    ("Broda", "Barber", "Męska", 40, 30),
]


def main():
    przygotuj_baze()
    with polaczenie() as conn:
        if dostep.czy_skonfigurowany(conn):
            print("Baza ma już dane - pomijam.")
            return
        kod = dostep.kreator(conn, "Salon Ilona", "Ilona", "111111", "Bardzo-dobre-haslo1", "Bardzo-dobre-haslo1")
        anna = pracownicy.dodaj_pracownika(conn, "Anna Kowalska", "222222", "Ilona", podstawa=1000,
                                           prowizja_damskie=40, prowizja_meskie=30, prowizja_sprzedaz=10)
        maks = pracownicy.dodaj_pracownika(conn, "Max St", "333333", "Ilona", prowizja_damskie=35,
                                           prowizja_meskie=35, prowizja_sprzedaz=10)
        for n, (nazwa, kat, rodzaj, cena, czas) in enumerate(USLUGI):
            pracownicy.zapisz_usluge(conn, {"nazwa": nazwa, "kategoria": kat, "rodzaj": rodzaj, "cena": cena,
                                            "czas_min": czas, "kolejnosc": n}, "Ilona")
        for nazwa, jedn, poj, cena, sprz, cs in [("Farba 7.1", "g", 60, 32, 0, 0), ("Oksydant 6%", "ml", 1000, 28, 0, 0),
                                                 ("Szampon regenerujący 250 ml", "szt.", 1, 24, 1, 49),
                                                 ("Odżywka 200 ml", "szt.", 1, 22, 1, 45)]:
            conn.execute("INSERT INTO produkty (nazwa, jednostka, pojemnosc, cena_opakowania, do_sprzedazy, "
                         "cena_sprzedazy) VALUES (?, ?, ?, ?, ?, ?)", (nazwa, jedn, poj, cena, sprz, cs))
            pid = conn.execute("SELECT id FROM produkty WHERE nazwa = ?", (nazwa,)).fetchone()[0]
            ilosc = 12 if jedn == "szt." else 10 * poj
            brutto = cena / poj
            magazyn.przyjmij_partie(conn, pid, ilosc, round(brutto / 1.23, 4), round(brutto, 4),
                                    data=(dzisiaj() - timedelta(days=20)).isoformat(), uzytkownik="Ilona")
        conn.commit()
        uslugi = {u["nazwa"]: u["id"] for u in pracownicy.lista_uslug(conn)}
        poczatek = poczatek_tygodnia(dzisiaj())
        klientki = [("Joanna", "Nowak", "500000001"), ("Ewa", "Nowakowska", "500000002"), ("Marta", "Lis", "500000003"),
                    ("Katarzyna", "Wójcik", "500000004"), ("Piotr", "Zieliński", "500000005"),
                    ("Agnieszka", "Mazur", "500000006"), ("Tomasz", "Kaczmarek", "500000007"),
                    ("Barbara", "Krawczyk", "500000008")]
        plan = [
            (0, 1, "09:00", 0, ["Strzyżenie damskie"]), (0, anna, "10:00", 1, ["Koloryzacja", "Strzyżenie damskie"]),
            (1, maks, "11:00", 4, ["Strzyżenie męskie", "Broda"]), (2, anna, "09:30", 5, ["Modelowanie"]),
            (3, 1, "13:00", 7, ["Odrost"]), (4, anna, "15:00", 2, ["Pasemka"]),
        ]
        dzis = (dzisiaj() - poczatek).days
        plan += [
            (dzis, 1, "09:00", 2, ["Strzyżenie damskie"]), (dzis, anna, "10:00", 0, ["Koloryzacja", "Strzyżenie damskie"]),
            (dzis, anna, "11:30", 3, ["Modelowanie"]), (dzis, maks, "10:00", 4, ["Strzyżenie męskie"]),
            (dzis, maks, "12:00", 6, ["Strzyżenie męskie", "Broda"]), (dzis, 1, "12:00", 5, ["Baleyage"]),
            (dzis, anna, "14:00", 7, ["Odrost"]), (dzis, 1, "15:30", 1, ["Tonowanie"]),
        ]
        for nr, (d, p, g, k, u) in enumerate(plan):
            dzien = poczatek + timedelta(days=d)
            if d != dzis and dzien >= dzisiaj():
                dzien = dzien + timedelta(days=7)
            imie, nazwisko, tel = klientki[k]
            rezerwacje.dodaj(conn, {"data": dzien.isoformat(), "godzina": g, "pracownik_id": p, "imie": imie,
                                    "nazwisko": nazwisko, "telefon": tel, "uslugi": [uslugi[x] for x in u],
                                    "notatki": "Chce chłodniejszy odcień" if nr == 1 else ""}, "Ilona")
        wlascicielka = pracownicy.wlascicielka(conn)
        wlascicielka["czy_wlasciciel"] = 1
        for r in rezerwacje.rezerwacje_zakresu(conn, dzisiaj().isoformat(), dzisiaj().isoformat()):
            if r["godzina"] in ("09:00",) or (r["godzina"] == "10:00" and r["pracownik_id"] == maks):
                pelna = rezerwacje.pobierz(conn, r["id"])
                cennik = {u["id"]: u for u in pracownicy.lista_uslug(conn)}
                wizyty.zapisz_wizyte(conn, {
                    "rezerwacja_id": r["id"], "data": r["data"], "godzina": r["godzina"], "pracownik_id": r["pracownik_id"],
                    "imie": r["imie"], "nazwisko": r["nazwisko"], "telefon": r["telefon"],
                    "uslugi": [{"usluga_id": u["usluga_id"], "nazwa": u["nazwa"], "rodzaj": cennik[u["usluga_id"]]["rodzaj"],
                                "cena": u["cena"], "czas_min": u["czas_min"]} for u in pelna["uslugi"]],
                    "materialy": [{"produkt_id": 1, "ilosc": 30}] if r["pracownik_id"] == 1 else [],
                    "sprzedaz": [{"produkt_id": 3, "ilosc": 1, "cena": 49}] if r["pracownik_id"] == 1 else [],
                    "platnosc": "Karta" if r["pracownik_id"] == 1 else "Gotówka",
                }, wlascicielka)
        conn.commit()
        print("Kod odzyskiwania:", kod)
        print("Pracownicy:", anna, maks)


if __name__ == "__main__":
    main()
