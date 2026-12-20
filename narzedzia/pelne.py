"""Pełny przebieg lokalny (komputer Bartosza, Harmonogram zadań Windows).

1. Lista wszystkich filmów i rolek trzech kanałów (yt-dlp, bez limitu 15 pozycji z RSS).
2. Dla filmów bez kompletu danych: opis, data, długość i napisy z YouTube.
3. Gdy YouTube nie ma napisów: napisy SRT z katalogów produkcji (lokalne.json).
4. Artykuły redakcyjne *-artykul.md z katalogów produkcji, dopasowane po tytule.
5. Miniatury.

Użycie: python narzedzia/pelne.py [--wszystko]
"""
import json, subprocess, sys, tempfile, shutil, re
from datetime import datetime, timezone
from pathlib import Path
from wspolne import *
from rss import miniatura

LOKALNE = Path(__file__).with_name('lokalne.json')
YTDLP = shutil.which('yt-dlp') or 'yt-dlp'


def lista_kanalu(kanal):
    wynik = {}
    for zakladka, typ in (('videos', 'film'), ('shorts', 'rolka')):
        p = subprocess.run([YTDLP, '--flat-playlist', '--no-warnings', '--print', '%(id)s|%(live_status)s|%(availability)s',
                            f'https://www.youtube.com/channel/{kanal}/{zakladka}'],
                           capture_output=True, text=True, encoding='utf-8', errors='ignore')
        if p.returncode:
            raise RuntimeError(f'Niepełny odczyt kanału {kanal}, zakładka {zakladka}')
        for l in p.stdout.splitlines():
            id, status, dost = (l.split('|') + ['', ''])[:3]
            if re.fullmatch(r'[-_a-zA-Z0-9]{11}', id) and dost in ('', 'NA', 'public'):
                wynik[id] = dict(typ=typ, status=status)
    return wynik


def pobierz_szczegoly(ids, katalog):
    if not ids:
        return
    lista = katalog / 'adresy.txt'
    lista.write_text('\n'.join(f'https://www.youtube.com/watch?v={i}' for i in ids), 'utf-8')
    subprocess.run([YTDLP, '--skip-download', '--write-info-json', '--no-write-playlist-metafiles',
                    '--write-subs', '--sub-langs', 'pl,en', '--sub-format', 'vtt/srt/best',
                    '--sleep-requests', '1', '--sleep-subtitles', '2', '--ignore-errors', '--no-warnings',
                    '-o', str(katalog / '%(id)s.%(ext)s'), '-a', str(lista)],
                   capture_output=True, text=True, encoding='utf-8', errors='ignore')


def napisy_auto(ids, katalog):
    """Napisy automatyczne tylko w języku oryginału (bez tłumaczeń, które YouTube szybko blokuje)."""
    for id, lang in ids:
        subprocess.run([YTDLP, '--skip-download', '--write-auto-subs', '--sub-langs', lang, '--sub-format', 'vtt',
                        '--sleep-subtitles', '2', '--no-warnings', '-o', str(katalog / '%(id)s.%(ext)s'),
                        f'https://www.youtube.com/watch?v={id}'], capture_output=True)


def norm(t):
    t = slug(t, 400)
    return t


def katalog_produkcji():
    """{znormalizowany tytuł: (srt, artykul.md)} z katalogów podanych w lokalne.json."""
    if not LOKALNE.exists():
        return {}
    cfg = json.loads(LOKALNE.read_text('utf-8'))
    out = {}
    for kat in cfg.get('produkcja', []):
        for txt in Path(kat).rglob('*.txt'):
            if any(x in txt.name for x in ('podpis', 'dane', 'log')):
                continue
            try:
                pierwsza = txt.read_text('utf-8-sig').strip().splitlines()[0]
            except Exception:
                continue
            tytul = re.sub(r'^(tytuł|tytul|title)\s*:\s*', '', pierwsza, flags=re.I).strip()
            srt = next(iter(sorted(txt.parent.glob('*.srt'))), None)
            md = next(iter(sorted(txt.parent.glob('*artykul.md'))), None)
            if md:
                h = md.read_text('utf-8-sig').strip().splitlines()[0].lstrip('# ').strip()
                out.setdefault(norm(h), (srt, md))
            out.setdefault(norm(tytul), (srt, md))
    return out


def data_szczegolow(j, znana=None):
    """Czas premiery lub publikacji. upload_date może poprzedzać premierę."""
    if data_publikacji(znana):
        return znana
    for pole in ('release_timestamp', 'timestamp'):
        try:
            ts = int(j.get(pole))
            if ts < 1:
                continue
            when = datetime.fromtimestamp(ts, timezone.utc)
        except (OverflowError, OSError, TypeError, ValueError):
            continue
        if when > datetime.now(timezone.utc):
            return None
        return when.isoformat(timespec='seconds')
    return None


def niepelne_zakladki(filmy, widoczne):
    """Sprawdź poprzednie ID osobno dla każdego kanału i rodzaju nagrania.

    Kolejne zaplanowane premiery i nowe filmy z innych kanałów potrafią
    ukryć brak całej zakładki Shorts w wynikach odczytu.
    """
    grupy = {}
    for vid, d in filmy.items():
        if not d.get('ukryty') and not wstrzymany(d):
            grupy.setdefault((d['dzial'], d['typ']), set()).add(vid)
    braki = set()
    for para, znane in grupy.items():
        znalezione = sum(1 for vid in znane if vid in widoczne
                         and widoczne[vid].get('status') != 'is_upcoming')
        if znalezione < len(znane) * 0.8:
            print('niepełna zakładka, zachowuję poprzednie nagrania', *para, znalezione, '/', len(znane))
            braki.add(para)
    return braki


