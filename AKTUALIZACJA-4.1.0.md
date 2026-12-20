# Salon Fryzjerski 4.1.0: aktualizacja istniejącej bazy

Wydanie finalne zawiera źródła i osobny AppImage dla Linuxa x86_64. Obie postacie programu korzystają domyślnie z `~/SalonFryzjerski/salon4.db`, czyli dotychczasowego katalogu wersji 4.x, a nie z katalogu testowego RC.

## Zanim uruchomisz

- **Zatrzymaj starą aplikację:** zamknij jej serwer, nie tylko kartę przeglądarki. Nie uruchamiaj starej i nowej wersji jednocześnie na tej samej bazie.
- **Zachowaj pełną kopię katalogu danych:** po zatrzymaniu serwera skopiuj cały folder, wraz ze zdjęciami, konfiguracją, certyfikatami i bazą. Nie usuwaj żadnych plików `-wal` lub `-shm` z oryginału.
- **Sprawdź właściwy katalog:** ma zawierać używany `salon4.db`. Jeśli dane są gdzie indziej, podaj rzeczywistą ścieżkę przez `SALON_DANE`.
- **Zachowaj stare pliki programu:** służą wyłącznie do awaryjnego powrotu wraz z pełną kopią danych sprzed aktualizacji.
- **Zaplanuj czas na uzgodnienie:** właścicielka musi sprawdzić historyczne pozycje w kreatorze, zanim zostaną odblokowane rozliczenia.

Nie trzeba importować starej bazy do nowego salonu ani kopiować jej do katalogu ze źródłami. Program otwiera dotychczasowy katalog danych i aktualizuje jego schemat.

## AppImage: uruchomienie na starej bazie

Pobierz `SalonFryzjerski-4.1.0-x86_64.AppImage` i otwórz terminal w katalogu z tym plikiem. Gdy dane salonu są w standardowym miejscu, wykonaj:

```bash
chmod +x SalonFryzjerski-4.1.0-x86_64.AppImage
SALON_DANE="$HOME/SalonFryzjerski" \
  ./SalonFryzjerski-4.1.0-x86_64.AppImage --aktualizuj --nie-ufaj
```

Opcja `--aktualizuj` wymaga istniejącej bazy i nie pozwala utworzyć pustego salonu pod błędną ścieżką. Opcja `--nie-ufaj` zapobiega automatycznemu instalowaniu certyfikatu w zaufaniu systemowym; istniejący HTTPS nadal działa, ale przeglądarka bez wcześniej zaakceptowanego certyfikatu może pokazać ostrzeżenie.

Jeśli system zgłosi błąd FUSE, użyj trybu rozpakowania:

```bash
SALON_DANE="$HOME/SalonFryzjerski" \
  ./SalonFryzjerski-4.1.0-x86_64.AppImage \
  --appimage-extract-and-run --aktualizuj --nie-ufaj
```

Przy innej lokalizacji zastąp `"$HOME/SalonFryzjerski"` pełną ścieżką właściwego katalogu danych. Nie uruchamiaj programu przez `sudo`, ponieważ inne konto ma inny katalog domowy i może utworzyć pliki z niewłaściwymi uprawnieniami.

Program otwiera interfejs w przeglądarce i wypisuje adresy w terminalu. Pozostaw terminal otwarty; `Ctrl+C` zatrzymuje serwer, a samo zamknięcie karty go nie wyłącza.

## Źródła: uruchomienie na starej bazie

Rozpakuj `salon-fryzjerski-4.1.0-zrodla.zip` do osobnego folderu programu. Nie rozpakowuj źródeł na katalog danych salonu.

Na Linux x86_64 z Pythonem 3.12 można odtworzyć wersje bibliotek użyte w AppImage:

```bash
cd salon-fryzjerski-4.1.0
python3.12 -m venv .venv
.venv/bin/python -m pip install -r pakowanie/linux/requirements-linux-x86_64.lock
SALON_DANE="$HOME/SalonFryzjerski" \
  .venv/bin/python uruchom_salon.py --aktualizuj --nie-ufaj
```

