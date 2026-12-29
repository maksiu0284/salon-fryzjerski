# Salon Fryzjerski 4.1.5 | Instrukcja fryzjerki – komputer w recepcji

**Praca fryzjerki w przeglądarce na komputerze salonu · 29.12.2026 · wydanie ze zrzutami ekranu**

Ta instrukcja opisuje te same czynności co instrukcja telefonowa, ale w widoku komputerowym: menu po lewej stronie, kalendarz z kolumnami wszystkich fryzjerek i panel szczegółów po prawej. Pokazuje tylko to, co widzi fryzjerka. Funkcje właścicielki (Finanse, Grafik, Kadra i cennik, Administracja, Tryb administratora) są dla fryzjerki ukryte.

Jak czytać zrzuty: czerwone ramki i strzałki z numerami pokazują, gdzie jest funkcja albo co wpisać. Pod każdym zrzutem znajdziesz objaśnienie numerów. Na zrzutach formularza **Rozlicz wizytę** program sam numeruje sekcje (zielone kółka 1–6), dlatego oznaczenia są tam literami A, B, C. Wszystkie dane są przykładowe: salon „Salon Ilona”, zalogowana fryzjerka Anna Kowalska (PIN 222222), dzień 19.12.2026, godzina 14:20. Zrzuty wykonano w oknie przeglądarki 1440×900 punktów. Przy innym rozmiarze okna układ może się nieco różnić.

**Najważniejsze na wspólnym komputerze:** po skończonej pracy zawsze kliknij **Blokuj** (w menu po lewej) albo **Wyloguj**. Program wylogowuje sam dopiero po okresie bezczynności, a bez tego następna osoba pracowałaby na Twoim profilu.

## Co nowego w 4.1.5

- **Ostatnia wizyta klientki:** w nowej rezerwacji, po wpisaniu telefonu znanej klientki, widać jej ostatnią wizytę i zdjęcia (rozdział „Nowa rezerwacja”, Rys. 15).
- **Wizyta poza godzinami salonu:** żółte ostrzeżenie, gdy wizyta zaczyna się przed otwarciem, kończy po zamknięciu albo wypada w dzień wolny. Widać je w formularzu, w szczegółach rezerwacji, przy przenoszeniu i edycji. Zapis nadal jest możliwy (rozdział „Nowa rezerwacja”, Rys. 16).
- **Materiał ponad stan:** przy rozliczeniu program ostrzega, gdy wpiszesz więcej materiału lub sprzedaży, niż jest w magazynie (rozdział „Rozlicz wizytę”, Rys. 25).
- **Rozliczanie rezerwacji:** rozliczysz tylko zaplanowaną rezerwację na swoim profilu. Wizytę w zastępstwie najpierw przenieś na siebie (rozdział „Szczegóły rezerwacji”, „Wizyta innej fryzjerki”).
- **Zdjęcia:** program przyjmuje pliki JPG, PNG i WEBP (rozdział „Rozlicz wizytę”, krok 5).
- **Logowanie:** po zmianie PIN-u trzeba zalogować się nowym PIN-em na każdym urządzeniu. Profil blokuje się także po 30 błędnych PIN-ach z różnych urządzeń (rozdział „Logowanie”).

## Spis funkcji

1. Logowanie i wylogowanie
2. Menu boczne
3. Kalendarz: dzień całego salonu, inny dzień, miesiąc
4. Szczegóły rezerwacji: edycja, przeniesienie, usunięcie, nieobecność, SMS
5. Nowa rezerwacja i kolizje
6. Rozliczenie wizyty: usługi, materiały, sprzedaż, zdjęcia, płatność
7. Wizyta bez rezerwacji
8. Poprawianie rozliczenia (zakres fryzjerki)
9. Klienci: lista, karta, dane, zgody, nowa klientka
10. Szukanie wizyt
11. Magazyn (podgląd)
12. Więcej i Pomoc
13. Czego fryzjerka nie widzi
14. Koniec zmiany

## Logowanie

**Cel:** wejście do programu na własnym profilu.

**Gdzie:** przeglądarka na komputerze recepcji, adres programu (na komputerze salonu zwykle `https://localhost:8501`, zakładka lub skrót na pulpicie).

1. Sprawdź, czy na ekranie widać **Kto się loguje?**. Jeśli zamiast tego widać kalendarz z cudzym imieniem w lewym dolnym rogu, ktoś się nie wylogował. Kliknij **Wyloguj** na jego profilu (bez zmieniania czegokolwiek) i dopiero potem zaloguj się sama.
2. Kliknij swój kafelek, np. **Anna Kowalska**.
3. Wpisz własny sześciocyfrowy PIN (w przykładzie 222222) i kliknij **Zaloguj** albo naciśnij Enter.
4. Sprawdź swoje imię i rolę **Fryzjerka** w lewym dolnym rogu.

![Logowanie fryzjerki na komputerze w recepcji](zrzuty/r-logowanie.png)

**Rys. 1. Logowanie fryzjerki na komputerze w recepcji**

Objaśnienie numerów na zrzucie:

- **1** – kliknij swój profil („Anna Kowalska”)
- **2** – wpisz swój 6-cyfrowy PIN (kropki zamiast cyfr)
- **3** – „Zaloguj” (albo Enter)

<!-- koniec objaśnień -->

**Po ponownym uruchomieniu programu** (aktualizacja, restart komputera recepcji) wszystkie profile są wylogowane. Wybierz wtedy swój kafelek i wpisz PIN jeszcze raz. To normalne i nie oznacza utraty danych.

