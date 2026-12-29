# Salon Fryzjerski 4.1.5 | Podręcznik właścicielki

**Organizacja salonu, magazyn, KSeF i rozliczenia · 29.12.2026 · wydanie ze zrzutami ekranu**

Wszystkie kwoty robocze wprowadzaj **brutto**. Ręczna dostawa zmienia magazyn, ale nie tworzy kosztu. Import faktury może zrobić obie rzeczy naraz. Nie dopisuj wtedy drugi raz ani kosztu, ani dostawy.

Jak czytać zrzuty: czerwone ramki i strzałki z numerami pokazują, gdzie jest funkcja albo co wpisać. Objaśnienie numerów znajdziesz pod każdym zrzutem. Na zrzutach formularza **Rozlicz wizytę** program sam numeruje sekcje (zielone kółka 1–6), dlatego oznaczenia są tam literami A, B, C. Zrzuty pochodzą z komputera w recepcji (okno 1440 × 900) i pokazują przykładowe dane salonu „Salon Ilona” z 19.12.2026. Właścicielka to Ilona Zawadzka, fryzjerki to Anna Kowalska i Magda Wiśniewska. Codzienną pracę z kalendarzem i rozliczaniem wizyt na telefonie opisuje instrukcja fryzjerki.

## Co nowego w 4.1.5

- **Ostrzeżenie o wizycie poza godzinami salonu:** formularz rezerwacji, szczegóły, przenoszenie i edycja pokazują żółte ostrzeżenie, gdy wizyta wychodzi poza godziny z grafiku albo wypada w dzień wolny całego zespołu. Zapis nadal jest możliwy (rozdział „Kalendarz na komputerze”, Rys. 16 w instrukcji 04).
- **Ostatnia wizyta klientki:** po wpisaniu telefonu znanej klientki formularz rezerwacji pokazuje jej ostatnią wizytę i zdjęcia (Rys. 15 w instrukcji 04).
- **Zużycie ponad stan:** rozliczenie ostrzega, gdy wpisano więcej materiału lub sprzedaży, niż jest w magazynie. Zapis jest możliwy, a stan robi się ujemny (rozdział „Kontrola dnia i poprawianie błędów”, Rys. 25 w instrukcji 04).
- **Rozliczanie tylko zaplanowanych rezerwacji:** odwołanej rezerwacji ani nieobecności nie da się rozliczyć. Fryzjerka rozlicza tylko rezerwacje zapisane na siebie, właścicielka każdą (rozdział „Kontrola dnia i poprawianie błędów”).
- **Nowe „Do zamówienia”:** wszystkie produkty z kolorem stanu, zaznaczaniem, liczbą opakowań i przyciskiem przyjęcia dostawy. **Pobierz** zapisuje tylko zaznaczone pozycje (rozdział „Zamówienie i hurtownie”, Rys. 25).
- **Sesje po zmianie PIN-u i hasła:** zmiana PIN-u wylogowuje tę osobę na innych urządzeniach. Zmiana hasła administratora wyłącza tryb administratora na innych urządzeniach. Profil blokuje się także po 30 błędnych PIN-ach z różnych urządzeń (rozdział „Bezpieczeństwo i dostęp”).
- **Kod odzyskiwania:** kartkę PDF z nowym kodem można pobrać tylko raz i tylko przez 30 minut od utworzenia kodu (rozdział „Pomoc i kod odzyskiwania”).
- **RODO:** czyste formularze (klauzula, formularz zgód) są w **RODO i dane klientów** w trybie administratora. Formularz zgód z danymi klientki z jej karty może pobrać każda osoba (rozdział „Klienci i RODO”).
- **Inne:** zdjęcia JPG, PNG i WEBP; kwoty w plikach CSV zawsze z dwoma miejscami po przecinku; kopie ZIP sprawdzane przed przywróceniem (rozdział „Kopie zapasowe”); wyszukiwarka w kalendarzu podpowiada wyniki już od pierwszych liter.

## Wcześniejsze zmiany (4.1.2–4.1.4)

- **Gotowe instalatory (4.1.2):** program instaluje się jak zwykła aplikacja (Windows: plik Setup.exe, Linux: pakiet DEB lub AppImage). Po uruchomieniu otwiera się małe okno serwera z przyciskami **Otwórz program**, **Kopiuj adres programu**, kodem QR dla telefonów, **Diagnostyka** i **Zatrzymaj i zamknij program**. Szczegóły w instrukcji instalacji.
- **Potwierdzenie bazy (4.1.2):** przy pierwszym uruchomieniu nowej wersji okno pokazuje znalezioną bazę (nazwa salonu, wersja, liczba klientów i wizyt) i pyta, czy jej użyć. Przy zmianie wersji program sam robi pełną kopię przed aktualizacją.
- **Sprawdzanie nowej wersji (4.1.2):** w **Więcej → Aktualizacje programu** (tryb administratora) możesz włączyć sprawdzanie na GitHubie raz na dobę. Program nic nie instaluje sam.
- **Wylogowanie po restarcie (4.1.3):** po każdym ponownym uruchomieniu programu wszystkie profile są wylogowane. Każda osoba wpisuje PIN ponownie, a właścicielka także hasło administratora.
- **Limit bezczynności administratora (4.1.3):** tryb administratora wyłącza się po 5 minutach bez działania (do ustawienia od 1 do 30 minut w **Bezpieczeństwo i dostęp**). Nadal obowiązuje limit 30 minut od wpisania hasła. Nad stroną widać pasek **Blokada za … min** z przyciskiem **Zakończ**.
- **Przycisk Blokuj (4.1.3):** w menu po lewej i w dolnym menu telefonu jest przycisk **Blokuj**. Wylogowuje profil jednym kliknięciem.
- **Wybór dostępu w kreatorze (4.1.3):** nowy salon zaczyna od pytania „Jak chcesz korzystać z programu?”: tylko ten komputer, komputer i telefony albo wariant zaawansowany. Zmienisz to w **Bezpieczeństwo i dostęp → Udostępnianie**.
- **Bezpieczniejsze przywracanie kopii (4.1.4):** przywrócenie kopii ZIP sprawdza bazę i kończy wszystkie sesje (każdy loguje się ponownie). Naprawiono blokadę pliku bazy w Windows przy przywracaniu.

## Spis funkcji

1. Logowanie na komputerze i tryb administratora
2. Więcej i O programie
3. Kalendarz na komputerze i nowa rezerwacja
4. Kontrola dnia i poprawianie rozliczeń
5. Grafik
6. Kadra (pracownicy) i cennik usług
7. Magazyn: stany, karta produktu, nowy produkt, dostawa, zamówienie, hurtownie, import
8. Faktury KSeF z uzgodnieniem
9. Finanse: kasa, koszty, raport, opłacalność usług, podsumowania
10. Wynagrodzenia, zaliczki i zamknięcie miesiąca, archiwum raportów
11. Klienci i RODO
12. Ustawienia salonu
13. Bezpieczeństwo i dostęp, blokady
14. Kopie zapasowe, Pomoc, kod odzyskiwania
15. Kreator uzgodnienia po aktualizacji

## Logowanie i tryb administratora

**Cel:** dostęp do funkcji właścicielki (finanse, kadra, magazyn, ustawienia).

**Gdzie:** ekran logowania → profil właścicielki; potem **Więcej → Tryb administratora**.

Zaloguj się na profil właścicielki swoim PIN-em. W **Więcej → Tryb administratora** wpisz osobne hasło i wybierz **Włącz na maks. 30 minut**. Program potwierdza to komunikatem „Tryb administratora włączony na maksymalnie 30 minut”.

- **Dwa limity:** tryb administratora wyłącza się po 5 minutach bez działania (kliknięcia lub zapisu; czas zmienisz w **Bezpieczeństwo i dostęp → Blokada administratora**, od 1 do 30 minut) i zawsze najpóźniej po 30 minutach od wpisania hasła. Samo otwarte okno nie przedłuża trybu.
- **Pasek administratora:** u góry każdej strony widać **Blokada za … min** i przycisk **Zakończ**. Gdy czas minie, strona z funkcjami właścicielki sama się zamyka i program wraca do zwykłego profilu. Wpisz wtedy hasło ponownie.
- **Po pracy:** kliknij **Zakończ** (albo **Wyłącz tryb administratora** w Więcej), a na wspólnym urządzeniu także **Blokuj** lub **Wyloguj**.
- **Po ponownym uruchomieniu programu** (aktualizacja, restart komputera, przywrócenie kopii) wszyscy są wylogowani. Wpisz PIN i hasło administratora ponownie.

![Logowanie na komputerze w salonie](zrzuty/l-logowanie.png)

