"""Odtwarzanie, tekst redakcyjny, rozdziały i materiały uzupełniające."""
from __future__ import annotations

import re
from html import escape as esc
from urllib.parse import urlsplit

import minuty
from elementy import (ik, ilustracja, kreska, miniatura, okruszki, podpis, subskrybuj,
                      u, zapisz)
from katalog import (TYPY, jednostka, kanaly, karta, lektura, przycisk, rzedy)
from wspolne import DZIALY, akapity
from wydanie import (DATA_TEKSTOW, HISTORIE, OBRAZY, adres, bez_pauz, data_pl, do_artykulu,
                     film_yt, format_czas, kanal, powiazane, teksty_filmu)

LINK_MD = re.compile(r'\[([^\]\n]+)\]\((https?://[^\s<>]+?)\)(?=[.,;:!?)]?(?:\s|$))')


def ozdob(tekst):
    t = esc(bez_pauz(tekst))
    t = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', t)
    return re.sub(r'(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])', r'<em>\1</em>', t)


def inline(t):
    wynik = []
    pos = 0
    for m in LINK_MD.finditer(t):
        wynik.append(ozdob(t[pos:m.start()]))
        nazwa, url = ozdob(m[1]), adres(m[2])
        wynik.append(f'<a href="{esc(url)}" rel="noopener">{nazwa}</a>' if url else nazwa)
        pos = m.end()
    wynik.append(ozdob(t[pos:]))
    return ''.join(wynik)


def markdown(md):
    """Obsługiwany podzbiór Markdown, bez przepuszczania surowego HTML z danych."""
    out, akapit, lista = [], [], []

    def zamknij():
        if akapit:
            out.append('<p>' + inline(' '.join(akapit)) + '</p>')
            akapit.clear()
        if lista:
            out.append('<ul>' + ''.join(f'<li>{inline(x)}</li>' for x in lista) + '</ul>')
            lista.clear()

    for linia in md.splitlines():
        s = linia.strip()
        if not s or s.startswith('# '):
            zamknij()
        elif re.match(r'^#{2,3} ', s):
            zamknij()
            tag, t = s.split(' ', 1)
            out.append(f'<h{len(tag)}>{inline(t)}</h{len(tag)}>')
        elif re.match(r'^[-*] ', s):
            if akapit:
                zamknij()
            lista.append(s[2:])
        elif s.startswith('> '):
            zamknij()
            out.append(f'<blockquote>{inline(s[2:])}</blockquote>')
        else:
            if lista:
                zamknij()
            akapit.append(s)
    zamknij()
    return '\n'.join(out)


