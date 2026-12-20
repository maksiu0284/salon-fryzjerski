# Salon Fryzjerski | publikacja z Ubuntu

Jeden zestaw instalatorów służy do aktualizacji i do instalacji od zera. Nie umieszczaj danych salonu w katalogu źródeł. Wszystkie komendy uruchamiaj jako zwykły użytkownik. Wymagane uprawnienia do zapisu kodu, zmian workflows, uruchamiania Actions i zarządzania wydaniami.

## Jednorazowo: poprawka dla istniejącego v4.1.3

Zapisz załącznik jako Salon-Publikacja-413.zip w Pobranych. Wykonaj w terminalu:

```bash
sudo apt install -y git gh unzip rsync python3-venv python3-tk
gh auth status -h github.com || gh auth login -h github.com -p https --web -s workflow
gh auth setup-git
mkdir -p "$HOME/Projekty"
D=$(mktemp -d "$HOME/Projekty/salon-poprawka-XXXXXXXX")
unzip -q "$HOME/Pobrane/Salon-Publikacja-413.zip" -d "$D" && cd "$D/naprawa413" && pwd && bash wdroz.sh
```

Zapisz ścieżkę wyświetloną przez pwd. Skrypt sprawdza dokładny obiekt tagu, commit 7dff8cc, stan main i sumy plików. POPRAW-413 wysyła na main tylko pięć plików związanych z wydawaniem. Nie tworzy tagu, nie zmienia salonu, nie publikuje instalatorów. Nie ponawiaj pierwotnej wysyłki 4.1.3. Jeśli nie masz uprawnienia workflow, wykonaj `gh auth refresh -h github.com -s workflow` przy logowaniu przez przeglądarkę. Nie przekazuj tokenów.

Z katalogu naprawa413, dopiero po udanej wysyłce:

```bash
bash pliki/pakowanie/budowanie.sh start v4.1.3
bash pliki/pakowanie/budowanie.sh status v4.1.3
```

Uruchomienie może nie być od razu widoczne po zmianie workflow. Jeśli GitHub jeszcze nie rozpoznaje workflow_dispatch, najpierw sprawdź status. Nie powtarzaj startu aktywnego zadania. Alternatywnie: https://github.com/maksiu0284/salon-fryzjerski/actions/workflows/wydanie.yml → Run workflow → gałąź main, tag v4.1.3, pole proba puste. Wybierz tylko jedną metodę.

Skrypt czeka na rejestrację, nie na koniec kompilacji. Dla ręcznego startu gałęzią workflow jest main, ale źródła są pobierane z tagu i przypięte do jednego commitu w obu systemach. W podsumowaniu kontroli sprawdź jego SHA. Po błędzie infrastruktury ponów nieudane zadania w Actions lub uruchom ponownie z tym samym tagiem, o ile nie ma szkicu. Przy częściowym szkicu nie kasuj automatycznie plików: sprawdź log i kompletność, skrypt nigdy nie zastąpi istniejącego wydania ani szkicu. Zmiana kodu programu wymaga nowej wersji.

## Odbiór szkicu i publikacja

Po sukcesie kontroli, obu kompilacji i zadania szkic przejdź w terminalu do podkatalogu pliki paczki poprawki. W przyszłych wydaniach zamiast tego użyj głównego katalogu aktualnych źródeł.

```bash
cd pliki
bash opublikuj-wersje.sh 4.1.3 --test
```

Skrypt pobierze pliki do nowego folderu w HOME i zweryfikuje trzy sumy SHA256. Nie porównuj ich z innymi kompilacjami. Przetestuj instalację, aktualizację kopii bazy, zamknięcie, ponowny start, blokadę administratora, autostart, telefon i reinstalację na obu systemach. Nie używaj jedynej kopii danych. Sumy nie są podpisem wydawcy.

Dopiero po odbiorze uruchom w tym samym katalogu polecenie wypisane przez skrypt, z rzeczywistą ścieżką do przetestowanego folderu w miejscu XXXXXXXX:

```bash
bash opublikuj-wersje.sh 4.1.3 --publikuj "$HOME/salon-odbior-4.1.3-XXXXXXXX"
```

Skrypt pobiera zestaw ponownie i sprawdza zgodność sum z testowanym zestawem. Dopiero PUBLIKUJ-4.1.3 udostępnia szkic jako najnowsze wydanie. Poprzednie wydania pozostają bez zmian.

## Przyszłe wersje, których tag jeszcze nie istnieje

Korzystaj z aktualnych źródeł zawierających poprawkę, nie ze starego ZIP 4.1.3. Nowa paczka musi zawierać aktualny manifest PLIKI.sha256 utworzony przez pakowanie/zrodla.py. Poniższe polecenia wykonuj z katalogu nowej rozpakowanej paczki.

```bash
V=$(python3 -c 'from salon import WERSJA; print(WERSJA)')
bash wydaj-wersje.sh "$V" --test
bash wydaj-wersje.sh "$V"
```

Obejrzyj listę zmian i usuwanych plików, zwłaszcza instrukcje i zrzuty. W świeżym klonie zastępowane są katalogi salon, testy, narzedzia_dev i instrukcje. Nie akceptuj prywatnych danych ani nieoczekiwanych zmian. Potwierdzenie WYSLIJ-numer wysyła publicznie kod i tag. Skrypt szuka uruchomienia dla właściwego tagu i commitu. Jeśli nie znajdzie zadania, nie powtarzaj wysyłki. Użyj najpierw `bash pakowanie/budowanie.sh status "v$V"`, następnie tylko w razie potrzeby `bash pakowanie/budowanie.sh start "v$V"`. Odbiór i publikacja jak wyżej, ze zmienionym numerem wersji i bez cd pliki.