**Rys. 1. Logowanie na komputerze w salonie**

Objaśnienie numerów na zrzucie:

- **1** – wybrany profil właścicielki (inny profil: „Zmień”)
- **2** – PIN właścicielki
- **3** – „Zaloguj”
- **4** – „Podłącz telefon” – kody QR: instalacja certyfikatu i adres programu dla telefonów
- **5** – „Nie pamiętam hasła administratora” – ustawienie nowego hasła kodem odzyskiwania

<!-- koniec objaśnień -->

![Więcej – właścicielka bez trybu administratora](zrzuty/l-wiecej-wlascicielka.png)

**Rys. 2. Więcej – właścicielka bez trybu administratora**

Objaśnienie numerów na zrzucie:

- **1** – hasło administratora
- **2** – „Włącz na maks. 30 minut”
- **3** – „O programie” – wersja, licencja
- **4** – „Blokuj” – wylogowanie i blokada dostępu jednym kliknięciem

<!-- koniec objaśnień -->

![Tryb administratora – potwierdzenie hasłem](zrzuty/l-administrator.png)

**Rys. 3. Tryb administratora – potwierdzenie hasłem**

Objaśnienie numerów na zrzucie:

- **1** – zakres trybu administratora i czas blokady: po 5 min bezczynności (domyślnie) lub 30 min od wpisania hasła
- **2** – wpisz hasło administratora
- **3** – „Włącz tryb administratora”
- **4** – zapomniane hasło – kod odzyskiwania

<!-- koniec objaśnień -->

![Więcej – tryb administratora włączony](zrzuty/l-wiecej-admin.png)

**Rys. 4. Więcej – tryb administratora włączony**

Objaśnienie numerów na zrzucie:

- **1** – pasek „Blokada za … min” – czas do automatycznej blokady trybu administratora
- **2** – „Zakończ” – natychmiastowe wyłączenie trybu administratora
- **3** – Aktualizacje programu – opcjonalne sprawdzanie nowej wersji
- **4** – menu administracji: Finanse, Magazyn, Grafik, Kadra i cennik, RODO, Ustawienia…
- **5** – „Wyłącz tryb administratora”

<!-- koniec objaśnień -->

### Aktualizacje programu

**Gdzie:** **Więcej → Aktualizacje programu** (widoczne tylko w trybie administratora).

Przycisk **Włącz sprawdzanie** włącza opcjonalne sprawdzanie nowej wersji na GitHubie raz na dobę (pierwsze sprawdzenie kilka minut po uruchomieniu). Program nie wysyła danych salonu i niczego nie instaluje sam. Gdy pojawi się nowsza wersja, zobaczysz komunikat „Dostępna wersja … Przed aktualizacją zatrzymaj serwer i zachowaj kopię danych.” oraz przyciski **Zobacz zmiany i pobierz** i **Przypomnij jutro**. Aktualizację wykonuje osoba instalująca program według instrukcji instalacji. **Wyłącz sprawdzanie** wyłącza tę funkcję.

![Aktualizacje programu – znaleziono nowszą wersję](zrzuty/l-wiecej-aktualizacje.png)

**Rys. 5. Aktualizacje programu – znaleziono nowszą wersję**

Objaśnienie numerów na zrzucie:

- **1** – pod komunikatem o nowszej wersji: „Zobacz zmiany i pobierz” – strona wydania na GitHubie; „Przypomnij jutro” – ukrywa informację na dobę
- **2** – „Wyłącz sprawdzanie” / „Włącz sprawdzanie”

<!-- koniec objaśnień -->

![O programie](zrzuty/l-o-programie.png)

**Rys. 6. O programie**


### Kolejność konfiguracji nowego salonu

1. **Ustawienia salonu:** sprawdź nazwę, godziny otwarcia, telefony do SMS, automatyczne wylogowanie i dane firmy. Ustaw okres przechowywania danych nieaktywnych klientów. Liczba 0 przy automatycznym wylogowaniu wyłącza tę ochronę.
2. **Kadra i cennik → Nowy pracownik:** wpisz imię, nazwisko, unikalny dla osoby PIN z 6 cyfr, podstawę miesięczną i procenty dla usług damskich, męskich i sprzedaży.
3. **Kadra i cennik → Nowa usługa:** uzupełnij nazwę, kategorię, rodzaj, czas i cenę.
4. **Grafik:** ustaw dni pracy i urlopy.
5. **Magazyn:** utwórz kartoteki, zweryfikuj jednostki i wprowadź rzeczywiste partie. Skonfiguruj kopie i sprawdź telefony według instrukcji instalacji.

Jeśli po aktualizacji widać kreator uzgodnienia, najpierw przejdź procedurę z rozdziału „Kreator uzgodnienia po aktualizacji”. Nie twórz ponownie istniejącej kadry i kartotek.

## Kalendarz na komputerze

**Cel:** przegląd obsady, kolizji i nieobecności całego zespołu.

**Gdzie:** **Kalendarz → Cały salon**. Na komputerze każda fryzjerka ma własną kolumnę.

![Kalendarz dnia na komputerze](zrzuty/l-kalendarz.png)

**Rys. 7. Kalendarz dnia na komputerze**

Objaśnienie numerów na zrzucie:

- **1** – poprzedni / następny dzień
- **2** – szukaj: telefon, imię lub nazwisko
- **3** – „Nowa rezerwacja”
- **4** – kolumny fryzjerek z godzinami pracy z grafiku
- **5** – wizyta – kliknij, aby zobaczyć szczegóły po prawej
- **6** – czerwona linia – aktualna godzina
- **7** – kalendarz miesiąca – kliknij dzień, aby go otworzyć
- **8** – podsumowanie dnia: liczba wizyt, utarg

<!-- koniec objaśnień -->

Kolumny mają stałą szerokość, więc program skraca dłuższe nazwiska i opisy wielokropkiem („Magda Wiśniews…”), a gdy wizyty nakładają się w czasie, dzieli kolumnę („12:00 Bar…”) – pełne dane zobaczysz po kliknięciu wizyty.

![Szczegóły wizyty w panelu](zrzuty/l-kalendarz-szczegoly.png)

**Rys. 8. Szczegóły wizyty w panelu**

Objaśnienie numerów na zrzucie:

- **1** – wybrana wizyta
- **2** – szczegóły i przyciski: Rozlicz wizytę, Edytuj, Przenieś, SMS, Usuń

<!-- koniec objaśnień -->

![Szukanie z kalendarza](zrzuty/l-kalendarz-szukaj.png)

**Rys. 9. Szukanie z kalendarza**

Objaśnienie numerów na zrzucie:

- **1** – wpisz fragment nazwiska lub numeru
- **2** – wyniki – kliknij, aby przejść do wizyty lub umówić kolejną

<!-- koniec objaśnień -->

![Nowa rezerwacja na komputerze](zrzuty/l-nowa-rezerwacja.png)

**Rys. 10. Nowa rezerwacja na komputerze**

Objaśnienie numerów na zrzucie:

- **1** – data
- **2** – godzina
- **3** – fryzjerka
- **4** – usługi
- **5** – telefon – po wybraniu podpowiedzi imię i nazwisko uzupełniają się same
- **6** – „Zapisz”

<!-- koniec objaśnień -->

Szczegóły umawiania, zgód, SMS oraz płatności opisuje instrukcja fryzjerki.

### Wizyta poza godzinami salonu

Program sprawdza każdą rezerwację z godzinami salonu w danym dniu i pokazuje żółte ostrzeżenie z zegarem w formularzu nowej rezerwacji, przy **Przenieś** i **Edytuj**, w szczegółach zaplanowanej wizyty, a po zapisie jako komunikat „Uwaga: … Zapisano mimo to.” Ostrzeżenie nie blokuje zapisu (Rys. 16 w instrukcji 04).

- **Skąd godziny:** z grafiku. Otwarcie to najwcześniejszy początek, a zamknięcie najpóźniejszy koniec pracy osób, które tego dnia pracują. Na przykładowych danych 19.12.2026 to 09:00–18:00.
- **Dzień bez grafiku:** program bierze godziny otwarcia i zamknięcia z **Ustawienia salonu**. Taki dzień (np. niedziela bez wpisów) nie jest traktowany jak wolny.
- **Dzień wolny:** tylko gdy w grafiku wszystkie aktywne osoby mają zaznaczone **Dzień wolny / urlop**. Ostrzeżenie brzmi wtedy „Wizyta wypada w dniu, gdy według grafiku wszyscy mają wolne.” Jeśli salon jest zamknięty w święto, wpisz w grafiku wolne dla całego zespołu.

### Ostatnia wizyta klientki