**Uwagi:** po pięciu błędnych próbach na jednym urządzeniu profil blokuje się na nim na 15 minut. Po 30 błędnych PIN-ach w ciągu 15 minut, liczonych razem ze wszystkich urządzeń, profil jest zablokowany wszędzie, także dla poprawnego PIN-u. Poczekaj 15 minut albo poproś właścicielkę o odblokowanie. Gdy właścicielka zmieni Ci PIN, program wyloguje Cię na innych urządzeniach – zaloguj się tam nowym PIN-em. Link **Nie pamiętam hasła administratora** i sekcja **Podłącz telefon** są dla właścicielki. Nie loguj się na cudzym profilu i nie podawaj nikomu PIN-u. Przy wpisywaniu PIN-u zasłoń klawiaturę.

## Wylogowanie

**Cel:** zamknięcie swojego profilu na wspólnym komputerze.

**Gdzie:** przycisk **Blokuj** nad Twoim profilem w menu po lewej, lewy dolny róg menu (**Fryzjerka · Wyloguj**) albo **Więcej → Wyloguj**.

1. Zapisz otwarty formularz (rezerwację, rozliczenie, dane klientki). Wylogowanie nie zapisuje niedokończonych zmian.
2. Kliknij **Blokuj** albo **Wyloguj** (oba przyciski wylogowują profil).
3. Sprawdź, czy znów widać ekran **Kto się loguje?**.

![Po wylogowaniu](zrzuty/r-wylogowano.png)

**Rys. 2. Po wylogowaniu**

Objaśnienie numerów na zrzucie:

- **1** – po wylogowaniu znów widać wybór profilu – nikt nie jest zalogowany

<!-- koniec objaśnień -->

**Uwagi:** program sam wylogowuje po okresie bezczynności (domyślnie 15 minut, czas ustawia właścicielka) i pokazuje komunikat „Wylogowano po okresie bezczynności.”. Bezczynność liczy się od ostatniego kliknięcia lub wpisania czegoś w programie. Samo otwarte okno nie przedłuża pracy. Nie polegaj na tym: przez te minuty każdy przy recepcji pracuje na Twoim profilu, a gdy właścicielka wyłączy automatyczne wylogowanie, profil pozostaje zalogowany do zamknięcia przeglądarki albo do ponownego uruchomienia programu. Samo zamknięcie karty przeglądarki nie wylogowuje.

## Menu boczne

**Cel:** przejście do głównych części programu.

**Gdzie:** lewa kolumna ekranu.

![Menu boczne fryzjerki](zrzuty/r-menu.png)

**Rys. 3. Menu boczne fryzjerki**

Objaśnienie numerów na zrzucie:

- **1** – Kalendarz – plan dnia całego salonu
- **2** – Rozlicz wizytę – Twoje wizyty do rozliczenia
- **3** – Klienci – lista, karta, zgody, nowa klientka
- **4** – Szukaj wizyt
- **5** – Magazyn – podgląd stanów
- **6** – Więcej – wygląd, Pomoc, O programie, Wyloguj
- **7** – kto jest zalogowany i rola „Fryzjerka”
- **8** – „Wyloguj” – zawsze, gdy odchodzisz od komputera
- **9** – „Blokuj” – wylogowanie i blokada dostępu jednym kliknięciem

<!-- koniec objaśnień -->

Fryzjerka widzi w menu: **Kalendarz**, **Rozlicz wizytę**, **Klienci**, **Szukaj wizyt**, **Magazyn** i **Więcej**. Na dole jest przycisk **Blokuj** (szybkie wylogowanie), a pod nim Twój profil i **Wyloguj**. Aktualnie otwarta część jest podświetlona.

## Kalendarz

**Cel:** plan dnia całego salonu, wolne miejsca i kolizje.

**Gdzie:** menu **Kalendarz**.

Na komputerze kalendarz zawsze pokazuje cały salon: każda fryzjerka ma swoją kolumnę z godzinami pracy z grafiku w nagłówku. Nie ma tu przełącznika „Mój dzień / Cały salon” znanego z telefonu. Twoja kolumna ma Twoje imię w nagłówku. Paskowane pola to godziny poza grafikiem. Czerwona linia to bieżąca godzina.

![Kalendarz dnia – widok całego salonu](zrzuty/r-kalendarz.png)

**Rys. 4. Kalendarz dnia – widok całego salonu**

Objaśnienie numerów na zrzucie:

- **1** – menu boczne – funkcje dostępne dla fryzjerki
- **2** – poprzedni / następny dzień
- **3** – szukaj: telefon, imię lub nazwisko
- **4** – „Nowa rezerwacja”
- **5** – Twoja kolumna – nagłówek z godzinami pracy z grafiku
- **6** – wizyta – kliknij, aby zobaczyć szczegóły po prawej
- **7** – czerwona linia – aktualna godzina
- **8** – kalendarz miesiąca – kropki: dni z Twoimi wizytami
- **9** – podsumowanie dnia: liczba wizyt i rozliczonych

<!-- koniec objaśnień -->

W wąskich kolumnach program skraca dłuższe nazwiska i usługi wielokropkiem („Koloryzacja + Strzyżenie dam…”), a gdy wizyty jednej fryzjerki nakładają się w czasie, dzieli jej kolumnę na węższe karty – pełne dane zobaczysz po kliknięciu karty w panelu szczegółów po prawej.

- **Inny dzień:** strzałki obok daty albo kliknięcie dnia w miesięcznym kalendarzu po prawej. Przycisk **Dziś** pojawia się, gdy otwarty jest inny dzień, i wraca do dzisiejszej daty.
- **Miesiąc:** strzałki nad kalendarzem miesięcznym zmieniają miesiąc. Kropka pod dniem oznacza, że masz tego dnia wizyty.
- **Podsumowanie dnia** (pod kalendarzem miesięcznym): liczba wizyt, rozliczonych i nieobecności. Utargu fryzjerka nie widzi.

![Kalendarz – inny dzień i kalendarz miesiąca](zrzuty/r-kalendarz-inny-dzien.png)

**Rys. 5. Kalendarz – inny dzień i kalendarz miesiąca**

Objaśnienie numerów na zrzucie:

