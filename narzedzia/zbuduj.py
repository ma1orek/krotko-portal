"""Buduje statyczny portal krotko.co do katalogu _site/.

Zmienne środowiskowe:
  BAZA   prefiks ścieżek dla podglądu (np. /krotko-portal na github.io); pusty dla krotko.co
"""
import json, os, re, shutil, sys
from datetime import datetime, timezone
from email.utils import format_datetime
from html import escape as esc
from wspolne import *

BAZA = os.environ.get('BAZA', '').rstrip('/')
PODGLAD = bool(BAZA)
OUT = KORZEN / '_site'
STATIC = KORZEN / 'static'
RED = KORZEN / 'redakcja'
sys.path.insert(0, str(RED))
from stories import A as HISTORIE  # artykuły redakcyjne z pierwszej wersji portalu

OBRAZY = json.loads((RED / 'obrazy.json').read_text('utf-8'))
KODY = json.loads((RED / 'kody.json').read_text('utf-8'))
TERAZ = datetime.now(timezone.utc)
MIESIACE = ['stycznia', 'lutego', 'marca', 'kwietnia', 'maja', 'czerwca', 'lipca', 'sierpnia',
            'września', 'października', 'listopada', 'grudnia']
WERSJA = TERAZ.strftime('%Y%m%d%H%M')


def u(p):
    return BAZA + p


def data(d):
    return datetime.fromisoformat(d.replace('Z', '+00:00'))


def data_pl(iso):
    d = data(iso).astimezone()
    return f'{d.day} {MIESIACE[d.month - 1]} {d.year}'


def liczba(n, jeden, kilka, wiele):
    if n == 1:
        return f'1 {jeden}'
    if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14):
        return f'{n} {kilka}'
    return f'{n} {wiele}'


# ---------- ikony ----------
IK = {
    'strzalka': '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 5l7 7-7 7" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    'play': '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5.5v13l11-6.5z" fill="currentColor"/></svg>',
    'yt': '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M21.6 7.2a2.5 2.5 0 0 0-1.8-1.8C18.2 5 12 5 12 5s-6.2 0-7.8.4A2.5 2.5 0 0 0 2.4 7.2 26 26 0 0 0 2 12a26 26 0 0 0 .4 4.8 2.5 2.5 0 0 0 1.8 1.8C5.8 19 12 19 12 19s6.2 0 7.8-.4a2.5 2.5 0 0 0 1.8-1.8A26 26 0 0 0 22 12a26 26 0 0 0-.4-4.8zM10 15V9l5.2 3z"/></svg>',
    'fb': '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M13.5 21v-7.5H16l.4-3h-2.9V8.6c0-.9.3-1.5 1.5-1.5h1.5V4.4c-.3 0-1.2-.1-2.2-.1-2.2 0-3.7 1.3-3.7 3.8v2.4H8.1v3h2.5V21z"/></svg>',
    'rss': '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M5 17.5A1.5 1.5 0 1 0 5 20.5 1.5 1.5 0 0 0 5 17.5zM4 10.5v2.6a6.9 6.9 0 0 1 6.9 6.9h2.6A9.5 9.5 0 0 0 4 10.5zm0-5.1V8a12 12 0 0 1 12 12h2.6A14.6 14.6 0 0 0 4 5.4z"/></svg>',
}


# ---------- marka ----------
def logo(dzial=None, tag='a'):
    pasek = f'<span class="pasek pasek-{dzial}"></span>' if dzial in DZIALY else ''
    return (f'<a class="logo" href="{u("/")}" aria-label="Krótko, strona główna">'
            f'<span class="plyta">Krótko</span>{pasek}</a>')


def plyta(dzial, wielkosc=''):
    """Napis „Krótko” na czarnej płycie z paskiem działu, ten sam co w logo."""
    pasek = f'<span class="pasek pasek-{dzial}"></span>' if dzial in DZIALY else ''
    return f'<span class="plyta-blok {wielkosc}"><span class="plyta">Krótko</span>{pasek}</span>'


HASLA = {
    'fakty': 'Sprawdzamy, zanim uwierzysz.',
    'historia': 'Jak żyło się przed zmianą.',
    'nauka': 'Wielkie pytania, krótkie odpowiedzi.',
}
ZALETY_DZIALU = {
    'fakty': ['Każdą liczbę porównujemy z dokumentem, ustawą albo danymi', 'Mówimy wprost, co się zgadza, a co nie', 'Linki do źródeł pod każdym filmem'],
    'historia': ['Daty, ceny i zegary z prawdziwych dokumentów', 'Codzienność zwykłych ludzi, nie tylko wielkie bitwy', 'Krótko, a z kontekstem, którego brakuje w podręczniku'],
    'nauka': ['Fizyka w słowach naukowców, takich jak prof. Andrzej Dragan', 'Bez wzorów na tablicy, z obrazem i przykładem', 'Pytania, o które wstyd było zapytać na lekcji'],
}
ZALETY = [
    ('fakty', 'Minuta zamiast godziny', 'Jeden temat i jedna odpowiedź. Bez długich wstępów i lania wody.'),
    ('historia', 'Źródła pod każdym filmem', 'Podajemy dokumenty, dane i badania, z których korzystamy. Sprawdzisz je w dwa kliknięcia.'),
    ('nauka', 'Nowe filmy od razu', 'Strona sama pobiera każdy nowy film z naszych kanałów i dokłada do niego artykuł.'),
    ('wszystkie', 'Za darmo i bez konta', 'Oglądasz od razu. Odtwarzacz YouTube włącza się dopiero, gdy klikniesz.'),
]


NAWIGACJA = [('fakty', 'Fakty'), ('historia', 'Historia'), ('nauka', 'Nauka'), ('filmy', 'Filmy')]


def naglowek(aktywny):
    li = ''.join(
        f'<a href="{u("/" + k + "/")}" class="nav-{k}{" jest" if k == aktywny else ""}"'
        f'{" aria-current=page" if k == aktywny else ""}>{n}</a>' for k, n in NAWIGACJA)
    kan = ''.join(
        f'<a href="https://www.youtube.com/{v["uchwyt"]}?sub_confirmation=1" rel="noopener" class="sub-{k}">'
        f'<span class="kw kw-{k}"></span><span><b>{v["nazwa"]} Krótko</b><small>{esc(HASLA[k])}</small></span></a>'
        for k, v in DZIALY.items())
    return (f'<a class="pomin" href="#tresc">Przejdź do treści</a>'
            f'<header class="gora"><div class="gora-w">{logo(aktywny if aktywny in DZIALY else None)}'
            f'<nav aria-label="Działy">{li}</nav>'
            f'<details class="sub"><summary>{IK["yt"]}<span>Subskrybuj</span></summary>'
            f'<div class="sub-lista"><p>Wybierz kanał na YouTube</p>{kan}</div></details></div></header>')


