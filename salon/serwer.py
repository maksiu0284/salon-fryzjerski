import html
import ipaddress
import json
import os
import socket
import subprocess
import sys
import threading
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .konfiguracja import PORT_APLIKACJI, PORT_CERTYFIKATU, katalog_certyfikatow, plik_konfiguracji_serwera

TRYBY = {
    "lokalny": "Tylko ten komputer (bez dostępu z sieci i bez certyfikatu)",
    "https": "HTTPS – szyfrowane połączenie z certyfikatem salonu (Wi-Fi salonu, VPN, internet)",
    "serwer": "Za serwerem pośredniczącym (Caddy, nginx, tunel) – aplikacja przyjmuje połączenia tylko z tego komputera",
    "http": "HTTP bez szyfrowania – tylko do rozwiązywania problemów",
}
PONOWNE_URUCHOMIENIE = threading.Event()
_serwer_certyfikatu: list = []
DOMYSLNA_KONFIGURACJA = {
    "tryb": "https",
    "port": PORT_APLIKACJI,
    "port_certyfikatu": PORT_CERTYFIKATU,
    "adres_nasluchu": "",
    "adres_lan": "",
    "dodatkowe_nazwy": [],
    "adres_publiczny": "",
}


def plik_ca() -> Path:
    return katalog_certyfikatow() / "certyfikat-salonu.crt"


def plik_klucza_ca() -> Path:
    return katalog_certyfikatow() / "certyfikat-salonu.key"


def plik_certyfikatu() -> Path:
    return katalog_certyfikatow() / "serwer.crt"


def plik_klucza() -> Path:
    return katalog_certyfikatow() / "serwer.key"


def wczytaj_konfiguracje() -> dict:
    konf = dict(DOMYSLNA_KONFIGURACJA)
    try:
        konf.update(json.loads(plik_konfiguracji_serwera().read_text(encoding="utf-8")))
    except (OSError, ValueError):
        pass
    if konf.get("tryb") not in TRYBY:
        konf["tryb"] = "https"
    for klucz in ("port", "port_certyfikatu"):
        try:
            konf[klucz] = int(konf[klucz])
        except (TypeError, ValueError):
            konf[klucz] = DOMYSLNA_KONFIGURACJA[klucz]
    if not isinstance(konf.get("dodatkowe_nazwy"), list):
        konf["dodatkowe_nazwy"] = []
    konf.pop("adres", None)
    return konf


def zapisz_konfiguracje(konf: dict) -> None:
    dane = {k: konf.get(k, v) for k, v in DOMYSLNA_KONFIGURACJA.items()}
    plik_konfiguracji_serwera().write_text(json.dumps(dane, ensure_ascii=False, indent=2), encoding="utf-8")


def sprawdz_konfiguracje(tryb: str, port, port_cert, nazwy: str, publiczny: str) -> dict:
    if tryb not in TRYBY:
        raise ValueError("Wybierz sposób udostępniania z listy.")
    try:
        port, port_cert = int(port), int(port_cert)
    except (TypeError, ValueError):
        raise ValueError("Porty muszą być liczbami.") from None
    if not (1024 <= port <= 65535 and 1024 <= port_cert <= 65535):
        raise ValueError("Porty muszą mieścić się w przedziale 1024–65535.")
    if port == port_cert:
        raise ValueError("Port aplikacji i port strony z certyfikatem muszą być różne.")
    publiczny = (publiczny or "").strip().rstrip("/")
    if publiczny and not publiczny.startswith("https://"):
        raise ValueError("Adres publiczny musi zaczynać się od https:// – dostęp z internetu bez szyfrowania jest "
                         "niedozwolony.")
    return {"tryb": tryb, "port": port, "port_certyfikatu": port_cert, "adres_publiczny": publiczny,
            "dodatkowe_nazwy": [n.strip() for n in (nazwy or "").splitlines() if n.strip()]}