Po wpisaniu pełnego numeru telefonu znanej klientki formularz rezerwacji pokazuje jej ostatnią rozliczoną wizytę: datę, usługi, fryzjerkę, zużyte materiały i uwagi, a pod spodem zdjęcia przed i po z ostatniej wizyty, na której je zapisano (Rys. 15 w instrukcji 04). Zdjęcia zapisują się tylko przy zgodzie klientki. Wycofanie zgody później nie ukrywa zdjęć już zapisanych. Gdy klientka prosi o usunięcie zdjęć, otwórz wizytę → **Popraw rozliczenie**, zaznacz przy zdjęciu „usuń” i zapisz z powodem. Usunięcie wszystkich danych klientki opisuje rozdział „Klienci i RODO”.

## Kontrola dnia i poprawianie błędów

**Gdzie:** **Rozlicz wizytę → Do rozliczenia dzisiaj** oraz lista rozliczonych wizyt.

Przed zamknięciem dnia przejrzyj **Do rozliczenia dzisiaj** i wyjaśnij każdy wpis.

![Rozlicz – widok właścicielki](zrzuty/l-rozlicz-lista.png)

**Rys. 11. Rozlicz – widok właścicielki**

Objaśnienie numerów na zrzucie:

- **1** – „Wizyta bez rezerwacji”
- **2** – wizyty całego salonu do rozliczenia
- **3** – rozliczone dzisiaj – „Popraw” przy każdej

<!-- koniec objaśnień -->

![Rozliczenie wizyty na komputerze](zrzuty/l-rozlicz-wizyta.png)

**Rys. 12. Rozliczenie wizyty na komputerze**

Objaśnienie oznaczeń (litery, bo program sam numeruje sekcje formularza):

- **A** – właścicielka może zmienić datę, godzinę i fryzjerkę wizyty
- **B** – fryzjerka, której liczy się prowizja
- **C** – usługi i ceny

<!-- koniec objaśnień -->

| Kto | Zakres poprawiania rozliczeń |
|---|---|
| Fryzjerka | Własne wizyty z dzisiaj |
| Właścicielka bez trybu administratora | Dzisiejsze wizyty całego zespołu |
| Właścicielka w trybie administratora | Wizyty z bieżącego miesiąca |

**Kto może rozliczyć rezerwację:** rozliczyć można tylko rezerwację o statusie zaplanowanej. Przy nieobecności najpierw kliknij **Cofnij: jednak przyszła**. Odwołaną rezerwację rozlicz jako **Wizyta bez rezerwacji**. Fryzjerka rozlicza tylko rezerwacje zapisane na siebie. Gdy robi usługę w zastępstwie, przenosi wizytę na siebie (**Przenieś** lub **Edytuj** → **Fryzjerka**). Zmiana zapisuje się w historii zmian. Właścicielka może rozliczyć każdą rezerwację. W polu **Fryzjerka** w formularzu sprawdź wtedy, kto wykonał usługę, bo od tego zależy prowizja.

**Zużycie ponad stan:** gdy w rozliczeniu wpisano więcej materiału albo sprzedaży, niż jest w magazynie, formularz i okno potwierdzenia pokazują ostrzeżenie, np. „Farba kremowa 6.0 60 g: na stanie 90 g, wpisano 120 g. Możesz zapisać, stan będzie ujemny.” (Rys. 25 w instrukcji 04). Po zapisie stan produktu w **Magazyn → Stany** jest ujemny, a produkt ma czerwone oznaczenie. Zwykle znaczy to, że dostawy nie wpisano do magazynu albo pomylono jednostkę. Sprawdź wizytę i dostawy, potem przyjmij brakującą dostawę albo popraw stan w **Inwentaryzacja**. Przy poprawianiu rozliczenia program dolicza do stanu materiał wpisany wcześniej w tej wizycie.

1. Wybierz właściwą wizytę → **Popraw**. Sprawdź osobę, typ usługi, kwoty, zużycie i sprzedaż. Wpisz konkretny powód, np. „120 zł przyjęto kartą, omyłkowo wpisano gotówkę”.
2. Zapisz i sprawdź historię, kasę oraz, jeśli zmieniono ilości, ruchy produktów. Sama zmiana płatności, notatki lub usługi bez zmiany ilości nie pobiera ponownie zapasu.
3. W **Finanse i rozliczenia → Kasa dnia** wybierz datę. Porównaj gotówkę ze sprzedaży z kasą po uwzględnieniu gotówki początkowej i innych ruchów. Kartę i BLIK porównaj z potwierdzeniami. Przy różnicy sprawdź płatności dzielone oraz podobne wizyty anonimowe.
4. Nie usuwaj dwóch podobnych wizyt bez sprawdzenia. Mogły dotyczyć różnych osób. Jeśli błąd dotyczy niedostępnego okresu, zachowaj dokumentację i wyjaśnij go z obsługą programu. Nie twórz fikcyjnej wizyty wyrównującej.

## Grafik

**Cel:** godziny pracy, dni wolne i urlopy zespołu.

**Gdzie:** **Więcej → Grafik** (tryb administratora; na komputerze także w menu po lewej stronie).

1. Wybierz miesiąc strzałkami.
2. Zaznacz dni w kalendarzu. Przyciski **Pn–Pt**, **Soboty** i **Cały miesiąc** ułatwiają wybór.
3. Zaznacz osoby, wpisz godziny od/do albo zaznacz **Dzień wolny / urlop**, dodaj opis i zapisz.
4. Sprawdź wynik w tabeli miesiąca.

![Grafik – grudzień](zrzuty/l-grafik-miesiac.png)

**Rys. 13. Grafik – grudzień**

Objaśnienie numerów na zrzucie:

- **1** – zmiana miesiąca
- **2** – wpisy: godziny pracy, „wolne” (urlop, święto)

<!-- koniec objaśnień -->

W wąskich komórkach tabeli miesiąca program skraca godziny wielokropkiem („Anna 09:00–17:…”); pełne godziny pracy widać w nagłówkach kolumn kalendarza dnia.

![Grafik – ustawianie godzin pracy](zrzuty/l-grafik-zaznacz.png)

**Rys. 14. Grafik – ustawianie godzin pracy**

Objaśnienie numerów na zrzucie:

- **1** – szybkie zaznaczanie: Pn–Pt, Soboty, Cały miesiąc
- **2** – albo klikaj pojedyncze dni (zaznaczone są podświetlone)
- **3** – liczba wybranych dni; „Wyczyść” odznacza
- **4** – osoby, których dotyczy wpis
- **5** – godziny pracy od – do
- **6** – „Dzień wolny / urlop” zamiast godzin
- **7** – „Zapisz” (albo „Usuń wpisy” dla zaznaczonych dni)

<!-- koniec objaśnień -->

![Grafik po zapisaniu](zrzuty/l-grafik-zapisany.png)

**Rys. 15. Grafik po zapisaniu**

Objaśnienie numerów na zrzucie:

- **1** – potwierdzenie zapisu: liczba dni i miesiące

<!-- koniec objaśnień -->

**Uwagi:** zaznaczenia pozostają przy zmianie miesiąca, więc przed kolejną operacją użyj **Wyczyść**. Dzień bez wpisu oznacza pracę w godzinach salonu, a nie wolne.

## Kadra i cennik

**Cel:** pracownicy, PIN-y, stawki prowizji i cennik usług.

**Gdzie:** **Więcej → Kadra i cennik** (tryb administratora; na komputerze także w menu po lewej stronie).

### Pracownicy

1. W sekcji zespołu rozwiń osobę, aby zobaczyć stawki, zmienić PIN (**Zmień PIN**) lub wyłączyć konto.
2. W **Nowy pracownik** wpisz imię, nazwisko, unikalny PIN z 6 cyfr, podstawę miesięczną i procenty dla usług damskich, męskich i sprzedaży. Kliknij **Dodaj** i sprawdź wartości w zespole.

![Kadra – stawki i PIN pracownika](zrzuty/l-kadra-zespol.png)

**Rys. 16. Kadra – stawki i PIN pracownika**

Objaśnienie numerów na zrzucie:

- **1** – osoba z zespołu – kliknij, aby rozwinąć
- **2** – podstawa i prowizje (damskie / męskie / sprzedaż, %)
- **3** – „Zapisz stawki od następnego miesiąca”
- **4** – nowy PIN i „Zmień PIN”
- **5** – „Usuń pracownika” (historia rozliczeń zostaje)

<!-- koniec objaśnień -->

![Kadra – nowy pracownik](zrzuty/l-kadra-nowy.png)

**Rys. 17. Kadra – nowy pracownik**

Objaśnienie numerów na zrzucie:

