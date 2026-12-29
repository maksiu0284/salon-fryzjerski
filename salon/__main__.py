import argparse
import os
import sqlite3
import sys
import threading
import uuid
import webbrowser
import zipfile
from contextlib import closing

import uvicorn

from . import NAZWA_PROGRAMU, WERSJA, serwer
from .baza import WERSJA_SCHEMATU, polaczenie, przygotuj_baze, ustawienia, zapisz_ustawienie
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
    if os.name != "nt":
        os.umask(0o077)  # nowe pliki salonu (baza, zdjęcia, kopie) tylko dla tego konta
    parser = argparse.ArgumentParser(prog="salon", description=f"{NAZWA_PROGRAMU} {WERSJA}")
    parser.add_argument("--port", type=int, help="port aplikacji (domyślnie z ustawień, 8501)")
    parser.add_argument("--bez-https", action="store_true", help="uruchom bez szyfrowania (rozwiązywanie problemów)")
    parser.add_argument("--bez-przegladarki", action="store_true", help="nie otwieraj przeglądarki po starcie")
    parser.add_argument("--nie-ufaj", action="store_true", help="nie dodawaj certyfikatu salonu do zaufanych na tym komputerze")
    parser.add_argument("--aktualizuj", action="store_true",
                        help="wymagaj istniejącej bazy salon4.db; nie twórz nowego salonu przy błędnej ścieżce")
    parser.add_argument("--nowe-haslo", action="store_true",
                        help="ustaw nowe hasło administratora bez kodu odzyskiwania (tylko na tym komputerze)")
    parser.add_argument("--okno", action="store_true", help="kreator i okno serwera")
    parser.add_argument("--konsola", action="store_true", help="start bez okna zarządzania")
    argumenty = parser.parse_args()
    from . import instalacja
    if (argumenty.okno or len(sys.argv) == 1) and not argumenty.nowe_haslo:
        from .okno import panel
        panel(argumenty, start, sprawdz_baze_przed_startem)
        return
    try:
        with instalacja.blokada(argumenty.port):
            start(argumenty)
    except (OSError, ValueError, RuntimeError, sqlite3.Error) as blad:
        parser.exit(2, f"Uruchomienie zatrzymane: {blad}\n")


def start(argumenty):
    from . import instalacja
    if getattr(argumenty, "nowy", False):
        instalacja.pusty(plik_bazy().parent)
    try:
        sprawdz_baze_przed_startem(argumenty.aktualizuj or argumenty.nowe_haslo)
        archiwum = kopia_przed_aktualizacja()
    except (OSError, ValueError, RuntimeError, sqlite3.Error) as blad:
        raise RuntimeError(f"{blad}\nNie rozpoczęto migracji bazy.") from blad
    if argumenty.nowe_haslo:
        nowe_haslo_z_konsoli()
        return

    try:
        przygotuj_baze()
        with polaczenie() as conn:
            zapisz_ustawienie(conn, "wersja_programu", WERSJA)
        sprawdz_baze_przed_startem(True)
    except Exception as blad:
        raise RuntimeError(f"Błąd przygotowania bazy: {blad}. Kopia do odtworzenia w pustym folderze: {archiwum or 'brak'}") from blad
    from .wydania import harmonogram
    koniec = threading.Event()
    threading.Thread(target=harmonogram, args=(koniec,), daemon=True).start()
    kopie.uruchom_harmonogram(koniec)
    try:
        pierwszy_raz = True
        while not argumenty.okno or not argumenty.stop.is_set():
            if not uruchom(argumenty, pierwszy_raz):
                break
            pierwszy_raz = False
    finally:
        koniec.set()
        serwer.zatrzymaj_serwer_certyfikatu()
        if kopie._watek:
            kopie._watek.join(5)


def sprawdz_baze_przed_startem(wymagana=False, baza=None) -> None:
    """Odczyt bez tworzenia bazy lub zmiany schematu, także przed resetem hasła."""
    baza = baza or plik_bazy()
    if not baza.is_file():
        if wymagana:
            raise ValueError(f"Brak istniejącej bazy: {baza}. Sprawdź katalog SALON_DANE.")
        return
    with closing(sqlite3.connect(baza.resolve().as_uri() + "?mode=ro", uri=True)) as conn:
        if conn.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
            raise ValueError("Baza jest uszkodzona. Zachowaj ją i przywróć sprawdzoną kopię.")
        tabele = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if not {"ustawienia", "pracownicy", "wizyty", "produkty", "partie", "koszty"} <= tabele:
            raise ValueError("Plik salon4.db nie jest rozpoznaną bazą wersji 4.x. Nie wykonano konwersji.")
        row = conn.execute("SELECT wartosc FROM ustawienia WHERE klucz='wersja_schematu'").fetchone()
        wersja = int(row[0]) if row and row[0] else 2
        if wersja < 1 or wersja > WERSJA_SCHEMATU:
            raise ValueError(f"Nieobsługiwana wersja schematu {wersja}; wymagany schemat 1–{WERSJA_SCHEMATU}.")
        from .instalacja import numer
        row = conn.execute("SELECT wartosc FROM ustawienia WHERE klucz='wersja_programu'").fetchone()
        if row and row[0] and not (numer("4.0.0") <= numer(row[0]) <= numer(WERSJA)):
            raise ValueError("Nieobsługiwana wersja programu: " + row[0])


