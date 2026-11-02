from wspolne import KATALOG, h1, h2, obrazy_obok, p, punkty, ramka, tabela, zbuduj

T = []
T += [
    ramka(
        "1. Otwórz aplikację ikoną na telefonie, dotknij swojego imienia i wpisz PIN.<br/>"
        "2. W <b>Kalendarzu</b> dodajesz i zmieniasz rezerwacje, wysyłasz przypomnienia SMS.<br/>"
        "3. Po wizycie dotknij <b>Rozlicz</b>: usługi z listy, materiały, sprzedaż, płatność – <b>Zapisz rozliczenie</b>.<br/>"
        "4. Swoje dzisiejsze rozliczenia możesz poprawić do końca dnia.<br/>"
        "5. Po pracy: <b>Więcej › Wyloguj</b>.",
        tytul="Dzień pracy w 5 krokach",
    )
]

T += h1("1. Pierwsze uruchomienie na telefonie")
T += [
    p("Program działa na laptopie w recepcji. Telefon łączy się z nim przez Wi-Fi salonu (albo przez internet, jeśli "
      "właścicielka to włączyła). Połączenie jest szyfrowane, dlatego raz instalujesz na telefonie <b>certyfikat salonu</b>, "
      "a potem dodajesz aplikację do ekranu głównego."),
    obrazy_obok([("t_certyfikat.png", "Strona certyfikatu salonu", (0, 0, 780, 1700)),
                 ("t_logowanie.png", "Logowanie – wybór osoby", None)], 95),
]
T += h2("Krok 1: certyfikat salonu (tylko raz)")
T += [
    punkty([
        "Połącz telefon z Wi-Fi salonu i zeskanuj kod QR „Instalacja certyfikatu na telefonie”, który właścicielka pokaże "
        "na laptopie (Więcej › Bezpieczeństwo i dostęp). Adres zaczyna się od <b>http://</b> i kończy na <b>:8502</b>.",
        "Dotknij <b>Pobierz certyfikat salonu</b>.",
        "<b>Android:</b> Ustawienia › wpisz w wyszukiwarce <b>certyfikat</b> › Zainstaluj certyfikat › <b>Certyfikat CA</b> › "
        "Zainstaluj mimo to › wybierz plik <b>certyfikat-salonu.crt</b>. Telefon musi mieć blokadę ekranu.",
        "<b>iPhone:</b> pobierz w Safari (Zezwól) › Ustawienia › <b>Pobrano profil</b> › Instaluj › potem Ustawienia › Ogólne › "
        "To urządzenie › <b>Ustawienia zaufania certyfikatów</b> › włącz certyfikat salonu.",
    ], numerowane=True),
]
T += h2("Krok 2: ikona aplikacji")
T += [
    punkty([
        "Na stronie certyfikatu dotknij <b>Otwórz aplikację salonu</b> (adres https://…:8501).",
        "<b>Samsung / Android (Chrome):</b> menu z trzema kropkami w prawym górnym rogu › <b>Dodaj do ekranu głównego</b> "
        "(albo <b>Zainstaluj aplikację</b>) › <b>Zainstaluj</b> lub <b>Dodaj</b>. Ikona pojawi się na ekranie głównym; jeśli jej "
        "nie widać, przesuń ekran albo poszukaj w szufladzie aplikacji.",
        "<b>iPhone (Safari):</b> Udostępnij › <b>Do ekranu początkowego</b>.",
        "Od teraz otwierasz program ikoną, jak każdą aplikację.",
    ], numerowane=True),
    ramka("Jeśli telefon pokazuje „Połączenie nie jest prywatne”, certyfikat nie jest zainstalowany – wróć do kroku 1. "
          "Program działa tylko wtedy, gdy laptop w recepcji jest włączony.", "uwaga"),
]

T += h1("2. Logowanie i wygląd")
T += [
    obrazy_obok([("t_pin.png", "Wpisywanie PIN-u", None), ("t_wiecej_fryzjerka.png", "Więcej: wygląd i wylogowanie", None)], 95),
    punkty([
        "Dotknij swojego imienia i wpisz 6-cyfrowy PIN. Po 5 błędnych próbach profil blokuje się na 15 minut "
        "(właścicielka może go odblokować).",
        "Program sam wyloguje Cię po czasie bezczynności ustawionym przez właścicielkę.",
        "W <b>Więcej › Wygląd</b> wybierasz tryb <b>Jasny</b>, <b>Ciemny</b> albo <b>Auto</b> (tak jak w telefonie).",
    ]),
]