def odtwarzacz(d):
    # srcdoc ma pierwszeństwo przed src. Początkowa ramka zawiera wyłącznie lokalny
    # plakat. Z JS klik odsłania embed, bez JS link prowadzi bezpośrednio do filmu.
    pion = d['typ'] == 'rolka'
    wymiar = 'width="405" height="720"' if pion else 'width="1280" height="720"'
    sizes = '(max-width: 650px) 100vw, 430px' if pion else '(max-width: 925px) 92vw, (max-width: 1500px) 64vw, 910px'
    art = miniatura(d, sizes, pilne=True)
    tytul = esc(d['_nazwa'])
    plakat = f'''<!doctype html><html lang="pl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{tytul}</title>
<style>
*{{box-sizing:border-box}}html,body,a{{margin:0;width:100%;height:100%;background:#090a0d;color:white}}
a{{display:grid;place-items:center;position:relative;text-decoration:none}}
img{{width:100%;height:100%;position:absolute;object-fit:contain;opacity:.94}}
span{{position:relative;display:flex;align-items:center;justify-content:center;gap:8px;
background:white;color:#101114;box-shadow:0 3px 26px #0005;font:700 16px system-ui;
min-height:clamp(54px,13vh,78px);min-width:clamp(54px,13vh,78px);padding:0 16px;border-radius:99px}}
a:focus-visible{{outline:4px solid #fff;outline-offset:-7px}}
a:hover span,a:focus-visible span{{background:#faf1d4;transform:scale(1.06)}}
.fallback{{font:800 28px system-ui;position:absolute;top:15%}}
</style></head>
<body><a id="start" href="{esc(d['_yt'])}" target="_top" aria-label="Odtwórz na YouTube, {tytul}">
{art}<span><svg aria-hidden="true" width="27" height="27" viewBox="0 0 24 24"><path d="M5 4a1.5 1.5 0 0 1 2.3-1.26l13.5 8a1.5 1.5 0 0 1 0 2.52l-13.5 8A1.5 1.5 0 0 1 5 20Z" fill="currentColor"/></svg><b hidden></b></span>
</a></body></html>'''
    return f'''<div class="player" id="odtwarzacz">
<iframe {wymiar} srcdoc="{esc(plakat)}" src="{esc(d['_embed'])}" title="Odtwórz film, {tytul}"
allow="autoplay; encrypted-media; picture-in-picture; fullscreen; web-share" allowfullscreen
referrerpolicy="strict-origin-when-cross-origin" data-duration="{d['czas']}" data-youtube="{esc(d['_yt'])}"></iframe>
</div><div class="privacy"><span><a href="{esc(u('/prywatnosc/'))}#filmy" aria-label="YouTube po kliknięciu. Zasady prywatności">YouTube po kliknięciu</a></span>
<a class="external-yt" href="{esc(d['_yt'])}" rel="noopener"><span>Otwórz w YouTube</span> {ik("skos")}</a></div>
<div class="chosen-time" hidden><span role="status"></span>
<button type="button" class="action" data-from-start>{ik("play")}Od początku</button></div>'''


def akcje(path, tytul):
    return f'''<div class="actions">{zapisz(path, tytul, True)}
<button type="button" class="action js-only" data-copy>{ik("link")}<span>Kopiuj link</span></button></div>'''


def rozdzialy(d):
    if not d['_rozdzialy']:
        return ''
    linki, bez_skryptow = [], []
    for sek, tekst in d['_rozdzialy']:
        etykieta = f'<span>{format_czas(sek) or "0:00"}</span><b>{esc(tekst)}</b>'
        wewn = esc(u(d['url'])) + f'?t={sek}'
        linki.append(f'<li><a href="{wewn}" data-clip="{sek}">{etykieta}</a></li>')
        zewn = f'https://www.youtube.com/watch?v={esc(d["id"])}&amp;t={sek}s'
        bez_skryptow.append(f'<li><a href="{zewn}" rel="noopener">{etykieta}</a></li>')
    return f'''<section class="chapters" id="rozdzialy"><h2>{ik('rozdzialy')}Rozdziały <small>{len(linki)}</small></h2>
<ol class="js-only">{''.join(linki)}</ol>
<noscript><p>Rozdziały otwierają się w YouTube.</p><ol>{''.join(bez_skryptow)}</ol></noscript></section>'''


def lista_zrodel(zrodla, md='', uwagi=None):
    wpisy = []
    inne = markdown(md) if md.strip() else ''
    znane = {adres(m[2]) for m in LINK_MD.finditer(md)}
    for label, url in zrodla:
        if url and url in znane:
            continue
        if url:
            domena = urlsplit(url).netloc.removeprefix('www.')
            podstawowy = label == domena
            tytul = esc(label if not podstawowy else domena + urlsplit(url).path[:86])
            host = f'<small>{esc(domena)}</small>' if not podstawowy else ''
            wpisy.append(f'<li><a href="{esc(url)}" rel="noopener"><span>{tytul}{host}</span>{ik("skos")}</a></li>')
        elif label:
            wpisy.append(f'<li class="plain">{esc(label)}</li>')
    dodatkowe = ''.join(f'<p class="credit">{esc(tekst)}</p>' for tekst in (uwagi or []))
    if not (wpisy or inne or dodatkowe):
        return ''
    spis = f'<ol>{"".join(wpisy)}</ol>' if wpisy else ''
    tytul = 'Źródła' if wpisy or inne else 'O materiale'
    return f'<section class="sources" id="zrodla"><h2>{tytul}</h2>{inne}{spis}{dodatkowe}</section>'


