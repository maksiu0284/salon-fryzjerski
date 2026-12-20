#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
repo=maksiu0284/salon-fryzjerski
v=$(python3 -c 'from salon import WERSJA; print(WERSJA)')
[[ ${1:-} == "$v" ]] || { echo "Oczekiwano wersji $v"; exit 1; }
gh auth status -h github.com
[[ $(gh release view "v$v" -R "$repo" --json isDraft --jq .isDraft) == true ]] || { echo "Brak gotowego szkicu."; exit 1; }
work=$(mktemp -d "$HOME/salon-odbior-$v-XXXXXXXX")
gh release download "v$v" -R "$repo" --dir "$work"
cd "$work"
name="SalonFryzjerski-$v"
python3 - "$name" <<'PY'
from pathlib import Path
import sys,hashlib
files = [sys.argv[1]+s for s in ("-Windows-x64-Setup.exe","-Linux-amd64.deb","-x86_64.AppImage")]
if set(p.name for p in Path(".").iterdir()) != set(files+["SUMY-SHA256.txt"]):
    raise SystemExit("Nieprawidłowy zestaw plików")
for name in files:
    p=Path(name)
    if not p.is_file() or p.stat().st_size<1000000: raise SystemExit("Brak instalatora: "+name)
expected = {hashlib.sha256(Path(f).read_bytes()).hexdigest()+"  "+f for f in files}
if set(Path("SUMY-SHA256.txt").read_text().splitlines()) != expected: raise SystemExit("Niezgodne sumy SHA256")
print("Wszystkie trzy sumy SHA256 poprawne")
PY
gh release view "v$v" -R "$repo"
echo "Pobrane do testów: $work"
echo "Po publikacji v4.0.1 pozostanie w historii z oznaczeniem archiwalnym."
read -r -p "Po testach Windows i Linux wpisz PUBLIKUJ-$v: " ok
[[ "$ok" == "PUBLIKUJ-$v" ]] || exit 1
gh release edit "v$v" -R "$repo" --draft=false --latest
gh release view "v$v" -R "$repo" --json url,isDraft
gh release edit v4.0.1 -R "$repo" --title "Salon Fryzjerski 4.0.1 (archiwalna, błędy rozliczeń, nie instalować)"
