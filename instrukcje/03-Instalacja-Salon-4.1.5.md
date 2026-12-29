# Salon Fryzjerski 4.1.5 | Instalacja i administracja

**Windows 10/11 x64 oraz Ubuntu/Linux Mint x64 · gotowe instalatory, okno serwera, telefony, aktualizacja i odzyskiwanie · 29.12.2026 · wydanie ze zrzutami ekranu**

Instrukcja jest przeznaczona dla osoby, która instaluje program w salonie (instalator, serwisant). Codzienną pracę opisują podręcznik właścicielki i instrukcje fryzjerki.

Jak czytać zrzuty: czerwone ramki i strzałki z numerami pokazują, gdzie jest funkcja albo co wpisać. Objaśnienie numerów znajdziesz pod każdym zrzutem. Dane są przykładowe (salon „Salon Ilona”, właścicielka Ilona Zawadzka, komputer recepcji z adresem 192.168.1.20). Zrzuty okna serwera wykonano w systemie Linux. W Windows okno ma te same napisy i przyciski, różni się tylko wyglądem ramki okna i ścieżkami. Ekrany programu w przeglądarce wyglądają tak samo w obu systemach.

## Co nowego w 4.1.5

- Aktualizacja do 4.1.5 działa z wersji 4.0.0–4.1.4 tak samo jak dotąd: zatrzymanie serwera, pełna kopia, nowy instalator, **Aktualizuj z kopią zapasową** (rozdziały o aktualizacji w Windows i Linuksie). Nowe sumy SHA-256 i plik `SUMY-SHA256.txt` opisuje rozdział „Sumy kontrolne wydania 4.1.5”.
- Zmiana PIN-u kończy sesje tej osoby na innych urządzeniach, a zmiana hasła administratora wyłącza tryb administratora na innych urządzeniach. Po aktualizacji do 4.1.5 każdy wpisuje PIN ponownie (rozdział „Kopie i odzyskiwanie”, „Utrata dostępu”).
- Profil blokuje się także po 30 błędnych PIN-ach w ciągu 15 minut ze wszystkich urządzeń razem.
- Kartkę PDF z kodem odzyskiwania można pobrać tylko raz i tylko przez 30 minut od utworzenia kodu (rozdział „Pierwsze uruchomienie: kreator salonu”, krok 3).
- Kreator nowego salonu otwiera się tylko na komputerze serwera, pod adresem `localhost` lub `127.0.0.1` (rozdział „Pierwsze uruchomienie: kreator salonu”).
- Przywracanie kopii ZIP sprawdza wielkość pliku, bazy i zdjęć oraz wolne miejsce, zanim cokolwiek zmieni. Program odrzuca też zbyt duże przesyłane pliki (rozdział „Przywrócenie ZIP a powrót do poprzedniej wersji”).
- W Linuksie katalog danych (także istniejący) i nowe pliki salonu są dostępne tylko dla konta, na którym działa program.
- Instalatory zbudowano z Pythonem 3.15 i aktualnymi bibliotekami.
- Nowe ostrzeżenia w programie (wizyta poza godzinami salonu, zużycie ponad stan, ostatnia wizyta klientki, nowe „Do zamówienia”) opisują podręcznik właścicielki i instrukcje fryzjerki.

## Wcześniejsze zmiany (4.1.2–4.1.4)

- **4.1.2 – gotowe instalatory i okno serwera.** Windows: `SalonFryzjerski-4.1.5-Windows-x64-Setup.exe` (instalacja na zwykłym koncie, bez Pythona). Ubuntu/Mint: pakiet `SalonFryzjerski-4.1.5-Linux-amd64.deb`. Inne dystrybucje: AppImage. Program po uruchomieniu pokazuje okno serwera zamiast konsoli. Okno pokazuje znalezioną bazę i pyta o potwierdzenie. Pozwala też włączyć autostart, otworzyć program i wyświetlić kody QR dla telefonów. Zatrzymanie serwera wykonuje przycisk **Zatrzymaj i zamknij program**.
- **4.1.2 – bezpieczniejsza aktualizacja.** Przy każdej zmianie wersji program robi pełną kopię katalogu danych (z kluczami i certyfikatami) w `kopie/aktualizacje/<wersja>-<identyfikator>`. Bazy z wersji spoza obsługiwanego zakresu (w 4.1.5: 4.0.0–4.1.5) są odrzucane. Nowy salon i odtworzenie z ZIP w oknie serwera działają tylko w pustym folderze. Drugi serwer na tych samych danych nie wystartuje („Salon już działa. Zatrzymaj poprzednią wersję.”).
- **4.1.2 – sprawdzanie nowej wersji.** Opcjonalne, raz na dobę, w **Więcej → Aktualizacje programu** (tryb administratora). Program niczego nie instaluje sam.
- **4.1.3 – sesje i limity.** Ponowne uruchomienie serwera wylogowuje wszystkie urządzenia. Tryb administratora wyłącza się po 5 minutach bezczynności (1–30 min, ustawienie w **Bezpieczeństwo i dostęp**) i najpóźniej po 30 minutach od wpisania hasła. Profil wylogowuje się po 15 minutach bezczynności (Ustawienia salonu). Nowe przyciski: **Blokuj** (wylogowanie) i **Zakończ** (koniec trybu administratora).
- **4.1.3 – wybór dostępu w kreatorze.** Do wyboru: „Tylko na tym komputerze”, „Komputer i telefony” albo „Zaawansowane”. Po kreatorze program czeka na gotowość serwera HTTPS i sam otwiera logowanie. Gdy HTTPS nie da się uruchomić, start zostaje zatrzymany. Program nie przełącza się już na niezaszyfrowane HTTP.
- **4.1.3 – ponowna instalacja.** Po ponownej instalacji EXE lub DEB okno serwera jeszcze raz pokazuje podsumowanie bazy do potwierdzenia.
- **4.1.4 – przywracanie kopii ZIP.** Naprawiono blokadę pliku `salon4.db` przy przywracaniu w Windows (błąd WinError 32). Po przywróceniu program sprawdza spójność bazy i kończy wszystkie sesje. Odróżnia też niepełne przywrócenie od problemu z usunięciem plików tymczasowych.

Publikacja wydań na GitHubie jest wewnętrzną procedurą autora programu. Osoba instalująca program w salonie jej nie wykonuje. Pobiera tylko gotowe pliki wydania.

## Zanim zaczniesz

Program działa na jednym komputerze w salonie (serwer). Telefony i inne komputery łączą się z nim przez przeglądarkę w sieci lokalnej. Okno serwera musi być otwarte przez cały dzień pracy (można je zminimalizować). Zamknięcie przeglądarki nie zatrzymuje serwera. Zamknięcie okna serwera albo przycisk **Zatrzymaj i zamknij program** go zatrzymuje (po potwierdzeniu).

| Element | Windows 10/11 x64 | Ubuntu / Linux Mint x64 |
|---|---|---|
| Plik instalacyjny | `SalonFryzjerski-4.1.5-Windows-x64-Setup.exe` | `SalonFryzjerski-4.1.5-Linux-amd64.deb` (inne dystrybucje: `SalonFryzjerski-4.1.5-x86_64.AppImage`) |
| Miejsce programu | `%LOCALAPPDATA%\Programs\SalonFryzjerski\Salon.exe` | `/opt/salon-fryzjerski`, polecenie `salon-fryzjerski` |
| Katalog danych (domyślnie) | `%USERPROFILE%\SalonFryzjerski`, np. `C:\Users\Recepcja\SalonFryzjerski` | `~/SalonFryzjerski`, np. `/home/recepcja/SalonFryzjerski` |
| Zapamiętany folder, dziennik | `%USERPROFILE%\.salon-fryzjerski-4` i `%USERPROFILE%\.salon-fryzjerski-4.log` | `~/.salon-fryzjerski-4` i `~/.salon-fryzjerski-4.log` |
| Autostart | rejestr `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`, wartość `SalonFryzjerski` | `~/.config/autostart/salon-fryzjerski.desktop` |
| Porty w sieci lokalnej | 8501 (program), 8502 (strona certyfikatu) | 8501, 8502 |
| Odinstalowanie | Start → **Odinstaluj Salon Fryzjerski** | `sudo apt remove salon-fryzjerski` |

Katalog danych zawiera bazę `salon4.db`, zdjęcia (`zdjecia`), kopie (`kopie`), certyfikaty (`certyfikaty`) oraz pliki `serwer.json` i `klucz_sesji.bin`. Zawsze kopiuj cały katalog, nie sam plik bazy. Odinstalowanie programu nie usuwa katalogu danych.

### Sumy kontrolne wydania 4.1.5