- **1** – wybrany dzień
- **2** – „Dziś” – powrót do bieżącego dnia
- **3** – poprzedni / następny miesiąc
- **4** – otwarty dzień (zielony); dzisiejszy dzień ma obwódkę; kliknij inny dzień, aby go otworzyć

<!-- koniec objaśnień -->

**Uwagi:** kliknięcie wizyty otwiera jej szczegóły w panelu po prawej. Kliknięcie pustego miejsca w kolumnie fryzjerki otwiera nową rezerwację z tą godziną i tą fryzjerką.

## Szczegóły rezerwacji

**Cel:** sprawdzenie wizyty i zmiana planu.

**Gdzie:** kliknij wizytę w kalendarzu. Szczegóły otwierają się w panelu po prawej, kalendarz zostaje widoczny.

![Szczegóły wizyty w panelu po prawej](zrzuty/r-szczegoly.png)

**Rys. 6. Szczegóły wizyty w panelu po prawej**

Objaśnienie numerów na zrzucie:

- **1** – wybrana wizyta (Twoja)
- **2** – „Rozlicz wizytę” – po wykonaniu usługi
- **3** – „Edytuj” – usługi, czas, dane, notatka
- **4** – „Przenieś” – inny dzień, godzina lub fryzjerka
- **5** – „SMS” – przypomnienie (opis w tekście)
- **6** – „Zadzwoń” – numer do połączenia
- **7** – „Nie przyszła” – nieobecność
- **8** – „Usuń rezerwację”

<!-- koniec objaśnień -->

| Sytuacja | Działanie w szczegółach |
|---|---|
| Usługa wykonana | **Rozlicz wizytę** (tylko przy Twoich wizytach z dzisiaj lub wcześniejszych). |
| Zmienia się zakres lub czas | **Edytuj** → zmień usługi, czas lub notatkę → **Zapisz**. |
| Klientka wybiera inny termin | **Przenieś** → nowa data, godzina i fryzjerka → **Przenieś**. Nie dodawaj drugiej rezerwacji. |
| Klientka odwołała | **Usuń rezerwację → Klient odwołał wizytę → Usuń**. Odwołanie zostaje w historii. |
| Wpis powstał przez pomyłkę | **Usuń rezerwację → Pomyłka przy zapisie → Usuń**. Rezerwacja znika całkowicie. |
| Klientka nie przyszła | **Nie przyszła**. Jeśli jednak dotrze: **Cofnij: jednak przyszła**. |

Panel pokazuje też telefon klientki, zgodę na SMS, ostrzeżenie o kolizji i ostatnią wizytę („Poprzednio”). Gdy zaplanowana wizyta wypada poza godzinami salonu, w panelu widać żółte ostrzeżenie z zegarem, np. „Wizyta wykracza poza godziny salonu (09:00–18:00).” To samo ostrzeżenie pojawia się przy **Przenieś** i **Edytuj**, gdy nowy termin wychodzi poza godziny salonu. Po zapisie program przypomni o nim komunikatem „Uwaga: … Zapisano mimo to.”

Rozliczyć można tylko rezerwację, która ma status zaplanowanej. Gdy klientkę oznaczono jako nieobecną, a jednak przyszła, najpierw kliknij **Cofnij: jednak przyszła**. Odwołanej rezerwacji nie rozliczysz. Wtedy użyj **Wizyta bez rezerwacji**.

### Wizyta innej fryzjerki

Możesz otworzyć, edytować, przenieść, usunąć i oznaczyć jako nieobecną także wizytę innej osoby (np. gdy klientka dzwoni do recepcji). Przycisku **Rozlicz wizytę** wtedy nie ma. Wizytę rozlicza fryzjerka, na którą jest zapisana. Jeśli robisz usługę w zastępstwie, najpierw kliknij **Przenieś** (albo **Edytuj**), w polu **Fryzjerka** wybierz siebie i zapisz. Zmiana zapisze się w historii zmian. Potem rozlicz wizytę jak własną.

![Wizyta innej fryzjerki](zrzuty/r-szczegoly-cudza.png)

**Rys. 7. Wizyta innej fryzjerki**

Objaśnienie numerów na zrzucie:

- **1** – wizyta innej osoby (tu: Ilona Zawadzka)
- **2** – brak „Rozlicz wizytę” – rozlicza osoba wykonująca usługę; przenieść, edytować i usunąć możesz

<!-- koniec objaśnień -->

### Przeniesienie wizyty

1. W szczegółach kliknij **Przenieś**.
2. Ustaw nową datę i godzinę (lista godzin podpowiada wolne terminy). W razie potrzeby wybierz inną fryzjerkę.
3. Kliknij **Przenieś** i sprawdź wpis w kalendarzu nowego dnia.

![Przenoszenie wizyty](zrzuty/r-przenies.png)

**Rys. 8. Przenoszenie wizyty**

Objaśnienie numerów na zrzucie:

- **1** – nowa data (tu: 22.12.2026)
- **2** – nowa godzina – lista pokazuje wolne godziny
- **3** – fryzjerka (można przenieść do innej osoby)
- **4** – „Przenieś” zapisuje nowy termin

<!-- koniec objaśnień -->

### Usunięcie rezerwacji

1. W szczegółach kliknij **Usuń rezerwację**.
2. Wybierz powód: **Klient odwołał wizytę** (zostaje w historii klientki) albo **Pomyłka przy zapisie** (usuwa całkowicie).
3. Potwierdź przyciskiem **Usuń**.

![Usuwanie rezerwacji](zrzuty/r-usun.png)

**Rys. 9. Usuwanie rezerwacji**

Objaśnienie numerów na zrzucie:

- **1** – „Klient odwołał wizytę” – trafi do historii klientki
- **2** – „Pomyłka przy zapisie” – rezerwacja znika bez śladu w historii
- **3** – „Usuń” potwierdza

<!-- koniec objaśnień -->

### Nieobecność klientki