def stopka():
    kan = ''.join(
        f'<li><span class="kw kw-{k}"></span>{v["nazwa"]} Krótko '
        f'<a href="https://www.youtube.com/{v["uchwyt"]}" rel="noopener">YouTube</a> '
        f'<a href="{v["facebook"]}" rel="noopener">Facebook</a></li>' for k, v in DZIALY.items())
    return (f'<footer class="dol"><div class="dol-w"><div>{logo()}'
            f'<p>Krótkie filmy i artykuły, które sprawdzają fakty, historię i naukę. Przy każdym tekście podajemy źródła.</p></div>'
            f'<ul class="kanaly">{kan}</ul>'
            f'<ul class="linki"><li><a href="{u("/o-nas/")}">O redakcji</a></li><li><a href="{u("/prywatnosc/")}">Prywatność</a></li>'
            f'<li><a href="{u("/rss.xml")}">Kanał RSS</a></li><li><a href="{u("/sitemap.xml")}">Mapa strony</a></li></ul>'
            f'</div></footer>')


def strona(sciezka, tytul, opis, tresc, aktywny=None, obraz=None, typ='website', jsonld=None, jezyk='pl',
           tytul_pelny=False, klasa=''):
    kanon = ADRES + sciezka
    pelny = tytul if tytul_pelny else f'{tytul} | Krótko'
    obraz = obraz or ADRES + '/media/krotko-og.png'
    ld = ''.join(f'<script type="application/ld+json">{json.dumps(j, ensure_ascii=False)}</script>' for j in (jsonld or []))
    akcent = f' dz-{aktywny}' if aktywny in DZIALY else ''
    h = f'''<!doctype html>
<html lang="{jezyk}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(pelny)}</title>
<meta name="description" content="{esc(opis[:300])}">
<link rel="canonical" href="{kanon}">
{'<meta name="robots" content="noindex">' if PODGLAD else ''}
<meta property="og:site_name" content="Krótko">
<meta property="og:type" content="{typ}">
<meta property="og:title" content="{esc(tytul)}">
<meta property="og:description" content="{esc(opis[:300])}">
<meta property="og:url" content="{kanon}">
<meta property="og:image" content="{obraz}">
<meta property="og:locale" content="{'pl_PL' if jezyk == 'pl' else 'en_US'}">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#000000">
<link rel="icon" href="{u('/media/favicon.svg')}" type="image/svg+xml">
<link rel="alternate" type="application/rss+xml" title="Krótko" href="{u('/rss.xml')}">
<link rel="preload" href="{u('/font/manrope-latin-ext-wght-normal.woff2')}" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{u('/styl.css')}?v={WERSJA}">
{ld}
</head>
<body class="{klasa}{akcent}">
{naglowek(aktywny)}
<main id="tresc">{tresc}</main>
{stopka()}
<script src="{u('/krotko.js')}?v={WERSJA}" defer></script>
</body>
</html>
'''
    cel = OUT / sciezka.lstrip('/')
    if sciezka.endswith('/'):
        cel = cel / 'index.html'
    cel.parent.mkdir(parents=True, exist_ok=True)
    cel.write_text(bez_pauz(h), 'utf-8')
    MAPA.append((kanon, None))


MAPA = []


def bez_pauz(t):
    """Pauzy i półpauzy z opisów YouTube zamieniamy na zwykły dywiz (zasada redakcji)."""
    return t.replace('\u2014', '-').replace('\u2013', '-')


# ---------- dane ----------
def dane():
    filmy = [d for d in wczytaj_filmy().values() if not d.get('ukryty') and d.get('dzial') in DZIALY]
    for d in filmy:
        d['tytul'] = re.sub(r'\s*#[\wąćęłńóśźżĄĆĘŁŃÓŚŹŻ]+', '', d['tytul']).strip() or d['tytul']
        d['url'] = f"/{d['dzial']}/{d['slug']}/"
        d['_data'] = data(d['data'])
        np = NAPISY / f"{d['id']}.txt"
        d['_napisy'] = np.read_text('utf-8').strip() if np.exists() else ''
        md = ARTYKULY / f"{d['id']}.md"
        d['_md'] = md.read_text('utf-8-sig') if md.exists() else ''
        tresc, rozdz, zrodla, uwagi = rozbierz_opis(d.get('opis', ''))
        d['_tresc'], d['_rozdzialy'], d['_zrodla'], d['_uwagi'] = tresc, rozdz, zrodla, uwagi
        d['_lead'] = tresc[0] if tresc else ''
        d['_min'] = (f"/yt/{d['id']}.webp") if (MINIATURY / f"{d['id']}.webp").exists() else ''
        d['_min_d'] = (f"/yt/{d['id']}-d.webp") if (MINIATURY / f"{d['id']}-d.webp").exists() else d['_min']
    filmy.sort(key=lambda d: d['_data'], reverse=True)
    return filmy


def miniatura_url(d, duza=False):
    p = d['_min_d'] if duza else d['_min']
    return u(p) if p else f"https://i.ytimg.com/vi/{d['id']}/hqdefault.jpg"


def opis_krotki(d, n=180):
    t = d['_lead'] or d['_napisy'][:400] or d['tytul']
    t = re.sub(r'\s+', ' ', t).strip()
    if len(t) > n:
        t = t[:n].rsplit(' ', 1)[0].rstrip(',;:') + '…'
    return t


def nazwa(dzial):
    return DZIALY[dzial]['nazwa']


# ---------- karty ----------
def wysw_txt(n):
    n = n or 0
    if n < 1000:
        return ''
    if n < 1_000_000:
        v = n / 1000
        s = f'{v:.1f}'.replace('.', ',') if v < 10 else f'{round(v)}'
        return f'{s.replace(",0", "")} tys. wyświetleń'
    return f'{n / 1_000_000:.1f}'.replace('.', ',').replace(',0', '') + ' mln wyświetleń'


def top(lista, n):
    return sorted(lista, key=lambda d: d.get('wyswietlenia', 0), reverse=True)[:n]


def karta_film(d, klasa=''):
    czas = f'<span class="czas">{czas_txt(d["czas"])}</span>' if d.get('czas') else ''
    jez = '<span class="jez" title="Film po angielsku">EN</span>' if d.get('jezyk') == 'en' else ''
    w = wysw_txt(d.get('wyswietlenia'))
    return (f'<a class="karta film {klasa}" href="{u(d["url"])}" data-typ="film" data-szukaj="{esc(d["tytul"].lower())}">'
            f'<span class="kadr"><img src="{miniatura_url(d, "duza" in klasa)}" alt="" loading="lazy" width="640" height="360">{czas}{jez}'
            f'<span class="graj">{IK["play"]}</span></span>'
            f'<span class="meta"><span class="dz dz-{d["dzial"]}">{nazwa(d["dzial"])}</span>'
            f'<time datetime="{d["data"][:10]}">{data_pl(d["data"])}</time>{f"<span>{w}</span>" if w else ""}</span>'
            f'<span class="tytul">{esc(d["tytul"])}</span></a>')


