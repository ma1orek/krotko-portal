"""Wspólne elementy statycznych stron. Bez bibliotek JS, z lokalnymi fontami i zdjęciami."""
from __future__ import annotations

import hashlib
import os
from functools import lru_cache
from html import escape as esc

from PIL import Image

from wspolne import ADRES, DZIALY, KORZEN
from wydanie import OBRAZY, bez_pauz, data_pl, format_czas, kanal, liczba

STATIC = KORZEN / 'static'
BAZA = os.environ.get('BAZA', '').strip().rstrip('/')
PODGLAD = bool(BAZA and BAZA != ADRES)
NAWIGACJA = [('filmy', 'Filmy'), ('rolki', 'Rolki'), ('artykuly', 'Artykuły')]
BARWY = ['fakty', 'historia', 'nauka']
HASLA = {
    'fakty': 'Liczby pod lupą',
    'historia': 'Z życia codziennego',
    'nauka': 'Eksperymenty myślowe',
}
IKONY = {
    'szukaj': '<circle cx="10.6" cy="10.6" r="7.5"/><path d="m16.1 16.1 5 5"/>',
    'zapisz': '<path d="M6.5 3.2h11A1.5 1.5 0 0 1 19 4.7V21l-7-4.9L5 21V4.7a1.5 1.5 0 0 1 1.5-1.5Z"/>',
    'play': '<path stroke="none" fill="currentColor" d="M5 4.5a1.6 1.6 0 0 1 2.45-1.36l13.04 7.5a1.56 1.56 0 0 1 0 2.72l-13.04 7.5A1.6 1.6 0 0 1 5 19.5Z"/>',
    'dalej': '<path d="M4 12h16m-7-7 7 7-7 7"/>',
    'prawo': '<path d="m9 5 7 7-7 7"/>',
    'skos': '<path d="M5 19 19 5M6 5h13v13"/>',
    'dol': '<path d="m6 9 6 6 6-6"/>',
    'zamknij': '<path d="m5 5 14 14m0-14L5 19"/>',
    'menu': '<path d="M3 5.5h18M3 12h18M3 18.5h18"/>',
    'czytaj': '<path d="M3 4a18 18 0 0 1 9 2c3-1.4 6-2 9-2v14a20 20 0 0 0-9 2 20 20 0 0 0-9-2Zm9 2v14"/>',
    'yt': '<path fill="currentColor" fill-rule="evenodd" stroke="none" d="M4 4.1c4-.6 12-.6 16 0 2 .3 3.1 1.5 3.4 3.6.4 2.8.4 5.8 0 8.6-.3 2.1-1.4 3.3-3.4 3.6-4 .6-12 .6-16 0C2 19.6.9 18.4.6 16.3a32 32 0 0 1 0-8.6C.9 5.6 2 4.4 4 4.1Zm5.6 4v7.8l6.9-3.9Z"/>',
    'link': '<path d="M13.5 7.5 16 5a4 4 0 0 1 5.6 5.6l-4.2 4.2a4 4 0 0 1-5.7 0M10.5 16.5l-2.4 2.4A4 4 0 1 1 2.4 13l4.2-4.2a4 4 0 0 1 5.7 0M8.8 15.2l6.4-6.4"/>',
    'rozdzialy': '<path d="m4 5 5 3-5 3zm9 1h8m-8 4h8M4 15h17M4 19h17"/>',
    'czas': '<circle cx="12" cy="12" r="9"/><path d="M12 6v6l4 2"/>',
    'suwaki': '<path d="M3 7h3m5 0h10M3 17h10m5 0h3"/><circle cx="8.5" cy="7" r="2.5"/><circle cx="15.5" cy="17" r="2.5"/>',
    'rolki': '<path d="M7.5 2h9A2.5 2.5 0 0 1 19 4.5v15a2.5 2.5 0 0 1-2.5 2.5h-9A2.5 2.5 0 0 1 5 19.5v-15A2.5 2.5 0 0 1 7.5 2Z"/><path d="M10 9v6l5-3z" fill="currentColor"/>',
    'panel': '<rect x="2.5" y="4.5" width="19" height="15" rx="2"/><path d="M3 15.5h18"/>',
    'check': '<path d="m3.5 13 5 5 12-12"/>',
    'lewo': '<path d="M20 12H4m7-7-7 7 7 7"/>',
    'rss': '<circle cx="5" cy="19" r="1.5" fill="currentColor"/><path d="M4 4c9 0 16 7 16 16M4 11a9 9 0 0 1 9 9"/>',
    'plus': '<path d="M4 12h16M12 4v16"/>',
}


def u(s):
    return BAZA + s


@lru_cache(maxsize=None)
def zasob(nazwa):
    kod = hashlib.sha256((STATIC / nazwa).read_bytes()).hexdigest()[:10]
    return esc(u('/' + nazwa) + '?v=' + kod)