Kliknij **Nie przyszła**. Wizyta dostaje oznaczenie „Nie przyszła” i trafia do historii nieobecności klientki. Przycisk **Cofnij: jednak przyszła** odwraca oznaczenie.

![Nieobecność klientki](zrzuty/r-nie-przyszla.png)

**Rys. 10. Nieobecność klientki**

Objaśnienie numerów na zrzucie:

- **1** – wizyta w kalendarzu wyszarzona
- **2** – status „Nie przyszła”
- **3** – „Cofnij: jednak przyszła” – gdy oznaczono przez pomyłkę

<!-- koniec objaśnień -->

### Przypomnienie SMS

Przycisk **SMS** w szczegółach (numer 5 na zrzucie „Szczegóły wizyty”) przygotowuje wiadomość z datą i godziną w systemowej aplikacji SMS. Na komputerze aplikacja otwiera się tylko wtedy, gdy jest skonfigurowana (np. połączenie z telefonem). W przeciwnym razie nic się nie otworzy. Wygodniej jest wysłać przypomnienie z telefonu.

**Uwaga:** program zapisuje „SMS wysłany” z godziną już w chwili kliknięcia przycisku, nawet gdy komputer nie otworzył żadnej aplikacji. To oznaczenie nie potwierdza wysłania ani doręczenia. Sprawdź zgodę na SMS w karcie klientki przed wysłaniem.

## Nowa rezerwacja

**Cel:** zapisanie klientki na termin.

**Gdzie:** kliknięcie pustego miejsca w kolumnie fryzjerki, przycisk **+ Nowa rezerwacja** w nagłówku kalendarza albo **Umów wizytę** na karcie klientki.

![Nowa rezerwacja – kliknięcie w kalendarzu](zrzuty/r-nowa-klik.png)

**Rys. 11. Nowa rezerwacja – kliknięcie w kalendarzu**

Objaśnienie numerów na zrzucie:

- **1** – kliknij wolne miejsce w swojej kolumnie (tu 15:30) – godzina i fryzjerka wpiszą się same
- **2** – albo „Nowa rezerwacja” – wtedy godzinę i fryzjerkę wybierasz w formularzu

<!-- koniec objaśnień -->

1. Kliknij puste miejsce w swojej kolumnie o wybranej godzinie. Godzina i fryzjerka wpiszą się same. Przycisk **+ Nowa rezerwacja** otwiera ten sam formularz bez wpisanej godziny.
2. Wpisz początek nazwy usługi i wybierz ją z listy. Czas wizyty wylicza się z usług, ale możesz go zmienić.
3. Wpisz telefon. Gdy klientka jest już w bazie, pod polem pojawi się podpowiedź. Sprawdź imię i nazwisko i kliknij **Wybierz**.

![Nowa rezerwacja – podpowiedź klientki](zrzuty/r-nowa-podpowiedz.png)

**Rys. 12. Nowa rezerwacja – podpowiedź klientki**

Objaśnienie numerów na zrzucie:

- **1** – zacznij wpisywać numer telefonu
- **2** – podpowiedzi znanych klientek – kliknij, aby uzupełnić dane; nowa klientka: pisz dalej

<!-- koniec objaśnień -->

4. Dla nowej klientki wpisz imię i nazwisko (np. Liliana Sowa, 111 111 130) i krótką notatkę organizacyjną.
5. Kliknij **Zapisz** i sprawdź wpis w kalendarzu.

![Nowa rezerwacja na komputerze](zrzuty/r-nowa-rezerwacja.png)

**Rys. 13. Nowa rezerwacja na komputerze**

Objaśnienie numerów na zrzucie:

- **1** – data
- **2** – godzina – wpisana z kliknięcia (15:30)
- **3** – fryzjerka – Ty
- **4** – usługi – wpisz początek nazwy i wybierz z listy
- **5** – czas wyliczony z usług (można zmienić)
- **6** – telefon, np. 111 111 130
- **7** – imię, obok nazwisko (Liliana Sowa)
- **8** – notatka widoczna przy wizycie
- **9** – „Zapisz”

<!-- koniec objaśnień -->

**Kolizja:** gdy termin nakłada się na inną wizytę tej fryzjerki, nad przyciskami pojawia się żółte ostrzeżenie. Nie blokuje ono zapisu. Zmień godzinę albo zapisz świadomie, jeśli obie wizyty da się obsłużyć.

![Ostrzeżenie o kolizji](zrzuty/r-nowa-kolizja.png)

**Rys. 14. Ostrzeżenie o kolizji**

Objaśnienie numerów na zrzucie:

- **1** – godzina zajęta przez inną Twoją wizytę
- **2** – ostrzeżenie o kolizji – zmień godzinę albo zapisz świadomie

<!-- koniec objaśnień -->

### Ostatnia wizyta klientki

Gdy wpiszesz pełny numer telefonu (9 cyfr) znanej klientki albo klikniesz ją w podpowiedzi, pod polem telefonu pojawi się jej ostatnia wizyta: data, usługi, fryzjerka, zużyte materiały i uwagi z rozliczenia. Niżej widać zdjęcia przed i po z ostatniej wizyty, na której je zrobiono. Jeśli pochodzą z innej, wcześniejszej wizyty, nad nimi jest jej data (np. „Zdjęcia z wizyty 04.12.2026”). Zdjęcia są tylko z wizyt, przy których klientka zgodziła się na zdjęcia. Bez zgody program ich nie zapisuje.

![Nowa rezerwacja – ostatnia wizyta klientki](zrzuty/r-nowa-ostatnia-wizyta.png)

**Rys. 15. Nowa rezerwacja – ostatnia wizyta klientki**

Objaśnienie numerów na zrzucie:

- **1** – telefon znanej klientki – po wpisaniu 9 cyfr albo kliknięciu podpowiedzi
- **2** – ostatnia wizyta: data, usługi, fryzjerka, materiały i uwagi; niżej zdjęcia przed i po z ostatniej wizyty, na której je zrobiono (tu z 04.12.2026)

