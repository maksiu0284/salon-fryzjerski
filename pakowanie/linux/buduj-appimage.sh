#!/usr/bin/env bash
# Budowanie bez modyfikowania kodu biznesowego; użyj relokowalnego Pythona (domyślnie 3.15) x86_64.
set -euo pipefail
tryb="${1:-oba}"
case "$tryb" in oba|appimage|deb) ;; *) echo "Użyj oba, appimage lub deb"; exit 2;; esac
braki=()
for cmd in python3 dirname uname file curl sha256sum dd rsync mkdir chmod rm cp ln sed cmp mktemp desktop-file-validate dpkg-deb; do
    command -v "$cmd" >/dev/null || braki+=("$cmd")
done
if (( ${#braki[@]} )); then
    echo "Brak narzędzi: ${braki[*]}. Ubuntu: sudo apt install python3 file curl coreutils rsync sed desktop-file-utils dpkg" >&2
    exit 1
fi
SOURCE="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
WORK="${SALON_BUILD_DIR:-/tmp/salon-appimage-build}"
V=$(cd "$SOURCE"; python3 -c 'from salon import WERSJA; print(WERSJA)')
OUT="${SALON_BUILD_OUT:-$SOURCE/../wydanie-$V}"
: "${PYTHON_PORTABLE:?Podaj katalog relokowalnego Pythona jako PYTHON_PORTABLE}"
PYV="${PYTHON_WERSJA:-3.15}"
PYN="${PYV/./}"
PY="$PYTHON_PORTABLE/bin/python$PYV"
REQ="$SOURCE/pakowanie/linux/requirements-linux-x86_64.lock"
test "$(uname -m)" = x86_64
desktop-file-validate "$SOURCE/pakowanie/linux/salon.desktop"
"$PY" -m pip --version
"$PY" -c "import sys; assert sys.version_info[:2] == tuple(map(int, '$PYV'.split('.')))"
mkdir -p "$WORK/tools" "$WORK/wheels" "$OUT"
APPDIR="$WORK/Salon.AppDir"
if [[ "$tryb" != deb ]]; then
TOOL="$WORK/tools/appimagetool.AppImage"
if [ ! -f "$TOOL" ]; then
    curl --fail --location --retry 2 \
      https://github.com/AppImage/appimagetool/releases/download/1.9.0/appimagetool-x86_64.AppImage \
      --output "$TOOL"
fi
printf '%s  %s\n' 46fdd785094c7f6e545b61afcfb0f3d98d8eab243f644b4b17698c01d06083d1 "$TOOL" | sha256sum -c -
chmod +x "$TOOL"
if [ ! -x "$WORK/tools/squashfs-root/AppRun" ]; then
    (cd "$WORK/tools"; ./appimagetool.AppImage --appimage-extract > tool-extract.log)
fi
# Ten sam runtime co w zweryfikowanym appimagetool, bez pobierania zmiennego „continuous”.
OFFSET="$("$TOOL" --appimage-offset)"
dd if="$TOOL" of="$WORK/tools/runtime-x86_64" bs=1 count="$OFFSET" status=none
if ! compgen -G "$WORK/wheels/*.whl" >/dev/null; then
    "$PY" -m pip download --dest "$WORK/wheels" --only-binary=:all: \
      --platform manylinux_2_28_x86_64 --platform manylinux2014_x86_64 \
      --python-version "$PYN" --implementation cp --abi "cp$PYN" --abi abi3 --abi none -r "$REQ"
fi
# Usuwa tylko katalog roboczy tego skryptu, nigdy SALON_DANE ani katalog salonu.
test "$APPDIR" != / && test "$APPDIR" != "$HOME"
rm -rf "$APPDIR"
mkdir -p "$APPDIR/usr/python" "$APPDIR/usr/app" "$APPDIR/usr/share/doc/salon"
rsync -a "$PYTHON_PORTABLE/" "$APPDIR/usr/python/" \
  --exclude=__pycache__ --exclude=site-packages --exclude=include --exclude='*.a'
SITE="$APPDIR/usr/python/lib/python$PYV/site-packages"
mkdir -p "$SITE"
"$PY" -m pip install --no-index --find-links "$WORK/wheels" --only-binary=:all: \
  --no-compile --target "$SITE" -r "$REQ"
rsync -a "$SOURCE/salon/" "$APPDIR/usr/app/salon/" --exclude=__pycache__ --exclude='*.pyc'
cp "$SOURCE/uruchom_salon.py" "$APPDIR/usr/app/"
sed "s/@PYTHON@/python$PYV/" "$SOURCE/pakowanie/linux/AppRun" > "$APPDIR/AppRun"
chmod +x "$APPDIR/AppRun"
cp "$SOURCE/pakowanie/linux/salon.desktop" "$APPDIR/salon.desktop"
cp "$SOURCE/salon/statyczne/ikony/ikona-512.png" "$APPDIR/salon.png"
ln -s salon.png "$APPDIR/.DirIcon"
for doc in LICENSE.txt README.md instrukcje/Instalacja.md WYCOFANE-4.0.1.md; do
    cp "$SOURCE/$doc" "$APPDIR/usr/share/doc/salon/"
done
# Licencje i metadata zależności pozostają w site-packages, licencja Pythona w standardowej bibliotece.
PYTHONHOME="$APPDIR/usr/python" "$APPDIR/usr/python/bin/python$PYV" -s -B -c \
 'import importlib.metadata as m; print("\n".join(sorted(d.metadata["Name"]+"=="+d.version for d in m.distributions())))' \
 > "$APPDIR/usr/share/doc/salon/ZALEZNOSCI.txt"
(cd "$WORK/wheels"; sha256sum *.whl) > "$APPDIR/usr/share/doc/salon/WHEELS-SHA256.txt"
"$APPDIR/AppRun" --help
ARCH=x86_64 "$WORK/tools/squashfs-root/AppRun" \
  --runtime-file "$WORK/tools/runtime-x86_64" --comp zstd \
  --mksquashfs-opt -processors --mksquashfs-opt 2 \
  "$APPDIR" "$OUT/SalonFryzjerski-$V-x86_64.AppImage"
chmod +x "$OUT/SalonFryzjerski-$V-x86_64.AppImage"
sha256sum "$OUT/SalonFryzjerski-$V-x86_64.AppImage"
fi
if [[ "$tryb" == appimage ]]; then exit 0; fi
test -x "$APPDIR/AppRun"
cmp "$SOURCE/salon/__init__.py" "$APPDIR/usr/app/salon/__init__.py" || { echo "Najpierw zbuduj AppImage tej wersji"; exit 1; }
DEB=$(mktemp -d "$WORK/deb.XXXXXX")
mkdir -p "$DEB"/{DEBIAN,opt,usr/bin,usr/share/applications,usr/share/pixmaps}
cp -a "$APPDIR" "$DEB/opt/salon-fryzjerski"
ln -s /opt/salon-fryzjerski/AppRun "$DEB/usr/bin/salon-fryzjerski"
cp "$APPDIR/salon.png" "$DEB/usr/share/pixmaps/salon.png"
sed 's/^Exec=.*/Exec=salon-fryzjerski/' "$APPDIR/salon.desktop" > "$DEB/usr/share/applications/salon-fryzjerski.desktop"
sed "s/@VERSION@/$V/" "$SOURCE/pakowanie/linux/control" > "$DEB/DEBIAN/control"
chmod 755 "$DEB" "$DEB/DEBIAN"
dpkg-deb -Zxz -z4 --threads-max=2 --root-owner-group --build "$DEB" "$OUT/SalonFryzjerski-$V-Linux-amd64.deb"