def transkrypcja(d):
    if not d['_napisy']:
        return ''
    segmenty = minuty.wczytaj(d)
    if segmenty:
        wiersze = []
        for sek, tekst in segmenty:
            czas = format_czas(sek) or '0:00'
            url = f'https://www.youtube.com/watch?v={esc(d["id"])}&amp;t={sek}s'
            lokalny = f'{esc(u(d["url"]))}?t={sek}'
            link = f'<a class="at-time" href="{url}" data-jump="{sek}" data-local="{lokalny}" aria-label="Odtwórz od {czas}">{ik("play")}{czas}</a>'
            wiersze.append(f'<p class="timed">{link}<span>{esc(tekst)}</span></p>')
        zapis = ''.join(wiersze)
    else:
        zapis = ''.join(f'<p><span>{esc(t)}</span></p>' for t in akapity(d['_napisy']))
    otwarty = ' open' if not (d['_tresc'] or d['_md']) else ''
    szukaj = ''
    if len(d['_napisy']) >= 950:
        szukaj = f'''<div class="search-text" hidden>
<label>{ik("szukaj")}<input type="search" aria-label="Szukaj w zapisie filmu" placeholder="Szukaj w zapisie filmu" maxlength="96" autocomplete="off"></label>
<small role="status" aria-atomic="true"></small><button type="button" hidden>Wyczyść</button>
</div>'''
    return f'''<details class="transcript" id="zapis"{otwarty}><summary>{ik("czytaj")}Zapis filmu {ik('dol')}</summary>
{szukaj}<div class="type" lang="{d['jezyk']}">{zapis}</div></details>'''


# Nie reklamuj prywatnego filmu jako pełnego odcinka. Dobieramy publiczny materiał
# na ten sam temat. Jeśli pierwotny wróci do katalogu, znów ma pierwszeństwo.
POKREWNE = {
    '_caP81_hHTE': 'rTNSKlfcubs',
    'vBQMbZ_0-RU': 'BTRXKoXNMAM',
}


ODCINEK_FAKTY = {
    '2gQOweb7DFU', '_EQK5QbGRT8', 'gaV4tI5FNBM', 'iSPbPltwnLs',
    'TN31zJg4Dz0', '68dxYp2Dk6M', 'qqwOmqpa1SU',
}


# Powiązania z wykazu publikacji. W opisach tych rolek nie ma adresu odcinka.
PELNE_ODCINKI = {
    'SuqYnBF_zeM': 'j8uRFcv9SC0',
    'tIUnSJue3qc': 'j8uRFcv9SC0',
    'mQABB1DtNqQ': 'j8uRFcv9SC0',
    '45ozhWxruLc': 'j8uRFcv9SC0',
}


def odcinki_dla(d, po_id):
    """Łącz wprost przez identyfikator filmu. Nie zgaduj powiązań po podobnym tytule."""
    if not d['_odcinki']:
        if d['id'] in ODCINEK_FAKTY and 'urBts9e7Vpw' in po_id:
            yield 'Więcej na ten temat', po_id['urBts9e7Vpw'], ''
        elif pelny := po_id.get(PELNE_ODCINKI.get(d['id'])):
            yield 'Cały film', pelny, ''
    for url in d['_odcinki']:
        kod, start = film_yt(url)
        cel = po_id.get(kod)
        if cel and cel != d:
            if 0 < start < cel['czas']:
                yield f'Cały film od {format_czas(start)}', cel, f'?t={start}'
            else:
                yield 'Cały film', cel, ''
        elif kod in POKREWNE:
            inny = po_id.get(POKREWNE[kod])
            if inny and inny != d:
                yield 'Więcej na ten temat', inny, ''
        elif kod and not cel:
            yield 'Cały odcinek w YouTube', None, url


