# Salon Fryzjerski 4.1.5

Darmowy program do obsługi salonu. Kalendarz, klienci, magazyn, rozliczenia i wynagrodzenia działają na komputerze recepcji. Fryzjerki korzystają z telefonu.

**[Windows x64](https://github.com/maksiu0284/salon-fryzjerski/releases/download/v4.1.5/SalonFryzjerski-4.1.5-Windows-x64-Setup.exe)** · **[Ubuntu / Mint](https://github.com/maksiu0284/salon-fryzjerski/releases/download/v4.1.5/SalonFryzjerski-4.1.5-Linux-amd64.deb)** · **[Linux AppImage](https://github.com/maksiu0284/salon-fryzjerski/releases/download/v4.1.5/SalonFryzjerski-4.1.5-x86_64.AppImage)**

Wszystkie wersje i sumy SHA-256 znajdziesz w [wydaniach](https://github.com/maksiu0284/salon-fryzjerski/releases). Nie instaluj 4.0.1 ze względu na błędy w rozliczeniach.

## Pierwsze kroki

- **Nowy salon:** wybierz pusty folder, ustaw PIN i hasło, zapisz kod odzyskiwania.
- **Aktualizacja:** zatrzymaj dotychczasowy serwer i skopiuj katalog danych. Sprawdź nazwę salonu i liczbę wizyt. Jeśli program nie widzi bazy, wskaż folder z salon4.db, zamiast tworzyć nowy salon.
- **Zmiana komputera:** przywróć własny ZIP do pustego katalogu. Sprawdź certyfikaty i harmonogram kopii.

## Instrukcje 4.1.5

- [Fryzjerka na telefonie](instrukcje/01-Fryzjerka-Salon-4.1.5.md)
- [Właścicielka](instrukcje/02-Wlascicielka-Salon-4.1.5.md)
- [Instalacja i administracja](instrukcje/03-Instalacja-Salon-4.1.5.md)
- [Fryzjerka przy komputerze w recepcji](instrukcje/04-Fryzjerka-komputer-Salon-4.1.5.md)
- [Skrócona instalacja i aktualizacja](instrukcje/Instalacja.md)

Zrzuty w instrukcjach pokazują wyłącznie fikcyjne dane przykładowe. Wersja 4.1.5 to wydanie poprawkowe bezpieczeństwa: sesje po zmianie PIN-u i hasła, limity logowania i wielkości plików, bezpieczniejsze CSV oraz instalatory z Pythonem 3.15 i aktualnymi bibliotekami. Zachowuje poprawki odtwarzania kopii z 4.1.4, wybór dostępu, blokadę po restarcie i potwierdzenie bazy po reinstalacji. Dodaje ostrzeżenia o rezerwacji poza godzinami salonu i o zużyciu ponad stan magazynu, kolory stanów i wybór produktów w zamówieniach oraz podgląd ostatniej wizyty przy nowej rezerwacji.

![Kalendarz recepcji](instrukcje/zrzuty/r-kalendarz.png)

<details><summary>Magazyn i kalendarz na telefonie</summary>

![Magazyn](instrukcje/zrzuty/r-magazyn.png)
<img src="instrukcje/zrzuty/t-kalendarz-moj-dzien.png" width="320" alt="Mój dzień na telefonie">

</details>

## Częste pytania

- **Jak połączyć telefon?** Zeskanuj kody QR w oknie serwera. Na telefonie nie instaluj serwera.
- **Czy zamknięcie przeglądarki zatrzymuje serwer?** Nie. Wybierz „Zatrzymaj i zamknij program”.
- **Czy internet jest wymagany?** Nie do pracy lokalnej. Sprawdzanie wydań wymaga internetu i domyślnie jest wyłączone.
- **Gdzie zgłaszać problemy?** W [Issues](https://github.com/maksiu0284/salon-fryzjerski/issues), bez danych klientów, kopii i faktur.

## Historia zmian

[4.1.5: instalatory](WYDANIE.md) · [4.1.1: faktury](AKTUALIZACJA-4.1.1.md) · [4.1.0: finanse](AKTUALIZACJA-4.1.0.md) · [4.0.1: ostrzeżenie](WYCOFANE-4.0.1.md)

## Nowe zasady

W 4.1.1 faktura z rozbieżną sumą brutto otwiera podgląd zamiast automatycznego odrzucenia.
Właścicielka może uzgodnić wartości po rabacie albo wybrać wyłącznie koszt bez magazynu.
Wymagane są uzasadnienie, potwierdzenie i sprawdzenie podglądu; oryginalny XML pozostaje bez zmian.

- Wyłącznie kwoty brutto w obsłudze programu.
- Wynik salonu: przychody minus wszystkie koszty w Finansach minus należne miesięczne pensje.
- Dostawa nie tworzy kosztu. FIFO służy opłacalności, nie jest kosztem doliczanym drugi raz.
- Zaliczki i wypłaty stanowią oddzielny rozrachunek; zaliczka nie obniża należnej pensji.
- Historia stawek od kolejnych miesięcy i jednorazowa korekta podstawy za dany miesiąc.
- Poprawione przekazywanie rodzaju usługi; blokada ponownego rozliczenia rezerwacji,
  bez blokowania podobnych wizyt bez rezerwacji.
- Faktura: wystawca + numer, dodatkowy numer KSeF. Import tworzy jeden pełny koszt brutto
  i przyjmuje tylko potwierdzone pozycje. Korekty i uzgodnienia mają podgląd przed zapisem.
- Czasowo nieużywany produkt jest pomijany tylko w zamówieniach.
- Kopia bazy przed migracją, obowiązkowy kreator uzgodnienia istniejących danych i archiwum raportów.
- Aktualna pomoc w programie: **Więcej → Pomoc i instrukcje**.

## Uruchomienie z kodu

    python3 -m venv .venv
    .venv/bin/pip install -r wymagania.txt
    .venv/bin/python uruchom_salon.py

Aktualizacja starej bazy: dodaj `--aktualizuj`. Na Linux x86_64 z Pythonem 3.12 możesz zamiast
`wymagania.txt` użyć `pakowanie/linux/requirements-linux-x86_64.lock`, aby odtworzyć wersje bibliotek AppImage.

Bez argumentów uruchamia się okno Tk (na Ubuntu ze źródeł wymaga python3-tk). Do pracy w terminalu użyj --konsola, aby łączyć okno z opcjami użyj --okno.

Opcje:

| Opcja | Działanie |
|---|---|
| `--aktualizuj` | wymagaj istniejącej bazy `salon4.db`; bez tworzenia nowego salonu przy złej ścieżce |
| `--port 8600` | inny port aplikacji (domyślnie 8501, strona certyfikatu 8502) |
| `--bez-przegladarki` | nie otwieraj przeglądarki po starcie |
| `--nie-ufaj` | nie dodawaj certyfikatu salonu do zaufanych na tym komputerze |
| `--bez-https` | uruchom bez szyfrowania (rozwiązywanie problemów) |
| `--nowe-haslo` | nowe hasło administratora i PIN właścicielki bez kodu odzyskiwania (lokalnie) |

Tryb udostępniania (HTTPS z certyfikatem salonu / za serwerem pośredniczącym / HTTP) wybiera się w programie:
Więcej › Bezpieczeństwo i dostęp. Zapisuje się w `~/SalonFryzjerski/serwer.json`.
Zmienna `SALON_DANE` wskazuje inny folder danych.

## Pierwsze uruchomienie

Gdy w folderze danych nie ma bazy (albo salon nie jest skonfigurowany), program tworzy czystą bazę i otwiera
kreator salonu na tym komputerze: nazwa salonu, właścicielka z PIN-em, hasło administratora i kod odzyskiwania.
Potem uruchamia się ponownie z HTTPS i tworzy certyfikat salonu z nazwą z kreatora. Grafik, fryzjerki i cennik
uzupełnia się w programie (można to zrobić później).

Istniejąca baza `salon4.db` nie jest zerowana. Przed aktualizacją schematu program robi kopię SQLite,
potem dodaje nowe tabele i kolumny oraz wymaga przejścia kreatora uzgodnienia starych danych.

## Zakres

- logowanie profilem i PIN-em, kreator z kodem odzyskiwania (PDF), tryb administratora hasłem, blokada po 5 błędnych próbach
- kalendarz: telefon (Mój dzień / Cały salon, tydzień) i laptop (kolumny fryzjerek, panel szczegółów)
- rezerwacje: usługi z listy z wyszukiwarką (wybrane jako kafelki), godzina z listy wolnych terminów, przeniesienie, ostrzeżenie o kolizji bez blokowania zapisu, edycja, usunięcie, „Nie przyszła”, SMS
- rozliczenie wizyty: usługi, materiały (FIFO), sprzedaż produktów, zdjęcia za zgodą, gotówka / karta / BLIK / dzielona, klient anonimowy
- poprawa rozliczeń: fryzjerka – swoje z dzisiaj, właścicielka – dzisiejsze, w trybie administratora cały bieżący miesiąc; historia zmian
- sumy płatności widzi tylko właścicielka w trybie administratora
- podsumowanie miesiąca: przycisk ostatniego dnia miesiąca dopiero po zamknięciu salonu według grafiku
  (najpóźniejsza godzina pracy tego dnia; bez grafiku – godzina zamknięcia z ustawień; wszyscy wolne – od rana),
  automatycznie 1. dnia następnego miesiąca, wersje „Przelicz ponownie”, PDF i CSV
- wynagrodzenia: podstawa, prowizje od usług i sprzedaży (od ceny lub od marży – od wybranego miesiąca), dodatki, potrącenia
- finanse: kasa dnia, koszty brutto, raport pełnych miesięcy, opłacalność usług, historia stawek i rozrachunek pensji
- magazyn: partie FIFO, dostawy, faktury KSeF FA(3) z XML z ręcznym potwierdzeniem każdej pozycji
  i zapamiętywaniem przypisań, zamówienia, hurtownie, import
- grafik, kadra, cennik (do kilkudziesięciu usług)
- RODO: klauzula i formularz zgód (PDF), zgody z historią, eksport danych klienta (ZIP), anonimizacja,
  usuwanie nieaktywnych, maskowanie numerów
- bezpieczeństwo: HTTPS z własnym certyfikatem salonu, kody QR dla telefonów, dziennik logowań
- kopie zapasowe z harmonogramem i przywracaniem
- tryb jasny, ciemny i automatyczny

## Testy

    .venv/bin/pip install pytest httpx playwright
    .venv/bin/python -m pytest -q testy
    SALON_DANE=/tmp/salon-test .venv/bin/python narzedzia_dev/dane_przykladowe.py
    SALON_DANE=/tmp/salon-test .venv/bin/python narzedzia_dev/dym_pelny.py

PIN-y w danych przykładowych: Ilona 111111 (właścicielka), Anna Kowalska 222222, Max St 333333.
Hasło administratora: Bardzo-dobre-haslo1.

## Wsparcie projektu

Program jest darmowy (GPL-3.0). Jeśli Ci pomaga, możesz dobrowolnie wesprzeć jego rozwój przez
[GitHub Sponsors](https://github.com/sponsors/maksiu0284). Błędy i propozycje zgłaszaj w zakładce Issues.

## Licencja

GNU General Public License v3.0 lub nowsza – pełny tekst w pliku `LICENSE.txt`.
Autor: Maksymilian Staszewski, maksymilianstaszewski@gmail.com
