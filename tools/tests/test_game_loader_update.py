"""WARP HUB Game Loader: version check and update from the private server
(tools/private_server.py on a test port, www/pc/gameloader made by
make_private.pc_program), with the same keys as WARP HUB."""
import hashlib
import importlib.machinery
import importlib.util
import io
import os
import shutil
import ssl
import sys
import tempfile
import threading
import time
import unittest
from contextlib import redirect_stdout

TOOLS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, TOOLS)
import make_private  # noqa: E402
import private_server as ps  # noqa: E402
from test_private_server import CATALOG, free_port  # noqa: E402

try:
    import tkinter  # noqa: F401  (the program has a window; some Pythons come without Tk)
except ImportError:
    tkinter = None
gl = None
if tkinter is not None:
    # .pyw is a module only on Windows: the loader is given by hand (GitHub runs Linux)
    _loader = importlib.machinery.SourceFileLoader('game_loader', os.path.join(TOOLS, 'game_loader.pyw'))
    spec = importlib.util.spec_from_loader('game_loader', _loader)
    gl = importlib.util.module_from_spec(spec)
    _loader.exec_module(gl)


@unittest.skipUnless(shutil.which('openssl'), 'needs openssl (setup)')
@unittest.skipIf(gl is None, 'needs tkinter')
class GameLoaderUpdateTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ps.ITERATIONS = 1000
        cls.root = tempfile.mkdtemp()
        www = os.path.join(cls.root, 'www')
        os.makedirs(os.path.join(www, 'files', 'alpha', 'Alpha'))
        with open(os.path.join(www, 'files', 'alpha', 'Alpha', 'a.txt'), 'w') as f:
            f.write('alpha')
        with open(os.path.join(www, 'catalog.txt'), 'w', encoding='utf-8', newline='') as f:
            f.write(CATALOG)
        # "version 1.1" of the program, as make_private puts it on the server
        cls.src = tempfile.mkdtemp()
        with open(os.path.join(cls.src, 'game_loader.pyw'), 'w', encoding='utf-8') as f:
            f.write("GAME_LOADER_VERSION = '1.1'\nprint('new')\n")
        with open(os.path.join(cls.src, 'warphub_send.py'), 'w', encoding='utf-8') as f:
            f.write('# new protocol\n')
        with open(os.path.join(cls.src, 'game_loader_notes.txt'), 'w', encoding='utf-8') as f:
            f.write('- nowa wersja testowa\n')
        # the one-file exe, newer than its sources (else it is not sent)
        cls.exe_dir = os.path.join(cls.src, 'build')
        os.makedirs(cls.exe_dir)
        with open(os.path.join(cls.exe_dir, make_private.PC_EXE), 'wb') as f:
            f.write(b'MZ new exe' + bytes(1000))
        later = time.time() + 5
        os.utime(os.path.join(cls.exe_dir, make_private.PC_EXE), (later, later))
        with redirect_stdout(io.StringIO()):
            make_private.pc_program(cls.src, www, print, cls.exe_dir)
        cls.port = free_port()
        out = io.StringIO()
        with redirect_stdout(out):
            ps.main(['setup', '--port', str(cls.port), '--password', 'main-password-1', '--root', cls.root])
            cls.code_alpha = cls.new_code('alpha-only', '--game', 'alpha')
            cls.code_old = cls.new_code('old', '--hours', '1')
        data = ps.load_codes(cls.root)
        for c in data['codes']:
            if c['name'] == 'old':
                c['expires'] = int(time.time()) - 10
        ps.save_codes(cls.root, data)
        values = ps.load_cfg(cls.root)
        ps.Handler.state = ps.State(cls.root, values['salt'], values['hash'])
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(os.path.join(cls.root, 'cert.pem'), os.path.join(cls.root, 'key.pem'))
        cls.httpd = ps.Server(('127.0.0.1', cls.port), ps.Handler)
        cls.httpd.socket = ctx.wrap_socket(cls.httpd.socket, server_side=True,
                                           do_handshake_on_connect=False)
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()
        cls.server = '127.0.0.1:%d' % cls.port
        try:
            gl.server_get(cls.server, '', '', '/x')
        except gl.CertUnknown as c:
            cls.pin = c.sha

    @classmethod
    def new_code(cls, name, *args):
        out = io.StringIO()
        with redirect_stdout(out):
            ps.main(['code', name] + list(args) + ['--root', cls.root])
        return out.getvalue().split('code:')[1].split()[0]

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        shutil.rmtree(cls.root, ignore_errors=True)
        shutil.rmtree(cls.src, ignore_errors=True)

    def version(self, key):
        body = gl.server_get(self.server, key, self.pin, '/pc/gameloader/version.txt')
        return gl.parse_version(body.decode())

    def test_first_connection_asks_for_the_certificate(self):
        with self.assertRaises(gl.CertUnknown) as c:
            gl.server_get(self.server, 'main-password-1', '', '/pc/gameloader/version.txt')
        self.assertEqual(len(c.exception.sha), 64)

    def test_newer_version_seen_with_every_valid_key(self):
        for key in ('main-password-1', self.code_alpha):
            v, files, notes = self.version(key)
            self.assertEqual(v, '1.1')
            self.assertTrue(gl.newer(v, '1.0'))
            self.assertEqual([f[0] for f in files], ['WarpHubGameLoader.exe'])
            self.assertEqual(notes, ['- nowa wersja testowa'])

    def test_wrong_and_expired_key(self):
        with self.assertRaises(gl.ServerError) as e:
            self.version(self.code_old)
        self.assertEqual(str(e.exception), gl.T['key_old'])
        with self.assertRaises(gl.ServerError) as e:
            self.version('not-the-key')
        self.assertEqual(str(e.exception), gl.T['key_bad'])

    def test_other_certificate_refused(self):
        with self.assertRaises(gl.ServerError) as e:
            gl.server_get(self.server, 'main-password-1', '0' * 64, '/pc/gameloader/version.txt')
        self.assertEqual(str(e.exception), gl.T['cert_bad'])

    def test_install(self):
        where = tempfile.mkdtemp()
        try:
            with open(os.path.join(where, 'WarpHubGameLoader.exe'), 'w') as f:
                f.write('old')
            _, files, _ = self.version(self.code_alpha)
            # a wrong checksum: nothing replaced
            bad = [(n, s, '0' * 64) for n, s, _ in files]
            with self.assertRaises(gl.ServerError):
                gl.install_update(self.server, self.code_alpha, self.pin, bad, where)
            with open(os.path.join(where, 'WarpHubGameLoader.exe')) as f:
                self.assertEqual(f.read(), 'old')
            gl.install_update(self.server, self.code_alpha, self.pin, files, where)
            for name, size, sha in files:
                with open(os.path.join(where, name), 'rb') as f:
                    self.assertEqual(hashlib.sha256(f.read()).hexdigest(), sha)
            with open(os.path.join(where, 'WarpHubGameLoader.exe.old')) as f:
                self.assertEqual(f.read(), 'old')
        finally:
            shutil.rmtree(where, ignore_errors=True)

    def test_old_exe_not_sent(self):
        www = tempfile.mkdtemp()
        old = time.time() - 100
        os.utime(os.path.join(self.exe_dir, make_private.PC_EXE), (old, old))
        try:
            out = io.StringIO()
            with redirect_stdout(out):
                make_private.pc_program(self.src, www, print, self.exe_dir)
            self.assertIn('older than its sources', out.getvalue())
            self.assertFalse(os.path.exists(os.path.join(www, 'pc')))
        finally:
            later = time.time() + 5
            os.utime(os.path.join(self.exe_dir, make_private.PC_EXE), (later, later))
            shutil.rmtree(www, ignore_errors=True)

    def test_settings_key_encrypted(self):
        path = os.path.join(tempfile.mkdtemp(), 'game_loader.ini')
        gl.save_ini({'server': 'h:1', 'pin': 'ab', 'key': 'tajny-klucz', 'amiga': '10.0.0.2'}, path)
        with open(path, encoding='utf-8') as f:
            self.assertNotIn('tajny-klucz', f.read())
        self.assertEqual(gl.load_ini(path)['key'], 'tajny-klucz')
        shutil.rmtree(os.path.dirname(path), ignore_errors=True)


if __name__ == '__main__':
    unittest.main()
