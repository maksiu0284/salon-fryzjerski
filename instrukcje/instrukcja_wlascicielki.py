from wspolne import KATALOG, h1, h2, obraz, obrazy_obok, p, punkty, ramka, tabela, zbuduj


def L(plik, podpis, wys=900):
    return obraz(plik, 172, podpis, (0, 0, 1440, wys), max_wys_mm=118)


T = []
T += [
    ramka(
        "• Codziennie: kalendarz i rozliczenia robią fryzjerki na telefonach. Ty sprawdzasz <b>Finanse › Kasa dnia</b>.<br/>"
        "• Ostatniego dnia miesiąca, po zamknięciu salonu według grafiku: <b>Więcej › Podsumuj miesiąc</b>. "
        "Jeśli zapomnisz, program zrobi to sam 1. dnia następnego miesiąca.<br/>"
        "• Przed podsumowaniem dopisz premie, dodatki i potrącenia fryzjerek (Podsumowanie miesiąca › Składniki wynagrodzeń).<br/>"
        "• Dostawy przyjmuj w <b>Magazynie</b> – ręcznie albo z faktury KSeF (plik XML).<br/>"
        "• Raz na jakiś czas skopiuj kopie zapasowe poza laptop (pendrive).",
        tytul="Najważniejsze w skrócie",
    )
]

T += h1("1. Dwa poziomy dostępu")
T += [
    p("<b>PIN właścicielki</b> (jak fryzjerki – profil i PIN) wystarcza do codziennej pracy: kalendarz wszystkich fryzjerek, "
      "rozliczanie dowolnej wizyty z dzisiaj, poprawianie dzisiejszych rozliczeń, klienci, podgląd Magazynu."),
    p("<b>Tryb administratora</b> (PIN i hasło administratora, 30 minut lub do wyłączenia) dodaje wszystko pozostałe: "
      "Finanse, sumy płatności (gotówka, karta, BLIK), poprawianie wizyt z całego bieżącego miesiąca, rozliczanie z inną datą, "
      "Grafik, Kadrę i cennik, dostawy i faktury w Magazynie, RODO, Ustawienia, Bezpieczeństwo i Kopie. Włączasz go w menu "
      "<b>Tryb administratora</b> albo program sam poprosi o hasło przy wejściu w taką część. Na górze ekranu widać pasek "
      "„Tryb administratora · zostało … min” z przyciskiem <b>Zakończ</b>."),
    p("Tryb administratora działa także z telefonu i przez internet, ale jest przygotowany głównie pod laptop – "
      "tam jest wygodniej."),
    obraz("t_wiecej_wlascicielka.png", 70, "Więcej – widok właścicielki na telefonie", (0, 0, 780, 1690), max_wys_mm=120),
    ramka("Hasło administratora: co najmniej 12 znaków i dwa rodzaje znaków (np. litery i cyfry). Gdy je zapomnisz, użyj kodu odzyskiwania z kartki "
          "(„Nie pamiętam hasła administratora” na ekranie logowania). Bez hasła i kodu nie da się zmienić ustawień – "
          "przechowuj kartkę w bezpiecznym miejscu.", "uwaga"),
]

T += h1("2. Kalendarz na laptopie")
T += [
    L("l_kalendarz.png", "Kalendarz w recepcji: kolumny fryzjerek, panel szczegółów po prawej"),
    punkty([
        "Każda fryzjerka ma swoją kolumnę i kolor. Kliknij rezerwację, aby zobaczyć szczegóły w panelu obok.",
        "Kolizje są oznaczone, ale nie blokują zapisu. Rezerwacje można edytować, usuwać (pomyłka / klient odwołał) "
        "i oznaczać „Nie przyszła”.",
        "Wyszukiwarka u góry podpowiada wyniki już w trakcie pisania (telefon, imię, nazwisko, także bez polskich znaków).",
        "Kropki w małym kalendarzu miesiąca pokazują kolorami fryzjerek, kto ma wizyty danego dnia.",
        "<b>Przenieś</b> w szczegółach rezerwacji zmienia tylko dzień, godzinę lub fryzjerkę.",
        "Poprawianie rozliczonych wizyt: fryzjerka – tylko swoje z dzisiaj; Ty z PIN-em – wszystkie z dzisiaj; "
        "w trybie administratora – wszystkie z bieżącego miesiąca. Na liście <b>Rozliczone</b> filtrujesz wizyty po fryzjerce. "
        "Każda zmiana trafia do historii z datą, osobą i treścią.",
    ]),
]