<!-- koniec objaśnień -->

### Wizyta poza godzinami salonu

Program porównuje wizytę z godzinami salonu w danym dniu. Godziny bierze z grafiku: otwarcie to najwcześniejszy początek pracy, a zamknięcie to najpóźniejszy koniec pracy osób, które tego dnia pracują. Gdy na ten dzień nie ma grafiku, program bierze godziny z ustawień salonu. Jeśli wizyta zaczyna się przed otwarciem albo kończy po zamknięciu, nad przyciskami pojawia się żółte ostrzeżenie z zegarem: „Wizyta wykracza poza godziny salonu (09:00–18:00). Możesz ją mimo to zapisać.” Gdy w grafiku wszyscy mają wolne, ostrzeżenie brzmi: „Wizyta wypada w dniu, gdy według grafiku wszyscy mają wolne. Możesz ją mimo to zapisać.” Ostrzeżenie nie blokuje zapisu. Po zapisaniu program przypomni o nim komunikatem.

![Ostrzeżenie: wizyta poza godzinami salonu](zrzuty/r-rezerwacja-poza-godzinami.png)

**Rys. 16. Ostrzeżenie: wizyta poza godzinami salonu**

Objaśnienie numerów na zrzucie:

- **1** – godzina 17:00 i odrost (75 min) – wizyta skończy się o 18:15, po zamknięciu salonu
- **2** – ostrzeżenie z godzinami salonu w tym dniu – zmień godzinę albo zapisz świadomie

<!-- koniec objaśnień -->

## Rozlicz wizytę

**Cel:** zapisanie utargu, zużytych materiałów, sprzedaży i płatności.

**Gdzie:** menu **Rozlicz wizytę** albo przycisk **Rozlicz wizytę** w szczegółach rezerwacji.

Lista pokazuje tylko Twoje wizyty: **Do rozliczenia dzisiaj** (kliknij wpis, aby rozliczyć) oraz **Moje rozliczone dzisiaj** z przyciskiem **Popraw**. Sumy dnia widzi właścicielka.

![Rozlicz wizytę – lista dnia fryzjerki](zrzuty/r-rozlicz-lista.png)

**Rys. 17. Rozlicz wizytę – lista dnia fryzjerki**

Objaśnienie numerów na zrzucie:

- **1** – „Wizyta bez rezerwacji” – klientka przyszła bez zapisu
- **2** – Twoje wizyty z dzisiaj do rozliczenia – kliknij, aby rozliczyć
- **3** – „Moje rozliczone dzisiaj” – „Popraw” przy każdej

<!-- koniec objaśnień -->

Na komputerze formularz rozliczenia ma dwie kolumny: po lewej klient, usługi i materiały, po prawej sprzedaż, zdjęcia i płatność. Na dole jest pasek z kwotą **Do zapłaty** i przyciskiem **Zapisz rozliczenie**.

![Formularz rozliczenia – cały widok](zrzuty/r-rozlicz-formularz.png)

**Rys. 18. Formularz rozliczenia – cały widok**

Objaśnienie oznaczeń (litery, bo program sam numeruje sekcje formularza):

- **A** – sekcja 1 Klient – dane z rezerwacji
- **B** – sekcja 2 Usługi
- **C** – sekcja 3 Zużyte materiały
- **D** – sekcja 4 Sprzedaż produktów
- **E** – sekcja 5 Zdjęcia
- **F** – sekcja 6 Płatność i uwagi
- **G** – pasek na dole: kwota „Do zapłaty” i „Zapisz rozliczenie”

<!-- koniec objaśnień -->

1. **Klient.** Dane przepisują się z rezerwacji. Gdy klientka nie podaje danych, włącz **Klient nie podaje danych**. Wizyta będzie w utargu, ale bez zdjęć i historii.
2. **Usługi.** Zostaw tylko wykonane pozycje. Sprawdź rodzaj (damska/męska) i końcową cenę brutto. Rodzaj wpływa na prowizję.

![Rozliczenie – klientka i usługi](zrzuty/r-rozlicz-klient-uslugi.png)

**Rys. 19. Rozliczenie – klientka i usługi**

Objaśnienie oznaczeń (litery, bo program sam numeruje sekcje formularza):

- **A** – telefon i dane klientki są przepisane z rezerwacji
- **B** – „Klient nie podaje danych” – wizyta anonimowa
- **C** – usługi z rezerwacji – sprawdź rodzaj i cenę; niżej możesz dodać usługę

<!-- koniec objaśnień -->

3. **Zużyte materiały.** Wpisz nazwę, wybierz produkt z listy i podaj faktyczne zużycie w jednostce z listy (g, ml, szt.). Gdy zużyto 30 g farby z tubki 60 g, wpisz 30. Obok nazwy widać bieżący stan magazynu. Gdy wpiszesz więcej, niż jest na stanie, nad dolnym paskiem pojawi się ostrzeżenie (opis i zrzut przy kroku 7).

![Rozliczenie – zużyte materiały](zrzuty/r-rozlicz-materialy.png)

**Rys. 20. Rozliczenie – zużyte materiały**

Objaśnienie oznaczeń (litery, bo program sam numeruje sekcje formularza):

- **A** – wpisz nazwę materiału, np. „folia”, i kliknij go na liście
- **B** – lista materiałów z magazynu
- **C** – dodane materiały z bieżącym stanem; ilość: − / + albo wpisz liczbę (g, ml, szt.)

<!-- koniec objaśnień -->

4. **Sprzedaż produktów.** Dodaj to, co klientka kupuje na wynos, np. szampon za 49 zł. Nie dopisuj tego samego opakowania jako zużycia.
5. **Zdjęcia.** Zaznacz zgodę klientki na zdjęcia, a potem kliknij **Przed** / **Po** i wybierz plik zdjęcia z komputera. Bez zgody zdjęcia nie zostaną zapisane. Program przyjmuje pliki JPG, PNG i WEBP. Bardzo duże zdjęcie odrzuci z komunikatem „Zdjęcie ma zbyt dużą rozdzielczość – zmniejsz je i spróbuj ponownie.”

