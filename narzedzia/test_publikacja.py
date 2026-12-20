"""Izolowane testy katalogu, bez YouTube i bez zapisywania do katalogów projektu."""
from contextlib import redirect_stdout, redirect_stderr, ExitStack
from datetime import datetime, timezone, timedelta
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import pelne
import rss
import wspolne
import wydanie


DATA = '2020-12-19T13:25:00+00:00'
VID = 'abcdefgYYYY'
STARY = 'abcdefgXXXX'
NOWY = 'abcdefgZZZZ'
DZIAL = {'nauka': wspolne.DZIALY['nauka']}


def film(vid=VID, **extra):
    return dict(id=vid, tytul='Film', opis='Pełny opis', slug='film-' + vid.lower(),
                dzial='nauka', typ='film', jezyk='pl', **extra)


def wpis(vid, data, opis='Pełny opis'):
    title = '<title>Film</title>'
    opis = '' if opis is None else f'<media:group><media:description>{opis}</media:description></media:group>'
    kiedy = '' if data is None else f'<published>{data}</published>'
    return f'<entry><yt:videoId>{vid}</yt:videoId>{title}{kiedy}{opis}</entry>'


class Publikacja(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.tmp = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        stack.enter_context(patch.object(wspolne, 'FILMY', self.tmp / 'filmy'))
        for mod in (rss, pelne):
            stack.enter_context(patch.object(mod, 'DZIALY', DZIAL))
            stack.enter_context(patch.object(mod, 'miniatura', return_value=True))
        stack.enter_context(patch.object(pelne, 'NAPISY', self.tmp / 'napisy'))
        stack.enter_context(patch.object(pelne, 'ARTYKULY', self.tmp / 'artykuly'))
        stack.enter_context(patch.object(pelne, 'napisy_auto'))
        stack.enter_context(patch.object(pelne, 'katalog_produkcji', return_value={}))
        stack.enter_context(redirect_stdout(StringIO()))
        stack.enter_context(redirect_stderr(StringIO()))

    def rss(self, entries):
        b = ('<feed xmlns="http://www.w3.org/2005/Atom" xmlns:yt="http://www.youtube.com/xml/schemas/2015" '
             'xmlns:media="http://search.yahoo.com/mrss/">' + entries + '</feed>').encode('utf-8')
        with patch.object(rss, 'pobierz', return_value=b), patch.object(rss, 'zapowiedz', return_value=False):
            rss.main()
        return wspolne.wczytaj_filmy()

    def pelne(self, vid=VID, **kwargs):
        listing = {vid: dict(typ='film', status='not_live')}
        info = dict(title='Odcinek', description='Opis wydawcy', **kwargs)
        (self.tmp / f'{vid}.info.json').write_text(json.dumps(info), 'utf-8')
        with patch.object(pelne, 'lista_kanalu', return_value=listing), \
                patch('sys.argv', ['pelne.py', '--z-katalogu=' + str(self.tmp)]):
            pelne.main()
        return wspolne.wczytaj_filmy()

    def test_pelne_bez_daty(self):
        self.assertEqual(self.pelne(upload_date='20200105'), {})

    def test_pierwszenstwo_publicznej_premiery(self):
        start = int(datetime.fromisoformat(DATA).timestamp())
        self.assertEqual(self.pelne(timestamp=start - 3600, release_timestamp=start)[VID]['data'], DATA)

    def test_bez_znacznika_zachowaj_date_i_adres_z_rss(self):
        first = self.rss(wpis(VID, DATA))[VID]
        second = self.pelne(duration=360)[VID]
        self.assertEqual((second['data'], second['slug'], second['czas']), (DATA, first['slug'], 360))

    def test_uszkodzone_pola(self):
        for value in ('brak', '', None, 0, '9999-12-31T12:00:00+00:00', {}):
            with self.subTest(value=value):
                self.assertIsNone(wspolne.data_publikacji(value))
        for value in (0, -3, 'nie-ma', 10**30, None):
            self.assertIsNone(pelne.data_szczegolow({'timestamp':value}))

    def test_przyszla_premiera(self):
        future = datetime.now(timezone.utc) + timedelta(days=1)
        self.assertEqual(self.pelne(timestamp=1250000000, release_timestamp=future.timestamp()), {})
        self.assertEqual(self.rss(wpis(VID, future.isoformat())), {})

    def test_rss_odtwarza_date_bez_zmiany_tytulu(self):
        wspolne.zapisz_film(film(czas=23, pelne=True))
        item = self.rss(wpis(VID, DATA))[VID]
        self.assertEqual((item['data'], item['czas'], item['pelne']), (DATA, 23, True))

    def test_rss_bez_opisu(self):
        wspolne.zapisz_film(film(czas=23, pelne=True))
        item = self.rss(wpis(VID, DATA, None))[VID]
        self.assertEqual(item['opis'], 'Pełny opis')

    def test_rss_nie_zatrzymuj_pozostalych_odcinkow(self):
        for value in ('wczoraj', None, ''):
            wyn = self.rss(wpis(VID, value) + wpis(NOWY, DATA))
            self.assertEqual(list(wyn), [NOWY])

    def test_archiwalna_wersja_nie_moze_wrocic(self):
        wspolne.zapisz_film(film(STARY, ukryty=True, zastapiony_przez=NOWY, data=DATA))
        self.rss(wpis(STARY, DATA, 'Nowy opis'))
        old = self.pelne(STARY, timestamp=1608384300)[STARY]
        self.assertTrue(old['ukryty'])
        self.assertEqual(old['opis'], 'Pełny opis')
        self.assertEqual(wydanie.dane(), [])

    def test_dawne_dane_nie_blokuja_budowy(self):
        for d in [film(), film(STARY, data=DATA, zastapiony_przez=NOWY), film(NOWY, data=DATA)]:
            wspolne.zapisz_film(d)
        self.assertEqual([x['id'] for x in wydanie.dane()], [NOWY])

    def test_prywatny_film_i_zapowiedz(self):
        for availability in ('private','unlisted','premium_only','needs_auth'):
            self.assertEqual(self.pelne(timestamp=1608384300, availability=availability), {})
        self.assertEqual(self.pelne(timestamp=1608384300, live_status='is_upcoming'), {})

    def test_blad_kanalu_nie_ukrywa_materialow(self):
        wspolne.zapisz_film(film(data=DATA))
        with patch.object(pelne.subprocess, 'run', return_value=pelne.subprocess.CompletedProcess([], 3)):
            with self.assertRaises(RuntimeError):
                pelne.lista_kanalu('test')
        self.assertFalse(wspolne.wczytaj_filmy()[VID].get('ukryty'))

    def test_nowe_premiery_nie_maskuja_ubytku_calej_zakladki(self):
        filmy = {str(i):dict(dzial='historia', typ='rolka') for i in range(18)}
        filmy.update({str(i):dict(dzial='nauka', typ='film') for i in range(18,43)})
        statusy = {str(i):dict(status='NA') for i in range(18,43)}
        statusy.update({str(i):dict(status='is_upcoming') for i in range(43,75)})
        self.assertEqual(pelne.niepelne_zakladki(filmy, statusy), {('historia','rolka')})

    def test_pojedynczy_ubytek_na_kompletnej_liscie(self):
        filmy = {str(i):film() for i in range(10)}
        obecne = {str(i):dict(status='NA') for i in range(9)}
        self.assertFalse(pelne.niepelne_zakladki(filmy, obecne))

    def test_wstrzymany_odcinek_nie_wraca_z_metadanych(self):
        wspolne.zapisz_film(film(ukryty=True, wstrzymany=True, data=DATA))
        self.rss(wpis(VID, DATA, 'Nowa wersja opisu'))
        wynik = self.pelne(availability='public', timestamp=1608384300)
        self.assertTrue(wynik[VID]['ukryty'])
        self.assertEqual(wynik[VID]['opis'], 'Pełny opis')
        self.assertEqual(wydanie.dane(), [])

    def test_brak_rolek_nie_usuwa_ich_przy_odswiezaniu_filmow(self):
        rolka = film(STARY, data=DATA)
        rolka['typ'] = 'rolka'
        wspolne.zapisz_film(rolka)
        wszystkie = self.pelne(availability='public', timestamp=1608384300)
        self.assertEqual(set(wszystkie), {VID,STARY})
        self.assertFalse(wszystkie[STARY].get('ukryty'))

    def test_brak_zbednego_nadpisania_pliku(self):
        wspolne.zapisz_film(film(data=DATA))
        with patch.object(Path, 'write_text', side_effect=AssertionError('zbędny zapis')):
            wspolne.zapisz_film(film(data=DATA))


if __name__ == '__main__':
    unittest.main()