def karta_rolka(d, klasa=''):
    jez = '<span class="jez" title="Rolka po angielsku">EN</span>' if d.get('jezyk') == 'en' else ''
    w = wysw_txt(d.get('wyswietlenia'))
    return (f'<a class="karta rolka {klasa}" href="{u(d["url"])}" data-typ="rolka" data-szukaj="{esc(d["tytul"].lower())}">'
            f'<span class="kadr"><img src="{miniatura_url(d)}" alt="" loading="lazy" width="405" height="720">{jez}'
            f'<span class="pasek pasek-{d["dzial"]}"></span>'
            f'<span class="na-kadrze">{f"<small>{w}</small>" if w else ""}<span class="tytul">{esc(d["tytul"])}</span></span></span></a>')


def karta(d, klasa=''):
    return karta_rolka(d, klasa) if d['typ'] == 'rolka' else karta_film(d, klasa)


def wiersz(d):
    return (f'<a class="wiersz" href="{u(d["url"])}"><span class="kadr {d["typ"]}"><img src="{miniatura_url(d)}" alt="" loading="lazy"></span>'
            f'<span><span class="meta"><span class="dz dz-{d["dzial"]}">{nazwa(d["dzial"])}</span>'
            f'<span>{"Rolka" if d["typ"] == "rolka" else "Film"}</span></span>'
            f'<span class="tytul">{esc(d["tytul"])}</span></span></a>')


def karta_historii(a):
    return (f'<a class="karta tekst" href="{u(a.url)}"><span class="kadr"><img src="{u("/media/" + a.image + "-sm.webp")}" alt="" loading="lazy"></span>'
            f'<span class="meta"><span class="dz dz-{a.section}">{nazwa(a.section)}</span><span>Artykuł</span></span>'
            f'<span class="tytul">{esc(a.title)}</span><span class="zajawka">{esc(a.deck)}</span></a>')


# ---------- markdown ----------
def inline(t):
    t = esc(t, quote=False)
    t = re.sub(r'\[([^\]]+)\]\((https?://[^)\s]+)\)', lambda m: f'<a href="{m.group(2)}" rel="noopener">{m.group(1)}</a>', t)
    t = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', t)
    t = re.sub(r'(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])', r'<em>\1</em>', t)
    return t


def markdown(md, pomin_h1=True):
    out, akapit, lista = [], [], []

    def zamknij():
        if akapit:
            out.append('<p>' + inline(' '.join(akapit)) + '</p>')
            akapit.clear()
        if lista:
            out.append('<ul>' + ''.join(f'<li>{inline(x)}</li>' for x in lista) + '</ul>')
            lista.clear()

    for l in md.replace('\r', '').split('\n'):
        s = l.strip()
        if not s:
            zamknij()
            continue
        if s.startswith('# '):
            zamknij()
            if not pomin_h1:
                out.append(f'<h2>{inline(s[2:])}</h2>')
            continue
        if s.startswith('### '):
            zamknij(); out.append(f'<h3>{inline(s[4:])}</h3>'); continue
        if s.startswith('## '):
            zamknij(); out.append(f'<h2>{inline(s[3:])}</h2>'); continue
        if re.match(r'^[-*] ', s):
            if akapit:
                out.append('<p>' + inline(' '.join(akapit)) + '</p>'); akapit.clear()
            lista.append(s[2:]); continue
        if s.startswith('> '):
            zamknij(); out.append(f'<blockquote>{inline(s[2:])}</blockquote>'); continue
        if lista:
            zamknij()
        akapit.append(s)
    zamknij()
    return '\n'.join(out)


def md_bez_zrodel(md):
    """Dzieli artykuł na treść i sekcję źródeł (jeśli ją ma)."""
    m = re.search(r'(?m)^##\s+(Źródła|Źródło|Sources)\s*$', md)
    if not m:
        return md, ''
    return md[:m.start()], md[m.end():]


# ---------- strona filmu ----------
def odtwarzacz(d):
    pion = d['typ'] == 'rolka'
    en = d.get('jezyk') == 'en'
    return (f'<div class="odtwarzacz {"pion" if pion else "poziom"}">'
            f'<button type="button" class="wlacz" data-yt="{d["id"]}" aria-label="{"Play" if en else "Odtwórz"}: {esc(d["tytul"])}">'
            f'<img src="{miniatura_url(d, duza=not pion)}" alt="" width="{405 if pion else 1280}" height="{720 if pion else 720}">'
            f'<span class="guzik">{IK["play"]}<span class="pasek pasek-{d["dzial"]}"></span></span></button>'
            f'<p class="zgoda">{"The YouTube player (privacy-enhanced mode) loads after you click." if en else "Odtwarzacz YouTube w trybie zwiększonej prywatności ładuje się dopiero po kliknięciu."}</p></div>')


