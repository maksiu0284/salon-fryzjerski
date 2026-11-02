from wspolne import KATALOG, h1, h2, obraz, p, punkty, ramka, tabela, zbuduj

T = []
L = "color='#4F7461'"


def link(adres, tekst=None):
    return f"<a href='{adres}' {L}>{tekst or adres}</a>"


def kod(tekst):
    return f"<font face='Courier'>{tekst}</font>"


T += [
    ramka(
        "Program działa na jednym komputerze w recepcji (laptop), który pełni rolę serwera. Fryzjerki otwierają aplikację "
        "na telefonach w przeglądarce i dodają ją do ekranu głównego jak zwykłą aplikację. Połączenie jest szyfrowane "
        "(HTTPS) certyfikatem salonu, który program tworzy sam po wypełnieniu kreatora salonu – na telefonach instaluje się "
        "go raz. Wszystkie dane (baza, zdjęcia, kopie) zostają na komputerze salonu. Czy i jak program będzie dostępny "
        "spoza salonu (VPN, tunel, serwer), decydujesz Ty – rozdział 8.",
        tytul="Jak to działa",
    )
]

T += h1("1. Wymagania")
T += tabela(["Element", "Wymaganie"], [
    ["Komputer z Windows", "Windows 10 lub 11, 64-bit, ok. 300 MB wolnego miejsca."],
    ["Komputer z Linuksem", "Linux 64-bit z glibc 2.28 lub nowszą: Ubuntu 20.04+, Mint 20+, Debian 10+, Fedora 29+. "
                            "Zalecany pakiet <b>libnss3-tools</b> (rozdział 3)."],
    ["Sieć", "Router Wi-Fi z hasłem. Komputer i telefony w tej samej sieci (nie w sieci dla gości)."],
    ["Telefony", "Aktualna przeglądarka: Chrome, Safari, Samsung Internet, Firefox. Android z ustawioną blokadą ekranu."],
    ["Internet", "Niepotrzebny do pracy w salonie. Potrzebny tylko do dostępu spoza salonu."],
], [1.1, 3])
T += tabela(["Plik", "System"], [
    ["SalonFryzjerski-4.0.1-Windows-x64.zip", "Windows 10/11 (64-bit)"],
    ["SalonFryzjerski-4.0.1-x86_64.AppImage", "Linux (64-bit), jeden plik"],
], [2.4, 2])
T += [
    p("Warto ustawić w routerze stały adres komputera (DHCP › rezerwacja adresu), żeby ikony na telefonach działały "
      "także po restarcie routera. Nie przekierowuj portów 8501 i 8502 na routerze bez przemyślenia – rozdział 8."),
]

T += h1("2. Instalacja na Windows")
T += [
    punkty([
        "Kliknij plik ZIP prawym przyciskiem › <b>Wyodrębnij wszystkie…</b> i wskaż np. <b>C:\\</b>. Powstanie folder "
        "<b>C:\\SalonFryzjerski</b>. Nie uruchamiaj programu z wnętrza pliku ZIP.",
        "W folderze są: <b>Salon.exe</b>, folder <b>salon</b> (program), <b>python</b>, <b>instrukcje</b>, "
        "pliki <b>Nowe_haslo_administratora.bat</b>, <b>LICENSE.txt</b> i <b>CZYTAJ.txt</b>.",
        "Uruchom <b>Salon.exe</b>. Przy oknie <b>Windows SmartScreen</b> kliknij <b>Więcej informacji</b> › <b>Uruchom mimo "
        "to</b> (program nie ma płatnego podpisu cyfrowego).",
        "Po wypełnieniu kreatora salonu Windows zapyta o instalację certyfikatu „Certyfikat salonu …” – kliknij <b>Tak</b>. "
        "Przeglądarka na komputerze nie będzie wtedy ostrzegać.",
        "W oknie <b>Zapory Windows Defender</b> zaznacz <b>Sieci prywatne</b> i kliknij <b>Zezwól na dostęp</b>. Sieć Wi-Fi "
        "musi mieć profil <b>Sieć prywatna</b> (Ustawienia › Sieć i Internet › Wi-Fi › nazwa sieci).",
        "Przeglądarka otworzy się sama: przy pierwszym uruchomieniu z kreatorem salonu (http://localhost:8501), później "
        "pod adresem <b>https://localhost:8501</b>.",
        "Skrót: prawy przycisk na <b>Salon.exe</b> › Wyślij do › Pulpit. Autostart: <b>Win + R</b>, wpisz "
        f"{kod('shell:startup')}, wklej tam skrót.",
    ], numerowane=True),
    ramka("Okno konsoli z adresami musi być otwarte przez cały dzień pracy – to ono jest serwerem dla telefonów. Możesz je "
          "zminimalizować. Wyłącz usypianie komputera przy zasilaniu sieciowym i ustaw, że zamknięcie pokrywy nic nie robi. "
          "Przy braku pliku VCRUNTIME140.dll zainstaluj "
          + link("https://aka.ms/vs/17/release/vc_redist.x64.exe", "Microsoft Visual C++ Redistributable x64") + ".",
          "uwaga", "Nie zamykaj okna konsoli"),
]

