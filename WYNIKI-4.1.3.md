# Salon Fryzjerski 4.1.3 | kontrola wydania

Testy wykonano na danych syntetycznych, bez bazy produkcyjnej. Nie publikowano na GitHubie.

## Testy powtarzalne

- `python -m pytest -q`: 121 testów, w tym odrzucenie wcześniejszej sesji po ponownym utworzeniu aplikacji, blokada profilu, niezależne limity, trzy warianty konfiguracji i odtworzenie kopii z wersji 4.1.2.
- `python pakowanie/proba_restartu.py`: kreator HTTP, ponowny start pod HTTPS, potwierdzenie gotowości, dokończenie testowego zapisu w trakcie zamykania i kontrola spójności SQLite.
- `xvfb-run -a python pakowanie/proba_https.py`: potwierdzenie obecnej bazy, zwykły kolejny start bez pytania, ponowne pytanie po zmianie znacznika instalacji. Przy pozostawionym otwartym połączeniu HTTPS od przycisku do wyjścia z okna: Linux 0,94 / 1,07 / 1,20 s, Windows Python pod Wine 1,10 / 1,23 / 1,12 s. To wyniki prób, nie gwarantowany czas. W Windows uruchom bez xvfb-run.
- Próby okna korzystają z automatycznego potwierdzenia dialogów i nie instalują certyfikatu w systemie. W teście HTTPS zmiana znacznika symuluje reinstalację. Nie jest to pełny test instalatora na Windows.

## Odbiór na komputerach testowych

Gotowy instalator EXE pod Wine zainstalowano dwukrotnie w tym samym katalogu. Sprawdzono zmianę identyfikatora, obecność skrótu deinstalatora i start zainstalowanego programu dwa razy. Na Linuksie sprawdzono start rozpakowanego DEB i testy AppImage, w tym przejście z testowej bazy 4.0.1, zachowanie rekordów w 22 historycznych tabelach i blokadę aktualizacji przy błędzie kopii. Nie zastępuje to poniższych testów na rzeczywistym Windows i Ubuntu.

1. Zrób kopię danych. Przed aktualizacją zatrzymaj cały serwer. Zainstaluj na koncie, na którym działa poprzednie wydanie.
2. Na Windows porównaj dane salonu, w tym jedną próbną wizytę. Przy aktualizacji potwierdź utworzenie kopii. Nie usuwaj bazy.
3. Zaloguj profil, odblokuj administratora. Pozostaw kartę otwartą. Użyj „Zatrzymaj i zamknij program”. Sprawdź, czy okno i proces zniknęły. Uruchom ponownie, także przez autostart. Oczekiwany PIN, następnie osobne hasło administratora.
4. Po 5 minutach bez aktywności sprawdź blokadę administracji. Po 15 minutach łącznej bezczynności sprawdź wylogowanie profilu, jeśli używasz domyślnych limitów. Powtórz przy otwartym kalendarzu.
5. Odinstaluj i zainstaluj tę samą wersję. Potwierdź bazę raz, przy kolejnym starcie pytanie nie powinno wracać. Wybierając inny salon, używaj tylko oddzielnego pustego katalogu.
6. W nowym salonie sprawdź wariant lokalny bez dostępu telefonu. W wariancie z telefonami zweryfikuj odcisk, okno zapory, logowanie po HTTPS i połączenie z telefonu. Nie otwieraj dostępu w sieci publicznej.
7. W razie zawieszenia zanotuj czas, tryb i ostatni komunikat. Sprawdź dziennik w katalogu domowym. Nie przesyłaj bazy, kluczy, kodów odzyskiwania ani danych klientów.