def kopia_przed_aktualizacja():
    if not plik_bazy().exists():
        return
    try:
        with polaczenie() as conn:
            poprzednia = ustawienia(conn).get("wersja_programu", "")
            if poprzednia == WERSJA:
                return
        # Kopii aktualizacyjnej nie usuwa rotacja zwykłych kopii. Zawsze lokalnie,
        # niezależnie od dostępności starego dysku sieciowego z ustawień salonu.
        cel = plik_bazy().parent / "kopie" / "aktualizacje" / f"{WERSJA}-{uuid.uuid4().hex}"
        plik = kopie.wykonaj_kopie(str(cel), 1, f"Przed aktualizacją do {WERSJA}", pelna=True)
        with zipfile.ZipFile(plik) as archiwum:
            if "salon4.db" not in archiwum.namelist() or archiwum.testzip() is not None:
                raise ValueError("Niepoprawna kopia ZIP.")
        print(f"Kopia zapasowa przed aktualizacją: {plik}")
        return plik
    except Exception as blad:
        raise RuntimeError(f"Nie udało się wykonać poprawnej kopii przed aktualizacją ({blad}). "
                           "Sprawdź wolne miejsce i uprawnienia katalogu danych.") from blad


def uruchom(argumenty, otworz_przegladarke: bool) -> bool:
    konf = serwer.wczytaj_konfiguracje()
    if argumenty.port:
        konf["port"] = argumenty.port
    if argumenty.bez_https and konf["tryb"] == "https":
        konf["tryb"] = "http"
    with polaczenie() as conn:
        skonfigurowany = dostep.czy_skonfigurowany(conn)
        nazwa = ustawienia(conn).get("nazwa_salonu") or NAZWA_PROGRAMU
    adres = "127.0.0.1" if konf["tryb"] in ("serwer","lokalny") else (konf.get("adres_nasluchu") or "0.0.0.0")
    https = konf["tryb"] == "https"
    opcje = {}
    if not skonfigurowany:
        https, adres = False, "127.0.0.1"
        print("Pierwsze uruchomienie – wypełnij kreator salonu w przeglądarce na tym komputerze.")
    elif https:
        try:
            serwer.przygotuj_certyfikaty(konf, nazwa, zaufaj=not argumenty.nie_ufaj, stop=getattr(argumenty,"stop",None))
            if argumenty.okno and argumenty.stop.is_set():
                return False
            opcje = {"ssl_certfile": str(serwer.plik_certyfikatu()), "ssl_keyfile": str(serwer.plik_klucza())}
            if not serwer.uruchom_serwer_certyfikatu(konf, nazwa):
                print(f"Uwaga: port {konf['port_certyfikatu']} jest zajęty – strona z certyfikatem nie działa.")
        except Exception as blad:
            raise RuntimeError(f"Nie udało się przygotować HTTPS: {blad}. Nie włączono niezabezpieczonej sieci.") from blad

    from .web.aplikacja import utworz_aplikacje
    app = utworz_aplikacje(https=https)

    print(f"{NAZWA_PROGRAMU} {WERSJA} – {serwer.TRYBY[konf['tryb']] if skonfigurowany else 'kreator salonu'}")
    for etykieta, url in serwer.adresy_dostepu(konf, https):
        if skonfigurowany or "localhost" in url:
            print(f"  {etykieta}: {url}")
    print("Aby zakończyć, zamknij to okno lub naciśnij Ctrl+C.", flush=True)
    app.state.port_wymuszony = argumenty.port
    adresy = serwer.adresy_dostepu(konf, https)
    serwer.PONOWNE_URUCHOMIENIE.clear()

    class SerwerSalonu(uvicorn.Server):
        async def shutdown(self, sockets=None):
            import asyncio
            app.state.gotowy = False
            def domknij():
                # Nie skracaj czasu na zapis ani na wysyłanie odpowiedzi.
                if not self.server_state.tasks:
                    for polaczenie in list(self.server_state.connections):
                        transport = getattr(polaczenie, "transport", None)
                        if transport and transport.is_closing() and not transport.get_write_buffer_size():
                            transport.abort()
            timer = asyncio.get_running_loop().call_later(.8, domknij)
            try:
                await super().shutdown(sockets)
            finally:
                timer.cancel()

        async def on_tick(self, counter):
            if (argumenty.okno and argumenty.stop.is_set()) or serwer.PONOWNE_URUCHOMIENIE.is_set():
                app.state.gotowy = False
                return True
            if counter == 0 and not app.state.gotowy:
                app.state.gotowy = True
                if argumenty.okno:
                    argumenty.kolejka.put(("start", adresy if skonfigurowany else adresy[:1]))
                elif otworz_przegladarke and not argumenty.bez_przegladarki:
                    threading.Thread(target=webbrowser.open, args=(adresy[0][1],), daemon=True).start()
            return await super().on_tick(counter)

    konfiguracja = uvicorn.Config(app, host=adres, port=konf["port"], log_level="warning",
        timeout_keep_alive=2, timeout_graceful_shutdown=6,
        proxy_headers=konf["tryb"] == "serwer", forwarded_allow_ips="127.0.0.1", **opcje)
    try:
        instancja = SerwerSalonu(konfiguracja)
        if sys.platform == "win32" and argumenty.okno:
            import asyncio
            with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
                runner.run(instancja.serve())
        else:
            instancja.run()
    except KeyboardInterrupt:
        return False
    finally:
        app.state.gotowy = False
        app.state.sesje.clear()
        serwer.zatrzymaj_serwer_certyfikatu()
    if argumenty.okno and argumenty.stop.is_set():
        return False
    if serwer.PONOWNE_URUCHOMIENIE.is_set():
        serwer.zatrzymaj_serwer_certyfikatu()
        print("Uruchamianie ponownie z zabezpieczonym połączeniem…", flush=True)
        return True
    return False


if __name__ == "__main__":
    main()
