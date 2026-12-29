import os
from pathlib import Path

KATALOG_PROGRAMU = Path(__file__).resolve().parent
KATALOG_SZABLONOW = KATALOG_PROGRAMU / "szablony"
KATALOG_STATYCZNY = KATALOG_PROGRAMU / "statyczne"


def katalog_danych() -> Path:
    sciezka = os.environ.get("SALON_DANE")
    katalog = Path(sciezka).expanduser() if sciezka else Path.home() / "SalonFryzjerski"
    if not katalog.exists():
        katalog.mkdir(mode=0o700, parents=True, exist_ok=True)  # nowy salon: dane tylko dla tego konta
    elif os.name != "nt":
        try:
            if katalog.stat().st_mode & 0o077:
                katalog.chmod(0o700)  # dane z wcześniejszych wersji: tylko dla tego konta
        except OSError:
            pass
    return katalog


def plik_bazy() -> Path:
    return katalog_danych() / "salon4.db"


def katalog_zdjec() -> Path:
    katalog = katalog_danych() / "zdjecia"
    katalog.mkdir(parents=True, exist_ok=True)
    return katalog


def katalog_kopii() -> Path:
    return katalog_danych() / "kopie"


def katalog_certyfikatow() -> Path:
    return katalog_danych() / "certyfikaty"


def plik_konfiguracji_serwera() -> Path:
    return katalog_danych() / "serwer.json"


def plik_klucza_sesji() -> Path:
    return katalog_danych() / "klucz_sesji.bin"


PORT_APLIKACJI = 8501
PORT_CERTYFIKATU = 8502

MIN_DLUGOSC_HASLA = 12
LIMIT_PROB_LOGOWANIA = 5
LIMIT_PROB_Z_ADRESU = 20
LIMIT_PROB_PROFILU = 30  # łącznie ze wszystkich adresów w oknie blokady
OKNO_BLOKADY_MIN = 15
ALFABET_KODU = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"
DLUGOSC_PIN = 6
ITERACJE_PBKDF2 = 200_000

MAKS_ROZMIAR_ZDJECIA = 1600
JAKOSC_ZDJECIA = 85
MAKS_WIELKOSC_PLIKU = 25 * 1024 * 1024

STATUS_ZAPLANOWANA = "Zaplanowana"
STATUS_ROZLICZONA = "Rozliczona"
STATUS_NIEOBECNY = "Nie przyszedł"
STATUS_ODWOLANA = "Odwołana"
STATUSY_REZERWACJI = [STATUS_ZAPLANOWANA, STATUS_ROZLICZONA, STATUS_NIEOBECNY, STATUS_ODWOLANA]

PLATNOSC_GOTOWKA = "Gotówka"
PLATNOSC_KARTA = "Karta"
PLATNOSC_BLIK = "Blik"
RODZAJE_PLATNOSCI = [PLATNOSC_GOTOWKA, PLATNOSC_KARTA, PLATNOSC_BLIK]
PLATNOSC_DZIELONA = "Dzielona"

RODZAJ_DAMSKA = "Damska"
RODZAJ_MESKA = "Męska"
RODZAJE_USLUGI = [RODZAJ_DAMSKA, RODZAJ_MESKA]

KATEGORIA_FAKTURY_MATERIALY = "Materiały (faktury hurtowni)"
KATEGORIE_KOSZTOW = [
    "Czynsz i Rachunki",
    "Marketing i Reklama",
    "Zus i Księgowość",
    KATEGORIA_FAKTURY_MATERIALY,
    "Inne i Serwis",
]
TYPY_SKLADNIKOW = ["Dodatek", "Potrącenie"]

METODA_PROWIZJI_SPRZEDAZ = "od_sprzedazy"
METODA_PROWIZJI_MARZA = "od_marzy"

JEDNOSTKI = ["ml", "g", "szt"]
CZESTOTLIWOSCI_KOPII = ["Wyłączona", "Codziennie", "Co tydzień"]

PRZYPISEK_WLASCICIELA = " (Właściciel)"
PROFIL_ADMINA = "Tryb administratora"
PROFIL_ODZYSKIWANIA = "Odzyskiwanie hasła"

DOMYSLNE_USTAWIENIA = {
    "nazwa_salonu": "Salon Fryzjerski",
    "imie_wlascicielki": "",
    "typ_systemu_sms": "Android",
    "auto_wylogowanie_min": "15",
    "platnik_vat": "0",
    "platnik_vat_od_miesiaca": "",
    "stawka_vat_uslug": "23",
    "stawka_vat_produktow": "23",
    "metoda_prowizji_sprzedazy": METODA_PROWIZJI_SPRZEDAZ,
    "metoda_prowizji_od_miesiaca": "",
    "kopia_katalog": "",
    "kopia_czestotliwosc": "Codziennie",
    "kopia_godzina": "20:00",
    "kopia_dzien_tygodnia": "6",
    "kopia_ile_zachowac": "10",
    "godzina_otwarcia": "09:00",
    "godzina_zamkniecia": "18:00",
    "maskowanie_telefonow": "0",
    "okres_przechowywania_lat": "3",
    "rodo_administrator": "",
    "rodo_adres": "",
    "rodo_nip": "",
    "rodo_kontakt": "",
    "kopia_ostatnia": "",
    "kopia_ostatnia_info": "",
    "kopia_ostatni_blad": "",
}

KOLORY_FRYZJEREK = ["c1", "c2", "c3", "c4", "c5", "c6"]