T += h1("3. Kalendarz")
T += [
    obrazy_obok([("t_kalendarz.png", "Mój dzień", None), ("t_szczegoly.png", "Szczegóły rezerwacji", None)], 95),
    punkty([
        "U góry wybierasz dzień tygodnia, strzałkami zmieniasz tydzień. <b>Mój dzień</b> pokazuje Twoje wizyty, "
        "<b>Cały salon</b> – wszystkich fryzjerek.",
        "Godziny pracy z grafiku widać przy dacie. Dzień wolny jest wyraźnie oznaczony.",
        "Kolorowe <b>kropki</b> pod dniami tygodnia pokazują, kto ma tego dnia wizyty (w widoku Mój dzień – tylko Twoje).",
        "Dotknij rezerwacji, aby zobaczyć szczegóły: telefon (Zadzwoń), <b>SMS</b> z przypomnieniem, <b>Rozlicz wizytę</b>, "
        "<b>Edytuj</b>, <b>Przenieś</b> (inny dzień, godzina lub fryzjerka bez zmiany reszty), <b>Nie przyszła</b>, "
        "<b>Usuń rezerwację</b>.",
        "Po każdym zapisie u góry ekranu na chwilę pojawia się potwierdzenie, np. „Zapisano rezerwację: 2 listopada, 9:30”.",
        "Znaczek <b>Kolizja</b> oznacza, że wizyty nakładają się w czasie. Program ostrzega, ale pozwala zapisać.",
        "Ostrzeżenie o nieobecnościach pokazuje, że klient wcześniej nie przyszedł na wizytę.",
    ]),
]
T += h2("Nowa rezerwacja", True)
T += [
    obrazy_obok([("t_nowa.png", "Nowa rezerwacja – wybrane usługi jako kafelki", None),
                 ("t_godziny.png", "Lista godzin – wolne terminy i co 5 minut", None)], 95),
    punkty([
        "Dotknij <b>+ Nowa wizyta</b> (albo wolnej godziny w kalendarzu).",
        "Wpisz telefon – program podpowie klienta i uzupełni imię i nazwisko. Podpowiedzi pojawiają się także przy "
        "wpisywaniu imienia lub nazwiska (można pisać bez polskich znaków, np. „zolkiewska”).",
        "<b>Godzina:</b> dotknij pola – rozwinie się lista: najpierw najbliższe wolne terminy wybranej fryzjerki, niżej "
        "wszystkie godziny co 5 minut. Inną godzinę (np. 9:40) wpisz ręcznie.",
        "<b>Usługi:</b> dotknij pola „Dodaj usługę” i wpisz początek nazwy albo wybierz z listy (najczęstsze są na górze). "
        "Po wyborze lista się zwija, a usługa pojawia się jako kafelek. Kolejną usługę dodajesz tak samo; krzyżyk na kafelku ją usuwa. "
        "Czas wizyty wylicza się z usług – możesz go zmienić.",
        "Dotknij <b>Zapisz</b>. Przy kolizji zobaczysz ostrzeżenie i możesz zapisać mimo to.",
    ], numerowane=True),
]
T += h2("SMS z przypomnieniem")
T += [
    p("Przycisk <b>SMS</b> otwiera w telefonie gotową wiadomość z datą i godziną wizyty – wysyłasz ją sama. "
      "Program zapamiętuje, że przypomnienie zostało wysłane. SMS-y wysyłaj tylko klientom, którzy wyrazili na to zgodę "
      "(widać to na karcie klienta)."),
]