T += h1("3. Instalacja na Linuksie")
T += [
    punkty([
        "Skopiuj plik AppImage do stałego miejsca, np. <b>~/Aplikacje</b>, i nadaj prawo uruchamiania: Właściwości › "
        f"Uprawnienia › Zezwól na wykonywanie albo {kod('chmod +x SalonFryzjerski-4.0.1-x86_64.AppImage')}.",
        f"Zainstaluj narzędzia certyfikatów: {kod('sudo apt install libnss3-tools')} (Fedora: {kod('sudo dnf install nss-tools')}). "
        "Program sam doda certyfikat salonu do Chrome i Firefoksa.",
        "Uruchom plik dwukrotnym kliknięciem albo z terminala (wtedy widać adresy i komunikaty).",
        f"Zapora: {kod('sudo ufw allow 8501:8502/tcp')} (Fedora: {kod('sudo firewall-cmd --permanent --add-port=8501-8502/tcp')}, "
        f"potem {kod('sudo firewall-cmd --reload')}).",
        "Autostart: Programy startowe (Ubuntu) lub Aplikacje startowe (Mint) › dodaj pełną ścieżkę do pliku AppImage.",
    ], numerowane=True),
    ramka(f"Przy błędzie FUSE zainstaluj {kod('fuse3')} albo uruchom: "
          f"{kod('./SalonFryzjerski-4.0.1-x86_64.AppImage --appimage-extract-and-run')}.", tytul="Komunikat o FUSE"),
]
T += h2("Opcje uruchomienia")
T += tabela(["Opcja", "Działanie"], [
    ["--port 8600", "Inny port aplikacji (domyślnie 8501, strona certyfikatu 8502)."],
    ["--bez-przegladarki", "Nie otwieraj przeglądarki po starcie (np. autostart na serwerze)."],
    ["--nie-ufaj", "Nie dodawaj certyfikatu salonu do zaufanych na tym komputerze."],
    ["--bez-https", "Uruchom bez szyfrowania – tylko do rozwiązywania problemów."],
    ["--nowe-haslo", "Ustaw nowe hasło administratora (i PIN właścicielki) bez kodu odzyskiwania – rozdział 9."],
], [1.3, 3.2])
T += [p("Windows: opcje dopisz w skrócie do Salon.exe (Właściwości › Element docelowy). Linux: po nazwie pliku AppImage.")]

T += h1("4. Pierwsze uruchomienie")
T += [
    p("Gdy w folderze danych nie ma bazy, program tworzy <b>czystą bazę</b> (bez przykładowych danych) i pokazuje "
      "<b>kreator salonu</b>. Kreator działa tylko na tym komputerze (http://localhost:8501) – telefony podłączysz po nim. "
      "Wypełnij go razem z właścicielką salonu:"),
    *tabela(["Pole", "Co wpisać"], [
        ["Nazwa salonu", "Widoczna w nagłówku, raportach i SMS-ach."],
        ["Imię i nazwisko właścicielki", "Z tego powstaje profil właścicielki."],
        ["PIN (6 cyfr)", "Codzienne logowanie właścicielki."],
        ["Hasło administratora", "Co najmniej 12 znaków i dwa rodzaje znaków. Otwiera ustawienia, bezpieczeństwo i kopie. "
                                 "Dobre hasło to kilka słów z cyfrą, np. Nozyczki7Lustro2Kawa."],
    ], [1.4, 3]),
    p("Następnie program pokaże <b>kod odzyskiwania</b>. Pobierz kartkę PDF (można ją pobrać tylko raz) i wydrukuj albo "
      "przepisz kod, potem potwierdź."),
    p("Na ostatniej stronie kreatora są kolejne kroki: <b>grafik pracy</b>, <b>fryzjerki</b> i <b>cennik</b> – każdy można "
      "pominąć i uzupełnić później (opisuje to instrukcja właścicielki). Po kliknięciu <b>Przejdź do logowania</b> program "
      "uruchomi się ponownie z HTTPS i utworzy certyfikat salonu z nazwą podaną w kreatorze."),
    ramka("Kod odzyskiwania pozwala ustawić nowe hasło administratora i nowy PIN właścicielki. Program przechowuje tylko "
          "jego odcisk, więc kodu nie da się później odczytać. Schowaj go z dokumentami firmy, nie przy komputerze.",
          "uwaga", "Schowaj kod odzyskiwania"),
]