def ikony():
    ids = ''.join(f'<symbol viewBox="0 0 24 24" id="i-{k}">{v}</symbol>' for k, v in IKONY.items())
    return f'<svg aria-hidden="true" focusable="false" class="defs" width="0" height="0">{ids}</svg>'


def ik(k):
    return f'<svg aria-hidden="true" focusable="false" class="ico ico-{k}" width="20" height="20"><use href="#i-{k}"/></svg>'


def logo(dz=''):
    znacznik = f' dz-{dz}' if dz in DZIALY else ''
    return f'<a class="brand{znacznik}" href="{esc(u("/"))}" aria-label="Krótko, strona główna">Krótko</a>'


def kreska(dz, tytul=None):
    return f'<span class="by dz-{dz}"><i aria-hidden="true"></i>{esc(tytul or kanal(dz))}</span>'


def odno(aktywny, dz, tytul, kropka=False, szczegoly=False):
    a = (' data-section' if szczegoly else ' aria-current="page"') if aktywny == dz else ''
    wew = kreska(dz, tytul) if kropka else esc(tytul)
    return f'<a href="{esc(u("/" + dz + "/"))}"{a}>{wew}</a>'


def subskrybuj(dz):
    return f'https://www.youtube.com/{DZIALY[dz]["uchwyt"]}?sub_confirmation=1'


def kanaly_sub():
    return ''.join(f'<a href="{subskrybuj(dz)}" rel="noopener">{kreska(dz)}{ik("skos")}</a>' for dz in BARWY)


def naglowek(aktywny, szczegoly=False):
    kanaly = ''.join(odno(aktywny, k, v['nazwa'], True, szczegoly) for k, v in DZIALY.items())
    spis = ''.join(odno(aktywny, k, n) for k, n in NAWIGACJA)
    zapisane = esc(u('/zapisane/'))
    return f'''<a class="skip" href="#tresc">Przejdź do treści</a>{ikony()}
<header class="mast"><div class="wrap mast-in">
{logo(aktywny)}
<nav class="desk-nav" aria-label="Nawigacja główna"><div>{kanaly}</div><div>{spis}</div></nav>
<div class="tools">
<a class="search-nav" href="{esc(u('/szukaj/'))}" data-find aria-label="Szukaj w serwisie">{ik("szukaj")}<span>Szukaj</span><kbd>/</kbd></a>
<a class="icon-btn saved-nav" href="{zapisane}" aria-label="Zapisane" title="Zapisane">{ik("zapisz")}<i hidden></i></a>
<details class="drop sub"><summary>{ik("yt")}Subskrybuj{ik("dol")}</summary>
<div class="fly"><p>Wybierz kanał na YouTube</p>{kanaly_sub()}</div></details>
<details class="drop mobile"><summary aria-label="Menu" class="icon-btn">{ik("menu")}{ik("zamknij")}</summary>
<nav class="fly" aria-label="Menu główne"><div>{spis}</div><div>{kanaly}</div><a href="{zapisane}">{ik('zapisz')} Zapisane</a>
<a href="{esc(u('/o-nas/'))}">O redakcji</a><p>Subskrybuj w YouTube</p>{kanaly_sub()}</nav></details>
</div></div></header>'''


def stopka():
    kanaly = ''.join(f'<li><a href="{esc(u("/"+k+"/"))}">{kreska(k)}</a>'
                     f'<a href="https://www.youtube.com/{v["uchwyt"]}" aria-label="YouTube, {kanal(k)}">YouTube</a>'
                     f'<a href="{esc(v["facebook"])}" aria-label="Facebook, {kanal(k)}">Facebook</a></li>'
                     for k, v in DZIALY.items())
    return f'''<footer class="footer"><div class="wrap"><div class="foot-grid">
<div>{logo()}<p>Fakty, historia i nauka.<br>Filmy, artykuły i ich źródła.</p></div>
<nav aria-label="Więcej w serwisie">
<a href="{esc(u('/filmy/'))}">Wszystkie filmy</a><a href="{esc(u('/rolki/'))}">Rolki</a>
<a href="{esc(u('/artykuly/'))}">Artykuły</a><a href="{esc(u('/zapisane/'))}">Zapisane</a></nav>
<ul>{kanaly}</ul></div>
<div class="foot-fine"><a href="{esc(u('/o-nas/'))}">O redakcji</a>
<a href="mailto:kontakt@krotko.co">kontakt@krotko.co</a>
<a href="{esc(u('/prywatnosc/'))}">Prywatność</a>
<a href="{esc(u('/rss.xml'))}">{ik('rss')} RSS</a><a href="{esc(u('/sitemap.xml'))}">Mapa strony</a>
<a href="#tresc">Na górę {ik('dalej')}</a></div>
</div></footer>
<dialog id="finder" aria-labelledby="finder-title">
<div class="find-top"><h2 id="finder-title">Szukaj w Krótko</h2><button class="icon-btn" type="button" aria-label="Zamknij wyszukiwarkę" data-close>{ik('zamknij')}</button></div>
<form role="search" action="{esc(u('/szukaj/'))}" method="get">
<label for="fraza" class="sr">Temat, tytuł lub słowa z filmu</label>
<div class="find-field">{ik('szukaj')}<input id="fraza" type="search" name="q" autocomplete="off" placeholder="Wpisz temat lub słowa z filmu" maxlength="160" autofocus>
<button class="round" type="submit" aria-label="Pokaż wszystkie wyniki">{ik('dalej')}</button></div></form>
<p class="find-state" role="status"></p><ul class="find-list"></ul><a class="find-all next" href="{esc(u('/szukaj/'))}">Przeglądaj katalog {ik('dalej')}</a>
</dialog><div class="toast" role="status" aria-atomic="true"></div>'''