def blysk():
    return '''<figure class="flash-demo">
<figcaption>Czy dwunasty błysk doleci do stacji?</figcaption>
<p>Na zegarku jabłka horyzont wypada w chwili 12,4 s. Lampka błyska co sekundę. Zmień moment włączenia lampki.</p>
<div aria-hidden="true" class="flash-dial">
<div><span>Przed</span><strong>Horyzont</strong><span>Za</span></div>
<div class="beam"><i></i></div>
<div><span>11,8 s</span><b>12,4 s</b><span>13,0 s</span></div>
</div>
<div class="js-only">
<label for="dwunasty">Pierwszy błysk <output for="dwunasty">1,0 s</output></label>
<input aria-describedby="kiedy" aria-valuetext="1,0 s" id="dwunasty" type="range" min="0" max="9" value="0" step="1">
<div class="flash-cases" aria-label="Ustaw pierwszy błysk" role="group">
<button type="button" aria-pressed="true" data-start="0">1,0 s</button>
<button type="button" aria-pressed="false" data-start="4">1,4 s</button>
<button type="button" aria-pressed="false" data-start="5">1,5 s</button>
</div>
</div>
<p class="flash-label" id="kiedy" aria-live="polite" aria-atomic="true"><strong>12,0 s</strong> <span>Tak. Do przekroczenia horyzontu zostało 0,4 s. Błysk może jeszcze dotrzeć do stacji.</span></p>
<small>To chwile nadania w naszym przykładzie. Sygnał dociera do odbiornika później.</small>
</figure>'''


def opis_html(akapity, ma_rozdzialy):
    """Traktuj wiersze z opisu jak tekst. Zachowaj podział na punkty."""
    wynik = []
    lista = False
    for i, tekst in enumerate(akapity):
        if tekst.startswith('- '):
            if not lista:
                wynik.append('<ul>')
                lista = True
            wynik.append(f'<li>{esc(tekst[2:])}</li>')
            continue
        if lista:
            wynik.append('</ul>')
            lista = False
        if ma_rozdzialy and re.fullmatch(r'(?:rozdziały|chapters)\s*:?', tekst, re.I):
            continue
        if (re.fullmatch(r'Najważniejsze (?:ustalenia|liczby):', tekst, re.I)
                and i + 1 < len(akapity) and akapity[i+1].startswith('- ')):
            wynik.append(f'<h2>{esc(tekst[:-1])}</h2>')
        else:
            wynik.append(f'<p>{esc(tekst)}</p>')
    if lista:
        wynik.append('</ul>')
    return ''.join(wynik)


def czesc_tekstowa(d, do_obejrzenia):
    md_zrodla = ''
    if d['_md']:
        czesci = re.split(r'(?im)^##\s+(?:Źródła|Źródło|Sources)\s*$', d['_md'], maxsplit=1)
        # Przyjmujemy wyłącznie znany znacznik, bez osadzania HTML z artykułu.
        bloki = czesci[0].split('[[dwunasty-blysk]]', 1)
        tresc = blysk().join(markdown(blok) for blok in bloki)
        if len(czesci) > 1:
            md_zrodla = czesci[1]
    else:
        tresc = opis_html(d['_tresc'], bool(d['_rozdzialy']))
    odcinki = []
    for etykieta, cel, url in do_obejrzenia:
        if cel:
            odcinki.append(f'<a class="episode" href="{esc(u(cel["url"] + url))}">{ik("play")}<span>{etykieta}<br><b>{esc(cel["tytul"])}</b></span></a>')
        else:
            odcinki.append(f'<a href="{esc(url)}" class="next" rel="noopener">{etykieta} {ik("skos")}</a>')
    zrodla = lista_zrodel(d['_zrodla'], md_zrodla, d['_uwagi'])
    return f'''<div class="type movie-text" lang="{d["jezyk"]}">{tresc}</div>{''.join(odcinki)}
{transkrypcja(d)}{zrodla}'''


