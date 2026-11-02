import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import uvicorn
from playwright.sync_api import sync_playwright

from salon import serwer

serwer._interfejsy_linux = lambda: {"192.168.1.20": "wlp2s0"}
serwer._ip_trasy = lambda cel: "192.168.1.20"
from salon.web.aplikacja import utworz_aplikacje

CEL = Path(sys.argv[1])
CEL.mkdir(parents=True, exist_ok=True)
konf = serwer.wczytaj_konfiguracje()
konf["port_certyfikatu"] = 8632
serwer.przygotuj_certyfikaty(konf, "Salon Ilona", zaufaj=False)
serwer.uruchom_serwer_certyfikatu(konf, "Salon Ilona")
s_ = uvicorn.Server(uvicorn.Config(utworz_aplikacje(), host="127.0.0.1", port=8631, log_level="error"))
threading.Thread(target=s_.run, daemon=True).start()
while not s_.started:
    time.sleep(0.1)
A = "http://127.0.0.1:8631"


def pin(s, pid, kod, cel="**/kalendarz**"):
    s.goto(A + f"/logowanie?profil={pid}")
    s.fill("input[name=pin]", kod)
    s.locator("form button").last.click()
    s.wait_for_url(cel)


def admin(s, powrot):
    s.goto(A + f"/administrator?powrot={powrot}")
    s.fill("input[name=haslo]", "Bardzo-dobre-haslo1")
    s.locator("form button").last.click()
    s.wait_for_timeout(300)


def zrzut(s, nazwa, pelna=True):
    s.wait_for_timeout(350)
    s.evaluate("document.querySelectorAll('#toasty > *').forEach((t) => t.remove())")
    if not pelna:
        s.screenshot(path=CEL / f"{nazwa}.png")
        return
    rozmiar = s.viewport_size
    wysokosc = s.evaluate("document.documentElement.scrollHeight")
    if wysokosc > rozmiar["height"]:
        s.set_viewport_size({"width": rozmiar["width"], "height": wysokosc})
        s.wait_for_timeout(250)
    s.screenshot(path=CEL / f"{nazwa}.png")
    s.set_viewport_size(rozmiar)


with sync_playwright() as p:
    b = p.chromium.launch()
    tel = dict(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="pl-PL")
    lap = dict(viewport={"width": 1440, "height": 900}, locale="pl-PL")

    c = b.new_context(**tel)
    s = c.new_page()
    s.goto(A + "/logowanie"); zrzut(s, "t_logowanie", False)
    s.goto(A + "/logowanie?profil=2"); zrzut(s, "t_pin", False)
    s.goto("http://127.0.0.1:8632/"); zrzut(s, "t_certyfikat")
    pin(s, 2, "222222")
    zrzut(s, "t_kalendarz", False)
    s.locator(".fab").click(); s.wait_for_timeout(700)
    for fraza in ("strzy", "kolo"):
        pole = s.locator("#arkusz [data-wybieracz-pole]")
        pole.click(); pole.fill(fraza); s.wait_for_timeout(250)
        s.locator("#arkusz [data-wybieracz-lista] [data-opcja]:visible").first.click(); s.wait_for_timeout(250)
    s.evaluate("document.activeElement && document.activeElement.blur()")
    zrzut(s, "t_nowa", False)
    s.locator("#arkusz #r-godz").click(); s.wait_for_timeout(700); zrzut(s, "t_godziny", False)
    s.goto(A + "/rezerwacja/nowa?g=13:00"); zrzut(s, "t_nowa_strona")
    s.goto(A + "/kalendarz"); s.wait_for_timeout(300)
    karta = s.locator("button.karta:visible, [hx-get^='/rezerwacja/']:visible").first
    if karta.count():
        karta.click(); s.wait_for_timeout(700); zrzut(s, "t_szczegoly", False)
    s.goto(A + "/rozlicz"); zrzut(s, "t_rozlicz_lista")
    s.goto(A + "/szukaj?q=nowak"); zrzut(s, "t_szukaj")
    s.goto(A + "/klienci"); zrzut(s, "t_klienci")
    s.goto(A + "/wiecej"); zrzut(s, "t_wiecej_fryzjerka")
    c.close()

    c = b.new_context(**tel)
    s = c.new_page()
    pin(s, 1, "111111")
    s.goto(A + "/rozlicz"); s.wait_for_timeout(300)
    link = s.locator("a[href^='/rozlicz?rezerwacja=']:visible").first
    if link.count():
        link.click(); s.wait_for_timeout(500)
    zrzut(s, "t_rozlicz")
    s.goto(A + "/wiecej"); zrzut(s, "t_wiecej_wlascicielka")
    s.goto(A + "/grafik"); zrzut(s, "t_grafik")
    c.close()

    c = b.new_context(**lap)
    s = c.new_page()
    s.goto(A + "/logowanie"); s.locator(".polacz-telefon summary").click(); zrzut(s, "l_logowanie")
    pin(s, 1, "111111")
    s.wait_for_timeout(5000)
    zrzut(s, "l_kalendarz", False)
    s.fill(".lszuk input", "nowak"); s.wait_for_timeout(1200); zrzut(s, "l_szukaj", False)
    admin(s, "/ustawienia")
    for t, n in [("/wiecej", "l_wiecej"), ("/miesiac/2026-10", "l_miesiac"), ("/finanse", "l_finanse_kasa"),
                 ("/finanse?k=koszty", "l_finanse_koszty"), ("/finanse?k=raport", "l_finanse_raport"),
                 ("/finanse?k=uslugi", "l_finanse_uslugi"), ("/finanse?k=miesiace", "l_finanse_miesiace"),
                 ("/magazyn", "l_magazyn"), ("/magazyn?k=dostawa", "l_magazyn_dostawa"), ("/magazyn?k=ksef", "l_magazyn_ksef"),
                 ("/magazyn?k=zamowienie", "l_magazyn_zamowienie"), ("/grafik", "l_grafik"), ("/kadra", "l_kadra"),
                 ("/kadra?k=cennik", "l_cennik"), ("/ustawienia", "l_ustawienia"), ("/bezpieczenstwo", "l_bezpieczenstwo"),
                 ("/kopie", "l_kopie"), ("/rodo", "l_rodo"), ("/klient/1", "l_klient")]:
        s.goto(A + t); zrzut(s, n)
    c.close()
    b.close()
s_.should_exit = True
print("gotowe")