WIRTUALNE = ("lo", "docker", "br-", "veth", "virbr", "vmnet", "vboxnet", "lxc", "lxd", "podman", "cni", "flannel", "zt")


def _ip_trasy(cel: str) -> str | None:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect((cel, 1))
            return s.getsockname()[0]
    except OSError:
        return None


def _interfejsy_linux() -> dict[str, str]:
    wynik = {}
    try:
        dane = subprocess.run(["ip", "-4", "-o", "addr"], capture_output=True, text=True, timeout=3).stdout
    except (OSError, subprocess.SubprocessError):
        return wynik
    for linia in dane.splitlines():
        czesci = linia.split()
        if "inet" in czesci and len(czesci) > 1:
            wynik[czesci[czesci.index("inet") + 1].split("/")[0]] = czesci[1]
    return wynik


def opis_karty(nazwa: str) -> str:
    n = nazwa.lower()
    if n.startswith(("wl", "wifi", "wi-fi")) or "wireless" in n or "wi-fi" in n:
        return "Wi-Fi"
    if n.startswith(("en", "eth")) or "ethernet" in n:
        return "kabel (Ethernet)"
    if n.startswith(("tailscale", "tun", "wg", "ts")):
        return "VPN"
    return nazwa


def lista_adresow() -> list[dict]:
    domyslny = _ip_trasy("8.8.8.8") or _ip_trasy("192.168.255.255") or _ip_trasy("10.255.255.255")
    karty = _interfejsy_linux() if sys.platform.startswith("linux") else {}
    znalezione = [domyslny] if domyslny else []
    znalezione += list(karty)
    for cel in ("10.255.255.255", "192.168.255.255", "100.100.100.100"):
        znalezione.append(_ip_trasy(cel))
    try:
        znalezione += socket.gethostbyname_ex(socket.gethostname())[2]
    except OSError:
        pass
    wynik, widziane = [], set()
    for ip in znalezione:
        if not ip or ip in widziane:
            continue
        widziane.add(ip)
        try:
            obiekt = ipaddress.ip_address(ip)
        except ValueError:
            continue
        karta = karty.get(ip, "")
        if obiekt.is_loopback or obiekt.is_link_local or karta.lower().startswith(WIRTUALNE):
            continue
        if not karta and ip.startswith(("172.17.", "192.168.122.")):
            continue
        wynik.append({"ip": ip, "karta": karta, "opis": opis_karty(karta) if karta else "", "domyslny": ip == domyslny})
    return wynik


def adresy_ip() -> list[str]:
    return [a["ip"] for a in lista_adresow()]


def adres_lokalny(adresy: list[str], wybrany: str = "") -> str | None:
    if wybrany and wybrany in adresy:
        return wybrany
    siec_vpn = ipaddress.ip_network("100.64.0.0/10")
    for ip in adresy:
        obiekt = ipaddress.ip_address(ip)
        if obiekt.is_private and not obiekt.is_link_local and obiekt not in siec_vpn:
            return ip
    return adresy[0] if adresy else None


def adres_vpn(adresy: list[str]) -> str | None:
    return next((ip for ip in adresy if ipaddress.ip_address(ip) in ipaddress.ip_network("100.64.0.0/10")), None)


def nazwy_certyfikatu(konf: dict) -> tuple[list[str], list[str]]:
    nazwy_dns = {"localhost"}
    host = socket.gethostname().strip()
    if host:
        nazwy_dns.add(host)
        if "." not in host:
            nazwy_dns.add(f"{host}.local")
    adresy = {"127.0.0.1"} | set(adresy_ip())
    for nazwa in konf.get("dodatkowe_nazwy", []) + ([konf["adres_publiczny"]] if konf.get("adres_publiczny") else []):
        nazwa = str(nazwa).strip().lower()
        for prefiks in ("https://", "http://"):
            if nazwa.startswith(prefiks):
                nazwa = nazwa[len(prefiks):]
        nazwa = nazwa.split("/")[0].split(":")[0]
        if not nazwa:
            continue
        try:
            adresy.add(str(ipaddress.ip_address(nazwa)))
        except ValueError:
            nazwy_dns.add(nazwa)
    return sorted(nazwy_dns), sorted(adresy, key=ipaddress.ip_address)


