import shutil
import sqlite3
import tempfile
import threading
import time
import zipfile
import logging
from contextlib import closing
from datetime import datetime, timedelta
from pathlib import Path

from ..baza import polaczenie, przygotuj_baze, ustawienia, zapisz_historie, zapisz_ustawienie
from ..konfiguracja import CZESTOTLIWOSCI_KOPII, katalog_danych, katalog_kopii, katalog_zdjec, plik_bazy
from ..narzedzia import liczba, poprawna_godzina, teraz_tekst

NAZWA_BAZY_W_KOPII = "salon4.db"
MAKS_PLIK_W_KOPII = 25 * 1024 * 1024        # pojedyncze zdjęcie (program zapisuje je w rozmiarze do 1600 px)
MAKS_BAZA_W_KOPII = 4 * 1024 ** 3
MAKS_ROZPAKOWANIE = 8 * 1024 ** 3
DNI_TYGODNIA_KOPII = ["poniedziałek", "wtorek", "środa", "czwartek", "piątek", "sobota", "niedziela"]
_watek = None


def konfiguracja_kopii(conn) -> dict:
    u = ustawienia(conn)
    czestotliwosc = u.get("kopia_czestotliwosc") if u.get("kopia_czestotliwosc") in CZESTOTLIWOSCI_KOPII else "Codziennie"
    return {
        "katalog": u.get("kopia_katalog") or str(katalog_kopii()),
        "czestotliwosc": czestotliwosc,
        "godzina": poprawna_godzina(u.get("kopia_godzina")) or "20:00",
        "dzien_tygodnia": min(6, max(0, int(liczba(u.get("kopia_dzien_tygodnia"), 6)))),
        "ile_zachowac": max(1, int(liczba(u.get("kopia_ile_zachowac"), 10))),
        "ostatnia": u.get("kopia_ostatnia", ""),
        "ostatnia_info": u.get("kopia_ostatnia_info", ""),
        "ostatni_blad": u.get("kopia_ostatni_blad", ""),
    }


def zapisz_konfiguracje_kopii(conn, katalog: str, czestotliwosc: str, godzina: str, dzien: str, ile: str) -> None:
    if czestotliwosc not in CZESTOTLIWOSCI_KOPII:
        raise ValueError("Wybierz częstotliwość z listy.")
    if not poprawna_godzina(godzina):
        raise ValueError("Podaj godzinę kopii w formacie GG:MM.")
    katalog = (katalog or "").strip()
    if katalog:
        sciezka = Path(katalog).expanduser()
        try:
            sciezka.mkdir(parents=True, exist_ok=True)
        except OSError as blad:
            raise ValueError(f"Nie można utworzyć katalogu kopii: {blad}") from None
    zapisz_ustawienie(conn, "kopia_katalog", katalog)
    zapisz_ustawienie(conn, "kopia_czestotliwosc", czestotliwosc)
    zapisz_ustawienie(conn, "kopia_godzina", poprawna_godzina(godzina))
    zapisz_ustawienie(conn, "kopia_dzien_tygodnia", str(min(6, max(0, int(liczba(dzien, 6))))))
    zapisz_ustawienie(conn, "kopia_ile_zachowac", str(max(1, min(365, int(liczba(ile, 10))))))


def wykonaj_kopie(katalog: str | None = None, ile_zachowac: int = 10, zrodlo: str = "Ręczna", *, pelna=False) -> Path:
    cel = Path(katalog).expanduser() if katalog else katalog_kopii()
    cel.mkdir(parents=True, exist_ok=True)
    plik_zip = cel / f"kopia_salon_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}.zip"
    if pelna:
        from ..instalacja import pelna_kopia
        return pelna_kopia(plik_zip)
    with tempfile.TemporaryDirectory() as tmp:
        tymczasowa = Path(tmp) / NAZWA_BAZY_W_KOPII
        with closing(sqlite3.connect(plik_bazy())) as zrodlowa, closing(sqlite3.connect(tymczasowa)) as docelowa:
            zrodlowa.backup(docelowa)
            _sprawdz_integralnosc(docelowa)
        with zipfile.ZipFile(plik_zip, "x", compression=zipfile.ZIP_DEFLATED) as archiwum:
            archiwum.write(tymczasowa, NAZWA_BAZY_W_KOPII)
            serwer = katalog_danych() / "serwer.json"
            if serwer.exists():
                archiwum.write(serwer, "serwer.json")
            for sciezka in katalog_zdjec().rglob("*"):
                if sciezka.is_file():
                    archiwum.write(sciezka, Path("zdjecia") / sciezka.relative_to(katalog_zdjec()))
    kopie = sorted(cel.glob("kopia_salon_*.zip"))
    for stara in kopie[: max(0, len(kopie) - max(1, ile_zachowac))]:
        stara.unlink(missing_ok=True)
    with polaczenie() as conn:
        zapisz_ustawienie(conn, "kopia_ostatnia", teraz_tekst()[:16])
        zapisz_ustawienie(conn, "kopia_ostatnia_info",
                          f"{zrodlo}: {plik_zip.name} ({plik_zip.stat().st_size / 1024 / 1024:.1f} MB)")
        zapisz_ustawienie(conn, "kopia_ostatni_blad", "")
    return plik_zip