def podpis_kanalu(dz):
    return f'''<div class="byline"><a href="{esc(u('/'+dz+'/'))}">{kreska(dz)}</a>
<a class="go-sub" href="{esc(subskrybuj(dz))}">{ik("yt")}Subskrybuj<span class="sr"> kanał {kanal(dz)} na YouTube</span></a></div>'''


def film(d, filmy):
    pion = d['typ'] == 'rolka'
    dz = d['dzial']
    nazwa = d['_nazwa']
    czas = f'<span>{format_czas(d["czas"])}</span>' if d['czas'] else ''
    sciezka = okruszki([('/', 'Krótko'), ('/'+dz+'/', kanal(dz)), (d['url'], nazwa)])
    data = f'<time datetime="{d["data"]}">{data_pl(d["data"], False, d["_wersja"])}</time>'
    teksty = [lektura(a) for a in teksty_filmu(d)]
    sugerowane = list(odcinki_dla(d, {f['id']: f for f in filmy}))
    oprocz = {f['id'] for _, f, _ in sugerowane if f}
    wybor = [jednostka(f) for f in powiazane(d, filmy, 7) if f['id'] not in oprocz]
    polecane = ''.join(karta(p, 'mala') for p in (teksty + wybor)[:5])
    obok = f'<section class="related"><h2>Zobacz też</h2>{polecane}</section>' if polecane else ''
    skroty = []
    if d['_napisy']:
        skroty.append('<a href="#zapis" data-transcript>Zapis filmu</a>')
    if d['_zrodla'] or '## Źródła' in d['_md']:
        skroty.append('<a href="#zrodla">Źródła</a>')
    plan = rozdzialy(d)
    if plan:
        skroty.insert(0, '<a href="#rozdzialy" class="jump-chapters">Rozdziały</a>')
    nav = f'<nav class="within" aria-label="W filmie">{"".join(skroty)}</nav>' if skroty else ''
    panel = f'''<header class="movie-title">
<div class="meta"><span>{TYPY[d['typ']]}</span>{czas}{data}</div><h1 lang="{d['jezyk']}">{esc(nazwa)}</h1>
<div class="movie-line">{podpis_kanalu(dz)}{akcje(d['url'], nazwa)}</div>{nav}</header>'''
    return f'''<div class="wrap">{sciezka}
<article class="cinema dz-{dz} {'vertical' if pion else 'wide'}">
<div class="screen">{odtwarzacz(d)}</div>
{panel}{plan}<div class="movie-body">{czesc_tekstowa(d, sugerowane)}</div>{obok}</article></div>'''