T += h1("3. Podsumowanie miesiąca i wynagrodzenia")
T += [
    L("l_miesiac.png", "Podsumowanie miesiąca: wynik salonu, płatności, wynagrodzenia, składniki"),
    punkty([
        "<b>Kiedy:</b> przycisk <b>Podsumuj miesiąc</b> pojawia się ostatniego dnia miesiąca dopiero po zamknięciu salonu "
        "według grafiku – czyli po najpóźniejszej godzinie pracy kogokolwiek z zespołu tego dnia. Gdy grafiku na ten dzień "
        "nie ma, liczy się godzina zamknięcia z Ustawień salonu; gdy wszyscy mają wolne – przycisk jest dostępny od rana.",
        "<b>Automatycznie:</b> jeśli nie podsumujesz miesiąca, program zrobi to sam przy pierwszym uruchomieniu 1. dnia "
        "następnego miesiąca (lub później). Na liście widać sposób: ręczne lub automatyczne.",
        "<b>Podgląd bieżącego miesiąca</b> możesz otworzyć w każdej chwili – nic nie zapisuje.",
        "<b>Przelicz ponownie</b> tworzy nową wersję, gdy coś poprawisz po podsumowaniu (numer wersji rośnie, a w historii zmian zostaje wpis z datą i osobą).",
        "<b>PDF i CSV</b> – przyciski na górze podsumowania (np. dla biura rachunkowego).",
    ]),
]
T += h2("Wynagrodzenie fryzjerki")
T += [
    *tabela(["Składnik", "Skąd się bierze"], [
        ["Podstawa", "Stała kwota miesięczna z Kadry (może być 0)."],
        ["Prowizja od usług", "Procent od usług damskich i męskich – stawki w Kadrze."],
        ["Prowizja od sprzedaży", "Procent od sprzedanych produktów: od ceny sprzedaży albo od marży (Ustawienia salonu)."],
        ["Dodatki", "Premie, nadgodziny itp. – dopisujesz w podsumowaniu miesiąca."],
        ["Potrącenia", "Zaliczki, kary itp. – dopisujesz w podsumowaniu miesiąca."],
        ["Do wypłaty", "Podstawa + prowizje + dodatki − potrącenia."],
    ], [1.3, 3]),
    p("Program nie oblicza podatków ani składek – kwoty są do rozliczenia z biurem rachunkowym."),
]

T += h1("4. Finanse")
T += [
    L("l_finanse_kasa.png", "Kasa dnia: wizyty i sumy płatności"),
    punkty([
        "<b>Kasa dnia</b> – wizyty dnia i sumy: gotówka, karta, BLIK (strzałkami zmieniasz dzień).",
        "<b>Koszty</b> – czynsz, media, faktury; przy płatniku VAT wpisujesz kwotę brutto, program liczy netto.",
        "<b>Raport</b> – dowolny okres od–do.",
        "<b>Usługi</b> – opłacalność: przychód, materiały, prowizje, zysk na godzinę, marża.",
        "<b>Miesiące</b> – lista podsumowań z PDF i CSV.",
    ]),
]
T += h2("VAT i metoda prowizji")
T += [
    p("W <b>Ustawieniach salonu</b> zaznacz <b>Salon jest płatnikiem VAT</b>, jeśli tak jest (domyślnie wyłączone). "
      "Wtedy koszty materiałów, faktur i marża liczone są netto, a podsumowanie i PDF pokazują użyty tryb. "
      "Podajesz też miesiąc, od którego zmiana obowiązuje."),
    p("Tak samo wybierasz metodę prowizji od sprzedaży (od ceny sprzedaży lub od marży) i miesiąc, od którego obowiązuje. "
      "Wcześniejsze miesiące liczą się dotychczasową metodą."),
]

