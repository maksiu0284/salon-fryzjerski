# Salon Fryzjerski

Program do prowadzenia salonu fryzjerskiego: kalendarz wizyt, rozliczenia, klienci, magazyn, finanse i wynagrodzenia.
Działa na komputerze w recepcji, fryzjerki korzystają z niego na telefonach (PWA).

Strona projektu: https://github.com/maksiu0284/salon-fryzjerski

Program działa na komputerze w recepcji. Fryzjerki otwierają go w przeglądarce telefonu i dodają do ekranu
głównego jak aplikację. Dane są w `~/SalonFryzjerski/` (baza `salon4.db`, zdjęcia, kopie, certyfikaty).
Technologia: FastAPI, Jinja2, htmx (PWA), SQLite.

## Gotowe pakiety

Do pobrania w zakładce Releases na stronie projektu.

- `SalonFryzjerski-4.0.1-Windows-x64.zip` – rozpakuj, uruchom `Salon.exe`.
- `SalonFryzjerski-4.0.1-x86_64.AppImage` – nadaj prawo uruchamiania i uruchom.

Szczegóły: `instrukcje/Instrukcja_instalacji_Salon_Fryzjerski.pdf`.

## Uruchomienie z kodu

    python3 -m venv .venv
    .venv/bin/pip install -r wymagania.txt
    .venv/bin/python uruchom_salon.py

Opcje:

| Opcja | Działanie |
|---|---|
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

Istniejąca baza `salon4.db` zostaje bez zmian. Przy aktualizacji do nowej wersji program najpierw robi kopię
zapasową (folder kopii), a potem uzupełnia bazę.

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
- finanse: kasa dnia, koszty, raport okresu, opłacalność usług, tryb płatnika VAT (netto) od wybranego miesiąca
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

## Instrukcje PDF

`instrukcje/*.py` generują trzy instrukcje (reportlab): dla fryzjerek, dla właścicielki i instalacji.
Zrzuty ekranu: `narzedzia_dev/zrzuty_instrukcje.py instrukcje/zrzuty`.

## Wsparcie projektu

Program jest darmowy (GPL-3.0). Jeśli Ci pomaga, możesz dobrowolnie wesprzeć jego rozwój przez
[GitHub Sponsors](https://github.com/sponsors/maksiu0284). Błędy i propozycje zgłaszaj w zakładce Issues.

## Licencja

GNU General Public License v3.0 lub nowsza – pełny tekst w pliku `LICENSE.txt`.
Autor: Maksymilian Staszewski, maksymilianstaszewski@gmail.com
