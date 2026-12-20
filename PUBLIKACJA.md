# Salon Fryzjerski 4.1.4 | Publikacja z Ubuntu

Nie usuwaj ani nie przesuwaj tagu v4.1.3. Do wysłania wystarczy archiwum źródłowe. GitHub Actions zbuduje własne instalatory. Nie wgrywaj katalogu danych salonu ani lokalnych pakietów do repozytorium.

## Przygotowanie i test bez wysyłania

Zapisz ZIP jako salon-fryzjerski-4.1.4-zrodla.zip w katalogu Pobrane. Nie rozpakowuj do poprzedniej wersji. Użyj Ubuntu z Pythonem 3.12, np. 24.04. Wklej blok:

```bash
(
set -e
sudo apt update
sudo apt install -y git gh rsync unzip python3-venv
ZIP="$(xdg-user-dir DOWNLOAD 2>/dev/null || echo "$HOME/Pobrane")/salon-fryzjerski-4.1.4-zrodla.zip"
test -f "$ZIP" || ZIP="$HOME/Pobrane/salon-fryzjerski-4.1.4-zrodla.zip"
test -f "$ZIP" || { echo "Sprawdź nazwę i położenie ZIP"; exit 1; }
mkdir "$HOME/Salon-414"
unzip -q "$ZIP" -d "$HOME/Salon-414"
cd "$HOME/Salon-414/salon-fryzjerski-4.1.4"
bash wydaj-wersje.sh 4.1.4 --test
)
```

Jeśli katalog Salon-414 już istnieje, nie nadpisuj go. Do powtórzenia samych testów wejdź do rozpakowanego katalogu i użyj ostatniej komendy przed nawiasem. Przejdź dalej tylko po komunikacie o zakończeniu testu lokalnego.

## Wysłanie main i nowego tagu

```bash
cd "$HOME/Salon-414/salon-fryzjerski-4.1.4" &&
gh auth status -h github.com &&
bash wydaj-wersje.sh 4.1.4
```

Jeżeli GitHub CLI wymaga zalogowania, użyj gh auth login, a następnie gh auth setup-git. Konto musi mieć prawo zapisu kodu i zmian workflow. Nie przekazuj tokenu w rozmowie.

Skrypt ponownie uruchomi testy i pobierze świeży klon. Przejrzyj listę zmian. Jeżeli widzisz usuwanie własnych późniejszych zmian, przerwij Ctrl+C. Dopiero wpisanie WYSLIJ-4.1.4 zatwierdza wysyłkę kodu oraz tagu. Kod i tag będą dostępne od razu, instalatory pozostaną szkicem.

## Kontrola budowania

```bash
cd "$HOME/Salon-414/salon-fryzjerski-4.1.4" &&
bash pakowanie/budowanie.sh status v4.1.4
```

Sprawdź [Instalatory i szkic wydania](https://github.com/maksiu0284/salon-fryzjerski/actions/workflows/wydanie.yml). Zielony wynik osobnego zadania testy.yml nie potwierdza budowy. Tylko jeśli po 90 sekundach nie ma zadania dla wysłanego tagu ani szkicu, wykonaj raz:

```bash
cd "$HOME/Salon-414/salon-fryzjerski-4.1.4" &&
bash pakowanie/budowanie.sh start v4.1.4
```

Gdy zadanie trwa, czekaj. Przy błędzie nie wysyłaj ponownie tagu. Pokaż log nieudanego kroku. W razie problemu z samą rejestracją użyj status, nie kolejnego push.

## Pobranie gotowego szkicu

Po sukcesie kontroli, obu systemów i kroku szkic:

```bash
cd "$HOME/Salon-414/salon-fryzjerski-4.1.4" &&
bash opublikuj-wersje.sh 4.1.4 --test
```

Skrypt pobierze trzy instalatory ze szkicu i sprawdzi sumy. To nie uruchamia instalatorów. Sprawdź dokładnie te pobrane pliki na testowym Ubuntu oraz Windows według WYNIKI-4.1.4.md. Zachowaj katalog i wyświetloną komendę z opcją --publikuj.

## Udostępnienie użytkownikom

Dopiero po udanych próbach uruchom w katalogu źródeł pełną komendę wypisaną przez poprzedni krok z rzeczywistą ścieżką do przetestowanego zestawu. Potwierdź PUBLIKUJ-4.1.4. Skrypt porówna zestawy i udostępni szkic jako najnowsze wydanie. Sprawdź [listę wydań](https://github.com/maksiu0284/salon-fryzjerski/releases).