T += h1("5. Magazyn")
T += [
    L("l_magazyn.png", "Stany magazynu: niski stan wyróżniony"),
    punkty([
        "<b>Stany</b> – produkty, jednostki (g, ml, szt.), stan minimalny. Kliknij produkt, aby zobaczyć partie i ruchy "
        "lub poprawić stan po inwentaryzacji.",
        "<b>Dostawa</b> – ręczne przyjęcie: liczba opakowań × pojemność, cena netto lub brutto, opcjonalnie od razu jako koszt.",
        "<b>Zamówienie</b> – lista produktów poniżej minimum do skopiowania lub pobrania jako tekst.",
        "<b>Hurtownie</b> i <b>Import</b> (wiele produktów naraz z tekstu).",
        "Materiały zużywane są metodą FIFO – najpierw najstarsze partie po ich cenie zakupu.",
    ]),
]
T += h2("Faktura z KSeF (plik XML)", True)
T += [
    L("l_magazyn_ksef.png", "Przyjęcie faktury z KSeF"),
    punkty([
        "Pobierz fakturę w formacie XML z Aplikacji Podatnika KSeF (lub od hurtowni) i wybierz ją w zakładce <b>KSeF</b>.",
        "Program pokaże pozycje. Przy każdej wybierz produkt z magazynu albo „pomiń” (np. transport). "
        "Propozycje programu musisz wybrać sama – przyjmowane bez pytania są tylko dopasowania zapamiętane wcześniej.",
        "<b>Przelicznik</b>: ile jednostek magazynu to 1 sztuka z faktury (np. tuba 60 g przy stanie w gramach → 60).",
        "Zaznacz <b>Zapamiętaj</b>, aby przy następnej fakturze tego dostawcy pozycja przypisała się sama.",
        "<b>Przyjmij</b> – towar trafia na stan, a faktura do kosztów. Tej samej faktury nie da się przyjąć dwa razy.",
        "Korekty faktur zmniejszają stan o ujemne ilości.",
    ], numerowane=True),
]

T += h1("6. Grafik, kadra i cennik")
T += [
    L("l_grafik.png", "Grafik: zaznacz dni, wybierz osoby i godziny", 1100),
    punkty([
        "Zaznacz dni w kalendarzu (także w kolejnych miesiącach – wybór zostaje przy zmianie miesiąca). Szybkie przyciski: "
        "Pn–Pt, Soboty, Cały miesiąc.",
        "Wybierz osoby, godziny od–do albo <b>Dzień wolny / urlop</b> i kliknij <b>Zapisz</b>. <b>Usuń wpisy</b> czyści grafik "
        "zaznaczonych dni.",
        "Grafik decyduje o godzinie, po której pojawi się przycisk podsumowania miesiąca.",
    ]),
    p("Grafik, fryzjerki i cennik uzupełniasz po kreatorze salonu – każdy z tych kroków można zrobić później."),
    p("<b>Kadra</b>: dodawanie pracowników, zmiana PIN-u, podstawy i stawek prowizji. <b>Cennik</b>: do kilkudziesięciu usług "
      "z kategorią, rodzajem (damska/męska), ceną i czasem – fryzjerki wybierają je z listy."),
]

T += h1("7. Klienci i RODO")
T += [
    L("l_rodo.png", "RODO: klauzula, formularz zgód, nieaktywni klienci", 1100),
    punkty([
        "Uzupełnij dane administratora (firma, adres, NIP, kontakt) w <b>Ustawieniach salonu</b> – trafią do klauzuli.",
        "Wydrukuj <b>klauzulę informacyjną</b> i <b>formularz zgód</b> (pusty albo z danymi klienta – z karty klienta).",
        "Zgody: przypomnienia SMS, SMS z ofertami, zdjęcia, informacje o zdrowiu. Każda zmiana zapisuje się w historii.",
        "Na karcie klienta: <b>Pobierz dane klienta</b> (ZIP z PDF, CSV i zdjęciami) – gdy klient poprosi o swoje dane; "
        "<b>Usuń dane osobowe</b> – wizyty zostają w rozliczeniach bez imienia, nazwiska i telefonu.",
        "<b>Nieaktywni</b> – klienci bez wizyty dłużej niż okres przechowywania (domyślnie 3 lata) do usunięcia jednym przyciskiem.",
        "Opcja <b>Ukrywaj numery na listach dla fryzjerek</b> pokazuje na listach tylko trzy ostatnie cyfry.",
        "Klient anonimowy – wizyta bez danych osobowych (np. ktoś „z ulicy”, kto nie chce ich podać).",
    ]),
]

