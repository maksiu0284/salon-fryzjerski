import calendar
import hashlib
import hmac
import os
import re
import secrets
import unicodedata
from datetime import date, datetime, timedelta
from urllib.parse import quote

from .konfiguracja import ALFABET_KODU, DLUGOSC_PIN, ITERACJE_PBKDF2, MIN_DLUGOSC_HASLA, RODZAJ_DAMSKA, RODZAJ_MESKA

DNI_TYGODNIA = ["Poniedziałek", "Wtorek", "Środa", "Czwartek", "Piątek", "Sobota", "Niedziela"]
DNI_TYGODNIA_SKROT = ["pon", "wt", "śr", "czw", "pt", "sob", "ndz"]
DNI_TYGODNIA_SMS = ["w poniedzialek", "we wtorek", "w srode", "w czwartek", "w piatek", "w sobote", "w niedziele"]
NAZWY_MIESIECY = [
    "Styczeń", "Luty", "Marzec", "Kwiecień", "Maj", "Czerwiec",
    "Lipiec", "Sierpień", "Wrzesień", "Październik", "Listopad", "Grudzień",
]
NAZWY_MIESIECY_DOPELNIACZ = [
    "stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca",
    "lipca", "sierpnia", "września", "października", "listopada", "grudnia",
]


def bez_ogonkow(tekst) -> str:
    tekst = str(tekst or "").lower().replace("ł", "l")
    return "".join(z for z in unicodedata.normalize("NFD", tekst) if not unicodedata.combining(z))


MIESIACE_DOPELNIACZ = ["stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca", "lipca", "sierpnia",
                       "września", "października", "listopada", "grudnia"]


def data_slownie(wartosc, godzina: str = "") -> str:
    try:
        d = date.fromisoformat(str(wartosc)[:10])
    except ValueError:
        return str(wartosc or "")
    tekst = f"{d.day} {MIESIACE_DOPELNIACZ[d.month - 1]}"
    if d.year != date.today().year:
        tekst += f" {d.year}"
    return f"{tekst}, {godzina}" if godzina else tekst


def dzisiaj() -> date:
    return date.today()


def teraz() -> datetime:
    return datetime.now().replace(microsecond=0)


def teraz_tekst() -> str:
    return teraz().strftime("%Y-%m-%d %H:%M:%S")


def liczba(wartosc, domyslna: float = 0.0) -> float:
    if wartosc is None:
        return domyslna
    if isinstance(wartosc, (int, float)):
        return float(wartosc)
    tekst = str(wartosc).strip().replace(" ", "").replace("\u00a0", "").replace("zł", "").replace(",", ".")
    if not tekst:
        return domyslna
    try:
        return float(tekst)
    except ValueError:
        return domyslna