def lista_kopii(katalog: str) -> list[dict]:
    try:
        sciezka = Path(katalog).expanduser()
        if not sciezka.exists():
            return []
        return [{"plik": k.name, "data": datetime.fromtimestamp(k.stat().st_mtime).strftime("%Y-%m-%d %H:%M"),
                 "mb": round(k.stat().st_size / 1024 / 1024, 2)}
                for k in sorted(sciezka.glob("kopia_salon_*.zip"), reverse=True)]
    except OSError:
        return []


def plik_kopii(katalog: str, nazwa: str) -> Path | None:
    if not nazwa or "/" in nazwa or "\\" in nazwa or not nazwa.startswith("kopia_salon_") or not nazwa.endswith(".zip"):
        return None
    sciezka = Path(katalog).expanduser() / nazwa
    return sciezka if sciezka.is_file() else None


class BladPoRozpoczeciuOdtwarzania(ValueError):
    """Nie wolno zakładać, że poprzednie dane są nadal aktywne."""


class OstrzezenieSprzatania(ValueError):
    """Dane sprawdzono i odtworzono, ale pozostały pliki tymczasowe."""


def _sprawdz_integralnosc(conn):
    if [r[0] for r in conn.execute("PRAGMA integrity_check")] != ["ok"]:
        raise ValueError("Kontrola integralności bazy nie powiodła się.")


def _sprawdz_rozmiary(archiwum: zipfile.ZipFile, tmp: str) -> None:
    """Rozmiary po rozpakowaniu i wolne miejsce sprawdzane przed zapisaniem czegokolwiek."""
    razem = 0
    for info in archiwum.infolist():
        if info.filename == NAZWA_BAZY_W_KOPII:
            if info.file_size > MAKS_BAZA_W_KOPII:
                raise ValueError("Baza w kopii jest za duża. Nie zastąpiono danych.")
        elif info.filename.startswith("zdjecia/") and info.file_size > MAKS_PLIK_W_KOPII:
            raise ValueError(f"Plik {info.filename} w kopii jest za duży. Nie zastąpiono danych.")
        razem += info.file_size
    if razem > MAKS_ROZPAKOWANIE:
        raise ValueError("Kopia po rozpakowaniu jest za duża. Nie zastąpiono danych.")
    baza = archiwum.getinfo(NAZWA_BAZY_W_KOPII).file_size
    zapas = 64 * 1024 * 1024
    try:
        wolne_tmp = shutil.disk_usage(tmp).free
        wolne_dane = shutil.disk_usage(katalog_danych()).free
    except OSError as blad:
        raise ValueError("Nie można sprawdzić wolnego miejsca na dysku. Nie zastąpiono danych.") from blad
    if wolne_tmp < baza + zapas or wolne_dane < razem + 2 * plik_bazy().stat().st_size + zapas:
        raise ValueError("Za mało wolnego miejsca na dysku, aby bezpiecznie przywrócić kopię. Nie zastąpiono danych.")


