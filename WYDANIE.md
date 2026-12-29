# Salon Fryzjerski 4.1.5

Wydanie poprawkowe bezpieczeństwa. Zmiana PIN-u lub hasła administratora kończy sesje tego profilu na innych urządzeniach. Kod odzyskiwania jest wydawany jednorazowo, a logowanie ma dodatkowy limit prób dla profilu. Rozliczenie dotyczy tylko zaplanowanej rezerwacji własnej albo, dla właścicielki, każdej. Program ogranicza wielkość żądań i przed przywróceniem kopii ZIP sprawdza rozmiary plików i wolne miejsce. Pliki CSV są bezpieczne przy otwieraniu w arkuszu, a kwoty mają dwa miejsca po przecinku. Zdjęcia przyjmowane są jako JPG, PNG i WEBP.

Nowe ostrzeżenia i zamówienia: rezerwacja poza godzinami salonu lub w dzień wolny pokazuje ostrzeżenie, ale da się ją zapisać. Rozliczenie z materiałem lub sprzedażą ponad stan magazynu pokazuje produkt, stan i wpisaną ilość przed zapisem. W zakładce Do zamówienia widać kolory stanów, a produkty do zamówienia można zaznaczać i zmieniać liczbę opakowań. Nowa rezerwacja znów pokazuje ostatnią wizytę klientki ze zdjęciami. Puste formularze RODO do druku są dostępne w ekranie RODO właścicielki.

Instalatory zbudowano z Pythonem 3.15 i aktualnymi bibliotekami o sprawdzonych sumach. Bez zmian zasad naliczania wynagrodzeń, prowizji, kosztów i wyceny magazynu.

Pobierz jeden plik dla komputera recepcji: Setup.exe (Windows x64), DEB (Ubuntu/Mint amd64) lub AppImage (Linux x86_64). Te same pliki obsługują nowy salon i aktualizację z 4.0.0–4.1.4.

Przed aktualizacją zatrzymaj stary serwer i wykonaj oddzielną kopię całego katalogu danych. Po aktualizacji każda osoba ponownie wpisuje PIN.

[Instrukcja instalacji i aktualizacji](https://github.com/maksiu0284/salon-fryzjerski/blob/v4.1.5/instrukcje/Instalacja.md)
