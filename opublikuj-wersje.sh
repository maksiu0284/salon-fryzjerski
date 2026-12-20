#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
repo=maksiu0284/salon-fryzjerski
v=${1:-}
[[ "$v" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || exit 1
[[ ${2:-} == --test || ${2:-} == --publikuj ]] || { echo "Wybierz --test lub --publikuj"; exit 1; }
export GH_PAGER=cat
gh auth status -h github.com
odcisk() {
  gh api --paginate "repos/$repo/releases?per_page=100" --jq '.[] | select(.draft == true) | [.tag_name,.id,.updated_at,([.assets[].id]|sort|join(","))] | @tsv' |
    awk -v tag="v$v" '$1==tag {print; n++} END{if(n!=1)exit 1}'
}
przed=$(odcisk) || { echo "Brak jednoznacznego szkicu. Nic nie publikuję."; exit 1; }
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
if [[ "$2" == --test ]]; then
  echo "Tylko kontrola. Nie opublikowano."
  echo "Po testach: bash opublikuj-wersje.sh $v --publikuj '$work'"
  exit 0
fi
[[ ${3:-} == /* && -f "$3/SUMY-SHA256.txt" ]] || { echo "Podaj pełną ścieżkę do testowanego zestawu jako trzeci parametr."; exit 1; }
cmp -s "$3/SUMY-SHA256.txt" SUMY-SHA256.txt || { echo "Inny zestaw niż testowany. Zatrzymano."; exit 1; }
(cd "$3" && sha256sum --check --strict SUMY-SHA256.txt)
echo "Wydanie v$v stanie się publiczne i najnowsze. Nie zmieniam poprzednich wydań."
read -r -p "Po testach Windows i Linux wpisz PUBLIKUJ-$v: " ok
[[ "$ok" == "PUBLIKUJ-$v" ]] || exit 1
teraz=$(odcisk)
[[ "$przed" == "$teraz" ]] || { echo "Szkic uległ zmianie. Ponów kontrolę."; exit 1; }
rid=$(awk '{print $2}' <<< "$teraz")
[[ "$rid" =~ ^[0-9]+$ ]] || exit 1
gh api --method PATCH "repos/$repo/releases/$rid" -F draft=false -f make_latest=true --jq .html_url
gh release view "v$v" -R "$repo" --json url,isDraft