def _zapisz_bezpiecznie(sciezka: Path, dane: bytes) -> None:
    sciezka.write_bytes(dane)
    try:
        os.chmod(sciezka, 0o600)
    except OSError:
        pass


def _klucz_pem(klucz) -> bytes:
    from cryptography.hazmat.primitives import serialization
    return klucz.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.TraditionalOpenSSL,
                               serialization.NoEncryption())


def _uzycie(ca: bool):
    from cryptography import x509
    return x509.KeyUsage(digital_signature=True, content_commitment=False, key_encipherment=not ca,
                         data_encipherment=False, key_agreement=False, key_cert_sign=ca, crl_sign=ca,
                         encipher_only=False, decipher_only=False)


def utworz_ca(nazwa_salonu: str) -> None:
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.x509.oid import NameOID

    klucz = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    nazwa = x509.Name([
        x509.NameAttribute(NameOID.COMMON_NAME, f"Certyfikat salonu – {nazwa_salonu}"[:64]),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Salon Fryzjerski"),
    ])
    teraz = datetime.now(timezone.utc)
    certyfikat = (
        x509.CertificateBuilder().subject_name(nazwa).issuer_name(nazwa).public_key(klucz.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(teraz - timedelta(days=1)).not_valid_after(teraz + timedelta(days=3650))
        .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
        .add_extension(_uzycie(True), critical=True)
        .add_extension(x509.SubjectKeyIdentifier.from_public_key(klucz.public_key()), critical=False)
        .sign(klucz, hashes.SHA256())
    )
    katalog_certyfikatow().mkdir(parents=True, exist_ok=True)
    _zapisz_bezpiecznie(plik_klucza_ca(), _klucz_pem(klucz))
    plik_ca().write_bytes(certyfikat.public_bytes(serialization.Encoding.PEM))


def certyfikat_serwera_aktualny(nazwy_dns: list[str], adresy: list[str]) -> bool:
    from cryptography import x509
    try:
        cert = x509.load_pem_x509_certificate(plik_certyfikatu().read_bytes())
        ca = x509.load_pem_x509_certificate(plik_ca().read_bytes())
        san = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
    except (OSError, ValueError, x509.ExtensionNotFound):
        return False
    if cert.issuer != ca.subject or cert.not_valid_after_utc - datetime.now(timezone.utc) < timedelta(days=30):
        return False
    return (set(nazwy_dns) <= set(san.get_values_for_type(x509.DNSName))
            and set(adresy) <= {str(a) for a in san.get_values_for_type(x509.IPAddress)})


def utworz_certyfikat_serwera(nazwy_dns: list[str], adresy: list[str]) -> None:
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

    klucz_ca = serialization.load_pem_private_key(plik_klucza_ca().read_bytes(), password=None)
    ca = x509.load_pem_x509_certificate(plik_ca().read_bytes())
    klucz = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    teraz = datetime.now(timezone.utc)
    alternatywne = [x509.DNSName(n) for n in nazwy_dns] + [x509.IPAddress(ipaddress.ip_address(a)) for a in adresy]
    certyfikat = (
        x509.CertificateBuilder()
        .subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Salon Fryzjerski – serwer")]))
        .issuer_name(ca.subject).public_key(klucz.public_key()).serial_number(x509.random_serial_number())
        .not_valid_before(teraz - timedelta(days=1)).not_valid_after(teraz + timedelta(days=397))
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(_uzycie(False), critical=True)
        .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
        .add_extension(x509.SubjectAlternativeName(alternatywne), critical=False)
        .add_extension(x509.SubjectKeyIdentifier.from_public_key(klucz.public_key()), critical=False)
        .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(klucz_ca.public_key()), critical=False)
        .sign(klucz_ca, hashes.SHA256())
    )
    _zapisz_bezpiecznie(plik_klucza(), _klucz_pem(klucz))
    plik_certyfikatu().write_bytes(certyfikat.public_bytes(serialization.Encoding.PEM))