T += h1("5. Aktualizacja do nowej wersji")
T += [
    p("Dane są w folderze <b>SalonFryzjerski</b> w katalogu użytkownika, osobno od programu. Aktualizacja wymienia tylko "
      "program – baza <b>salon4.db</b>, zdjęcia, certyfikat salonu i ustawienia zostają."),
    punkty([
        "Wyłącz program (zamknij okno konsoli albo Ctrl+C w terminalu).",
        "Windows: rozpakuj nowy ZIP i zastąp nim folder programu. Linux: zastąp plik AppImage nowym i nadaj mu prawo "
        "uruchamiania.",
        "Uruchom program. Przy pierwszym starcie nowej wersji program sam zrobi kopię zapasową bazy (folder kopii, opis "
        "„Przed aktualizacją do …”), a potem uzupełni bazę. Kreator się nie pojawi.",
        "Telefony nie wymagają ponownej instalacji certyfikatu. Jeśli aplikacja na telefonie wygląda po staremu, zamknij ją "
        "i otwórz ponownie.",
    ], numerowane=True),
    ramka("Kreator salonu pojawia się tylko wtedy, gdy w folderze danych nie ma skonfigurowanego salonu (brak hasła "
          "administratora lub właścicielki). Istniejąca baza nigdy nie jest zastępowana nową.", tytul="Dobrze wiedzieć"),
]

T += h1("6. Podłączenie telefonów")
T += [
    p("Kody QR są na ekranie logowania na komputerze salonu (<b>Podłącz telefon</b>) oraz w <b>Więcej › Bezpieczeństwo i "
      "dostęp</b> (tryb administratora): strona certyfikatu (port 8502) i aplikacja (port 8501). Przycisk <b>Powiększ</b> "
      "pokazuje kod na cały ekran."),
    p("Gdy komputer ma kilka kart sieciowych (Wi-Fi i kabel, VPN), program wybiera adres trasy domyślnej i pomija karty "
      "wirtualne (docker, virbr). Inny adres wybierzesz w polu <b>Adres komputera dla telefonów</b>. "
      "<b>Sprawdź połączenie</b> pokazuje, czy program odpowiada pod tym adresem."),
    obraz("t_certyfikat.png", 62, "Strona certyfikatu salonu na telefonie", (0, 0, 780, 1700), max_wys_mm=105),
]
T += h2("Krok 1: certyfikat salonu (raz na telefon)")
T += tabela(["Telefon", "Instalacja"], [
    ["Android", "Zeskanuj kod QR certyfikatu, dotknij <b>Pobierz certyfikat salonu</b>. Ustawienia › wpisz <b>certyfikat</b> › "
                "<b>Zainstaluj certyfikat</b> › <b>Certyfikat CA</b> › Zainstaluj mimo to › plik certyfikat-salonu.crt. "
                "Samsung: Zabezpieczenia › Inne ustawienia zabezpieczeń › Zainstaluj z pamięci urządzenia. Wymagana blokada ekranu."],
    ["iPhone", "Otwórz stronę w <b>Safari</b>, pobierz i potwierdź <b>Zezwól</b>. Ustawienia › <b>Pobrano profil</b> › "
               "<b>Instaluj</b>. Potem Ustawienia › Ogólne › To urządzenie › <b>Ustawienia zaufania certyfikatów</b> › włącz "
               "przełącznik przy certyfikacie salonu."],
], [0.8, 4])
T += h2("Krok 2: ikona aplikacji")
T += [
    punkty([
        "Na stronie certyfikatu dotknij <b>Otwórz aplikację salonu</b> albo zeskanuj drugi kod QR (adres https://…:8501).",
        "Strona musi otworzyć się bez ostrzeżeń. „Połączenie nie jest prywatne” oznacza, że krok 1 nie został dokończony.",
        "Samsung / Android (Chrome): menu z trzema kropkami › <b>Dodaj do ekranu głównego</b> (albo <b>Zainstaluj aplikację</b>) › "
        "<b>Zainstaluj</b>. iPhone (Safari): Udostępnij › <b>Do ekranu początkowego</b>.",
    ], numerowane=True),
]