WARIANTY = {}


def warianty(katalog, filmy):
    """Rozmiar pośredni na ekrany mobilne. Jedyna kopia powstaje wewnątrz _site."""
    WARIANTY.clear()
    grafiki = {f'/media/{k}.webp': f'/mini/{k}.webp' for k in OBRAZY}
    grafiki.update({d['_min_d']: f'/mini/yt-{d["id"]}.webp' for d in filmy
                    if d['_min_d'] and d['_min'] != d['_min_d']})
    for path, cel in grafiki.items():
        w, h = rozmiar(path)
        docelowa = 928 if path.startswith('/media/') else 824
        if w < docelowa * 1.18 or w / h < 1:
            continue
        plik = katalog / cel.lstrip('/')
        plik.parent.mkdir(exist_ok=True, parents=True)
        with Image.open(STATIC / path.lstrip('/')) as im:
            im.thumbnail((docelowa, docelowa), Image.Resampling.LANCZOS)
            im.save(plik, 'WEBP', quality=81, method=4)
            WARIANTY[path] = cel, im.width


@lru_cache(maxsize=None)
def rozmiar(path):
    with Image.open(STATIC / path.lstrip('/')) as im:
        return im.size


def zdjecie(path, alt='', male='', sizes='', priorytet=False, klasa=''):
    if not path:
        return '<span class="fallback" aria-hidden="true">Krótko</span>'
    w, h = rozmiar(path)
    variants = ''
    if male and male != path:
        mw, _ = rozmiar(male)
        if mw < w:
            src = [f'{esc(u(male))} {mw}w']
            if path in WARIANTY:
                wariant, szer = WARIANTY[path]
                if mw < szer < w:
                    src.append(f'{esc(u(wariant))} {szer}w')
            src.append(f'{esc(u(path))} {w}w')
            variants = f' srcset="{", ".join(src)}" sizes="{esc(sizes or "100vw")}"'
    tryb = ' fetchpriority="high" loading="eager"' if priorytet else ' loading="lazy" decoding="async"'
    return f'<img class="{klasa}" src="{esc(u(path))}" alt="{esc(alt)}" width="{w}" height="{h}"{variants}{tryb}>'


def ilustracja(nazwa, alt='', sizes='', pilne=False):
    return zdjecie(f'/media/{nazwa}.webp', alt, f'/media/{nazwa}-sm.webp', sizes, pilne)


def podpis(zdjecia):
    dane = OBRAZY[zdjecia]
    autor = esc(dane.get('autor', ''))
    if dane.get('zrodlo'):
        autor = f'<a href="{esc(dane["zrodlo"])}" rel="noopener">{autor}</a>'
    if dane.get('licencja'):
        autor += f', <a href="{esc(dane["licencja_url"])}" rel="noopener">{esc(dane["licencja"])}</a>'
    return autor


def miniatura(d, sizes='(max-width: 650px) 90vw, (max-width: 1040px) 46vw, 330px', pilne=False):
    return zdjecie(d['_min_d'], '', d['_min'], sizes, pilne)


def data_html(d):
    return f'<time datetime="{esc(d["data"])}">{data_pl(d["data"], True, d["_wersja"])}</time>'


def zapisz(sciezka, nazwa, dlugi=False):
    napis = '<span>Zapisz</span>' if dlugi else ''
    klasa = 'action' if dlugi else 'icon-btn'
    return (f'<button type="button" data-save="{esc(sciezka)}" data-label="{esc(nazwa)}" '
            f'class="save js-only {klasa}" aria-pressed="false" aria-label="Zapisz, {esc(nazwa)}" '
            f'title="Zapisz na później">{ik("zapisz")}{napis}</button>')


def okruszki(pozycje):
    linki = ''.join(f'<li><a href="{esc(u(path))}">{esc(label)}</a>{ik("prawo")}</li>' for path, label in pozycje[:-1])
    return f'<nav class="crumbs" aria-label="Ścieżka"><ol>{linki}<li aria-current="page">{esc(pozycje[-1][1])}</li></ol></nav>'