def przywroc_kopie(dane: bytes, kto: str, *, przed_zapisem=None) -> Path:
    try:
        katalog = tempfile.TemporaryDirectory()
    except OSError as blad:
        raise ValueError("Nie można utworzyć katalogu tymczasowego. Nie zastąpiono bazy.") from blad
    tmp = katalog.name
    zabezpieczenie = None
    gotowe = False
    try:
        plik = Path(tmp) / "kopia.zip"
        plik.write_bytes(dane)
        try:
            archiwum = zipfile.ZipFile(plik)
        except zipfile.BadZipFile:
            raise ValueError("To nie jest plik ZIP z kopią zapasową.") from None
        with archiwum:
            nazwy = archiwum.namelist()
            if NAZWA_BAZY_W_KOPII not in nazwy:
                raise ValueError("W pliku nie ma bazy salonu (salon4.db).")
            if nazwy.count(NAZWA_BAZY_W_KOPII) != 1:
                raise ValueError("Kopia ZIP jest uszkodzona lub zawiera kilka baz.")
            _sprawdz_rozmiary(archiwum, tmp)
            if archiwum.testzip() is not None:
                raise ValueError("Kopia ZIP jest uszkodzona lub zawiera kilka baz.")
            archiwum.extract(NAZWA_BAZY_W_KOPII, tmp)
            baza_kopii = Path(tmp) / NAZWA_BAZY_W_KOPII
            try:
                from ..__main__ import sprawdz_baze_przed_startem
                sprawdz_baze_przed_startem(True, baza_kopii)
            except sqlite3.DatabaseError:
                raise ValueError("Baza w kopii jest uszkodzona albo nie pochodzi z programu.") from None
            with polaczenie() as conn:
                k = konfiguracja_kopii(conn)
            zabezpieczenie = wykonaj_kopie(k["katalog"], k["ile_zachowac"] + 1, "Przed przywróceniem")
            with closing(sqlite3.connect(baza_kopii)) as zrodlo, closing(sqlite3.connect(plik_bazy())) as cel:
                if przed_zapisem:
                    przed_zapisem()
                zrodlo.backup(cel)
                _sprawdz_integralnosc(cel)
            korzen = katalog_zdjec().resolve()
            for nazwa in nazwy:
                if nazwa.startswith("zdjecia/") and not nazwa.endswith("/"):
                    docelowa = (korzen / nazwa[len("zdjecia/"):]).resolve()
                    if korzen in docelowa.parents:
                        docelowa.parent.mkdir(parents=True, exist_ok=True)
                        with archiwum.open(nazwa) as zrodlo_zdjecia, docelowa.open("wb") as cel_zdjecia:
                            shutil.copyfileobj(zrodlo_zdjecia, cel_zdjecia, 1024 * 1024)
        przygotuj_baze()
        with polaczenie() as conn:
            _sprawdz_integralnosc(conn)
            zapisz_historie(conn, kto, "kopia", None, "Przywrócono kopię zapasową", {"zabezpieczenie": zabezpieczenie.name})
        gotowe = True
        return zabezpieczenie
    except Exception as blad:
        if zabezpieczenie is not None:
            logging.getLogger(__name__).exception("Nie zakończono przywracania")
            raise BladPoRozpoczeciuOdtwarzania(
                f"Nie zakończono przywracania. Dane mogły się zmienić. Przerwij pracę i sprawdź bazę oraz zdjęcia. "
                f"Kopia poprzedniego stanu: {zabezpieczenie.name}.") from blad
        if isinstance(blad, ValueError):
            raise
        raise ValueError("Nie można przygotować kopii do odtworzenia. Nie zastąpiono bazy. "
                         "Sprawdź ZIP, miejsce na dysku i prawa zapisu.") from blad
    finally:
        try:
            katalog.cleanup()
        except OSError as blad:
            logging.getLogger(__name__).exception("Nie usunięto katalogu tymczasowego %s", tmp)
            if gotowe:
                raise OstrzezenieSprzatania(
                    f"Przywrócono dane i sprawdzono bazę. Nie udało się usunąć plików tymczasowych. "
                    f"Nie powtarzaj odtwarzania. Zabezpiecz pozostałe pliki. Kopia: {zabezpieczenie.name}.") from blad


def termin_ostatniej_zaplanowanej(k: dict, chwila: datetime | None = None) -> datetime | None:
    chwila = chwila or datetime.now()
    godz, minuta = (int(x) for x in k["godzina"].split(":"))
    termin = chwila.replace(hour=godz, minute=minuta, second=0, microsecond=0)
    if k["czestotliwosc"] == "Codziennie":
        return termin if termin <= chwila else termin - timedelta(days=1)
    if k["czestotliwosc"] == "Co tydzień":
        termin -= timedelta(days=(chwila.weekday() - k["dzien_tygodnia"]) % 7)
        return termin if termin <= chwila else termin - timedelta(days=7)
    return None


def czy_zalegla(k: dict, chwila: datetime | None = None) -> bool:
    termin = termin_ostatniej_zaplanowanej(k, chwila)
    if termin is None:
        return False
    try:
        return datetime.strptime(k["ostatnia"], "%Y-%m-%d %H:%M") < termin
    except (TypeError, ValueError):
        return True


def _petla(stop) -> None:
    while not stop.is_set():
        try:
            with polaczenie() as conn:
                k = konfiguracja_kopii(conn)
            if czy_zalegla(k):
                wykonaj_kopie(k["katalog"], k["ile_zachowac"], "Automatyczna")
        except Exception as blad:
            try:
                with polaczenie() as conn:
                    zapisz_ustawienie(conn, "kopia_ostatni_blad", f"{teraz_tekst()}: {blad}")
            except Exception:
                pass
        stop.wait(60)


def uruchom_harmonogram(stop=None) -> None:
    global _watek
    if _watek is None or not _watek.is_alive():
        _watek = threading.Thread(target=_petla, args=(stop or threading.Event(),), name="kopie_zapasowe", daemon=True)
        _watek.start()
