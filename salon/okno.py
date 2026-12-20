"""Okno komputera recepcji. Nie udostępnia operacji instalacyjnych przez sieć."""
import base64
import io
import os
from pathlib import Path
import queue
import sqlite3
import subprocess
import sys
import threading
import logging
from logging.handlers import RotatingFileHandler
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import webbrowser
from contextlib import closing
import segno
from . import WERSJA, instalacja
from .konfiguracja import KATALOG_STATYCZNY

PREF = Path.home() / ".salon-fryzjerski-4"
AUTO = Path.home() / ".config/autostart/salon-fryzjerski.desktop"
RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"


def autostart(wlacz=None):
    if os.name == "nt":
        import winreg
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, RUN, 0, winreg.KEY_READ | winreg.KEY_SET_VALUE) as key:
            if wlacz is True:
                winreg.SetValueEx(key, "SalonFryzjerski", 0, winreg.REG_SZ, f'"{sys.executable}"')
            elif wlacz is False:
                try:
                    winreg.DeleteValue(key, "SalonFryzjerski")
                except FileNotFoundError:
                    pass
            try:
                return bool(winreg.QueryValueEx(key, "SalonFryzjerski")[0])
            except FileNotFoundError:
                return False
    if wlacz is False:
        AUTO.unlink(missing_ok=True)
    elif wlacz is True:
        AUTO.parent.mkdir(parents=True, exist_ok=True)
        AUTO.write_text(desktop(), encoding="utf8")
    return AUTO.exists()


def desktop():
    exe = os.getenv("APPIMAGE") or "/usr/bin/salon-fryzjerski"
    if any(c in exe for c in '\r\n"$' + chr(96) + '\\%'):
        raise ValueError("Przenieś AppImage do folderu bez znaków specjalnych.")
    return f'[Desktop Entry]\nType=Application\nName=Salon Fryzjerski\nExec="{exe}"\nIcon=salon\nTerminal=false\n'


def identyfikator(folder):
    if getattr(sys, "frozen", False):
        plik = Path(sys.executable).with_name("instalacja.txt")
    else:
        plik = Path(os.getenv("APPIMAGE") or __file__).resolve()
    st = plik.stat()
    znak = plik.read_text() if plik.name == "instalacja.txt" else ""
    return f"{WERSJA}|{plik}|{znak}|{st.st_ino}|{st.st_ctime_ns}|{folder}|{(folder/'salon4.db').stat().st_ino}"


