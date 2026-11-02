import argparse
import sys
import threading
import webbrowser

import uvicorn

from . import NAZWA_PROGRAMU, WERSJA, serwer
from .baza import polaczenie, przygotuj_baze, ustawienia, zapisz_ustawienie
from .konfiguracja import plik_bazy
from .logika import dostep, kopie


def nowe_haslo_z_konsoli() -> None:
    import getpass

    from .logika import dostep
    from .logika.pracownicy import BladDanych
    from .narzedzia import czy_poprawny_pin

    przygotuj_baze()
    with polaczenie() as conn:
        if not dostep.czy_skonfigurowany(conn):
            print("Program nie jest jeszcze skonfigurowany – uruchom go normalnie i wypełnij kreator.")
            return
        print("Ustawienie nowego hasła administratora. Wyłącz najpierw działający program.")
        nowe = getpass.getpass("Nowe hasło: ")
        nowe2 = getpass.getpass("Powtórz nowe hasło: ")
        pin = getpass.getpass("Nowy PIN właścicielki (6 cyfr, Enter – bez zmiany): ").strip()
        try:
            if pin and not czy_poprawny_pin(pin):
                raise BladDanych("PIN musi mieć dokładnie 6 cyfr.")
            dostep._ustaw_haslo(conn, nowe, nowe2, "Konsola komputera salonu")
            if dostep.ustaw_pin_wlascicielki(conn, pin, "Konsola komputera salonu"):
                print("PIN właścicielki zmieniony.")
        except BladDanych as blad:
            print(blad)
            return
        kod = dostep.nowy_kod(conn, "Konsola komputera salonu")
    print("Hasło zmienione. Nowy kod odzyskiwania (zapisz go i schowaj):")
    print(f"  {kod}")


def main() -> None:
    parser = argparse.ArgumentParser(prog="salon", description=f"{NAZWA_PROGRAMU} {WERSJA}")
    parser.add_argument("--port", type=int, help="port aplikacji (domyślnie z ustawień, 8501)")
    parser.add_argument("--bez-https", action="store_true", help="uruchom bez szyfrowania (rozwiązywanie problemów)")
    parser.add_argument("--bez-przegladarki", action="store_true", help="nie otwieraj przeglądarki po starcie")
    parser.add_argument("--nie-ufaj", action="store_true", help="nie dodawaj certyfikatu salonu do zaufanych na tym komputerze")
    parser.add_argument("--nowe-haslo", action="store_true",
                        help="ustaw nowe hasło administratora bez kodu odzyskiwania (tylko na tym komputerze)")
    argumenty = parser.parse_args()
    if argumenty.nowe_haslo:
        nowe_haslo_z_konsoli()
        return

    kopia_przed_aktualizacja()
    przygotuj_baze()
    with polaczenie() as conn:
        zapisz_ustawienie(conn, "wersja_programu", WERSJA)
    kopie.uruchom_harmonogram()
    pierwszy_raz = True
    while True:
        if not uruchom(argumenty, pierwszy_raz):
            break
        pierwszy_raz = False
    sys.exit(0)


def kopia_przed_aktualizacja() -> None:
    if not plik_bazy().exists():
        return
    try:
        with polaczenie() as conn:
            poprzednia = ustawienia(conn).get("wersja_programu", "")
            if poprzednia == WERSJA or not dostep.czy_skonfigurowany(conn):
                return
            k = kopie.konfiguracja_kopii(conn)
        plik = kopie.wykonaj_kopie(k["katalog"], k["ile_zachowac"] + 1, f"Przed aktualizacją do {WERSJA}")
        print(f"Kopia zapasowa przed aktualizacją: {plik}")
    except Exception as blad:
        print(f"Uwaga: nie udało się wykonać kopii przed aktualizacją ({blad}).")


def uruchom(argumenty, otworz_przegladarke: bool) -> bool:
    konf = serwer.wczytaj_konfiguracje()
    if argumenty.port:
        konf["port"] = argumenty.port
    if argumenty.bez_https and konf["tryb"] == "https":
        konf["tryb"] = "http"
    with polaczenie() as conn:
        skonfigurowany = dostep.czy_skonfigurowany(conn)
        nazwa = ustawienia(conn).get("nazwa_salonu") or NAZWA_PROGRAMU
    adres = "127.0.0.1" if konf["tryb"] == "serwer" else (konf.get("adres_nasluchu") or "0.0.0.0")
    https = konf["tryb"] == "https"
    opcje = {}
    if not skonfigurowany:
        https, adres = False, "127.0.0.1"
        print("Pierwsze uruchomienie – wypełnij kreator salonu w przeglądarce na tym komputerze.")
    elif https:
        try:
            serwer.przygotuj_certyfikaty(konf, nazwa, zaufaj=not argumenty.nie_ufaj)
            opcje = {"ssl_certfile": str(serwer.plik_certyfikatu()), "ssl_keyfile": str(serwer.plik_klucza())}
            if not serwer.uruchom_serwer_certyfikatu(konf, nazwa):
                print(f"Uwaga: port {konf['port_certyfikatu']} jest zajęty – strona z certyfikatem nie działa.")
        except Exception as blad:
            print(f"Nie udało się przygotować HTTPS ({blad}). Program działa bez szyfrowania.")
            https, konf["tryb"] = False, "http"

    from .web.aplikacja import utworz_aplikacje
    app = utworz_aplikacje(https=https)

    print(f"{NAZWA_PROGRAMU} {WERSJA} – {serwer.TRYBY[konf['tryb']] if skonfigurowany else 'kreator salonu'}")
    for etykieta, url in serwer.adresy_dostepu(konf, https):
        if skonfigurowany or "localhost" in url:
            print(f"  {etykieta}: {url}")
    print("Aby zakończyć, zamknij to okno lub naciśnij Ctrl+C.", flush=True)
    if otworz_przegladarke and not argumenty.bez_przegladarki:
        start = f"{'https' if https else 'http'}://localhost:{konf['port']}"
        threading.Timer(1.5, lambda: webbrowser.open(start)).start()
    konfiguracja = uvicorn.Config(app, host=adres, port=konf["port"], log_level="warning",
                                  proxy_headers=konf["tryb"] == "serwer", forwarded_allow_ips="127.0.0.1", **opcje)
    serwer_http = uvicorn.Server(konfiguracja)
    serwer.PONOWNE_URUCHOMIENIE.clear()

    def czuwaj():
        while not serwer_http.should_exit:
            if serwer.PONOWNE_URUCHOMIENIE.wait(0.5):
                serwer_http.should_exit = True

    threading.Thread(target=czuwaj, name="ponowne_uruchomienie", daemon=True).start()
    try:
        serwer_http.run()
    except KeyboardInterrupt:
        return False
    if serwer.PONOWNE_URUCHOMIENIE.is_set():
        serwer.zatrzymaj_serwer_certyfikatu()
        print("Uruchamianie ponownie z zabezpieczonym połączeniem…", flush=True)
        return True
    return False


if __name__ == "__main__":
    main()
