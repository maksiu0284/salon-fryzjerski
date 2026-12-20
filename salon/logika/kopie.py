import sqlite3
import tempfile
import threading
import time
import zipfile
from datetime import datetime, timedelta
from pathlib import Path

from ..baza import polaczenie, przygotuj_baze, ustawienia, zapisz_historie, zapisz_ustawienie
from ..konfiguracja import CZESTOTLIWOSCI_KOPII, katalog_danych, katalog_kopii, katalog_zdjec, plik_bazy
from ..narzedzia import liczba, poprawna_godzina, teraz_tekst

NAZWA_BAZY_W_KOPII = "salon4.db"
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
    plik_zip = cel / f"kopia_salon_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip"
    if pelna:
        from ..instalacja import pelna_kopia
        return pelna_kopia(plik_zip)
    with tempfile.TemporaryDirectory() as tmp:
        tymczasowa = Path(tmp) / NAZWA_BAZY_W_KOPII
        zrodlowa, docelowa = sqlite3.connect(plik_bazy()), sqlite3.connect(tymczasowa)
        with docelowa:
            zrodlowa.backup(docelowa)
        docelowa.close()
        zrodlowa.close()
        with zipfile.ZipFile(plik_zip, "w", compression=zipfile.ZIP_DEFLATED) as archiwum:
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


def przywroc_kopie(dane: bytes, kto: str) -> Path:
    with tempfile.TemporaryDirectory() as tmp:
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
            archiwum.extract(NAZWA_BAZY_W_KOPII, tmp)
            baza_kopii = Path(tmp) / NAZWA_BAZY_W_KOPII
            try:
                with sqlite3.connect(baza_kopii) as test:
                    test.execute("SELECT COUNT(*) FROM pracownicy").fetchone()
                    if test.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                        raise ValueError("Baza w kopii jest uszkodzona.")
            except sqlite3.DatabaseError:
                raise ValueError("Baza w kopii jest uszkodzona albo nie pochodzi z programu.") from None
            with polaczenie() as conn:
                k = konfiguracja_kopii(conn)
            zabezpieczenie = wykonaj_kopie(k["katalog"], k["ile_zachowac"] + 1, "Przed przywróceniem")
            zrodlo, cel = sqlite3.connect(baza_kopii), sqlite3.connect(plik_bazy())
            with cel:
                zrodlo.backup(cel)
            zrodlo.close()
            cel.close()
            korzen = katalog_zdjec().resolve()
            for nazwa in nazwy:
                if nazwa.startswith("zdjecia/") and not nazwa.endswith("/"):
                    docelowa = (korzen / nazwa[len("zdjecia/"):]).resolve()
                    if korzen in docelowa.parents:
                        docelowa.parent.mkdir(parents=True, exist_ok=True)
                        docelowa.write_bytes(archiwum.read(nazwa))
    przygotuj_baze()
    with polaczenie() as conn:
        zapisz_historie(conn, kto, "kopia", None, "Przywrócono kopię zapasową", {"zabezpieczenie": zabezpieczenie.name})
    return zabezpieczenie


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
