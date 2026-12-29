#!/usr/bin/env bash
# Odświeża przypięte wersje bibliotek z sumami SHA-256 dla Linuksa i Windows.
# Tylko wersje opublikowane co najmniej 7 dni przed datą odcięcia (domyślnie dziś minus 7 dni).
# Poprawkę bezpieczeństwa można wziąć od razu, podając późniejszą datę odcięcia.
# Użycie: bash pakowanie/odswiez-wymagania.sh [RRRR-MM-DD]   (wymaga programu uv i dostępu do pypi.org)
set -euo pipefail
cd "$(dirname "$0")/.."
DO=${1:-$(date -u -d '7 days ago' +%F)}
PYV=${PYTHON_WERSJA:-3.15}
C="--exclude-newer ${DO}T00:00:00Z --generate-hashes --python-version $PYV --no-header"
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
printf -- '-r %s\npyinstaller\n' "$PWD/wymagania.txt" > "$TMP/windows.in"
{ echo "# Linux x86_64, Python $PYV: biblioteki AppImage i DEB z sumami (pip sprawdza je przy instalacji)."
  echo "# Źródło: wymagania.txt. Odcięcie: $DO. Odświeżenie: bash pakowanie/odswiez-wymagania.sh"
  uv pip compile $C --python-platform x86_64-manylinux_2_28 wymagania.txt; } > pakowanie/linux/requirements-linux-x86_64.lock
{ echo "# Windows x64, Python $PYV: biblioteki programu i PyInstaller z sumami, bez paczek abi3t."
  echo "# Źródło: wymagania.txt + pyinstaller. Odcięcie: $DO. Odświeżenie: bash pakowanie/odswiez-wymagania.sh"
  uv pip compile $C --python-platform x86_64-pc-windows-msvc "$TMP/windows.in"; } > pakowanie/windows/requirements-windows-x64.lock
python3 pakowanie/bez_abi3t.py pakowanie/windows/requirements-windows-x64.lock
echo "Gotowe (odcięcie $DO). Uruchom testy i pip-audit przed wydaniem."