def strona_filmu(d, filmy):
    en = d.get('jezyk') == 'en'
    T = (lambda pl, ang: ang if en else pl)
    yt = f'https://www.youtube.com/{"shorts/" if d["typ"] == "rolka" else "watch?v="}{d["id"]}'
    czesci = []
    zrodla_html = ''
    if d['_md']:
        tresc_md, zr_md = md_bez_zrodel(d['_md'])
        czesci.append(f'<div class="tekst">{markdown(tresc_md)}</div>')
        if zr_md.strip():
            zrodla_html = markdown(zr_md)
    else:
        if d['_lead']:
            czesci.append(f'<p class="lead">{esc(d["_lead"])}</p>')
        reszta = d['_tresc'][1:]
        if reszta:
            czesci.append('<div class="tekst">' + ''.join(f'<p>{esc(p)}</p>' for p in reszta) + '</div>')
    if d['_rozdzialy']:
        def sek(c):
            p = [int(x) for x in c.split(':')]
            return sum(v * 60 ** i for i, v in enumerate(reversed(p)))
        czesci.append(f'<h2>{T("Rozdziały", "Chapters")}</h2><ol class="rozdzialy">' + ''.join(
            f'<li><a href="https://www.youtube.com/watch?v={d["id"]}&amp;t={sek(c)}s" rel="noopener"><span>{c}</span>{esc(t)}</a></li>'
            for c, t in d['_rozdzialy']) + '</ol>')
    if d['_napisy']:
        ak = akapity(d['_napisy'])
        widoczne, reszta = (ak, []) if len(ak) <= 4 or d['_md'] else (ak[:3], ak[3:])
        zapis = ''.join(f'<p>{esc(p)}</p>' for p in widoczne)
        if d['_md']:
            czesci.append(f'<details class="zapis"><summary>{T("Pełny zapis filmu", "Full transcript")}</summary>{zapis}</details>')
        else:
            if reszta:
                zapis += (f'<details class="zapis-dalej"><summary>{T("Pokaż cały zapis", "Show full transcript")}</summary>'
                          + ''.join(f'<p>{esc(p)}</p>' for p in reszta) + '</details>')
            czesci.append(f'<h2>{T("Co mówimy w filmie", "What the video says")}</h2><div class="tekst zapis-tekst">{zapis}</div>')
    if not zrodla_html and d['_zrodla']:
        zrodla_html = '<ul>' + ''.join(
            (f'<li><a href="{esc(url)}" rel="noopener">{esc(et)}</a></li>' if url else f'<li>{esc(et)}</li>')
            for et, url in d['_zrodla']) + '</ul>'
    if zrodla_html:
        czesci.append(f'<section class="zrodla"><h2>{T("Źródła", "Sources")}</h2>{zrodla_html}</section>')
    if d['_uwagi']:
        czesci.append('<p class="uwaga">' + esc(' '.join(d['_uwagi'])) + '</p>')
    powiazane_hist = [a for a in HISTORIE if d['id'] in (KODY['kody'].get(a.short), KODY['kody'].get(a.long))]
    for a in powiazane_hist:
        czesci.append(f'<p class="dalej">Szerzej w artykule: <a href="{u(a.url)}">{esc(a.title)}</a></p>')

    k = DZIALY[d['dzial']]
    akcje = (f'<div class="akcje"><a class="guz" href="{yt}" rel="noopener">{IK["yt"]}{T("Obejrzyj na YouTube", "Watch on YouTube")}</a>'
             f'<a class="guz jasny" href="https://www.youtube.com/{k["uchwyt"]}?sub_confirmation=1" rel="noopener">'
             f'{T("Subskrybuj", "Subscribe to")} {k["nazwa"]} Krótko</a></div>')

    inne = [x for x in filmy if x['dzial'] == d['dzial'] and x['id'] != d['id']]
    i = filmy.index(d)
    nowsze = [x for x in filmy[:i] if x['dzial'] == d['dzial']]
    starsze = [x for x in filmy[i + 1:] if x['dzial'] == d['dzial']]
    sasiedzi = (starsze[:3] + nowsze[-3:])[:6] if len(starsze) >= 3 else (starsze + nowsze[::-1])[:6]
    boczne = ''.join(wiersz(x) for x in sasiedzi)

    meta = (f'<div class="meta-art"><a class="dz dz-{d["dzial"]}" href="{u("/" + d["dzial"] + "/")}">{k["nazwa"]} Krótko</a>'
            f'<span>{T("Rolka" if d["typ"] == "rolka" else "Film", "Short" if d["typ"] == "rolka" else "Video")}</span>'
            f'<time datetime="{d["data"]}">{data_pl(d["data"])}</time>'
            + (f'<span>{czas_txt(d["czas"])}</span>' if d.get('czas') else '') + '</div>')
    tresc = (f'<article class="art-strona {"art-rolka" if d["typ"] == "rolka" else "art-film"}" lang="{d.get("jezyk", "pl")}">'
             f'<section class="kino dz-{d["dzial"]}"><div class="kino-w">{odtwarzacz(d)}'
             f'<header class="kino-opis">{meta}<h1>{esc(d["tytul"])}</h1>{akcje}</header></div></section>'
             f'<div class="art-w"><div class="art"><div class="art-tresc">{"".join(czesci)}</div></div>'
             f'<aside class="bok"><h2>Więcej: {k["nazwa"]} Krótko</h2>{boczne}'
             f'<a class="wszystkie" href="{u("/" + d["dzial"] + "/")}">Wszystkie filmy i rolki działu</a></aside></div></article>'
             + koncowka(d['dzial']))

    opis = opis_krotki(d, 200)
    obraz = ADRES + (d['_min_d'] or d['_min']) if d['_min'] else f"https://i.ytimg.com/vi/{d['id']}/hqdefault.jpg"
    wideo = {'@type': 'VideoObject', 'name': d['tytul'], 'description': opis or d['tytul'],
             'thumbnailUrl': [obraz, f"https://i.ytimg.com/vi/{d['id']}/hqdefault.jpg"],
             'uploadDate': d['data'], 'embedUrl': f"https://www.youtube-nocookie.com/embed/{d['id']}",
             'contentUrl': yt, 'inLanguage': d.get('jezyk', 'pl'),
             'publisher': {'@type': 'Organization', 'name': 'Krótko', 'url': ADRES}}
    if d.get('czas'):
        wideo['duration'] = czas_iso(d['czas'])
    if d['_napisy']:
        wideo['transcript'] = d['_napisy'][:5000]
    art = {'@context': 'https://schema.org', '@type': 'Article', 'headline': d['tytul'][:110],
           'description': opis, 'image': [obraz], 'datePublished': d['data'],
           'dateModified': d.get('zmiana', d['data']), 'inLanguage': d.get('jezyk', 'pl'),
           'mainEntityOfPage': ADRES + d['url'],
           'author': {'@type': 'Organization', 'name': f'{k["nazwa"]} Krótko', 'url': f'https://www.youtube.com/{k["uchwyt"]}'},
           'publisher': {'@type': 'Organization', 'name': 'Krótko', 'url': ADRES,
                         'logo': {'@type': 'ImageObject', 'url': ADRES + '/media/krotko-logo.png'}},
           'video': wideo}
    okruchy = {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': 1, 'name': 'Krótko', 'item': ADRES + '/'},
        {'@type': 'ListItem', 'position': 2, 'name': f'{k["nazwa"]} Krótko', 'item': f'{ADRES}/{d["dzial"]}/'},
        {'@type': 'ListItem', 'position': 3, 'name': d['tytul'], 'item': ADRES + d['url']}]}
    strona(d['url'], d['tytul'], opis, tresc, d['dzial'], obraz, 'article', [art, okruchy], d.get('jezyk', 'pl'))


