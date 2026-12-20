"""Jedno źródło kart dla spisów, strony głównej i lokalnego indeksu wyszukiwarki."""
from __future__ import annotations

import hashlib
import json
from html import escape as esc

from elementy import HASLA, ik, ilustracja, kreska, miniatura, subskrybuj, u, zapisz, zdjecie
from wspolne import DZIALY
from wydanie import (DATA_TEKSTOW, HISTORIE, data, data_pl, do_artykulu, format_czas,
                     kanal, liczba, rozne, skrot, slowa)

TYPY = {'film': 'Film', 'rolka': 'Rolka', 'tekst': 'Artykuł'}
NAZWY = {'film': 'Filmy', 'rolka': 'Rolki', 'tekst': 'Artykuły'}
SCIEZKI = {'film': '/filmy/', 'rolka': '/rolki/', 'tekst': '/artykuly/'}
ILUSTRACJE = {
    'BTRXKoXNMAM': 'sun', 'QcUU08we2X8': 'denom', 'A_8eSkfSnWY': 'wage',
    'vkXNsv3gC3A': 'teleport', 'nurHfhUoWt0': 'hero', 'ttLb0a4JO9A': 'time',
}
SLAJDY = {
    'hero': ('Gdyby Słońce było czarną dziurą', 'Przez osiem minut nic byśmy nie zauważyli. Co stałoby się z Ziemią, gdyby Słońce zgasło, a jego masa została taka sama?'),
    'denom': ('Noc, w której zniknęły cztery zera', 'Kto położył na ladzie milion złotych, mógł dostać w zamian sto. Jak wyglądały zakupy po zmianie pieniędzy?'),
    'wage': ('Kto zarabia średnią krajową?', 'W zespole jest pięć osób. Cztery zarabiają mniej niż średnia. Wystarczy jedna wypłata, żeby zmienić cały rachunek.'),
}


def jednostka(d):
    return {'url': d['url'], 'title': d['_nazwa'], 'typ': d['typ'], 'dz': d['dzial'],
            'date': d['data'], 'stamp': int(d['_data'].timestamp()), 'sec': d['czas'],
            'when': data_pl(d['data'], True, d['_wersja']), 'views': d['wyswietlenia'],
            'duration': format_czas(d['czas']), 'pic': d['_min'], 'desc': d['_opis'],
            'movie': d, 'article': None}


def lektura(a):
    return {'url': a.url, 'title': a.title, 'typ': 'tekst', 'dz': a.section,
            'date': DATA_TEKSTOW, 'stamp': int(data(DATA_TEKSTOW).timestamp()), 'sec': 60 * a.duration,
            'when': data_pl(DATA_TEKSTOW, True), 'views': 0, 'duration': f'{a.duration} min',
            'pic': f'/media/{a.image}-sm.webp', 'desc': a.deck, 'movie': None, 'article': a}


def uporzadkuj(filmy):
    pozycje = [jednostka(d) for d in filmy] + [lektura(a) for a in HISTORIE]
    return sorted(pozycje, key=lambda x: -x['stamp'])