def rysunek(klucz):
    """Ilustracje do istniejących w stories.py oznaczeń. Także bez obsługi skryptów."""
    if klucz == 'light':
        tytul = 'Droga ostatniego promienia'
        grafika = '''<div class="voyage" aria-hidden="true"><i></i><div><span></span></div><i></i></div>
<div class="light-names"><span>Słońce</span><strong>150 mln km</strong><span>Ziemia</span></div>
<div class="measure"><label for="sekundy">Czas lotu światła</label><output for="sekundy">8 min 20 s</output></div>
<input class="js-only" id="sekundy" type="range" min="0" max="500" step="1" value="500" aria-describedby="wzor">
<small id="wzor">Dla prędkości około 300 tys. km/s. Schemat bez zachowania skali.</small>'''
    elif klucz == 'pay':
        tytul = 'Pięć pensji, dwie liczby'
        slupki = ''.join(f'<span style="--h:{kwota * 2.5:g}%"><b>{kwota}</b></span>' for kwota in (5, 6, 7, 8, 24))
        grafika = f'''<div class="plot" aria-hidden="true">{slupki}<i></i></div>
<div class="measure"><label for="pensja">Piąta pensja</label><output for="pensja">24 tys. zł</output></div>
<input class="js-only" type="range" id="pensja" min="8" max="40" step="1" value="24" aria-describedby="porownaj">
<div class="compare" id="porownaj"><span>Średnia <b data-mean>10 tys. zł</b></span><span>Mediana <b>7 tys. zł</b></span></div>
<small>Przykład w tysiącach złotych brutto. Kreska pokazuje średnią.</small>'''
    elif klucz == 'convert':
        tytul = 'Przelicz stare złote'
        grafika = f'''<div class="converter">
<div><label for="stare">Przed zmianą (PLZ)</label>
<input id="stare" type="text" inputmode="numeric" pattern="[0-9 ]*" maxlength="16" value="1 000 000" autocomplete="off" disabled></div>
{ik("dalej")}<div><span>Po zmianie (PLN)</span><output for="stare">100 zł</output></div></div>
<div class="example-values js-only"><button type="button" data-plz="2000">2 000</button><button type="button" data-plz="10000">10 000</button><button type="button" data-plz="1000000">1 000 000</button></div>
<small>10 000 starych złotych to 1 nowy złoty.</small>'''
    elif klucz == 'bits':
        tytul = 'Cztery możliwe wiadomości'
        grafika = f'''<div class="bits"><span>Alicja</span>{ik('dalej')}<div><b>00</b><b>01</b><b>10</b><b>11</b></div>{ik('dalej')}<span>Bob</span></div>
<small>Wynik jednego pomiaru Alicja zapisuje w dwóch klasycznych bitach.</small>'''
    elif klucz == 'hosts':
        tytul = 'Dwa słowa z deklaracji'
        grafika = '<div class="words"><strong lang="en">guest country</strong><span>państwo uczestniczące w roli gościa</span></div>'
    elif klucz == 'calendar':
        tytul = 'Październik 1582 w Polsce'
        grafika = f'''<div class="pair dates"><span>Czwartek<b>4</b></span>{ik('dalej')}<span>Piątek<b>15</b></span></div>
<small>Między dwiema datami minęła jedna noc.</small>'''
    elif klucz == 'warsaw':
        tytul = 'Jedna noc w Warszawie w 1915 roku'
        grafika = f'''<div class="pair clocks"><span>5 sierpnia<b>00:00</b></span>{ik('dalej')}<span>4 sierpnia<b>23:36</b></span></div>
<small>Wskazówki wróciły o 24 minuty.</small>'''
    elif klucz == 'price':
        tytul = 'Zmiana cen w listopadzie 2026'
        grafika = '''<div class="pair prices"><span>Od listopada 2025<b>+3,1%</b></span><span>Od października 2026<b>−0,2%</b></span></div>
<small>Źródło danych GUS. Obie zmiany są zaokrąglone.</small>'''
    elif klucz == 'altitude':
        tytul = 'Dwa zegary, dwa wskazania'
        grafika = '''<div class="pair clocks"><span>Wyżej<b>Szybciej</b></span><span>Niżej<b>Wolniej</b></span></div>
<small>Porównujemy dwa idealne zegary blisko powierzchni Ziemi.</small>'''
    else:
        return ''
    return f'<figure class="figure f-{klucz}"><figcaption>{tytul}</figcaption>{grafika}</figure>'


