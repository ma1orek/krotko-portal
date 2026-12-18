# Portal Krótko (krotko.co)

Statyczny portal kanałów Fakty Krótko, Historia Krótko i Nauka Krótko. Każdy film i każda rolka z YouTube ma własną stronę z artykułem, odtwarzaczem (youtube-nocookie po kliknięciu), źródłami i danymi strukturalnymi (Article, VideoObject).

## Jak to się aktualizuje

- **GitHub Actions** (`.github/workflows/strona.yml`) co 30 minut czyta kanały RSS YouTube trzech kanałów (`narzedzia/rss.py`), dopisuje nowe filmy do `dane/filmy/`, buduje stronę (`narzedzia/zbuduj.py`) i publikuje ją na GitHub Pages. Działa bez komputera.
- **Komputer Bartosza** (Harmonogram zadań Windows, zadanie „Krotko portal”, co 3 godziny) uruchamia `narzedzia/odswiez.ps1`: pełna lista filmów, opisy, długości i napisy z YouTube (`narzedzia/pelne.py`), artykuły `*-artykul.md` i napisy SRT z katalogów produkcji (ścieżki w `narzedzia/lokalne.json`, poza repo), potem `git push`.

## Artykuły

- `artykuly/<id>.md`: artykuł redakcyjny do filmu (pierwszeństwo przed tekstem automatycznym). Pierwsza linia `# tytuł`, sekcje `##`, na końcu `## Źródła`.
- Bez pliku md artykuł powstaje z opisu filmu (wstęp, treść, rozdziały, źródła) i z napisów (`dane/napisy/<id>.txt`). Nic nie jest dopisywane poza tym, co jest w filmie i w opisie.
- `redakcja/stories.py`: dziewięć artykułów z pierwszej wersji portalu.

## Ręcznie

```
python -X utf8 narzedzia/pelne.py     # pełna aktualizacja danych
python -X utf8 narzedzia/zbuduj.py    # budowa do _site/
```
