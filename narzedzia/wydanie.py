"""Tylko odczyt. Dane z RSS i z pełnego importu mają wspólną postać na etapie budowy."""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from collections import Counter
from datetime import datetime, timezone, timedelta
from html import escape as esc, unescape
from urllib.parse import parse_qs, urlsplit
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from wspolne import (ADRES, ARTYKULY, DZIALY, KORZEN, MINIATURY, NAPISY, PL,
                     ROZDZIAL, SMIECI, NAGLOWEK_ZRODEL, czas_txt, data_publikacji, wczytaj_filmy, wstrzymany)

RED = KORZEN / 'redakcja'
sys.path.insert(0, str(RED))
from stories import A as HISTORIE

KODY = json.loads((RED / 'kody.json').read_text('utf8'))
OBRAZY = json.loads((RED / 'obrazy.json').read_text('utf8'))
MIESIACE = ('', 'stycznia', 'lutego', 'marca', 'kwietnia', 'maja', 'czerwca',
            'lipca', 'sierpnia', 'września', 'października', 'listopada', 'grudnia')
KROTKIE = ('', 'sty', 'lut', 'mar', 'kwi', 'maj', 'cze', 'lip', 'sie', 'wrz', 'paź', 'lis', 'gru')
# Ręcznie redagowane teksty starszego wydania nie mają osobnych dat w stories.py.
DATA_TEKSTOW = '2026-12-17T12:00:00+01:00'
try:
    WARSZAWA = ZoneInfo('Europe/Warsaw')
except ZoneInfoNotFoundError:
    WARSZAWA = None

LINK = re.compile(r'https?://[^\s<>"„”]+', re.I)
TAG = re.compile(r'(?:^|\s)#[\wąćęłńóśźżĄĆĘŁŃÓŚŹŻ]+')
NAPISY_KONCOWE = re.compile(
    r'^(?:komentarz|animacje|licencja źródła|głos lektora|głos (?:syntetyczny|wygenerowany)|'
    r'autorska animacja|okładka:|lektor:|commentary|animations|the narration)', re.I)
ZRODLA = re.compile(r'^(?:(?:najważniejsze )?źródła?|źródło|bibliografia|materiały źródłowe|sources?)\s*:\s*', re.I)
ODCINEK = re.compile(r'(?:^|(?<=[.!?…])\s+)(?:więcej w całym odcinku|cały odcinek|pełny odcinek|full episode)\b', re.I)
AKTY = {
    'Kodeks karny, Dz.U. 2025 poz. 383.': 'https://dziennikustaw.gov.pl/DU/2025/383',
    'Kodeks postępowania karnego, Dz.U. 2025 poz. 46.': 'https://dziennikustaw.gov.pl/DU/2025/46',
}
SUB = re.compile(r'(?:^|(?<=[.!?…])\s+)(?:jeśli [^.!?\n]{1,93},\s+)?(?:za)?subskrybuj (?:naukę|fakty|historię) krótko(?: po więcej| i włącz dzwonek)?[!.]?$', re.I)
ZAPROSZENIE = re.compile(r'(?:^|(?<=[.!?…])\s+)(?:napisz|daj znać|zostaw) w komentarz|write in the comments|let us know|tell us in the comments', re.I)


def bez_pauz(t):
    return t.replace('\u2014', '-').replace('\u2013', '-')


def czyste(s):
    return bez_pauz(re.sub(r'\s+', ' ', s).strip())


def skrot(s, limit=170):
    s = czyste(s)
    if len(s) <= limit:
        return s
    fragment = s[:max(1, limit - 1)]
    slowa = fragment.rsplit(' ', 1)[0] if ' ' in fragment else fragment
    return slowa.rstrip(' :;,.!?-') + '…'


def data(iso):
    d = datetime.fromisoformat(iso.replace('Z', '+00:00'))
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def warszawa(iso):
    d = data(iso)
    if WARSZAWA:
        return d.astimezone(WARSZAWA)
    # Na Windows bez pakietu tzdata stosujemy regułę UE dla obecnego archiwum.
    def granica(month):
        koniec = datetime(d.year, month, 31, 1, tzinfo=timezone.utc)
        return koniec - timedelta(days=(koniec.weekday() + 1) % 7)
    return d.astimezone(timezone(timedelta(hours=2 if granica(3) <= d < granica(10) else 1)))