![Rozliczenie – sprzedaż i zdjęcia](zrzuty/r-rozlicz-sprzedaz-zdjecia.png)

**Rys. 21. Rozliczenie – sprzedaż i zdjęcia**

Objaśnienie oznaczeń (litery, bo program sam numeruje sekcje formularza):

- **A** – sprzedaż produktu – wpisz nazwę i wybierz z listy
- **B** – zaznacz, jeśli klientka zgodziła się na zdjęcia
- **C** – „Przed” / „Po” – wybierz plik zdjęcia z komputera

<!-- koniec objaśnień -->

6. **Płatność.** Wybierz **Gotówka**, **Karta**, **BLIK** albo **Dzielona**. Przy płatności dzielonej wpisz kwoty, aż **Pozostało do podziału** pokaże 0,00 zł. Dopisz uwagi do wizyty (np. numer koloru).

![Rozliczenie – płatność](zrzuty/r-rozlicz-platnosc.png)

**Rys. 22. Rozliczenie – płatność**

Objaśnienie oznaczeń (litery, bo program sam numeruje sekcje formularza):

- **A** – sposób płatności: Gotówka, Karta, BLIK lub Dzielona
- **B** – przy płatności dzielonej wpisz kwoty, np. 100 zł gotówką
- **C** – i 89 zł kartą – „Pozostało do podziału” musi wynosić 0
- **D** – uwagi do wizyty (np. numer koloru)

<!-- koniec objaśnień -->

7. **Zapis.** Kliknij **Zapisz rozliczenie** na dolnym pasku, sprawdź podsumowanie w oknie potwierdzenia i kliknij **Zapisz**. **Wróć** pozwala jeszcze coś poprawić.

![Potwierdzenie rozliczenia](zrzuty/r-rozlicz-potwierdzenie.png)

**Rys. 23. Potwierdzenie rozliczenia**

Objaśnienie numerów na zrzucie:

- **1** – sprawdź podsumowanie i kliknij „Zapisz”
- **2** – „Wróć” – powrót do poprawek

<!-- koniec objaśnień -->

![Po zapisaniu rozliczenia](zrzuty/r-rozlicz-zapisane.png)

**Rys. 24. Po zapisaniu rozliczenia**

Objaśnienie numerów na zrzucie:

- **1** – potwierdzenie zapisu
- **2** – wizyta w kalendarzu ma teraz znaczek ✓ (rozliczona)

<!-- koniec objaśnień -->

**Więcej, niż jest na stanie:** gdy wpiszesz więcej materiału albo sprzedaży, niż jest w magazynie, nad dolnym paskiem i w oknie potwierdzenia pojawi się ostrzeżenie z nazwą produktu, stanem i wpisaną ilością, np. „Farba kremowa 6.0 60 g: na stanie 90 g, wpisano 120 g. Możesz zapisać, stan będzie ujemny.” Ten sam produkt w materiałach i w sprzedaży program liczy razem. Sprawdź ilość i jednostkę. Jeśli ilość jest dobra (np. dostawy nie wpisano jeszcze do magazynu), zapisz i powiedz o tym właścicielce. Po zapisie ostrzeżenie pojawi się jeszcze raz jako komunikat.

![Zużycie większe niż stan magazynu](zrzuty/r-rozlicz-ponad-stan.png)

**Rys. 25. Zużycie większe niż stan magazynu**

Objaśnienie numerów na zrzucie:

- **1** – ostrzeżenie: wpisano więcej, niż jest na stanie – stan będzie ujemny
- **2** – „Wróć” – popraw ilość
- **3** – „Zapisz” – zapis mimo to (np. gdy dostawy nie wpisano jeszcze do magazynu)

<!-- koniec objaśnień -->

Wizyty Katarzyny Wójcik (11:30–12:15) i Barbary Krawczyk (od 12:00) nakładają się w czasie, dlatego program pokazuje je w kolumnie Anny obok siebie, w węższych kartach.

**Przykład:** odrost 140 zł i szampon 49 zł dają 189 zł. Klientka płaci 100 zł gotówką i 89 zł kartą. Farbę i oksydant wpisz w materiałach, a szampon w sprzedaży.

### Wizyta bez rezerwacji

**Gdzie:** **Rozlicz wizytę → + Wizyta bez rezerwacji**. Formularz jest taki sam, ale telefon, imię, nazwisko i godzinę wpisujesz sama. Wcześniej sprawdź w kalendarzu, czy wizyta nie jest zapisana pod inną godziną lub u innej osoby.

![Wizyta bez rezerwacji](zrzuty/r-rozlicz-bez-rezerwacji.png)

**Rys. 26. Wizyta bez rezerwacji**

Objaśnienie oznaczeń (litery, bo program sam numeruje sekcje formularza):

- **A** – telefon klientki (nowa klientka zostanie zapisana w bazie)
- **B** – imię i nazwisko
- **C** – albo „Klient nie podaje danych”

<!-- koniec objaśnień -->

## Poprawianie rozliczenia

**Cel:** naprawa złej płatności, ceny lub ilości w rozliczonej wizycie.

**Gdzie:** **Rozlicz wizytę → Moje rozliczone dzisiaj → Popraw** albo kliknięcie rozliczonej wizyty w kalendarzu → **Pokaż rozliczenie** → **Popraw rozliczenie**.

**Zakres fryzjerki:** poprawiasz tylko swoje wizyty i tylko z dzisiaj, i tylko gdy miesiąc nie jest zamknięty. Starsze wizyty i wizyty innych osób poprawia właścicielka.

![Poprawianie rozliczenia – gdzie](zrzuty/r-popraw-link.png)

