"""Karty odsyłaczy do rolek. Ten sam pionowy kadr co w odtwarzaczu i tytuł obok niego."""
from __future__ import annotations

import hashlib
from functools import lru_cache
from io import BytesIO

from PIL import Image, ImageDraw, ImageFont, ImageOps

from wspolne import DZIALY, KORZEN
from wydanie import format_czas, warszawa

FONT = KORZEN / 'static/font/krotko-karty-800.ttf'
KOLOR = {'fakty': '#e3342f', 'historia': '#f39021', 'nauka': '#22b0e6'}
PAPIER = '#faf9f6'
ATRAMENT = '#141517'


@lru_cache(maxsize=32)
def kroj(px):
    # Wczytanie z pamięci nie trzyma uchwytów do pliku na Windows.
    return ImageFont.truetype(BytesIO(FONT.read_bytes()), px, layout_engine=ImageFont.Layout.BASIC)


@lru_cache(maxsize=512)
def znak(c):
    # Nowy tytuł zawierający znaki spoza fontu może nadal użyć oryginalnej miniatury.
    f = kroj(36)
    return bytes(f.getmask(c)) != bytes(f.getmask('\uffff'))


def podzial(tekst):
    """Łam polski tytuł możliwie równo, bez samotnego 'w' albo 'z' na końcu wiersza."""
    if len(tekst) > 160 or not all(znak(c) for c in set(tekst) if not c.isspace()):
        return None
    wyrazy = []
    bufor = ''
    for w in tekst.split():
        if w.lower() in ('w', 'z', 'i', 'o', 'a', 'u'):
            bufor += w + ' '
        else:
            wyrazy.append(bufor + w)
            bufor = ''
    if bufor:
        wyrazy.append(bufor.strip())
    if not wyrazy:
        return None
    n = len(wyrazy)
    for px in range(76, 35, -2):
        f = kroj(px)
        g = f.getlength(' ')
        szer = [f.getlength(w) for w in wyrazy]
        if max(szer) > 710:
            continue
        koszty = [(float('inf'), []) for _ in range(n)] + [(0, [])]
        for a in range(n-1, -1, -1):
            suma = 0
            for b in range(a, n):
                suma += szer[b] + (g if b > a else 0)
                if suma > 710:
                    break
                koszt, dalej = koszty[b+1]
                cena = koszt + (710 - suma)**2 + 120000
                if cena < koszty[a][0]:
                    koszty[a] = (cena, [' '.join(wyrazy[a:b+1]), *dalej])
        linie = koszty[0][1]
        odstep = round(px * 1.17)
        if linie and odstep * len(linie) <= 360 and max(f.getlength(w) for w in linie) <= 716:
            return f, linie, odstep
    return None


def karta(plik, dzial, tytul, czas, data=''):
    sklad = podzial(tytul)
    if not sklad:
        return None
    with Image.open(plik) as kadr:
        if kadr.width >= kadr.height:
            return None
        obraz = Image.new('RGB', (1200, 630), PAPIER)
        r = ImageDraw.Draw(obraz)
        r.rectangle((846, 0, 1199, 629), fill='#121316')
        pion = ImageOps.contain(kadr, (354, 630), method=Image.Resampling.LANCZOS)
        obraz.paste(pion, (846 + (354 - pion.width)//2, (630 - pion.height)//2))
    kolor = KOLOR[dzial]
    r.rectangle((64, 77, 84, 97), fill=kolor)
    nazwa = DZIALY[dzial]['nazwa']
    r.text((101, 100), nazwa, fill=ATRAMENT, font=kroj(38), anchor='ls')
    x = 113 + round(kroj(38).getlength(nazwa))
    r.rectangle((x, 59, x + 150, 114), fill='#080809')
    r.text((x+10, 100), 'Krótko', fill='white', font=kroj(38), anchor='ls')

    f, linie, odstep = sklad
    y = 309 - (len(linie) - 1) * odstep // 2 + round(f.size * .34)
    for linia in linie:
        r.text((61, y), linia, fill=ATRAMENT, font=f, anchor='ls')
        y += odstep

    r.line((64, 508, 775, 508), fill='#cfceca', width=2)
    r.polygon([(66, 547), (66, 574), (88, 560)], fill=ATRAMENT)
    etykieta = 'Rolka' + ('   ·   ' + format_czas(czas) if czas else '')
    if data:
        etykieta += '   ·   ' + warszawa(data).strftime('%d.%m.%Y %H:%M')
    r.text((110, 570), etykieta, fill=ATRAMENT, font=kroj(25 if data else 29), anchor='ls')
    r.text((775, 570), 'krotko.co', fill='#57585b', font=kroj(29), anchor='rs')
    return obraz


def zbuduj(katalog, filmy):
    """Odsyłacze społecznościowe mają osobne adresy. Nie zmieniamy miniaturek wideo."""
    for d in filmy:
        if d['typ'] != 'rolka' or not d['_min_d']:
            continue
        kadr = katalog / d['_min_d'].lstrip('/')
        grafika = karta(kadr, d['dzial'], d['tytul'], d['czas'], d['data'] if d['_wersja'] else '')
        if grafika is None:
            continue
        bufor = BytesIO()
        grafika.save(bufor, format='JPEG', quality=89, subsampling=0, optimize=True)
        dane = bufor.getvalue()
        nazwa = d['id'] + '-' + hashlib.sha256(dane).hexdigest()[:10] + '.jpg'
        doc = katalog / 'karty' / nazwa
        doc.parent.mkdir(exist_ok=True)
        doc.write_bytes(dane)
        d['_karta'] = '/karty/' + nazwa