def data_pl(iso, krotko=False, godzina=False):
    dt = warszawa(iso)
    miesiac = (KROTKIE if krotko else MIESIACE)[dt.month]
    return f'{dt.day} {miesiac} {dt.year}' + (dt.strftime(', %H:%M') if godzina else '')


def liczba(n, jeden, kilka, wiele):
    forma = jeden if n == 1 else kilka if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14 else wiele
    return f'{n} {forma}'


def kanal(dz):
    return DZIALY[dz]['nazwa'] + ' Krótko'


def format_czas(czas):
    return czas_txt(czas) if czas else ''


def slowa(t):
    return re.findall(r'[a-z0-9]+', unicodedata.normalize('NFKD', t.translate(PL).lower()))


def naglowek(s):
    """Jednolita pisownia pytań z okładek. Nie zamieniaj skrótów na tekst pisany małymi literami."""
    s = czyste(TAG.sub('', s)) or czyste(s)
    przed, znak, po = s.partition('?')
    if znak and przed.isupper() and przed.startswith(('CZY ', 'CO BY SIĘ STAŁO,')):
        nazwy = ['Słońce', 'Słońca', 'Ziemia', 'Ziemię', 'Księżyc', 'Marsa', 'Elon Musk', 'Hawking',
                 'SciFun', 'Dragan', 'AI', 'IQ', 'NASA', 'UE', 'GPS', 'USA', 'AGI', 'GPT']
        tekst = przed.lower().capitalize()
        for nazwa in nazwy:
            tekst = re.sub(r'\b' + re.escape(nazwa) + r'\b', nazwa, tekst, flags=re.I)
        # Nowe nazwiska i skróty z RSS zachowują oryginalną pisownię.
        if przed in PYTANIA:
            s = tekst + znak + po
    return s


PYTANIA = {
    'CZY COKOLWIEK JEST NAPRAWDĘ LOSOWE', 'CZY LICZBA PI ZAWSZE WYNOSI 3,14', 'CZY SŁOŃCE NAS ZABIJE',
    'CZY DA SIĘ TELEPORTOWAĆ CZŁOWIEKA', 'CZY ELON MUSK MA RACJĘ W SPRAWIE MARSA',
    'CZY HAWKING SIĘ MYLIŁ', 'CZY SCIFUN SIĘ POMYLIŁ', 'CZY DRAGAN MA RACJĘ',
    'CZY DA SIĘ PŁYWAĆ W PRÓŻNI', 'CZY MAMY PLASTIK W MÓZGU',
    'CO BY SIĘ STAŁO, GDYBY PRZEZ MINUTĘ NIE BYŁO TLENU',
    'CO BY SIĘ STAŁO, GDYBY ZNIKNĘŁY WSZYSTKIE OWADY',
    'CO BY SIĘ STAŁO, GDYBY ZIEMIA PRZESTAŁA SIĘ KRĘCIĆ',
    'CO BY SIĘ STAŁO, GDYBY 5-TONOWY KAWAŁ RAKIETY SPADŁ NA TWOJE MIASTO',
    'CZY LUDZIE GŁUPIEJĄ', 'CO BY SIĘ STAŁO, GDYBY KSIĘŻYC SPADŁ NA ZIEMIĘ',
    'CZY SCIFUN MIAŁ RACJĘ',
}


# Tylko przeniesione adresy u tego samego wydawcy. Nie poprawiamy danych z YouTube na dysku.
PRZENIESIONE = {
    'https://www.ined.fr/fichier/s_rubrique/29430/population.et.societes.568.2019.fecondite.immigrees.fr.pdf':
        'https://doi.org/10.3917/popsoc.568.0001',
    'https://eli.gov.pl/eli/DU/1989/57/ogl':
        'https://dziennikustaw.gov.pl/DU/1989/57',
    'https://eli.gov.pl/eli/MP/1989/153/ogl/pol/pdf':
        'https://monitorpolski.gov.pl/MP/1989/153',
    'https://eli.gov.pl/eli/DU/2015/1731/ogl/pol/pdf':
        'https://dziennikustaw.gov.pl/DU/2015/1731/D2015000173101.pdf',
    'https://trybunal.gov.pl/fileadmin/content/dokumenty/publikacje/informacje_o_problemach/':
        'https://trybunal.gov.pl/publikacje/informacje-o-problemach-wynikajacych-z-dzialalnosci-i-orzecznictwa-tk/od-2003',
    'https://education.jlab.org/qa/mathatom_04.html':
        'https://stem-tools.jlab.org/qa/mathatom_04',
    'https://www.iers.org/IERS/EN/Publications/TechnicalNotes/tn36.html':
        'https://www.iers.org/iers/en/publications/technicalnotes/tn36',
    'https://www2.lantmateriet.se/en/geodata/gps-geodesi-och-swepos/reference-systems/height-systems':
        'https://www.lantmateriet.se/en/geodata/gps-geodesy-and-swepos/swedish-reference-systems',
    'https://bdp.ibe.edu.pl/images/badania/PISA2022/PISA2022_komunikat_prasowy_IBE.pdf':
        'https://pisa.ibe.edu.pl/wp-content/uploads/2023/12/PISA2022_komunikat_prasowy_IBE.pdf',
    'https://dzieje.pl/node/9341':
        'https://dzieje.pl/content/35-lat-temu-w%C5%82adze-prl-wprowadzi%C5%82y-kartki-na-cukier',
    'https://www2.societyofauthors.org/2024/04/11/soa-survey-reveals-a-third-of-translators-and-quarter-of-illustrators-losing-work-to-ai/':
        'https://societyofauthors.org/2024/04/11/soa-survey-reveals-a-third-of-translators-and-quarter-of-illustrators-losing-work-to-ai/',
}


