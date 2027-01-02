import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import game_files as G  # noqa: E402

TEXT = '''# a comment
NAME en Miner 2049er
NAME pl Górnik
DESC en Bounty Bob claims every floor.
DESC pl Bounty Bob zajmuje każde piętro.
TAGS other, new
REQ en 68020 or better
REQ en tested on 060 / 50 MHz
REQ pl 68020 lub lepszy
REPO cizar-szymon/Amiga_Game_Miner-2049er
BRANCH amiga
FLAT
RUN Hellfire
FIRMWARE 3.076
APPROVED 0.9 0123456789abcdef0123456789abcdef01234567
ORDER 40
LOCAL Miner 2049er
IMAGE-SOURCE Miner 2049er/build/port/lv/levels.png 0 0 400 250 pixel
'''


class GameFiles(unittest.TestCase):
    def test_parse(self):
        g = G.parse('miner', TEXT)
        self.assertEqual(g['name'], {'en': 'Miner 2049er', 'pl': 'Górnik'})
        self.assertEqual(g['tags'], ['other', 'new'])
        self.assertEqual(g['req']['en'], ['68020 or better', 'tested on 060 / 50 MHz'])
        self.assertEqual(g['branch'], 'amiga')
        self.assertEqual(g['order'], 40)
        self.assertTrue(g['flat'])
        self.assertEqual(g['run'], 'Hellfire')
        self.assertEqual(g['firmware'], '3.076')
        self.assertEqual(g['approved'], {'version': '0.9',
                                         'commit': '0123456789abcdef0123456789abcdef01234567'})
        self.assertEqual(g['image'], {'src': 'Miner 2049er/build/port/lv/levels.png',
                                      'crop': [0, 0, 400, 250], 'pixel': True})

    def test_write_parse_round_trip(self):
        g = G.parse('miner', TEXT)
        self.assertEqual(G.parse('miner', G.write(g)), g)

    def test_errors(self):
        with self.assertRaises(ValueError):
            G.parse('x', 'DESC en no name\n')
        with self.assertRaises(ValueError):
            G.parse('x', 'NAME en X\nNAME fr Y\n')
        with self.assertRaises(ValueError):
            G.parse('x', 'NAME en X\nCOLOUR red\n')
        for bad in ('3.1', '3.076a', '30.7', ''):
            with self.assertRaises(ValueError):
                G.parse('x', 'NAME en X\nFIRMWARE %s\n' % bad)

    def test_tags(self):
        g = G.parse('x', 'NAME en X\nTAGS warp,cpu060,warp,apps\n')
        self.assertEqual(g['tags'], ['warp', 'cpu060', 'apps'])

    def test_old_card_groups_left_out(self):
        g = G.parse('x', 'NAME en X\nTAGS apps,warp1260,warp1240,warp1260x,warp7060,ppc\n')
        self.assertEqual(g['tags'], ['apps', 'ppc'])

    def test_catalog_files_use_new_tags(self):
        here = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        for g in G.load_games(os.path.join(here, 'catalog', 'games')):
            for t in g['tags']:
                self.assertIn(t, G.TAGS, g['key'])

    def test_load_games_order_and_bad_name(self):
        with tempfile.TemporaryDirectory() as d:
            for key, order in (('b', 20), ('a', 30), ('c', 10)):
                with open(os.path.join(d, key + '.txt'), 'w', encoding='utf-8') as f:
                    f.write('NAME en %s\nORDER %d\n' % (key, order))
            self.assertEqual([g['key'] for g in G.load_games(d)], ['c', 'b', 'a'])
            with open(os.path.join(d, 'Bad Name.txt'), 'w') as f:
                f.write('NAME en x\n')
            with self.assertRaises(ValueError):
                G.load_games(d)


if __name__ == '__main__':
    unittest.main()