Pobieraj pliki tylko ze strony wydania [Salon Fryzjerski v4.1.5 na GitHubie](https://github.com/maksiu0284/salon-fryzjerski/releases/tag/v4.1.5). Przed instalacją porównaj sumę SHA-256 z tabelą (pełny ciąg 64 znaków).

| Plik | SHA-256 |
|---|---|
| `SalonFryzjerski-4.1.5-Windows-x64-Setup.exe` | `8a2aba623605656f79384c5ae5089480682c6a79318c021900f917f36a004d29` |
| `SalonFryzjerski-4.1.5-Linux-amd64.deb` | `a21337657ce864f40b625339a053289ce30e89a451d91de8c2cc4f91fba3bf46` |
| `SalonFryzjerski-4.1.5-x86_64.AppImage` | `bb0794206287facdae7d4ab053f36b59b58b16a695707de515b5810cbf11a8d1` |

Te same sumy są w pliku `SUMY-SHA256.txt` na stronie wydania. Na komputerze z narzędziem GitHub CLI wyświetlisz go poleceniem:

```bash
gh release download v4.1.5 -R maksiu0284/salon-fryzjerski -p SUMY-SHA256.txt -O -
```

Jeżeli suma się różni, nie uruchamiaj pliku. Pobierz go ponownie ze strony wydania.

### Opcje uruchomienia

Na co dzień program uruchamia się bez żadnych opcji (z menu Start, skrótu albo menu aplikacji) i pokazuje okno serwera. Opcje są potrzebne tylko w serwisie:

| Opcja | Działanie |
|---|---|
| (brak) | Okno serwera: wybór lub potwierdzenie bazy, start, przyciski zarządzania. |
| `--okno` | Wymusza okno serwera także razem z innymi opcjami, np. `--okno --aktualizuj`. |
| `--aktualizuj` | Wymaga istniejącej bazy `salon4.db`. Razem z `--okno` ukrywa w oknie przyciski nowego salonu. Bez `--okno` program startuje bez okna (jak `--konsola`) i przy braku bazy zatrzymuje się z komunikatem „Brak istniejącej bazy… Sprawdź katalog SALON_DANE.”. |
| `--konsola` | Start bez okna zarządzania (adresy w terminalu, zatrzymanie przez Ctrl+C). Dla serwisu i Linuksa bez pulpitu. |
| `--port 8600` | Inny port programu (domyślnie 8501). |
| `--bez-przegladarki` | Nie otwieraj przeglądarki po starcie. |
| `--nie-ufaj` | Nie dodawaj certyfikatu salonu do zaufanych na tym komputerze. HTTPS dalej działa. |
| `--nowe-haslo` | Nowe hasło administratora (i opcjonalnie PIN właścicielki) w terminalu, bez kodu odzyskiwania. Wypisuje nowy kod odzyskiwania. |
| `--bez-https` | Start bez szyfrowania, tylko do rozwiązywania problemów. |

Inny katalog danych wskazujesz przyciskiem **Wskaż inny folder danych** w oknie serwera. Program go zapamięta. Zmienna `SALON_DANE` (jeśli ustawiona) ma pierwszeństwo przed zapamiętanym folderem.

### Lista kontrolna wdrożenia

1. Ustal system komputera recepcji (Windows 10/11 x64 albo Ubuntu/Mint x64) i konto systemowe, na którym program będzie działał na stałe. Katalog danych zależy od konta.
2. Ustal ścieżkę: **nowy salon** (pusty katalog, kreator) albo **aktualizacja istniejącego salonu 4.x** (zatrzymanie starego serwera, pełna kopia, potwierdzenie bazy w oknie serwera, kreator uzgodnienia przy przejściu z 4.0.1).
3. Pobierz instalator i sprawdź sumę SHA-256 (tabela wyżej).
4. Zainstaluj program (rozdział Windows albo Ubuntu/Mint) i przejdź pierwsze uruchomienie lub aktualizację.
5. Wydrukuj kartkę z kodem odzyskiwania i schowaj ją poza komputerem.
6. Przy dostępie z telefonów: otwórz porty 8501 i 8502 w zaporze tylko dla sieci prywatnej i ustaw stały adres IP komputera (rezerwacja DHCP w routerze).
7. Włącz autostart w oknie serwera i wyłącz usypianie komputera.
8. Podłącz telefony (certyfikat, skrót na ekranie głównym) i sprawdź logowanie każdej osoby.
9. Ustaw harmonogram kopii na dysk USB, wykonaj kopię ręcznie i sprawdź próbę odtworzenia.
10. Wykonaj odbiór (koniec instrukcji).

Nie używaj pakietów 4.0.1 (`SalonFryzjerski-4.0.1-Windows-x64.zip`, AppImage 4.0.1) do nowych instalacji. Wersja 4.0.1 jest wycofana z powodu błędów rozliczeń. Aktualizacja dotyczy bazy `salon4.db`, nie konwersji danych 3.x. Jeśli masz tylko bazę 3.x, zachowaj ją bez zmian i ustal osobną migrację. Nie zmieniaj nazwy starej bazy na salon4.db.

## Okno serwera

Okno serwera jest takie samo w Windows i Linuksie. Pojawia się po każdym uruchomieniu programu. Okno działa tylko na komputerze recepcji. Przez sieć nie da się wykonać żadnej operacji instalacyjnej.

### Folder bez bazy (nowy salon albo odtworzenie)

Gdy w domyślnym folderze nie ma bazy, okno pokazuje ścieżkę i komunikat „Nie znaleziono bazy. Jeśli masz już salon, wskaż folder zawierający salon4.db.”.

![Okno serwera – pierwsze uruchomienie, folder bez bazy](zrzuty/o-start-pusty.png)

**Rys. 1. Okno serwera – pierwsze uruchomienie, folder bez bazy**

Objaśnienie numerów na zrzucie:

- **1** – „Nowy salon” – tylko w pustym folderze
- **2** – „Przywróć salon z kopii ZIP” – przeniesienie salonu z innego komputera
- **3** – „Wskaż inny folder danych” – gdy salon jest w innym katalogu
- **4** – „Start po zalogowaniu do systemu” (autostart)
- **5** – „Utwórz skrót na pulpicie” (tylko Linux: AppImage i DEB)

<!-- koniec objaśnień -->

- **Nowy salon** – tworzy nowy, pusty salon w pokazanym folderze. Folder musi być pusty. W przeciwnym razie pojawi się komunikat „Wybierz pusty folder. Nie usunięto żadnych danych.”.
- **Przywróć salon z kopii ZIP** – otwiera okno wyboru pliku (filtr „Kopia salonu”, pliki `*.zip`) i odtwarza salon z kopii do pustego folderu. Kopia jest najpierw sprawdzana w osobnym katalogu.
- **Wskaż inny folder danych** – otwiera systemowe okno wyboru folderu „Katalog danych salonu”. Wybierz tu folder, w którym leży `salon4.db`, jeśli dane są w innym miejscu.
- **Start po zalogowaniu do systemu** – autostart programu po zalogowaniu bieżącego konta.
- **Utwórz skrót na pulpicie** – tylko w Linuksie (pakiet DEB i AppImage). W Windows skrót tworzy instalator.
- **Anuluj** – zamyka okno bez uruchamiania serwera.

Przed utworzeniem salonu lub odtworzeniem kopii program pyta jeszcze raz o folder:

![Potwierdzenie folderu nowego salonu](zrzuty/o-potwierdz-katalog.png)

**Rys. 2. Potwierdzenie folderu nowego salonu**


Sprawdź ścieżkę i kliknij **Tak**. Przy odtwarzaniu pytanie brzmi „Odtworzyć z zaufanej kopii w: …?”. Systemowe okna wyboru pliku i folderu wyglądają tak jak w innych programach, dlatego nie ma ich na zrzutach.

Po potwierdzeniu nowego salonu serwer startuje bez szyfrowania tylko na tym komputerze i otwiera kreator w przeglądarce:

![Okno serwera po utworzeniu nowego salonu (przed kreatorem)](zrzuty/o-serwer-kreator.png)

**Rys. 3. Okno serwera po utworzeniu nowego salonu (przed kreatorem)**

Objaśnienie numerów na zrzucie:

- **1** – „Otwórz program” – kreator salonu w przeglądarce
- **2** – „Zatrzymaj i zamknij program”

<!-- koniec objaśnień -->

### Folder z bazą (codzienny start i aktualizacja)

Gdy folder zawiera `salon4.db`, okno pokazuje podsumowanie bazy: nazwę salonu, wersję, liczbę klientów i wizyt oraz datę ostatniej wizyty. Porównaj te dane z tym, czego oczekujesz. Gdy oczekujesz istniejących danych, nigdy nie wybieraj nowego salonu.

![Okno serwera – znaleziona baza ze starszej wersji](zrzuty/o-aktualizacja.png)

**Rys. 4. Okno serwera – znaleziona baza ze starszej wersji**

Objaśnienie numerów na zrzucie:

- **1** – „Aktualizuj z kopią zapasową” – po sprawdzeniu nazwy, liczby klientów i wizyt
- **2** – „Nowy salon w innym pustym folderze” – nie przy aktualizacji
- **3** – „Wskaż inny folder danych”
- **4** – „Anuluj” – zamyka okno bez uruchamiania

<!-- koniec objaśnień -->

- **Aktualizuj z kopią zapasową** – pojawia się, gdy baza pochodzi ze starszej wersji (np. 4.1.1). Program wykona pełną kopię i zaktualizuje bazę.
- **Uruchom salon** – pojawia się, gdy baza ma już wersję 4.1.5.
- **Nowy salon w innym pustym folderze** – osobny salon. Nie usuwa bieżącej bazy.

Po potwierdzeniu okno pokazuje „Przygotowanie danych” z komunikatem „Trwa kontrola danych i uruchamianie serwera. Nie wyłączaj komputera.” (w wąskim oknie koniec zdania bywa ucięty):

![Kontrola danych, kopia i uruchamianie serwera](zrzuty/o-przygotowanie.png)

**Rys. 5. Kontrola danych, kopia i uruchamianie serwera**


Po ponownej instalacji EXE lub DEB okno jeszcze raz pokazuje podsumowanie bazy z przyciskiem **Uruchom salon**. Sprawdź dane i potwierdź:

![Potwierdzenie bazy po ponownej instalacji](zrzuty/o-potwierdz-baze.png)

**Rys. 6. Potwierdzenie bazy po ponownej instalacji**

Objaśnienie numerów na zrzucie:

- **1** – „Uruchom salon” – gdy nazwa, liczby i ścieżka się zgadzają
- **2** – „Nowy salon w innym pustym folderze”
- **3** – „Wskaż inny folder danych”

<!-- koniec objaśnień -->

Gdy wersja bazy i instalacja się nie zmieniły, a bazę już raz potwierdzono, program przy kolejnych startach (np. z autostartu) uruchamia salon od razu, bez pytania. AppImage jest przenośny, więc po przeniesieniu lub zmianie nazwy pliku pytanie pojawi się ponownie.

### Serwer działa

![Okno serwera – salon działa (komputer i telefony)](zrzuty/o-serwer-dziala.png)

**Rys. 7. Okno serwera – salon działa (komputer i telefony)**

Objaśnienie numerów na zrzucie:

- **1** – „Otwórz program” – program w przeglądarce tego komputera
- **2** – „Kopiuj adres programu”
- **3** – kod QR adresu dla telefonów
- **4** – kod QR strony z certyfikatem salonu dla telefonów
- **5** – „Otwórz katalog danych”
- **6** – „Start po zalogowaniu do systemu” (autostart)
- **7** – „Diagnostyka” – wersja, adres, folder danych i dziennik
- **8** – „Zatrzymaj i zamknij program” – jedyny właściwy sposób zatrzymania serwera

<!-- koniec objaśnień -->

- **Otwórz program** – otwiera program w przeglądarce tego komputera (przy pierwszym starcie przeglądarka otwiera się sama).
- **Kopiuj adres programu** – kopiuje adres do schowka (komunikat „Skopiowano adres: …”).
- **QR: Telefony w Wi-Fi salonu** – kod QR z adresem programu dla telefonów (przy VPN także **QR: Telefony przez VPN (Tailscale)**). **QR: Instalacja certyfikatu na telefonie** – kod QR strony z certyfikatem salonu (port 8502). W trybie „Tylko na tym komputerze” przycisków QR nie ma.
- **Otwórz katalog danych** – otwiera folder danych w eksploratorze plików.
- **Start po zalogowaniu do systemu** – autostart (zaznacz raz).
- **Diagnostyka** – wersja, system, adres, folder danych i ścieżka dziennika.
- **Zatrzymaj i zamknij program** – zatrzymuje serwer po potwierdzeniu.

![Kod QR dla telefonu (z okna serwera)](zrzuty/o-qr.png)

**Rys. 8. Kod QR dla telefonu (z okna serwera)**


![Diagnostyka](zrzuty/o-diagnostyka.png)

**Rys. 9. Diagnostyka**


### Zatrzymanie serwera

Kliknij **Zatrzymaj i zamknij program** (albo zamknij okno krzyżykiem) i potwierdź pytanie „Zatrzymać serwer?”. Telefony stracą wtedy połączenie, a przy następnym starcie wszyscy zalogują się ponownie.

![Pytanie przed zatrzymaniem serwera](zrzuty/o-zatrzymac.png)

**Rys. 10. Pytanie przed zatrzymaniem serwera**


![Zatrzymywanie serwera](zrzuty/o-zatrzymywanie.png)

**Rys. 11. Zatrzymywanie serwera**


Gdy zatrzymywanie trwa ponad 14 sekund, okno pokazuje ścieżkę dziennika i przycisk **Zakończ awaryjnie**. Najpierw poczekaj i sprawdź dziennik `.salon-fryzjerski-4.log` w folderze domowym. Zamknięcie awaryjne może przerwać zapis lub kopię. Po takim zamknięciu sprawdź ostatnią wizytę i wykonaj nową kopię. Przed wysłaniem dziennika komuś innemu usuń z niego prywatne ścieżki.

## Windows 10/11 x64

Instalator działa na zwykłym koncie użytkownika, bez uprawnień administratora. Instaluj program na koncie, na którym salon będzie działał na co dzień. Polecenia wpisuj w **Windows PowerShell** (Start → wpisz „PowerShell” → Windows PowerShell). Polecenia oznaczone „jako administrator” uruchom w PowerShell otwartym przez prawy przycisk → **Uruchom jako administrator**.

### Windows: pobranie i sprawdzenie sumy

Pobierz `SalonFryzjerski-4.1.5-Windows-x64-Setup.exe` ze strony wydania do folderu Pobrane i sprawdź sumę:

```powershell
cd "$env:USERPROFILE\Downloads"
$oczekiwana = "8a2aba623605656f79384c5ae5089480682c6a79318c021900f917f36a004d29"
$suma = (Get-FileHash .\SalonFryzjerski-4.1.5-Windows-x64-Setup.exe -Algorithm SHA256).Hash
if ($suma -eq $oczekiwana) { "Suma zgodna" } else { "STOP: suma się różni: $suma" }
```

Kontynuuj tylko po komunikacie **Suma zgodna**.

### Windows: instalacja

1. Uruchom dwukrotnym kliknięciem `SalonFryzjerski-4.1.5-Windows-x64-Setup.exe` (bez „Uruchom jako administrator”).
2. Instalator nie ma komercyjnego podpisu cyfrowego, więc Windows może pokazać okno **System Windows ochronił Twój komputer** (SmartScreen). Po sprawdzeniu sumy kliknij **Więcej informacji**, a potem **Uruchom mimo to**.
3. W kreatorze instalacji (po polsku) zaznacz **Utwórz skrót na pulpicie** (zalecane). Opcję **Uruchamiaj po zalogowaniu do systemu** możesz zaznaczyć od razu albo później w oknie serwera (to ten sam autostart).
4. Program instaluje się w `%LOCALAPPDATA%\Programs\SalonFryzjerski`. W menu Start pojawią się **Salon Fryzjerski** i **Odinstaluj Salon Fryzjerski**.
5. Na końcu zostaw zaznaczone **Otwórz Salon Fryzjerski** i kliknij **Zakończ**. Pojawi się okno serwera (rozdział „Okno serwera”).

Przy aktualizacji zatrzymaj najpierw stary serwer (rozdział „Windows: aktualizacja z 4.0.1 lub 4.1.x”). Instalator nowej wersji zamyka działający Salon.exe z wcześniejszej instalacji 4.1.2–4.1.4.

### Windows: pierwsze uruchomienie

1. W oknie serwera sprawdź ścieżkę (`C:\Users\…\SalonFryzjerski`) i komunikat „Nie znaleziono bazy”. Kliknij **Nowy salon** i potwierdź folder.
2. Przeglądarka otworzy kreator salonu. Wypełnij go według rozdziału „Pierwsze uruchomienie: kreator salonu”.
3. Przy wariancie **Komputer i telefony** program po kreatorze uruchamia się ponownie z HTTPS. Windows pokaże okno **Ostrzeżenie o zabezpieczeniach** z pytaniem o zainstalowanie certyfikatu „Certyfikat salonu – Salon Ilona”. Porównaj podany tam odcisk (SHA-1) z odciskiem **Odcisk Windows (SHA-1)** z ekranu kreatora „Podstawowe dane zapisane”. Kliknij **Tak** tylko przy zgodnym odcisku. Certyfikat trafia do magazynu bieżącego użytkownika, więc nie są potrzebne uprawnienia administratora.
4. Gdy pojawi się okno **Zapory Windows Defender** dla `Salon.exe`, zaznacz tylko **Sieci prywatne** i kliknij **Zezwól na dostęp**. Nie zezwalaj w sieciach publicznych. Jeśli okno nie pozwala wybrać profilu, anuluj je i dodaj reguły z następnego rozdziału.
5. Przeglądarka sama przejdzie do logowania, gdy serwer będzie gotowy (`https://localhost:8501`). Edge i Chrome korzystają z certyfikatów Windows. Firefox może wymagać osobnego zaufania (Ustawienia → Prywatność i bezpieczeństwo → Certyfikaty).

### Windows: zapora, adres IP, usypianie

Ten rozdział jest potrzebny przy wariancie **Komputer i telefony**. Przy wariancie **Tylko na tym komputerze** nie otwieraj portów zapory.

**Profil sieci.** Sieć Wi-Fi lub kablowa salonu musi mieć profil **Prywatna** (Ustawienia → Sieć i Internet → właściwości sieci → Typ profilu sieci). W PowerShell jako administrator:

```powershell
Get-NetConnectionProfile
Set-NetConnectionProfile -InterfaceAlias "Wi-Fi" -NetworkCategory Private
```

Zamiast „Wi-Fi” podaj nazwę z kolumny InterfaceAlias (np. „Ethernet”). Nie ustawiaj profilu Prywatna w sieci publicznej ani gościnnej.

**Reguły zapory** (PowerShell jako administrator, jednorazowo):

```powershell
New-NetFirewallRule -DisplayName "Salon Fryzjerski 8501" -Direction Inbound `
  -Protocol TCP -LocalPort 8501 -Action Allow -Profile Private
New-NetFirewallRule -DisplayName "Salon Fryzjerski 8502 certyfikat" -Direction Inbound `
  -Protocol TCP -LocalPort 8502 -Action Allow -Profile Private
Get-NetFirewallRule -DisplayName "Salon Fryzjerski*" |
  Format-Table DisplayName, Enabled, Profile
```

Przy innym porcie (`--port`) dodaj regułę dla tego portu. Nie otwieraj portów w profilu Publiczny i nie przekierowuj ich w routerze na internet.

**Adres IP komputera:**

```powershell
Get-NetIPAddress -AddressFamily IPv4 |
  Where-Object { $_.IPAddress -notlike "127.*" -and $_.IPAddress -notlike "169.254.*" } |
  Format-Table InterfaceAlias, IPAddress
```

Zanotuj adres IPv4 karty, przez którą łączą się telefony (np. 192.168.1.20). W routerze ustaw **rezerwację DHCP** (stały adres) dla tego komputera. Funkcja jest zwykle w ustawieniach LAN/DHCP routera, np. jako „Rezerwacja adresu” lub „Static lease”. Wymaga adresu MAC z `ipconfig /all` (Adres fizyczny). Dzięki temu skróty na telefonach działają po restarcie routera.

**Autostart.** Zaznacz **Start po zalogowaniu do systemu** w oknie serwera (albo opcję w instalatorze, to ten sam wpis). Sprawdzenie:

```powershell
Get-ItemProperty "HKCU:\Software\Microsoft\Windows\CurrentVersion\Run" -Name SalonFryzjerski
```

Program działa tylko po zalogowaniu konta. Ustaw w salonie automatyczne logowanie albo zaloguj się rano przed pracą. Nie dodawaj drugiego autostartu (folder `shell:startup`, Harmonogram zadań). Drugi start zakończy się komunikatem „Salon już działa”.

**Usypianie.** Komputer nie może zasypiać w godzinach pracy. W PowerShell jako administrator:

```powershell
powercfg /change standby-timeout-ac 0
powercfg /change hibernate-timeout-ac 0
powercfg /change standby-timeout-dc 0
powercfg /change hibernate-timeout-dc 0
```

W laptopie ustaw też: Panel sterowania → Opcje zasilania → **Wybierz działanie zamykania pokrywy** → Nic nie rób (przy zasilaniu sieciowym). Wyłączenie monitora nie przeszkadza w pracy serwera.

### Windows: aktualizacja z 4.0.1 lub 4.1.x

Dotychczasowe wersje działały w oknie konsoli: 4.0.1 jako `C:\SalonFryzjerski\Salon.exe`, a 4.1.0–4.1.1 ze źródeł w Pythonie (np. `start-salon.bat`). Dane leżą zwykle w `%USERPROFILE%\SalonFryzjerski`. Jeśli salon uruchamiano z innym SALON_DANE (np. w pliku .bat), użyj tej ścieżki we wszystkich krokach.

1. Umów przerwę. Zakończ zapisy na telefonach, w starym programie wykonaj **Kopie zapasowe → Zrób kopię teraz** i sprawdź datę.
2. Zatrzymaj stary serwer: Ctrl+C w jego oknie konsoli albo zamknięcie okna. Zamknięcie przeglądarki nie wystarcza. Usuń stary autostart. Skrót do `Salon.exe` lub `start-salon.bat` usuń z folderu `shell:startup` (Win+R → `shell:startup`). Zadanie Harmonogramu usuń tak:

```powershell
Get-ScheduledTask -TaskName "Salon Fryzjerski*" -ErrorAction SilentlyContinue |
  Unregister-ScheduledTask -Confirm:$false
Get-NetTCPConnection -LocalPort 8501 -State Listen -ErrorAction SilentlyContinue
```

Brak wyniku ostatniego polecenia oznacza, że port jest wolny. Jeśli pojawia się wiersz, zatrzymaj stary program przed dalszymi krokami.

3. Wykonaj pełną kopię katalogu danych do nowego folderu i porównaj sumy plików:

```powershell
$DANE  = "$env:USERPROFILE\SalonFryzjerski"
$KOPIA = "$env:USERPROFILE\Salon-kopia-$(Get-Date -Format yyyyMMdd-HHmmss)"
if ((Test-Path "$DANE\salon4.db") -and -not (Test-Path $KOPIA)) {
  robocopy $DANE $KOPIA /E /COPY:DAT /DCOPY:DAT /R:1 /W:1
  if ($LASTEXITCODE -lt 8) {
    $a = Get-ChildItem $DANE -Recurse -File |
      ForEach-Object { (Get-FileHash $_.FullName).Hash }
    $b = Get-ChildItem $KOPIA -Recurse -File |
      ForEach-Object { (Get-FileHash $_.FullName).Hash }
    if (-not (Compare-Object $a $b)) { "Kopia zgodna: $KOPIA" } else {
      "STOP: kopia różni się od danych." }
  } else { "STOP: robocopy zgłosił błąd $LASTEXITCODE." }
} else { "STOP: brak bazy lub katalog kopii istnieje." }
```

Kontynuuj tylko po komunikacie **Kopia zgodna**. Zapisz wyświetloną ścieżkę. Skopiuj ten folder również na dysk USB lub inny nośnik poza komputerem. Nie usuwaj plików `salon4.db-wal` ani `salon4.db-shm`, jeżeli istnieją.

4. Sprawdź sumę i zainstaluj 4.1.5 (rozdziały „pobranie i sprawdzenie sumy” oraz „instalacja”).
5. W oknie serwera sprawdź ścieżkę i podsumowanie bazy: nazwę salonu, wersję (np. 4.1.1), liczbę klientów i wizyt, ostatnią wizytę. Jeśli widać „Nie znaleziono bazy”, nie klikaj **Nowy salon**. Użyj **Wskaż inny folder danych** i wskaż folder z `salon4.db`.
6. Kliknij **Aktualizuj z kopią zapasową**. Program zapisze pełną kopię w `kopie\aktualizacje` katalogu danych i uruchomi serwer. Ta kopia zawiera poufne dane i klucze. Nie wysyłaj jej nikomu. Certyfikat salonu zostaje w katalogu `certyfikaty`, więc telefony zwykle nie wymagają ponownej konfiguracji.
7. Przy przejściu z 4.0.1 zaloguj się jako właścicielka, włącz tryb administratora i przejdź kreator uzgodnienia (rozdział „Kreator uzgodnienia po aktualizacji z 4.0.1”). Z 4.1.0 i 4.1.1 nie powtarza się zakończonego uzgodnienia. Porównaj ostatnią rezerwację, utarg, pensje i stany magazynu.
8. Zaznacz **Start po zalogowaniu do systemu** w oknie serwera. Stary folder programu (`C:\SalonFryzjerski` albo `C:\SalonFryzjerski-4.1.1`) zostaw do czasu odbioru, ale go nie uruchamiaj. Nie otwieraj zaktualizowanej bazy starszym programem.

(Zalecane przed krokiem 4) **Próba na kopii.** Skopiuj kopię do trzeciego, osobnego folderu (`robocopy $KOPIA "$env:USERPROFILE\Salon-proba" /E`). Po instalacji wskaż go w oknie serwera przyciskiem **Wskaż inny folder danych**, sprawdź dane i zatrzymaj serwer. Przed właściwą aktualizacją wskaż z powrotem właściwy folder. Decyzje z próby nie przechodzą na właściwą bazę. Na czas próby odłącz telefony.

**Kolejne wydania 4.1.x (np. z 4.1.4 na 4.1.5):** zatrzymaj serwer w oknie (**Zatrzymaj i zamknij program**), wykonaj pełną kopię jak w kroku 3, uruchom nowy instalator i w oknie serwera potwierdź bazę przyciskiem **Aktualizuj z kopią zapasową**. Wersja 4.1.5 aktualizuje bazy z wersji 4.0.0–4.1.4. Po aktualizacji każda osoba loguje się ponownie PIN-em, a właścicielka także hasłem administratora.

### Windows: kopie na dysk USB

Harmonogram kopii w programie (rozdział „Kopie i odzyskiwanie”) zapisuje pliki ZIP, np. `E:\KopieSalon\kopia_salon_20261219_200000_123456.zip`. Dodatkowo, przy zatrzymanym serwerze, warto raz w tygodniu skopiować cały katalog danych:

```powershell
$CEL = "E:\KopieSalon\katalog-$(Get-Date -Format yyyyMMdd)"
robocopy "$env:USERPROFILE\SalonFryzjerski" $CEL /E /COPY:DAT /DCOPY:DAT /R:1 /W:1
"Kod robocopy: $LASTEXITCODE (0–7 = poprawnie, 8 i więcej = błąd)"
Get-FileHash "$env:USERPROFILE\SalonFryzjerski\salon4.db", "$CEL\salon4.db" |
  Format-Table Hash, Path
```

Obie sumy `salon4.db` muszą być równe. Kopiowanie katalogu przy działającym serwerze może dać niespójną bazę. Wtedy korzystaj z kopii ZIP z programu.

### Windows: przywracanie

- **Kopia ZIP z programu:** przywracasz w aplikacji (**Kopie zapasowe → Przywróć z kopii**) albo do nowego, pustego folderu w oknie serwera (**Przywróć salon z kopii ZIP**). Szczegóły w rozdziale „Kopie i odzyskiwanie”.
- **Pełny katalog po nieudanej aktualizacji:** zatrzymaj serwer 4.1.5. Zmień nazwę bieżącego katalogu (zachowaj go do analizy) i skopiuj kopię na jego miejsce:

```powershell
$KOPIA = "$env:USERPROFILE\Salon-kopia-20261219-180000"
$DANE = "$env:USERPROFILE\SalonFryzjerski"
Rename-Item $DANE "SalonFryzjerski-po-awarii-$(Get-Date -Format yyyyMMdd-HHmmss)"
robocopy $KOPIA $DANE /E /COPY:DAT /DCOPY:DAT /R:1 /W:1
```

W zmiennej `$KOPIA` zamiast przykładowej nazwy podaj ścieżkę zapisaną w kroku 3 aktualizacji. Następnie uruchom ten program, z którego pochodzi kopia. Wersja 4.0.1 ma znane błędy rozliczeń, więc powrót traktuj jako rozwiązanie tymczasowe.

### Windows: odinstalowanie

1. Zatrzymaj serwer w oknie (**Zatrzymaj i zamknij program**) i odznacz wcześniej **Start po zalogowaniu do systemu**.
2. Start → **Odinstaluj Salon Fryzjerski** (albo Ustawienia → Aplikacje → Salon Fryzjerski → Odinstaluj). Deinstalator usuwa też wpis autostartu.
3. Katalog danych `%USERPROFILE%\SalonFryzjerski` oraz pliki `.salon-fryzjerski-4*` w folderze domowym zostają. Usuń je tylko świadomie, po zabezpieczeniu kopii. Certyfikat salonu zostaje w magazynie użytkownika (`certmgr.msc` → Zaufane główne urzędy certyfikacji).

### Windows: diagnostyka

| Objaw | Co sprawdzić (PowerShell) |
|---|---|
| „Salon już działa. Zatrzymaj poprzednią wersję.” albo „Port 8501 niedostępny. Zatrzymaj starszy serwer salonu.” | `Get-NetTCPConnection -LocalPort 8501 -State Listen` pokaże proces (kolumna OwningProcess). `Get-Process -Id <numer>` pokaże jego nazwę. Zwykle to stary serwer (python.exe, stary Salon.exe) albo drugi autostart. Zatrzymaj go. Nie uruchamiaj dwóch serwerów. |
| SmartScreen blokuje instalator | Sprawdź sumę SHA-256. Przy zgodności: **Więcej informacji → Uruchom mimo to**. |
| Okno „Zatrzymano uruchamianie” z tekstem „Nie udało się przygotować HTTPS: … Nie włączono niezabezpieczonej sieci.” | Sprawdź miejsce na dysku i prawa zapisu w katalogu `certyfikaty`. Szczegóły w dzienniku `%USERPROFILE%\.salon-fryzjerski-4.log`. |
| Przeglądarka na komputerze ostrzega o certyfikacie | Win+R → `certmgr.msc` → **Zaufane główne urzędy certyfikacji → Certyfikaty**. Szukaj „Certyfikat salonu – …”. Jeśli go nie ma, dodaj ręcznie plik `%USERPROFILE%\SalonFryzjerski\certyfikaty\certyfikat-salonu.crt` (prawy przycisk → Zainstaluj certyfikat → Bieżący użytkownik → Zaufane główne urzędy certyfikacji). Porównaj odcisk z panelem **Bezpieczeństwo i dostęp**. Uruchom przeglądarkę ponownie. |
| Telefon nie łączy się | Sprawdź profil sieci (Prywatna), reguły `Get-NetFirewallRule -DisplayName "Salon Fryzjerski*"` i adres IP. Z telefonu otwórz `http://ADRES:8502` (strona certyfikatu). |
| Pusty salon zamiast danych | Zatrzymaj serwer. Nie kończ nowego kreatora. Sprawdź konto Windows i folder w oknie serwera. Odszukaj bazę: `Get-ChildItem $env:USERPROFILE -Filter salon4.db -Recurse -ErrorAction SilentlyContinue`. Wskaż ją przyciskiem **Wskaż inny folder danych**. |
| Program zniknął po nocy | Sprawdź usypianie (`powercfg /query`), autostart (polecenie `Get-ItemProperty` wyżej) i dziennik `.salon-fryzjerski-4.log`. |

## Ubuntu i Linux Mint x64

Polecenia wpisuj w terminalu (Ctrl+Alt+T). Instalacja pakietu wymaga `sudo`. Sam program uruchamiaj zawsze bez sudo, na koncie, na którym salon będzie działał na co dzień.

### Linux: instalacja pakietu DEB

Przejdź do folderu z pobranym plikiem, sprawdź sumę i zainstaluj pakiet razem z narzędziem do certyfikatów `libnss3-tools`:

```bash
cd ~/Pobrane 2>/dev/null || cd ~/Downloads
echo "a21337657ce864f40b625339a053289ce30e89a451d91de8c2cc4f91fba3bf46  SalonFryzjerski-4.1.5-Linux-amd64.deb" | sha256sum -c -
sudo apt install ./SalonFryzjerski-4.1.5-Linux-amd64.deb libnss3-tools
```

Kontynuuj tylko, gdy `sha256sum` wypisze `SalonFryzjerski-4.1.5-Linux-amd64.deb: OK`. Zapis `./` przed nazwą pliku jest wymagany. Plik DEB można też otworzyć dwukrotnym kliknięciem w instalatorze pakietów. Pakiet instaluje program w `/opt/salon-fryzjerski`, polecenie `salon-fryzjerski` i pozycję **Salon Fryzjerski** w menu aplikacji (kategoria Biuro).

Uruchom program z menu aplikacji: **Salon Fryzjerski**. Nie uruchamiaj go przez sudo. Pojawi się okno serwera (rozdział „Okno serwera”). W terminalu to samo daje polecenie:

```bash
salon-fryzjerski
```

### Linux: pierwsze uruchomienie

1. W oknie serwera sprawdź ścieżkę (`/home/…/SalonFryzjerski`) i komunikat „Nie znaleziono bazy”. Kliknij **Nowy salon** i potwierdź folder.
2. Wypełnij kreator w przeglądarce (rozdział „Pierwsze uruchomienie: kreator salonu”).
3. Przy wariancie **Komputer i telefony** program dodaje certyfikat salonu do zaufanych w przeglądarkach konta (Chrome/Chromium, Firefox). Wymaga to pakietu `libnss3-tools`. Bez niego przeglądarka pokaże ostrzeżenie o certyfikacie, a przy starcie z terminala program wypisze „zainstaluj pakiet libnss3-tools (sudo apt install libnss3-tools) i uruchom program ponownie”. Po dodaniu certyfikatu uruchom przeglądarkę ponownie.
4. W oknie serwera zaznacz **Start po zalogowaniu do systemu** i ewentualnie kliknij **Utwórz skrót na pulpicie**. W Ubuntu na skrócie na pulpicie wybierz prawym przyciskiem **Zezwól na uruchamianie**.

### Linux: zapora, adres IP, usypianie

Przy wariancie **Komputer i telefony**, jeśli działa zapora ufw, zezwól na porty programu i strony certyfikatu tylko z sieci lokalnej (dopasuj zakres do swojej sieci, np. 192.168.1.0/24):

```bash
sudo ufw status
sudo ufw allow from 192.168.1.0/24 to any port 8501 proto tcp
sudo ufw allow from 192.168.1.0/24 to any port 8502 proto tcp
```

Adres komputera w sieci lokalnej:

```bash
hostname -I
```

Ustaw w routerze rezerwację DHCP dla tego komputera (adres MAC: `ip link`). Wyłącz usypianie (Ustawienia → Zasilanie → Automatyczne wstrzymywanie: wyłączone) albo poleceniem:

```bash
sudo systemctl mask sleep.target suspend.target hibernate.target hybrid-sleep.target
```

Cofnięcie: to samo polecenie z `unmask` zamiast `mask`.

### Linux: aktualizacja z 4.0.1 lub 4.1.x

1. Umów przerwę, wykonaj w programie **Kopie zapasowe → Zrób kopię teraz** i sprawdź datę.
2. Zatrzymaj stary serwer: **Ctrl+C** w terminalu, w którym działa AppImage lub źródła 4.0.1–4.1.1 (albo **Zatrzymaj i zamknij program** w wersji 4.1.2–4.1.4). Zamknięcie przeglądarki nie wystarcza. Usuń dawny autostart starego pliku (np. własny wpis w „Programy startowe”). Sprawdź, czy port jest wolny:

```bash
ss -ltnp | grep -E ':(8501|8502)\b' || echo "Porty wolne"
```

3. Wykonaj pełną kopię katalogu danych. Jeśli dane są w innym miejscu, zmień wartość DANE:

```bash
DANE="$HOME/SalonFryzjerski"
KOPIA="$HOME/Salon-kopia-$(date +%Y%m%d-%H%M%S)"
if [ -s "$DANE/salon4.db" ] && [ ! -e "$KOPIA" ]; then
  cp -a -- "$DANE" "$KOPIA" &&
  diff -qr -- "$DANE" "$KOPIA" &&
  printf 'Kopia zgodna: %s\n' "$KOPIA"
else
  echo "STOP: sprawdź bazę lub nazwę katalogu kopii."
fi
```

Kontynuuj tylko po komunikacie **Kopia zgodna**. Zapisz wyświetloną ścieżkę i skopiuj kopię także na nośnik poza komputerem. Nie usuwaj plików -wal ani -shm.

4. Zainstaluj pakiet DEB (rozdział „instalacja pakietu DEB”) i uruchom **Salon Fryzjerski** z menu.
5. W oknie serwera sprawdź ścieżkę i podsumowanie bazy (nazwa, wersja, klienci, wizyty, ostatnia wizyta). Jeśli widać „Nie znaleziono bazy”, nie klikaj **Nowy salon**. Wskaż właściwy folder przyciskiem **Wskaż inny folder danych**.
6. Kliknij **Aktualizuj z kopią zapasową**. Kopia przed zmianą wersji trafi do `kopie/aktualizacje`.
7. Przy przejściu z 4.0.1 przejdź kreator uzgodnienia. Zaznacz **Start po zalogowaniu do systemu**. Starego pliku AppImage nie usuwaj do odbioru, ale go nie uruchamiaj.

(Zalecane) **Próba na kopii:** `cp -a -- "$KOPIA" "$HOME/Salon-proba"`, w oknie serwera **Wskaż inny folder danych** → `Salon-proba`, sprawdź dane, zatrzymaj serwer i wskaż z powrotem właściwy folder. Na czas próby odłącz telefony.

**Kolejne wydania:** zatrzymaj serwer w oknie, wykonaj kopię jak w kroku 3, `sudo apt install ./SalonFryzjerski-<wersja>-Linux-amd64.deb`, uruchom z menu i potwierdź bazę. Po aktualizacji do 4.1.5 wszyscy logują się ponownie.

**Prawa katalogu danych (od 4.1.5):** przy starcie program ustawia katalogowi danych prawa `700`, a nowe pliki (baza, zdjęcia, kopie) tworzy tylko dla konta, na którym działa. Inne konta na tym komputerze nie mają do nich dostępu. Sprawdzisz to poleceniem `ls -ld ~/SalonFryzjerski` (wynik zaczyna się od `drwx------`). Jeśli kopie ZIP odczytuje inne konto (np. skrypt kopii), daj mu dostęp świadomie, do samego folderu kopii.

### Linux: odinstalowanie

Zatrzymaj serwer i odznacz autostart w oknie serwera, a następnie:

```bash
sudo apt remove salon-fryzjerski
```

Katalog `~/SalonFryzjerski` i pliki `~/.salon-fryzjerski-4*` zostają.

### Linux: AppImage (alternatywa dla DEB)

AppImage jest przenośny i działa na innych dystrybucjach Linux x86_64 (glibc 2.28 lub nowszy). Przenieś plik w stałe miejsce, sprawdź sumę i nadaj prawo uruchamiania:

```bash
mkdir -p ~/Programy && mv ~/Pobrane/SalonFryzjerski-4.1.5-x86_64.AppImage ~/Programy/
cd ~/Programy
echo "bb0794206287facdae7d4ab053f36b59b58b16a695707de515b5810cbf11a8d1  SalonFryzjerski-4.1.5-x86_64.AppImage" | sha256sum -c -
chmod +x SalonFryzjerski-4.1.5-x86_64.AppImage
./SalonFryzjerski-4.1.5-x86_64.AppImage
```

Bez FUSE (komunikat o `libfuse.so.2`) uruchom tak:

```bash
./SalonFryzjerski-4.1.5-x86_64.AppImage --appimage-extract-and-run --okno
```

Albo doinstaluj FUSE 2: `sudo apt install libfuse2` (Ubuntu 24.04: `libfuse2t64`). Ścieżka do AppImage nie może zawierać znaków specjalnych (cudzysłów, `$`, `%`, odwrotny ukośnik). Po przeniesieniu lub zmianie nazwy pliku odśwież w oknie serwera autostart (odznacz i zaznacz) oraz skrót na pulpicie. Okno zapyta wtedy ponownie o potwierdzenie bazy. Przed usunięciem AppImage wyłącz autostart.

## Pierwsze uruchomienie: kreator salonu

Ten rozdział dotyczy obu systemów. Kreator działa tylko na komputerze serwera (adres `http://127.0.0.1:8501` albo `http://localhost:8501`). Otwarty z innego urządzenia lub pod adresem sieciowym pokazuje tylko napis „Kreator otwórz na komputerze salonu pod adresem http://localhost.”. Telefony podłączysz po nim.

1. Wybierz, jak salon będzie korzystać z programu:

    - **Tylko na tym komputerze** – program dostępny tylko na komputerze recepcji (`http://localhost:8501`), bez certyfikatu i bez telefonów. Nie otwieraj portów zapory.
    - **Komputer i telefony** – HTTPS w sieci salonu z certyfikatem salonu. Typowy wybór, gdy fryzjerki pracują na telefonach.
    - **Zaawansowane** – program przyjmuje połączenia tylko z tego komputera na podanym porcie lokalnym, a dostęp z zewnątrz zapewnia osobno skonfigurowany serwer pośredniczący HTTPS (Caddy, nginx), tunel lub VPN. Program sam nie konfiguruje VPN ani domeny. Nie wystawiaj HTTP do internetu.

   Wybór zmienisz później w **Więcej → Bezpieczeństwo i dostęp → Udostępnianie**. Przy aktualizacji istniejącego salonu zostają dotychczasowe ustawienia.

![Kreator – wybór dostępu do programu](zrzuty/k-kreator-dostep.png)

**Rys. 12. Kreator – wybór dostępu do programu**

Objaśnienie numerów na zrzucie:

- **1** – Tylko na tym komputerze – bez sieci, certyfikatu i telefonów (domyślnie)
- **2** – Komputer i telefony – HTTPS w sieci salonu, z certyfikatem salonu
- **3** – Zaawansowane – własny serwer pośredniczący, VPN lub domena z HTTPS
- **4** – tylko w wariancie Zaawansowane: port lokalny i zewnętrzny adres HTTPS

<!-- koniec objaśnień -->

2. Podaj nazwę salonu, imię i nazwisko właścicielki, sześciocyfrowy PIN oraz osobne hasło administratora. Użyj co najmniej 12 znaków i dwóch rodzajów znaków, np. liter i cyfr.

![Kreator pierwszego uruchomienia](zrzuty/k-kreator.png)

**Rys. 13. Kreator pierwszego uruchomienia**

Objaśnienie numerów na zrzucie:

- **1** – sposób korzystania: Tylko na tym komputerze / Komputer i telefony / Zaawansowane
- **2** – nazwa salonu (widoczna w nagłówku, na dokumentach i w certyfikacie)
- **3** – imię i nazwisko właścicielki
- **4** – PIN właścicielki – 6 cyfr, do codziennego logowania
- **5** – hasło administratora (min. 12 znaków) i powtórzenie
- **6** – „Zapisz i utwórz kod odzyskiwania”

<!-- koniec objaśnień -->

3. Kliknij **Zapisz i utwórz kod odzyskiwania**. Przepisz kod albo od razu kliknij **Pobierz kartkę PDF do wydruku**. Kartkę można pobrać tylko raz i tylko przez 30 minut od utworzenia kodu. Później program pokaże „Kartkę z kodem można pobrać tylko raz, zaraz po jego utworzeniu.”. Sprawdź czytelność i przechowuj kartkę poza komputerem, z dala od stanowiska obsługi.

![Kod odzyskiwania po kreatorze](zrzuty/k-kod-odzyskiwania.png)

**Rys. 14. Kod odzyskiwania po kreatorze**

Objaśnienie numerów na zrzucie:

- **1** – kod odzyskiwania – przepisz na kartkę albo wydrukuj PDF
- **2** – kartka PDF z kodem (do wydruku)
- **3** – „Zapisałam kod – dalej”

<!-- koniec objaśnień -->

4. Po **Zapisałam kod – dalej** program pokazuje „Podstawowe dane zapisane”. Przy wariancie **Komputer i telefony** jest tu sekcja **Sprawdź certyfikat salonu** z odciskiem dla Windows (SHA-1) i SHA-256. Zanotuj lub zostaw ekran otwarty, aby porównać odcisk z oknem certyfikatu Windows i z telefonami. Zapora: zezwalaj tylko w zaufanej sieci prywatnej.

![Kreator zakończony (wariant Komputer i telefony)](zrzuty/k-gotowe.png)

**Rys. 15. Kreator zakończony (wariant Komputer i telefony)**

Objaśnienie numerów na zrzucie:

- **1** – kolejne kroki po zalogowaniu: grafik, fryzjerki, cennik
- **2** – odciski certyfikatu salonu – porównaj z oknem certyfikatu Windows (SHA-1) i z telefonem (SHA-256)
- **3** – „Przejdź do logowania” – program uruchomi się ponownie z HTTPS

<!-- koniec objaśnień -->

5. Kliknij **Przejdź do logowania**. Program uruchamia się ponownie. Ekran „Uruchamianie programu” pokazuje „Czekam na gotowość serwera…”. W Windows potwierdź w tym czasie okno certyfikatu (tylko przy zgodnym odcisku). Nie zamykaj okna serwera. Gdy serwer jest gotowy, przeglądarka sama otwiera logowanie.

![Ponowne uruchamianie po kreatorze](zrzuty/k-restart.png)

**Rys. 16. Ponowne uruchamianie po kreatorze**

Objaśnienie numerów na zrzucie:

- **1** – kroki uruchamiania; przy HTTPS w Windows potwierdź okno certyfikatu tylko przy zgodnym odcisku
- **2** – „Czekam na gotowość serwera…” – logowanie otworzy się samo

<!-- koniec objaśnień -->

Jeśli po około 2,5 minuty serwer nie jest gotowy, ekran pokazuje komunikat o błędzie i link „Otwórz logowanie po potwierdzeniu gotowości w oknie serwera”. Sprawdź wtedy okno serwera (czy widać „Serwer działa”) i otwórz program przyciskiem **Otwórz program**. Jeżeli przeglądarka nie ufa certyfikatowi, sprawdź jego instalację i uruchom przeglądarkę ponownie. Nie omijaj ostrzeżeń.

6. Zaloguj się PIN-em właścicielki, sprawdź **Więcej → O programie** (wersja 4.1.5) i nazwę salonu. Skonfiguruj zespół, cennik, grafik, magazyn i kopie. Kolejność opisuje podręcznik właścicielki.

![Logowanie na komputerze w salonie](zrzuty/l-logowanie.png)

**Rys. 17. Logowanie na komputerze w salonie**

Objaśnienie numerów na zrzucie:

- **1** – wybrany profil właścicielki (inny profil: „Zmień”)
- **2** – PIN właścicielki
- **3** – „Zaloguj”
- **4** – „Podłącz telefon” – kody QR: instalacja certyfikatu i adres programu dla telefonów
- **5** – „Nie pamiętam hasła administratora” – ustawienie nowego hasła kodem odzyskiwania

<!-- koniec objaśnień -->

## Kreator uzgodnienia po aktualizacji z 4.0.1

Rozdział dotyczy obu systemów.

Przejście z 4.1.0 lub 4.1.1 nie zmienia schematu, nie powtarza zakończonego kreatora i nie poprawia wstecz wcześniej przyjętych faktur. Przy przejściu z 4.0.1 właścicielka loguje się i potwierdza dostęp osobnym hasłem administratora.

Dopóki kreator nie jest zakończony, fryzjerki pracują normalnie w kalendarzu, ale finanse i rozliczenia miesięcy są zablokowane. Zrzuty kreatora z opisem pól znajdziesz w podręczniku właścicielki (rozdział „Kreator uzgodnienia po aktualizacji”). Tu najważniejsze ekrany:

![Uzgodnienie danych po aktualizacji](zrzuty/u-blokada.png)

**Rys. 18. Uzgodnienie danych po aktualizacji**

Objaśnienie numerów na zrzucie:

- **1** – liczba pozycji do uzgodnienia
- **2** – bieżąca pozycja: opis, dane historyczne, decyzja
- **3** – lista wszystkich pozycji – kliknij, aby przejść do wybranej
- **4** – komunikat: finanse są zablokowane do zakończenia uzgodnienia

<!-- koniec objaśnień -->

1. Sprawdź usługi damskie i męskie oraz możliwe duplikaty wizyt. Porównaj wpisy z kalendarzem i płatnościami.
2. Uzgodnij koszty, identyfikatory faktur i powiązania. Wskaż właściwy dokument przy duplikacie. Sprawdź osobno powtórzone partie i nadmiarowe koszty, bo samo wskazanie duplikatu dokumentu nie naprawia wszystkich ruchów.
3. Sprawdź historię zatrudnienia, podstaw i stawek. Oddziel zaliczki od potrąceń. Porównaj kwoty z rzeczywistymi wypłatami.
4. Zweryfikuj historyczne koszty brutto FIFO oraz ilości pozostałe w partiach. Nie przyjmuj ponownie dawnych dostaw. Porównaj ilości ze spisem i dokumentami.
5. Dla każdej pozycji wpisz podstawę decyzji, zaznacz poprawność i wybierz **Zapisz decyzję**. Możesz przerwać po zapisaniu. Gdy coś jest niejasne, nie zatwierdzaj całości.
6. Po sprawdzeniu wszystkich pozycji potwierdź kompletność i wybierz **Zakończ kreator**. Otwórz nieaktualne raporty i wybierz **Przelicz ponownie**. Sprawdź nowe wersje i archiwum.

Tryb administratora wyłącza się po 5 minutach bezczynności. Przy dłuższym czytaniu listy zapisz decyzję i w razie potrzeby wpisz hasło ponownie. Zapisane decyzje zostają.

![Uzgodnienie – zasady](zrzuty/u-zasady.png)

**Rys. 19. Uzgodnienie – zasady**

Objaśnienie numerów na zrzucie:

- **1** – ostatnia pozycja „zasady” – potwierdzenie modelu brutto i kompletności
- **2** – uzasadnienie
- **3** – „Zapisz decyzję”; po wszystkich pozycjach pojawi się „Zakończ kreator”

<!-- koniec objaśnień -->

## Telefony i bezpieczne połączenie

Telefony łączą się tylko przy trybie HTTPS (wariant **Komputer i telefony**).

1. Na komputerze zaloguj się jako właścicielka, wybierz **Więcej → Tryb administratora → Włącz na maks. 30 minut**, a następnie **Bezpieczeństwo i dostęp**. W sekcji **Udostępnianie** sprawdź tryb HTTPS. Sprawdź też adres komputera dla telefonów i kliknij **Sprawdź połączenie**. Domyślne porty to 8501 dla programu oraz 8502 dla strony certyfikatu.

![Bezpieczeństwo i dostęp](zrzuty/l-bezpieczenstwo.png)

**Rys. 20. Bezpieczeństwo i dostęp**

Objaśnienie numerów na zrzucie:

- **1** – Blokada administratora – minuty bezczynności (1–30, domyślnie 5)
- **2** – zmiana hasła administratora
- **3** – nowy kod odzyskiwania i kartka PDF
- **4** – zablokowane logowania – „Odblokuj”
- **5** – Udostępnianie: tylko ten komputer / HTTPS / serwer pośredniczący / HTTP; porty i adresy
- **6** – certyfikat salonu: ważność, odcisk, pobranie, odświeżenie
- **7** – adresy programu z kodami QR i test połączenia
- **8** – dziennik logowań

<!-- koniec objaśnień -->

![Udostępnianie – sposób dostępu do programu](zrzuty/l-udostepnianie.png)

**Rys. 21. Udostępnianie – sposób dostępu do programu**

Objaśnienie numerów na zrzucie:

- **1** – Tylko ten komputer – bez sieci, certyfikatu i telefonów
- **2** – HTTPS – komputer i telefony w sieci salonu (z certyfikatem salonu)
- **3** – za serwerem pośredniczącym (zaawansowane)
- **4** – HTTP bez szyfrowania – tylko do rozwiązywania problemów
- **5** – „Zapisz udostępnianie” – działa po ponownym uruchomieniu serwera

<!-- koniec objaśnień -->

Zmiana trybu udostępniania lub portów działa po ponownym uruchomieniu programu (okno serwera: **Zatrzymaj i zamknij program**, potem uruchom ponownie). Restart wylogowuje wszystkie urządzenia. Przy trybie **Tylko ten komputer** program po restarcie przyjmuje połączenia tylko z tego komputera. Nie otwieraj wtedy portów zapory.

2. Podłącz telefon do tej samej zaufanej sieci lokalnej, nie do Wi-Fi dla gości. Przy kilku kartach sieciowych wybierz adres osiągalny z telefonu i kliknij **Zapisz adres**. Po zmianach udostępniania uruchom serwer ponownie.
3. Zeskanuj najpierw kod **Instalacja certyfikatu na telefonie** z ekranu logowania lub przycisk **QR: Instalacja certyfikatu na telefonie** w oknie serwera. Certyfikat CA pozwala urządzeniu ufać wystawcy. Instaluj go tylko za zgodą właściciela urządzenia i po weryfikacji z administratorem. Porównaj odcisk SHA-256 certyfikatu z panelem na komputerze, nie z sumą instalatora. Przy różnicy przerwij.

![Strona instalacji certyfikatu na telefonie](zrzuty/t-certyfikat.png)

**Rys. 22. Strona instalacji certyfikatu na telefonie**


4. **Android:** pobierz certyfikat salonu. W wyszukiwarce ustawień wpisz „certyfikat”, wybierz instalację certyfikatu CA i wskaż **certyfikat-salonu.crt** z Pobranych. Potwierdź dopiero po sprawdzeniu pochodzenia.
5. **iPhone:** w Safari pobierz profil. W ustawieniach wybierz **Pobrano profil → Instaluj**, a następnie **Ogólne → To urządzenie → Ustawienia zaufania certyfikatów** i włącz zaufanie tylko dla zweryfikowanego certyfikatu salonu.
6. Następnie zeskanuj kod telefonu (**QR: Telefony w Wi-Fi salonu** w oknie serwera) albo wybierz **Otwórz aplikację salonu**. Sprawdź HTTPS bez ostrzeżeń. W menu przeglądarki lub udostępniania wybierz dodanie do ekranu głównego. Uruchom skrót i sprawdź własny profil oraz dzisiejszy kalendarz.

![Ekran logowania – wybór profilu](zrzuty/t-logowanie-profile.png)

**Rys. 23. Ekran logowania – wybór profilu**

Objaśnienie numerów na zrzucie:

- **1** – dotknij swojego imienia

<!-- koniec objaśnień -->

Nazwy menu telefonu zależą od systemu. Skrót nie zastępuje serwera. Komputer musi działać i nie może zasypiać podczas pracy. Po każdym ponownym uruchomieniu serwera osoby na telefonach wpisują PIN ponownie. Po zmianie adresu sieciowego użyj **Odśwież adresy**, sprawdź QR i popraw skróty. Nie generuj nowego certyfikatu salonu tylko z powodu zmiany adresu. Nowy urząd certyfikacji wymaga ponownej konfiguracji zaufania.

## Kopie i odzyskiwanie

### Harmonogram i próba odtworzenia

1. W **Więcej → Kopie zapasowe** ustaw folder, częstotliwość, godzinę, ewentualny dzień tygodnia i liczbę zachowywanych kopii. Wybierz porę, gdy serwer działa, i **Zapisz harmonogram**.
2. Użyj **Zrób kopię teraz**. Sprawdź czas, rozmiar i listę zapisanych kopii. Pobierz ZIP i zachowaj go poza komputerem z ograniczonym dostępem. Kopia z programu zawiera bazę, zdjęcia i ustawienia udostępniania, ale nie zawiera kluczy certyfikatu. Pełna kopia z kluczami powstaje przy aktualizacji w `kopie/aktualizacje`. Przed aktualizacją zachowaj dodatkowo pełny katalog.
3. Sprawdź odtworzenie ZIP na osobnym, pustym folderze: w oknie serwera **Wskaż inny folder danych** → pusty folder → **Przywróć salon z kopii ZIP**. Zweryfikuj ostatnią wizytę, zdjęcia, stany i raport, zatrzymaj serwer i wskaż z powrotem właściwy folder. Odłącz w tym czasie telefony. Zapisz datę udanej próby. Nie testuj przywracania na działającym salonie.

![Kopie zapasowe](zrzuty/l-kopie.png)

**Rys. 24. Kopie zapasowe**

Objaśnienie numerów na zrzucie:

- **1** – „Zrób kopię teraz”
- **2** – folder kopii (najlepiej dysk zewnętrzny lub sieciowy)
- **3** – częstotliwość, godzina, dzień tygodnia, ile kopii trzymać
- **4** – „Zapisz harmonogram”
- **5** – zapisane kopie – „Pobierz”
- **6** – przywracanie: plik ZIP kopii
- **7** – wpisz PRZYWRÓĆ i „Przywróć dane”

<!-- koniec objaśnień -->

Gdy folder kopii jest na dysku USB, sprawdź przed godziną kopii, czy dysk jest podłączony i zapisywalny:

```bash
ls -l /media/$USER/
df -h /media/$USER/KOPIE
```

Na Windows w polu folderu kopii podaj np. `E:\KopieSalon` (litera dysku USB). Sprawdź w PowerShell, czy dysk jest podłączony i ma wolne miejsce:

```powershell
Get-PSDrive E
Test-Path E:\KopieSalon
```

Literę dysku USB przypisz na stałe w **Zarządzanie dyskami** (prawy przycisk na Start), żeby po ponownym podłączeniu nie zmieniła się.

### Przywrócenie ZIP a powrót do poprzedniej wersji

**Przywrócenie danych w aplikacji** zastępuje aktualny stan. Wstrzymaj pracę na wszystkich urządzeniach, zabezpiecz bieżące dane i ustal, co dopisano od dnia kopii. Używaj wyłącznie własnego, sprawdzonego ZIP. W **Kopie zapasowe → Przywróć z kopii** wskaż ZIP, wpisz **PRZYWRÓĆ** i wybierz **Przywróć dane**. Program wykonuje kopię bieżącego stanu, kończy sesje przed zastąpieniem danych i sprawdza bazę po odtworzeniu. Potem otwiera ekran logowania z komunikatem „Przywrócono dane z kopii. Poprzedni stan zapisano jako … Odśwież program na pozostałych urządzeniach.”. Wszyscy logują się ponownie. Po zalogowaniu porównaj ostatnie wizyty, zdjęcia i ustawienia. Nie wczytuj tu archiwum źródeł.

Od wersji 4.1.5 program sprawdza kopię, zanim zastąpi dane. Gdy coś się nie zgadza, pokazuje komunikat i zostawia obecne dane bez zmian:

| Komunikat | Co zrobić |
|---|---|
| „Plik kopii jest za duży (maksymalnie 500 MB). Nie zmieniono danych.” albo strona z napisem „Przesłany plik jest za duży.” | Plik ZIP ma więcej niż 500 MB. Sprawdź, czy to właściwa kopia z programu. Przenieś salon przez okno serwera (**Przywróć salon z kopii ZIP** w pustym folderze). |
| „Baza w kopii jest za duża. Nie zastąpiono danych.” | Baza w ZIP ma więcej niż 4 GB. To nie jest zwykła kopia salonu. |
| „Plik zdjecia/… w kopii jest za duży. Nie zastąpiono danych.” | Zdjęcie w ZIP ma więcej niż 25 MB. Program sam takich nie zapisuje. Użyj innej kopii. |
| „Kopia po rozpakowaniu jest za duża. Nie zastąpiono danych.” | Po rozpakowaniu kopia miałaby więcej niż 8 GB. Użyj innej kopii. |
| „Za mało wolnego miejsca na dysku, aby bezpiecznie przywrócić kopię. Nie zastąpiono danych.” | Zwolnij miejsce na dysku z katalogiem danych i spróbuj ponownie. |
| „Kopia ZIP jest uszkodzona lub zawiera kilka baz.” | Pobierz kopię jeszcze raz albo użyj wcześniejszej. |

- Komunikat „Przywrócono dane i sprawdzono bazę. Nie udało się usunąć plików tymczasowych. Nie powtarzaj odtwarzania…”: dane są przywrócone. Nie powtarzaj operacji. Pozostałe pliki tymczasowe mogą zawierać dane klientów. Zabezpiecz je i poproś administratora o sprawdzenie.
- Komunikat „Nie zakończono przywracania. Dane mogły się zmienić… Kopia poprzedniego stanu: …”: przerwij pracę i zachowaj stan danych oraz wskazany ZIP sprzed operacji. Sprawdź odtworzenie w oddzielnym pustym folderze (okno serwera).

**Przeniesienie salonu na inny komputer lub do nowego folderu:** w oknie serwera wybierz pusty folder i **Przywróć salon z kopii ZIP**. Klucz sesji jest generowany ponownie. Zwykła kopia z programu nie zawiera kluczy certyfikatu. Powstanie więc nowy certyfikat salonu, a telefony trzeba skonfigurować ponownie. Sprawdź adresy sieciowe, certyfikat i harmonogram kopii po przeniesieniu. Jeśli ustawiono SALON_DANE, zmień tę zmienną na nowy folder przed następnym startem.

**Powrót po nieudanej aktualizacji:** zatrzymaj nowy serwer, zachowaj osobno stan po awarii i odtwórz pełną kopię sprzed aktualizacji w osobnym, pustym folderze. Uruchom poprzedni program z SALON_DANE wskazującym ten folder. Nie otwieraj zaktualizowanej bazy starszym programem i nie kasuj żadnej z baz. Wpisy powstałe po wykonaniu kopii nie występują w archiwum. Porównaj je i uzgodnij przed powrotem do pracy. Wersja 4.0.1 ma znane błędy rozliczeń, więc nie traktuj jej jako docelowego rozwiązania.

### Utrata dostępu

- **PIN pracownika:** właścicielka może go zmienić w **Kadra i cennik**. Po zmianie ta osoba musi zalogować się nowym PIN-em na każdym urządzeniu. Po 5 nieudanych próbach na jednym urządzeniu albo 30 ze wszystkich urządzeń razem odczekaj 15 minut lub użyj **Odblokuj** w **Bezpieczeństwo i dostęp → Zablokowane logowania**.
- **Hasło administratora:** użyj formularza odzyskiwania i kodu z kartki. Podaj nowe hasło i opcjonalnie nowy sześciocyfrowy PIN właścicielki. Nowy kod wygenerowany w panelu unieważnia poprzedni. Zabezpiecz aktualną kartkę.
- **Brak kodu:** uprawniona właścicielka może po zatrzymaniu serwera i zabezpieczeniu pełnej kopii użyć lokalnej funkcji **--nowe-haslo** na komputerze z właściwym katalogiem danych. Dlatego chroń dostęp do konta systemowego i kopii.

Odzyskiwanie hasła kodem z kartki: na ekranie logowania wybierz **Nie pamiętam hasła administratora**, wpisz kod, nowe hasło (dwa razy) i opcjonalnie nowy PIN.

![Odzyskiwanie hasła administratora](zrzuty/l-odzyskiwanie.png)

**Rys. 25. Odzyskiwanie hasła administratora**

Objaśnienie numerów na zrzucie:

- **1** – kod odzyskiwania z kartki
- **2** – nowe hasło (min. 12 znaków) i powtórzenie
- **3** – opcjonalnie nowy PIN właścicielki
- **4** – „Ustaw nowe hasło”

<!-- koniec objaśnień -->

Nowy kod odzyskiwania (unieważnia poprzedni) utworzysz w trybie administratora w **Bezpieczeństwo i dostęp → Utwórz nowy kod i kartkę PDF**:

![Nowy kod odzyskiwania](zrzuty/l-kod-odzyskiwania.png)

**Rys. 26. Nowy kod odzyskiwania**

Objaśnienie numerów na zrzucie:

- **1** – kod odzyskiwania – zapisz na kartce
- **2** – kartka PDF do wydruku (do pobrania tylko raz)
- **3** – „Zapisałam kod – dalej”

<!-- koniec objaśnień -->

Ustawienie hasła bez kodu (po zatrzymaniu serwera i wykonaniu pełnej kopii katalogu). Program zapyta w terminalu o nowe hasło i PIN (wpisywane znaki nie są widoczne) i wypisze nowy kod odzyskiwania. Linux (pakiet DEB):

```bash
salon-fryzjerski --nowe-haslo
```

Przy AppImage: `./SalonFryzjerski-4.1.5-x86_64.AppImage --nowe-haslo`. Przy danych w innym folderze dodaj na początku `SALON_DANE="/ścieżka/do/danych"`.

Windows: zainstalowany `Salon.exe` jest programem okienkowym bez konsoli, więc nie zapyta o hasło. Użyj wariantu ze źródeł z dodatku „Uruchomienie ze źródeł” (polecenie `--nowe-haslo` na końcu dodatku).

## Diagnostyka i odbiór

| Objaw | Co sprawdzić |
|---|---|
| Pusty salon po uruchomieniu | Zatrzymaj serwer. Nie kończ nowego kreatora. Sprawdź konto systemowe, folder w oknie serwera, SALON_DANE i plik salon4.db. |
| „Salon już działa. Zatrzymaj poprzednią wersję.” / „Port … niedostępny” | Działa już inny serwer (stara wersja, drugi autostart). Linux: `ss -ltnp | grep 8501`. Windows: patrz „Windows: diagnostyka”. Nie uruchamiaj drugiego procesu na tej samej bazie. |
| „Nieobsługiwana wersja programu: …” | Baza pochodzi z wersji spoza zakresu 4.0.0–4.1.5 (np. nowszej). Nie zmieniaj jej. Użyj właściwego programu albo kopii. |
| Po restarcie wszyscy wylogowani | Tak działa program od 4.1.3. Każda osoba wpisuje PIN, właścicielka także hasło administratora. |
| Tryb administratora „sam się wyłącza” | Limit bezczynności (domyślnie 5 min, Bezpieczeństwo i dostęp) i maks. 30 min od wpisania hasła. |
| Telefon nie łączy się, komputer działa | Sprawdź tryb udostępniania (HTTPS), adres QR, sieć gościnną, izolację urządzeń, uśpienie i zaporę. Dostęp ogranicz do zaufanej sieci lokalnej. Nie przekierowuj portów na internet. |
| Ostrzeżenie HTTPS na komputerze | Linux: zainstaluj `libnss3-tools` i uruchom program oraz przeglądarkę ponownie. Windows: sprawdź certyfikat w `certmgr.msc` (rozdział Windows). |
| Ostrzeżenie HTTPS na telefonie | Sprawdź nazwę/adres, datę urządzenia, ważność i odcisk certyfikatu. Nie loguj się przez niezaufane połączenie. |
| Zatrzymywanie trwa długo | Po 14 s okno pokazuje dziennik i **Zakończ awaryjnie**. Sprawdź `.salon-fryzjerski-4.log` w folderze domowym, zanim zamkniesz awaryjnie. |
| Nie wykonano kopii | Sprawdź, czy nośnik był podłączony, czy folder jest zapisywalny i czy jest wolne miejsce. Wykonaj ręczną kopię i zweryfikuj jej czas. |
| Brak dostępu do rozliczeń | Sprawdź profil, tryb administratora i niezakończone uzgodnienie danych. |
| Błąd powtarza się | W **Ustawienia salonu → Zgłoś błąd** pobierz plik zgłoszenia. Sprawdź jego zawartość, dopisz kroki i oczekiwany wynik. Dołącz **Diagnostyka** z okna serwera. Nie dołączaj bazy, kodu odzyskiwania ani faktur klientów. |

**Odbiór przed otwarciem:** sprawdź wersję 4.1.5 (**Więcej → O programie** i **Diagnostyka** w oknie serwera), nazwę salonu, ostatnie terminy, zgodność kasy i magazynu, logowanie na telefonie, autostart po ponownym uruchomieniu komputera oraz datę kopii. Sprawdź też, że po restarcie serwera telefony wymagają ponownego PIN-u. Na bazie testowej sprawdź dodatkowo rezerwację, jednokrotne rozliczenie, płatność dzieloną, ruch materiału i raport. Nie zapisuj fikcyjnych obrotów w bazie produkcyjnej.

## Dodatek: uruchomienie ze źródeł (serwis)

Tylko dla serwisu, gdy instalator nie wystarcza (np. `--nowe-haslo` w Windows, diagnostyka). To nie jest drugi serwer. Zatrzymaj najpierw zainstalowany program. Potrzebny jest Python 3.12 x64 (Windows: instalator ze strony [python.org](https://www.python.org/downloads/windows/) z zaznaczonym „Add python.exe to PATH”). Na stronie wydania pobierz **Source code (zip)**. Tego archiwum nie ma w `SUMY-SHA256.txt`, więc pobieraj je tylko ze strony wydania v4.1.5. Rozpakuj je poza katalog danych, np. do `C:\Serwis\salon-fryzjerski-4.1.5`.

Windows (PowerShell, w folderze z plikiem `uruchom_salon.py`):

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r wymagania.txt
$env:SALON_DANE = "$env:USERPROFILE\SalonFryzjerski"
.\.venv\Scripts\python.exe uruchom_salon.py --nowe-haslo
```

Linux:

```bash
sudo apt install python3-venv python3-tk
python3 -m venv .venv
.venv/bin/python -m pip install -r wymagania.txt
SALON_DANE="$HOME/SalonFryzjerski" .venv/bin/python uruchom_salon.py --okno --aktualizuj
```

Zamiast `--nowe-haslo` możesz użyć `--okno --aktualizuj` (okno serwera bez przycisków nowego salonu) albo `--konsola --aktualizuj` (bez okna, zatrzymanie przez Ctrl+C). Jeżeli instalacja bibliotek zgłosiła błąd, przerwij przed uruchomieniem. Po pracy serwisowej uruchamiaj salon znowu z menu Start lub menu aplikacji.