T += h1("7. Dane, certyfikaty i kopie")
T += tabela(["Co", "Gdzie (w folderze użytkownika)"], [
    ["Baza danych", "SalonFryzjerski/salon4.db"],
    ["Zdjęcia wizyt", "SalonFryzjerski/zdjecia/"],
    ["Kopie zapasowe (domyślnie)", "SalonFryzjerski/kopie/kopia_salon_RRRRMMDD_GGMMSS.zip"],
    ["Certyfikaty", "SalonFryzjerski/certyfikaty/ (certyfikat-salonu.crt – publiczny; pliki .key – prywatne)"],
    ["Sposób udostępniania", "SalonFryzjerski/serwer.json"],
], [1.5, 3.2])
T += [
    punkty([
        "Dane są poza folderem programu – podmiana programu ich nie usuwa.",
        "Kopie: <b>Więcej › Kopie zapasowe</b> – harmonogram, folder (np. pendrive), liczba kopii, <b>Zrób kopię teraz</b>. "
        "Kopie robią się, gdy program działa; zaległa wykona się po uruchomieniu.",
        "Przywracanie w programie: wybierz kopię i wpisz PRZYWRÓĆ. Program najpierw zapisze kopię bieżącego stanu.",
        "Certyfikat salonu jest ważny 10 lat, certyfikat serwera ok. 13 miesięcy i odnawia się sam (także po zmianie adresu "
        "komputera). Telefony nie wymagają wtedy zmian.",
        "Nowy komputer: zainstaluj program, skopiuj cały folder <b>SalonFryzjerski</b> ze starego komputera (z certyfikatami) "
        "i dopiero wtedy uruchom. Działa także między Windows i Linuksem.",
        "Gdy komputer z danymi zginie: w Bezpieczeństwie i dostępie użyj <b>Nowy certyfikat salonu</b>, zainstaluj go na "
        "telefonach i usuń z nich stary.",
    ]),
]

T += h1("8. Udostępnianie (Twój wybór)")
T += [
    p("Program sam niczego nie wystawia do internetu. Tryb wybierasz w <b>Bezpieczeństwie i dostępie › Udostępnianie</b>; "
      "zmiana działa po ponownym uruchomieniu. Z internetu mogą korzystać wszyscy użytkownicy – chroni ich PIN, blokada "
      "po 5 błędnych próbach i hasło administratora."),
    *tabela(["Tryb", "Kiedy"], [
        ["HTTPS (domyślny)", "Wi-Fi salonu, VPN (np. Tailscale, WireGuard) albo przekierowanie portu z własną domeną. "
                             "Adres VPN 100.x program dodaje do certyfikatu sam; inne nazwy wpisz w polu Dodatkowe nazwy."],
        ["Za serwerem pośredniczącym", "Caddy, nginx albo tunel (np. Cloudflare Tunnel) zapewnia HTTPS z certyfikatem "
                                       "publicznym. Program przyjmuje połączenia tylko z tego komputera (127.0.0.1)."],
        ["HTTP bez szyfrowania", "Tylko do rozwiązywania problemów, nigdy przez internet."],
    ], [1.4, 3.3]),
    p("Przykład konfiguracji Caddy (sam uzyskuje certyfikat Let's Encrypt; rekord DNS domeny musi wskazywać serwer):"),
    p(kod("salon.twojadomena.pl {<br/>&nbsp;&nbsp;&nbsp;&nbsp;reverse_proxy 127.0.0.1:8501<br/>}")),
    p("Dokumentacja: " + link("https://tailscale.com/kb/1017/install", "instalacja Tailscale") + ", "
      + link("https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/", "Cloudflare Tunnel") + ", "
      + link("https://caddyserver.com/docs/quick-starts/reverse-proxy", "Caddy reverse proxy") + "."),
    ramka("Przed udostępnieniem przez internet: dobre hasło administratora, wydrukowany kod odzyskiwania i działające "
          "kopie zapasowe. Dane klientów u zewnętrznego dostawcy serwera wymagają umowy powierzenia (RODO) – wybieraj "
          "serwery w UE.", "uwaga", "Zanim udostępnisz program"),
]

