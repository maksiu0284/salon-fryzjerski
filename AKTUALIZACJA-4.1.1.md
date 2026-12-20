# Salon Fryzjerski 4.1.1: ręczna weryfikacja faktur

Wydanie zastępuje automatyczne odrzucanie faktur z rozbieżną sumą brutto możliwością uzgodnienia przez właścicielkę. Faktura pozostaje na komputerze salonu; nie trzeba przekazywać jej na zewnątrz ani korzystać z osobnego programu diagnostycznego.

## Aktualizacja

Zatrzymaj starą aplikację i wykonaj kopię całego katalogu danych. Nie uruchamiaj dwóch wersji na tej samej bazie; zamknięcie przeglądarki nie zatrzymuje serwera.

W katalogu z pobranym plikiem wykonaj:

```bash
chmod +x SalonFryzjerski-4.1.1-x86_64.AppImage
SALON_DANE="$HOME/SalonFryzjerski" \
  ./SalonFryzjerski-4.1.1-x86_64.AppImage --aktualizuj --nie-ufaj
```

Przy innej lokalizacji danych zmień `SALON_DANE`. Jeśli wystąpi błąd FUSE, użyj:

```bash
SALON_DANE="$HOME/SalonFryzjerski" \
  ./SalonFryzjerski-4.1.1-x86_64.AppImage \
  --appimage-extract-and-run --aktualizuj --nie-ufaj
```

Program używa dotychczasowej bazy i wykonuje kopię przed zmianą wersji. Nie zmienia schematu względem 4.1.0, nie przelicza już przyjętych faktur i nie uruchamia ponownie ukończonego kreatora migracji.

Przy przejściu bezpośrednio z 4.0.1 nadal obowiązuje kreator. Procedurę pełnej kopii i awaryjnego powrotu opisuje również `AKTUALIZACJA-4.1.0.md`; użyj jednak aktualnego pliku 4.1.1.

## Weryfikacja faktury z rozbieżnością

Zaloguj się jako właścicielka, włącz tryb administratora i ponownie wczytaj XML w zakładce Faktura KSeF w Magazynie. Przy różnicy większej niż 2 grosze zobaczysz kwotę faktury, sumę wyliczoną z pozycji i różnicę, zamiast odrzucenia dokumentu.

Samo wczytanie nie zapisuje kosztu ani dostawy. XML jest przechowywany lokalnie do obsługi importu, a po przyjęciu niezmieniony oryginał pozostaje w bazie.

### Tylko koszt, bez magazynu

- **Tryb:** wybierz „Tylko koszt, bez przyjmowania czegokolwiek do magazynu”.
- **Pozycje:** naciśnij „Pomiń wszystkie pozycje w magazynie”.
- **Uzasadnienie:** opisz podstawę potwierdzenia pełnej kwoty dokumentu.
- **Potwierdzenie:** zaznacz ręczne uzgodnienie, sprawdź podgląd i wybierz „Potwierdzam i zapisuję”.

W tym trybie nie trzeba wyrównywać sumy pozycji, ponieważ nie służą wycenie zapasów. Program zapisuje pełny koszt dokumentu bez partii i ruchów magazynowych; jednoczesne wskazanie produktu do magazynu powoduje ostrzeżenie, nie ciche pominięcie decyzji.

### Koszt i wybrane produkty do magazynu

- **Tryb:** pozostaw „Uzgodnij wartości pozycji”.
- **Wartości:** sprawdź łączną wartość brutto każdej pozycji po rabacie, a nie cenę jednej sztuki.
- **Przypisanie:** wybierz produkt i przelicznik albo pomiń pozycję, np. usługę. Pominięta kwota nadal uczestniczy w uzgodnieniu sumy.
- **Kwota poza pozycjami:** wpisz tylko wyjaśnioną kwotę z dokumentu, np. dodatkowej usługi lub zaokrąglenia. Nie tworzy drugiego kosztu ani partii. Rabat na towary uwzględnij w ich wartościach, aby FIFO nie pozostało zawyżone.
- **Zgodność:** suma wszystkich uzgodnionych pozycji i kwoty poza pozycjami musi odpowiadać pełnej kwocie faktury.
- **Zapis:** podaj uzasadnienie, zaznacz ręczne uzgodnienie, sprawdź podgląd i dopiero potem potwierdź.

Cena FIFO wynika z uzgodnionej wartości brutto pozycji podzielonej przez przyjmowaną ilość magazynową. Program nie rozdziela rabatu automatycznie i nie dolicza wartości pozycji do kosztu faktury po raz drugi.

## Zabezpieczenia

- **Uprawnienia:** uzgodnienie wymaga konta właścicielki i trybu administratora.
- **Historia:** zawiera osobę, czas, powód, wartości przed i po oraz kwotę poza pozycjami.
- **Oryginał:** XML nie jest poprawiany; uzgodnienie jest osobną decyzją w historii.
- **Duplikaty:** dotychczasowa ochrona przed podwójnym kosztem i dostawą pozostaje aktywna.
- **Podgląd:** obliczenia kosztów, partii i historii są wycofywane; zapis następuje po końcowym potwierdzeniu.
- **Poprawianie:** przy błędzie oraz po użyciu „Wróć bez zapisu” wpisane kwoty, uzasadnienie i przypisania pozostają w formularzu.

Weryfikacja dotyczy zwykłych obsługiwanych faktur, nie dowolnej konwersji nieobsługiwanego XML lub walut obcych. Korekty zachowują odrębny proces powiązania z dokumentem pierwotnym.

## Źródła i zgodność

Źródła `salon-fryzjerski-4.1.1-zrodla.zip` zawierają kod aplikacji, testy i skrypty budowania. Na Linux x86_64 z Pythonem 3.12 można zainstalować biblioteki z `pakowanie/linux/requirements-linux-x86_64.lock`, a następnie uruchomić `python uruchom_salon.py --aktualizuj --nie-ufaj` w odpowiednim środowisku.

AppImage wymaga Linuxa x86_64 i glibc co najmniej 2.28. Testy wykonuje się na danych syntetycznych; poufnej faktury użytkownika nie pozyskano, więc jej konkretna przyczyna rozbieżności pozostaje niepotwierdzona.
