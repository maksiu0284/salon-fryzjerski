"""Uruchom z katalogu głównego repozytorium w Pythonie 3.15 x64 dla Windows (biblioteki z requirements-windows-x64.lock)."""
import subprocess
import sys
from pathlib import Path
from PIL import Image
sys.path.insert(0, str(Path.cwd()))
from salon import WERSJA

if sys.platform != "win32":
    raise SystemExit("Wymagany Windows x64")
Path("build").mkdir(exist_ok=True)
v = tuple(map(int, WERSJA.split("."))) + (0,)
meta = dict(CompanyName="Maksymilian Staszewski", ProductName="Salon Fryzjerski",
            FileDescription="Salon Fryzjerski", FileVersion=WERSJA, ProductVersion=WERSJA,
            OriginalFilename="Salon.exe", InternalName="Salon")
strings = ",".join(f"StringStruct({k!r},{s!r})" for k,s in meta.items())
Path("build/wersja.txt").write_text(f"""VSVersionInfo(ffi=FixedFileInfo(filevers={v},prodvers={v},mask=63,flags=0,OS=262148,fileType=1,subtype=0,date=(0,0)),
kids=[StringFileInfo([StringTable('041504B0',[{strings}])]),VarFileInfo([VarStruct('Translation',[1045,1200])])])""", encoding="utf8")
Image.open("salon/statyczne/ikony/ikona-512.png").save("build/salon.ico", sizes=[(n,n) for n in (16,32,48,64,128,256)])
subprocess.run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
    "--onedir", "--windowed", "--name", "Salon", "--icon", "build/salon.ico", "--version-file", "build/wersja.txt",
    "--add-data", "salon/statyczne:salon/statyczne", "--add-data", "salon/szablony:salon/szablony",
    "--collect-submodules", "uvicorn", "--collect-all", "segno", "--collect-all", "tzdata",
    "--hidden-import", "multipart", "--hidden-import", "python_multipart",
    "--hidden-import", "PIL._tkinter_finder", "uruchom_salon.py"], check=True)
subprocess.run([sys.argv[1] if len(sys.argv)>1 else "ISCC.exe", "/DMyVersion=" + WERSJA,
                "pakowanie/windows/salon.iss"], check=True)
