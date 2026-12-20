# Salon Fryzjerski 4.1.3 | wydanie z Ubuntu

Ten katalog jest paczką źródłową, nie katalogiem salonu. Nie wkładaj do niego bazy, faktur, zdjęć klientów ani kopii. Skrypty nie potrzebują dostępu do danych salonu. Uruchamiaj je jako zwykły użytkownik z prawem zapisu do repozytorium maksiu0284/salon-fryzjerski.

## Przygotowanie

Najpierw wykonaj testy na lokalnych komputerach według WYNIKI-4.1.3.md. Oprogramowanie dla nowych salonów i aktualizacja to te same instalatory. Nie wysyłaj oddzielnego wydania 4.1.2. Jeśli main nie odpowiada już d45742c, skrypt zatrzyma się zamiast nadpisywać późniejsze zmiany.

Pobierz ZIP źródeł do Pobranych. Otwórz terminal w katalogu zawierającym ZIP. Użyj Ubuntu z Pythonem 3.10 lub nowszym, najlepiej 3.12. Włącz GitHub Actions w repozytorium, jeśli są wyłączone. Wymagany GitHub CLI z obsługą gh release edit --latest. Nie wklejaj nikomu kodów logowania.

```bash
sudo apt update
sudo apt install -y git gh unzip rsync python3-venv python3-tk
gh auth status || gh auth login --hostname github.com --git-protocol https --web
gh auth setup-git
git var GIT_AUTHOR_IDENT
mkdir -p "$HOME/Projekty"
KATALOG=$(mktemp -d "$HOME/Projekty/salon-4.1.3-XXXXXXXX")
unzip -q salon-fryzjerski-4.1.3-zrodla.zip -d "$KATALOG"
cd "$KATALOG/salon-fryzjerski-4.1.3"
pwd
```

Jeśli Git nie zna autora, ustaw własną nazwę i adres e-mail w konfiguracji Git. Przy błędzie uprawnień do .github/workflows, użyj `gh auth refresh -h github.com -s workflow` na swoim komputerze. Nie ponawiaj wysyłki, gdy tag jest już na GitHubie.

## Testy i przygotowanie szkicu

Opcjonalnie uruchom tylko testy: `bash wydaj-wersje.sh 4.1.3 --test`. Nic nie trafi na GitHub. Normalny przebieg również zawiera testy. Zapisz ścieżkę źródeł wyświetloną przez pwd.

```bash
bash wydaj-wersje.sh 4.1.3
```

Skrypt porównuje paczkę z listą kontrolną i tworzy osobny katalog w HOME. Sprawdza, czy main odpowiada sprawdzonemu wydaniu d45742c. W świeżym klonie zastępuje katalogi aplikacji, instrukcji, testów i narzędzi. Obejrzyj listę zmian, w tym usuwane stare instrukcje i wszystkie grafiki. Nie zatwierdzaj nieoczekiwanych plików. Brak danych prywatnych trzeba ocenić również ręcznie.

Wpisanie WYSLIJ-4.1.3 wysyła publiczny kod i tag v4.1.3, a nie gotowe lokalne instalatory. GitHub Actions buduje instalatory od nowa. Kod jest publiczny od razu, a linki do pobrania w README zadziałają po publikacji. Jeśli wysłanie nie powiedzie się, sprawdź przyczynę i stan zdalnej gałęzi, nie stosuj force push.

```bash
gh run list -R maksiu0284/salon-fryzjerski --workflow wydanie.yml --limit 3
gh release view v4.1.3 -R maksiu0284/salon-fryzjerski
```

Po błędzie budowania przeczytaj logi w https://github.com/maksiu0284/salon-fryzjerski/actions. Nie uruchamiaj drugiego kroku, dopóki nie powstanie szkic. W razie awarii infrastruktury ponów nieudane zadania w Actions. Zmiana kodu po wysłaniu tagu wymaga nowego numeru wydania, nie przesuwaj tagu.

## Odbiór i publikacja

W katalogu rozpakowanych źródeł uruchom:

```bash
bash opublikuj-wersje.sh 4.1.3
```

Skrypt pobierze szkic do nowego folderu, sprawdzi trzy sumy i zatrzyma się przed publikacją. Sprawdź pliki z tego folderu, nie wcześniejsze lokalne kompilacje. Sprawdź na Windows i Ubuntu: nowy salon, zamknięcie, ponowny start, aktualizację kopii, działanie telefonu, skróty i autostart. Po odinstalowaniu sprawdź zachowanie danych. Nigdy nie testuj na jedynej bazie.

Wpisanie PUBLIKUJ-4.1.3 udostępnia wydanie i zmienia tytuł 4.0.1 na archiwalny. Jeśli tylko zmiana nazwy starej wersji się nie powiedzie, po potwierdzeniu publikacji nowej wykonaj osobno:

```bash
gh release edit v4.0.1 -R maksiu0284/salon-fryzjerski --title "Salon Fryzjerski 4.0.1 (archiwalna, błędy rozliczeń, nie instalować)"
```

Sumy paczek wytworzonych przez Actions mogą się różnić od lokalnych. Zawsze sprawdzaj według SUMY-SHA256.txt z tego samego zestawu. Sumy potwierdzają spójność, nie są podpisem wydawcy.