def artykul(a, indeks):
    akap = []
    spis = []
    for linia in a.story.splitlines():
        l = linia.strip()
        if not l:
            continue
        if l.startswith('@'):
            akap.append(rysunek(l[1:]))
        elif l.startswith('#'):
            ident = f'czesc-{len(spis)+1}'
            spis.append(f'<a href="#{ident}">{esc(l[1:])}</a>')
            akap.append(f'<h2 id="{ident}">{esc(l[1:])}</h2>')
        else:
            akap.append(f'<p>{esc(bez_pauz(l))}</p>')
    dz = a.section
    podpis_foto = OBRAZY[a.image]['alt']
    foto = ilustracja(a.image, podpis_foto, '(max-width: 925px) 92vw, (max-width: 1280px) 61vw, 785px', True)
    filmy = [jednostka(f) for f in do_artykulu(a, indeks)]
    powiazane_filmy = ''
    if filmy:
        cards = ''.join(karta(p, 'mala') for p in filmy)
        powiazane_filmy = f'<section class="related"><h2>Do obejrzenia</h2>{cards}</section>'
    zrodla = lista_zrodel([(n + '. ' + t, link) for n, t, link in a.sources])
    inne = [lektura(t) for t in HISTORIE if t.section == dz and t != a]
    rozne = sorted((t for t in HISTORIE if t.section != dz), key=lambda t: -len(set(a.title.split()) & set(t.title.split())))
    inne += [lektura(t) for t in rozne[:max(0, 3-len(inne))]]
    obok = f'''<nav class="contents" aria-label="W artykule"><h2>W artykule</h2>{''.join(spis)}<a href="#zrodla">Źródła</a></nav>''' if spis else ''
    sciezka = okruszki([('/', 'Krótko'), ('/artykuly/', 'Artykuły'), (a.url, a.title)])
    return f'''<div class="wrap">{sciezka}
<article class="feature dz-{dz}"><header>
<div class="meta"><a href="{esc(u('/'+dz+'/'))}">{kreska(dz)}</a><time datetime="{DATA_TEKSTOW}">{data_pl(DATA_TEKSTOW)}</time>
<span>{ik('czas')}{a.duration} min czytania</span></div><h1>{esc(a.title)}</h1><p class="lead">{esc(a.deck)}</p>
{akcje(a.url, a.title)}</header>
<div class="col-text">
<figure class="photo">{foto}<figcaption>{esc(podpis_foto)}. {podpis(a.image)}</figcaption></figure>
<div class="type">{''.join(akap)}</div>{zrodla}
</div><aside><div>{powiazane_filmy}{obok}</div></aside></article>
{rzedy('Czytaj dalej', inne, '/artykuly/', 'Więcej artykułów', 'lektura', 'grid-3', 'czytaj')}</div>'''


def redakcja(filmy):
    obrazy = ''.join(f'''<li>
{ilustracja(k, '', '120px')}<span><b>{esc(v['alt'])}</b>{podpis(k)}</span></li>''' for k, v in OBRAZY.items())
    opisy = ''.join(f'''<h2><a href="{esc(u('/'+k+'/'))}">{kreska(k)}</a></h2>
<p>{esc(v['opis'])}</p>''' for k, v in DZIALY.items())
    return f'''<div class="wrap"><article class="info"><h1>O redakcji</h1>
<p class="lead">Krótko to polski magazyn wideo dla osób, które po obejrzeniu filmu chcą zadać jeszcze jedno pytanie.</p>
<div class="type">{opisy}
<h2>Jak pracujemy</h2>
<p>Oddzielamy wypowiedź od jej interpretacji. Przy liczbach sprawdzamy okres, definicję i grupę, której dotyczą.
Pod filmami i artykułami podajemy odnośniki do materiałów, które pozwalają odtworzyć nasze rozumowanie.</p>
<p>Tekst przy filmie powstaje z opisu i zapisu tego filmu. Nie dopisujemy faktów, których nie ma w filmie albo w podanych źródłach.</p>
<p>W przygotowaniu tekstów, lektora, wizualizacji oraz montażu wykorzystujemy narzędzia sztucznej inteligencji.
Głos lektora jest syntetyczny. Zdjęcia archiwalne mają opisane pochodzenie.</p>
<h2 id="kontakt">Kontakt i sprostowania</h2>
<p>Coś się nie zgadza, film Cię dotyczy albo masz uwagi? Napisz: <a href="mailto:kontakt@krotko.co">kontakt@krotko.co</a>.</p>
<p>Podaj tytuł filmu, minutę i źródło, które warto sprawdzić. Możesz też napisać komentarz pod filmem na YouTube. Przy istotnej zmianie dodamy informację o poprawce.</p>
<h2 id="ilustracje">Ilustracje i zdjęcia</h2>
<p>Na okładkach wykorzystujemy także kadry i miniatury naszych filmów z YouTube. Część ilustracji w nagłówkach i na kartach pokazujemy w innym kadrze.</p></div>
<ul class="credits">{obrazy}</ul></article>{kanaly(filmy)}</div>'''