def zaufaj_na_tym_komputerze(nowy_ca: bool, stop=None) -> None:
    znacznik = katalog_certyfikatow() / ".zainstalowany_lokalnie"
    if znacznik.exists() and not nowy_ca:
        return
    udalo = False
    if sys.platform.startswith("win"):
        print("Porównaj odcisk certyfikatu Windows:", informacje_o_certyfikacie()["windows"], flush=True)
        try:
            with subprocess.Popen(["certutil", "-user", "-addstore", "Root", str(plik_ca())],
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                  creationflags=subprocess.CREATE_NO_WINDOW) as proc:
                for _ in range(480):
                    if stop and stop.is_set():
                        break
                    try:
                        udalo = proc.wait(.25) == 0
                        break
                    except subprocess.TimeoutExpired:
                        continue
                if proc.poll() is None:
                    proc.terminate()
        except (OSError, subprocess.SubprocessError):
            udalo = False
    else:
        bazy = [Path.home() / ".pki" / "nssdb"]
        for profil in ("~/.mozilla/firefox", "~/snap/firefox/common/.mozilla/firefox"):
            katalog = Path(profil).expanduser()
            if katalog.exists():
                bazy += [p for p in katalog.iterdir() if (p / "cert9.db").exists()]
        for baza in bazy:
            try:
                baza.mkdir(parents=True, exist_ok=True)
                if not (baza / "cert9.db").exists():
                    subprocess.run(["certutil", "-d", f"sql:{baza}", "-N", "--empty-password"], capture_output=True,
                                   timeout=30)
                wynik = subprocess.run(["certutil", "-d", f"sql:{baza}", "-A", "-t", "C,,", "-n", "Certyfikat salonu",
                                        "-i", str(plik_ca())], capture_output=True, timeout=30)
                udalo = udalo or wynik.returncode == 0
            except (OSError, subprocess.SubprocessError):
                pass
        if not udalo:
            print("  Aby przeglądarka na tym komputerze ufała certyfikatowi salonu, zainstaluj pakiet libnss3-tools")
            print("  (sudo apt install libnss3-tools) i uruchom program ponownie.", flush=True)
    if udalo:
        znacznik.write_text(datetime.now().isoformat(), encoding="utf-8")


def przygotuj_certyfikaty(konf: dict, nazwa_salonu: str, zaufaj: bool = True, stop=None) -> None:
    nowy_ca = False
    if not (plik_ca().exists() and plik_klucza_ca().exists()):
        utworz_ca(nazwa_salonu)
        nowy_ca = True
        for plik in (plik_certyfikatu(), plik_klucza()):
            plik.unlink(missing_ok=True)
    nazwy_dns, adresy = nazwy_certyfikatu(konf)
    if nowy_ca or not certyfikat_serwera_aktualny(nazwy_dns, adresy):
        utworz_certyfikat_serwera(nazwy_dns, adresy)
    if nowy_ca:
        (katalog_certyfikatow() / ".zainstalowany_lokalnie").unlink(missing_ok=True)
    if zaufaj:
        zaufaj_na_tym_komputerze(nowy_ca, stop)


def usun_certyfikaty() -> int:
    licznik = 0
    katalog = katalog_certyfikatow()
    if katalog.exists():
        for plik in katalog.iterdir():
            if plik.is_file():
                plik.unlink(missing_ok=True)
                licznik += 1
    return licznik


