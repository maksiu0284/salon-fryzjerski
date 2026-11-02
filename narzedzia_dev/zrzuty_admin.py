import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import uvicorn
from playwright.sync_api import sync_playwright

from salon.web.aplikacja import utworz_aplikacje

CEL = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/zrzuty_admin")
CEL.mkdir(parents=True, exist_ok=True)
serwer = uvicorn.Server(uvicorn.Config(utworz_aplikacje(), host="127.0.0.1", port=8612, log_level="error"))
threading.Thread(target=serwer.run, daemon=True).start()
while not serwer.started:
    time.sleep(0.1)
A = "http://127.0.0.1:8612"
STRONY = ["/wiecej", "/miesiac/2026-10", "/finanse?k=miesiace", "/finanse?k=koszty", "/magazyn", "/magazyn?k=ksef",
          "/grafik", "/kadra", "/kadra?k=cennik", "/ustawienia", "/bezpieczenstwo", "/kopie", "/rodo", "/klient/1"]


def zaloguj(s):
    s.goto(A + "/logowanie?profil=1")
    s.fill("input[name=pin]", "111111")
    s.locator("form button").last.click()
    s.wait_for_url("**/kalendarz**")
    s.goto(A + "/administrator?powrot=/wiecej")
    s.fill("input[name=haslo]", "Bardzo-dobre-haslo1")
    s.locator("form button").last.click()
    s.wait_for_timeout(300)


with sync_playwright() as p:
    b = p.chromium.launch()
    for nazwa, vp, motyw, mobile in (("lap", {"width": 1440, "height": 900}, "light", False),
                                     ("tel", {"width": 390, "height": 844}, "light", True),
                                     ("tel-ciemny", {"width": 390, "height": 844}, "dark", True)):
        ctx = b.new_context(viewport=vp, device_scale_factor=1 if not mobile else 2, color_scheme=motyw,
                            is_mobile=mobile, has_touch=mobile, locale="pl-PL")
        s = ctx.new_page()
        s.on("pageerror", lambda e: print("JS:", e))
        zaloguj(s)
        if motyw == "dark":
            s.request.post(A + "/motyw", form={"motyw": "ciemny"}, headers={"origin": A})
        for t in (STRONY if nazwa != "tel-ciemny" else ["/ustawienia", "/grafik", "/bezpieczenstwo"]):
            s.goto(A + t)
            s.wait_for_timeout(350)
            plik = CEL / f"{nazwa}-{t.strip('/').replace('/', '_').replace('?k=', '-') or 'start'}.png"
            s.screenshot(path=plik, full_page=True)
        ctx.close()
    b.close()
serwer.should_exit = True
print("gotowe")