- **1** – imię i nazwisko
- **2** – PIN (6 cyfr) – przekaż go pracownicy
- **3** – podstawa miesięczna (tu 0 zł – tylko prowizja) i prowizje w %
- **4** – „Dodaj”

<!-- koniec objaśnień -->

**Uwagi:** trwałe zmiany stawek zapisuje się przyciskiem **Zapisz stawki od następnego miesiąca**. Wyłączone konta pozostają w historii raportów.

### Cennik usług

1. W **Nowa usługa** uzupełnij nazwę, kategorię, rodzaj (damska/męska), czas i cenę brutto.
2. Wybierz **Dodaj do cennika** i sprawdź usługę w formularzu rezerwacji.

![Cennik usług](zrzuty/l-cennik.png)

**Rys. 18. Cennik usług**

Objaśnienie numerów na zrzucie:

- **1** – zakładki: Zespół / Cennik
- **2** – usługa – kliknij, aby zmienić cenę, czas lub rodzaj

<!-- koniec objaśnień -->

![Cennik – nowa usługa](zrzuty/l-cennik-nowa.png)

**Rys. 19. Cennik – nowa usługa**

Objaśnienie numerów na zrzucie:

- **1** – nazwa usługi
- **2** – kategoria (grupuje usługi na listach)
- **3** – rodzaj: Damska / Męska (inna prowizja)
- **4** – cena brutto
- **5** – czas w minutach
- **6** – „Dodaj do cennika”

<!-- koniec objaśnień -->

**Uwagi:** usunięcie pozycji użytej w historii ukrywa ją na liście, ale nie zmienia dawnych wizyt.

## Magazyn i zamawianie

### Stany i karta produktu

**Gdzie:** **Magazyn → Stany**. Czerwone oznaczenie stanu to produkt poniżej minimum (także ze stanem ujemnym po zużyciu ponad stan).

![Magazyn – stany](zrzuty/l-magazyn-stany.png)

**Rys. 20. Magazyn – stany**

Objaśnienie numerów na zrzucie:

- **1** – zakładki: Stany, Dostawa, Faktura KSeF, Do zamówienia, Hurtownie, Import listy
- **2** – „+ Produkt” – nowy produkt
- **3** – filtr listy
- **4** – stan poniżej minimum – na czerwono; kliknij, aby otworzyć kartę produktu

<!-- koniec objaśnień -->

W **Magazyn → Stany** dodaj produkt lub otwórz istniejący. Ustaw nazwę, jednostkę (ml, g lub szt.), pojemność opakowania, cenę brutto opakowania i minimum w jednostkach stanu. Dla produktu detalicznego zaznacz **Produkt na sprzedaż klientom** i sprawdź, za jaką jednostkę podajesz cenę sprzedaży. Zapisz i sprawdź kartę.

![Karta produktu](zrzuty/l-produkt.png)

**Rys. 21. Karta produktu**

Objaśnienie numerów na zrzucie:

- **1** – „Inwentaryzacja” – wpisz policzony stan i „Ustaw”
- **2** – „Przyjmij dostawę” tego produktu
- **3** – dane produktu: nazwa, jednostka, pojemność, cena, minimum, sprzedaż
- **4** – „Partie (FIFO)” – z której dostawy i po jakiej cenie schodzi towar
- **5** – ostatnie ruchy: dostawy, zużycie na wizytach, sprzedaż

<!-- koniec objaśnień -->

**Przykład:** farba 100 ml zużywana po 30 ml powinna mieć jednostkę ml i pojemność 100. Dla odżywki sprzedawanej w całych butelkach wygodniejsza jest sztuka i pojemność 1. Unikaj mieszania butelek i mililitrów w jednym rozliczeniu.

### Produkt czasowo nieużywany

Jeśli produktu chwilowo nie kupujesz, zaznacz na karcie **Czasowo nieużywany: pomijaj w zamówieniach** i zapisz. Produkt znika z listy, licznika i tekstu zamówienia, ale zachowuje stan, minimum, wartość, historię i dostępność przy wizycie. Odznacz opcję, aby przywrócić zamawianie.

![Produkt czasowo nieużywany](zrzuty/l-produkt-nieuzywany.png)

**Rys. 22. Produkt czasowo nieużywany**

Objaśnienie numerów na zrzucie:

- **1** – „Czasowo nieużywany: pomijaj w zamówieniach”
- **2** – „Produkt na sprzedaż klientom” + cena sprzedaży

<!-- koniec objaśnień -->

### Nowy produkt

![Nowy produkt](zrzuty/l-produkt-nowy.png)

**Rys. 23. Nowy produkt**

Objaśnienie numerów na zrzucie:

- **1** – nazwa (najlepiej jak na fakturze)
- **2** – jednostka magazynowa: g, ml lub szt.
- **3** – ile jednostek w opakowaniu (500 ml)
- **4** – cena opakowania brutto
- **5** – minimum – poniżej trafia na listę „Do zamówienia”

<!-- koniec objaśnień -->

### Dostawa ręczna, inwentaryzacja i FIFO

1. **Magazyn → Dostawa:** wybierz produkt, liczbę opakowań, cenę brutto jednego opakowania, datę, dokument i hurtownię. Użyj **Przyjmij na stan**. Nie rób tego, jeśli tę pozycję przyjęto już z XML.
2. Sprawdź **Partie (FIFO)** i **Ostatnie ruchy** w karcie. Dwie butelki po 500 ml i 40 zł każda dają 1000 ml o wartości 80 zł. W polu ceny opakowania wpisujesz 40, nie 80.
3. Fakturę z ręcznej dostawy wpisz osobno w **Finanse i rozliczenia → Koszty**, jeśli nie ma jej w ewidencji. Przy późniejszym łączeniu z XML pomiń przyjęte już pozycje.
4. Przy spisie fizycznym porównaj jednostki i ruchy. W **Inwentaryzacja** na karcie produktu wprowadź rzeczywisty stan końcowy, nie samą różnicę, i wybierz **Ustaw**. Nie maskuj w ten sposób błędnej faktury. Ponownie sprawdź stan oraz ewentualny niedobór.

![Dostawa ręczna](zrzuty/l-dostawa.png)

**Rys. 24. Dostawa ręczna**

Objaśnienie numerów na zrzucie:

- **1** – produkt – wpisz fragment nazwy i wybierz
- **2** – liczba opakowań
- **3** – cena opakowania brutto
- **4** – data dostawy
- **5** – numer dokumentu
- **6** – hurtownia; pod polem przypomnienie, że fakturę ujmuje się raz – w Finansach albo z KSeF
- **7** – „Przyjmij na stan” – powstaje nowa partia FIFO

<!-- koniec objaśnień -->

FIFO oznacza rozchód z najstarszej dostępnej partii. Jeśli zostało 20 ml po 0,10 zł/ml i kolejna partia kosztuje 0,15 zł/ml, zużycie 30 ml kosztuje 2 zł + 1,50 zł = 3,50 zł. To koszt do oceny usługi, a nie kolejna pozycja w Finansach.

### Zamówienie i hurtownie

**Magazyn → Do zamówienia** pokazuje w sekcji **Produkty do zamówienia** wszystkie produkty oprócz czasowo nieużywanych. Kolorowa plakietka przy nazwie opisuje stan:

- **Brak na stanie** (czerwona) – stan 0 albo ujemny,
- **Poniżej minimum** (pomarańczowa),
- **Równo z minimum** (żółta),
- **Powyżej minimum** (zielona),
- **Bez minimum** (zielona) – produkt ma minimum 0.

1. Sprawdź zaznaczenia. Program sam zaznacza produkty poniżej minimum i proponuje liczbę opakowań, która uzupełni stan do minimum. Produkt bez minimum nie jest zaznaczony, nawet gdy go brak.
2. Zaznacz inne produkty, które chcesz zamówić, i zmień liczbę opakowań w polu **op.** (od 1 do 9999).
3. Tekst w sekcji **Tekst zamówienia** zmienia się od razu. Użyj **Kopiuj** albo **Pobierz**. Pobrany plik zawiera tylko zaznaczone produkty.
4. Przekaż zamówienie hurtowni. Samo skopiowanie nie wysyła zamówienia.
5. Gdy towar przyjdzie, kliknij **+** w wierszu produktu. Otworzy się **Dostawa** z wybranym produktem. Hurtownię dodaj przez nazwę i opcjonalny NIP. Dostawcy z KSeF dopisują się automatycznie.

![Do zamówienia](zrzuty/l-zamowienie.png)

**Rys. 25. Do zamówienia**

Objaśnienie numerów na zrzucie:

- **1** – kolor i plakietka stanu: czerwony – brak na stanie, pomarańczowy – poniżej minimum, żółty – równo z minimum, zielony – powyżej minimum (albo „Bez minimum”)
- **2** – zaznaczenie – produkt trafia do zamówienia; poniżej minimum zaznaczone od razu
- **3** – liczba opakowań – program proponuje tyle, ile brakuje do minimum, a dla pozostałych 1; możesz ją zmienić (tu Lakier: zaznaczony ręcznie, 2 op.)
- **4** – „+” – przyjęcie dostawy tego produktu
- **5** – tekst zamówienia – tylko zaznaczone produkty
- **6** – „Kopiuj” albo „Pobierz” (plik tekstowy z zaznaczonymi produktami)

<!-- koniec objaśnień -->

![Hurtownie](zrzuty/l-hurtownie.png)

**Rys. 26. Hurtownie**

Objaśnienie numerów na zrzucie:

- **1** – nazwa hurtowni
- **2** – NIP – rozpoznaje dostawcę w fakturach KSeF
- **3** – „Zapisz”

<!-- koniec objaśnień -->

### Import listy produktów

Wykonaj kopię i wypróbuj jeden wiersz. Wklej po jednym produkcie na linię, bez nagłówka, w kolejności: nazwa; jednostka; pojemność; cena opakowania brutto; minimum; VAT; sprzedaż tak/nie; cena sprzedaży. Przykład formatu:

    Odżywka 200 ml;szt;1;30;3;23;tak;49

Wartości w przykładzie są umowne. Istniejąca nazwa powoduje aktualizację produktu. Import listy to nie przyjęcie faktury. Po imporcie sprawdź kartoteki i partie.

![Import listy produktów](zrzuty/l-import.png)

**Rys. 27. Import listy produktów**

Objaśnienie numerów na zrzucie:

- **1** – wklej listę produktów (jeden w wierszu, wg opisu powyżej pola)
- **2** – „Importuj”

<!-- koniec objaśnień -->

## Faktury KSeF z uzgodnieniem

**Gdzie:** **Magazyn → Faktura KSeF**.

| Co już zapisano? | Jak postąpić |
|---|---|
| Nic | Importuj pełny koszt i przypisz tylko towary, które mają wejść na stan. |
| Koszt ręczny | Powiąż XML z istniejącym kosztem po sprawdzeniu daty i kwoty. Nie dodawaj drugiego kosztu. |
| Tylko dostawę | Zapisz koszt, a przyjęte już towary pomiń w magazynie. |
| Koszt i dostawę | Nie powtarzaj przyjęcia. Jeśli potrzebujesz powiązania XML, wskaż istniejący koszt i pomiń przyjęte towary. |
| Zaimportowany XML | Sprawdź **Przyjęte faktury**. Zmianę z dokumentu korygującego obsłuż jako korektę. |

### Zwykły import

1. Przygotuj plik XML KSeF FA(3) w PLN z Aplikacji Podatnika lub od księgowej. PDF nie zastąpi XML. Wybierz **Magazyn → Faktura KSeF**, wskaż plik i kliknij **Pokaż podgląd**.

![Faktura KSeF – wczytanie pliku XML](zrzuty/l-ksef-wczytaj.png)

**Rys. 28. Faktura KSeF – wczytanie pliku XML**

Objaśnienie numerów na zrzucie:

- **1** – „Wybierz plik” – plik XML faktury pobrany z KSeF
- **2** – „Pokaż podgląd” – nic jeszcze nie zapisuje
- **3** – przyjęte wcześniej faktury

<!-- koniec objaśnień -->

2. Sprawdź wystawcę, NIP, numer, datę, kwotę brutto, numer KSeF i kategorię kosztu. Program rozpoznaje fakturę po wystawcy i numerze, a dodatkowo wykorzystuje numer KSeF. Zawsze stosuj ten sam NIP, nie zastępuj go na zmianę nazwą.
3. Dla każdego wiersza wybierz produkt albo pomiń przyjęcie, np. dla transportu. Sprawdź propozycje z wcześniejszych faktur. Zaznacz zapamiętanie tylko dla pewnych dopasowań.
4. **Przelicznik** to liczba jednostek magazynowych w jednej jednostce faktury. Dla 3 opakowań po 250 ml wpisz 250, nie 750. Wynik to 750 ml. Przy wartości całego wiersza 90 zł wycena wynosi 0,12 zł/ml.
5. Sprawdź podgląd kosztu i ilości. Zatwierdź dopiero, gdy się zgadzają. W **Koszty** sprawdź jeden wpis na całą kwotę z datą dokumentu, a w kartach produktów tylko wybrane partie. Jeżeli program zgłasza duplikat, nie zmieniaj numeru, aby obejść ostrzeżenie.

![Faktura KSeF – podgląd z rozbieżnością](zrzuty/l-ksef-podglad.png)

**Rys. 29. Faktura KSeF – podgląd z rozbieżnością**

Objaśnienie numerów na zrzucie:

- **1** – rozbieżność: kwota faktury ≠ suma pozycji (np. rabat na dokumencie)
- **2** – dane faktury: sprzedawca, data, numer KSeF, pełny koszt brutto
- **3** – kategoria kosztu w Finansach

<!-- koniec objaśnień -->

### Rozbieżność ponad 2 grosze

Przy różnicy między sumą pozycji brutto a kwotą dokumentu program pokazuje ostrzeżenie. Porównaj XML z fakturą, sprawdź rabaty i zaokrąglenia. Sam podgląd nie zapisuje kosztu ani dostawy. Jeśli nie potrafisz uzasadnić kwoty, przerwij i wyjaśnij różnicę z wystawcą. Na zrzutach użyto przykładowej faktury FV/2026/12/0457 na 312,80 zł, w której suma wierszy różni się od kwoty dokumentu.

**Wariant A: tylko koszt.** Wybierz **Tylko koszt, bez przyjmowania czegokolwiek do magazynu** i **Pomiń wszystkie pozycje w magazynie**. Wpisz uzasadnienie, zaznacz potwierdzenie ręcznego uzgodnienia, sprawdź podgląd i wybierz **Potwierdzam i zapisuję**. Nie wyrównuj pozycji na siłę. Zapisze się pełny koszt bez nowych partii.

![Wariant A – tylko koszt](zrzuty/l-ksef-tylko-koszt.png)

**Rys. 30. Wariant A – tylko koszt**

Objaśnienie numerów na zrzucie:

- **1** – „Tylko koszt, bez przyjmowania czegokolwiek do magazynu”
- **2** – uzasadnienie (obowiązkowe)
- **3** – potwierdzenie pełnej kwoty kosztu
- **4** – „Pomiń wszystkie pozycje w magazynie”

<!-- koniec objaśnień -->

**Wariant B: koszt i zapas.**

1. Wybierz **Uzgodnij wartości pozycji**. Wpisz łączną wartość brutto każdego wiersza po rabacie, nie cenę jednej sztuki. Rabat towarowy uwzględnij w wartości towaru.
2. Przypisz produkty i przeliczniki. Pominięty transport nadal liczy się do sumy. W polu kwoty poza pozycjami wpisz tylko udokumentowaną wartość, której nie ma w wierszach.
3. Sprawdź równość: wszystkie uzgodnione wiersze + kwota poza pozycjami = pełna kwota faktury. Przykład: dokument 110 zł, towar po rabacie 100 zł, transport 10 zł. Przyjmij towar za 100 zł, pomiń magazynowo transport, poza pozycjami pozostaw 0 zł. Koszt ma wynieść 110 zł.
4. Wpisz powód, zaznacz ręczne uzgodnienie i sprawdź podgląd. **Wróć bez zapisu** pozwala poprawić formularz. Gdy wynik jest prawidłowy, wybierz **Potwierdzam i zapisuję**. Sprawdź historię decyzji i partie. Oryginalny XML pozostaje niezmieniony.

![Wariant B – uzgodnienie wartości pozycji](zrzuty/l-ksef-uzgodnienie.png)

**Rys. 31. Wariant B – uzgodnienie wartości pozycji**

Objaśnienie numerów na zrzucie:

- **1** – „Uzgodnij wartości pozycji (możliwe przyjęcie do magazynu)”
- **2** – kwota poza pozycjami – zwykle 0
- **3** – uzasadnienie z dokumentu (np. rabat 10%)
- **4** – zaznacz potwierdzenie

<!-- koniec objaśnień -->

![Pozycje faktury – dopasowanie do magazynu](zrzuty/l-ksef-pozycje.png)

**Rys. 32. Pozycje faktury – dopasowanie do magazynu**

Objaśnienie numerów na zrzucie:

- **1** – łączna wartość brutto pozycji po rabacie (172,80 zł)
- **2** – produkt w magazynie (wpisz fragment nazwy) albo „pomiń tę pozycję”
- **3** – przelicznik: 1 szt. z faktury = 60 g na stanie
- **4** – „Zapamiętaj dla tego dostawcy” – następnym razem dopasuje się samo
- **5** – transport: „pomiń tę pozycję” (tylko koszt)

<!-- koniec objaśnień -->

Pola **Produkt w magazynie** są wąskie, więc program ucina w nich dłuższe nazwy (na zrzucie „Propozycja: Farba kremowa 6.0…” i „Odżywka nawilżająca 200 ml (sz…”). To wygląd programu, a nie błąd danych. Pełna nazwa jest w wierszu **Propozycja** nad polem.

![Podgląd skutków przed zapisem](zrzuty/l-ksef-skutki.png)

**Rys. 33. Podgląd skutków przed zapisem**

Objaśnienie numerów na zrzucie:

- **1** – podsumowanie uzgodnienia: kwoty przed i po
- **2** – „Wróć bez zapisu” – powrót do formularza z wpisanymi danymi
- **3** – „Potwierdzam i zapisuję” – zapis kosztu i dostawy

<!-- koniec objaśnień -->

![Faktura przyjęta](zrzuty/l-ksef-przyjete.png)

**Rys. 34. Faktura przyjęta**

Objaśnienie numerów na zrzucie:

- **1** – faktura na liście przyjętych
- **2** – zapamiętane dopasowania nazw z faktur do produktów

<!-- koniec objaśnień -->

### Korekta faktury

Wczytaj XML korekty i wskaż dokument pierwotny. Dla odpowiedniej partii wpisz zmianę ilości i cenę brutto po korekcie. Ujemna ilość oznacza zwrot, zero oznacza zmianę samej ceny. Nie można zwrócić więcej, niż zostało w partii. Sprawdź wpływ na koszt i stan w podglądzie, zatwierdź i porównaj ruchy. Korekta ceny dotyczy pozostałego zapasu, nie przelicza automatycznie dawnych wizyt.

## Finanse

**Gdzie:** **Więcej → Finanse i rozliczenia** (tryb administratora; na komputerze także w menu po lewej stronie). Zakładki: Kasa dnia, Koszty, Raport okresu, Opłacalność usług, Podsumowania.

**Wynik salonu = przychód brutto z usług i sprzedaży − koszty w Finansach − należne pensje.** Program nie prowadzi ewidencji VAT ani deklaracji podatkowych.

### Kasa dnia

![Kasa dnia](zrzuty/l-finanse-kasa.png)

**Rys. 35. Kasa dnia**

Objaśnienie numerów na zrzucie:

- **1** – zakładki finansów
- **2** – wybór dnia
- **3** – utarg dnia i podział płatności
- **4** – utarg każdej osoby
- **5** – lista rozliczonych wizyt – kliknij, aby otworzyć

<!-- koniec objaśnień -->

### Koszty

W **Koszty** wpisuj rzeczywiste koszty, np. czynsz, media i faktury. Wybierz datę, kategorię, kwotę i opis. Dla faktury zaznacz dokument i wpisz wystawcę oraz numer. Nie wpisuj drugi raz pensji, zaliczek ani wartości FIFO.

![Koszty](zrzuty/l-finanse-koszty.png)

**Rys. 36. Koszty**

Objaśnienie numerów na zrzucie:

- **1** – data kosztu (decyduje o miesiącu)
- **2** – kwota brutto
- **3** – kategoria
- **4** – opis
- **5** – faktura: wystawca (NIP), numer, opcjonalnie numer KSeF
- **6** – „Dodaj koszt”
- **7** – miesiąc listy kosztów; krzyżyk usuwa koszt

<!-- koniec objaśnień -->

### Raport okresu i opłacalność usług

**Przykład:** przychód 28 000 zł, koszty 9000 zł i pensje 11 000 zł dają wynik 8000 zł. Jeśli w kosztach jest już faktura za produkty, nie odejmuj ponownie wartości zużytych materiałów. **Raport okresu** służy do porównania pełnych miesięcy. W **Opłacalność usług** analizuj osobno materiały, prowizje i wynik na godzinę. Zysk pełny uwzględnia także podział kosztów stałych i podstaw według czasu pracy.

![Raport okresu](zrzuty/l-finanse-raport.png)

**Rys. 37. Raport okresu**

Objaśnienie numerów na zrzucie:

- **1** – okres od – do i „Pokaż”
- **2** – przychód, wynagrodzenia, zakupy materiałów, koszty stałe, zysk
- **3** – należne pensje – kliknij osobę, aby zobaczyć składniki

<!-- koniec objaśnień -->

![Opłacalność usług](zrzuty/l-finanse-uslugi.png)

**Rys. 38. Opłacalność usług**

Objaśnienie numerów na zrzucie:

- **1** – liczba wykonań, przychód, materiały, prowizje, zysk na godzinę i pełny zysk

<!-- koniec objaśnień -->

![Podsumowania miesięcy](zrzuty/l-finanse-podsumowania.png)

**Rys. 39. Podsumowania miesięcy**

Objaśnienie numerów na zrzucie:

- **1** – „Podgląd i dodatki do wynagrodzeń” – bieżący miesiąc
- **2** – podsumowane miesiące: wersja, zysk, PDF i CSV

<!-- koniec objaśnień -->

## Wynagrodzenia, zaliczki i zamknięcie miesiąca

### Stawki i rozrachunki

1. W **Kadra i cennik** sprawdź podstawę i trzy stawki. Trwałe zmiany zapisz przyciskiem **Zapisz stawki od następnego miesiąca**. W **Ustawienia salonu** wybierz prowizję od ceny sprzedaży lub marży. Zmiana metody także obowiązuje od kolejnego miesiąca.
2. Przy usłudze męskiej za 100 zł i stawce 40% prowizja to 40 zł. Dla produktu za 80 zł o koszcie 50 zł przy stawce 10% prowizja od ceny to 8 zł, a od marży 3 zł. Sprawdź metodę obowiązującą w rozliczanym miesiącu.
3. Otwórz **Podgląd bieżącego miesiąca** lub właściwe podsumowanie. Wybierz osobę. Jeśli korekta dotyczy tylko tego miesiąca, użyj **Podstawa tylko za ten miesiąc** i podaj przyczynę. Sprawdź również podstawy osób bez wizyt.
4. W sekcji **Dodatek, potrącenie lub zaliczka** wybierz właściwy typ i kwotę. Dla zaliczki podaj rzeczywistą datę przekazania. Nie zapisuj jej jako potrącenia.
5. Pensja = podstawa + prowizje + dodatki − potrącenia. Przykład: 3000 + 800 + 200 − 100 = 3900 zł. Po zaliczce 500 zł pozostaje 3400 zł do przekazania. Koszt pensji to nadal 3900 zł.
6. Po zakończeniu miesiąca i faktycznej zapłacie wybierz **Oznacz pozostałą kwotę jako wypłaconą**. Sprawdź saldo. Przy pomyłce najpierw porównaj przelewy i gotówkę, dopiero potem usuń błędny składnik. Nie dodawaj fikcyjnego potrącenia.

![Podgląd bieżącego miesiąca](zrzuty/l-miesiac-grudzien.png)

**Rys. 40. Podgląd bieżącego miesiąca**

Objaśnienie numerów na zrzucie:

- **1** – podgląd na bieżąco – miesiąc jeszcze niepodsumowany
- **2** – wynik salonu w grudniu
- **3** – rozliczenie osoby: podstawa, prowizja, dodatki, potrącenia, zaliczki, pozostało do wypłaty

<!-- koniec objaśnień -->

![Grudzień – zaliczka i dodatki](zrzuty/l-miesiac-zaliczka.png)

**Rys. 41. Grudzień – zaliczka i dodatki**

Objaśnienie numerów na zrzucie:

- **1** – osoba
- **2** – rodzaj: Dodatek, Potrącenie lub Zaliczka
- **3** – opis i kwota
- **4** – data przekazania zaliczki
- **5** – „Dodaj”
- **6** – „Podstawa tylko za ten miesiąc” – jednorazowa zmiana z powodem

<!-- koniec objaśnień -->

### Zamknięcie miesiąca, przeliczenie i archiwum raportów

1. Sprawdź niezamknięte wizyty, płatności dzielone, typy usług, sprzedaż, dokumenty kosztowe, stany, stawki, dodatki, potrącenia i zaliczki.
2. W **Więcej** lub **Finanse i rozliczenia → Podsumowania** otwórz miesiąc. **Podsumuj** pojawia się ostatniego dnia po najpóźniejszym końcu pracy z grafiku. Bez grafiku decyduje godzina zamknięcia z ustawień. Gdy wszyscy mają wolne, przycisk może być dostępny od rana.
3. Jeśli nie zamkniesz miesiąca ręcznie, program przewiduje automatyczne podsumowanie pierwszego dnia kolejnego miesiąca. Sprawdź, czy wpis powstał. Podgląd bieżący nie jest końcowym raportem.
4. Sprawdź wynik, rozrachunki i wersję. Gdy raport jest nieaktualny, wybierz **Przelicz ponownie** przed eksportem **PDF** lub **CSV**. Starsze wersje zachowuje **Archiwum JSON**.
5. Zapisz raport w chronionym miejscu. Wykonaj kopię danych i sprawdź jej datę. Raport nie zastępuje kopii bazy i zdjęć.

![Podsumowanie listopada – raport nieaktualny](zrzuty/l-miesiac-nieaktualny.png)

**Rys. 42. Podsumowanie listopada – raport nieaktualny**

Objaśnienie numerów na zrzucie:

- **1** – kiedy i w której wersji podsumowano miesiąc
- **2** – po dopisaniu kosztu z datą listopadową raport jest nieaktualny
- **3** – „Przelicz ponownie” – powstaje nowa wersja (stare zostają w archiwum)
- **4** – PDF, CSV i „Archiwum JSON” (wszystkie wersje)

<!-- koniec objaśnień -->

![Podsumowanie listopada po przeliczeniu](zrzuty/l-miesiac-listopad.png)

**Rys. 43. Podsumowanie listopada po przeliczeniu**

Objaśnienie numerów na zrzucie:

- **1** – nowa wersja podsumowania
- **2** – rozrachunek osoby: należna pensja, zaliczki, wypłacono, pozostało
- **3** – „Oznacz pozostałą kwotę jako wypłaconą” – po wypłacie pensji

<!-- koniec objaśnień -->

**Archiwum JSON** nie otwiera nowej strony. Przeglądarka pobiera plik (np. `archiwum-2026-11.json`) ze wszystkimi wersjami raportu: numerem wersji, datą utworzenia i pełnymi kwotami. Dlatego nie ma osobnego zrzutu. Plik przechowuj razem z PDF.

## Klienci i RODO

- **Dokumenty:** w **Ustawienia salonu** uzupełnij administratora danych, adres, NIP i kontakt. W **RODO i dane klientów** (tryb administratora) pobierz pustą klauzulę i pusty formularz zgód. Formularz zgód z danymi klientki jest na jej karcie (**Formularz zgód do podpisu (PDF)**) i mogą go pobrać wszyscy, także fryzjerki.
- **Zgody:** odnotuj decyzję i sposób jej wyrażenia. Informacje zdrowotne wpisuj wyłącznie w przeznaczonej sekcji po wyraźnej zgodzie. Jej wycofanie usuwa zapisane informacje zdrowotne.
- **Eksport:** zweryfikuj tożsamość i wybierz **Pobierz dane klienta**. ZIP obejmuje PDF, CSV, JSON i zdjęcia. Przekaż go bezpiecznie właściwej osobie.
- **Anonimizacja:** przed wpisaniem **USUŃ** sprawdź osobę i przyszłe terminy. Usunięcie danych kasuje zdjęcia, odwołuje przyszłe rezerwacje i zostawia anonimowe rozliczenia. Przy zbiorczym usuwaniu nieaktywnych sprawdź każdą zaznaczoną osobę.

![Karta klienta – prawa RODO](zrzuty/l-klient-rodo.png)

**Rys. 44. Karta klienta – prawa RODO**

Objaśnienie numerów na zrzucie:

- **1** – „Pobierz dane klienta (ZIP)” – PDF, CSV, JSON i zdjęcia
- **2** – wpisz USUŃ, aby potwierdzić
- **3** – „Usuń dane osobowe” – wizyty zostają bez imienia, nazwiska i telefonu
- **4** – historia zgód: kto, kiedy, jak

<!-- koniec objaśnień -->

![Edycja danych klienta](zrzuty/l-klient-edycja.png)

**Rys. 45. Edycja danych klienta**


![RODO i dane klientów](zrzuty/l-rodo.png)

**Rys. 46. RODO i dane klientów**

Objaśnienie numerów na zrzucie:

- **1** – klauzula informacyjna i formularz zgód do wydruku (PDF)
- **2** – klienci nieaktywni dłużej niż okres przechowywania
- **3** – wpisz USUŃ i „Usuń dane zaznaczonych”

<!-- koniec objaśnień -->

**Uwagi:** na zrzucie pole potwierdzenia ma wpisane **USUŃ**, ale przycisk nie został naciśnięty. Anonimizacji nie da się cofnąć.

## Ustawienia salonu

**Gdzie:** **Więcej → Ustawienia salonu** (tryb administratora; na komputerze także w menu po lewej stronie). Tu ustawisz nazwę, godziny, telefony SMS, automatyczne wylogowanie, dane firmy i RODO, okres przechowywania danych, metodę prowizji od sprzedaży oraz pobierzesz plik **Zgłoś błąd**.

![Ustawienia salonu](zrzuty/l-ustawienia.png)

**Rys. 47. Ustawienia salonu**

Objaśnienie numerów na zrzucie:

- **1** – nazwa, godziny, typ telefonów (SMS), auto-wylogowanie
- **2** – prowizja od sprzedaży: od ceny lub od marży (od następnego miesiąca)
- **3** – dane administratora danych do klauzuli; okres przechowywania; ukrywanie numerów
- **4** – „Zapisz ustawienia”
- **5** – „Zgłoś błąd” – plik zgłoszenia bez danych klientów

<!-- koniec objaśnień -->

## Bezpieczeństwo i dostęp

**Gdzie:** **Więcej → Bezpieczeństwo i dostęp** (tryb administratora). Tu ustawisz limit bezczynności administratora, zmienisz hasło, utworzysz nowy kod odzyskiwania, odblokujesz profile, wybierzesz sposób udostępniania programu i sprawdzisz certyfikat salonu. W **Bezpieczeństwo i dostęp** sprawdzaj dziennik logowań oraz blokady. Odblokuj profil po ustaleniu, kto próbował się zalogować.

- **Blokady PIN-u:** 5 błędnych prób na jednym urządzeniu blokuje profil na tym urządzeniu na 15 minut. 30 błędnych prób w ciągu 15 minut ze wszystkich urządzeń razem blokuje profil wszędzie, także dla poprawnego PIN-u. W obu przypadkach program pokazuje „Zbyt wiele błędnych prób. Spróbuj ponownie za 15 minut.” **Odblokuj** zdejmuje blokadę od razu.
- **Zmiana PIN-u** (**Kadra i cennik → Zmień PIN**): program pokazuje „Zmieniono PIN. Na innych urządzeniach trzeba zalogować się ponownie.” Osoba loguje się wszędzie nowym PIN-em.
- **Zmiana hasła administratora:** program pokazuje „Zmieniono hasło administratora. Tryb administratora na innych urządzeniach został wyłączony.”

Tak wygląda telefon fryzjerki po pięciu błędnych PIN-ach:

![Zablokowany profil](zrzuty/t-logowanie-blokada.png)

**Rys. 48. Zablokowany profil**

Objaśnienie numerów na zrzucie:

- **1** – po 5 błędnych PIN-ach profil jest zablokowany na 15 minut

<!-- koniec objaśnień -->

![Bezpieczeństwo i dostęp](zrzuty/l-bezpieczenstwo.png)

**Rys. 49. Bezpieczeństwo i dostęp**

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

### Blokada administratora

W polu **Minuty bezczynności (1–30)** wpisz, po ilu minutach bez działania tryb administratora ma się wyłączyć (domyślnie 5), i kliknij **Zapisz limit**. Program potwierdza „Zapisano limit bezczynności administratora.”. Niezależnie od tej liczby dostęp administratora wygasa najpóźniej po 30 minutach od wpisania hasła.

![Blokada administratora – limit bezczynności](zrzuty/l-bezpieczenstwo-limit.png)

**Rys. 50. Blokada administratora – limit bezczynności**

Objaśnienie numerów na zrzucie:

- **1** – minuty bezczynności, po których tryb administratora się wyłącza (1–30)
- **2** – „Zapisz limit”

<!-- koniec objaśnień -->

### Udostępnianie

W sekcji **Udostępnianie** wybierasz, skąd można otworzyć program:

- **Tylko ten komputer (bez dostępu z sieci i bez certyfikatu)** – program działa tylko na komputerze recepcji, telefony nie połączą się.
- **HTTPS – szyfrowane połączenie z certyfikatem salonu (Wi-Fi salonu, VPN, internet)** – komputer i telefony w sieci salonu.
- **Za serwerem pośredniczącym (Caddy, nginx, tunel)** – wariant zaawansowany, konfiguruje go informatyk.
- **HTTP bez szyfrowania – tylko do rozwiązywania problemów** – nie używaj na co dzień.

Po wybraniu kliknij **Zapisz udostępnianie**. Zmiana działa po ponownym uruchomieniu programu (okno serwera: **Zatrzymaj i zamknij program**, potem uruchom program ponownie). Wszyscy będą wtedy wylogowani.

![Udostępnianie – sposób dostępu do programu](zrzuty/l-udostepnianie.png)

**Rys. 51. Udostępnianie – sposób dostępu do programu**

Objaśnienie numerów na zrzucie:

- **1** – Tylko ten komputer – bez sieci, certyfikatu i telefonów
- **2** – HTTPS – komputer i telefony w sieci salonu (z certyfikatem salonu)
- **3** – za serwerem pośredniczącym (zaawansowane)
- **4** – HTTP bez szyfrowania – tylko do rozwiązywania problemów
- **5** – „Zapisz udostępnianie” – działa po ponownym uruchomieniu serwera

<!-- koniec objaśnień -->

Kopie, certyfikaty i odzyskiwanie hasła opisuje szczegółowo instrukcja instalacji.

## Kopie zapasowe

**Gdzie:** **Więcej → Kopie zapasowe**. Ustaw folder (np. dysk USB), częstotliwość, godzinę i liczbę kopii, wybierz **Zapisz harmonogram**, a potem **Zrób kopię teraz**. Przywracanie wymaga wpisania **PRZYWRÓĆ** (opis w instrukcji instalacji). Po przywróceniu program sprawdza bazę, kończy wszystkie sesje i otwiera ekran logowania. Każda osoba loguje się ponownie.

Plik kopii może mieć najwyżej 500 MB. Przed przywróceniem program sprawdza też rozmiar bazy i zdjęć w archiwum oraz wolne miejsce na dysku. Gdy coś się nie zgadza, pokazuje komunikat, np. „Plik kopii jest za duży (maksymalnie 500 MB). Nie zmieniono danych.”, i zostawia obecne dane bez zmian. Szczegóły w instrukcji instalacji.

![Kopie zapasowe](zrzuty/l-kopie.png)

**Rys. 52. Kopie zapasowe**

Objaśnienie numerów na zrzucie:

- **1** – „Zrób kopię teraz”
- **2** – folder kopii (najlepiej dysk zewnętrzny lub sieciowy)
- **3** – częstotliwość, godzina, dzień tygodnia, ile kopii trzymać
- **4** – „Zapisz harmonogram”
- **5** – zapisane kopie – „Pobierz”
- **6** – przywracanie: plik ZIP kopii
- **7** – wpisz PRZYWRÓĆ i „Przywróć dane”

<!-- koniec objaśnień -->

## Pomoc i kod odzyskiwania

**Pomoc** w menu Więcej zawiera skrót najważniejszych zasad. W **Bezpieczeństwo i dostęp** przycisk **Utwórz nowy kod i kartkę PDF** tworzy nowy kod odzyskiwania hasła administratora. Nowy kod unieważnia poprzedni. Na ekranie z kodem kliknij **Pobierz kartkę PDF do wydruku** od razu: kartkę można pobrać tylko raz i tylko przez 30 minut od utworzenia kodu. Później program pokaże „Kartkę z kodem można pobrać tylko raz, zaraz po jego utworzeniu.” Wtedy przepisz kod z ekranu albo utwórz nowy. Wydrukuj go i przechowuj poza komputerem.

![Pomoc w programie](zrzuty/l-pomoc.png)

**Rys. 53. Pomoc w programie**


![Nowy kod odzyskiwania](zrzuty/l-kod-odzyskiwania.png)

**Rys. 54. Nowy kod odzyskiwania**

Objaśnienie numerów na zrzucie:

- **1** – kod odzyskiwania – zapisz na kartce
- **2** – kartka PDF do wydruku (do pobrania tylko raz)
- **3** – „Zapisałam kod – dalej”

<!-- koniec objaśnień -->

## Kreator uzgodnienia po aktualizacji

**Cel:** jednorazowe sprawdzenie danych z wersji 4.0.1 według nowych zasad (wszystko brutto, FIFO, zaliczki osobno od potrąceń).

**Gdzie:** pojawia się sam po aktualizacji. Do jego zakończenia finanse i rozliczenia miesięcy są zablokowane.

![Uzgodnienie danych po aktualizacji](zrzuty/u-blokada.png)

**Rys. 55. Uzgodnienie danych po aktualizacji**

Objaśnienie numerów na zrzucie:

- **1** – liczba pozycji do uzgodnienia
- **2** – bieżąca pozycja: opis, dane historyczne, decyzja
- **3** – lista wszystkich pozycji – kliknij, aby przejść do wybranej
- **4** – komunikat: finanse są zablokowane do zakończenia uzgodnienia

<!-- koniec objaśnień -->

1. Sprawdź usługi damskie i męskie oraz możliwe duplikaty wizyt. Porównaj wpisy z kalendarzem i płatnościami.

![Uzgodnienie usługi z historii](zrzuty/u-usluga.png)

**Rys. 56. Uzgodnienie usługi z historii**

Objaśnienie numerów na zrzucie:

- **1** – rzeczywisty rodzaj usługi: Damska / Męska
- **2** – uzasadnienie
- **3** – zatwierdzenie

<!-- koniec objaśnień -->

2. Uzgodnij koszty, identyfikatory faktur i powiązania. Wskaż właściwy dokument przy duplikacie. Sprawdź osobno powtórzone partie i nadmiarowe koszty, bo samo wskazanie duplikatu dokumentu nie naprawia wszystkich ruchów.

![Uzgodnienie kosztu](zrzuty/u-koszt.png)

**Rys. 57. Uzgodnienie kosztu**

Objaśnienie numerów na zrzucie:

- **1** – „Dane historyczne (do weryfikacji)” – porównaj z dokumentem
- **2** – zachowaj koszt albo wyłącz duplikat (historia zostaje)
- **3** – uzasadnienie / dokument potwierdzający (obowiązkowe)
- **4** – „Zatwierdzam poprawność tej pozycji”
- **5** – „Zapisz decyzję”

<!-- koniec objaśnień -->

3. Sprawdź historię zatrudnienia, podstaw i stawek. Oddziel zaliczki od potrąceń. Porównaj kwoty z rzeczywistymi wypłatami.

![Uzgodnienie stawek pracownika](zrzuty/u-pracownik.png)

**Rys. 58. Uzgodnienie stawek pracownika**

Objaśnienie numerów na zrzucie:

- **1** – historyczna zmiana stawek: od miesiąca…
- **2** – podstawa i procenty obowiązujące od tego miesiąca
- **3** – data zatrudnienia

<!-- koniec objaśnień -->

4. Zweryfikuj historyczne koszty brutto FIFO oraz ilości pozostałe w partiach. Nie przyjmuj ponownie dawnych dostaw. Porównaj ilości ze spisem i dokumentami.

![Uzgodnienie partii magazynu](zrzuty/u-partia.png)

**Rys. 59. Uzgodnienie partii magazynu**

Objaśnienie numerów na zrzucie:

- **1** – rzeczywista pozostała ilość (policz na półce)
- **2** – cena jednostkowa brutto z faktury

<!-- koniec objaśnień -->

5. Dla każdej pozycji wpisz podstawę decyzji, zaznacz poprawność i wybierz **Zapisz decyzję**. Możesz przerwać po zapisaniu. Gdy coś jest niejasne, nie zatwierdzaj całości.
6. Po sprawdzeniu wszystkich pozycji potwierdź kompletność i wybierz **Zakończ kreator**. Otwórz nieaktualne raporty i wybierz **Przelicz ponownie**. Sprawdź nowe wersje i archiwum.

![Uzgodnienie – zasady](zrzuty/u-zasady.png)

**Rys. 60. Uzgodnienie – zasady**

Objaśnienie numerów na zrzucie:

- **1** – ostatnia pozycja „zasady” – potwierdzenie modelu brutto i kompletności
- **2** – uzasadnienie
- **3** – „Zapisz decyzję”; po wszystkich pozycjach pojawi się „Zakończ kreator”

<!-- koniec objaśnień -->

**Uwagi:** w salonie z długą historią lista bywa długa (na przykładowych danych 849 pozycji: każda historyczna usługa i wizyta). Możesz przerywać pracę po zapisaniu decyzji.
