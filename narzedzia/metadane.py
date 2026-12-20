"""Metadane dokumentów, dwie mapy witryny i kanał RSS. Brak zapytań do sieci przy budowie."""
from __future__ import annotations

import json
from email.utils import format_datetime
from pathlib import Path
from xml.etree import ElementTree as ET

from wspolne import ADRES, DZIALY, czas_iso
from wydanie import DATA_TEKSTOW, kanal, skrot

LOGO = ADRES + '/media/krotko-logo.png'
SITE = ADRES + '/#serwis'
REDAKCJA = ADRES + '/#redakcja'
ORGANIZACJA = {
    '@type': 'Organization', '@id': REDAKCJA, 'name': 'Krótko', 'url': ADRES + '/',
    'logo': {'@type': 'ImageObject', 'url': LOGO},
    'sameAs': [f'https://www.youtube.com/{v["uchwyt"]}' for v in DZIALY.values()] +
              [v['facebook'] for v in DZIALY.values()]
}


def tiny(obj):
    # Dane z RSS nie mogą zamknąć elementu script ani zmienić znaczenia HTML.
    return (json.dumps(obj, ensure_ascii=False, separators=(',', ':'))
            .replace('<', r'\u003c').replace('>', r'\u003e').replace('&', r'\u0026'))


def autor(dz):
    return {'@type': 'Organization', 'name': kanal(dz), 'url': f'{ADRES}/{dz}/',
            'sameAs': [f'https://www.youtube.com/{DZIALY[dz]["uchwyt"]}', DZIALY[dz]['facebook']]}


def okruszki(rodzice):
    return {'@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': i, 'name': label, 'item': ADRES + adres}
        for i, (adres, label) in enumerate(rodzice, 1)
    ]}


def serwis(opis):
    return {'@type': 'WebSite', '@id': SITE, 'name': 'Krótko', 'url': ADRES + '/',
            'alternateName': 'krotko.co', 'description': opis, 'inLanguage': 'pl',
            'publisher': {'@id': REDAKCJA}}


def kolekcja(sciezka, nazwa, opis, pozycje, dzial=None):
    url = ADRES + sciezka
    items = [{'@type': 'ListItem', 'position': i, 'url': ADRES + path, 'name': tytul}
             for i, (path, tytul) in enumerate(pozycje, 1)]
    lista = {'@type': 'ItemList', 'numberOfItems': len(items), 'itemListElement': items}
    page = {'@type': 'CollectionPage', '@id': url + '#strona', 'url': url, 'name': nazwa,
            'description': opis, 'inLanguage': 'pl', 'publisher': {'@id': REDAKCJA}}
    if items:
        page['mainEntity'] = lista
    if dzial:
        page['about'] = autor(dzial)
    if sciezka == '/':
        page['isPartOf'] = {'@id': SITE}
        return [serwis(opis), page]
    return [page, okruszki([('/', 'Krótko'), (sciezka, nazwa)])]


def kadr_tekstu(a):
    return ADRES + '/media/' + a.image + '.webp'


def tekst(a):
    url = ADRES + a.url
    article = {'@type': 'Article', '@id': url + '#artykul', 'headline': a.title,
               'description': a.deck, 'image': [kadr_tekstu(a)], 'datePublished': DATA_TEKSTOW,
               'inLanguage': 'pl', 'mainEntityOfPage': url, 'url': url, 'author': autor(a.section),
               'publisher': {'@id': REDAKCJA}, 'citation': [u for _, _, u in a.sources]}
    return [article, okruszki([('/', 'Krótko'), ('/artykuly/', 'Artykuły'), (a.url, a.title)])]


def film(d):
    url = ADRES + d['url']
    opis = d['_opis']
    video = {'@type': 'VideoObject', '@id': url + '#film', 'url': url, 'name': d['_nazwa'],
             'description': opis, 'thumbnailUrl': [d['_obraz']], 'uploadDate': d['data'],
             'embedUrl': d['_embed'], 'inLanguage': d['jezyk'], 'author': autor(d['dzial']),
             'mainEntityOfPage': {'@id': url + '#strona'}, 'publisher': {'@id': REDAKCJA}}
    if d['czas']:
        video['duration'] = czas_iso(d['czas'])
    if d['_napisy']:
        video['transcript'] = d['_napisy']
    # Każdy punkt rozdziału prowadzi do tego samego odcinka. Brak domniemanych czasów.
    rozdz = d['_rozdzialy']
    if rozdz and (d['czas'] >= 30 or (not d['czas'] and rozdz[-1][0] >= 30)):
        klipy = []
        for i, (sekunda, nazwa) in enumerate(rozdz):
            end = rozdz[i + 1][0] if i + 1 < len(rozdz) else d['czas']
            klip = {'@type': 'Clip', 'name': nazwa, 'startOffset': sekunda, 'url': f'{url}?t={sekunda}'}
            if end > sekunda:
                klip['endOffset'] = end
            klipy.append(klip)
        video['hasPart'] = klipy
    page = {'@type': 'WebPage', '@id': url + '#strona', 'url': url, 'name': d['_nazwa'],
            'description': opis, 'inLanguage': d['jezyk'], 'mainEntity': {'@id': video['@id']},
            'datePublished': d['data'], 'publisher': {'@id': REDAKCJA}}
    graph = [page, video, okruszki([('/', 'Krótko'), ('/' + d['dzial'] + '/', kanal(d['dzial'])),
                                    (d['url'], d['_nazwa'])])]
    # W krótkiej notce bez artykułu to film jest jedynym materiałem redakcyjnym.
    if d['_md'] or sum(len(s) for s in d['_tresc']) >= 400:
        graph.append({'@type': 'Article', '@id': url + '#tekst', 'headline': d['tytul'],
                      'description': opis, 'image': [d['_obraz']], 'inLanguage': d['jezyk'],
                      'datePublished': d['data'], 'dateModified': d['_zmiana'],
                      'author': autor(d['dzial']), 'publisher': {'@id': REDAKCJA},
                      'about': {'@id': video['@id']}, 'isPartOf': {'@id': page['@id']}})
    return graph