# ---------- artykuły redakcyjne ----------
def strona_historii(a, po_id):
    o = OBRAZY.get(a.image, {})
    autor = esc(o.get('autor', ''))
    if o.get('zrodlo'):
        autor = f'<a href="{esc(o["zrodlo"])}" rel="noopener">{autor}</a>'
    if o.get('licencja'):
        autor += f', <a href="{esc(o["licencja_url"])}" rel="noopener">{esc(o["licencja"])}</a>'
    cialo = []
    for blok in a.story.split('\n\n'):
        for l in blok.split('\n'):
            l = l.strip()
            if not l or l.startswith('@'):
                continue
            cialo.append(f'<h2>{esc(l[1:])}</h2>' if l.startswith('#') else f'<p>{esc(l)}</p>')
    zr = '<ul>' + ''.join(f'<li><a href="{esc(url)}" rel="noopener">{esc(w)}: {esc(t)}</a></li>' for w, t, url in a.sources) + '</ul>'
    filmy = [po_id[KODY['kody'][k]] for k in (a.short, a.long) if k and KODY['kody'].get(k) in po_id]
    pow = ''
    if filmy:
        pow = '<section class="do-filmu"><h2>Filmy do tego artykułu</h2><div class="siatka-mala">' + ''.join(wiersz(f) for f in filmy) + '</div></section>'
    tresc = (f'<div class="art-w art-tekst"><article class="art"><header class="art-g">'
             f'<div class="meta-art"><a class="dz dz-{a.section}" href="{u("/" + a.section + "/")}">{nazwa(a.section)} Krótko</a><span>Artykuł</span></div>'
             f'<h1>{esc(a.title)}</h1><p class="lead">{esc(a.deck)}</p></header>'
             f'<figure class="foto"><img src="{u("/media/" + a.image + ".webp")}" alt="{esc(o.get("alt", ""))}" width="1600" height="900">'
             f'<figcaption>{esc(o.get("alt", ""))}. {autor}</figcaption></figure>'
             f'<div class="art-tresc"><div class="tekst">{"".join(cialo)}</div>{pow}'
             f'<section class="zrodla"><h2>Źródła</h2>{zr}</section></div></article>'
             f'<aside class="bok"><h2>Więcej: {nazwa(a.section)} Krótko</h2>'
             + ''.join(wiersz(x) for x in [f for f in po_id.values() if f['dzial'] == a.section][:6])
             + f'<a class="wszystkie" href="{u("/" + a.section + "/")}">Wszystkie filmy i rolki działu</a></aside></div>')
    ld = {'@context': 'https://schema.org', '@type': 'Article', 'headline': a.title, 'description': a.deck,
          'image': [ADRES + '/media/' + a.image + '.webp'], 'datePublished': '2026-12-17T12:00:00+01:00',
          'inLanguage': 'pl', 'mainEntityOfPage': ADRES + a.url,
          'author': {'@type': 'Organization', 'name': f'{nazwa(a.section)} Krótko'},
          'publisher': {'@type': 'Organization', 'name': 'Krótko', 'url': ADRES}}
    strona(a.url, a.title, a.deck, tresc, a.section, ADRES + '/media/' + a.image + '.webp', 'article', [ld])


# ---------- działy ----------
def filtry():
    return ('<div class="filtry" role="group" aria-label="Pokaż">'
            '<button type="button" data-filtr="wszystko" aria-pressed="true">Wszystko</button>'
            '<button type="button" data-filtr="film" aria-pressed="false">Filmy</button>'
            '<button type="button" data-filtr="rolka" aria-pressed="false">Rolki</button></div>')


def strona_dzialu(dzial, filmy):
    k = DZIALY[dzial]
    moje = [d for d in filmy if d['dzial'] == dzial]
    dl = [d for d in moje if d['typ'] == 'film']
    ro = [d for d in moje if d['typ'] == 'rolka']
    hist = [a for a in HISTORIE if a.section == dzial]
    licz = f'{liczba(len(dl), "film", "filmy", "filmów")} i {liczba(len(ro), "rolka", "rolki", "rolek")}'
    tlo = (top(dl, 1) or top(ro, 1) or [None])[0]
    obraz = f' style="--tlo:url({miniatura_url(tlo, True)})"' if tlo else ''
    naj = moje[0] if moje else None
    glowa = (f'<section class="dzial-hero"{obraz}><div class="w dzial-hero-w">'
             f'<h1 class="lockup"><span class="slowo">{k["nazwa"]}</span>{plyta(dzial, "duza")}</h1>'
             f'<p class="haslo">{esc(HASLA[dzial])}</p><p class="opis-dzialu">{esc(k["opis"])}</p>'
             f'<ul class="zalety">{"".join(f"<li>{esc(z)}</li>" for z in ZALETY_DZIALU[dzial])}</ul>'
             f'<div class="akcje"><a class="guz guz-dzial" href="https://www.youtube.com/{k["uchwyt"]}?sub_confirmation=1" rel="noopener">{IK["yt"]}Subskrybuj {k["nazwa"]} Krótko</a>'
             + (f'<a class="guz guz-obrys" href="{u(naj["url"])}">{IK["play"]}Obejrzyj najnowszy</a>' if naj else '')
             + f'</div><p class="licznik">{licz}. Nowe pojawiają się tu same, zaraz po publikacji na YouTube.</p></div></section>')
    bloki = []
    hity = top([d for d in moje if d.get('wyswietlenia')], 4)
    if len(hity) >= 4:
        bloki.append(f'<section class="blok hity-dzialu"><div class="blok-g"><h2 class="tyt-bloku">Najchętniej oglądane</h2></div>'
                     f'<ol class="ranking">{"".join(f"<li>{karta(d)}</li>" for d in hity)}</ol></section>')
    if dl:
        bloki.append(f'<section class="blok" data-blok="film"><div class="blok-g"><h2 class="tyt-bloku">Filmy</h2><p>Dłuższe historie, rozdział po rozdziale.</p></div><div class="siatka-filmy">{"".join(karta_film(d) for d in dl)}</div></section>')
    if ro:
        bloki.append(f'<section class="blok" data-blok="rolka"><div class="blok-g"><h2 class="tyt-bloku">Rolki</h2><p>Jeden temat, około minuty.</p></div><div class="siatka-rolki">{"".join(karta_rolka(d) for d in ro)}</div></section>')
    if not moje:
        bloki.append('<p class="pusto">Pierwsze filmy tego działu pojawią się tu zaraz po publikacji na YouTube.</p>')
    if hist:
        bloki.append(f'<section class="blok" data-blok="tekst"><div class="blok-g"><h2 class="tyt-bloku">Artykuły</h2><p>Dłużej i z grafikami, dla tych, którzy wolą czytać.</p></div><div class="siatka-teksty">{"".join(karta_historii(a) for a in hist)}</div></section>')
    tresc = glowa + f'<div class="w dzial-tresc">{filtry() if dl and ro else ""}{"".join(bloki)}</div>' + koncowka(dzial)
    lista = {'@context': 'https://schema.org', '@type': 'CollectionPage', 'name': f'{k["nazwa"]} Krótko',
             'description': k['opis'], 'url': f'{ADRES}/{dzial}/',
             'mainEntity': {'@type': 'ItemList', 'itemListElement': [
                 {'@type': 'ListItem', 'position': i + 1, 'url': ADRES + d['url']} for i, d in enumerate(moje[:100])]}}
    strona(f'/{dzial}/', f'{k["nazwa"]} Krótko: filmy, rolki i artykuły', k['opis'], tresc, dzial,
           obraz=(ADRES + (tlo['_min_d'] or tlo['_min'])) if tlo and tlo['_min'] else None, jsonld=[lista], tytul_pelny=True)


