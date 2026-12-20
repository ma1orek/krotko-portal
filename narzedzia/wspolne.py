"""Wspólne dane i funkcje portalu Krótko (krotko.co)."""
import json, re, unicodedata, html
from pathlib import Path
from datetime import datetime as _datetime, timezone as _timezone

KORZEN = Path(__file__).resolve().parent.parent
DANE = KORZEN / 'dane'
FILMY = DANE / 'filmy'          # jeden plik JSON na film: dane/filmy/<id>.json
NAPISY = DANE / 'napisy'        # zapis filmu: dane/napisy/<id>.txt
ARTYKULY = KORZEN / 'artykuly'  # artykuł redakcyjny do filmu: artykuly/<id>.md
MINIATURY = KORZEN / 'static' / 'yt'
ADRES = 'https://krotko.co'

DZIALY = {
    'fakty': dict(nazwa='Fakty', kanal='UCEO35gMCibrHJIo_7RfXoxQ', uchwyt='@faktykrotko',
                  facebook='https://www.facebook.com/faktykrotko/',
                  opis='Sprawdzamy głośne wypowiedzi i liczby. Zaczynamy od dokumentu, ustawy albo danych, z których pochodzą.'),
    'historia': dict(nazwa='Historia', kanal='UClMBws9_eAb0zN9XsiLTPmg', uchwyt='@historiakrotko',
                     facebook='https://www.facebook.com/profile.php?id=61597627145061',
                     opis='Wracamy do dawnych kalendarzy, pieniędzy i zegarów. Tak wyglądała codzienność przed zmianą.'),
    'nauka': dict(nazwa='Nauka', kanal='UC_SIfuIjsdG3QeBC5OK-Mow', uchwyt='@naukakrotko',
                  facebook='https://www.facebook.com/naukakrotko/',
                  opis='Pytamy fizyków, sprawdzamy doświadczenia i liczymy, co by było, gdyby świat działał odrobinę inaczej.'),
}
# adresy zajęte przez artykuły redakcyjne i strony stałe
REZERWOWANE = {'slonce-i-czarna-dziura', 'polska-przy-stole-g20', 'dziesiec-dni-pazdziernika', 'teleportacja-kwantowa',
               'srednia-i-mediana', 'denominacja-zlotego', 'czy-czas-plynie-szybciej', 'ile-wzrosly-ceny',
               'warszawa-zmiana-czasu-1915', 'index', 'rss', 'filmy'}
KANAL_DZIAL = {v['kanal']: k for k, v in DZIALY.items()}


def wstrzymany(d):
    """Zastąpione i wstrzymane nagrania pozostają poza katalogiem po zmianach w YouTube."""
    return bool(d.get('zastapiony_przez') or d.get('wstrzymany'))


def data_publikacji(iso):
    """Zwróć czas publicznej premiery, bez zgadywania daty na podstawie pobrania."""
    if not isinstance(iso, str):
        return None
    try:
        when = _datetime.fromisoformat(iso.replace('Z', '+00:00'))
    except ValueError:
        return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=_timezone.utc)
    return when if when <= _datetime.now(_timezone.utc) else None


def wczytaj_filmy():
    out = {}
    for p in sorted(FILMY.glob('*.json')):
        d = json.loads(p.read_text('utf-8'))
        out[d['id']] = d
    return out


def zapisz_film(d):
    FILMY.mkdir(parents=True, exist_ok=True)
    p = FILMY / f"{d['id']}.json"
    tekst = json.dumps(d, ensure_ascii=False, indent=1, sort_keys=True) + '\n'
    if not p.exists() or p.read_text('utf-8') != tekst:
        p.write_text(tekst, encoding='utf-8', newline='\n')


PL = str.maketrans('ąćęłńóśźżĄĆĘŁŃÓŚŹŻ', 'acelnoszzACELNOSZZ')


def slug(tekst, maks=70):
    t = tekst.translate(PL)
    t = unicodedata.normalize('NFKD', t).encode('ascii', 'ignore').decode()
    t = re.sub(r'#\S+', '', t)
    t = re.sub(r'[^a-zA-Z0-9]+', '-', t).strip('-').lower()
    if len(t) > maks:
        t = t[:maks].rsplit('-', 1)[0]
    return t or 'film'


def nadaj_slug(d, zajete):
    """Slug nadawany raz, przy pierwszym zapisie filmu, potem się nie zmienia (testy tytułów na YouTube)."""
    if d.get('slug'):
        return d['slug']
    s = slug(d['tytul'])
    baza, i = s, 2
    while (d['dzial'], s) in zajete or s in REZERWOWANE:
        s = f'{baza}-{i}'
        i += 1
    zajete.add((d['dzial'], s))
    d['slug'] = s
    return s


def jezyk(tytul, opis):
    t = f'{tytul}\n{opis}'
    if re.search(r'[ąćęłńśźżĄĆĘŁŃŚŹŻ]', t):
        return 'pl'
    ang = len(re.findall(r'\b(the|and|what|why|how|is|of|you|we|does|can|our)\b', t, re.I))
    pol = len(re.findall(r'\b(i|w|na|nie|czy|jak|to|co|się|jest|do|że)\b', t, re.I))
    return 'en' if ang > pol else 'pl'


