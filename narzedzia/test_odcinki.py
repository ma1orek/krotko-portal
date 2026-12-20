"""Nawigacja między wersjami, rolką i odcinkiem, bez połączenia z YouTube."""
import unittest
from unittest.mock import patch

import czytelnia
import wydanie


ID = 'A_123456-89'
FILM = dict(id=ID, czas=2500, dzial='nauka', typ='film', tytul='Pełny odcinek', url='/nauka/niebo/')
LINK = 'https://youtu.be/' + ID
ROLKA = dict(id='x9876543210', _odcinki=[], _md='', _tresc=[], _napisy='', _zrodla=[], _uwagi=[])


def powiazania(tekst):
    d = dict(ROLKA, _odcinki=wydanie.czytaj_opis(tekst)[-1])
    return list(czytelnia.odcinki_dla(d, {ID: FILM}))


class Zaproszenia(unittest.TestCase):
    def test_pod_zrodlami(self):
        opis = 'Wstęp.\n\nŹródła: Jedno: https://example.org/a oraz Dwa: https://example.org/b\n\nCały film: ' + LINK
        tekst, _, zrodla, _, odcinki = wydanie.czytaj_opis(opis)
        self.assertEqual(tekst, ['Wstęp.'])
        self.assertEqual([url for _, url in zrodla], ['https://example.org/a', 'https://example.org/b'])
        self.assertEqual(odcinki, [LINK])
        self.assertEqual(powiazania(opis), [('Cały film', FILM, '')])

    def test_nastepna_linia_i_licencja(self):
        link = 'https://www.youtube.com/watch?v=' + ID + '&t=2026s'
        opis = ('Cały odcinek „Noc” od 33:46:\n' + link + '\n\nOpis zdarzenia.\n'
                'Komentarz redakcji czyta lektor.\nŹródła: Wykład https://youtu.be/123456789ab\n'
                'Licencja: https://creativecommons.org/licenses/by/4.0/')
        tekst, _, zrodla, uwagi, odcinki = wydanie.czytaj_opis(opis)
        self.assertEqual(tekst, ['Opis zdarzenia.'])
        self.assertEqual(uwagi, ['Komentarz redakcji czyta lektor.'])
        self.assertEqual(len(zrodla), 2)
        self.assertEqual(odcinki, [link])
        self.assertEqual(powiazania(opis), [('Cały film od 33:46', FILM, '?t=2026')])

    def test_opis_z_nazwa_kanalu(self):
        tekst = 'Pełny film „Niebo” na @naukakrotko. Zobacz od 01:00.\n' + LINK + '?t=60'
        self.assertEqual(powiazania(tekst), [('Cały film od 1:00', FILM, '?t=60')])

    def test_pozostaw_zwykle_zdanie_i_podpis(self):
        opis = 'Cały film pokazuje badania.\n\nŹródła: Projekt https://example.org\nNagranie: ' + LINK
        tekst, _, zrodla, _, odcinki = wydanie.czytaj_opis(opis)
        self.assertEqual(tekst, ['Cały film pokazuje badania.'])
        self.assertEqual(len(zrodla), 2)
        self.assertFalse(odcinki)

    def test_adres_prowadzacy_poza_youtube_pozostaje_zrodlem(self):
        for url in ('https://example.org/?v=' + ID, 'https://www.youtube.com.example.org/watch?v=' + ID,
                    'https://youtu.be/' + ID + 'n', 'https://example.org/shorts/' + ID):
            with self.subTest(url=url):
                self.assertEqual(wydanie.film_yt(url), ('', 0))
                for zaproszenie in ('Cały odcinek: ', 'Pełny film: '):
                    _, _, zrodla, _, odcinki = wydanie.czytaj_opis(zaproszenie + url)
                    self.assertIn(url, [u for _, u in zrodla])
                    self.assertFalse(odcinki)

    def test_tylko_czas_w_zakresie(self):
        for czas in ('2500', '-1', '999999999', 'a', '0'):
            self.assertEqual(powiazania('Cały film: ' + LINK + '?t=' + czas), [('Cały film', FILM, '')])
        self.assertEqual(powiazania('Cały film: ' + LINK + '?start=120'), [('Cały film od 2:00', FILM, '?t=120')])

    def test_zachowanie_pelnego_linku_i_duplikaty(self):
        opis = 'Pełny odcinek: ' + LINK + '\nCały film: ' + LINK
        self.assertEqual(powiazania(opis), [('Cały film', FILM, '')])
        self.assertEqual(list(czytelnia.odcinki_dla(dict(ROLKA, _odcinki=[LINK]), {})),
                         [('Cały odcinek w YouTube', None, LINK)])

    def test_tylko_publiczne_powiazanie(self):
        k, cel = next(iter(czytelnia.PELNE_ODCINKI.items()))
        opis = dict(ROLKA, id=k)
        self.assertEqual(list(czytelnia.odcinki_dla(opis, {})), [])
        film = dict(FILM, id=cel)
        self.assertEqual(list(czytelnia.odcinki_dla(opis, {cel: film})), [('Cały film', film, '')])


class UkladOpisu(unittest.TestCase):
    def test_punkty_i_rozdzialy(self):
        opis = 'Wstęp.\n\nNajważniejsze ustalenia:\n- raz - dwa\n• <trzy>\n\nRozdziały:\n0:00 Początek'
        tekst, rozdzialy, _, _, _ = wydanie.czytaj_opis(opis)
        wynik = czytelnia.opis_html(tekst, bool(rozdzialy))
        self.assertEqual(wynik, '<p>Wstęp.</p><h2>Najważniejsze ustalenia</h2>'
                                  '<ul><li>raz - dwa</li><li>&lt;trzy&gt;</li></ul>')
        self.assertIn('<p>Rozdziały:</p>', czytelnia.opis_html(tekst, False))

    def test_lista_na_koncu_i_zrodla(self):
        tekst, _, zrodla, _, _ = wydanie.czytaj_opis('Tekst.\n- Fakt\n\nŹródła:\n- Raport: https://example.com')
        self.assertEqual(czytelnia.opis_html(tekst, False), '<p>Tekst.</p><ul><li>Fakt</li></ul>')
        self.assertEqual(zrodla, [('Raport', 'https://example.com')])


class PoprawioneWersje(unittest.TestCase):
    def test_tylko_potwierdzony_stary_adres(self):
        d = dict(id='X_765432-10', zastapiony_przez=ID, slug='starszy-film', dzial='nauka',
                 typ='film', ukryty=True, przekieruj=True)
        def mapa(filmy, **zmiany):
            with patch.object(wydanie, 'wczytaj_filmy', return_value={d['id']: dict(d, **zmiany)}):
                return wydanie.adresy_archiwalne(filmy)
        self.assertEqual(mapa([FILM]), {'/nauka/starszy-film/': FILM['url']})
        self.assertEqual(mapa([FILM], przekieruj=False), {})
        self.assertEqual(mapa([FILM], ukryty=False), {})
        self.assertEqual(mapa([FILM], slug='niebo'), {})
        self.assertEqual(mapa([]), {})
        for params in (dict(slug='../inny'), dict(dzial='fakty'), dict(typ='rolka')):
            with self.assertRaises(ValueError):
                mapa([FILM], **params)
        with self.assertRaises(ValueError):
            mapa([FILM, dict(FILM, id='B_123456-89', url='/nauka/starszy-film/')])


if __name__ == '__main__':
    unittest.main()
