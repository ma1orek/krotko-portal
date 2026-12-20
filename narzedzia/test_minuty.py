"""Użycie: python narzedzia/test_minuty.py"""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest

from minuty import podziel, wczytaj
from wspolne import tekst_z_napisow


class Minuty(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.file = self.root / 'odcinek.minuty.json'
        self.srt = ('1\n00:00:00,500 --> 00:00:01,900\nMój zegarek.\n\n'
                    '2\n00:00:03,005 --> 00:00:03,877\nTwój zegarek.\n\n'
                    '3\n00:01:07,810 --> 00:01:08,222\nKtóra godzina?\n')
        zapis, self.data = podziel(self.srt, [(0, 'Start'), (67, 'Pytanie')])
        self.assertEqual(zapis, tekst_z_napisow(self.srt))
        self.post = dict(id='odcinek', czas=69, _napisy=zapis)
        self.save(self.data)

    def save(self, data):
        self.file.write_text(json.dumps(data), 'utf-8')

    def test_podzial_w_rozdziale(self):
        self.assertEqual(wczytaj(self.post, self.root),
                         [(0, 'Mój zegarek. Twój zegarek.'), (67, 'Która godzina?')])

    def test_zmienione_napisy(self):
        self.post['_napisy'] = self.post['_napisy'].replace('Mój', 'Jej')
        self.assertFalse(wczytaj(self.post, self.root))

    def test_nieprawidlowe_czasy(self):
        for sek in (-5, 0, '67', 69, 71, True):
            with self.subTest(sek=sek):
                self.data['akapity'][-1][0] = sek
                self.save(self.data)
                self.assertFalse(wczytaj(self.post, self.root))

    def test_urwany_zapis(self):
        self.data['akapity'][-1][1] -= 1
        self.save(self.data)
        self.assertFalse(wczytaj(self.post, self.root))

    def test_zla_mapa(self):
        self.file.write_text('{', 'utf-8')
        self.assertFalse(wczytaj(self.post, self.root))

    def test_brak_mapy(self):
        self.post['id'] = 'bez-czasu'
        self.assertFalse(wczytaj(self.post, self.root))

    def test_swiadome_powtorzenie(self):
        napis = self.srt.replace('Twój zegarek.', 'Mój zegarek.')
        tekst, dane = podziel(napis, [(0, 'Start'), (3, 'Powtórzenie')])
        self.assertEqual(tekst, 'Mój zegarek. Mój zegarek. Która godzina?')
        self.assertEqual(dane['akapity'][1][0], 3)

    def test_liczba_w_tresci_to_nie_numer_napisu(self):
        napis = self.srt.replace('Mój zegarek.', 'Rok\n1989').replace('Twój zegarek.', '2026')
        self.assertEqual(podziel(napis, [])[0], 'Rok 1989 2026 Która godzina?')

    def test_napisy_automatyczne_przewijaja_wiersze(self):
        napis = ('\ufeffWEBVTT\nKind: captions\nLanguage: pl\n\n'
                 '00:00.400 --> 00:01.500\nWczoraj\nliczyliśmy\n\n'
                 '00:01.510 --> 00:03.500\nliczyliśmy\n150\njabłek.\n')
        self.assertEqual(tekst_z_napisow(napis), 'Wczoraj liczyliśmy 150 jabłek.')

    def test_liczby_w_numerowanym_vtt(self):
        napis = ('WEBVTT\n\n1\n00:00:00.100 --> 00:00:01.800\nW tym roku\n\n'
                 '2\n00:00:01.800 --> 00:00:03.200\nW tym roku\n365\ndni.\n')
        self.assertEqual(tekst_z_napisow(napis), 'W tym roku 365 dni.')

    def test_zla_kolejnosc(self):
        with self.assertRaises(ValueError):
            podziel(self.srt.replace('00:01:07,810', '00:00:01,101'), [])


if __name__ == '__main__':
    unittest.main()
