"""WARP HUB Game Loader -> WARP HUB: the protocol of tools/warphub_send.py against
a stand-in for the receiver of the Amiga (amiga/hub_recv.c does the same)."""
import os
import shutil
import socket
import sys
import tempfile
import threading
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import warphub_send as ws  # noqa: E402


class FakeAmiga:
    """TCP + UDP on free ports; files into root/games, tiles into root/tiles."""

    def __init__(self, code='4821'):
        self.code = code
        self.root = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.root, 'games'))
        os.makedirs(os.path.join(self.root, 'tiles'))
        self.tcp = socket.socket()
        self.tcp.bind(('127.0.0.1', 0))
        self.tcp.listen(1)
        self.port = self.tcp.getsockname()[1]
        self.udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.udp.bind(('127.0.0.1', self.port))
        self.bad = 0
        threading.Thread(target=self.serve, daemon=True).start()
        threading.Thread(target=self.answer_udp, daemon=True).start()

    def answer_udp(self):
        while True:
            try:
                data, addr = self.udp.recvfrom(512)
            except OSError:
                return
            if data.startswith(b'WARPHUB? '):
                self.udp.sendto(b'WARPHUB 1 0.28 TestAmiga\n', addr)

    def serve(self):
        while True:
            try:
                c, _ = self.tcp.accept()
            except OSError:
                return
            try:
                self.session(c.makefile('rb'), c)
            except (OSError, ValueError):
                pass
            c.close()

    def session(self, r, c):
        def say(t):
            c.sendall(t.encode('latin-1') + b'\n')

        def data(n):
            return r.read(n)

        ln = r.readline().decode('latin-1').strip().split(' ')
        if ln[:2] != ['HELLO', '1'] or len(ln) < 3 or ln[2] != self.code:
            self.bad += 1
            say('ERR code')
            return
        say('OK WARPHUB 0.28')
        drawer = None
        while True:
            ln = r.readline().decode('latin-1').rstrip('\n')
            if not ln or ln == 'QUIT':
                return
            w = ln.split(' ')
            if w[0] == 'TILE':
                name = ln.split(' ', 2)[2]
                p = os.path.join(self.root, 'tiles', name + '.png')
                with open(p, 'wb') as f:
                    f.write(data(int(w[1])))
                say('OK ' + p)
            elif w[0] == 'GAME':
                kind, count, total, over = w[1], int(w[2]), int(w[3]), w[4] == '1'
                name = ln.split(' ', 5)[5]
                drawer = os.path.join(self.root, 'games', name)
                if os.path.exists(drawer) and not over:
                    say('ERR exists')
                    drawer = None
                    continue
                os.makedirs(drawer, exist_ok=True)
                say('OK ' + drawer)
            elif w[0] == 'ICON':
                with open(drawer + '.info', 'wb') as f:
                    f.write(data(int(w[1])))
                say('OK')
            elif w[0] == 'FILE':
                rel = ln.split(' ', 2)[2]
                body = data(int(w[1]))
                if drawer is None or not ws.safe_path(rel):
                    say('ERR path')
                    continue
                p = os.path.join(drawer, *rel.split('/'))
                os.makedirs(os.path.dirname(p), exist_ok=True)
                with open(p, 'wb') as f:
                    f.write(body)
                say('OK')
            elif w[0] == 'END':
                say('OK ' + os.path.join(drawer, os.path.basename(drawer)))
            else:
                say('ERR what')

    def close(self):
        self.tcp.close()
        self.udp.close()
        shutil.rmtree(self.root, ignore_errors=True)


class SendTest(unittest.TestCase):
    def setUp(self):
        self.amiga = FakeAmiga()
        self.pc = tempfile.mkdtemp()

    def tearDown(self):
        self.amiga.close()
        shutil.rmtree(self.pc, ignore_errors=True)

    def game(self, name='Pinball'):
        g = os.path.join(self.pc, name)
        os.makedirs(os.path.join(g, 'data', 'levels'))
        for rel, body in (('Pinball', b'\x00\x00\x03\xf3' + bytes(5000)), ('Pinball.info', b'icon'),
                          ('data/levels/l1.dat', os.urandom(200000))):
            with open(os.path.join(g, *rel.split('/')), 'wb') as f:
                f.write(body)
        with open(g + '.info', 'wb') as f:
            f.write(b'drawer icon')
        return g

    def test_discover(self):
        found = ws.discover(0.5, self.amiga.port, ['127.0.0.1'])
        self.assertEqual(found, [('127.0.0.1', '0.28', 'TestAmiga')])

    def test_bad_code(self):
        with self.assertRaises(ws.SendError):
            ws.Sender('127.0.0.1', '0000', self.amiga.port)

    def test_tile(self):
        with ws.Sender('127.0.0.1', '4821', self.amiga.port) as s:
            self.assertEqual(s.version, '0.28')
            path = s.send_tile(b'\x89PNG tile', 'Pinball Dreams')
        with open(path, 'rb') as f:
            self.assertEqual(f.read(), b'\x89PNG tile')

    def test_game(self):
        g = self.game()
        seen = []
        with ws.Sender('127.0.0.1', '4821', self.amiga.port) as s:
            drawer, prog = s.send_game(g, 'game', tile=b'\x89PNG', progress=lambda d, t, f: seen.append((d, t)))
        for rel in ('Pinball', 'Pinball.info', 'data/levels/l1.dat'):
            with open(os.path.join(g, *rel.split('/')), 'rb') as a, \
                    open(os.path.join(drawer, *rel.split('/')), 'rb') as b:
                self.assertEqual(a.read(), b.read(), rel)
        with open(os.path.join(drawer, 'WarpHub.png'), 'rb') as f:
            self.assertEqual(f.read(), b'\x89PNG')
        with open(drawer + '.info', 'rb') as f:
            self.assertEqual(f.read(), b'drawer icon')
        self.assertEqual(seen[-1][0], seen[-1][1])          # 100% at the end
        # again: the drawer is there now
        with ws.Sender('127.0.0.1', '4821', self.amiga.port) as s:
            with self.assertRaises(ws.SendError):
                s.send_game(g, 'game')
        with ws.Sender('127.0.0.1', '4821', self.amiga.port) as s:
            s.send_game(g, 'game', overwrite=True)

    def test_safe_path(self):
        for bad in ('../x', 'a/../b', '/abs', 'Work:x', 'a//b', ''):
            self.assertFalse(ws.safe_path(bad), bad)
        for ok in ('Pinball', 'data/levels/l1.dat', 'a b/c d.txt'):
            self.assertTrue(ws.safe_path(ok), ok)


if __name__ == '__main__':
    unittest.main()