def main():
    wszystko = '--wszystko' in sys.argv
    filmy = wczytaj_filmy()
    zajete = {(d['dzial'], d['slug']) for d in filmy.values() if d.get('slug')}
    gotowy = next((a.split('=',1)[1] for a in sys.argv if a.startswith('--z-katalogu=')), None)
    tmp = Path(gotowy) if gotowy else Path(tempfile.mkdtemp(prefix='krotko-'))
    widoczne = {}
    for dzial, k in DZIALY.items():
        lst = lista_kanalu(k['kanal'])
        print(dzial, len(lst), 'pozycji na kanale')
        for id, v in lst.items():
            widoczne[id] = dict(v, dzial=dzial)

    niepelne = niepelne_zakladki(filmy, widoczne)

    do_pobrania = [id for id, v in widoczne.items()
                   if v['status'] not in ('is_upcoming',)
                   and not wstrzymany(filmy.get(id, {}))
                   and (wszystko or id not in filmy or not filmy[id].get('pelne')
                        or filmy[id].get('ukryty') or not data_publikacji(filmy[id].get('data'))
                        or not (NAPISY / f'{id}.txt').exists())]
    print('szczegóły do pobrania:', len(do_pobrania))
    if not gotowy:
        pobierz_szczegoly(do_pobrania, tmp)

    prod = katalog_produkcji()
    bez_napisow = []
    for id in do_pobrania:
        info = tmp / f'{id}.info.json'
        if not info.exists():
            continue
        j = json.loads(info.read_text('utf-8'))
        if j.get('live_status') == 'is_upcoming' or j.get('availability') not in (None, 'public'):
            continue
        d = filmy.get(id) or dict(id=id)
        data = data_szczegolow(j, d.get('data'))
        if not data:
            print('odkładam film do odczytu daty publikacji', id)
            continue
        d['data'] = data
        d.update(dzial=widoczne[id]['dzial'], typ=widoczne[id]['typ'], tytul=j.get('title', ''),
                 opis=j.get('description', ''), czas=j.get('duration') or 0, pelne=True, ukryty=False,
                 wyswietlenia=j.get('view_count') or 0)
        d['jezyk'] = (j.get('language') or '')[:2] or jezyk(d['tytul'], d['opis'])
        if d['jezyk'] not in ('pl', 'en'):
            d['jezyk'] = jezyk(d['tytul'], d['opis'])
        nadaj_slug(d, zajete)
        filmy[id] = d
        # napisy z YouTube
        sub = next(iter(sorted(tmp.glob(f'{id}.{d["jezyk"]}*.vtt'))), None) or next(iter(sorted(tmp.glob(f'{id}.*.vtt'))), None)
        lok = prod.get(norm(d['tytul']))
        if lok and lok[0] and lok[0].exists():
            sub = lok[0]  # tekst lektora z produkcji jest dokładniejszy niż napisy z YouTube
        if sub:
            NAPISY.mkdir(parents=True, exist_ok=True)
            surowe = sub.read_text('utf-8-sig', errors='ignore')
            (NAPISY / f'{id}.txt').write_text(tekst_z_napisow(surowe) + '\n', 'utf-8')
            d['napisy_zrodlo'] = zrodlo_napisow(surowe, sub)
        elif not (NAPISY / f'{id}.txt').exists():
            bez_napisow.append((id, d['jezyk']))
        if lok and lok[1] and not (ARTYKULY / f'{id}.md').exists():
            ARTYKULY.mkdir(exist_ok=True)
            shutil.copyfile(lok[1], ARTYKULY / f'{id}.md')
            print('artykuł z produkcji', id, lok[1].name)

    if bez_napisow:
        print('napisy automatyczne dla', len(bez_napisow))
        napisy_auto(bez_napisow, tmp)
        for id, lang in bez_napisow:
            sub = next(iter(sorted(tmp.glob(f'{id}.{lang}*.vtt'))), None)
            if sub:
                (NAPISY / f'{id}.txt').write_text(tekst_z_napisow(sub.read_text('utf-8', errors='ignore')) + '\n', 'utf-8')
                filmy[id]['napisy_zrodlo'] = 'auto'

    # filmy, które zniknęły z kanału (usunięte albo prywatne), chowamy, nie kasujemy
    for id, d in filmy.items():
        if wstrzymany(d):
            d['ukryty'] = True
        elif id not in widoczne and not d.get('ukryty') and (d['dzial'], d['typ']) not in niepelne:
            d['ukryty'] = True
            print('ukryty', id, d.get('tytul'))
    for d in filmy.values():
        if 'dzial' in d and 'tytul' in d:
            if not d.get('ukryty'):
                d['miniatura'] = miniatura(d['id'], d['typ'] == 'rolka')
            zapisz_film(d)
    if not gotowy:
        shutil.rmtree(tmp, ignore_errors=True)
    print('gotowe:', len([d for d in filmy.values() if not d.get('ukryty')]), 'widocznych filmów')


if __name__ == '__main__':
    main()