T += h1("4. Rozliczenie wizyty")
T += [
    obrazy_obok([("t_rozlicz_lista.png", "Lista do rozliczenia", None),
                 ("t_rozlicz.png", "Formularz rozliczenia", (0, 0, 780, 1900))], 95),
    punkty([
        "Na karcie <b>Rozlicz</b> są dzisiejsze rezerwacje do rozliczenia. Dotknij wizyty – dane klienta i usługi "
        "uzupełnią się same. <b>Wizyta bez rezerwacji</b> służy do klientów „z ulicy”.",
        "Klient nie chce podać danych? Włącz <b>Klient anonimowy</b>.",
        "<b>Usługi:</b> pole „Dodaj usługę” z wyszukiwarką – po wyborze lista się zwija; cenę możesz zmienić "
        "(np. rabat lub dłuższe włosy).",
        "<b>Zużyte materiały:</b> farby, oksydanty itp. – wpisz początek nazwy i wybierz; ilość w jednostkach magazynu (g, ml, szt.).",
        "<b>Sprzedaż produktów:</b> produkty sprzedane klientowi, wybierane tak samo.",
        "<b>Zdjęcia</b> przed i po – tylko gdy klient wyraził zgodę.",
        "<b>Płatność:</b> gotówka, karta, BLIK albo dzielona. Na dole widać kwotę do zapłaty – dotknij <b>Zapisz rozliczenie</b>.",
    ]),
    ramka("Swoje rozliczenia z dzisiaj możesz poprawić lub usunąć: Rozlicz › Rozliczone dzisiaj › <b>Popraw</b>. "
          "Wizyty innych fryzjerek i starsze wizyty poprawia właścicielka. Każda zmiana zapisuje się w historii.",
          tytul="Pomyłka w rozliczeniu"),
]

T += h1("5. Klienci i wyszukiwarka")
T += [
    obrazy_obok([("t_szukaj.png", "Szukaj wizyt", None), ("t_klienci.png", "Lista klientów", None)], 95),
    punkty([
        "<b>Szukaj wizyt</b> (ikona lupy): wpisz telefon, imię lub nazwisko. Filtry: Zaplanowane, Wszystkie, Nieobecności.",
        "<b>Klienci › Nowy klient</b>: telefon, imię, nazwisko, notatka i zgody. Jeśli numer już jest w programie, "
        "zobaczysz ostrzeżenie z odnośnikiem do istniejącej karty.",
        "<b>Klienci</b>: karta klienta z wizytami, zdjęciami i zgodami. Zgodę (np. na SMS) zaznaczasz, gdy klient ją wyrazi – "
        "program zapisuje datę, osobę i sposób.",
        "Informacje o zdrowiu (alergie) można wpisać tylko, gdy klient wyraził na to wyraźną zgodę.",
        "Jeśli właścicielka włączyła ukrywanie numerów, na listach widać tylko trzy ostatnie cyfry, a pełny numer jest "
        "w szczegółach wizyty.",
    ]),
]

T += h1("6. Najczęstsze pytania")
T += tabela(["Sytuacja", "Co zrobić"], [
        ["Nie pamiętam PIN-u", "Poproś właścicielkę – ustawi nowy PIN w Kadrze."],
        ["Profil zablokowany", "Odczekaj 15 minut albo poproś właścicielkę o odblokowanie."],
        ["Strona się nie otwiera", "Sprawdź Wi-Fi salonu i czy laptop w recepcji jest włączony."],
        ["„Połączenie nie jest prywatne”", "Zainstaluj certyfikat salonu (rozdział 1)."],
        ["Klient odwołał wizytę", "Szczegóły rezerwacji › Usuń rezerwację › Klient odwołał."],
        ["Klient chce inny termin", "Szczegóły rezerwacji › Przenieś › nowa data lub godzina › Przenieś."],
        ["Godzina nie chce się zapisać", "Wpisz ją w formacie 9:40 albo 0940 – program sam doda dwukropek."],
        ["Klient nie przyszedł", "Szczegóły rezerwacji › Nie przyszła."],
        ["Pomyłka w rozliczeniu z wczoraj", "Poproś właścicielkę – może poprawić wizyty z bieżącego miesiąca."],
    ], [1.4, 2.6])

zbuduj(KATALOG / "Instrukcja_fryzjerki_Salon_Fryzjerski.pdf", "Instrukcja dla fryzjerek",
       "Telefon w pracy: logowanie, kalendarz, rezerwacje, SMS, rozliczenie wizyty i klienci",
       "fryzjerki pracujące na telefonie", T)
print("ok")
