"""Rozpoczynanie odtwarzania od wybranego akapitu.

Czasy odnoszą się do dokładnej wersji zapisu. Gdy pojawi się inna wersja
napisów, strona pokaże aktualną treść bez nieaktualnych odsyłaczy.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from wspolne import NAPISY, tekst_z_napisow


def _sha(s):
    return hashlib.sha256(s.encode('utf-8')).hexdigest()


def podziel(srt, rozdzialy):
    """Przy zachowaniu granic rozdziałów łącz krótkie napisy po całych zdaniach."""
    bloki = re.split(r'\n[ \t]*\n', srt.replace('\r', '').strip())
    lista, r = [], -1
    tekst, poczatek, poprzedni = '', 0, -1
    for blok in bloki:
        m = re.search(r'^(\d+):(\d\d):(\d\d)[,.]\d{3}\s+-->', blok, re.M)
        if not m:
            raise ValueError('Brak czasu początku napisu')
        h, minuty, s = map(int, m.groups())
        sek = 3600*h + 60*minuty + s
        if sek < poprzedni or minuty > 59 or s > 59:
            raise ValueError('Kolejność napisów')
        poprzedni = sek
        zdanie = tekst_z_napisow(blok)
        if not zdanie:
            continue
        rozdzial = max((i for i, (t, _) in enumerate(rozdzialy) if t <= sek), default=-1)
        if tekst and sek > poczatek and (
                r != rozdzial or len(tekst) >= 450
                or (len(tekst) >= 214 and re.search(r'[?!.…][)”»"]?$', tekst))):
            lista.append((poczatek, tekst))
            tekst = ''
        if not tekst:
            poczatek, r = sek, rozdzial
        tekst = (tekst + ' ' + zdanie).strip()
    if tekst:
        lista.append((poczatek, tekst))
    if not lista:
        raise ValueError('Puste napisy')
    zapis = ' '.join(x for _, x in lista)
    if zapis != tekst_z_napisow(srt):
        raise ValueError('Tekst napisów po podziale różni się od oryginału')
    return zapis, {'sha256': _sha(zapis), 'akapity': [[sek, len(x)] for sek, x in lista]}


def wczytaj(d, katalog: Path = NAPISY):
    tekst = d.get('_napisy')
    if not tekst or not d.get('czas'):
        return []
    plik = katalog / (d['id'] + '.minuty.json')
    if not plik.is_file():
        return []
    try:
        dane = json.loads(plik.read_text('utf-8'))
        if dane['sha256'] != _sha(tekst):
            return []
        lista, i = [], 0
        for sek, dl in dane['akapity']:
            if (type(sek) is not int or type(dl) is not int or dl < 1
                    or not 0 <= sek < d['czas'] or (lista and sek <= lista[-1][0])):
                return []
            p = tekst[i:i+dl]
            if len(p) != dl or p != p.strip():
                return []
            lista.append((sek, p))
            i += dl+1
        return lista if tekst == ' '.join(p for _, p in lista) else []
    except (OSError, ValueError, TypeError, KeyError):
        return []