T += h1("9. Odzyskiwanie dostępu")
T += [
    punkty([
        "<b>Z kodem odzyskiwania:</b> ekran logowania › <b>Nie pamiętam hasła administratora</b>. Wpisz kod, nowe hasło i "
        "opcjonalnie nowy PIN właścicielki. Program pokaże nowy kod – stary przestaje działać.",
        "<b>Bez kodu:</b> na komputerze salonu wyłącz program i uruchom <b>Nowe_haslo_administratora.bat</b> (Windows) albo "
        f"{kod('./SalonFryzjerski-4.0.1-x86_64.AppImage --nowe-haslo')} (Linux). Podaj nowe hasło i opcjonalnie nowy PIN "
        "właścicielki. Działa tylko lokalnie, bo wymaga dostępu do komputera z danymi.",
        "PIN fryzjerki zmienia właścicielka w Kadrze; blokadę po 5 błędnych PIN-ach zdejmuje w Bezpieczeństwie i dostępie.",
    ]),
]

T += h1("10. Aktualizacja i problemy")
T += [
    punkty([
        "<b>Aktualizacja:</b> rozdział 5 – dane zostają, program sam robi kopię przed aktualizacją.",
    ]),
]
T += tabela(["Objaw", "Co zrobić"], [
    ["Telefon nie łączy się", "Czy program działa, telefon jest w tym samym Wi-Fi, zapora pozwala (Windows: sieć prywatna)."],
    ["„Połączenie nie jest prywatne”", "Certyfikat salonu nie jest zainstalowany lub zaufany (rozdział 6)."],
    ["Ostrzeżenie nagle na wszystkich telefonach", "Zmienił się adres komputera – uruchom program ponownie i ustaw stały adres w routerze."],
    ["Telefony tracą połączenie w ciągu dnia", "Komputer usypia – zmień ustawienia zasilania."],
    ["Drugie uruchomienie nic nie robi", "Program już działa (port 8501 zajęty)."],
    ["Program uruchomił się bez HTTPS", "Opis błędu jest w konsoli. Usuń folder certyfikaty i uruchom ponownie."],
], [1.6, 3])
T += [
    ramka("W programie: <b>Ustawienia salonu › Zgłoś błąd › Pobierz plik zgłoszenia</b> – plik z wersją programu, danymi "
          "systemu i ostatnimi błędami (bez danych klientów). Dołącz też zdjęcie ostatnich linii z okna konsoli. Zgłoszenia: "
          + link("https://github.com/maksiu0284/salon-fryzjerski/issues", "github.com/maksiu0284/salon-fryzjerski/issues")
          + " albo e-mail do autora: Maksymilian Staszewski, "
          + link("mailto:maksymilianstaszewski@gmail.com", "maksymilianstaszewski@gmail.com")
          + ". Licencja GPL-3.0 (plik LICENSE.txt).", tytul="Zgłaszanie błędów"),
    ramka("Program jest darmowy. Strona projektu: "
          + link("https://github.com/maksiu0284/salon-fryzjerski", "github.com/maksiu0284/salon-fryzjerski")
          + ". Dobrowolne wsparcie: " + link("https://github.com/sponsors/maksiu0284", "GitHub Sponsors")
          + " (także w programie: Więcej › O programie).", tytul="Projekt i wsparcie"),
]

zbuduj(KATALOG / "Instrukcja_instalacji_Salon_Fryzjerski.pdf", "Instrukcja instalacji",
       "Instalacja na Windows i Linuksie, kreator salonu, aktualizacja, HTTPS i telefony, udostępnianie, kopie i odzyskiwanie dostępu",
       "osoba instalująca i konfigurująca program", T)
print("ok")