def adres(url):
    """Nie ucinaj nawiasów z DOI ani poprawnych odsyłaczy do sekcji."""
    url = unescape(url.strip()).rstrip('.,;:»')
    for lewy, prawy in (('(', ')'), ('[', ']')):
        while url.endswith(prawy) and url.count(prawy) > url.count(lewy):
            url = url[:-1].rstrip('.,;:')
    try:
        split = urlsplit(url)
        if split.scheme not in ('http', 'https') or not split.hostname or split.username:
            return ''
    except ValueError:
        return ''
    return PRZENIESIONE.get(url, url)


def rozdzialy(pozycje, czas):
    wynik = []
    for zegar, tytul in pozycje:
        pola = [int(x) for x in zegar.split(':')]
        start = sum(t * 60**i for i, t in enumerate(reversed(pola)))
        if any(t >= 60 for t in pola[1:]) or (czas and start >= czas):
            continue
        if wynik and start <= wynik[-1][0]:
            continue
        if tytul.strip():
            wynik.append((start, czyste(tytul)))
    return wynik


ODSYLACZ_FILMU = re.compile(
    r'(?:cały|pełny)\s+(?:film|odcinek)(?:\s+[„"][^”"\n]{1,140}[”"])?'
    r'(?:\s+na\s+@[\w.-]+)?(?:\.?\s+(?:zobacz\s+)?od\s+\d{1,3}:\d\d(?::\d\d)?)?\s*[.:]?', re.I)


def film_yt(url):
    """Identyfikator i sekunda wejścia z bezpośredniego adresu filmu."""
    if not adres(url):
        return '', 0
    p = urlsplit(url)
    args = parse_qs(p.query)
    host = p.netloc.lower()
    if host in ('youtu.be', 'www.youtu.be'):
        kod = p.path.removeprefix('/')
    elif host in ('youtube.com', 'www.youtube.com', 'm.youtube.com'):
        if p.path == '/watch':
            kod = args.get('v', [''])[0]
        elif p.path.startswith('/shorts/'):
            kod = p.path.removeprefix('/shorts/')
        else:
            return '', 0
    else:
        return '', 0
    if not re.fullmatch(r'[-\w]{11}', kod, re.ASCII):
        return '', 0
    czas = (args.get('t') or args.get('start') or [''])[0]
    sek = int(czas.rstrip('s')) if re.fullmatch(r'[0-9]{1,6}s?', czas) else 0
    return kod, sek


def cel_z_opisu(wiersz, kolejny):
    """Opis rolki może podawać zaproszenie i adres osobno, także po źródłach."""
    link = LINK.search(wiersz)
    if not ODSYLACZ_FILMU.fullmatch(wiersz[:link.start()].strip() if link else wiersz):
        return ''
    sam_link = wiersz[link.start():] if link else kolejny
    url = adres(sam_link) if LINK.fullmatch(sam_link) else ''
    return url if url and film_yt(url)[0] else ''