**Rys. 27. Poprawianie rozliczenia – gdzie**

Objaśnienie numerów na zrzucie:

- **1** – „Popraw” przy rozliczonej dziś wizycie
- **2** – kliknij nazwisko, aby zobaczyć rozliczenie

<!-- koniec objaśnień -->

![Rozliczona wizyta](zrzuty/r-wizyta.png)

**Rys. 28. Rozliczona wizyta**

Objaśnienie numerów na zrzucie:

- **1** – „Popraw rozliczenie” (tylko Twoje wizyty z dzisiaj)

<!-- koniec objaśnień -->

1. Zmień błędne pole (płatność, cenę, ilość materiału lub sprzedaży). Przy poprawce program dolicza do stanu materiał wpisany wcześniej w tej wizycie, więc ostrzeżenie o stanie pojawi się tylko wtedy, gdy nowa ilość naprawdę przekracza magazyn.
2. Wpisz **Powód poprawki**. Zapisze się w historii zmian.
3. Kliknij **Zapisz zmiany** na dolnym pasku i sprawdź wynik.

![Poprawka rozliczenia – powód](zrzuty/r-wizyta-poprawka.png)

**Rys. 29. Poprawka rozliczenia – powód**

Objaśnienie numerów na zrzucie:

- **1** – wpisz powód poprawki (obowiązkowo)
- **2** – „Zapisz zmiany”
- **3** – „Usuń całą wizytę” – z powodem; materiały wracają do magazynu, rezerwacja znów czeka na rozliczenie

<!-- koniec objaśnień -->

**Usuń całą wizytę** (w tym samym formularzu) usuwa rozliczenie. Wymaga podania powodu. Zużyte materiały wracają do magazynu, a rezerwacja znów czeka na rozliczenie. Używaj tylko, gdy wizyta została rozliczona przez pomyłkę.

Przy wizycie z wcześniejszego dnia zamiast przycisku **Popraw rozliczenie** widać komunikat „Możesz poprawiać tylko wizyty z dzisiaj. Starsze poprawia właścicielka.”. Przy cudzej wizycie: „Możesz poprawiać tylko swoje wizyty.”. Zgłoś wtedy właścicielce datę, godzinę, klientkę i potrzebną zmianę. Nie twórz drugiej wizyty w celu wyrównania kwoty.

![Wizyta z wcześniejszego dnia – bez poprawki](zrzuty/r-wizyta-starsza.png)

**Rys. 30. Wizyta z wcześniejszego dnia – bez poprawki**

Objaśnienie numerów na zrzucie:

- **1** – zamiast „Popraw rozliczenie” – informacja: starsze wizyty poprawia właścicielka

<!-- koniec objaśnień -->

## Klienci

**Cel:** wyszukanie klientki, karta z historią i zgodami, nowa klientka.

**Gdzie:** menu **Klienci**.

Wpisz w pole wyszukiwania fragment telefonu, imienia lub nazwiska. Lista zawęża się w trakcie pisania. Kliknij wiersz, aby otworzyć kartę. Jeśli właścicielka włączyła maskowanie, numery na listach są częściowo ukryte.

![Lista klientów](zrzuty/r-klienci-lista.png)

**Rys. 31. Lista klientów**

Objaśnienie numerów na zrzucie:

- **1** – szukaj: telefon, imię lub nazwisko – lista zawęża się w trakcie pisania
- **2** – „Nowy klient”
- **3** – klientka – kliknij, aby otworzyć kartę

<!-- koniec objaśnień -->

### Karta klientki

Na karcie są: telefon, notatka, **Zadzwoń**, **Umów wizytę**, zgody, informacje o zdrowiu (tylko po zgodzie), zaplanowane wizyty i historia wizyt z usługami, materiałami i zdjęciami.

![Karta klientki](zrzuty/r-klient-karta.png)

**Rys. 32. Karta klientki**

Objaśnienie numerów na zrzucie:

- **1** – ołówek – zmiana imienia, nazwiska, telefonu, notatki
- **2** – „Zadzwoń”
- **3** – „Umów wizytę” – nowa rezerwacja z danymi klientki
- **4** – „Zgody (RODO)” – SMS, zdjęcia, dane o zdrowiu
- **5** – historia wizyt z usługami, materiałami i zdjęciami
- **6** – „Informacje o zdrowiu” – widoczne tylko po zgodzie klientki
- **7** – zaplanowane wizyty – kliknij, aby otworzyć w kalendarzu

<!-- koniec objaśnień -->

### Zmiana danych klientki

Kliknij ołówek w prawym górnym rogu karty. Popraw imię, nazwisko, telefon lub notatkę i kliknij **Zapisz**. Zmiana obejmie też wcześniejsze wizyty i rezerwacje tej klientki. Nie zastępuj danych jednej osoby danymi innej.

![Zmiana danych klientki](zrzuty/r-klient-edycja.png)

**Rys. 33. Zmiana danych klientki**

Objaśnienie numerów na zrzucie:

- **1** – popraw błędne dane, np. telefon
- **2** – „Zapisz” – zmiana obejmie też wcześniejsze wizyty

<!-- koniec objaśnień -->

### Zgody (RODO)

Kliknij zgodę, wybierz, jak klientka wyraziła decyzję (np. **Ustnie w salonie**), i kliknij **Zgoda** albo **Brak zgody**. Każda zmiana zapisuje się z datą, osobą i treścią zgody. **Formularz zgód do podpisu (PDF)** otwiera dokument do wydruku. Informacje o zdrowiu wpisuj tylko w sekcji **Informacje o zdrowiu** i tylko po wyraźnej zgodzie.

![Zgody klientki](zrzuty/r-klient-zgody.png)

**Rys. 34. Zgody klientki**

Objaśnienie numerów na zrzucie:

