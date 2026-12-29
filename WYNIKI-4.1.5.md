# Salon Fryzjerski 4.1.5 | Testy i lista kontrolna

Na Linuksie przechodzą wszystkie testy (264) na Pythonie 3.15.3 (biblioteki z pliku z sumami) i 3.12; test treści PDF wymaga biblioteki pypdf, a testy uprawnień POSIX i autostartu zależą od systemu. Zachowano wszystkie dotychczasowe przypadki i dodano testy sesji po zmianie PIN-u i hasła, kodu odzyskiwania, limitu prób, rozliczeń, wielkości żądań, kopii ZIP, zdjęć, faktur, CSV, nagłówków i kreatora oraz testy działania według punktów listy (`testy/test_zamierzone_dzialanie.py`), w tym ostrzeżeń o rezerwacji poza godzinami salonu i o zużyciu ponad stan oraz wyboru produktów w zamówieniach.

## Wyniki automatyczne

- GitHub Actions (próba dla PR): budowa EXE, DEB i AppImage na Pythonie 3.15.3, biblioteki instalowane z `pakowanie/linux/requirements-linux-x86_64.lock` i `pakowanie/windows/requirements-windows-x64.lock` ze sprawdzeniem sum, Inno Setup 7.1.1 ze sprawdzoną sumą.
- Maszyna GitHub Windows: instalacja, reinstalacja, odinstalowanie oraz aktualizacja z poprzedniego wydania z zachowaniem danych, kopią przed aktualizacją i HTTPS.
- Maszyna GitHub Ubuntu: te same próby dla DEB i AppImage (`pakowanie/proba_aktualizacji.py`).
- To nie zastępuje próby na prawdziwym komputerze recepcji ani na telefonie.

## Weryfikacja przed publikacją

Zacznij na komputerach testowych. Nie używaj czynnej bazy recepcji. Na każdym systemie zapisz wynik, wersję systemu oraz nazwę instalatora.

1. Windows x64: zainstaluj EXE na zwykłym koncie na kopii danych z 4.1.4. Ubuntu: DEB, a AppImage osobno przy wyłączonym poprzednim serwerze.
2. Sprawdź, czy dane po aktualizacji są kompletne: klienci, rezerwacje, rozliczenia, magazyn, zdjęcia. Sprawdź kopię w `kopie/aktualizacje`.
3. Zaloguj ten sam profil na dwóch urządzeniach. Zmień PIN na jednym. Drugie urządzenie musi poprosić o nowy PIN. Zmień hasło administratora: tryb administratora na drugim urządzeniu musi się zakończyć.
4. Utwórz nowy kod odzyskiwania i pobierz PDF. Odśwież stronę – kod nie powinien pojawić się drugi raz.
5. Zaloguj fryzjerkę na telefonie i rozlicz jej wizytę. Wizyty innej osoby nie da się rozliczyć z jej profilu.
6. Zrób kopię ZIP i przywróć ją. Wyeksportuj raport CSV i otwórz w arkuszu.
7. Zatrzymaj serwer przyciskiem „Zatrzymaj i zamknij program”. Odinstaluj program i sprawdź, że katalog danych został.

Testy automatyczne nie zastępują próby na fizycznym Windows, telefonie ani kontroli autostartu po restarcie. Paczki z próby PR i z wydania mają różne sumy. Porównuj każdy zestaw z jego własnym plikiem sum.