def strona_wszystkich(filmy):
    dl = [d for d in filmy if d['typ'] == 'film']
    ro = [d for d in filmy if d['typ'] == 'rolka']
    tresc = (f'<section class="dzial-g"><div class="w"><h1 class="lockup"><span class="slowo">Wszystkie filmy</span>{plyta("wszystkie", "duza")}</h1>'
             f'<p class="opis-dzialu">Filmy i rolki z kanałów Fakty Krótko, Historia Krótko i Nauka Krótko, od najnowszych. Każdy ma swój artykuł ze źródłami.</p>'
             f'<p class="licznik">{liczba(len(dl), "film", "filmy", "filmów")} i {liczba(len(ro), "rolka", "rolki", "rolek")}.</p>'
             f'<label class="szukaj"><span>Szukaj w tytułach</span><input type="search" id="szukaj" placeholder="np. czarna dziura, Konstytucja, PRL" autocomplete="off"></label></div></section>'
             f'<div class="w">{filtry()}'
             f'<section class="blok" data-blok="film"><h2 class="tyt-bloku">Filmy</h2><div class="siatka-filmy">{"".join(karta_film(d) for d in dl)}</div></section>'
             f'<section class="blok" data-blok="rolka"><h2 class="tyt-bloku">Rolki</h2><div class="siatka-rolki">{"".join(karta_rolka(d) for d in ro)}</div></section>'
             f'<p class="pusto" id="brak" hidden>Nic nie pasuje do tego hasła. Spróbuj krótszego słowa.</p></div>')
    strona('/filmy/', 'Wszystkie filmy i rolki', 'Filmy i rolki z kanałów Fakty Krótko, Historia Krótko i Nauka Krótko, z artykułami i źródłami.', tresc, 'filmy')


def pytanie(t):
    return '?' in t and not t[:t.index('?')].isupper()


def koncowka(dzial=None):
    if dzial:
        k = DZIALY[dzial]
        przyciski = (f'<a class="guz guz-dzial" href="https://www.youtube.com/{k["uchwyt"]}?sub_confirmation=1" rel="noopener">{IK["yt"]}Subskrybuj {k["nazwa"]} Krótko</a>'
                     f'<a class="guz guz-obrys" href="{k["facebook"]}" rel="noopener">{IK["fb"]}Obserwuj na Facebooku</a>')
    else:
        przyciski = ''.join(
            f'<a class="guz guz-k guz-{dz}" href="https://www.youtube.com/{v["uchwyt"]}?sub_confirmation=1" rel="noopener">{IK["yt"]}{v["nazwa"]} Krótko</a>'
            for dz, v in DZIALY.items())
    return (f'<section class="koniec{" dz-" + dzial if dzial else ""}"><div class="w koniec-w">'
            f'<h2>Jutro kolejne pytanie.<br>Obejrzyj je pierwszy.</h2>'
            f'<p>Subskrypcja jest darmowa. YouTube da znać, gdy wyjdzie nowy film, a tutaj od razu pojawi się do niego artykuł.</p>'
            f'<div class="akcje">{przyciski}</div></div></section>')