T += h1("8. Bezpieczeństwo i dostęp")
T += [
    L("l_bezpieczenstwo.png", "Bezpieczeństwo i dostęp", 1200),
    punkty([
        "Zmiana hasła administratora i nowy kod odzyskiwania (z kartką PDF do wydruku – można ją pobrać tylko raz).",
        "Odblokowanie profili zablokowanych po 5 błędnych PIN-ach i dziennik logowań.",
        "<b>Udostępnianie</b>: HTTPS z certyfikatem salonu (Wi-Fi, VPN, internet), za serwerem pośredniczącym (Caddy, nginx, "
        "tunel) albo HTTP bez szyfrowania (tylko do rozwiązywania problemów). O tym, czy i jak program jest dostępny z "
        "internetu, decydujesz Ty – szczegóły w Instrukcji instalacji.",
        "Adresy programu z dużymi kodami QR (przycisk <b>Powiększ</b> pokazuje kod na cały ekran) i plik certyfikatu "
        "salonu do pobrania. Gdy komputer ma kilka kart sieciowych, wybierz adres dla telefonów (Wi-Fi lub kabel).",
        "<b>Sprawdź połączenie</b> – test, czy program odpowiada pod adresem sieci lokalnej, z podpowiedzią o zaporze.",
        "Kody QR do podłączenia telefonu są też na ekranie logowania na laptopie (<b>Podłącz telefon</b>).",
    ]),
]

T += h1("9. Kopie zapasowe")
T += [
    L("l_kopie.png", "Kopie zapasowe"),
    punkty([
        "Kopia (ZIP) zawiera bazę, zdjęcia i ustawienia udostępniania. Harmonogram: codziennie, co tydzień lub wyłączone; "
        "program trzyma wybraną liczbę ostatnich kopii.",
        "<b>Zrób kopię teraz</b> – np. przed większymi zmianami.",
        "<b>Przywróć z kopii</b>: wybierz plik i wpisz PRZYWRÓĆ. Program najpierw sam zapisze kopię bieżącego stanu.",
        "Ustaw folder kopii na pendrive lub dysk sieciowy albo regularnie kopiuj pliki poza laptop.",
    ]),
]

T += h1("10. Najczęstsze pytania")
T += tabela(["Sytuacja", "Co zrobić"], [
    ["Nie widzę przycisku podsumowania", "Pojawi się ostatniego dnia miesiąca po zamknięciu salonu według grafiku. "
                                         "Godzinę widać w Więcej i w Finansach."],
    ["Poprawiłam wizytę po podsumowaniu", "Otwórz podsumowanie i kliknij Przelicz ponownie."],
    ["Fryzjerka zapomniała PIN-u", "Kadra › pracownik › nowy PIN."],
    ["Zapomniałam hasła administratora", "Ekran logowania › Nie pamiętam hasła administratora › kod z kartki."],
    ["Nowy telefon w salonie", "Bezpieczeństwo i dostęp › kod QR certyfikatu, potem kod QR aplikacji."],
    ["Laptop się zepsuł", "Zainstaluj program na nowym komputerze i przywróć ostatnią kopię."],
    ["Program działa nie tak, jak powinien", "Ustawienia salonu › Zgłoś błąd › Pobierz plik zgłoszenia i wyślij go autorowi "
                                              "(plik nie zawiera danych klientów)."],
    ["Chcę wesprzeć projekt", "Więcej › O programie › Wesprzyj projekt (dobrowolnie) – GitHub Sponsors."],
], [1.5, 2.8])

zbuduj(KATALOG / "Instrukcja_wlascicielki_Salon_Fryzjerski.pdf", "Instrukcja dla właścicielki salonu",
       "Podsumowanie miesiąca, wynagrodzenia, finanse, VAT, magazyn i KSeF, grafik, kadra, RODO, bezpieczeństwo i kopie",
       "właścicielka salonu (administrator programu)", T)
print("ok")