def czytaj_opis(opis):
    """Zachowaj wszystkie linki w wierszu, podpisy nad linkami i uwagi o licencjach."""
    akapity, rozdz, zrodla, uwagi, filmy = [], [], [], [], []
    bufor, etykiety, bibliografia = [], [], False

    def akapit():
        if bufor:
            akapity.append(czyste(' '.join(bufor)))
            bufor.clear()

    def podpis():
        et = ' '.join(etykiety)
        etykiety.clear()
        return et

    def zrodlo(tekst, url=''):
        et = czyste(tekst.lstrip(' -•*;,').rstrip(' :,;-('))
        if not et and url:
            et = urlsplit(url).netloc.removeprefix('www.')
        if url.endswith('/swedish-reference-systems'):
            et = et.replace('„Height systems”', '„Swedish reference systems”, system wysokości RH 2000')
        if (et or url) and (et, url) not in zrodla:
            zrodla.append((et, url))

    wiersze = [s.strip() for s in (opis or '').splitlines()]
    pomin = -1
    for i, s in enumerate(wiersze):
        if i == pomin:
            continue
        if s and (pelny := cel_z_opisu(s, wiersze[i + 1] if i + 1 < len(wiersze) else '')):
            akapit()
            filmy.append(pelny)
            if not LINK.search(s):
                pomin = i + 1
            continue
        if not s:
            akapit()
            continue
        if re.fullmatch(r'(?:#\S+\s*)+', s) or s.startswith('# '):
            continue
        dlugi = ODCINEK.search(s)
        if dlugi:
            dodatkowe = s[dlugi.start():].strip()
            linki_w_zaproszeniu = [adres(link) for link in LINK.findall(dodatkowe)]
            if all(film_yt(url)[0] for url in linki_w_zaproszeniu):
                filmy.extend(linki_w_zaproszeniu)
                s = s[:dlugi.start()].strip()
        s = SUB.sub('', ZAPROSZENIE.split(s, 1)[0].strip()).strip()
        wstep, znak, tytul_aktu = s.rpartition(' Źródło: ')
        if znak and tytul_aktu in AKTY:
            zrodlo(tytul_aktu, AKTY[tytul_aktu])
            s = wstep.strip()
        if not s or SMIECI.match(s):
            continue
        m = ROZDZIAL.match(s)
        if m and not LINK.search(s):
            akapit()
            rozdz.append((m.group(1), m.group(2).strip()))
            continue
        zr = ZRODLA.match(s)
        if zr or NAGLOWEK_ZRODEL.match(s):
            akapit()
            bibliografia = True
            s = s[zr.end():].strip() if zr else ''
            if not s:
                continue
        linki = list(LINK.finditer(s))
        if linki:
            akapit()
            k = 0
            for i, link in enumerate(linki):
                et = s[k:link.start()].strip(' \t;,')
                if i:
                    et = re.sub(r'^(?:i|oraz|and)\s+', '', et)
                elif etykiety:
                    et = podpis() + ' ' + et.lstrip(' -•*')
                elif not et and akapity and not bibliografia and len(akapity[-1]) <= 110 and not akapity[-1].endswith(('.', '?', '!')):
                    et = akapity.pop()
                zrodlo(et, adres(link.group()))
                k = link.end()
            ogon = s[k:].strip(' ,;:-')
            if ogon and ogon != '.':
                zrodlo(ogon)
        elif NAPISY_KONCOWE.match(s):
            akapit()
            if etykiety:
                zrodlo(podpis())
            uwagi.append(czyste(s))
        elif bibliografia:
            if etykiety and s.endswith(':') and etykiety[-1].endswith(':'):
                etykiety.pop()
            if etykiety and s.startswith(('-', '•')) and not etykiety[-1].endswith(':'):
                zrodlo(podpis())
            etykiety.append(s.lstrip('-•* '))
        elif re.match(r'^[-•*]\s+\S', s):
            akapit()
            akapity.append('- ' + czyste(s[1:]))
        else:
            bufor.append(s)
    akapit()
    if etykiety:
        zrodlo(podpis())
    return akapity, rozdz, zrodla, uwagi, list(dict.fromkeys(filmy))


def _pierwszy_akapit(md):
    blok = next((p for p in re.split(r'\n\s*\n', md) if p.strip() and not p.lstrip().startswith(('#', '-', '>'))), '')
    return czyste(re.sub(r'\[(.*?)\]\([^)]*\)', r'\1', blok).replace('*', ''))


