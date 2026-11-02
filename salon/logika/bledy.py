import platform
import sys
import threading
import traceback
from datetime import datetime

from .. import NAZWA_PROGRAMU, STRONA_PROJEKTU, WERSJA
from ..konfiguracja import katalog_danych

MAKS_ROZMIAR = 300_000
_blokada = threading.Lock()


def plik_bledow():
    return katalog_danych() / "bledy.log"


def zapisz_blad(metoda: str, sciezka: str, wyjatek: BaseException) -> None:
    ramki = traceback.extract_tb(wyjatek.__traceback__)[-12:]
    slad = "".join(f"  {r.filename.rsplit('salon', 1)[-1]}:{r.lineno} {r.name}\n" for r in ramki)
    wpis = f"=== {datetime.now():%Y-%m-%d %H:%M:%S} {metoda} {sciezka}\n{type(wyjatek).__name__}\n{slad}\n"
    plik = plik_bledow()
    with _blokada:
        try:
            plik.parent.mkdir(parents=True, exist_ok=True)
            with plik.open("a", encoding="utf-8") as f:
                f.write(wpis)
            if plik.stat().st_size > MAKS_ROZMIAR:
                tresc = plik.read_text(encoding="utf-8", errors="replace")
                plik.write_text(tresc[-MAKS_ROZMIAR // 2:], encoding="utf-8")
        except OSError:
            pass


def ostatnie_bledy(ile: int = 20) -> list[str]:
    plik = plik_bledow()
    if not plik.exists():
        return []
    wpisy = plik.read_text(encoding="utf-8", errors="replace").split("=== ")
    return ["=== " + w.strip() for w in wpisy if w.strip()][-ile:]


def raport(tryb_serwera: str) -> str:
    bledy = ostatnie_bledy()
    linie = [
        f"{NAZWA_PROGRAMU} {WERSJA} – zgłoszenie błędu",
        f"Utworzono: {datetime.now():%Y-%m-%d %H:%M}",
        f"System: {platform.system()} {platform.release()} ({platform.machine()})",
        f"Python: {sys.version.split()[0]}",
        f"Tryb połączenia: {tryb_serwera}",
        "",
        "Opisz poniżej, co robiłaś/robiłeś, gdy wystąpił błąd:",
        "",
        "",
        f"Ostatnie błędy programu ({len(bledy)}):" if bledy else "Program nie zapisał żadnych błędów.",
        "",
    ]
    linie += bledy
    linie += ["", f"Zgłoszenia: {STRONA_PROJEKTU}/issues"]
    return "\n".join(linie) + "\n"
