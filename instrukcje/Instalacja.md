# Salon Fryzjerski 4.1.4 | instalacja i aktualizacja

Uruchamiaj program ze zwykłego konta użytkownika komputera. Na telefonie nie instaluj serwera.
Nie uruchamiaj dwóch wersji programu na tych samych danych.

## Przed aktualizacją

1. Zamknij stary serwer, a nie tylko przeglądarkę. W konsoli użyj Ctrl+C. Zachowaj stary program.
2. Skopiuj cały katalog SalonFryzjerski na osobny, zabezpieczony nośnik. Sprawdź obecność salon4.db, zdjęć i konfiguracji.
3. Domyślny folder to ~/SalonFryzjerski lub %USERPROFILE%\SalonFryzjerski. Jeśli używasz SALON_DANE, sprawdź jego wartość. Nie wskazuj katalogu programu.
4. Zainstaluj nową wersję. Wskaż folder zawierający salon4.db. Porównaj nazwę, liczbę klientów i wizyt, datę i ścieżkę. Gdy oczekujesz danych, nigdy nie wybieraj „Nowy salon”.
5. Wybierz aktualizację. Kopia ZIP przed zmianą wersji zostaje w kopie/aktualizacje. Zawiera poufne dane i klucze, nie wysyłaj jej do GitHub. Zwykłe kopie z menu nie zawierają kluczy certyfikatu.
6. Z 4.0.1 przejdź jako właścicielka do trybu administratora i zakończ uzgodnienie historii. Z 4.1.0/4.1.1 nie powtarzaj zakończonego uzgodnienia. Porównaj ostatnią rezerwację, utarg, pensje i stany magazynu. Migracja 3.x wymaga osobnej procedury.

## Instalacja na komputerze

- Windows 10/11 x64: uruchom Setup.exe jako zwykły użytkownik, wybierz opcjonalny skrót i otwórz program. Pakiet nie ma podpisu komercyjnego. Sprawdź pochodzenie i sumę SHA256.
- Ubuntu lub Mint x64: otwórz plik DEB w instalatorze lub w jego katalogu wykonaj `sudo apt install ./SalonFryzjerski-4.1.4-Linux-amd64.deb`. Uruchom z menu, bez sudo.
- Linux x86_64: zamiast DEB możesz wybrać AppImage. Przenieś plik w stałe miejsce, nadaj prawo uruchamiania, a potem uruchom. Bez FUSE dodaj `--appimage-extract-and-run --okno`. Po zmianie nazwy lub położenia odśwież autostart i skrót.

## Pierwszy salon i codzienna obsługa

Wybierz pusty katalog i „Nowy salon”. W lokalnej przeglądarce wprowadź dane salonu, PIN, hasło administratora i zapisz kod odzyskiwania poza komputerem. Uzupełnij pracowników, grafik i cennik. Nie trzeba uzgadniać dawnych rozliczeń.

Wybór dostępu dla nowego salonu (przy aktualizacji pozostają stare ustawienia):

- Tylko na tym komputerze: lokalny HTTP na 127.0.0.1, bez instalacji certyfikatu i bez telefonów.
- Komputer i telefony: HTTPS. W Ubuntu przed konfiguracją zainstaluj narzędzie poleceniem `sudo apt install libnss3-tools`. W Windows porównaj odcisk przed akceptacją, w zaporze zezwalaj wyłącznie w zaufanej sieci prywatnej. Poczekaj na gotowość. Jeżeli przeglądarka nie ufa certyfikatowi, sprawdź jego instalację i uruchom przeglądarkę ponownie. Nie omijaj ostrzeżeń. Na telefonie zeskanuj najpierw kod certyfikatu, sprawdź odcisk SHA-256 i zaufaj wyłącznie certyfikatowi swojego salonu. Następnie zeskanuj kod telefonu.
- Zaawansowane: lokalny port dla własnego proxy HTTPS lub tunelu. Program sam nie konfiguruje VPN ani domeny. Nie wystawiaj HTTP do internetu.

Zmiana trybu: Więcej → Bezpieczeństwo i dostęp → Udostępnianie, zapisz i uruchom serwer ponownie. Blokuj wylogowuje profil, Zakończ odbiera uprawnienia administracyjne. Domyślne limity bezczynności to 5 minut dla administratora (zmiana w Bezpieczeństwie) i 15 minut dla profilu (Ustawienia). Po maksymalnie 30 minutach podaj hasło administratora ponownie. Restart serwera kończy sesje na wszystkich urządzeniach.

Po reinstalacji EXE lub DEB sprawdź podsumowanie bazy i potwierdź. Aby utworzyć oddzielny salon, wybierz inny pusty folder. Nie usuwaj poprzedniej bazy. AppImage jest przenośny, zmiana pliku może ponowić pytanie. Do odinstalowania użyj Start → Odinstaluj Salon Fryzjerski albo `sudo apt remove salon-fryzjerski` dla DEB. Dane zostają.

Jeśli zatrzymywanie trwa ponad 14 sekund, sprawdź dziennik .salon-fryzjerski-4.log w folderze domowym. Zamknięcie awaryjne może przerwać zapis lub kopię. Po takim zamknięciu sprawdź ostatnią wizytę i wykonaj nową kopię. Przed udostępnieniem logu usuń prywatne ścieżki.

Autostart po zalogowaniu włączysz w oknie serwera. Zatrzymanie serwera odłącza telefony. W Więcej w trybie administratora można włączyć sprawdzanie wersji co dobę. Pierwsza próba w ciągu pięciu minut. GitHub widzi adres IP i typowe dane połączenia. Program nie przesyła bazy ani nie instaluje aktualizacji.

## Odtworzenie lub powrót po błędzie

Przed odtworzeniem zatrzymaj pracę na wszystkich urządzeniach. Używaj wyłącznie własnego, sprawdzonego ZIP. Przy odtwarzaniu z panelu administratora program wykonuje kopię bezpieczeństwa, kończy sesje przed zastąpieniem danych i sprawdza bazę po odtworzeniu. Po zalogowaniu porównaj ostatnie wizyty, zdjęcia i ustawienia.

Jeżeli komunikat potwierdza przywrócenie, ale zgłasza problem z usuwaniem plików tymczasowych, nie powtarzaj operacji. Pozostałości mogą zawierać dane klientów. Zabezpiecz je i poproś administratora o sprawdzenie. Gdy program zgłasza niepełne odtworzenie, przerwij pracę, zachowaj stan danych i wskazany ZIP sprzed operacji. Sprawdź odtworzenie w oddzielnym pustym katalogu.

Zatrzymaj program, zabezpiecz bieżące pliki i nie otwieraj zmigrowanej bazy starszą wersją. Wybierz inny pusty folder, następnie „Przywróć salon z kopii ZIP”. Korzystaj tylko z własnej zaufanej kopii. Klucz sesji jest generowany ponownie. Sprawdź adresy sieciowe, certyfikat i harmonogram kopii po przeniesieniu. Jeśli podano SALON_DANE, zmień tę zmienną na aktualny folder przed następnym startem.

Aby wrócić do starszego programu, przy zatrzymanym serwerze odtwórz pełną kopię sprzed aktualizacji w osobnym pustym folderze i wskaż go staremu programowi przez SALON_DANE. Wpisy po wykonaniu kopii nie występują w tym archiwum. Nie kasuj żadnej z baz. Usunięcie aplikacji nie usuwa danych. Wyłącz autostart przed usunięciem AppImage lub DEB.
