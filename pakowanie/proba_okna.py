"""Automatyczny test okna Tk na wirtualnym ekranie, bez danych produkcyjnych."""
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import tkinter as tk
from tkinter import messagebox
import urllib.request
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

with TemporaryDirectory() as tmp:
    os.environ.update(SALON_DANE=tmp, HOME=tmp)
    from salon import okno, __main__
    okno.PREF = Path(tmp).parent / (Path(tmp).name + ".pref")
    okno.autostart = lambda: False
    wynik = []
    messagebox.askyesno = lambda *a, **k: True
    messagebox.showerror = lambda *a, **k: print(a)
    tk0 = tk.Tk
    def utworz():
        root = tk0()
        def probuj():
            for box in root.winfo_children():
                for w in box.winfo_children():
                    if not isinstance(w, okno.ttk.Button):
                        continue
                    if w["text"] == "Nowy salon":
                        w.invoke()
                        break
                    if w["text"].startswith("Zatrzymaj"):
                        with urllib.request.urlopen("http://127.0.0.1:18531/kreator", timeout=4) as r:
                            assert "Pierwsze uruchomienie" in r.read().decode()
                        wynik.append(True)
                        w.invoke()
                        return
            root.after(150, probuj)
        root.after(200, probuj)
        return root
    tk.Tk = utworz
    sys.argv = ["salon", "--okno", "--bez-przegladarki", "--port", "18531", "--nie-ufaj"]
    __main__.main()
    okno.PREF.unlink(missing_ok=True)
    assert wynik and (Path(tmp) / "salon4.db").is_file()
    print("OK: okno, nowy salon, dostęp HTTP, zatrzymanie serwera.")