def informacje_o_certyfikacie() -> dict:
    try:
        from cryptography import x509
        from cryptography.hazmat.primitives import hashes
        ca = x509.load_pem_x509_certificate(plik_ca().read_bytes())
    except Exception:
        return {"jest": False}
    wynik = {"jest": True, "wazny_do": ca.not_valid_after_utc.strftime("%d.%m.%Y"),
             "odcisk": ca.fingerprint(hashes.SHA256()).hex(":").upper(),
             "windows": ca.fingerprint(hashes.SHA1()).hex().upper()}
    try:
        cert = x509.load_pem_x509_certificate(plik_certyfikatu().read_bytes())
        wynik["serwer_do"] = cert.not_valid_after_utc.strftime("%d.%m.%Y")
        san = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
        wynik["nazwy"] = [str(n) for n in san.get_values_for_type(x509.DNSName)] + \
                         [str(a) for a in san.get_values_for_type(x509.IPAddress)]
    except Exception:
        pass
    return wynik


def kod_qr_svg(tekst: str, skala: int = 6) -> str:
    if "://localhost" in tekst or "://127." in tekst:
        return ""
    try:
        import io
        import segno
        bufor = io.BytesIO()
        segno.make(tekst, error="m").save(bufor, kind="svg", scale=skala, border=4, xmldecl=False, svgns=True,
                                          omitsize=True, dark="#000000", light="#ffffff")
        return bufor.getvalue().decode("utf-8")
    except Exception:
        return ""


STRONA_CERTYFIKATU = """<!doctype html>
<html lang="pl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Certyfikat salonu</title>
<style>
body {{ font-family: system-ui, sans-serif; margin: 0; padding: 16px; color: #2a2926; background: #f5f1ea; line-height: 1.45; }}
main {{ max-width: 560px; margin: auto; background: #fff; border-radius: 18px; padding: 20px; border: 1px solid #cfc6b8; }}
h1 {{ color: #4f7461; font-size: 22px; margin-top: 0; }} h2 {{ font-size: 17px; margin: 18px 0 4px; }}
a.przycisk {{ display: block; text-align: center; background: #4f7461; color: #fff; padding: 15px; border-radius: 12px;
  text-decoration: none; font-weight: 700; margin: 14px 0; font-size: 17px; }}
a.drugi {{ background: #fff; color: #4f7461; border: 2px solid #4f7461; }}
ol {{ padding-left: 20px; }} li {{ margin-bottom: 6px; }} .odcisk {{ font-family: monospace; font-size: 12px; word-break: break-all; color: #5f5a52; }}
.qr {{ text-align: center; margin: 10px 0; }} .qr svg {{ width: 240px; max-width: 80vw; height: auto; }}
</style></head><body><main>
<h1>Certyfikat salonu {salon}</h1>
<p>Certyfikat instaluje się na telefonie tylko raz. Dzięki niemu połączenie z aplikacją jest szyfrowane, a przeglądarka nie pokazuje ostrzeżeń.</p>
<a class="przycisk" href="/certyfikat-salonu.crt">1. Pobierz certyfikat salonu</a>
<h2>Android</h2>
<ol><li>Otwórz Ustawienia i wpisz w wyszukiwarce ustawień „certyfikat”.</li>
<li>Wybierz „Zainstaluj certyfikat” (lub „Certyfikat CA”) i potwierdź „Zainstaluj mimo to”.</li>
<li>Wskaż plik certyfikat-salonu.crt z folderu Pobrane.</li></ol>
<h2>iPhone</h2>
<ol><li>Otwórz tę stronę w Safari, pobierz certyfikat i potwierdź „Zezwól”.</li>
<li>Ustawienia › Pobrano profil › Instaluj (podaj kod telefonu).</li>
<li>Ustawienia › Ogólne › To urządzenie › Ustawienia zaufania certyfikatów – włącz przełącznik przy certyfikacie salonu.</li></ol>
<a class="przycisk drugi" href="{adres}">2. Otwórz aplikację salonu</a>
<div class="qr">{qr}</div>
<p class="odcisk">Odcisk certyfikatu (SHA-256): {odcisk}</p>
</main></body></html>
"""


