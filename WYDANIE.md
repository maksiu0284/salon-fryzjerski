# Salon Fryzjerski 4.1.4

Naprawiono blokadę pliku salon4.db przy odtwarzaniu ZIP w Windows. Program zamyka połączenia także po błędzie, kontroluje integralność po odtworzeniu i odróżnia niepełne przywrócenie od problemu z usuwaniem plików tymczasowych.

Pobierz jeden plik dla komputera recepcji: Setup.exe (Windows x64), DEB (Ubuntu/Mint amd64) lub AppImage (Linux x86_64). Te same pliki obsługują nowy salon i aktualizację.

Przed aktualizacją zatrzymaj stary serwer i wykonaj oddzielną kopię całego katalogu danych. Jeśli brakuje danych, nie twórz pustego salonu. Migracja z 3.x jest osobną procedurą.

Po restarcie ponownie wpisz PIN i, jeśli potrzebujesz, hasło administratora. Nowy kreator pozwala ograniczyć dostęp do komputera lub udostępnić salon telefonom. Zmieniono zatrzymywanie serwera, dodano diagnostykę, potwierdzenie bazy po reinstalacji i limit bezczynności administratora. Bez zmian zasad naliczania wynagrodzeń i rozliczeń.

[Instrukcja instalacji i aktualizacji](https://github.com/maksiu0284/salon-fryzjerski/blob/v4.1.4/instrukcje/Instalacja.md)