def strona_glowna(filmy):
    pl = [d for d in filmy if d.get('jezyk') == 'pl']
    dl = [d for d in pl if d['typ'] == 'film'] or [d for d in filmy if d['typ'] == 'film']
    rolki = [d for d in pl if d['typ'] == 'rolka']
    naj = dl[0] if dl else filmy[0]
    slajdy = []
    for d in top([x for x in rolki if x['_min']], 6) + [x for x in rolki if x['_min']][:8]:
        if d not in slajdy:
            slajdy.append(d)
    slajdy = slajdy[:11]
    n = len(slajdy)
    def poz(i):
        o = i if i <= n // 2 else i - n
        return f'--o:{o};--a:{min(abs(o), 4)}'
    karuzela = ''.join(
        f'<a class="slajd{" jest" if i == 0 else ""}" href="{u(d["url"])}" style="{poz(i)}" data-i="{i}">'
        f'<img src="{miniatura_url(d)}" alt="" width="405" height="720"{" fetchpriority=high" if i == 0 else " loading=lazy"}>'
        f'<span class="pasek pasek-{d["dzial"]}"></span><span class="graj">{IK["play"]}</span>'
        f'<span class="na-kadrze">'
        f'<small>{nazwa(d["dzial"])} Krótko{(", " + wysw_txt(d.get("wyswietlenia"))) if wysw_txt(d.get("wyswietlenia")) else ""}</small>'
        f'<span class="tytul">{esc(d["tytul"])}</span></span></a>' for i, d in enumerate(slajdy))
    kropki = ''.join('<i class="jest"></i>' if i == 0 else '<i></i>' for i in range(n))
    blask = ''.join(f'<img src="{miniatura_url(d)}" alt=""{" class=jest" if i == 0 else ""} loading="lazy">' for i, d in enumerate(slajdy))
    pyt = []
    for d in [x for x in rolki if pytanie(x['tytul'])][:4] + top([x for x in rolki if pytanie(x['tytul'])], 6):
        if d not in pyt:
            pyt.append(d)
    pyt = pyt[:8]
    pytania = ''.join(f'<a href="{u(d["url"])}" class="{"jest" if i == 0 else ""}"><span class="kw kw-{d["dzial"]}"></span>{esc(d["tytul"])}</a>'
                      for i, d in enumerate(pyt))
    drzwi = ''
    for dz, k in DZIALY.items():
        moje = [d for d in filmy if d['dzial'] == dz]
        if not moje:
            continue
        t = (top([d for d in moje if d['typ'] == 'film'], 1) or top(moje, 1))[0]
        drzwi += (f'<a class="drzwi-{dz}" href="{u("/" + dz + "/")}" style="--tlo:url({miniatura_url(t, True)})">'
                  f'<span class="pasek pasek-{dz}"></span><span class="drzwi-n">{k["nazwa"]} {plyta(dz)}</span>'
                  f'<span class="drzwi-h">{esc(HASLA[dz])}</span>'
                  f'<span class="drzwi-l">{liczba(len(moje), "film", "filmy", "filmów")}</span></a>')
    wszystkie_w = sum(d.get('wyswietlenia', 0) for d in filmy)
    hero = (f'<section class="hero"><div class="hero-blask" aria-hidden="true">{blask}</div>'
            f'<div class="w hero-w"><div class="hero-tekst">'
            f'<h1 class="hero-h"><span>Wiesz więcej</span><span>w minutę.</span></h1>'
            f'<p class="hero-p">Fakty, historia i nauka w krótkich filmach. Do każdego dostajesz artykuł ze źródłami, więc sprawdzisz wszystko sam.</p>'
            f'<div class="pytania" aria-label="Pytania z najnowszych filmów"><div class="pytania-okno">{pytania}</div></div>'
            f'<div class="hero-cta"><a class="guz guz-bialy" href="{u(naj["url"])}">{IK["play"]}Obejrzyj najnowszy film</a>'
            f'<a class="guz guz-obrys" href="#dzialy">Wybierz dział</a></div>'
            + (f'<p class="hero-dowod">{wysw_txt(wszystkie_w).replace(" wyświetleń", "")} wyświetleń na trzech kanałach</p>' if wszystkie_w >= 1000 else '')
            + f'</div><div class="karuzela" aria-label="Najchętniej oglądane rolki"><div class="karuzela-scena">{karuzela}</div>'
            f'<div class="karuzela-ster"><button type="button" class="wstecz" aria-label="Poprzednia rolka">{IK["strzalka"]}</button>'
            f'<span class="kropki">{kropki}</span>'
            f'<button type="button" class="dalej-k" aria-label="Następna rolka">{IK["strzalka"]}</button></div></div></div>'
            f'<nav class="drzwi" id="dzialy" aria-label="Działy">{drzwi}</nav></section>')

    dalej = [d for d in dl if d is not naj][:3]
    czas_span = f'<span>{czas_txt(naj["czas"])}</span>' if naj.get('czas') else ''
    pokaz = (f'<section class="pokaz"><div class="w"><div class="blok-g"><h2 class="tyt-bloku">Najnowszy film</h2>'
             f'<a class="wszystkie" href="{u("/filmy/")}">Wszystkie filmy</a></div>'
             f'<a class="pokaz-duzy dz-{naj["dzial"]}" href="{u(naj["url"])}"><span class="kadr"><img src="{miniatura_url(naj, True)}" alt="" width="1280" height="720" loading="lazy"></span>'
             f'<span class="pokaz-opis"><span class="meta"><span class="dz dz-{naj["dzial"]}">{nazwa(naj["dzial"])} Krótko</span>'
             f'<time datetime="{naj["data"][:10]}">{data_pl(naj["data"])}</time>{czas_span}</span>'
             f'<span class="tytul">{esc(naj["tytul"])}</span><span class="zajawka">{esc(opis_krotki(naj, 200))}</span>'
             f'<span class="guz guz-bialy">{IK["play"]}Oglądaj</span></span></a>'
             f'<div class="siatka-filmy trzy">{"".join(karta_film(d) for d in dalej)}</div></div></section>')

    tasma_r = rolki[:16]
    tasma = (f'<section class="tasma"><div class="w blok-g"><h2 class="tyt-bloku">Rolki: jeden temat, minuta</h2>'
             f'<a class="wszystkie" href="{u("/filmy/")}">Wszystkie rolki</a></div>'
             f'<div class="tasma-okno"><div class="tasma-lista">{"".join(karta_rolka(d) for d in tasma_r)}</div></div></section>')

    hity = top([d for d in pl if d.get('wyswietlenia')], 5)
    ranking = ''
    if len(hity) >= 5:
        ranking = (f'<section class="hity"><div class="w"><div class="blok-g"><h2 class="tyt-bloku">Najchętniej oglądane</h2>'
                   f'<p>To, co widzowie oglądają i podsyłają dalej najczęściej.</p></div>'
                   f'<ol class="ranking ranking-glowna">{"".join(f"<li>{karta(d)}</li>" for d in hity)}</ol></div></section>')

    pasy = ''
    for dz, k in DZIALY.items():
        moje = [d for d in filmy if d['dzial'] == dz]
        if not moje:
            continue
        gl = (top([d for d in moje if d['typ'] == 'film'], 1) or moje[:1])[0]
        r4 = [d for d in moje if d['typ'] == 'rolka' and d is not gl][:4]
        pasy += (f'<section class="pas dz-{dz}"><div class="w pas-w"><div class="pas-tekst">'
                 f'<h2 class="lockup"><a href="{u("/" + dz + "/")}"><span class="slowo">{k["nazwa"]}</span>{plyta(dz)}</a></h2>'
                 f'<p class="haslo">{esc(HASLA[dz])}</p><p>{esc(k["opis"])}</p>'
                 f'<ul class="zalety">{"".join(f"<li>{esc(z)}</li>" for z in ZALETY_DZIALU[dz])}</ul>'
                 f'<div class="akcje"><a class="guz" href="{u("/" + dz + "/")}">Wejdź do działu</a>'
                 f'<a class="guz guz-jasny" href="https://www.youtube.com/{k["uchwyt"]}?sub_confirmation=1" rel="noopener">{IK["yt"]}Subskrybuj</a></div></div>'
                 f'<div class="pas-media">{karta(gl, "duza") if gl["typ"] == "film" else karta_film(gl, "duza")}'
                 f'<div class="siatka-rolki cztery">{"".join(karta_rolka(d) for d in r4)}</div></div></div></section>')

    zalety = (f'<section class="dlaczego"><div class="w"><h2 class="tyt-duzy">Dlaczego warto oglądać tutaj</h2><div class="dlaczego-s">'
              + ''.join(f'<div class="zaleta"><span class="pasek pasek-{c}"></span><h3>{esc(h)}</h3><p>{esc(p)}</p></div>' for c, h, p in ZALETY)
              + '</div></div></section>')
    teksty = (f'<section class="teksty"><div class="w"><div class="blok-g"><h2 class="tyt-bloku">Artykuły</h2>'
              f'<p>Wybrane tematy opisane szerzej, z ilustracjami i pełną listą źródeł.</p></div>'
              f'<div class="siatka-teksty">{"".join(karta_historii(a) for a in HISTORIE)}</div></div></section>')
    ld = {'@context': 'https://schema.org', '@type': 'WebSite', 'name': 'Krótko', 'url': ADRES + '/',
          'description': 'Fakty Krótko, Historia Krótko i Nauka Krótko: krótkie filmy i artykuły ze źródłami.',
          'publisher': {'@type': 'Organization', 'name': 'Krótko', 'url': ADRES, 'logo': ADRES + '/media/krotko-logo.png',
                        'sameAs': [f'https://www.youtube.com/{v["uchwyt"]}' for v in DZIALY.values()] + [v['facebook'] for v in DZIALY.values()]}}
    strona('/', 'Krótko: fakty, historia i nauka w krótkich filmach',
           'Fakty Krótko, Historia Krótko i Nauka Krótko. Krótkie filmy i rolki z YouTube, do każdego artykuł ze źródłami.',
           hero + pokaz + tasma + ranking + pasy + zalety + teksty + koncowka(), None, jsonld=[ld], tytul_pelny=True, klasa='glowna')


