# Portal Krótko (krotko.co)

Statyczny portal kanałów Fakty Krótko, Historia Krótko i Nauka Krótko. Każdy film i każda rolka mają własny adres. Strona powstaje w całości jako HTML. Ma odtwarzacz, opis oraz zależnie od materiału rozdziały, źródła, zapis filmu i artykuł. Odnośniki do pozostałych publikacji działają także bez JavaScriptu.

## Jak to się aktualizuje

- **GitHub Actions** (`.github/workflows/strona.yml`) co 30 minut czyta kanały RSS YouTube trzech kanałów (`narzedzia/rss.py`), dopisuje nowe filmy do `dane/filmy/`, buduje stronę (`narzedzia/zbuduj.py`) i publikuje ją na GitHub Pages. Działa bez komputera.
- **Komputer Bartosza** (Harmonogram zadań Windows, zadanie „Krotko portal”, co 3 godziny) uruchamia `narzedzia/odswiez.ps1`: pełna lista filmów, opisy, długości i napisy z YouTube (`narzedzia/pelne.py`), artykuły `*-artykul.md` i napisy SRT z katalogów produkcji (ścieżki w `narzedzia/lokalne.json`, poza repo), potem `git push`.

## Artykuły

- `artykuly/<id>.md`: artykuł redakcyjny do filmu (pierwszeństwo przed tekstem automatycznym). Pierwsza linia `# tytuł`, sekcje `##`, na końcu `## Źródła`.
- Bez pliku md treść powstaje z opisu filmu (wstęp, treść, rozdziały, źródła) i z napisów (`dane/napisy/<id>.txt`). Nic nie jest dopisywane poza tym, co jest w filmie i w opisie.
- `redakcja/stories.py`: dziewięć artykułów z pierwszej wersji portalu.

## Bezpieczny podgląd i kontrola

Do samej budowy strony wystarczą Python 3.12 i Pillow, tak jak w GitHub Actions. Polecenia wykonaj z głównego katalogu repozytorium.

```sh
python -X utf8 narzedzia/zbuduj.py
python -X utf8 narzedzia/sprawdz.py
python -m http.server 8917 --bind 127.0.0.1 --directory _site
```

Otwórz [lokalną stronę](http://127.0.0.1:8917/). Adresy zaczynają się od ukośnika, więc otwieranie pojedynczego pliku z dysku nie odtworzy działania serwisu.

- Budowa odtwarza tylko katalog `_site/`. Nie dodawaj go do repozytorium. Miniatury pośrednie trafiają do `_site/mini/`. Pliki źródłowe w `static/yt/` pozostają bez zmian.
- Dla rolek z pionowym zdjęciem moduł `narzedzia/karty.py` składa na potrzeby udostępniania obraz JPEG 1200 × 630 z pełnym kadrem i tytułem. Trafia on do `_site/karty/` i służy wyłącznie w metadanych społecznościowych. Odtwarzacz, mapa wideo oraz `VideoObject` zachowują oryginalną miniaturę.
- Kontrola działa bez połączenia z internetem. Sprawdza lokalne odsyłacze, grafiki, mapy, przekierowania, RSS, adresy kanoniczne i dane filmów. Wynik w JSON zawiera listę problemów. Błąd oznacza niezerowy kod zakończenia.
- Pusta zmienna środowiskowa `BAZA` oznacza publikację dla `https://krotko.co`. Dla podglądu pod inną ścieżką ustaw ją identycznie podczas budowy i kontroli. Podgląd ma `noindex`, blokadę w `robots.txt` i nie tworzy `CNAME`.
- Pełną aktualizację danych uruchamia `python -X utf8 narzedzia/pelne.py`. Do testu samego układu korzystaj z informacji już zapisanych w repozytorium.

## Gdzie wprowadzać zmiany

- `narzedzia/wydanie.py` odczytuje opublikowane materiały, zachowuje ich adresy i rozdziela źródła. Zamienniki przeniesionych adresów są jawne w `PRZENIESIONE`. Sprostowania dotyczą pojedynczego filmu, mają datę i widoczną notę. Nie edytuj plików zasilanych przez RSS, aby poprawić wygląd strony.
- `narzedzia/katalog.py` układa stronę główną, kanały i katalogi oraz buduje spis wyszukiwarki z tekstu, tytułów, rozdziałów i transkrypcji. `narzedzia/czytelnia.py` buduje widok filmu, artykuły i stałe strony. Za elementy wspólne odpowiada `narzedzia/elementy.py`.
- `narzedzia/metadane.py` tworzy `VideoObject`, rozdziały `Clip` dla materiałów z wiarygodnymi czasami oraz `Article` dla tekstów redakcyjnych i materiałów z dłuższą treścią. Tworzy też `sitemap.xml`, `video-sitemap.xml`, `rss.xml` i `robots.txt`. Wyszukiwanie i prywatna lista zapisanych są wyłączone z mapy i indeksowania.
- `static/styl.css` i `static/krotko.js` nie wymagają kompilacji. Czcionki znajdują się w `static/font/` razem z licencjami i informacją o statycznych odmianach używanych w WebKit.

## Zachowanie interfejsu i prywatność

Przed wybraniem odtwarzania lub rozdziału ramka pokazuje lokalną miniaturę. Adres `?t=137` ustawia początek na 2:17, ale sam nie wywołuje połączenia z YouTube. Po wybraniu filmu uruchamia się odtwarzacz z `youtube-nocookie.com`. Przy problemie można wybrać „Od początku” albo otworzyć wskazany czas bezpośrednio w YouTube. Przy wyłączonym JavaScripcie łącza rozdziałów otwierają odpowiednie fragmenty w YouTube.

Klawisz `/` otwiera wyszukiwarkę. Strzałkami wybiera się podpowiedzi, a Escape zamyka okno. Filtry i numer strony można udostępnić w adresie. Plik `szukaj.json` pobiera się dopiero przy szukaniu albo otwarciu niepustej listy zakładek. Przycisk „Zapisz” przechowuje tylko ścieżki materiałów w pamięci lokalnej przeglądarki. Portal nie wymaga konta.

## Zapis filmu

W materiałach z dłuższym zapisem czytelnik może wyszukiwać słowa w akapitach. Pole działa lokalnie i rozpoznaje polskie litery również po wpisaniu ich bez znaków diakrytycznych. Bez skryptów pozostaje cały tekst. Przy odcinkach z czasami przycisk obok akapitu otwiera tę część filmu.

Do zapisów zsynchronizowanych można dodać obok pliku `dane/napisy/<id>.txt` plik `<id>.minuty.json`. Funkcja `minuty.podziel(srt, rozdzialy)` zwraca oczyszczony tekst i dane do JSON. Jako drugi argument przyjmuje listę par (sekunda, tytuł). Przed podziałem użyj `wydanie.bez_pauz` do ujednolicenia myślników w napisach. Gdy treść się zmieni albo czasy wyjdą poza długość filmu, strona pokaże sam tekst. Sprawdź wynik przez `python narzedzia/test_minuty.py`, następnie wykonaj zwykłą kontrolę całej strony.

W tekście „Ostatniego sygnału” znacznik `[[dwunasty-blysk]]` rysuje doświadczenie opisane w artykule. Osobno pokazujemy chwilę nadania według zegarka jabłka i wyjaśniamy, czy błysk może dotrzeć do stacji.