- **1** – „Jak klient wyraził decyzję” (ustnie, podpis…)
- **2** – „Zgoda” / „Brak zgody”
- **3** – formularz zgód do podpisu (PDF) – do wydruku

<!-- koniec objaśnień -->

### Nowa klientka

1. W **Klienci** kliknij **+ Nowy klient** (klientkę można też dodać podczas nowej rezerwacji).
2. Wpisz telefon, imię, nazwisko i ewentualną notatkę.
3. Zaznacz tylko zgody, które klientka wyraziła, i wybierz sposób ich wyrażenia.
4. Kliknij **Zapisz klienta**.

![Nowa klientka](zrzuty/r-klient-nowy.png)

**Rys. 35. Nowa klientka**

Objaśnienie numerów na zrzucie:

- **1** – telefon (wymagany do SMS)
- **2** – imię
- **3** – nazwisko
- **4** – notatka (bez informacji o zdrowiu)
- **5** – zgody wyrażone przez klientkę
- **6** – jak klientka wyraziła zgody (np. ustnie w salonie)
- **7** – „Zapisz klienta”

<!-- koniec objaśnień -->

## Szukanie wizyt

**Gdzie:** pole **Szukaj** w nagłówku kalendarza albo menu **Szukaj wizyt**.

W kalendarzu wyniki pojawiają się od razu pod polem wyszukiwania.

![Szukanie z kalendarza](zrzuty/r-szukaj-kalendarz.png)

**Rys. 36. Szukanie z kalendarza**

Objaśnienie numerów na zrzucie:

- **1** – wpisz fragment nazwiska lub numeru
- **2** – wyniki – kliknij, aby przejść do wizyty lub umówić kolejną

<!-- koniec objaśnień -->

W **Szukaj wizyt** wpisz telefon, imię lub nazwisko i wybierz filtr **Zaplanowane**, **Wszystkie** albo **Nieobecności**. **Karta klienta** otwiera kartę, a **+ Umów** zapisuje klientkę na kolejną wizytę.

![Szukaj wizyt](zrzuty/r-szukaj.png)

**Rys. 37. Szukaj wizyt**

Objaśnienie numerów na zrzucie:

- **1** – szukana fraza: telefon, imię lub nazwisko
- **2** – filtry: Zaplanowane, Wszystkie, Nieobecności
- **3** – znaleziona klientka – „Karta klienta” otwiera jej kartę
- **4** – „+ Umów” – kolejna wizyta tej klientki

<!-- koniec objaśnień -->

## Magazyn (podgląd)

**Gdzie:** menu **Magazyn** (także **Więcej → Magazyn**).

Fryzjerka widzi tylko stany: nazwę, ilość w opakowaniu, minimum i bieżący stan. Czerwony stan oznacza, że produktu jest mniej niż minimum. Zgłoś to właścicielce. Dostawy, faktury, inwentaryzację, wartość magazynu i ceny zakupu obsługuje właścicielka.

![Magazyn – podgląd stanów dla fryzjerki](zrzuty/r-magazyn.png)

**Rys. 38. Magazyn – podgląd stanów dla fryzjerki**

Objaśnienie numerów na zrzucie:

- **1** – szukaj produktu
- **2** – stan poniżej minimum – na czerwono

<!-- koniec objaśnień -->

Kliknięcie produktu pokazuje jego kartę: stan, opakowanie, minimum (i cenę sprzedaży, jeśli produkt jest na sprzedaż), bez możliwości edycji.

![Karta produktu w widoku fryzjerki](zrzuty/r-magazyn-produkt.png)

**Rys. 39. Karta produktu w widoku fryzjerki**

Objaśnienie numerów na zrzucie:

- **1** – stan, opakowanie i minimum – bez edycji, dostaw i cen zakupu

<!-- koniec objaśnień -->

## Więcej i Pomoc

**Gdzie:** menu **Więcej**.

Tu znajdziesz: swój profil z przyciskiem **Wyloguj**, **Wygląd** (Jasny / Ciemny / Auto), **Magazyn**, **Pomoc i instrukcje** oraz **O programie** (wersja 4.1.5).

![Więcej – widok fryzjerki](zrzuty/r-wiecej.png)

**Rys. 40. Więcej – widok fryzjerki**

Objaśnienie numerów na zrzucie:

- **1** – „Wyloguj”
- **2** – wygląd: Jasny / Ciemny / Auto
- **3** – Magazyn – podgląd stanów
- **4** – Pomoc i instrukcje
- **5** – O programie – wersja

<!-- koniec objaśnień -->

**Pomoc i instrukcje** zawiera krótkie zasady rozliczania i pracy z programem.

![Pomoc w programie](zrzuty/r-pomoc.png)

**Rys. 41. Pomoc w programie**


## Czego fryzjerka nie widzi

Finanse, utarg i sumy dnia, Grafik, Kadra i cennik, Administracja, Tryb administratora, eksport danych klientki (RODO), anonimizacja i historia zgód są dostępne tylko dla właścicielki. Po wpisaniu adresu takiej strony program wraca do kalendarza i pokazuje komunikat „Ta część programu jest dostępna tylko dla właścicielki.”.

![Próba otwarcia funkcji właścicielki](zrzuty/r-tylko-wlascicielka.png)

**Rys. 42. Próba otwarcia funkcji właścicielki**

Objaśnienie numerów na zrzucie:

- **1** – komunikat: część programu tylko dla właścicielki

<!-- koniec objaśnień -->

## Koniec zmiany

1. Otwórz **Rozlicz wizytę** i przejrzyj **Do rozliczenia dzisiaj**. Wyjaśnij każdą pozycję: rozliczenie, odwołanie, przeniesienie lub nieobecność.
2. Zgłoś właścicielce pomyłki, braki w magazynie i niepotwierdzone płatności.
3. Kliknij **Blokuj** albo **Wyloguj** i sprawdź, czy widać ekran **Kto się loguje?**. Nie zostawiaj zalogowanego komputera w recepcji.
