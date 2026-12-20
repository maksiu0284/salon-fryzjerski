from fpdf import FPDF
from fpdf.enums import XPos, YPos

from .. import NAZWA_PROGRAMU, WERSJA
from ..konfiguracja import KATALOG_STATYCZNY
from ..narzedzia import data_pl, formatuj_telefon, teraz, zl

CZCIONKI = KATALOG_STATYCZNY / "czcionki"
ZIELONY = (79, 116, 97)
SZARY = (95, 90, 82)
LINIA = (207, 198, 184)
TLO = (239, 233, 223)


class Dokument(FPDF):
    def __init__(self, tytul: str, salon: str, poziomo: bool = False):
        super().__init__(orientation="L" if poziomo else "P", unit="mm", format="A4")
        self.tytul, self.salon = tytul, salon
        self.add_font("Roboto", "", str(CZCIONKI / "Roboto-Regular.ttf"))
        self.add_font("Roboto", "B", str(CZCIONKI / "Roboto-Bold.ttf"))
        self.add_font("Roboto", "I", str(CZCIONKI / "Roboto-Medium.ttf"))
        self.set_auto_page_break(True, 18)
        self.set_margins(16, 16, 16)
        self.set_title(tytul)
        self.set_author(salon)
        self.set_creator(f"{NAZWA_PROGRAMU} {WERSJA}")
        self.add_page()

    def header(self):
        self.set_font("Roboto", "B", 9)
        self.set_text_color(*SZARY)
        self.cell(0, 5, self.salon, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_draw_color(*LINIA)
        self.line(self.l_margin, self.get_y() + 1, self.w - self.r_margin, self.get_y() + 1)
        self.ln(4)
        self.set_text_color(0, 0, 0)

    def footer(self):
        self.set_y(-12)
        self.set_font("Roboto", "", 8)
        self.set_text_color(*SZARY)
        self.cell(0, 5, f"{self.tytul} · wygenerowano {teraz().strftime('%d.%m.%Y %H:%M')} · {NAZWA_PROGRAMU} {WERSJA}",
                  align="L")
        self.cell(0, 5, f"Strona {self.page_no()}/{{nb}}", align="R")

    def tytul_dokumentu(self, tekst: str, podtytul: str = ""):
        self.set_font("Roboto", "B", 18)
        self.set_text_color(*ZIELONY)
        self.multi_cell(0, 9, tekst, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_text_color(0, 0, 0)
        if podtytul:
            self.set_font("Roboto", "", 10)
            self.set_text_color(*SZARY)
            self.multi_cell(0, 5, podtytul, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            self.set_text_color(0, 0, 0)
        self.ln(3)

    def sekcja(self, tekst: str):
        if self.get_y() > self.h - 40:
            self.add_page()
        self.ln(2)
        self.set_font("Roboto", "B", 12.5)
        self.set_text_color(*ZIELONY)
        self.cell(0, 7, tekst, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_text_color(0, 0, 0)
        self.ln(1)

    def akapit(self, tekst: str, rozmiar: float = 10.5, odstep: float = 2):
        self.set_font("Roboto", "", rozmiar)
        self.multi_cell(0, rozmiar * 0.5, tekst, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(odstep)

    def para(self, nazwa: str, wartosc: str, gruba: bool = False):
        self.set_font("Roboto", "B" if gruba else "", 10.5)
        szer = self.w - self.l_margin - self.r_margin
        self.cell(szer * 0.62, 6.2, nazwa)
        self.cell(szer * 0.38, 6.2, wartosc, align="R", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_draw_color(*TLO)
        self.line(self.l_margin, self.get_y(), self.w - self.r_margin, self.get_y())

    def tabela(self, naglowki: list[str], wiersze: list[list[str]], szerokosci: list[float],
               do_prawej: set[int] | None = None, rozmiar: float = 9):
        do_prawej = do_prawej or set()
        szer = self.w - self.l_margin - self.r_margin
        kol = [szer * s / sum(szerokosci) for s in szerokosci]

        def naglowek():
            self.set_font("Roboto", "B", rozmiar)
            self.set_fill_color(*TLO)
            for i, n in enumerate(naglowki):
                self.cell(kol[i], 7, n, fill=True, align="R" if i in do_prawej else "L")
            self.ln(7)

        naglowek()
        self.set_font("Roboto", "", rozmiar)
        for w in wiersze:
            if self.get_y() > self.h - 24:
                self.add_page()
                naglowek()
                self.set_font("Roboto", "", rozmiar)
            wysokosc = 6
            for i, tekst in enumerate(w):
                linie = self.multi_cell(kol[i], 5, str(tekst), dry_run=True, output="LINES")
                wysokosc = max(wysokosc, 5 * len(linie) + 1)
            y, x = self.get_y(), self.l_margin
            for i, tekst in enumerate(w):
                self.set_xy(x, y + 0.5)
                self.multi_cell(kol[i], 5, str(tekst), align="R" if i in do_prawej else "L")
                x += kol[i]
            self.set_xy(self.l_margin, y + wysokosc)
            self.set_draw_color(*TLO)
            self.line(self.l_margin, self.get_y(), self.w - self.r_margin, self.get_y())

    def zapisz(self) -> bytes:
        self.alias_nb_pages()
        return bytes(self.output())


def raport_miesiaca(r: dict, salon: str, zamkniecie: dict | None = None) -> bytes:
    d = Dokument(f"Podsumowanie – {r['Nazwa miesiąca']}", salon)
    stan = (f"Podsumowano {zamkniecie['data_zamkniecia'][:16]} · {zamkniecie['sposob']} · wersja {zamkniecie['wersja']}"
            if zamkniecie else "Podgląd – miesiąc nie jest jeszcze podsumowany")
    d.tytul_dokumentu(f"Podsumowanie miesiąca – {r['Nazwa miesiąca']}", f"Okres {data_pl(r['Od'])} – {data_pl(r['Do'])}. {stan}.")
    d.set_fill_color(*TLO)
    d.set_font("Roboto", "B", 10)
    d.multi_cell(0, 5.5, f"Model rozliczeń: {r['Tryb VAT']}\nProwizja od sprzedaży: {r['Metoda prowizji od sprzedaży']}.",
                 fill=True, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    d.ln(2)
    s = r["Salon"]
    d.sekcja("Salon")
    for k in ("Przychód damskie", "Przychód męskie", "Przychód sprzedaż"):
        d.para(k, zl(s[k]))
    d.para("Przychód razem", zl(s["Przychód brutto"]), True)
    for k in ("Wynagrodzenia razem", "Zakupy materiałów (faktury)", "Koszty stałe"):
        d.para(k, zl(s[k]))
    d.para("Zysk", zl(s["Wynik salonu"]), True)
    d.para("Rentowność", f"{s['Rentowność (%)']} %".replace(".", ","))
    d.para("Liczba wizyt (w tym anonimowe)", f"{s['Liczba wizyt']} ({s['Wizyty anonimowe']})")
    d.para("Godziny pracy", f"{s['Godziny pracy']} h".replace(".", ","))
    d.para("Przychód na godzinę", zl(s["Przychód / h"]))
    d.para("Zużycie materiałów wg wizyt (FIFO)", zl(s["Zużycie materiałów (wg wizyt)"]))
    d.para("Koszt sprzedanych produktów (FIFO)", zl(s["Koszt sprzedanych produktów (FIFO)"]))
    d.para("Marża na sprzedaży", zl(s["Marża na sprzedaży"]))
    d.sekcja("Płatności")
    for k, v in r["Płatności"].items():
        d.para("BLIK" if k == "Blik" else k, zl(v))
    d.sekcja("Wynagrodzenia")
    d.tabela(["Pracownik", "Wizyty", "Obrót", "Podstawa", "Prowizja", "Dodatki", "Potrącenia", "Pensja należna"],
             [[p["Fryzjer"].replace(" (Właściciel)", ""), str(p["Liczba wizyt"]), zl(p["Łączny obrót"]), zl(p["Podstawa"]),
               zl(p["Prowizja razem"]), zl(p["Dodatki"]), zl(p["Potrącenia"]), zl(p["Do wypłaty"])]
              for p in r["Pracownicy"]],
             [26, 9, 15, 14, 14, 13, 14, 16], {1, 2, 3, 4, 5, 6, 7}, 8.5)
    if any("Zaliczki" in p for p in r["Pracownicy"]):
        d.sekcja("Rozrachunki na moment wygenerowania raportu")
        d.tabela(["Pracownik","Pensja","Zaliczki","Wypłacono","Pozostało"],
                 [[p["Fryzjer"],zl(p["Należna pensja"]),zl(p["Zaliczki"]),zl(p["Wypłacono"]),zl(p["Pozostało do wypłaty"])]
                  for p in r["Pracownicy"]], [38,20,20,20,23], {1,2,3,4},8.5)
    if r["Koszty stałe wg kategorii"]:
        d.sekcja("Koszty wg kategorii")
        for k, v in r["Koszty stałe wg kategorii"].items():
            d.para(k, zl(v))
    if r["Usługi"]:
        d.sekcja("Opłacalność usług")
        d.tabela(["Usługa", "Liczba", "Przychód", "Materiały", "Zysk pełny", "Zysk / h"],
                 [[u["Usługa"], str(u["Liczba wykonań"]), zl(u["Przychód"]), zl(u["Koszt materiałów"]),
                   zl(u["Zysk pełny"]), zl(u["Zysk salonu / h"])] for u in r["Usługi"]],
                 [34, 9, 14, 14, 14, 13], {1, 2, 3, 4, 5}, 8.5)
    d.sekcja("Metoda wyliczenia")
    d.akapit(r["Metoda"], 9)
    return d.zapisz()


def kod_odzyskiwania(kod: str, salon: str) -> bytes:
    d = Dokument("Kod odzyskiwania hasła administratora", salon)
    d.tytul_dokumentu("Kod odzyskiwania hasła administratora", f"Utworzono {teraz().strftime('%d.%m.%Y %H:%M')}")
    d.akapit("Ten kod pozwala ustawić nowe hasło administratora, gdy dotychczasowe zostanie zapomniane. "
             "Wydrukuj tę kartkę i schowaj ją w bezpiecznym miejscu poza salonem komputerowym (np. w domu, w sejfie). "
             "Nie zapisuj kodu w telefonie ani na laptopie salonu.")
    d.ln(4)
    d.set_font("Roboto", "B", 26)
    d.set_fill_color(*TLO)
    d.cell(0, 22, kod, align="C", fill=True, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    d.ln(6)
    d.akapit("Jak użyć: na ekranie logowania wybierz „Nie pamiętam hasła administratora”, wpisz kod i dwa razy nowe hasło. "
             "Po użyciu program pokaże nowy kod – stary przestanie działać. Utworzenie nowego kodu w ustawieniach "
             "bezpieczeństwa także unieważnia poprzedni.")
    return d.zapisz()


def klauzula_informacyjna(sekcje: list[tuple[str, str]], salon: str) -> bytes:
    d = Dokument("Klauzula informacyjna RODO", salon)
    d.tytul_dokumentu("Informacja o przetwarzaniu danych osobowych",
                      "Art. 13 rozporządzenia Parlamentu Europejskiego i Rady (UE) 2016/679 (RODO)")
    for tytul, tresc in sekcje:
        d.sekcja(tytul)
        d.akapit(tresc)
    return d.zapisz()


def formularz_zgod(zgody: dict, salon: str, klient: dict | None = None) -> bytes:
    d = Dokument("Zgody klienta", salon)
    d.tytul_dokumentu("Oświadczenie klienta – zgody", "Zaznacz wybrane zgody i podpisz. Każdą zgodę możesz wycofać w dowolnym momencie.")
    imie = f"{klient['imie']} {klient['nazwisko']}".strip() if klient else ""
    tel = formatuj_telefon(klient["telefon"]) if klient else ""
    d.set_font("Roboto", "", 11)
    d.cell(0, 9, f"Imię i nazwisko: {imie or '.' * 70}", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    d.cell(0, 9, f"Telefon: {tel or '.' * 40}", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    d.ln(3)
    for kolumna, nazwa, tresc in zgody.values():
        if d.get_y() > d.h - 45:
            d.add_page()
        y = d.get_y()
        d.set_draw_color(*SZARY)
        d.rect(d.l_margin, y + 1, 5, 5)
        d.set_x(d.l_margin + 8)
        d.set_font("Roboto", "B", 11)
        d.multi_cell(0, 6, nazwa, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        d.set_x(d.l_margin + 8)
        d.set_font("Roboto", "", 10)
        d.multi_cell(0, 5, tresc, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        d.ln(3)
    d.ln(10)
    d.set_font("Roboto", "", 10)
    d.cell(80, 6, "." * 50)
    d.cell(0, 6, "." * 60, align="R", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    d.cell(80, 5, "data")
    d.cell(0, 5, "podpis klienta", align="R", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    d.ln(6)
    d.akapit("Informację o przetwarzaniu danych osobowych (klauzulę RODO) klient otrzymał do wglądu w salonie.", 9)
    return d.zapisz()


def dane_klienta(dane: dict, salon: str) -> bytes:
    k = dane["Klient"]
    d = Dokument("Dane osobowe klienta", salon)
    d.tytul_dokumentu(f"Dane osobowe – {k['Imię']} {k['Nazwisko']}".strip(),
                      f"Kopia danych (art. 15 RODO), wygenerowano {dane['Wygenerowano'][:16]}")
    d.sekcja("Dane")
    for klucz in ("Imię", "Nazwisko", "Telefon", "Notatka", "Informacje o zdrowiu", "Dodano"):
        d.para(klucz, str(k.get(klucz) or "—"))
    d.sekcja("Zgody")
    for nazwa, wartosc in k["Zgody"].items():
        d.para(nazwa, wartosc)
    d.sekcja("Wizyty")
    d.tabela(["Data", "Usługi", "Fryzjerka", "Kwota"],
             [[data_pl(w["data"]), w["uslugi"] or "Sprzedaż produktów", (w["fryzjerka"] or "").replace(" (Właściciel)", ""),
               zl(w["kwota"])] for w in dane["Wizyty"]] or [["—", "Brak wizyt", "", ""]], [14, 44, 22, 14], {3})
    d.sekcja("Rezerwacje")
    d.tabela(["Data", "Godzina", "Usługi", "Status"],
             [[data_pl(r["data"]), r["godzina"], r["uslugi"] or "", r["status"]] for r in dane["Rezerwacje"]]
             or [["—", "", "Brak rezerwacji", ""]], [14, 10, 50, 18])
    if dane["Historia zgód"]:
        d.sekcja("Historia zgód")
        d.tabela(["Kiedy", "Zgoda", "Decyzja", "Sposób"],
                 [[z["czas"][:16], z["rodzaj"], z["wartosc"], z["sposob"]] for z in dane["Historia zgód"]],
                 [18, 30, 14, 22])
    a = dane["Administrator"]
    d.sekcja("Administrator danych")
    d.akapit(", ".join(x for x in (a["nazwa"], a["adres"], f"NIP {a['nip']}" if a["nip"] else "", a["kontakt"]) if x))
    return d.zapisz()