def panel(args, start, sprawdz):
    znacznik = PREF.with_suffix(".potwierdzenie")
    log = PREF.with_suffix(".log")
    dziennik = logging.getLogger("salon.start")
    dziennik.setLevel(logging.INFO)
    try:
        handler = RotatingFileHandler(log, maxBytes=250000, backupCount=2, encoding="utf8")
        handler.setFormatter(logging.Formatter("%(asctime)s %(message)s"))
        dziennik.addHandler(handler)
    except OSError:
        pass
    dziennik.info("Uruchamianie %s / %s", WERSJA, sys.platform)
    args.okno = True
    args.stop, args.kolejka = threading.Event(), queue.Queue()
    root = tk.Tk()
    root.title("Salon Fryzjerski " + WERSJA)
    root.resizable(True, True)
    icon = tk.PhotoImage(file=str(KATALOG_STATYCZNY / "ikony/ikona-192.png"))
    root.iconphoto(True, icon)
    style = ttk.Style()
    style.theme_use("clam")
    from tkinter.font import families
    font = next((f for f in ("Segoe UI","Ubuntu","Noto Sans","DejaVu Sans") if f in families()), "TkDefaultFont")
    style.configure(".", font=(font, 10), background="#f3f7f6", foreground="#183b37")
    style.configure("TButton", padding=5, background="white", bordercolor="#cdded9", relief="flat")
    style.configure("TProgressbar", background="#267369")
    style.configure("Akcent.TButton", background="#185952", foreground="white")
    style.map("Akcent.TButton", background=[("active", "#267369")])
    box = ttk.Frame(root, padding=24, width=500)
    box.pack(fill="both", expand=True)
    def naglowek(tekst):
        for w in box.winfo_children():
            w.destroy()
        ttk.Label(box, text="SALON FRYZJERSKI    /    " + WERSJA, foreground="#185952").pack(anchor="w")
        ttk.Label(box, text=tekst, font=(font, 18, "bold")).pack(anchor="w", pady=(8,14))
    def opis(tekst):
        ttk.Label(box, text=tekst, wraplength=430, justify="left", width=51).pack(anchor="w", pady=(0,10))
    def btn(tekst, fn, glowny=False):
        ttk.Button(box, text=tekst, command=fn, style="Akcent.TButton" if glowny else "TButton").pack(fill="x", pady=3)
    def blad(e):
        dziennik.error("%s", e)
        messagebox.showerror("Zatrzymano uruchamianie", str(e), parent=root)
    root.report_callback_exception = lambda typ, e, tb: blad(e)
    pamiec = PREF.read_text(encoding="utf8").strip() if PREF.is_file() else ""
    folder = Path(os.environ.get("SALON_DANE") or pamiec or Path.home() / "SalonFryzjerski").expanduser().resolve()
    auto = tk.BooleanVar(value=autostart())
    def opcje():
        def ustaw():
            try:
                autostart(auto.get())
            except Exception:
                auto.set(not auto.get())
                raise
        if getattr(sys, "frozen", False) or os.getenv("APPIMAGE") or Path("/usr/bin/salon-fryzjerski").exists():
            ttk.Checkbutton(box, text="Start po zalogowaniu do systemu", variable=auto, command=ustaw).pack(anchor="w", pady=6)
        if os.name != "nt" and (os.getenv("APPIMAGE") or Path("/usr/bin/salon-fryzjerski").exists()):
            btn("Utwórz skrót na pulpicie", pulpit)
    def pulpit():
        path = Path(subprocess.check_output(["xdg-user-dir","DESKTOP"], text=True).strip()) / "SalonFryzjerski.desktop"
        path.write_text(desktop(), encoding="utf8")
        path.chmod(0o755)
        messagebox.showinfo("Skrót", f"{path}\nW razie potrzeby wybierz „Zezwól na uruchamianie”.")
    def wybierz():
        nonlocal folder
        p = filedialog.askdirectory(title="Katalog danych salonu")
        if p:
            folder = Path(p).resolve()
            menu(False)
    def menu(codziennie=False):
        naglowek("Uruchamianie salonu")
        opis(str(folder))
        db = folder / "salon4.db"
        if db.exists():
            try:
                sprawdz(True, db)
                with closing(sqlite3.connect(db.as_uri()+"?mode=ro", uri=True)) as c:
                    u = dict(c.execute("SELECT klucz,wartosc FROM ustawienia WHERE klucz IN ('nazwa_salonu','wersja_programu')"))
                    v = u.get("wersja_programu", "4.x")
                    n, d = c.execute("SELECT count(*),max(data) FROM wizyty").fetchone()
                    k = c.execute("SELECT count(*) FROM klienci").fetchone()[0]
                if codziennie and v == WERSJA and znacznik.exists() and znacznik.read_text(encoding="utf8") == identyfikator(folder):
                    wykonaj("start")
                    return
                opis(f"Znaleziono bazę: {u.get('nazwa_salonu','Salon')}   •   {v}\nKlienci: {k}     Wizyty: {n}     Ostatnia: {d or 'brak'}")
                btn("Uruchom salon" if v == WERSJA else "Aktualizuj z kopią zapasową", lambda: wykonaj("start"), True)
                if not args.aktualizuj:
                    btn("Nowy salon w innym pustym folderze", wybierz)
            except Exception as e:
                dziennik.exception("Kontrola bazy")
                opis(f"Nie można otworzyć danych: {e}")
        else:
            opis("Nie znaleziono bazy. Jeśli masz już salon, wskaż folder zawierający salon4.db.")
            if not args.aktualizuj:
                btn("Nowy salon", lambda: wykonaj("nowy"), True)
                btn("Przywróć salon z kopii ZIP", lambda: wykonaj("kopia"))
        btn("Wskaż inny folder danych", wybierz)
        opcje()
        btn("Anuluj", root.destroy)
    def wykonaj(tryb):
        plik = None
        if tryb != "start":
            instalacja.pusty(folder)
            if tryb == "kopia":
                plik = filedialog.askopenfilename(filetypes=[("Kopia salonu","*.zip")])
                if not plik:
                    return
            if not messagebox.askyesno("Potwierdź katalog", ("Utworzyć nowy salon" if not plik else "Odtworzyć z zaufanej kopii") + f" w:\n{folder}?"):
                return
        os.environ["SALON_DANE"] = str(folder)
        args.nowy = tryb == "nowy"
        args.aktualizuj = not args.nowy
        naglowek("Przygotowanie danych")
        opis("Trwa kontrola danych i uruchamianie serwera. Nie wyłączaj komputera.")
        pasek = ttk.Progressbar(box, mode="indeterminate")
        pasek.pack(fill="x")
        pasek.start()
        root.protocol("WM_DELETE_WINDOW", lambda: None)
        def praca():
            try:
                if plik:
                    instalacja.odtworz(plik, folder, sprawdz)
                with instalacja.blokada(args.port):
                    start(args)
            except BaseException as e:
                dziennik.exception("Start lub zatrzymanie serwera")
                args.kolejka.put(("blad", str(e) or "Serwer nie wystartował."))
            finally:
                args.kolejka.put(("koniec", None))
        threading.Thread(target=praca, daemon=False).start()
        root.after(120, odbierz)
    def zamknij():
        if args.stop.is_set():
            return
        if messagebox.askyesno("Zatrzymać serwer?", "Telefony utracą połączenie. Zakończyć pracę salonu?"):
            dziennik.info("Polecenie zatrzymania")
            args.stop.set()
            naglowek("Zatrzymywanie serwera")
            opis("Zamykanie połączeń i kończenie pracy w tle…")
            args.alarm = root.after(14000, opoznienie)
    def opoznienie():
        args.alarm = None
        dziennik.warning("Zatrzymanie trwa ponad 14 s: %s", [t.name for t in threading.enumerate()])
        opis(f"Trwa oczekiwanie na zakończenie operacji. Dziennik: {log}")
        btn("Zakończ awaryjnie", awaryjnie)
    def awaryjnie():
        if messagebox.askyesno("Awaryjne zamknięcie", "Można utracić niezapisane zmiany lub przerwać kopię. Zakończyć tylko ten proces salonu?"):
            dziennik.warning("Awaryjne zakończenie przez użytkownika")
            os._exit(1)
    def kopiuj(adres):
        root.clipboard_clear()
        root.clipboard_append(adres)
        messagebox.showinfo("Schowek", "Skopiowano adres: " + adres, parent=root)
    def qr(url):
        w = tk.Toplevel(root)
        w.title("Telefon w sieci salonu")
        buf = io.BytesIO()
        segno.make_qr(url).save(buf,kind="png",scale=7)
        w.img = tk.PhotoImage(data=base64.b64encode(buf.getvalue()))
        ttk.Label(w, image=w.img).pack()
        ttk.Label(w, text=url).pack(pady=10)
    pierwszy = True
    def odbierz():
        nonlocal pierwszy
        while not args.kolejka.empty():
            typ, dane = args.kolejka.get()
            if typ == "koniec":
                if getattr(args,"alarm",None):
                    root.after_cancel(args.alarm)
                dziennik.info("Serwer zakończył pracę")
                root.destroy()
                return
            if typ == "blad":
                blad(dane)
                continue
            if args.stop.is_set():
                continue
            dziennik.info("Serwer gotowy")
            naglowek("Serwer działa")
            root.protocol("WM_DELETE_WINDOW", zamknij)
            url = dane[0][1]
            opis(f"Na tym komputerze: {url}\n{folder}")
            btn("Otwórz program", lambda: webbrowser.open(url), True)
            btn("Kopiuj adres programu", lambda: kopiuj(url))
            for nazwa, adres in dane[1:]:
                if nazwa.startswith(("Telefony","Instalacja")):
                    btn(f"QR: {nazwa}\n{adres}", lambda u=adres: qr(u))
            btn("Otwórz katalog danych", lambda: os.startfile(folder) if os.name == "nt" else subprocess.Popen(["xdg-open",str(folder)]))
            opcje()
            btn("Diagnostyka", lambda: messagebox.showinfo("Diagnostyka", f"Salon {WERSJA} • {sys.platform}\n{url}\nDane: {folder}\nDziennik: {log}"))
            btn("Zatrzymaj i zamknij program", zamknij)
            if pierwszy:
                try:
                    PREF.write_text(str(folder), encoding="utf8")
                    znacznik.write_text(identyfikator(folder), encoding="utf8")
                except OSError as e:
                    messagebox.showwarning("Nie zapamiętano folderu", str(e))
                if not args.bez_przegladarki:
                    webbrowser.open(url)
                pierwszy = False
        root.after(200, odbierz)
    root.after(10, lambda: menu(True))
    root.mainloop()
    for h in list(dziennik.handlers):
        dziennik.removeHandler(h)
        h.close()