def tekst_z_napisow(tresc):
    """VTT albo SRT -> czysty tekst (bez znaczników czasu, bez powtórzeń z napisów automatycznych)."""
    linie, poprz = [], None
    wiersze = [w.strip().lstrip('\ufeff') for w in tresc.splitlines()]
    # W numerowanym SRT następny napis może być świadomym powtórzeniem.
    # Automatyczne VTT potrafią przenosić ostatni wiersz do kolejnego napisu.
    pierwszy = next((w for w in wiersze if w), '')
    indeksy = {i for i, w in enumerate(wiersze[:-1])
               if w.isdecimal() and re.match(r'^(?:\d+:)?\d\d:\d\d[,.]\d{3}\s+-->', wiersze[i + 1])}
    srt = bool(indeksy) and not pierwszy.startswith('WEBVTT')
    for i, l in enumerate(wiersze):
        if not l or '-->' in l or i in indeksy:
            continue
        if not srt and re.match(r'^(WEBVTT|Kind|Language|NOTE|STYLE)\b', l):
            continue
        l = re.sub(r'<[^>]+>', '', l)
        l = html.unescape(l).strip()
        if not l or (not srt and l == poprz):
            continue
        poprz = l
        linie.append(l)
    t = ' '.join(linie).replace('>>', ' ')
    t = re.sub(r'\s+', ' ', t).strip()
    t = re.sub(r'\[(muzyka|Muzyka|Music|music|śmiech|Applause|oklaski)\]', '', t)
    return re.sub(r'\s+', ' ', t).strip()


def akapity(tekst, dl=520):
    zdania = re.split(r'(?<=[.!?…])\s+(?=[A-ZĄĆĘŁŃÓŚŹŻ„"0-9])', tekst)
    out, cur = [], ''
    for z in zdania:
        cur = f'{cur} {z}'.strip()
        if len(cur) >= dl:
            out.append(cur)
            cur = ''
    if cur:
        if out and len(cur) < 120:
            out[-1] += ' ' + cur
        else:
            out.append(cur)
    return out


URL = re.compile(r'https?://\S+')
ROZDZIAL = re.compile(r'^\(?(\d{1,2}:\d{2}(?::\d{2})?)\)?\s*[-–:]?\s*(.+)$')
SMIECI = re.compile(r'^(subskrybuj|subscribe|cały odcinek na kanale|full episode|#)', re.I)
NAGLOWEK_ZRODEL = re.compile(r'^(źródła|źródło|sources?|bibliografia|materiały)\b[^:]*:?\s*$', re.I)


def rozbierz_opis(opis):
    """Opis z YouTube -> (akapity treści, rozdziały [(czas, tytuł)], źródła [(etykieta, url)], uwagi)."""
    linie = [l.rstrip() for l in (opis or '').replace('\r', '').split('\n')]
    tresc, rozdzialy, zrodla, uwagi = [], [], [], []
    w_zrodlach = False
    etykieta = []
    blok = []

    def zamknij_blok():
        if blok:
            tresc.append(' '.join(blok))
            blok.clear()

    for l in linie:
        s = l.strip()
        if not s:
            zamknij_blok()
            if etykieta and not w_zrodlach:
                tresc.append(' '.join(etykieta))
            etykieta = [] if not w_zrodlach else etykieta
            continue
        if SMIECI.match(s) or re.fullmatch(r'(#\S+\s*)+', s):
            continue
        m = ROZDZIAL.match(s)
        if m and not URL.search(s):
            zamknij_blok()
            rozdzialy.append((m.group(1), m.group(2).strip()))
            continue
        if NAGLOWEK_ZRODEL.match(s) or re.match(r'^(źródł[oa]|sources?)\b.*:$', s, re.I):
            zamknij_blok()
            w_zrodlach = True
            etykieta = []
            continue
        u = URL.search(s)
        if u:
            zamknij_blok()
            url = u.group(0).rstrip('.,);')
            przed = s[:u.start()].strip().lstrip('-•*').strip().rstrip(':').strip()
            et = przed or ' '.join(etykieta).strip()
            etykieta = []
            if not et and tresc and not w_zrodlach:
                et = tresc.pop()
            et = re.sub(r'[\s,;:–-]+$', '', et or '')
            zrodla.append((et or url, url))
            continue
        if re.match(r'^(komentarz|animacje|głos lektora|komentarz czyta|commentary|animations|the narration)', s, re.I):
            zamknij_blok()
            uwagi.append(s)
            continue
        if re.search(r'(napisz|daj znać|zostaw) w komentarz|write in the comments|let us know|tell us in the comments', s, re.I):
            continue
        if w_zrodlach:
            etykieta.append(s.lstrip('-•* ').strip())
        else:
            blok.append(s)
    zamknij_blok()
    if etykieta:
        if w_zrodlach:
            zrodla.append((' '.join(etykieta), ''))
        else:
            tresc.append(' '.join(etykieta))
    tresc = [t for t in tresc if t.strip()]
    return tresc, rozdzialy, zrodla, uwagi


def czas_iso(s):
    s = int(s or 0)
    h, r = divmod(s, 3600)
    m, sek = divmod(r, 60)
    return 'PT' + (f'{h}H' if h else '') + (f'{m}M' if m else '') + f'{sek}S'


def czas_txt(s):
    s = int(s or 0)
    h, r = divmod(s, 3600)
    m, sek = divmod(r, 60)
    return f'{h}:{m:02d}:{sek:02d}' if h else f'{m}:{sek:02d}'


def zrodlo_napisow(tresc, plik=''):
    if str(plik).lower().endswith('.srt'):
        return 'produkcja'
    return 'auto' if ('<c>' in tresc or 'position:0%' in tresc) else 'youtube'