def kwota(wartosc) -> float:
    from decimal import Decimal, ROUND_HALF_UP, InvalidOperation
    value = wartosc if isinstance(wartosc,Decimal) else Decimal(str(liczba(wartosc)))
    if not value.is_finite():
        raise ValueError("Kwota musi być skończoną liczbą.")
    try:
        return float(value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
    except InvalidOperation:
        raise ValueError("Kwota jest poza obsługiwanym zakresem.") from None


def iloczyn_kwot(*wartosci):
    from decimal import Decimal
    wynik = Decimal(1)
    for v in wartosci:
        wynik *= v if isinstance(v,Decimal) else Decimal(str(liczba(v)))
    return kwota(wynik)


def zl(wartosc, grosze: bool = True) -> str:
    w = liczba(wartosc)
    if not grosze and abs(w - round(w)) < 0.005:
        return f"{round(w):,} zł".replace(",", "\u00a0")
    return f"{w:,.2f} zł".replace(",", "\u00a0").replace(".", ",")


def procent(wartosc) -> str:
    return f"{liczba(wartosc):.1f} %".replace(".", ",")


def ilosc_tekst(wartosc) -> str:
    return f"{liczba(wartosc):g}".replace(".", ",")


def data_iso(wartosc) -> str | None:
    if isinstance(wartosc, date):
        return wartosc.isoformat()
    try:
        return date.fromisoformat(str(wartosc)[:10]).isoformat()
    except (TypeError, ValueError):
        return None


def data_pl(wartosc) -> str:
    iso = data_iso(wartosc)
    if not iso:
        return str(wartosc or "")
    return date.fromisoformat(iso).strftime("%d.%m.%Y")


def data_dlugo(wartosc) -> str:
    d = date.fromisoformat(data_iso(wartosc))
    return f"{DNI_TYGODNIA[d.weekday()]}, {d.day} {NAZWY_MIESIECY_DOPELNIACZ[d.month - 1]} {d.year}"


def data_krotko(wartosc) -> str:
    d = date.fromisoformat(data_iso(wartosc))
    return f"{DNI_TYGODNIA_SKROT[d.weekday()]} {d.strftime('%d.%m')}"


def nazwa_miesiaca(miesiac: str) -> str:
    try:
        rok, nr = miesiac.split("-")
        return f"{NAZWY_MIESIECY[int(nr) - 1]} {rok}"
    except (ValueError, IndexError):
        return str(miesiac)


def ostatni_dzien_miesiaca(d: date) -> date:
    return d.replace(day=calendar.monthrange(d.year, d.month)[1])


def poprzedni_miesiac(d: date) -> str:
    return (d.replace(day=1) - timedelta(days=1)).strftime("%Y-%m")


def zakres_miesiaca(miesiac: str) -> tuple[str, str]:
    rok, nr = (int(x) for x in miesiac.split("-"))
    poczatek = date(rok, nr, 1)
    return poczatek.isoformat(), ostatni_dzien_miesiaca(poczatek).isoformat()


def poczatek_tygodnia(d: date) -> date:
    return d - timedelta(days=d.weekday())


def minuty(godzina) -> int | None:
    m = re.match(r"^\s*(\d{1,2})[:.](\d{2})", str(godzina or ""))
    if not m:
        return None
    h, mi = int(m.group(1)), int(m.group(2))
    if h > 23 or mi > 59:
        return None
    return h * 60 + mi


def godzina_z_minut(wartosc: int) -> str:
    wartosc = max(0, min(int(wartosc), 24 * 60 - 1))
    return f"{wartosc // 60:02d}:{wartosc % 60:02d}"


def poprawna_godzina(tekst) -> str | None:
    m = minuty(tekst)
    return godzina_z_minut(m) if m is not None else None


def normalizuj_telefon(telefon) -> str:
    tekst = re.sub(r"[^\d+]", "", str(telefon or "").strip())
    if tekst.startswith("00"):
        tekst = "+" + tekst[2:]
    if tekst.startswith("+"):
        return "+" + re.sub(r"\D", "", tekst[1:])
    if len(tekst) == 9:
        return "+48" + tekst
    if len(tekst) == 11 and tekst.startswith("48"):
        return "+" + tekst
    return tekst


def czy_poprawny_telefon(telefon) -> bool:
    cyfry = re.sub(r"\D", "", normalizuj_telefon(telefon))
    return 9 <= len(cyfry) <= 15


def formatuj_telefon(telefon) -> str:
    if not telefon:
        return ""
    numer = normalizuj_telefon(telefon)
    if numer.startswith("+48") and len(numer) == 12:
        return f"{numer[3:6]} {numer[6:9]} {numer[9:]}"
    return numer


def maskuj_telefon(telefon) -> str:
    tekst = formatuj_telefon(telefon)
    if len(tekst) < 4:
        return tekst
    return re.sub(r"\d", "•", tekst[:-3]) + tekst[-3:]


def inicjaly(nazwa: str) -> str:
    czesci = [c for c in re.sub(r"\(.*?\)", "", nazwa or "").split() if c]
    if not czesci:
        return "?"
    if len(czesci) == 1:
        return czesci[0][:2].upper()
    return (czesci[0][0] + czesci[1][0]).upper()


def imie_z_nazwy(nazwa: str) -> str:
    czesci = re.sub(r"\(.*?\)", "", nazwa or "").split()
    return czesci[0] if czesci else ""


def domyslny_rodzaj_uslugi(nazwa) -> str:
    return RODZAJ_MESKA if "męsk" in str(nazwa or "").lower() else RODZAJ_DAMSKA


def hash_sekretu(sekret: str) -> str:
    sol = os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", str(sekret).strip().encode("utf-8"), sol, ITERACJE_PBKDF2)
    return f"pbkdf2_sha256${ITERACJE_PBKDF2}${sol.hex()}${dk.hex()}"


def sprawdz_sekret(sekret: str, zapisany: str | None) -> bool:
    if not zapisany:
        return False
    sekret = str(sekret or "").strip()
    try:
        if zapisany.startswith("pbkdf2_sha256$"):
            _, iteracje, sol, wynik = zapisany.split("$", 3)
            dk = hashlib.pbkdf2_hmac("sha256", sekret.encode("utf-8"), bytes.fromhex(sol), int(iteracje))
            return hmac.compare_digest(dk.hex(), wynik)
        return hmac.compare_digest(hashlib.sha256(sekret.encode("utf-8")).hexdigest(), zapisany)
    except (ValueError, TypeError):
        return False


def czy_poprawny_pin(pin) -> bool:
    pin = str(pin or "")
    return len(pin) == DLUGOSC_PIN and all(z in "0123456789" for z in pin)


def ocena_hasla(haslo: str) -> str | None:
    haslo = haslo or ""
    if len(haslo) < MIN_DLUGOSC_HASLA:
        return f"Hasło musi mieć co najmniej {MIN_DLUGOSC_HASLA} znaków."
    rodzaje = sum([
        any(z.islower() for z in haslo),
        any(z.isupper() for z in haslo),
        any(z.isdigit() for z in haslo),
        any(not z.isalnum() for z in haslo),
    ])
    if rodzaje < 2:
        return "Hasło musi łączyć co najmniej dwa rodzaje znaków: małe litery, wielkie litery, cyfry lub znaki specjalne."
    if len(set(haslo)) < 5:
        return "Hasło jest zbyt przewidywalne (za mało różnych znaków)."
    return None


def nowy_kod_odzyskiwania() -> tuple[str, str]:
    znaki = "".join(secrets.choice(ALFABET_KODU) for _ in range(16))
    return "-".join(znaki[i:i + 4] for i in range(0, 16, 4)), znaki


def oczysc_kod(kod: str) -> str:
    return re.sub(r"[^0-9A-Z]", "", str(kod or "").upper())


def link_sms(telefon, imie, data_wizyty, godzina, nazwa_salonu, typ_systemu) -> str:
    numer = normalizuj_telefon(telefon)
    d = date.fromisoformat(data_iso(data_wizyty))
    tresc = (
        f"Dzien dobry {imie}. Przypominamy o wizycie w salonie {nazwa_salonu} "
        f"{DNI_TYGODNIA_SMS[d.weekday()]} ({d.strftime('%d.%m')}) o godz. {godzina}. Do zobaczenia."
    )
    separator = "&" if typ_systemu == "iPhone" else "?"
    return f"sms:{numer}{separator}body={quote(tresc)}"


def bezpieczna_nazwa_pliku(tekst: str) -> str:
    return "".join(z if z.isalnum() or z in "-_" else "_" for z in str(tekst or "plik"))


_LICZBA_CSV = re.compile(r"-?\d+(?:[.,]\d+)?")


def komorka_csv(wartosc):
    """Tekst zaczynający się od =, +, -, @, tabulatora lub CR arkusz uznałby za formułę – dostaje apostrof."""
    if not isinstance(wartosc, str) or not wartosc or wartosc[0] not in "=+-@\t\r":
        return wartosc
    if _LICZBA_CSV.fullmatch(wartosc):
        return wartosc
    return "'" + wartosc