def indeks_szukania(katalog, pozycje):
    wyniki = []
    for p in pozycje:
        elem = {k: p[k] for k in ('url', 'title', 'typ', 'dz', 'when', 'stamp', 'date', 'views', 'sec', 'duration', 'pic', 'desc')}
        if p['movie']:
            d = p['movie']
            tekst = ' '.join((d['_md'], *d['_tresc'], d['_napisy'], *(et for et, _ in d['_zrodla'])))
            rozdz = d['_rozdzialy']
        else:
            a = p['article']
            tekst = ' '.join([a.deck, a.story, *(w + ' ' + k for w, k, _ in a.sources)])
            rozdz = []
        # Zamiast drugiej kopii wszystkich transkrypcji wystarczy zbiór wyrazów bez powtórzeń.
        elem['text'] = ' '.join(dict.fromkeys(slowa(tekst)))
        if rozdz:
            elem['chapters'] = rozdz
        wyniki.append(elem)
    dane = json.dumps(wyniki, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    wersja = hashlib.sha256(dane).hexdigest()[:12]
    (katalog / 'szukaj.json').write_bytes(dane)
    return '/szukaj.json?v=' + wersja


def para(p):
    return p['url'], p['title']


def przycisk(sciezka, tekst, ikona='dalej', klasa='next'):
    return f'<a class="{klasa}" href="{esc(u(sciezka))}">{esc(tekst)}{ik(ikona)}</a>'


def plakietka(p):
    if not p['duration']:
        return ''
    s = ik('czytaj') if p['typ'] == 'tekst' else ik('rolki') if p['typ'] == 'rolka' else ik('play')
    return f'<span class="length">{s}{p["duration"]}</span>'


def okladka(p, rodzaj='', pilne=False):
    sizes = '(max-width: 650px) 92vw, (max-width: 925px) 45vw, (max-width: 1100px) 31vw, 330px'
    if rodzaj == 'lista':
        sizes = '(max-width: 650px) 30vw, (max-width: 925px) 179px, 265px'
    elif rodzaj == 'mala':
        sizes = '(max-width: 650px) 30vw, 170px'
    elif rodzaj == 'lektura':
        sizes = '(max-width: 650px) 92vw, (max-width: 750px) 45vw, (max-width: 1500px) 30vw, 436px'
    if p['article']:
        return ilustracja(p['article'].image, '', sizes, pilne)
    d = p['movie']
    if rodzaj in ('premiera', 'polecamy') and d['id'] in ILUSTRACJE:
        return ilustracja(ILUSTRACJE[d['id']], '', sizes, pilne)
    if d['typ'] == 'rolka' and rodzaj in ('lista', 'mala'):
        return (zdjecie(d['_min'], klasa='echo') + zdjecie(d['_min'], priorytet=pilne, klasa='still'))
    return miniatura(d, sizes, pilne)


def karta(p, rodzaj='', poziom=3, pilne=False, dane=False):
    attrs = ''
    if dane:
        attrs = (f' data-item="{esc(p["url"])}" data-kind="{p["typ"]}" data-channel="{p["dz"]}"'
                 f' data-date="{p["stamp"]}" data-views="{p["views"]}" data-duration="{p["sec"]}"')
    czas = f'<time datetime="{esc(p["date"])}">{p["when"]}</time>'
    nazwa = esc(p['title'])
    href = esc(u(p['url']))
    meta = kreska(p['dz'])
    typ = p['typ']
    if rodzaj in ('lista', 'mala'):
        meta += f'<span>{TYPY[typ]}</span>'
    pokaz_opis = rodzaj in ('lista', 'lektura')
    opis = f'<p>{esc(skrot(p["desc"], 144))}</p>' if pokaz_opis else ''
    hover = ik('czytaj' if typ == 'tekst' else 'play')
    il = okladka(p, rodzaj, pilne)
    return f'''<article class="card {typ} {rodzaj}"{attrs}>
<div class="cover">{il}{plakietka(p)}<span class="play-hint" aria-hidden="true">{hover}</span></div>
<div class="card-body"><div class="meta">{meta}{czas}</div>
<h{poziom}><a href="{href}">{nazwa}</a></h{poziom}>{opis}</div>
{zapisz(p["url"], p["title"])}</article>'''


def rzedy(naglowek, pozycje, link, tekst, rodzaj='', klasa='grid-4', id='nowe'):
    if not pozycje:
        return ''
    cards = ''.join(karta(p, rodzaj) for p in pozycje)
    strzalki = ''
    if klasa == 'strip':
        strzalki = f'''<div class="arrows js-only">
<button class="round" type="button" aria-controls="{id}-pole" aria-label="Poprzednie rolki" data-scroll="-1">{ik('lewo')}</button>
<button class="round" type="button" aria-controls="{id}-pole" aria-label="Następne rolki" data-scroll="1">{ik('dalej')}</button></div>'''
    return f'''<section class="shelf" aria-labelledby="{id}">
<div class="shelf-top"><h2 id="{id}">{esc(naglowek)}</h2>{strzalki}{przycisk(link, tekst)}</div>
<div id="{id}-pole" class="cards {klasa}">{cards}</div></section>'''


def scena(filmy):
    dane = {d['id']: d for d in filmy}
    teksty = {a.image: a for a in HISTORIE}
    slajdy = []
    for obraz, (tytul, wstep) in SLAJDY.items():
        a = teksty.get(obraz)
        if not a:
            continue
        dlugi = next((d for d in do_artykulu(a, dane) if d['typ'] == 'film'), None)
        slajdy.append((a, dlugi, tytul, wstep))
    if not slajdy:
        return ''
    licznik = len(slajdy)
    karty = []
    for j, (a, d, tytul, opis) in enumerate(slajdy):
        foto = ilustracja(a.image, '', '(max-width: 650px) 92vw, (max-width: 1500px) 75vw, 1102px', j == 0)
        czas = '<span>Artykuł</span>'
        tekst = f'<a href="{esc(u(a.url))}" class="hero-read">{ik("czytaj")}Czytaj artykuł</a>'
        akcja = ''
        if d:
            czas = '<span>Film</span>'
            if d['czas']:
                czas += f'<span>{ik("czas")}{format_czas(d["czas"])}</span>'
            akcja = f'<a class="pill watch" href="{esc(u(d["url"]))}">{ik("play")}Oglądaj film</a>'
        stan = '' if not j else ' hidden'
        karty.append(f'''<div class="slide {a.image}" role="group" aria-roledescription="slajd" aria-label="{j+1} z {licznik}"{stan}>
<div class="slide-art">{foto}</div><div class="story-caption">
<div class="meta"><a href="{esc(u('/'+a.section+'/'))}">{kreska(a.section)}</a>{czas}</div>
<h2>{esc(tytul)}</h2><p>{esc(opis)}</p><div class="hero-cta">{akcja}{tekst}</div>
</div></div>''')
    elementy = ''.join(f'<span class="tick{" on" if i == 0 else ""}"></span>' for i in range(licznik))
    return f'''<section class="theater" aria-label="Wybór redakcji" aria-roledescription="karuzela">
<div class="slides">{"".join(karty)}</div>
<div class="pager js-only"><div class="meter" aria-hidden="true"><b>01</b>{elementy}<span>{licznik:02}</span></div>
<button type="button" class="round" data-slide="-1" aria-label="Poprzedni temat">{ik("lewo")}</button>
<button type="button" class="round" data-slide="1" aria-label="Następny temat">{ik("dalej")}</button>
</div><span class="sr" role="status"></span></section>'''


def kanaly(filmy):
    karty = []
    tlo = {'fakty': 'wage', 'nauka': 'hero', 'historia': 'denom'}
    for dz, v in DZIALY.items():
        ile = liczba(sum(d['dzial'] == dz for d in filmy), 'materiał wideo', 'materiały wideo', 'materiałów wideo')
        karty.append(f'''<a href="{esc(u('/'+dz+'/'))}" class="channel dz-{dz}">
{ilustracja(tlo[dz], '', '(max-width: 750px) 92vw, (max-width: 1500px) 30vw, 436px')}
<div><span class="signature"><i></i>{esc(v['nazwa'])} <span>Krótko</span></span>
<p>{HASLA[dz]}</p><small>{ile}</small></div><span class="round">{ik('skos')}</span></a>''')
    return f'''<section class="shelf channels"><h2>Nasze kanały</h2><div class="cards grid-3">{"".join(karty)}</div></section>'''


def glowna(filmy):
    dlugie = [jednostka(d) for d in rozne((d for d in filmy if d['typ'] == 'film'), 4)]
    krotkie = [jednostka(d) for d in rozne((d for d in filmy if d['typ'] == 'rolka'), 12)]
    teksty = [lektura(a) for a in HISTORIE if a.image in ('flag', 'time', 'warsaw')]
    pomin = {d['title'] for d in dlugie + krotkie}
    top = sorted((d for d in filmy if d['wyswietlenia'] and d['typ'] == 'film'), key=lambda d: -d['wyswietlenia'])
    popularne = [jednostka(d) for d in rozne(top, 4, pomin)]
    html = f'''<div class="wrap home"><h1 class="sr">Krótko. Fakty, historia i nauka w filmach i artykułach</h1>
{scena(filmy)}
{rzedy('Najnowsze filmy', dlugie, '/filmy/', 'Wszystkie filmy', 'premiera')}
{rzedy('Rolki', krotkie, '/rolki/', 'Wszystkie rolki', 'pion', 'strip', 'rolki')}
{kanaly(filmy)}
{rzedy('Do przeczytania', teksty, '/artykuly/', 'Wszystkie artykuły', 'lektura', 'grid-3', 'teksty')}
{rzedy('Popularne filmy', popularne, '/filmy/?sort=popularne', 'Więcej filmów', 'polecamy', 'grid-4', 'popularne')}
</div>'''
    return html, [para(p) for p in dlugie + krotkie + teksty + popularne]


def wybor(pole, nazwa, opcje):
    html = ''.join(f'<option value="{k}">{esc(v)}</option>' for k, v in opcje)
    return f'<label class="picker"><span class="sr">{nazwa}</span><select name="{pole}">{html}</select>{ik("dol")}</label>'


def kontrolki(path, pozycje, dz='', typ='', zapisane=False):
    sort = [('nowe', 'Od najnowszych'), ('stare', 'Od najstarszych'), ('krotkie', 'Od najkrótszych')]
    if typ != 'tekst':
        sort.insert(1, ('popularne', 'Popularne'))
    if zapisane:
        sort.insert(0, ('ostatnie', 'Ostatnio zapisane'))
    opcje = [('','Wszystkie kanały')] + [(k, kanal(k)) for k in DZIALY]
    dzial = '' if dz else wybor('kanal', 'Kanał', opcje)
    kategorie = ''
    if not typ:
        opcje_typ = [('', 'Wszystko'), *NAZWY.items()]
        btns = ''.join(f'<button type="button" class="chip" data-type="{k}" aria-pressed="{"false" if k else "true"}">{v}</button>'
                       for k, v in opcje_typ)
        kategorie = f'<div class="chips" role="group" aria-label="Format">{btns}</div>'
    przyklad = ('Szukaj w zapisanych' if zapisane else 'Szukaj w artykułach' if typ == 'tekst'
                else 'Szukaj w rolkach' if typ == 'rolka' else 'Szukaj w filmach' if typ else 'Wpisz temat lub słowa z filmu')
    return f'''<div class="filter-wrap js-only"><form class="filters" role="search" method="get" action="{esc(u(path))}">
<label class="in-search">{ik("szukaj")}<span class="sr">{przyklad}</span>
<input id="szukaj" name="q" type="search" autocomplete="off" placeholder="{przyklad}" maxlength="160"></label>
{dzial}{wybor("sort", "Sortowanie", sort)}<button type="submit" class="sr">Szukaj</button></form>
<div class="type-bar">{kategorie}<div class="counter"><span role="status" aria-atomic="true">{liczba(len(pozycje), 'wynik', 'wyniki', 'wyników')}</span>
<button type="button" data-reset hidden>Wyczyść filtry</button></div></div></div>'''


def czolo_dzialu(dz, lista):
    obraz = {'fakty': 'wage', 'nauka': 'hero', 'historia': 'denom'}[dz]
    ile = {typ: sum(k['typ'] == typ for k in lista) for typ in TYPY}
    opis = ' · '.join([liczba(ile['film'], 'film', 'filmy', 'filmów'),
                       liczba(ile['rolka'], 'rolka', 'rolki', 'rolek'),
                       liczba(ile['tekst'], 'artykuł', 'artykuły', 'artykułów')])
    return f'''<header class="channel-head dz-{dz}">
{ilustracja(obraz, '', '(max-width: 650px) 92vw, (max-width: 1500px) 58vw, 857px', True)}
<div><h1 class="signature"><i></i>{DZIALY[dz]['nazwa']} <span>Krótko</span></h1>
<p>{esc(DZIALY[dz]['opis'])}</p><div class="channel-actions">
<a class="pill" href="{esc(subskrybuj(dz))}">{ik('yt')}Subskrybuj<span class="sr"> kanał {kanal(dz)} na YouTube</span></a>
<span>{opis}</span></div></div></header>'''


def katalog(path, tytul, pozycje, dz='', typ='', zapisane=False):
    lista = [p for p in pozycje if (not dz or p['dz'] == dz) and (not typ or p['typ'] == typ)]
    if zapisane:
        lista = []
    klasa = {'film': 'grid-4', 'rolka': 'grid-6', 'tekst': 'grid-3'}.get(typ, 'rows')
    styl = {'film': 'pelny', 'rolka': 'pion', 'tekst': 'lektura'}.get(typ, 'lista')
    n = 18 if typ == 'rolka' else 12
    if dz:
        gora = czolo_dzialu(dz, lista)
    else:
        dodatkowe = ''
        if zapisane:
            dodatkowe = '<p>Ta lista jest dostępna tylko w tej przeglądarce.</p>'
        elif typ:
            teraz = ' aria-current="page"'
            linki = ''.join(f'<a href="{esc(u(SCIEZKI[k]))}"{teraz if k == typ else ""}>{v}</a>'
                             for k, v in NAZWY.items())
            dodatkowe = f'<nav class="tabs" aria-label="Rodzaj materiału">{linki}</nav>'
        gora = f'<header class="catalog-head"><h1>{esc(tytul)}</h1>{dodatkowe}</header>'
    pola = kontrolki(path, lista, dz, typ, zapisane)
    cialo = ''.join(karta(p, styl, 2, i == 0 and not dz, True) for i, p in enumerate(lista))
    sr = 'Włącz JavaScript, aby skorzystać z listy zapisanych.' if zapisane else 'Do filtrowania włącz JavaScript lub użyj funkcji „Znajdź” w przeglądarce.'
    if zapisane:
        uwaga = f'''<div class="nothing start js-only" hidden>{ik('zapisz')}<h2>Zachowaj coś na później</h2>
<p>Wybierz ikonę zakładki przy filmie, rolce lub artykule. Znajdziesz je tutaj.</p>
{przycisk('/filmy/', 'Przeglądaj filmy', klasa='pill dark')}</div>'''
    else:
        uwaga = ''
    return f'''<div class="wrap catalog" data-page="{n}" data-view="{typ or ('saved' if zapisane else 'list')}">
{gora}{pola}<noscript><p>{sr}</p></noscript>
<p class="err" role="alert" hidden></p>{uwaga}
<div class="cards {klasa}" id="wyniki">{cialo}</div>
<div class="nothing empty" hidden>{ik('szukaj')}<h2>Brak wyników</h2><p>Spróbuj użyć krótszego hasła albo zmień filtr.</p>
<button type="button" class="pill dark" data-reset>Wyczyść filtry</button></div>
<div class="more" hidden><button type="button" class="pill outline" aria-controls="wyniki" data-more>Pokaż więcej {ik('plus')}</button></div>
</div>''', [para(p) for p in lista]
