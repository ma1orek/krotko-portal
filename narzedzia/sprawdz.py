"""Kontrola gotowego _site bez połączenia z siecią. Uruchom po zbuduj.py, z tą samą BAZA."""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from html.parser import HTMLParser
from urllib.parse import unquote, urljoin, urlsplit
from xml.etree import ElementTree as ET

from PIL import Image

from elementy import BAZA, PODGLAD
from wspolne import ADRES, DZIALY, KORZEN
from wydanie import HISTORIE, KODY, dane

OUT = KORZEN / '_site'


class Strona(HTMLParser):
    def __init__(self, tekst):
        super().__init__()
        self.tagi = defaultdict(list)
        self.ids = []
        self.href = []
        self.meta = {}
        self.tytul = ''
        self.graf = []
        self.tag = ''
        self.feed(tekst)
        self.close()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.tagi[tag].append(a)
        if 'id' in a:
            self.ids.append(a['id'])
        if tag == 'meta':
            self.meta[a.get('name') or a.get('property')] = a.get('content')
        for k in ('href', 'src', 'action', 'poster', 'data-index'):
            if k in a:
                self.href.append((tag, a[k]))
        if 'srcset' in a:
            self.href.extend((tag, s.split()[0]) for s in a['srcset'].split(',') if s.strip())
        if tag == 'title':
            self.tag = 'title'
        elif tag == 'script' and a.get('type') == 'application/ld+json':
            self.tag = 'json'

    def handle_data(self, tekst):
        if self.tag == 'title':
            self.tytul += tekst
        elif self.tag == 'json':
            self.graf.extend(json.loads(tekst)['@graph'])

    def handle_endtag(self, tag):
        if tag in ('title', 'script'):
            self.tag = ''

    def kanon(self):
        return [a['href'] for a in self.tagi['link'] if a.get('rel') == 'canonical']

    def schema(self, nazwa):
        return [v for v in self.graf if v.get('@type') == nazwa]


