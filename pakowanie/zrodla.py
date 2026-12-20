"""Eksport tylko z dozwolonych ścieżek. Nie pakuje lokalnego środowiska ani danych."""
import hashlib
from pathlib import Path
import re
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from salon import WERSJA

DIRS = {"salon", "testy", "pakowanie", ".github", "instrukcje", "narzedzia_dev"}
FILES = {".gitignore", "uruchom_salon.py", "wymagania.txt", "pytest.ini", "LICENSE.txt",
         "README.md", "WYDANIE.md", "WYNIKI-4.1.4.md", "PUBLIKACJA.md", "wydaj-wersje.sh", "opublikuj-wersje.sh",
         "AKTUALIZACJA-4.1.0.md", "AKTUALIZACJA-4.1.1.md", "WYCOFANE-4.0.1.md"}
EXT = {".py",".js",".css",".html",".png",".md",".ttf",".webmanifest",".desktop",".lock",".sh",".yml",".iss"}
BAD = {"kopie","zdjecia","certyfikaty","import_faktur","salon4.db","serwer.json","klucz_sesji.bin"}
def lista():
    for p in sorted(ROOT.rglob("*")):
        r = p.relative_to(ROOT)
        if r.parts[0] not in DIRS | FILES or "__pycache__" in r.parts:
            continue
        if p.is_symlink() or BAD.intersection(r.parts) or p.name.startswith(".env"):
            raise ValueError(f"Niedozwolona ścieżka: {r}")
        if not p.is_file():
            continue
        if r.parts[0] == "instrukcje" and (r.parts[1] in {"fonty","ekrany"} or p.name == "STATUS-INSTRUKCJI.md" or p.suffix == ".py"):
            continue
        if str(r) not in FILES and p.suffix not in EXT and p.name not in {"AppRun","control"}:
            raise ValueError(f"Plik spoza listy: {r}")
        if p.suffix == ".png" and r.parent.as_posix() not in {"instrukcje/zrzuty","salon/statyczne/ikony"}:
            raise ValueError(f"Obraz spoza instrukcji: {r}")
        b = p.read_bytes()
        if b.startswith((b"SQLite format", b"version https://git-lfs", b"PK\x03\x04")) or re.search(rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|gh[pousr]_[A-Za-z0-9]{32,}", b):
            raise ValueError(f"Nie wysyłaj: {r}")
        yield r.as_posix(), hashlib.sha256(b).hexdigest()


def main():
    items = dict(lista())
    if FILES.difference(items):
        raise SystemExit(f"Brakuje: {FILES.difference(items)}")
    manifest = "".join(f"{h}  {p}\n" for p,h in items.items())
    if "--sprawdz" in sys.argv:
        if (ROOT/"PLIKI.sha256").read_text(encoding="utf8") != manifest:
            raise SystemExit("Niezgodna lista lub zawartość źródeł. Rozpakuj oryginalną paczkę do pustego folderu.")
        print("Pliki zweryfikowane:", len(items))
        return
    name = f"salon-fryzjerski-{WERSJA}"
    dest = ROOT.parent / f"wydanie-{WERSJA}" / f"{name}-zrodla.zip"
    dest.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(dest,"w",zipfile.ZIP_DEFLATED) as z:
        for f in items:
            z.write(ROOT/f, name+"/"+f)
        z.writestr(name+"/PLIKI.sha256", manifest)
    with zipfile.ZipFile(dest) as z:
        assert z.testzip() is None
    print(dest, len(items))

if __name__ == "__main__":
    main()