def uruchom_serwer_certyfikatu(konf: dict, nazwa_salonu: str) -> bool:
    from cryptography import x509
    from cryptography.hazmat.primitives import serialization

    der = x509.load_pem_x509_certificate(plik_ca().read_bytes()).public_bytes(serialization.Encoding.DER)
    info = informacje_o_certyfikacie()
    salon = html.escape(nazwa_salonu)
    port_aplikacji = konf["port"]

    class Obsluga(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            if self.path.startswith("/certyfikat-salonu.crt"):
                self.send_response(200)
                self.send_header("Content-Type", "application/x-x509-ca-cert")
                self.send_header("Content-Disposition", 'attachment; filename="certyfikat-salonu.crt"')
                self.send_header("Content-Length", str(len(der)))
                self.end_headers()
                self.wfile.write(der)
                return
            host = (self.headers.get("Host") or "localhost").split(":")[0]
            adres = f"https://{host}:{port_aplikacji}"
            tresc = STRONA_CERTYFIKATU.format(salon=salon, adres=html.escape(adres), qr=kod_qr_svg(adres, 5),
                                              odcisk=info.get("odcisk", "")).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(tresc)))
            self.end_headers()
            self.wfile.write(tresc)

    try:
        serwer = ThreadingHTTPServer(("0.0.0.0", konf["port_certyfikatu"]), Obsluga)
    except OSError:
        return False
    threading.Thread(target=serwer.serve_forever, args=(.1,), name="serwer_certyfikatu", daemon=True).start()
    _serwer_certyfikatu.append(serwer)
    return True


def zatrzymaj_serwer_certyfikatu() -> None:
    while _serwer_certyfikatu:
        s = _serwer_certyfikatu.pop()
        try:
            s.shutdown()
            s.server_close()
        except OSError:
            pass


def test_polaczenia(konf: dict) -> list[dict]:
    if konf["tryb"] == "lokalny":
        return []
    adresy = adresy_ip()
    ip = adres_lokalny(adresy, konf.get("adres_lan", ""))
    wynik = []
    if not ip:
        return wynik
    porty = [("Aplikacja", konf["port"])]
    if konf["tryb"] == "https":
        porty.append(("Strona z certyfikatem", konf["port_certyfikatu"]))
    for nazwa, port in porty:
        try:
            with socket.create_connection((ip, port), timeout=1.5):
                ok = True
        except OSError:
            ok = False
        wynik.append({"nazwa": nazwa, "adres": f"{ip}:{port}", "ok": ok})
    return wynik


def kody_dla_telefonow(konf: dict) -> list[tuple[str, str, str]]:
    https = konf["tryb"] == "https"
    kody = [(n, u, kod_qr_svg(u)) for n, u in adresy_dostepu(konf, https) if n.startswith(("Telefony", "Instalacja"))]
    return sorted(kody, key=lambda k: not k[0].startswith("Instalacja"))


def adresy_dostepu(konf: dict, https: bool) -> list[tuple[str, str]]:
    if konf["tryb"] == "lokalny":
        return [("Na tym komputerze", f"http://localhost:{konf['port']}")]
    schemat = "https" if https else "http"
    adresy = adresy_ip()
    wynik = [("Na tym komputerze", f"{schemat}://localhost:{konf['port']}")]
    if konf["tryb"] != "serwer":
        lokalny, vpn = adres_lokalny(adresy, konf.get("adres_lan", "")), adres_vpn(adresy)
        if lokalny:
            wynik.append(("Telefony w Wi-Fi salonu", f"{schemat}://{lokalny}:{konf['port']}"))
        if vpn:
            wynik.append(("Telefony przez VPN (Tailscale)", f"{schemat}://{vpn}:{konf['port']}"))
        if https and (lokalny or vpn):
            wynik.append(("Instalacja certyfikatu na telefonie", f"http://{lokalny or vpn}:{konf['port_certyfikatu']}"))
    if konf.get("adres_publiczny"):
        wynik.append(("Adres publiczny", konf["adres_publiczny"]))
    return wynik
