"""Dopisuje nowe filmy z kanałów RSS YouTube trzech kanałów Krótko.

Działa w GitHub Actions co godzinę i lokalnie. Nie nadpisuje danych, które
dopisał pełny przebieg lokalny (pelne.py), tylko dodaje filmy, których jeszcze nie ma,
i odświeża tytuł, opis i datę aktualizacji.
"""
import io, sys, time, urllib.request, xml.etree.ElementTree as ET
from wspolne import *

NS = {'a': 'http://www.w3.org/2005/Atom', 'yt': 'http://www.youtube.com/xml/schemas/2015',
      'media': 'http://search.yahoo.com/mrss/'}
UA = {'User-Agent': 'Mozilla/5.0 (krotko.co; aktualizacja listy filmow)', 'Accept-Language': 'pl'}


def pobierz(url, proby=3):
    for i in range(proby):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                return r.read()
        except Exception as e:
            if i == proby - 1:
                print('blad', url, e, file=sys.stderr)
                return None
            time.sleep(3 * (i + 1))


def miniatura(id, rolka, nadpisz=False):
    """Zapisuje static/yt/<id>.webp (rolka 9:16, film 16:9) i dla filmu <id>-d.webp."""
    from PIL import Image
    MINIATURY.mkdir(parents=True, exist_ok=True)
    cel = MINIATURY / f'{id}.webp'
    if cel.exists() and not nadpisz:
        return True
    kandydaci = (['oar2.jpg', 'hq720.jpg', 'hqdefault.jpg'] if rolka else ['maxresdefault.jpg', 'sddefault.jpg', 'hqdefault.jpg'])
    for k in kandydaci:
        b = pobierz(f'https://i.ytimg.com/vi/{id}/{k}', proby=1)
        if not b or len(b) < 2000:
            continue
        im = Image.open(io.BytesIO(b)).convert('RGB')
        w, h = im.size
        if k == 'maxresdefault.jpg' and w < 1000:
            continue
        cel_prop = 9 / 16 if rolka else 16 / 9
        if w / h > cel_prop:   # za szerokie: przytnij boki
            nw = int(h * cel_prop)
            im = im.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
        else:                  # za wysokie: przytnij górę i dół (paski z hqdefault)
            nh = int(w / cel_prop)
            im = im.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))
        if rolka:
            im.resize((405, 720), Image.LANCZOS).save(cel, 'WEBP', quality=78)
        else:
            im.resize((640, 360), Image.LANCZOS).save(cel, 'WEBP', quality=78)
            duzy = im if im.size[0] <= 1280 else im.resize((1280, 720), Image.LANCZOS)
            duzy.save(MINIATURY / f'{id}-d.webp', 'WEBP', quality=80)
        return True
    return False


def zapowiedz(id):
    """True, gdy film to zaplanowana premiera, której jeszcze nie ma."""
    b = pobierz(f'https://www.youtube.com/watch?v={id}&hl=pl', proby=1)
    if not b:
        return False
    t = b.decode('utf-8', 'ignore')
    return '"isUpcoming":true' in t or 'upcomingEventData' in t


def main():
    filmy = wczytaj_filmy()
    zajete = {(d['dzial'], d['slug']) for d in filmy.values() if d.get('slug')}
    nowe = 0
    for dzial, k in DZIALY.items():
        b = pobierz(f"https://www.youtube.com/feeds/videos.xml?channel_id={k['kanal']}")
        if not b:
            continue
        root = ET.fromstring(b)
        for e in root.findall('a:entry', NS):
            id = e.find('yt:videoId', NS).text
            tytul = e.find('a:title', NS).text or ''
            link = e.find('a:link', NS).get('href', '')
            grupa = e.find('media:group', NS)
            opis = grupa.find('media:description', NS).text or ''
            data = e.find('a:published', NS).text
            stat = grupa.find('media:community/media:statistics', NS)
            wysw = int(stat.get('views', 0)) if stat is not None else 0
            d = filmy.get(id)
            if d is None:
                if zapowiedz(id):
                    print('premiera, pomijam', id, tytul)
                    continue
                d = dict(id=id, dzial=dzial, typ='rolka' if '/shorts/' in link else 'film',
                         tytul=tytul, opis=opis, data=data, jezyk=jezyk(tytul, opis), zrodlo='rss', wyswietlenia=wysw)
                nadaj_slug(d, zajete)
                nowe += 1
                print('nowy', dzial, d['typ'], id, tytul)
            else:
                if d.get('tytul') == tytul and d.get('opis') == opis:
                    continue
                d['tytul'], d['opis'] = tytul, opis
                d['wyswietlenia'] = max(wysw, d.get('wyswietlenia', 0))
            d['miniatura'] = miniatura(id, d['typ'] == 'rolka')
            zapisz_film(d)
    print('nowe filmy:', nowe)


if __name__ == '__main__':
    main()
