"""Sending a tile or a whole game drawer from the PC to WARP HUB on the Amiga
(WARP HUB Game Loader, WARP HUB 0.28+). WARP HUB listens only while its window
Add / Edit (group My Games) is open; that window shows the address of the
Amiga and a 4-digit code.

Port 6833, home network only.

Finding: UDP "WARPHUB? 1" (broadcast) -> "WARPHUB 1 <version> <name>".

TCP, lines of text ending in "\\n" (latin-1), each answered "OK ..." or
"ERR <why>":
    HELLO 1 <code>                       -> OK WARPHUB <version>
    TILE <size> <name>      + bytes      -> OK <path on the Amiga>
    GAME <kind> <files> <bytes> <overwrite> <drawer>
                                         -> OK <drawer on the Amiga>   (kind: game | software)
    ICON <size>             + bytes      -> OK        (the icon of the drawer, <drawer>.info)
    FILE <size> <path>      + bytes      -> OK        (path inside the drawer, "/" between parts)
    END                                  -> OK <the program to start>
    QUIT
"""
import os
import socket
import time

PORT = 6833
PROTO = 1
BLOCK = 65536


class SendError(Exception):
    pass


def safe_path(rel):
    """A path inside the drawer the Amiga accepts: relative, no '..', no ':'."""
    parts = rel.split('/')
    if not rel or rel.startswith('/') or ':' in rel:
        return False
    for p in parts:
        if p in ('', '.', '..') or any(ord(c) < 32 for c in p):
            return False
    return True


def broadcasts():
    """The broadcast addresses to ask: everything, and the /24 of each address of this PC."""
    out = ['255.255.255.255']
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ip = info[4][0]
            if not ip.startswith('127.'):
                b = '.'.join(ip.split('.')[:3] + ['255'])
                if b not in out:
                    out.append(b)
    except OSError:
        pass
    return out


def discover(timeout=1.5, port=PORT, targets=None):
    """[(address, version, name)] of the Amigas whose WARP HUB is waiting."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    s.settimeout(0.2)
    found = {}
    try:
        for b in targets or broadcasts():
            try:
                s.sendto(b'WARPHUB? %d\n' % PROTO, (b, port))
            except OSError:
                pass
        end = time.time() + timeout
        while time.time() < end:
            try:
                data, addr = s.recvfrom(512)
            except socket.timeout:
                continue
            except OSError:
                break
            words = data.decode('latin-1').strip().split(' ', 3)
            if len(words) >= 3 and words[0] == 'WARPHUB':
                found[addr[0]] = (addr[0], words[2], words[3] if len(words) > 3 else 'Amiga')
    finally:
        s.close()
    return sorted(found.values())


def game_files(folder):
    """[(relative path with '/', full path, size)] of a game drawer on the PC, in a fixed order."""
    out = []
    for dirpath, dirs, files in os.walk(folder):
        dirs.sort()
        for f in sorted(files):
            full = os.path.join(dirpath, f)
            rel = os.path.relpath(full, folder).replace(os.sep, '/')
            out.append((rel, full, os.path.getsize(full)))
    return out


class Sender:
    def __init__(self, host, code, port=PORT, timeout=20):
        self.sock = socket.create_connection((host, port), timeout=timeout)
        self.buf = b''
        try:
            r = self.cmd('HELLO %d %s' % (PROTO, code))
        except (SendError, OSError):
            self.sock.close()
            raise
        self.version = r.split()[-1] if r else ''

    def close(self):
        try:
            self.sock.sendall(b'QUIT\n')
        except OSError:
            pass
        self.sock.close()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()

    def line(self):
        while b'\n' not in self.buf:
            d = self.sock.recv(4096)
            if not d:
                raise SendError('the Amiga closed the connection')
            self.buf += d
        ln, self.buf = self.buf.split(b'\n', 1)
        return ln.decode('latin-1').rstrip('\r')

    def answer(self):
        ln = self.line()
        if ln.startswith('OK'):
            return ln[3:]
        raise SendError(ln[4:] if ln.startswith('ERR ') else ln)

    def cmd(self, text, data=None, progress=None):
        self.sock.sendall(text.encode('latin-1') + b'\n')
        if data is not None:
            self.send_data(data, progress)
        return self.answer()

    def send_data(self, data, progress=None):
        """data: bytes, or a file name (sent in blocks)."""
        if isinstance(data, (bytes, bytearray)):
            self.sock.sendall(data)
            if progress:
                progress(len(data))
            return
        with open(data, 'rb') as f:
            for block in iter(lambda: f.read(BLOCK), b''):
                self.sock.sendall(block)
                if progress:
                    progress(len(block))

    def send_tile(self, png, name):
        return self.cmd('TILE %d %s' % (len(png), name), png)

    def send_game(self, folder, kind, tile=None, overwrite=False, progress=None, stop=None):
        """Sends the drawer folder (its name is the name on the Amiga), the icon
        <folder>.info beside it when there is one, and tile (PNG bytes) as
        WarpHub.png in it. progress(done_bytes, total_bytes, file); stop() -> True
        ends after the current file. Returns (drawer, program) on the Amiga."""
        folder = os.path.abspath(folder)
        name = os.path.basename(folder.rstrip('\\/'))
        files = [f for f in game_files(folder) if f[0] != 'WarpHub.png' or tile is None]
        for rel, _, _ in files:
            if not safe_path(rel):
                raise SendError('not a name for the Amiga: %s' % rel)
        icon = folder + '.info'
        icon = icon if os.path.isfile(icon) else None
        total = sum(f[2] for f in files) + (len(tile) if tile else 0) + \
            (os.path.getsize(icon) if icon else 0)
        count = len(files) + (1 if tile else 0)
        drawer = self.cmd('GAME %s %d %d %d %s' % (kind, count, total, 1 if overwrite else 0, name))
        done = [0]

        def step(n, what):
            done[0] += n
            if progress:
                progress(done[0], total, what)

        if icon:
            self.cmd('ICON %d' % os.path.getsize(icon), icon, lambda n: step(n, name + '.info'))
        for rel, full, size in files:
            if stop and stop():
                raise SendError('stopped')
            self.cmd('FILE %d %s' % (size, rel), full, lambda n, rel=rel: step(n, rel))
        if tile:
            self.cmd('FILE %d WarpHub.png' % len(tile), tile, lambda n: step(n, 'WarpHub.png'))
        program = self.cmd('END')
        return drawer, program
