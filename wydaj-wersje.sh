#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
src="$PWD"
repo=maksiu0284/salon-fryzjerski
v=$(python3 -c 'from salon import WERSJA; print(WERSJA)')
[[ ${1:-} == "$v" ]] || { echo "Użyj: bash wydaj-wersje.sh $v"; exit 1; }
python3 pakowanie/zrodla.py --sprawdz
work=$(mktemp -d "$HOME/salon-publikacja-$v-XXXXXXXX")
echo "Oddzielny katalog roboczy: $work"
python3 -m venv "$work/venv"
"$work/venv/bin/python" -m pip install -q -r wymagania.txt pytest httpx
"$work/venv/bin/python" -m pytest -q
python3 pakowanie/zrodla.py --sprawdz
if [[ ${2:-} == --test ]]; then echo "Test lokalny bez GitHub zakończony."; exit 0; fi
gh auth status -h github.com
gh repo clone "$repo" "$work/repo" -- --branch main --single-branch
cd "$work/repo"
git fetch --tags origin
if git show-ref --verify --quiet "refs/tags/v$v"; then echo "Tag v$v już istnieje. Nic nie wysłano."; exit 1; fi
test -f "$src/pakowanie/budowanie.sh"
grep -q 'workflow_dispatch:' "$src/.github/workflows/wydanie.yml" || { echo "Brak poprawki publikacji."; exit 1; }
git var GIT_AUTHOR_IDENT
git var GIT_COMMITTER_IDENT
# Zmieniamy wyłącznie świeży klon; poprzednie wydanie pozostaje w historii.
git rm -qr --ignore-unmatch -- salon testy narzedzia_dev instrukcje
cut -c67- "$src/PLIKI.sha256" | rsync -a --files-from=- "$src/" ./
sha256sum -c --quiet "$src/PLIKI.sha256"
git add -A
git --no-pager diff --cached --stat
git status --short
echo "Sprawdź szczegóły w drugim terminalu: git -C '$work/repo' diff --cached"
echo "UWAGA: kod, instrukcje i tag będą publiczne od razu. Tylko wydanie z instalatorami pozostanie szkicem."
read -r -p "Aby wysłać main i tag wpisz WYSLIJ-$v: " ok
[[ "$ok" == "WYSLIJ-$v" ]] || exit 1
git commit -m "Salon Fryzjerski $v: wydanie" -m "Co-authored-by: Perplexity <noreply@perplexity.ai>"
git tag -a "v$v" -m "Salon Fryzjerski $v"
git push --atomic origin HEAD:refs/heads/main "refs/tags/v$v"
echo "Wysłano kod i tag. Nie powtarzaj wysyłki."
bash "$src/pakowanie/budowanie.sh" push "v$v" "$(git rev-parse HEAD)"
echo "Po udanych testach i sprawdzeniu szkicu przejdź do: $src"
