"""Kontrola okna po konfiguracji HTTPS. Nie dodaje CA do systemu."""
import http.client
import gc
import os
from pathlib import Path
import sys
import ssl
import socket
import time
import tkinter as tk
from tkinter import messagebox, ttk
from tempfile import TemporaryDirectory
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

with TemporaryDirectory() as tmp:
    dane = Path(tmp)/"salon"
    os.environ["SALON_DANE"] = str(dane)
    from salon import okno, __main__, serwer
    from salon.baza import przygotuj_baze, polaczenie, zapisz_ustawienie
    from salon.logika import dostep
    from salon import WERSJA
    okno.PREF = Path(tmp)/"wybor"
    okno.autostart = lambda: False
    przygotuj_baze()
    with polaczenie() as conn:
        dostep.kreator(conn,"Salon QA","Test","111111","Testowe-haslo-123!","Testowe-haslo-123!")
        zapisz_ustawienie(conn,"wersja_programu",WERSJA)
    with socket.socket() as s, socket.socket() as cert:
        s.bind(("127.0.0.1",0))
        cert.bind(("127.0.0.1",0))
        port = s.getsockname()[1]
        serwer.zapisz_konfiguracje(dict(tryb="https",port=port,port_certyfikatu=cert.getsockname()[1],adres_nasluchu="127.0.0.1"))
    messagebox.askyesno = lambda *a,**kw: True
    messagebox.showerror = lambda *a,**kw: print(a)
    tk0 = tk.Tk
    def utworz():
        root = tk0()
        def test():
            for box in root.winfo_children():
                for w in box.winfo_children():
                    if not isinstance(w,ttk.Button):
                        continue
                    if w["text"] == "Uruchom salon":
                        potwierdzenia.append(True)
                        w.invoke()
                        break
                    if w["text"].startswith("Zatrzymaj"):
                        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
                        ctx.load_verify_locations(cafile=str(serwer.plik_ca()))
                        c = http.client.HTTPSConnection("localhost",port,timeout=4,context=ctx)
                        c.request("GET","/gotowosc")
                        assert c.getresponse().read()==b"salon-gotowy"
                        otwarte.append(c)
                        stop.append(time.monotonic())
                        w.invoke()
                        return
            root.after(120,test)
        root.after(300,test)
        return root
    tk.Tk = utworz
    sys.argv = ["salon","--okno","--bez-przegladarki","--nie-ufaj"]
    for numer in range(3):
        if numer == 2:
            okno.PREF.with_suffix(".potwierdzenie").write_text("inna instalacja")
        potwierdzenia, otwarte, stop = [], [], []
        __main__.main()
        assert bool(potwierdzenia) == (numer != 1)
        czas = time.monotonic()-stop[0]
        assert czas < 12 and not serwer._serwer_certyfikatu
        otwarte[0].close()
        # W tym teście, inaczej niż w programie, tworzymy kolejne okna Tk
        # w tym samym procesie. Poprzednie musi posprzątać główny wątek.
        gc.collect()
        print("OK: HTTPS, potwierdzenie:", bool(potwierdzenia), "stop [s]:",round(czas,2),flush=True)
    for handler in okno.logging.getLogger("salon.start").handlers:
        handler.close()
