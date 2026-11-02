import sys, threading, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import uvicorn
from playwright.sync_api import sync_playwright
from salon.web.aplikacja import utworz_aplikacje

CEL = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/zrzuty"); CEL.mkdir(parents=True, exist_ok=True)
serwer = uvicorn.Server(uvicorn.Config(utworz_aplikacje(), host="127.0.0.1", port=8611, log_level="error"))
threading.Thread(target=serwer.run, daemon=True).start()
while not serwer.started: time.sleep(0.1)
A = "http://127.0.0.1:8611"

def zaloguj(strona, pid, pin):
    strona.goto(A + f"/logowanie?profil={pid}"); strona.fill("input[name=pin]", pin)
    strona.locator("form button").last.click(); strona.wait_for_url("**/kalendarz**")

with sync_playwright() as p:
    b = p.chromium.launch()
    for motyw in ("light", "dark"):
        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, color_scheme=motyw, has_touch=True, is_mobile=True, locale="pl-PL")
        s = ctx.new_page(); s.on("pageerror", lambda e: print("JS:", e))
        zaloguj(s, 2, "222222")
        if motyw == "dark":
            s.request.post(A + "/motyw", form={"motyw": "ciemny"}, headers={"origin": A})
        s.goto(A + "/kalendarz"); s.wait_for_timeout(400); s.screenshot(path=CEL / f"tel-{motyw}-kalendarz.png")
        if motyw == "light":
            s.locator("button.karta:visible, [hx-get^='/rezerwacja/']:visible").first.click(); s.wait_for_timeout(700)
            s.screenshot(path=CEL / "tel-light-arkusz.png")
            s.goto(A + "/kalendarz"); s.locator(".fab").click(); s.wait_for_timeout(700); s.screenshot(path=CEL / "tel-light-nowa.png"); s.goto(A + "/rezerwacja/nowa?g=13:00"); s.wait_for_timeout(400); s.screenshot(path=CEL / "tel-light-nowa-strona.png", full_page=True)
            s.goto(A + "/szukaj?q=nowak"); s.wait_for_timeout(300); s.screenshot(path=CEL / "tel-light-szukaj.png", full_page=True)
            s.goto(A + "/wiecej"); s.wait_for_timeout(300); s.screenshot(path=CEL / "tel-light-wiecej.png", full_page=True)
        s.goto(A + "/rozlicz"); s.wait_for_timeout(300); s.screenshot(path=CEL / f"tel-{motyw}-rozlicz-lista.png", full_page=True)
        link = s.locator("a[href^='/rozlicz?rezerwacja=']:visible").first
        if link.count(): link.click(); s.wait_for_timeout(500)
        s.screenshot(path=CEL / f"tel-{motyw}-rozlicz.png", full_page=True)
        ctx.close()
    ctx = b.new_context(viewport={"width": 1440, "height": 900}, color_scheme="light", locale="pl-PL")
    s = ctx.new_page(); s.on("pageerror", lambda e: print("JS:", e))
    zaloguj(s, 1, "111111")
    s.goto(A + "/kalendarz"); s.wait_for_timeout(400); s.screenshot(path=CEL / "lap-kalendarz.png")
    s.locator("[hx-get*='panel=1']:visible").first.click(); s.wait_for_timeout(600); s.screenshot(path=CEL / "lap-kalendarz-panel.png")
    s.goto(A + "/miesiac/2026-10"); s.wait_for_timeout(300); s.screenshot(path=CEL / "lap-miesiac.png", full_page=True)
    s.goto(A + "/wizyta/1"); s.wait_for_timeout(300); s.screenshot(path=CEL / "lap-wizyta.png", full_page=True)
    b.close()
serwer.should_exit = True
print("gotowe")