def kontrola():
    bledy = []
    ile = Counter()

    def test(ok, co, gdzie=''):
        ile['warunki'] += 1
        if not ok:
            bledy.append((co + ' ' + gdzie).strip())

    pliki = {('/' + p.relative_to(OUT).as_posix()).removesuffix('index.html'): p
             for p in OUT.rglob('*') if p.is_file()}
    filmy = {d['url']: d for d in dane()}
    po_id = {d['id']: d['url'] for d in filmy.values()}
    teksty = {a.url for a in HISTORIE}
    spis = json.loads((OUT / 'szukaj.json').read_text('utf8'))
    adresy = [p['url'] for p in spis]
    test(len(adresy) == len(set(adresy)) and set(adresy) == set(filmy) | teksty, 'Zawartość wyszukiwarki')
    for p in spis:
        test(p['dz'] in DZIALY and p['typ'] in ('film', 'rolka', 'tekst') and p['title'], 'Wpis indeksu', p['url'])
        if p['pic']:
            test(p['pic'] in pliki, 'Brak grafiki indeksu', p['pic'])
    stale = {'/', '/filmy/', '/rolki/', '/artykuly/', '/o-nas/', '/prywatnosc/', *('/'+dz+'/' for dz in DZIALY)}
    indeksowane = set(adresy) | stale
    reczne = {'/zapisane/', '/szukaj/', '/404.html'}
    przekierowania = {f'/filmy/{slug}/': po_id[KODY['kody'][kod]] for slug, kod in KODY['stare_filmy'].items()
                      if KODY['kody'][kod] in po_id}
    strony = {path: Strona(plik.read_text('utf8')) for path, plik in pliki.items() if plik.suffix == '.html'}
    test(set(strony) == indeksowane | reczne | set(przekierowania), 'Zbiór wygenerowanych stron')
    linki = Counter()
    cele = defaultdict(set)
    obrazki = {}
    tytuly = Counter()
    opisy = Counter()

    def lokalny(path, tag, href, plakat=False):
        if not href:
            test(False, 'Pusty adres', path)
            return
        if href.startswith('#'):
            test(unquote(href[1:]) in strony[path].ids, f'Kotwica {href}', path)
            return
        if href.startswith(BAZA + '/'):
            target = href[len(BAZA):]
        elif href.startswith(ADRES + '/') or href == ADRES + '/':
            target = href[len(ADRES):]
        else:
            p = urlsplit(href)
            test(p.scheme in ('https', 'http') and p.netloc, f'Schemat lub prefiks {href}', path)
            test(tag in ('iframe', 'a') and not (plakat and tag != 'a'), f'Obcy zasób {tag} {href}', path)
            ile['zewnetrzne'] += 1
            return
        cel = urlsplit(urljoin(path, target))
        test(cel.path in pliki, f'Cel odnośnika {href}', path)
        if cel.fragment:
            test(cel.path in strony and unquote(cel.fragment) in strony[cel.path].ids, f'Cel kotwicy {href}', path)
        if tag == 'a' and cel.path != path and path in indeksowane:
            linki[cel.path] += 1
            cele[path].add(cel.path)
        ile['wewnetrzne'] += 1

    def sprawdz_img(path, strona):
        for img in strona.tagi['img']:
            test(all(k in img for k in ('alt', 'src', 'width', 'height')), 'Wymiary lub alt', path)
            src = img['src'][len(BAZA):]
            if src in pliki:
                if src not in obrazki:
                    with Image.open(pliki[src]) as im:
                        obrazki[src] = im.size
                        im.verify()
                test(obrazki[src] == (int(img['width']), int(img['height'])), 'Rozmiar pliku', src)
            ile['obrazy'] += 1

    for path, s in strony.items():
        indeksuj = path in indeksowane
        t = s.tagi
        meta = s.meta
        test(len(s.ids) == len(set(s.ids)), 'Powtórzone id', path)
        test(len(t['title']) == 1 and s.tytul and t['html'][0].get('lang') == 'pl', 'Język lub tytuł', path)
        test(('noindex' in meta.get('robots', '')) == (PODGLAD or not indeksuj), 'Dyrektywa robots', path)
        for tag, link in s.href:
            lokalny(path, tag, link)
        if path in przekierowania:
            cel = przekierowania[path]
            test(s.kanon() == [ADRES+cel] and t['a'][0]['href'] == BAZA+cel, 'Dawny adres', path)
            test(any(x.get('http-equiv') == 'refresh' and x['content'] == '0;url=' + BAZA + cel for x in t['meta']),
                 'Przekierowanie', path)
            continue
        test(len(t['h1']) == len(t['main']) == 1, 'Jeden h1 i main', path)
        test(s.kanon() == ([ADRES+path] if indeksuj else []), 'Canonical', path)
        test(meta.get('og:url') == ADRES+path and meta.get('og:title') == s.tytul and meta.get('description'),
             'Tytuł, opis lub OG', path)
        img = meta.get('og:image', '')
        test(img.startswith(ADRES + '/') and img[len(ADRES):] in pliki, 'Obraz udostępniania', path)
        test(meta.get('twitter:image') == img and meta.get('og:image:alt'), 'Obraz lub tekst alternatywny', path)
        if img[len(ADRES):] in pliki:
            with Image.open(pliki[img[len(ADRES):]]) as ob:
                test((str(ob.width), str(ob.height), Image.MIME.get(ob.format)) ==
                     (meta.get('og:image:width'), meta.get('og:image:height'), meta.get('og:image:type')),
                     'Wymiary i format obrazu społecznościowego', path)
                if img.startswith(ADRES + '/karty/'):
                    test(path in filmy and filmy[path]['typ'] == 'rolka' and ob.size == (1200, 630)
                         and ob.format == 'JPEG', 'Karta rolki', path)
                    ile['karty'] += 1
                ob.verify()
        for attr in ('for', 'aria-controls', 'aria-labelledby', 'aria-describedby'):
            for tag in (a for tags in t.values() for a in tags if attr in a):
                test(all(x in s.ids for x in tag[attr].split()), 'Powiązanie ' + attr, path)
        sprawdz_img(path, s)
        if indeksuj:
            tytuly[s.tytul] += 1
            opisy[meta['description']] += 1
        if path in teksty:
            test(len(s.schema('Article')) == 1, 'Article', path)
        if path not in filmy:
            test(not t['iframe'] and not s.schema('VideoObject'), 'Obcy film', path)
            continue
        d = filmy[path]
        test(len(t['iframe']) == len(s.schema('VideoObject')) == 1, 'Główny odtwarzacz i VideoObject', path)
        f = t['iframe'][0]
        v = s.schema('VideoObject')[0]
        test(v['embedUrl'] == f['src'] == d['_embed'] and 'contentUrl' not in v, 'URL odtwarzacza', path)
        test(f['src'].startswith('https://www.youtube-nocookie.com/embed/') and f['title'], 'Tryb prywatny', path)
        test(v['thumbnailUrl'] == [d['_obraz']] and v['uploadDate'] == d['data'] and v['name'] == d['_nazwa'],
             'Spójność metadanych wideo', path)
        test(bool(v.get('duration')) == bool(d['czas']), 'Czas filmu', path)
        plakat = Strona(f['srcdoc'])
        sprawdz_img(path, plakat)
        test('start' in plakat.ids and plakat.tagi['a'][0]['href'] == d['_yt'], 'Wejście bez JS', path)
        for tag, link in plakat.href:
            lokalny(path, tag, link, plakat=True)
        cele_bez_js = {a.get('href') for a in t['a']}
        for sek, _ in d['_rozdzialy']:
            test(f'https://www.youtube.com/watch?v={d["id"]}&t={sek}s' in cele_bez_js,
                 'Bezpośredni rozdział bez JavaScriptu', path)
        klipy = v.get('hasPart', [])
        poprzedni = -1
        for klip in klipy:
            sek = klip['startOffset']
            test(sek > poprzedni and klip.get('endOffset', sek+1) > sek and klip['name'], 'Kolejność rozdziałów', path)
            test(klip['url'] == ADRES + path + f'?t={sek}' and any(
                a.get('href') == BAZA + path + f'?t={sek}' and a.get('data-clip') == str(sek) for a in t['a']),
                'Widoczne łącze do rozdziału', path)
            poprzedni = sek
            ile['rozdzialy'] += 1
        ile['filmy'] += 1
        ile['transkrypcje'] += bool(d['_napisy'])
    test(max(tytuly.values()) == 1, 'Powtórzone tytuły')
    test(max(opisy.values()) == 1, 'Powtórzone opisy')
    test(not (indeksowane - linki.keys()), 'Osierocone strony', str(sorted(indeksowane - linki.keys())))
    odwiedzone, poziom = set(), {'/'}
    while poziom:
        odwiedzone.update(poziom)
        poziom = {cel for z in poziom for cel in cele[z] if cel not in odwiedzone and cel in indeksowane}
        ile['glebokosc'] += 1
    test(odwiedzone == indeksowane, 'Osiągalność od strony głównej')
    ile['glebokosc'] -= 1
    test(len(strony['/'].schema('WebSite')) == 1, 'Nazwa serwisu')
    test((OUT/'.nojekyll').is_file(), 'Plik .nojekyll')
    test((OUT/'CNAME').is_file() != PODGLAD, 'Domena podglądu')
    robots = (OUT / 'robots.txt').read_text('utf8')
    test(('Disallow: /' in robots) == PODGLAD, 'Reguły robotów')
    for nazwa, oczekiwane in [('sitemap.xml', indeksowane), ('video-sitemap.xml', set(filmy))]:
        if not oczekiwane:
            continue
        test((f'Sitemap: {ADRES}/{nazwa}' in robots) != PODGLAD, 'Mapa w robots.txt', nazwa)
        root = ET.parse(OUT / nazwa)
        adresy_mapy = [x.text for x in root.iterfind('.//{*}loc')]
        test(len(adresy_mapy) == len(oczekiwane) and set(adresy_mapy) == {ADRES+x for x in oczekiwane},
             'Pokrycie mapy', nazwa)
        if nazwa.startswith('video'):
            for wpis in root.findall('{*}url'):
                path = wpis.findtext('{*}loc')[len(ADRES):]
                v = wpis.find('{*}video')
                d = filmy[path]
                for klucz, pole in [('title','_nazwa'),('thumbnail_loc','_obraz'),('player_loc','_embed'),('publication_date','data')]:
                    test(v.findtext('{*}' + klucz) == d[pole], 'Wideo w mapie ' + klucz, path)
    kanal = ET.parse(OUT/'rss.xml').find('channel')
    wpisy = kanal.findall('item')
    test(len(wpisy) == min(60, len(filmy)), 'Rozmiar RSS')
    for x, path in zip(wpisy, filmy):
        test(x.findtext('link') == x.findtext('guid') == ADRES+path, 'Kolejność RSS', path)
        zasob = x.find('enclosure')
        if zasob is not None:
            plik = pliki[zasob.get('url')[len(ADRES):]]
            test(int(zasob.get('length')) == plik.stat().st_size, 'Rozmiar RSS', path)
    ile.update(strony=len(strony), mapa=len(indeksowane), stare=len(przekierowania), rss=len(wpisy),
               artykuly=len(teksty), grafiki=len(obrazki), bledy=len(bledy))
    print(json.dumps({**ile, 'podglad': PODGLAD, 'problemy': bledy[:20]}, ensure_ascii=False))
    return not bledy


if __name__ == '__main__':
    raise SystemExit(0 if kontrola() else 1)