def korekty(d):
    """Sprostowania należą do konkretnej publikacji. Nie zmieniamy odczytu numeru 153 w innych materiałach."""
    if d['id'] != 'Tv0RUALQpuk':
        return
    for i, (nazwa, link) in enumerate(d['_zrodla']):
        if link == 'https://monitorpolski.gov.pl/MP/1989/153' and 'zgromadzenia narodowego' in nazwa.casefold():
            d['_zrodla'][i] = ('Uchwała Zgromadzenia Narodowego z 19 lipca 1989 r. w sprawie wyboru prezydenta',
                               'https://monitorpolski.gov.pl/MP/1989/176')
            d['_uwagi'].append('Korekta z 20 grudnia 2026 r. W przypisie do wyboru prezydenta w 1989 r. '
                                'poprawiliśmy numer pozycji Monitora Polskiego ze 153 na 176.')
            d['_zmiana'] = max(data(d['_zmiana']), data('2026-12-20T04:15:00+01:00')).isoformat(timespec='seconds')
            break


def dane():
    """Powstaje tylko kopia w pamięci. Utrwalone wcześniej ścieżki pozostają bez zmian."""
    lista = []
    zajete = {a.url for a in HISTORIE}
    for d in wczytaj_filmy().values():
        if d.get('ukryty') or wstrzymany(d) or d.get('dzial') not in DZIALY:
            continue
        publikacja = data_publikacji(d.get('data'))
        if publikacja is None:
            print('pomijam film bez potwierdzonej daty publikacji', d.get('id'), file=sys.stderr)
            continue
        vid, slug = d['id'], d['slug']
        if not (re.fullmatch(r'[-\w]{11}', vid, re.ASCII) and re.fullmatch(r'[-a-z0-9_]+', slug)):
            raise ValueError(f'Niepoprawny identyfikator filmu lub ścieżka {vid!r}, {slug!r}')
        url = f"/{d['dzial']}/{slug}/"
        if url in zajete:
            raise ValueError(f'Dwa materiały pod adresem {url}')
        zajete.add(url)
        d['url'] = url
        d['tytul'] = naglowek(d['tytul']) or kanal(d['dzial'])
        d['jezyk'] = 'en' if d.get('jezyk') == 'en' else 'pl'
        d['typ'] = 'rolka' if d.get('typ') == 'rolka' else 'film'
        d['czas'] = max(0, int(d.get('czas') or 0))
        d['wyswietlenia'] = max(0, int(d.get('wyswietlenia') or 0))
        d['_data'] = publikacja
        d['data'] = d['_data'].isoformat(timespec='seconds')
        aktualizacja = data(d.get('zmiana') or d['data'])
        d['_zmiana'] = max(aktualizacja, d['_data']).isoformat(timespec='seconds')
        d['_yt'] = ('https://www.youtube.com/shorts/' if d['typ'] == 'rolka' else 'https://www.youtube.com/watch?v=') + vid
        d['_embed'] = 'https://www.youtube-nocookie.com/embed/' + vid
        tekst = NAPISY / (vid + '.txt')
        md = ARTYKULY / (vid + '.md')
        d['_napisy'] = czyste(tekst.read_text('utf-8-sig')) if tekst.exists() else ''
        d['_md'] = md.read_text('utf-8-sig').strip() if md.exists() else ''
        wynik = czytaj_opis(d.get('opis'))
        d['_tresc'], czasy, d['_zrodla'], d['_uwagi'], d['_odcinki'] = wynik
        korekty(d)
        d['_rozdzialy'] = rozdzialy(czasy, d['czas'])
        d['_min'] = f'/yt/{vid}.webp' if (MINIATURY / (vid + '.webp')).is_file() else ''
        d['_min_d'] = f'/yt/{vid}-d.webp' if (MINIATURY / (vid + '-d.webp')).is_file() else d['_min']
        d['_min'] = d['_min'] or d['_min_d']
        d['_obraz'] = ADRES + d['_min_d'] if d['_min_d'] else f'https://i.ytimg.com/vi/{vid}/hqdefault.jpg'
        d['_lead'] = _pierwszy_akapit(d['_md']) or next(iter(d['_tresc']), '')
        d['_tekst'] = d['_lead'] or d['_napisy'] or d['tytul']
        d['_pytania'] = [s for _, s in d['_rozdzialy']]
        d['_slowa'] = set(slowa(d['tytul'] + ' ' + d['_tekst'][:250])) - POMIJANE
        d['_slowa_tytulu'] = set(slowa(d['tytul'])) - POMIJANE
        lista.append(d)
    lista.sort(key=lambda d: d['_data'], reverse=True)
    powtorki = Counter(x['tytul'] for x in lista)
    opisy = Counter(skrot(x['_tekst']) for x in lista)
    wystapienia_tytulow = Counter()
    wystapienia_opisow = Counter()
    for d in lista:
        d['_wersja'] = powtorki[d['tytul']] > 1
        sygnatura = warszawa(d['data']).strftime('%d.%m.%Y, %H:%M')
        d['_nazwa'] = d['tytul'] + (' · ' + sygnatura if d['_wersja'] else '')
        wystapienia_tytulow[d['_nazwa']] += 1
        nr = wystapienia_tytulow[d['_nazwa']]
        if nr > 1:
            d['_nazwa'] += f' · wydanie {nr}'
        poczatek = ''
        if opisy[skrot(d['_tekst'])] > 1:
            poczatek = kanal(d['dzial']) + ' · ' + sygnatura + '. '
        d['_opis'] = poczatek + skrot(d['_tekst'], 170 - len(poczatek))
        wystapienia_opisow[d['_opis']] += 1
        nr_opisu = wystapienia_opisow[d['_opis']]
        if nr_opisu > 1:
            poczatek += f'Wydanie {nr_opisu}. '
            d['_opis'] = poczatek + skrot(d['_tekst'], 170 - len(poczatek))
    return lista