Plik `wymagania.txt` pozostaje ogólną listą zależności, a plik `.lock` przypina wersje dla sprawdzonego zestawu Linux/Python 3.12. AppImage nie wymaga osobnej instalacji Pythona.

## Co dzieje się przy aktualizacji

- **Kontrola przed startem:** program sprawdza integralność SQLite, rozpoznaje podstawowe tabele i odmawia uruchomienia na bazie z nowszym schematem.
- **Chroniona kopia ZIP:** przy zmianie wersji skonfigurowanego salonu powstaje kopia w `kopie/aktualizacje/4.1.0-<identyfikator>/`. Zawiera bazę, konfigurację serwera i zdjęcia; zwykła rotacja kopii jej nie usuwa. Błąd utworzenia lub kontroli ZIP zatrzymuje uruchomienie przed migracją.
- **Kopia przed zmianą schematu:** przejście starego schematu do wersji 3 tworzy dodatkowy plik `kopie/przed-4.1.0-<data>.db`.
- **Migracja:** dodaje tabele i kolumny. Nie resetuje salonu, nie usuwa wizyt ani pracownic i nie zastępuje danych przykładowymi.
- **Kreator właścicielki:** wymaga osobnego hasła administratora. Pozwala sprawdzić rodzaje usług, koszty, zaliczki, historyczne stawki, FIFO, zapasy, dokumenty i raporty.
- **Wznawianie:** decyzje kreatora są zapisywane. Możesz przerwać pracę i kontynuować po ponownym uruchomieniu.

Zwykły start bez `--aktualizuj` nadal umożliwia założenie nowego salonu, jeżeli pliku bazy nie ma. Przy aktualizacji zawsze używaj flagi i sprawdzaj wypisany katalog danych.

## Odbiór po uruchomieniu

Sprawdź nazwę salonu, pracownice, klientów, liczbę wizyt i stany magazynowe. Następnie uzgodnij wskazane pozycje na podstawie dokumentów, a nie domysłów; przelicz raporty historyczne i porównaj przychody, koszty, należne pensje oraz rozrachunki z własną dokumentacją.

Zasady finansowe i funkcje pozostają zgodne ze specyfikacją 1.2 oraz wcześniejszym RC1. Wydanie finalne dodaje docelowy katalog danych AppImage i zabezpieczenia uruchomienia, nie nowy model rozliczeń.

## Awaryjny powrót

Jeżeli po aktualizacji potrzebny jest powrót, zatrzymaj nowy program i zachowaj cały zmigrowany katalog pod inną nazwą. Następnie odtwórz pełny katalog z kopii sprzed aktualizacji i dopiero na nim uruchom starą wersję; nie otwieraj zmigrowanej bazy starą aplikacją.

Wpisy dodane po wykonaniu kopii nie znajdą się w odtworzonej bazie. Dlatego po zauważeniu problemu wstrzymaj dalsze wpisy i najpierw wyjaśnij rozbieżność.

## Zgodność i zakres weryfikacji

AppImage przeznaczony jest dla Linuxa 64-bit Intel/AMD z glibc co najmniej 2.28; nie jest plikiem ARM ani Windows EXE. Kontrole wykonano na Ubuntu 26.04.1 x86_64, w trybie bez FUSE, na syntetycznych danych 4.0.1 i nowych bazach; szczegółowy raport jest w `WYNIKI-TESTOW.md` w źródłach.

Nie przeprowadzono migracji rzeczywistej bazy użytkownika ani odbioru na jego komputerze. Oznaczenie „finalne” dotyczy przygotowanego wydania 4.1.0 i jego docelowego trybu pracy, a nie gwarancji poprawności niezweryfikowanych danych historycznych.

Baza wersji 3.x wymaga osobnej migracji; nie zmieniaj jej nazwy na `salon4.db`. Dane z testowego katalogu RC nie są automatycznie łączone ze starą bazą, aby nie podwoić wizyt i kosztów.