def prywatnosc():
    return f'''<div class="wrap"><article class="info"><h1>Prywatność</h1>
<p class="lead">Filmy i artykuły są dostępne bez konta. Nie używamy pikseli reklamowych. Google Analytics włącza się tylko po Twojej zgodzie.</p>
<div class="type"><h2 id="filmy">Filmy z YouTube</h2>
<p>Miniatury wyświetlamy z naszego serwera. Odtwarzacz YouTube w trybie zwiększonej prywatności (youtube-nocookie.com) ładuje się po wybraniu odtwarzania lub rozdziału. Wtedy przeglądarka łączy się z serwerami Google, które otrzymują m.in. adres IP oraz informacje o przeglądarce. Obowiązuje <a href="https://policies.google.com/privacy?hl=pl">polityka prywatności Google</a>.</p>
<h2 id="analityka">Statystyki odwiedzin</h2>
<p>Po kliknięciu „Zgadzam się” na pasku na dole strony włączamy Google Analytics 4 (Google Ireland Limited). Mierzymy odwiedziny stron oraz kliknięcia w filmy, kanały i subskrypcję na YouTube. Google zapisuje wtedy w przeglądarce ciasteczka _ga. Sygnały reklamowe i personalizacja reklam są wyłączone. Bez zgody do Google nie trafia żadne żądanie analityczne. Decyzję możesz zmienić w każdej chwili: <button type="button" class="pill" onclick="window.krotkoZgoda&&window.krotkoZgoda()">Zmień zgodę</button>.</p>
<p>Niezależnie od tego liczymy wejścia własnym licznikiem bez ciasteczek: serwer MERA Robotics zapisuje adres strony, źródło wejścia oraz dzienny skrót z adresu IP i przeglądarki. Samego adresu IP nie przechowujemy, a skrót zmienia się każdego dnia.</p>
<h2>Administrator</h2>
<p>Administratorem danych jest MERA Robotics sp. z o.o. Kontakt: <a href="mailto:contact@merarobotics.com">contact@merarobotics.com</a>.</p>
<h2>Zakładki</h2>
<p>Po wybraniu „Zapisz” adres materiału trafia do pamięci lokalnej przeglądarki na tym urządzeniu. Nie wysyłamy listy do serwera. Aby usunąć materiał, odznacz zakładkę na stronie <a href="{esc(u('/zapisane/'))}">Zapisane</a>. Możesz też wyczyścić dane witryny w przeglądarce.</p>
<h2>Wyszukiwanie i linki</h2>
<p>Przeglądarka przeszukuje lokalnie pobrany spis. Wyszukiwane hasło lub wybrany rozdział może być widoczny w adresie strony, w historii przeglądarki i w skopiowanym linku. Po otwarciu takiego linku serwer dostaje adres razem z parametrami.</p>
<h2>Obsługa strony</h2>
<p>Przy otwarciu strony serwer otrzymuje dane techniczne potrzebne do dostarczenia plików, w tym adres IP, czas i adres żądanej strony. Otwarcie linku do źródła, YouTube albo Facebooka przenosi Cię do zewnętrznego serwisu.</p></div>
</article></div>'''


def brak():
    return f'''<div class="wrap info missing"><span>404</span><h1>Nie znaleźliśmy tej strony</h1>
<p class="lead">Sprawdź adres lub wyszukaj materiał po tytule.</p>
<div class="actions"><a href="{esc(u('/szukaj/'))}" class="pill dark" data-find>{ik("szukaj")}Szukaj w Krótko</a>
{przycisk('/', 'Strona główna')}</div></div>'''