POMIJANE = set('jak jakie jakim jakim jest jestesmy jeden jedno dlatego dlaczego ten tego tych nie ale kiedy dlaczego gdzie co gdyby kto czy przez ile w na po przestal sie za bo by do i lub mozna z do od w ze tak tym moze ktory ktora ktore bardziej raz jego dwa albo naprawde mowi dla mial dlaczego prof sprawdzamy tylko to tez jeden najpierw tego nagle stalo sa bylo ktorych czym ma jest nad sa czlowiek czlowieka ktora te jako pod ktorym rok roku mozna jaki razy'.split())


def adresy_archiwalne(filmy):
    """Przekieruj tylko potwierdzone zamiany z publicznym, aktualnym celem."""
    po_id = {d['id']: d for d in filmy}
    zajete = {d['url'] for d in filmy} | {a.url for a in HISTORIE}
    wynik = {f'/filmy/{slug}/': po_id[KODY['kody'][kod]]['url']
             for slug, kod in KODY['stare_filmy'].items() if KODY['kody'][kod] in po_id}
    for stary in wczytaj_filmy().values():
        if not (stary.get('przekieruj') is True and stary.get('ukryty')):
            continue
        cel = po_id.get(stary.get('zastapiony_przez'))
        if not cel:
            continue
        dzial, slug = stary['dzial'], stary['slug']
        if (dzial not in DZIALY or dzial != cel['dzial'] or stary.get('typ') != cel['typ']
                or not re.fullmatch(r'[-a-z0-9_]+', slug)):
            raise ValueError(f'Niepoprawne zastąpienie filmu {stary["id"]}')
        adres = f'/{dzial}/{slug}/'
        if adres == cel['url']:
            continue
        if adres in zajete or adres in wynik:
            raise ValueError(f'Zajęty adres dawnej wersji {adres}')
        wynik[adres] = cel['url']
    return wynik


def powiazane(d, wszystkie, n=5):
    """Temat, potem ten sam kanał. Nie sugeruj drugi raz właśnie otwartego filmu."""
    def punkty(k):
        wspolne = d['_slowa_tytulu'] & k['_slowa_tytulu']
        kontekst = d['_slowa'] & k['_slowa']
        return (sum(7 if len(w) > 3 else 3 for w in wspolne) +
                sum(2 for w in kontekst if len(w) > 3) +
                (3 if k['dzial'] == d['dzial'] else 0))
    kolejnosc = sorted((x for x in wszystkie if x['id'] != d['id']),
                       key=lambda k: (punkty(k), k['typ'] == 'film', k['_data']), reverse=True)
    return rozne(kolejnosc, n, {d['tytul']})


def rozne(filmy, n, pomin=None):
    byly = set(pomin or ())
    wybrane = []
    for film in filmy:
        if film['tytul'] in byly:
            continue
        wybrane.append(film)
        byly.add(film['tytul'])
        if len(wybrane) == n:
            break
    return wybrane


def do_artykulu(tekst, indeks):
    return [indeks[vid] for k in (tekst.long, tekst.short)
            if k and (vid := KODY['kody'].get(k)) in indeks]


def teksty_filmu(d):
    return [a for a in HISTORIE if any(k and KODY['kody'].get(k) == d['id'] for k in (a.long, a.short))]
