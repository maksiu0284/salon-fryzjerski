# Salon Fryzjerski 4.1.4 | Testy i lista kontrolna

Na Linuksie przeszło 129 testów. Zachowano dotychczasowe 121 przypadków i dodano osiem: aktualizację z 4.1.3, pięć odtworzeń w jednym teście, dwie awarie SQLite i cztery warianty obsługi sesji. Kontrola actionlint obu workflow i test okna serwera pod Xvfb zakończyły się poprawnie.

## Wyniki lokalne

- Python 3.12 dla Windows pod Wine: 129 zaliczonych, zero błędów. Test, który wcześniej zwracał WinError 32, przeszedł. Na obu platformach wystąpiło ostrzeżenie Starlette dotyczące biblioteki httpx w kliencie testowym.
- EXE pod Wine: instalacja, ponowna instalacja ze zmianą identyfikatora, pierwsze uruchomienie i ponowny start przeszły. Nie był to natywny Windows.
- AppImage: kreator, PDF, HTTPS, zatrzymanie, przerwanie aktualizacji przy błędzie kopii i migracja testowej bazy 4.0.1 przeszły. Porównano 22 tabele historyczne. Restart nie powielił kopii ani uzgodnień.
- DEB: sprawdzono wersję 4.1.4, wpis menu, start z wypakowanego pakietu i ponowny start. Nie instalowano przez apt na komputerze użytkownika.
- Symulacja braku desktop-file-validate: skrypt przerwał pracę przed pakowaniem i wymienił desktop-file-utils. Lokalna próba wydaj-wersje.sh 4.1.4 --test z archiwum przeszła 129 testów. Nie wysłano kodu ani tagu. GitHub Actions pozostaje do sprawdzenia.

## Weryfikacja przed publikacją

Zacznij na komputerach testowych. Nie używaj czynnej bazy recepcji. Przygotuj odrębny, zabezpieczony katalog danych. Na każdym systemie zapisz wynik, wersję systemu oraz nazwę instalatora z pobranego szkicu.

1. Windows x64: zainstaluj EXE na zwykłym koncie. Na Ubuntu użyj DEB, a AppImage sprawdź osobno przy wyłączonym poprzednim serwerze.
2. Utwórz testowy salon, dodaj przykładową wizytę i zdjęcie. Zrób kopię ZIP, zmień wizytę, a następnie przywróć ZIP. Porównaj wizytę i zdjęcie z pierwotnym stanem.
3. Przed przywróceniem zaloguj drugą przeglądarkę. Po przywróceniu obie muszą ponownie wymagać PIN-u, a administrator także hasła. Powtórz odtworzenie pięć razy. Sprawdź, czy nie występuje WinError 32.
4. Jeżeli program potwierdza odtworzenie, ale ostrzega o plikach tymczasowych, nie wykonuj go ponownie. Gdy przywracanie nie zostało zakończone, przerwij pracę i zabezpiecz kopię poprzedniego stanu.
5. Odblokuj administratora i wybierz „Zatrzymaj i zamknij program”. Sprawdź, czy okno znika i serwer nie odpowiada. Po restarcie z autostartem sprawdź ponowne żądanie PIN-u i hasła administratora.
6. Wykonaj reinstalację EXE. Program powinien poprosić o potwierdzenie znalezionej bazy. Nie usuwaj jej. Przy aktualizacji kopii starszego salonu sprawdź ścieżkę, nazwę, liczby klientów i wizyt oraz kopię sprzed migracji. Porównaj rozliczenia i magazyn.
7. W GitHub Actions sprawdź wynik obu systemów i kroku szkic. Pobierz pakiety przez opcję --test opisaną w PUBLIKACJA.md. Dopiero po testach pobranego zestawu zatwierdź publikację.

Testy automatyczne nie zastępują próby na fizycznym Windows ani kontroli autostartu po restarcie. Pliki zbudowane lokalnie i zbudowane przez GitHub mogą mieć różne sumy. Porównuj każdy zestaw z jego własnym manifestem.
