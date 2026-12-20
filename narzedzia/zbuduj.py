"""Buduje _site/ do publikacji w GitHub Pages. Wystarczą Python i Pillow."""
from __future__ import annotations

import shutil
from html import escape as esc

import czytelnia
import katalog
import karty
import metadane as meta
from elementy import BAZA, PODGLAD, STATIC, naglowek, rozmiar, stopka, u, warianty, zasob
from wspolne import ADRES, DZIALY, KORZEN
from wydanie import DATA_TEKSTOW, HISTORIE, OBRAZY, adresy_archiwalne, dane, kanal, skrot

OUT = KORZEN / '_site'


class Wydanie:
    def __init__(self, indeks):
        self.adresy = []
        self.indeks = indeks
        self.zapisane = set()

    def plik(self, path, html):
        if not path.startswith('/') or '..' in path or '\\' in path or path in self.zapisane:
            raise ValueError(f'Niepoprawna lub zajęta ścieżka {path!r}')
        self.zapisane.add(path)
        doc = OUT / path.lstrip('/')
        if path.endswith('/'):
            doc = doc / 'index.html'
        if not doc.resolve().is_relative_to(OUT.resolve()):
            raise ValueError('Strona poza katalogiem docelowym')
        doc.parent.mkdir(parents=True, exist_ok=True)
        doc.write_text(html, encoding='utf-8', newline='\n')

    def strona(self, sciezka, tytul, opis, tresc, aktywny='', obraz='', alt='', typ='website',
               jsonld=None, data='', indeksuj=True):
        if indeksuj:
            self.adresy.append(sciezka)
        kanon = esc(ADRES + sciezka)
        dok = f'<link rel="canonical" href="{kanon}">' if indeksuj else ''
        roboty = 'noindex,follow' if PODGLAD or not indeksuj else 'max-image-preview:large,max-video-preview:-1'
        obraz = obraz or '/media/krotko-og.png'
        if obraz.startswith('/karty/'):
            szer, wys = 1200, 630
            typ_grafiki = 'image/jpeg'
        else:
            szer, wys = rozmiar(obraz)
            typ_grafiki = 'image/png' if obraz.endswith('.png') else 'image/webp'
        udostepnij = esc(ADRES + obraz)
        alt = esc(alt or 'Krótko. Fakty, historia i nauka')
        tytul = esc(tytul)
        opis = esc(skrot(opis, 300))
        data_meta = f'<meta property="article:published_time" content="{esc(data)}">' if typ == 'article' and data else ''
        self.plik(sciezka, f'''<!doctype html>
<html lang="pl" data-base="{esc(BAZA)}" data-index="{esc(u(self.indeks))}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{tytul}</title>
<meta name="description" content="{opis}">
<meta name="robots" content="{roboty}">
<meta name="referrer" content="strict-origin-when-cross-origin">
<meta name="theme-color" content="#fcfbf8">
{dok}
<link rel="alternate" type="application/rss+xml" title="Krótko" href="{esc(u('/rss.xml'))}">
<link rel="icon" href="{zasob('media/favicon.svg')}" type="image/svg+xml">
<link rel="preload" href="{esc(u('/font/krotko-latin-800.woff2'))}" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{esc(u('/font/krotko-latin-ext-800.woff2'))}" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{zasob('styl.css')}">
<script defer src="{zasob('krotko.js')}"></script>
<script defer src="{zasob('analityka.js')}"></script>
<script defer src="https://merarobotics.com/mera-site.js"></script>
<meta property="og:locale" content="pl_PL"><meta property="og:site_name" content="Krótko">
<meta property="og:type" content="{typ}"><meta property="og:url" content="{kanon}">
<meta property="og:title" content="{tytul}"><meta property="og:description" content="{opis}">
<meta property="og:image" content="{udostepnij}"><meta property="og:image:alt" content="{alt}">
<meta property="og:image:type" content="{typ_grafiki}"><meta property="og:image:width" content="{szer}"><meta property="og:image:height" content="{wys}">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{tytul}">
<meta name="twitter:description" content="{opis}"><meta name="twitter:image" content="{udostepnij}">
<meta name="twitter:image:alt" content="{alt}">{data_meta}
{meta.skrypt(jsonld)}
</head>
<body>{naglowek(aktywny, typ in ('article', 'video.other'))}
<main id="tresc" tabindex="-1">{tresc}</main>
{stopka()}
</body></html>
''')

    def przekierowanie(self, sciezka, cel):
        self.plik(sciezka, f'''<!doctype html><html lang="pl"><head><meta charset="utf-8">
<title>Nowy adres filmu | Krótko</title><link rel="canonical" href="{esc(ADRES + cel)}">
<meta name="robots" content="noindex"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="refresh" content="0;url={esc(u(cel))}"></head>
<body><p><a href="{esc(u(cel))}">Ten film jest pod nowym adresem.</a></p></body></html>''')

    def spisy(self, filmy, wszystkie):
        opis = 'Oglądaj filmy i rolki z kanałów Fakty Krótko, Historia Krótko i Nauka Krótko. Czytaj artykuły, sprawdzaj źródła i przechodź do wybranych rozdziałów.'
        html, pozycje = katalog.glowna(filmy)
        self.strona('/', 'Krótko | Fakty, historia i nauka w filmach i artykułach', opis, html,
                    obraz='/media/hero.webp', alt=OBRAZY['hero']['alt'],
                    jsonld=meta.kolekcja('/', 'Krótko', opis, pozycje))
        naglowki = {
            'film': ('Filmy o nauce, historii i faktach', 'Wszystkie pełne odcinki Krótko. Znajdź film po tytule, rozdziale lub słowach z nagrania i zajrzyj do materiałów źródłowych.'),
            'rolka': ('Rolki z trzech kanałów Krótko', 'Krótkie odpowiedzi na pytania o fizykę, historię i sprawy publiczne. Wybierz kanał, znajdź temat i obejrzyj pionowe wideo.'),
            'tekst': ('Artykuły i źródła', 'Wyjaśnienia, przykłady i obliczenia z filmów Krótko. Przeczytaj tekst, sprawdź źródła i zobacz powiązane filmy.'),
        }
        for typ, (tytul, opis) in naglowki.items():
            path, nazwa = katalog.SCIEZKI[typ], katalog.NAZWY[typ]
            html, pozycje = katalog.katalog(path, nazwa, wszystkie, typ=typ)
            self.strona(path, tytul + ' | Krótko', opis, html, aktywny=path.strip('/'),
                        jsonld=meta.kolekcja(path, nazwa, opis, pozycje))
        for dz, v in DZIALY.items():
            path, nazwa = '/' + dz + '/', kanal(dz)
            html, pozycje = katalog.katalog(path, nazwa, wszystkie, dz=dz)
            obraz = {'nauka': 'hero', 'fakty': 'wage', 'historia': 'denom'}[dz]
            self.strona(path, nazwa + ' | Filmy, rolki i artykuły', v['opis'], html, aktywny=dz,
                        obraz=f'/media/{obraz}.webp', alt=OBRAZY[obraz]['alt'],
                        jsonld=meta.kolekcja(path, nazwa, v['opis'], pozycje, dz))
        for path, nazwa, opis in [
            ('/szukaj/', 'Szukaj w Krótko', 'Przeszukuj filmy, rolki, rozdziały i artykuły na wszystkich kanałach.'),
            ('/zapisane/', 'Zapisane', 'Twoje filmy, rolki i artykuły zachowane na później w tej przeglądarce.')]:
            html, _ = katalog.katalog(path, nazwa, wszystkie, zapisane=path == '/zapisane/')
            self.strona(path, nazwa + ' | Krótko', opis, html, indeksuj=False)

    def czytanie(self, filmy, po_id):
        for d in filmy:
            self.strona(d['url'], d['_nazwa'] + ' | ' + kanal(d['dzial']), d['_opis'],
                        czytelnia.film(d, filmy), aktywny=d['dzial'],
                        obraz=d.get('_karta') or d['_min_d'], alt=d['_nazwa'], typ='video.other', jsonld=meta.film(d))
        for a in HISTORIE:
            self.strona(a.url, a.title + ' | Artykuł | Krótko', a.deck, czytelnia.artykul(a, po_id),
                        aktywny=a.section, obraz=f'/media/{a.image}.webp', alt=OBRAZY[a.image]['alt'],
                        typ='article', jsonld=meta.tekst(a), data=DATA_TEKSTOW)
        self.strona('/o-nas/', 'O redakcji | Krótko', 'Zespół Krótko, nasze kanały, zasady sprawdzania informacji, kontakt w sprawie poprawek i autorzy ilustracji.', czytelnia.redakcja(filmy))
        self.strona('/prywatnosc/', 'Prywatność | Krótko', 'Jak działa odtwarzacz YouTube, statystyki odwiedzin za zgodą i zakładki w serwisie Krótko.', czytelnia.prywatnosc())
        self.strona('/404.html', 'Nie znaleźliśmy tej strony | Krótko', 'Wyszukaj film lub artykuł na krotko.co.', czytelnia.brak(), indeksuj=False)
        for stary, cel in adresy_archiwalne(filmy).items():
            self.przekierowanie(stary, cel)


def main():
    filmy = dane()
    po_id = {d['id']: d for d in filmy}
    wszystkie = katalog.uporzadkuj(filmy)
    if OUT.resolve() != KORZEN.resolve() / '_site' or OUT.is_symlink() or getattr(OUT, 'is_junction', lambda: False)():
        raise ValueError('Nieoczekiwany katalog docelowy _site')
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(STATIC, OUT)
    warianty(OUT, filmy)
    karty.zbuduj(OUT, filmy)
    wydanie = Wydanie(katalog.indeks_szukania(OUT, wszystkie))
    wydanie.spisy(filmy, wszystkie)
    wydanie.czytanie(filmy, po_id)
    meta.rss(OUT, filmy)
    meta.mapy(OUT, wydanie.adresy, filmy, PODGLAD)
    if not PODGLAD:
        (OUT / 'CNAME').write_text('krotko.co\n', encoding='utf-8')
    (OUT / '.nojekyll').write_text('', encoding='utf-8')
    print(f'Zbudowano {len(filmy)} filmów i rolek, {len(wydanie.adresy)} adresów w mapie. Podgląd={PODGLAD}')


if __name__ == '__main__':
    main()