def strony_stale():
    o_nas = f'''<div class="w info"><h1>O redakcji</h1>
<p class="lead">Krótko to polski magazyn wideo dla osób, które po obejrzeniu filmu chcą zadać jeszcze jedno pytanie.</p>
<h2><a href="{u('/fakty/')}">Fakty Krótko</a></h2><p>{DZIALY['fakty']['opis']}</p>
<h2><a href="{u('/historia/')}">Historia Krótko</a></h2><p>{DZIALY['historia']['opis']}</p>
<h2><a href="{u('/nauka/')}">Nauka Krótko</a></h2><p>{DZIALY['nauka']['opis']}</p>
<h2>Jak pracujemy</h2><p>Oddzielamy wypowiedź od jej interpretacji. Przy liczbach sprawdzamy okres, definicję i grupę, której dotyczą. Przy każdym filmie i tekście znajdziesz odnośniki do materiałów, które pozwalają odtworzyć nasze rozumowanie.</p>
<p>Artykuł przy każdym filmie powstaje z opisu i zapisu tego filmu. Nie dopisujemy w nim faktów, których nie ma w filmie albo w podanych źródłach.</p>
<p>W przygotowaniu tekstów, lektora, wizualizacji oraz montażu wykorzystujemy narzędzia sztucznej inteligencji. Głos lektora jest syntetyczny. Zdjęcia archiwalne mają opisane pochodzenie.</p>
<h2>Jak zgłosić poprawkę?</h2><p>Napisz komentarz pod filmem na YouTube: podaj tytuł, fragment i źródło, które warto sprawdzić. Przy istotnej zmianie dodamy informację o poprawce.</p></div>'''
    strona('/o-nas/', 'O redakcji', 'Kim jesteśmy i jak sprawdzamy fakty w filmach Krótko.', o_nas)
    pryw = f'''<div class="w info"><h1>Prywatność</h1>
<p class="lead">Filmy i artykuły można oglądać bez konta. Nie używamy ciasteczek, pikseli reklamowych ani skryptów analitycznych zewnętrznych firm.</p>
<h2>Filmy z YouTube</h2><p>Miniatury filmów są zapisane na naszym serwerze. Odtwarzacz YouTube w trybie zwiększonej prywatności (youtube-nocookie.com) ładuje się dopiero po kliknięciu filmu. Wtedy przeglądarka łączy się z serwerami Google, które otrzymują m.in. adres IP oraz informacje o przeglądarce. Obowiązuje <a href="https://policies.google.com/privacy?hl=pl">polityka prywatności Google</a>.</p>
<h2>Obsługa strony</h2><p>Przy otwarciu strony serwer otrzymuje dane techniczne potrzebne do dostarczenia plików, w tym adres IP, czas i adres żądanej strony. Otwarcie linku do źródła, YouTube albo Facebooka przenosi Cię do zewnętrznego serwisu.</p></div>'''
    strona('/prywatnosc/', 'Prywatność', 'Jak portal Krótko obchodzi się z danymi odwiedzających.', pryw)


def przekierowanie(sciezka, cel):
    p = OUT / sciezka.lstrip('/') / 'index.html'
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(f'<!doctype html><html lang="pl"><head><meta charset="utf-8"><title>Przeniesione</title>'
                 f'<link rel="canonical" href="{ADRES + cel}"><meta name="robots" content="noindex">'
                 f'<meta http-equiv="refresh" content="0;url={u(cel)}"></head>'
                 f'<body><p><a href="{u(cel)}">Ta strona jest pod nowym adresem.</a></p></body></html>', 'utf-8')


def strona_404():
    t = (f'<div class="w info"><h1>Nie ma takiej strony</h1><p class="lead">Adres mógł się zmienić. '
         f'Wszystkie filmy i artykuły są na liście <a href="{u("/filmy/")}">wszystkich filmów</a>, '
         f'a działy to <a href="{u("/fakty/")}">Fakty</a>, <a href="{u("/historia/")}">Historia</a> i <a href="{u("/nauka/")}">Nauka</a>.</p></div>')
    strona('/404.html', 'Nie ma takiej strony', 'Strona nie istnieje.', t)
    MAPA.pop()


def rss(filmy):
    pozycje = []
    for d in filmy[:60]:
        pozycje.append(
            f'<item><title>{esc(d["tytul"])}</title><link>{ADRES}{d["url"]}</link><guid isPermaLink="true">{ADRES}{d["url"]}</guid>'
            f'<pubDate>{format_datetime(d["_data"])}</pubDate><category>{nazwa(d["dzial"])}</category>'
            f'<description>{esc(opis_krotki(d, 400))}</description>'
            f'<enclosure url="{ADRES}{d["_min"] or ""}" type="image/webp" length="0"/></item>')
    x = (f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>'
         f'<title>Krótko</title><link>{ADRES}/</link><description>Fakty Krótko, Historia Krótko i Nauka Krótko: nowe filmy i artykuły.</description>'
         f'<language>pl</language><lastBuildDate>{format_datetime(TERAZ)}</lastBuildDate>'
         f'<atom:link href="{ADRES}/rss.xml" rel="self" type="application/rss+xml"/>{"".join(pozycje)}</channel></rss>\n')
    (OUT / 'rss.xml').write_text(bez_pauz(x), 'utf-8')
    for dz in DZIALY:
        pass


def mapa(filmy):
    zm = {ADRES + d['url']: d.get('zmiana', d['data'])[:10] for d in filmy}
    wpisy = ''.join(f'<url><loc>{esc(adr)}</loc>{f"<lastmod>{zm[adr]}</lastmod>" if adr in zm else ""}</url>' for adr, _ in MAPA)
    (OUT / 'sitemap.xml').write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{wpisy}</urlset>\n', 'utf-8')
    (OUT / 'robots.txt').write_text(('User-agent: *\nDisallow: /\n' if PODGLAD else 'User-agent: *\nAllow: /\n') +
                                    f'\nSitemap: {ADRES}/sitemap.xml\n', 'utf-8')


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(STATIC, OUT)
    filmy = dane()
    po_id = {d['id']: d for d in filmy}
    for d in filmy:
        strona_filmu(d, filmy)
    for a in HISTORIE:
        strona_historii(a, po_id)
    for dz in DZIALY:
        strona_dzialu(dz, filmy)
    strona_wszystkich(filmy)
    strona_glowna(filmy)
    strony_stale()
    strona_404()
    for stary, kod in KODY['stare_filmy'].items():
        id = KODY['kody'][kod]
        if id in po_id:
            przekierowanie(f'/filmy/{stary}/', po_id[id]['url'])
    rss(filmy)
    mapa(filmy)
    if not PODGLAD:
        (OUT / 'CNAME').write_text('krotko.co\n')
    (OUT / '.nojekyll').write_text('')
    print(f'zbudowano: {len(filmy)} filmów, {len(MAPA)} adresów w mapie, podgląd={PODGLAD}')


if __name__ == '__main__':
    main()
