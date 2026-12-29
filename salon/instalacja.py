"""Operacje lokalne. Nigdy nie przywracaj ZIP na istniejący salon."""
from contextlib import closing, contextmanager
from pathlib import Path
import ntpath
import os
import re
import shutil
import socket
import sqlite3
import tempfile
import zipfile

from .konfiguracja import katalog_danych, plik_bazy
from . import serwer


def numer(s):
    if not re.fullmatch(r"\d+\.\d+\.\d+", s):
        raise ValueError("Nieznany numer wersji: " + s)
    return tuple(map(int, s.split(".")))


def zastrzezona(nazwa: str) -> bool:
    """Nazwa zastrzeżona w Windows (CON, NUL, COM1…), sprawdzana na każdym systemie."""
    if hasattr(ntpath, "isreserved"):
        return ntpath.isreserved(nazwa)
    from pathlib import PureWindowsPath
    return PureWindowsPath(nazwa).is_reserved()


def pusty(folder):
    if folder.exists() and any(p.name != ".salon.lock" for p in folder.iterdir()):
        raise ValueError("Wybierz pusty folder. Nie usunięto żadnych danych.")


@contextmanager
def blokada(port=None):
    folder = katalog_danych()
    if plik_bazy().is_symlink():
        raise ValueError("Wskaż rzeczywisty katalog bazy, nie dowiązanie pliku.")
    with (folder / ".salon.lock").open("a+b") as lock:
        try:
            if os.name == "nt":
                import msvcrt
                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise RuntimeError("Salon już działa. Zatrzymaj poprzednią wersję.") from exc
        konfiguracja = serwer.wczytaj_konfiguracje()
        for p in {port or konfiguracja["port"], konfiguracja["port"]}:
            with socket.socket() as test:
                if os.name != "nt":
                    test.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                else:
                    test.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
                try:
                    test.bind(("0.0.0.0", p))
                except OSError as exc:
                    raise RuntimeError(f"Port {p} niedostępny. Zatrzymaj starszy serwer salonu.") from exc
        yield


def miejsce(folder, rozmiar):
    if shutil.disk_usage(folder).free < rozmiar + 32 * 1024**2:
        raise OSError("Za mało miejsca na bezpieczną kopię lub odtworzenie.")


def pelna_kopia(cel):
    root = katalog_danych()
    cel.parent.chmod(0o700)
    pliki = []
    def blad(e):
        raise e
    for folder, dirs, files in os.walk(root, onerror=blad):
        d = Path(folder)
        if d == root and "kopie" in dirs:
            dirs.remove("kopie")
        for nazwa in dirs + files:
            p = d / nazwa
            if p.is_symlink():
                raise ValueError(f"Sprawdź dowiązanie w danych: {p}")
        for nazwa in files:
            p = d / nazwa
            if d == root and nazwa in {"salon4.db", "salon4.db-wal", "salon4.db-shm", "salon4.db-journal", ".salon.lock"}:
                continue
            if nazwa.startswith("kopia_salon_") and nazwa.endswith(".zip"):
                continue
            pliki.append(p)
    miejsce(cel.parent, 3 * plik_bazy().stat().st_size + sum(p.stat().st_size for p in pliki))
    with tempfile.TemporaryDirectory(dir=cel.parent) as tmp:
        baza = Path(tmp) / "salon4.db"
        with closing(sqlite3.connect(plik_bazy().resolve().as_uri()+"?mode=ro", uri=True)) as a, closing(sqlite3.connect(baza)) as b:
            a.backup(b)
            if b.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                raise ValueError("Niepoprawna kopia SQLite.")
        zip_tmp = Path(tmp) / "kopia.zip"
        with zipfile.ZipFile(zip_tmp, "x", zipfile.ZIP_DEFLATED) as z:
            z.write(baza, baza.name)
            for p in pliki:
                z.write(p, p.relative_to(root))
        with zipfile.ZipFile(zip_tmp) as z:
            if z.testzip() is not None:
                raise ValueError("Błąd weryfikacji kopii.")
        zip_tmp.chmod(0o600)
        zip_tmp.rename(cel)
    return cel


def odtworz(plik, folder, sprawdz):
    """Odtworzenie wyłącznie do pustego katalogu, po walidacji w katalogu sąsiednim."""
    pusty(folder)
    folder.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder.parent) as tmp, zipfile.ZipFile(plik) as z:
        if z.namelist().count("salon4.db") != 1:
            raise ValueError("Oczekiwano jednej bazy salon4.db.")
        miejsce(folder.parent, sum(i.file_size for i in z.infolist()))
        staging = Path(tmp) / "salon"
        staging.mkdir(mode=0o700)
        for info in z.infolist():
            name = info.filename.rstrip("/")
            parts = name.split("/")
            if any(p in {"", ".", ".."} or "\\" in p or ":" in p or p.rstrip(". ") != p
                   or zastrzezona(p) for p in parts):
                raise ValueError("Nieprawidłowa ścieżka w kopii.")
            if info.is_dir() or name == "klucz_sesji.bin":
                continue
            if name not in {"salon4.db", "serwer.json", "bledy.log"} and parts[0] not in {"zdjecia", "certyfikaty", "import_faktur", "pozostale_z_kopii"}:
                parts.insert(0, "pozostale_z_kopii")
            out = staging.joinpath(*parts)
            out.parent.mkdir(parents=True, exist_ok=True)
            with z.open(info) as src, out.open("xb") as dst:
                shutil.copyfileobj(src, dst)
            out.chmod(0o600)
        sprawdz(True, staging / "salon4.db")
        pusty(folder)
        if folder.exists():
            folder.rmdir()
        staging.rename(folder)