def skrypt(dane):
    if not dane:
        return ''
    graf = {'@context': 'https://schema.org', '@graph': [ORGANIZACJA, *dane]}
    return '<script type="application/ld+json">' + tiny(graf) + '</script>'


def element(rodzic, tag, tresc, **atrybuty):
    el = ET.SubElement(rodzic, tag, atrybuty)
    el.text = str(tresc)
    return el


def zapisz_xml(p, xml):
    ET.indent(xml, space='  ')
    ET.ElementTree(xml).write(p, encoding='utf-8', xml_declaration=True)


def mapy(katalog: Path, urls: list[str], filmy: list[dict], podglad: bool):
    if len(set(urls)) != len(urls):
        raise ValueError('Powtórzony adres na mapie')
    standard = 'http://www.sitemaps.org/schemas/sitemap/0.9'
    witryna = ET.Element('urlset', {'xmlns': standard})
    wideo = ET.Element('urlset', {'xmlns': standard, 'xmlns:video': 'http://www.google.com/schemas/sitemap-video/1.1'})
    modyfikacje = {d['url']: d['_zmiana'][:10] for d in filmy}
    for path in urls:
        strona = ET.SubElement(witryna, 'url')
        element(strona, 'loc', ADRES + path)
        if path in modyfikacje:
            element(strona, 'lastmod', modyfikacje[path])
    for d in filmy:
        strona = ET.SubElement(wideo, 'url')
        element(strona, 'loc', ADRES + d['url'])
        v = ET.SubElement(strona, 'video:video')
        element(v, 'video:thumbnail_loc', d['_obraz'])
        element(v, 'video:title', d['_nazwa'])
        element(v, 'video:description', skrot(d['_opis'], 2048))
        element(v, 'video:player_loc', d['_embed'])
        if 1 <= d['czas'] <= 28800:
            element(v, 'video:duration', d['czas'])
        element(v, 'video:publication_date', d['data'])
        element(v, 'video:uploader', kanal(d['dzial']), info=f"{ADRES}/{d['dzial']}/")
    zapisz_xml(katalog / 'sitemap.xml', witryna)
    if filmy:
        zapisz_xml(katalog / 'video-sitemap.xml', wideo)
    robots = 'User-agent: *\n'
    if podglad:
        robots += 'Disallow: /\n'
    else:
        robots += f'Allow: /\n\nSitemap: {ADRES}/sitemap.xml\n'
        if filmy:
            robots += f'Sitemap: {ADRES}/video-sitemap.xml\n'
    (katalog / 'robots.txt').write_text(robots, 'utf8')


def rss(katalog: Path, filmy: list[dict]):
    feed = ET.Element('rss', {'version': '2.0', 'xmlns:atom': 'http://www.w3.org/2005/Atom'})
    kanal_rss = ET.SubElement(feed, 'channel')
    element(kanal_rss, 'title', 'Krótko')
    element(kanal_rss, 'link', ADRES + '/')
    element(kanal_rss, 'description', 'Nowe filmy i rolki z kanałów Fakty Krótko, Historia Krótko i Nauka Krótko.')
    element(kanal_rss, 'language', 'pl')
    ET.SubElement(kanal_rss, 'atom:link', {'href': ADRES + '/rss.xml', 'rel': 'self', 'type': 'application/rss+xml'})
    if filmy:
        element(kanal_rss, 'lastBuildDate', format_datetime(filmy[0]['_data']))
    for d in filmy[:60]:
        it = ET.SubElement(kanal_rss, 'item')
        element(it, 'title', d['tytul'])
        element(it, 'link', ADRES + d['url'])
        element(it, 'guid', ADRES + d['url'], isPermaLink='true')
        element(it, 'pubDate', format_datetime(d['_data']))
        element(it, 'category', kanal(d['dzial']))
        element(it, 'description', d['_opis'])
        if d['_min']:
            plik = katalog / d['_min'].lstrip('/')
            ET.SubElement(it, 'enclosure', {'url': ADRES + d['_min'], 'length': str(plik.stat().st_size), 'type': 'image/webp'})
    zapisz_xml(katalog / 'rss.xml', feed)
