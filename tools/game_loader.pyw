"""WARP HUB Game Loader - tiles (PNG 224x140, 256 colours) for the group My Games
of WARP HUB, and sending a tile or a whole game to the Amiga.

    WarpHubGameLoader.exe          (one file, made by tools/build_game_loader.py)
    ./WarpHubGameLoader            (Linux: the same, from WarpHubGameLoader-linux.tar.gz)
    pythonw game_loader.pyw        (the same from the sources)

1. Type the title, choose Game or Program.
2. "Open AI generator" opens Gemini, "Copy AI prompt" copies a prompt for
   3 pictures without text; copy one there (right click - Copy image) and
   "Load AI picture (Ctrl+V)". Drag the preview to move the cut, the slider
   zooms. A picture with several proposals in it: the buttons 1 2 3.
3. The program writes the title itself (size Large / Medium / Small).
4. "Save WarpHub.png", or send to the Amiga: on the Amiga open WARP HUB,
   My Games - Add (or Edit); it shows its address and a code. Here: "Find
   Amiga" (or type the address), the code; "Add tile" (the generated one or a
   ready file), "Add game drawer" (optional: a game drawer of the PC with its
   Amiga files and icons), then "Send": the tile alone, or the game with it.
5. Updates come from the private server (RP4) with the same key as the
   padlock of WARP HUB; settings in "Server RP4...".

Needs Python 3 with Pillow (pip install pillow). Settings in
%APPDATA%\\WarpHub\\game_loader.ini (the key encrypted by Windows, DPAPI); on
Linux ~/.config/WarpHub/game_loader.ini (readable only by the user).
"""
import base64
import configparser
import ctypes
import ctypes.wintypes
import hashlib
import io
import http.client
import os
import ssl
import subprocess
import tarfile
import sys
import tempfile
import threading
import tkinter as tk
import webbrowser
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageGrab, ImageTk

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import warphub_send as ws  # noqa: E402

GAME_LOADER_VERSION = '1.3'
W, H = 224, 140                  # the tile
K = 4                            # composed 4x larger, then scaled down (smooth letters)
PREVIEW = 2                      # preview 448x280
WINDOWS = os.name == 'nt'
if WINDOWS:
    FONTS = [('Impact', 'impact.ttf'), ('Arial Bold', 'arialbd.ttf'),
             ('Segoe UI Bold', 'segoeuib.ttf'), ('Bahnschrift', 'bahnschrift.ttf')]
else:
    # free fonts, packed into the Linux build (fonts/, with their licences)
    FONTS = [('League Spartan Black', 'LeagueSpartan-Black.otf'), ('Liberation Sans Bold', 'LiberationSans-Bold.ttf'),
             ('DejaVu Sans Bold', 'DejaVuSans-Bold.ttf')]
SIZES = {'large': 1.0, 'medium': 0.85, 'small': 0.7}
STYLES = {                       # top and bottom colour of the letters (as the default tiles)
    'game': ((255, 236, 64), (232, 40, 24)),
    'soft': ((200, 255, 80), (24, 150, 40)),
    'white': ((255, 255, 255), (180, 200, 230)),
}
TEXTS = {
    'pl': {'name': 'Tytul', 'kind': 'Rodzaj', 'game': 'Gra',
           'soft': 'Program', 'gen': 'Open AI generator', 'prompt': 'Kopiuj AI prompt',
           'paste': 'Wczytaj obrazek AI (Ctrl+V)',
           'open': 'Otworz obrazek...', 'clear': 'Bez obrazka', 'zoom': 'Powiekszenie',
           'whole': 'Caly obrazek (bez przycinania)',
           'font': 'Czcionka', 'size': 'Rozmiar napisu', 'large': 'duzy', 'medium': 'sredni', 'small': 'maly',
           'pos': 'Napis', 'top': 'u gory', 'mid': 'na srodku',
           'bottom': 'na dole', 'none': 'bez napisu', 'colour': 'Kolor', 'white': 'Bialy',
           'save': 'Zapisz WarpHub.png...',
           'copied': 'Prompt jest w schowku - wklej go w generatorze AI (Ctrl+V).',
           'nopic': 'W schowku nie ma obrazka. W Gemini: prawy przycisk na obrazku - Kopiuj obraz.',
           'saved': 'Zapisano: %s',
           'hint': 'Przeciagnij podglad mysza, zeby przesunac kadr.',
           'found': 'W obrazku jest %d propozycji - wybierz numer.',
           'proposal': 'Propozycja:',
           'panel_gen': ' Generator kafelka ', 'panel_send': ' Wysylanie do Amigi ',
           'amiga': 'Amiga', 'address': 'Adres', 'code': 'Kod', 'find': 'Szukaj Amigi',
           'add_tile': 'Dodaj kafelek', 'add_game': 'Dodaj katalog z gra...', 'send': 'Wyslij',
           'tile_use_gen': 'Wygenerowany (podglad)', 'tile_use_file': 'Gotowy kafelek z komputera...',
           'tile_gen': 'Kafelek: wygenerowany (podglad)', 'tile_file': 'Kafelek: %s',
           'game_dir': 'Gra: %s', 'game_none': 'Gra: brak - wyslany bedzie sam kafelek',
           'stop': 'Przerwij',
           'finding': 'Szukam Amigi z otwartym oknem Dodaj / Edytuj w WARP HUB...',
           'none_found': 'Nie znaleziono. Na Amidze: WARP HUB - Wlasne - Dodaj; albo wpisz adres z tego okna.',
           'found_n': 'Znalezione Amigi: %d.',
           'need_addr': 'Wpisz adres Amigi i kod z okna Dodaj / Edytuj w WARP HUB.',
           'tile_sent': 'Kafelek jest na Amidze: %s',
           'pick_game': 'Szuflada gry na PC (z plikami Amigi)',
           'exists': 'Szuflada %s juz jest na Amidze.\nNadpisac pliki w niej?',
           'sending': 'Wysylam %s: %d%% (%s)',
           'game_sent': 'Gra jest na Amidze: %s, program %s. Na Amidze nacisnij OK.',
           'send_fail': 'Nie wyslano: %s',
           'server': 'Serwer RP4...', 'check': 'Sprawdz aktualizacje', 'update': 'Aktualizuj',
           'srv_title': 'Serwer RP4', 'srv_addr': 'Adres serwera (adres:port)',
           'srv_key': 'Klucz (to samo haslo albo kod co w klodce WARP HUB)',
           'cert_ask': 'Pierwsze polaczenie z %s.\nJego certyfikat:\n%s\n\nCzy to Twoj serwer?',
           'cert_bad': 'Serwer ma inny certyfikat niz zapamietany - nie lacze sie.',
           'key_bad': 'Zly klucz.', 'key_old': 'Klucz wygasl.', 'blocked': 'Za duzo zlych kluczy - sprobuj pozniej.',
           'no_server': 'Brak polaczenia z serwerem: %s',
           'up_to_date': 'Masz aktualna wersje (%s).', 'new_version': 'Jest nowa wersja %s.',
           'ask_update': 'Jest nowa wersja %s (masz %s).\n\n%s\n\nPobrac i zainstalowac?',
           'updated': 'Zainstalowano wersje %s. Uruchomic program ponownie?',
           'bad_sum': 'Pobrany plik %s ma zla sume - nic nie zmieniono.'},
    'en': {'name': 'Title', 'kind': 'Kind', 'game': 'Game',
           'soft': 'Program', 'gen': 'Open AI generator', 'prompt': 'Copy AI prompt',
           'paste': 'Load AI picture (Ctrl+V)',
           'open': 'Open picture...', 'clear': 'No picture', 'zoom': 'Zoom',
           'whole': 'Whole picture (no cutting)',
           'font': 'Font', 'size': 'Title size', 'large': 'large', 'medium': 'medium', 'small': 'small',
           'pos': 'Title', 'top': 'top', 'mid': 'middle',
           'bottom': 'bottom', 'none': 'no title', 'colour': 'Colour', 'white': 'White',
           'save': 'Save WarpHub.png...',
           'copied': 'The prompt is in the clipboard - paste it into the AI generator (Ctrl+V).',
           'nopic': 'No picture in the clipboard. In Gemini: right click on the picture - Copy image.',
           'saved': 'Saved: %s',
           'hint': 'Drag the preview with the mouse to move the cut.',
           'found': 'The picture has %d proposals - choose the number.',
           'proposal': 'Proposal:',
           'panel_gen': ' Tile generator ', 'panel_send': ' Sending to the Amiga ',
           'amiga': 'Amiga', 'address': 'Address', 'code': 'Code', 'find': 'Find Amiga',
           'add_tile': 'Add tile', 'add_game': 'Add game drawer...', 'send': 'Send',
           'tile_use_gen': 'The generated one (preview)', 'tile_use_file': 'A ready tile from the computer...',
           'tile_gen': 'Tile: the generated one (preview)', 'tile_file': 'Tile: %s',
           'game_dir': 'Game: %s', 'game_none': 'Game: none - only the tile is sent',
           'stop': 'Stop',
           'finding': 'Looking for an Amiga with the window Add / Edit of WARP HUB open...',
           'none_found': 'None found. On the Amiga: WARP HUB - My Games - Add; or type the address shown there.',
           'found_n': 'Amigas found: %d.',
           'need_addr': 'Type the address of the Amiga and the code from the window Add / Edit of WARP HUB.',
           'tile_sent': 'The tile is on the Amiga: %s',
           'pick_game': 'The game drawer on the PC (with the Amiga files)',
           'exists': 'The drawer %s is on the Amiga already.\nOverwrite the files in it?',
           'sending': 'Sending %s: %d%% (%s)',
           'game_sent': 'The game is on the Amiga: %s, program %s. Press OK on the Amiga.',
           'send_fail': 'Not sent: %s',
           'server': 'Server RP4...', 'check': 'Check for an update', 'update': 'Update',
           'srv_title': 'Server RP4', 'srv_addr': 'Server address (address:port)',
           'srv_key': 'Key (the same password or code as in the padlock of WARP HUB)',
           'cert_ask': 'First connection to %s.\nIts certificate:\n%s\n\nIs this your server?',
           'cert_bad': 'The server has another certificate than the remembered one - not connecting.',
           'key_bad': 'Wrong key.', 'key_old': 'The key has expired.', 'blocked': 'Too many wrong keys - try later.',
           'no_server': 'No connection to the server: %s',
           'up_to_date': 'You have the current version (%s).', 'new_version': 'A new version %s is out.',
           'ask_update': 'A new version %s is out (you have %s).\n\n%s\n\nDownload and install it?',
           'updated': 'Version %s is installed. Start the program again?',
           'bad_sum': 'The downloaded file %s has a wrong checksum - nothing changed.'},
}
LANG = 'pl'
T = TEXTS[LANG]
# the drawer of the program: of the exe (PyInstaller, one file) or of this source
FROZEN = getattr(sys, 'frozen', False)
HERE = os.path.dirname(os.path.abspath(sys.executable if FROZEN else __file__))
# the program file, and its version file on the private server (make_private.PC_BUILDS)
EXE = 'WarpHubGameLoader.exe' if WINDOWS else 'WarpHubGameLoader'
VERSION_FILE = 'version.txt' if WINDOWS else 'version-linux.txt'
if WINDOWS:
    INI = os.path.join(os.environ.get('APPDATA', HERE), 'WarpHub', 'game_loader.ini')
else:
    INI = os.path.join(os.environ.get('XDG_CONFIG_HOME', os.path.expanduser('~/.config')),
                       'WarpHub', 'game_loader.ini')
FONT_DIRS = [os.path.join(getattr(sys, '_MEIPASS', HERE), 'fonts'), os.path.join(HERE, 'fonts'),
             os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts')]


# --- the tile -------------------------------------------------------------------

def font_path(name):
    for label, f in FONTS:
        if label == name:
            for d in FONT_DIRS:
                p = os.path.join(d, f)
                if os.path.exists(p):
                    return p
            for d in ('/usr/share/fonts', '/usr/local/share/fonts', os.path.expanduser('~/.local/share/fonts')):
                for root, _, files in os.walk(d):
                    if f in files:
                        return os.path.join(root, f)
    return None


def background(kind):
    """A plain background when there is no picture: dark blue with a grid (as the default tiles)."""
    im = Image.new('RGB', (W * K, H * K), (12, 18, 40))
    d = ImageDraw.Draw(im)
    for x in range(0, W * K, 16 * K):
        d.line([(x, 0), (x, H * K)], fill=(26, 40, 84), width=K // 2)
    for y in range(0, H * K, 16 * K):
        d.line([(0, y), (W * K, y)], fill=(26, 40, 84), width=K // 2)
    return im


def _segments(values, n, minlen):
    """Runs of indices whose value is above the separator level, at least minlen long."""
    segs, start = [], None
    for i in range(n + 1):
        busy = i < n and values[i] > 6.0
        if busy and start is None:
            start = i
        elif not busy and start is not None:
            if i - start >= minlen:
                segs.append((start, i))
            start = None
    return segs


def _spread(im, box, vertical):
    """The standard deviation of every column (vertical) or row inside box."""
    x0, y0, x1, y1 = box
    px = im.load()
    out = []
    outer = range(x0, x1) if vertical else range(y0, y1)
    inner = range(y0, y1) if vertical else range(x0, x1)
    for a in outer:
        vals = [px[a, b] if vertical else px[b, a] for b in inner]
        m = sum(vals) / len(vals)
        out.append((sum((v - m) ** 2 for v in vals) / len(vals)) ** 0.5)
    return out


def find_panels(src):
    """Pictures put side by side in one image (a collage from the AI): the boxes of
    the parts split by plain lines (columns / rows of one colour), in reading order."""
    k = max(1, max(src.size) // 300)
    small = src.convert('L').resize((src.width // k, src.height // k))
    w, h = small.size
    boxes = []
    for r0, r1 in _segments(_spread(small, (0, 0, w, h), False), h, h // 8) or [(0, h)]:
        for c0, c1 in _segments(_spread(small, (0, r0, w, r1), True), w, w // 8) or [(0, w)]:
            boxes.append((c0 * k, r0 * k, c1 * k, r1 * k))
    return boxes if len(boxes) > 1 else []


def cut(src, zoom, ox, oy):
    """The picture cut to 1.6:1 and scaled to W*K x H*K. zoom >= 1; ox, oy: -1..1 (the place of the cut)."""
    sw, sh = src.size
    cw = min(sw, sh * W / H) / zoom
    ch = cw * H / W
    x0 = (sw - cw) / 2 * (1 + ox)
    y0 = (sh - ch) / 2 * (1 + oy)
    return src.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((W * K, H * K), Image.LANCZOS)


STRETCH = 0.03                   # the whole picture: up to 3% off 1.6:1 is stretched (more changes the look)


def whole(src):
    """The whole picture in the tile, nothing cut off: a picture close to 1.6:1
    (1.6:1 within 3%) is stretched a little; another one (AI pictures are often 16:9) is fitted
    in, on a blurred, darker copy of itself."""
    sw, sh = src.size
    src = src.convert('RGB')
    if abs((sw / sh) / (W / H) - 1) <= STRETCH:
        return src.resize((W * K, H * K), Image.LANCZOS)
    bg = cut(src, 1.0, 0, 0).filter(ImageFilter.GaussianBlur(6 * K))
    bg = ImageEnhance.Brightness(bg).enhance(0.45)
    f = min(W * K / sw, H * K / sh)
    fg = src.resize((max(1, int(sw * f)), max(1, int(sh * f))), Image.LANCZOS)
    bg.paste(fg, ((W * K - fg.width) // 2, (H * K - fg.height) // 2))
    return bg


def fit_title(draw, text, fpath, maxw, maxh):
    """The largest font (and the lines) for which text fits in maxw x maxh."""
    words = text.split()
    best = None
    for lines in ([text], ) + tuple(
            [' '.join(words[:i]), ' '.join(words[i:])] for i in range(1, len(words))):
        lo, hi = 6 * K, 60 * K
        while lo < hi:
            size = (lo + hi + 1) // 2
            f = ImageFont.truetype(fpath, size) if fpath else ImageFont.load_default()
            sizes = [draw.textbbox((0, 0), ln, font=f, stroke_width=size // 9) for ln in lines]
            w = max(b[2] - b[0] for b in sizes)
            h = sum(b[3] - b[1] for b in sizes) + (len(lines) - 1) * size // 6
            if w <= maxw and h <= maxh:
                lo = size
            else:
                hi = size - 1
        if best is None or lo > best[0] * 1.15:      # two lines only when clearly bigger
            best = (lo, lines)
    return best


def draw_title(im, text, fpath, pos, style, scale=1.0):
    if not text.strip() or pos == 'none':
        return im
    d = ImageDraw.Draw(im)
    maxw, maxh = int(W * K * 0.92), int(H * K * 0.42)
    size, lines = fit_title(d, text.strip(), fpath, maxw, maxh)
    size = max(6 * K, int(size * scale))           # medium / small: the same lines, smaller
    f = ImageFont.truetype(fpath, size) if fpath else ImageFont.load_default()
    stroke = max(2, size // 9)
    boxes = [d.textbbox((0, 0), ln, font=f, stroke_width=stroke) for ln in lines]
    gap = size // 6
    total = sum(b[3] - b[1] for b in boxes) + gap * (len(lines) - 1)
    margin = 6 * K
    y = {'top': margin, 'mid': (H * K - total) // 2, 'bottom': H * K - total - margin}[pos]
    top, bottom = STYLES[style]
    for ln, b in zip(lines, boxes):
        lw, lh = b[2] - b[0], b[3] - b[1]
        x = (W * K - lw) // 2
        # shadow and the black edge, then the letters in a top-to-bottom gradient
        shadow = Image.new('L', im.size, 0)
        ImageDraw.Draw(shadow).text((x - b[0] + 2 * K, y - b[1] + 2 * K), ln, font=f, fill=160,
                                    stroke_width=stroke, stroke_fill=160)
        im.paste((0, 0, 0), (0, 0), shadow)
        edge = Image.new('L', im.size, 0)
        ImageDraw.Draw(edge).text((x - b[0], y - b[1]), ln, font=f, fill=255,
                                  stroke_width=stroke, stroke_fill=255)
        im.paste((8, 8, 16), (0, 0), edge)
        mask = Image.new('L', im.size, 0)
        ImageDraw.Draw(mask).text((x - b[0], y - b[1]), ln, font=f, fill=255)
        grad = Image.new('RGB', im.size)
        gd = ImageDraw.Draw(grad)
        for yy in range(y, y + lh + 1):
            t = (yy - y) / max(1, lh)
            gd.line([(0, yy), (im.size[0], yy)],
                    fill=tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
        im.paste(grad, (0, 0), mask)
        y += lh + gap
    return im


def make_tile(src, zoom, ox, oy, text, fpath, pos, style, kind, scale=1.0, full=False):
    """full: the whole picture (whole()), zoom and the place of the cut not used"""
    if src is None:
        big = background(kind)
    else:
        big = whole(src) if full else cut(src, zoom, ox, oy)
    big = draw_title(big.convert('RGB'), text, fpath, pos, style, scale)
    tile = big.resize((W, H), Image.LANCZOS)
    return tile.quantize(256, method=Image.MEDIANCUT, dither=Image.NONE)


def png_bytes(tile):
    import io
    b = io.BytesIO()
    tile.save(b, 'PNG', optimize=True)
    return b.getvalue()


# --- settings: the key encrypted by Windows (DPAPI) ------------------------------

class _Blob(ctypes.Structure):
    _fields_ = [('cbData', ctypes.wintypes.DWORD), ('pbData', ctypes.POINTER(ctypes.c_char))]


def _dpapi(data, protect):
    if os.name != 'nt':
        return data                                  # (tests elsewhere): as it is
    src = _Blob(len(data), ctypes.cast(ctypes.create_string_buffer(data, len(data)),
                                       ctypes.POINTER(ctypes.c_char)))
    out = _Blob()
    fn = ctypes.windll.crypt32.CryptProtectData if protect else ctypes.windll.crypt32.CryptUnprotectData
    if not fn(ctypes.byref(src), None, None, None, None, 0, ctypes.byref(out)):
        raise OSError('DPAPI')
    try:
        return ctypes.string_at(out.pbData, out.cbData)
    finally:
        ctypes.windll.kernel32.LocalFree(out.pbData)


def load_ini(path=INI):
    c = configparser.ConfigParser()
    c.read(path, encoding='utf-8')
    s = {'server': c.get('rp4', 'server', fallback=''), 'pin': c.get('rp4', 'pin', fallback=''),
         'key': '', 'amiga': c.get('amiga', 'address', fallback='')}
    enc = c.get('rp4', 'key', fallback='')
    if enc:
        try:
            s['key'] = _dpapi(base64.b64decode(enc), False).decode('utf-8')
        except (OSError, ValueError):
            s['key'] = ''
    return s


def save_ini(s, path=INI):
    c = configparser.ConfigParser()
    c['rp4'] = {'server': s.get('server', ''), 'pin': s.get('pin', ''),
                'key': base64.b64encode(_dpapi(s['key'].encode('utf-8'), True)).decode()
                if s.get('key') else ''}
    c['amiga'] = {'address': s.get('amiga', '')}
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if not WINDOWS:                              # no DPAPI: only the user may read it
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        os.chmod(path, 0o600)
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            c.write(f)
        return
    with open(path, 'w', encoding='utf-8') as f:
        c.write(f)


# --- the update from the private server (RP4) ------------------------------------

class ServerError(Exception):
    pass


class CertUnknown(ServerError):
    def __init__(self, sha):
        super().__init__(sha)
        self.sha = sha


def server_get(server, key, pin, path, timeout=15):
    """GET path from the private server. TLS with the certificate pinned by its
    SHA-256 (as WARP HUB): pin '' -> CertUnknown(sha) without sending the key."""
    host, _, port = server.rpartition(':')
    if not host:
        host, port = server, '6831'
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE                  # own certificate: checked by its pin below
    conn = http.client.HTTPSConnection(host, int(port), context=ctx, timeout=timeout)
    try:
        conn.connect()
        sha = hashlib.sha256(conn.sock.getpeercert(binary_form=True)).hexdigest()
        if not pin:
            raise CertUnknown(sha)
        if sha != pin.lower():
            raise ServerError(T['cert_bad'])
        auth = base64.b64encode(('x:' + key).encode('utf-8')).decode()
        conn.request('GET', path, headers={'Authorization': 'Basic ' + auth})
        r = conn.getresponse()
        body = r.read()
        if r.status == 401:
            raise ServerError(T['key_old'] if b'expired' in body else T['key_bad'])
        if r.status == 403:
            raise ServerError(T['blocked'])
        if r.status != 200:
            raise ServerError('HTTP %d' % r.status)
        return body
    except (OSError, http.client.HTTPException) as e:
        raise ServerError(T['no_server'] % e)
    finally:
        conn.close()


def parse_version(text):
    """version.txt -> (version, [(name, size, sha)], notes)"""
    v, files, notes = '', [], []
    for ln in text.splitlines():
        if ln.startswith('VERSION '):
            v = ln[8:].strip()
        elif ln.startswith('FILE '):
            w = ln.split()
            files.append((w[1], int(w[2]), w[3]))
        elif ln.startswith('NOTE'):
            notes.append(ln[5:])
    return v, files, notes


def newer(a, b):
    """a newer than b (numbers split by dots)"""
    def n(s):
        return [int(x) for x in s.split('.') if x.isdigit()]
    return n(a) > n(b)


def install_update(server, key, pin, files, where=HERE):
    """Downloads every file, checks its SHA-256, and only then replaces the
    files in where (the old ones stay as *.old). A .tar.gz (Linux) is unpacked:
    its program replaces the program."""
    tmp = tempfile.mkdtemp(prefix='gameloader-')
    names = []
    for name, size, sha in files:
        if os.path.basename(name) != name:
            raise ServerError(T['bad_sum'] % name)
        body = server_get(server, key, pin, '/pc/gameloader/' + name, timeout=60)
        if len(body) != size or hashlib.sha256(body).hexdigest() != sha:
            raise ServerError(T['bad_sum'] % name)
        if name.endswith('.tar.gz'):
            with tarfile.open(fileobj=io.BytesIO(body), mode='r:gz') as t:
                m = t.getmember(EXE)
                data = t.extractfile(m).read()
            with open(os.path.join(tmp, EXE), 'wb') as f:
                f.write(data)
            os.chmod(os.path.join(tmp, EXE), 0o755)
            names.append(EXE)
        else:
            with open(os.path.join(tmp, name), 'wb') as f:
                f.write(body)
            names.append(name)
    for name in names:
        dst = os.path.join(where, name)
        if os.path.exists(dst + '.old'):
            try:
                os.remove(dst + '.old')          # the one before the last update
            except OSError:
                pass
        if os.path.exists(dst):
            # a running exe cannot be overwritten on Windows, but it can be renamed
            os.replace(dst, dst + '.old')
        os.replace(os.path.join(tmp, name), dst)
    os.rmdir(tmp)


# --- the window -----------------------------------------------------------------

class App:
    def __init__(self, root):
        self.root = root
        self.src = self.full = None
        self.boxes = []
        self.drag = None
        self.settings = load_ini()
        self.sending = False
        self.stop_send = False
        self.new = None                              # (version, files, notes) of an update
        root.title('WARP HUB Game Loader %s' % GAME_LOADER_VERSION)
        root.resizable(False, False)
        # two panels apart: the generator of the tile, and sending to the Amiga
        top = ttk.Frame(root, padding=8)
        top.grid()
        f = ttk.LabelFrame(top, text=T['panel_gen'], padding=8)
        f.grid(row=0, column=0, sticky='nwe')
        self.name = tk.StringVar(value='')
        self.kind = tk.StringVar(value='game')
        self.font = tk.StringVar(value=FONTS[0][0])
        self.size = tk.StringVar(value='large')
        self.pos = tk.StringVar(value='bottom')
        self.style = tk.StringVar(value='game')
        self.zoom = tk.DoubleVar(value=1.0)
        self.whole_pic = tk.BooleanVar(value=True)     # the whole picture; zoom / drag switch to a cut
        self.ox = self.oy = 0.0
        self.status = tk.StringVar(value=T['hint'])
        self.addr = tk.StringVar(value=self.settings['amiga'])
        self.code = tk.StringVar(value='')

        ttk.Label(f, text=T['name']).grid(row=0, column=0, sticky='w')
        e = ttk.Entry(f, textvariable=self.name, width=40)
        e.grid(row=0, column=1, columnspan=3, sticky='we')
        e.focus()
        ttk.Label(f, text=T['kind']).grid(row=1, column=0, sticky='w')
        ttk.Radiobutton(f, text=T['game'], variable=self.kind, value='game',
                        command=self.kind_changed).grid(row=1, column=1, sticky='w')
        ttk.Radiobutton(f, text=T['soft'], variable=self.kind, value='soft',
                        command=self.kind_changed).grid(row=1, column=2, sticky='w')

        b = ttk.Frame(f)
        b.grid(row=2, column=0, columnspan=4, pady=6, sticky='w')
        ttk.Button(b, text=T['gen'], command=self.generator).pack(side='left')
        ttk.Button(b, text=T['prompt'], command=self.prompt).pack(side='left', padx=4)
        ttk.Button(b, text=T['paste'], command=self.paste).pack(side='left', padx=4)
        ttk.Button(b, text=T['open'], command=self.open).pack(side='left')
        ttk.Button(b, text=T['clear'], command=self.clear).pack(side='left', padx=4)

        self.canvas = tk.Canvas(f, width=W * PREVIEW, height=H * PREVIEW, highlightthickness=0,
                                cursor='fleur', bg='black')
        self.canvas.grid(row=3, column=0, columnspan=3, rowspan=6)
        self.canvas.bind('<ButtonPress-1>', self.press)
        self.canvas.bind('<B1-Motion>', self.motion)
        # the settings right of the preview: zoom, font and size, under them Title | Colour
        o = ttk.Frame(f)
        o.grid(row=3, column=3, rowspan=6, padx=8, sticky='nw')
        ttk.Checkbutton(o, text=T['whole'], variable=self.whole_pic,
                        command=self.update).grid(row=0, column=0, columnspan=2, sticky='w')
        ttk.Label(o, text=T['zoom']).grid(row=0, column=2, sticky='w', padx=(8, 0))
        ttk.Scale(o, from_=1.0, to=3.0, variable=self.zoom, command=lambda v: self.zoomed(),
                  length=170).grid(row=1, column=0, columnspan=3, sticky='w')
        ttk.Label(o, text=T['font']).grid(row=2, column=0, columnspan=2, sticky='w', pady=(6, 0))
        cb = ttk.Combobox(o, textvariable=self.font, values=[n for n, _ in FONTS], state='readonly',
                          width=20)
        cb.grid(row=3, column=0, columnspan=2, sticky='w')
        cb.bind('<<ComboboxSelected>>', lambda ev: self.update())
        ttk.Label(o, text=T['size']).grid(row=4, column=0, columnspan=2, sticky='w', pady=(6, 0))
        sz = ttk.Frame(o)
        sz.grid(row=5, column=0, columnspan=2, sticky='w')
        for s in ('large', 'medium', 'small'):
            ttk.Radiobutton(sz, text=T[s], variable=self.size, value=s,
                            command=self.update).pack(side='left')
        ttk.Label(o, text=T['pos']).grid(row=6, column=0, sticky='w', pady=(6, 0))
        for i, p in enumerate(('top', 'mid', 'bottom', 'none')):
            ttk.Radiobutton(o, text=T[p], variable=self.pos, value=p,
                            command=self.update).grid(row=7 + i, column=0, sticky='w')
        ttk.Label(o, text=T['colour']).grid(row=6, column=1, sticky='w', padx=(12, 0), pady=(6, 0))
        for i, (s, label) in enumerate((('game', T['game']), ('soft', T['soft']), ('white', T['white']))):
            ttk.Radiobutton(o, text=label, variable=self.style, value=s,
                            command=self.update).grid(row=7 + i, column=1, sticky='w', padx=(12, 0))

        self.parts = ttk.Frame(f)
        self.parts.grid(row=9, column=0, columnspan=4, sticky='w', pady=(2, 0))
        ttk.Button(f, text=T['save'], command=self.save).grid(row=10, column=0, columnspan=4,
                                                              pady=(6, 0), sticky='we')

        # the Amiga: address (found or typed), the code from its window, sending
        a = ttk.LabelFrame(top, text=T['panel_send'], padding=8)
        a.grid(row=1, column=0, pady=(12, 0), sticky='we')
        ttk.Label(a, text=T['address']).grid(row=0, column=0, sticky='w')
        self.addr_box = ttk.Combobox(a, textvariable=self.addr, width=34)
        self.addr_box.grid(row=0, column=1, sticky='w')
        ttk.Button(a, text=T['find'], command=self.find).grid(row=0, column=2, padx=4)
        ttk.Label(a, text=T['code']).grid(row=0, column=3, sticky='w', padx=(8, 2))
        ttk.Entry(a, textvariable=self.code, width=6).grid(row=0, column=4, sticky='w')
        # what goes: the tile (the generated one or a ready file), optionally a
        # game drawer; then Send / Stop
        row = ttk.Frame(a)
        row.grid(row=1, column=0, columnspan=5, pady=(6, 0), sticky='we')
        self.tile_btn = ttk.Button(row, text=T['add_tile'], command=self.add_tile)
        self.tile_btn.pack(side='left')
        ttk.Button(row, text=T['add_game'], command=self.add_game).pack(side='left', padx=4)
        ttk.Button(row, text=T['send'], command=self.send).pack(side='left')
        self.stop_btn = ttk.Button(row, text=T['stop'], command=self.stop, state='disabled')
        self.stop_btn.pack(side='left', padx=4)
        self.what_tile = tk.StringVar()
        self.what_game = tk.StringVar()
        ttk.Label(a, textvariable=self.what_tile).grid(row=2, column=0, columnspan=5, sticky='w', pady=(4, 0))
        ttk.Label(a, textvariable=self.what_game).grid(row=3, column=0, columnspan=5, sticky='w')
        self.bar = ttk.Progressbar(a, maximum=1000, length=200)
        self.bar.grid(row=4, column=0, columnspan=5, pady=(6, 0), sticky='we')
        self.ready_tile = None                     # (PNG bytes, file) of a ready tile, None = generated
        self.game_dir = ''
        self.show_what()

        bottom = ttk.Frame(top)
        bottom.grid(row=2, column=0, pady=(8, 0), sticky='we')
        ttk.Label(bottom, textvariable=self.status, foreground='#555', wraplength=520).pack(side='left')
        self.update_btn = ttk.Button(bottom, text=T['update'], command=self.do_update)
        ttk.Button(bottom, text=T['server'], command=self.server_dialog).pack(side='right')
        ttk.Button(bottom, text=T['check'], command=lambda: self.check(True)).pack(side='right', padx=4)

        self.name.trace_add('write', lambda *a: self.update())
        root.bind('<Control-v>', lambda ev: self.paste())
        self.update()
        if self.settings['server'] and self.settings['key'] and self.settings['pin']:
            self.check(False)                        # quietly, in the background

    # --- the tile
    def kind_changed(self):
        self.style.set(self.kind.get())
        self.update()

    def prompt(self):
        title = self.name.get().strip() or '...'
        what = ('the Amiga game "%s"' % title if self.kind.get() == 'game'
                else 'the Amiga program "%s" (a tool on the Workbench)' % title)
        p = ('Generate 3 SEPARATE images (three separate image outputs, one after another), '
             'NOT a collage, NOT a grid, NOT several panels in one image. '
             'Each image: pixel art in the style of 1990s Amiga computer games, one wide 16:10 scene '
             'filling the whole image, a typical scene of %s, vivid colours, dark background, detailed. '
             'Each of the 3 images with another scene and composition. '
             'NO text, NO letters, NO logos, NO title anywhere in the images.' % what)
        self.root.clipboard_clear()
        self.root.clipboard_append(p)
        self.status.set(T['copied'])

    def generator(self):
        webbrowser.open('https://gemini.google.com/app')

    def take(self, im):
        self.full = im.convert('RGB')
        self.boxes = find_panels(self.full)
        self.show_parts()
        self.choose_part(0)
        self.status.set(T['found'] % len(self.boxes) if self.boxes else T['hint'])

    def show_parts(self):
        """The buttons Proposal 1..N, only when the picture has several parts."""
        for w in self.parts.winfo_children():
            w.destroy()
        if not self.boxes:
            return
        ttk.Label(self.parts, text=T['proposal']).pack(side='left')
        for i in range(len(self.boxes)):
            ttk.Button(self.parts, text=str(i + 1), width=3,
                       command=lambda i=i: self.choose_part(i)).pack(side='left', padx=1)

    def choose_part(self, i):
        self.src = self.full.crop(self.boxes[i]) if self.boxes else self.full
        self.ox = self.oy = 0.0
        self.zoom.set(1.0)
        self.whole_pic.set(True)
        self.update()

    def paste(self):
        try:
            im = ImageGrab.grabclipboard()
        except Exception:                            # Linux without xclip / wl-paste
            im = None
        if isinstance(im, list) and im:              # files copied in Explorer
            try:
                im = Image.open(im[0])
            except OSError:
                im = None
        if not isinstance(im, Image.Image):
            self.status.set(T['nopic'])
            return
        self.take(im)

    def open(self):
        p = filedialog.askopenfilename(filetypes=[('Pictures', '*.png *.jpg *.jpeg *.webp *.bmp *.gif'),
                                                  ('*', '*.*')])
        if p:
            self.take(Image.open(p))

    def clear(self):
        self.src = self.full = None
        self.boxes = []
        self.show_parts()
        self.update()

    def press(self, ev):
        self.drag = (ev.x, ev.y, self.ox, self.oy)

    def zoomed(self):
        self.whole_pic.set(False)                     # zooming means cutting
        self.update()

    def motion(self, ev):
        if self.drag is None or self.src is None:
            return
        self.whole_pic.set(False)                     # moving the cut means cutting
        x, y, ox, oy = self.drag
        z = self.zoom.get()
        # moving the picture to the right shows more of its left side
        self.ox = max(-1.0, min(1.0, ox - (ev.x - x) / (W * PREVIEW / 2) * z))
        self.oy = max(-1.0, min(1.0, oy - (ev.y - y) / (H * PREVIEW / 2) * z))
        self.update()

    def tile(self):
        return make_tile(self.src, self.zoom.get(), self.ox, self.oy, self.name.get(),
                         font_path(self.font.get()), self.pos.get(), self.style.get(), self.kind.get(),
                         SIZES[self.size.get()], self.whole_pic.get())

    def update(self):
        rgb = self.tile().convert('RGB')
        self.big_img = ImageTk.PhotoImage(rgb.resize((W * PREVIEW, H * PREVIEW), Image.NEAREST))
        self.canvas.delete('all')
        self.canvas.create_image(0, 0, anchor='nw', image=self.big_img)

    def save(self):
        p = filedialog.asksaveasfilename(initialfile='WarpHub.png', defaultextension='.png',
                                         filetypes=[('PNG', '*.png')])
        if not p:
            return
        self.tile().save(p, optimize=True)
        self.status.set(T['saved'] % p)

    # --- the Amiga
    def find(self):
        self.status.set(T['finding'])
        self.root.update_idletasks()

        def work():
            found = ws.discover()
            self.root.after(0, lambda: self.found(found))
        threading.Thread(target=work, daemon=True).start()

    def found(self, found):
        values = ['%s  (%s, WARP HUB %s)' % (a, n, v) for a, v, n in found]
        self.addr_box['values'] = values
        if found:
            self.addr.set(values[0])
            self.status.set(T['found_n'] % len(found))
        else:
            self.status.set(T['none_found'])

    def target(self):
        a = self.addr.get().strip().split(' ')[0]
        c = self.code.get().strip()
        if not a or not c:
            messagebox.showinfo('WARP HUB Game Loader', T['need_addr'])
            return None
        if a != self.settings['amiga']:
            self.settings['amiga'] = a
            save_ini(self.settings)
        return a, c

    def busy(self, on):
        self.sending = on
        self.stop_send = False
        self.stop_btn.configure(state='normal' if on else 'disabled')

    def stop(self):
        self.stop_send = True

    def show_what(self):
        if self.ready_tile is None:
            self.what_tile.set(T['tile_gen'])
        else:
            self.what_tile.set(T['tile_file'] % os.path.basename(self.ready_tile[1]))
        self.what_game.set(T['game_dir'] % self.game_dir if self.game_dir else T['game_none'])

    def add_tile(self):
        """Which tile goes: the one of the preview, or a ready file of the PC."""
        m = tk.Menu(self.root, tearoff=0)
        m.add_command(label=T['tile_use_gen'], command=self.use_generated)
        m.add_command(label=T['tile_use_file'], command=self.use_file)
        b = self.tile_btn
        m.tk_popup(b.winfo_rootx(), b.winfo_rooty() + b.winfo_height())

    def use_generated(self):
        self.ready_tile = None
        self.show_what()

    def use_file(self):
        p = filedialog.askopenfilename(filetypes=[('Pictures', '*.png *.jpg *.jpeg *.webp *.bmp *.gif *.iff'),
                                                  ('*', '*.*')])
        if not p:
            return
        try:
            im = Image.open(p)
            # a tile of WARP HUB as it is; anything else made one (224x140, 256 colours)
            if im.size == (W, H) and im.format == 'PNG' and im.mode == 'P':
                with open(p, 'rb') as f:
                    data = f.read()
            else:
                data = png_bytes(im.convert('RGB').resize((W, H), Image.LANCZOS)
                                 .quantize(256, method=Image.MEDIANCUT, dither=Image.NONE))
        except OSError as e:
            messagebox.showerror('WARP HUB Game Loader', str(e))
            return
        self.ready_tile = (data, p)
        self.show_what()

    def add_game(self):
        folder = filedialog.askdirectory(title=T['pick_game'])
        if not folder:
            return
        self.game_dir = folder
        if not self.name.get().strip():
            self.name.set(os.path.basename(folder.rstrip('\\/')))
        self.show_what()

    def send(self):
        """The tile alone, or the game drawer with the tile."""
        t = self.target()
        if t is None or self.sending:
            return
        png = self.ready_tile[0] if self.ready_tile else png_bytes(self.tile())
        if not self.game_dir:
            name = self.name.get().strip() or 'tile'
            try:
                with ws.Sender(t[0], t[1]) as s:
                    path = s.send_tile(png, name)
                self.status.set(T['tile_sent'] % path)
            except (ws.SendError, OSError) as e:
                self.status.set(T['send_fail'] % e)
            return
        kind = 'software' if self.kind.get() == 'soft' else 'game'
        self.busy(True)
        self.go_send(t, self.game_dir, kind, png, False)

    def go_send(self, t, folder, kind, png, overwrite):
        name = os.path.basename(folder.rstrip('\\/'))

        def progress(done, total, what):
            self.root.after(0, lambda: self.show_progress(name, done, total, what))

        def work():
            try:
                with ws.Sender(t[0], t[1]) as s:
                    drawer, prog = s.send_game(folder, kind, png, overwrite, progress,
                                               lambda: self.stop_send)
                self.root.after(0, lambda: self.game_done(T['game_sent'] % (drawer, prog)))
            except ws.SendError as e:
                if str(e) == 'exists' and not overwrite:
                    self.root.after(0, lambda: self.ask_overwrite(t, folder, kind, png, name))
                else:
                    self.root.after(0, lambda e=e: self.sent(T['send_fail'] % e))
            except OSError as e:
                self.root.after(0, lambda e=e: self.sent(T['send_fail'] % e))
        threading.Thread(target=work, daemon=True).start()

    def ask_overwrite(self, t, folder, kind, png, name):
        if messagebox.askyesno('WARP HUB Game Loader', T['exists'] % name):
            self.go_send(t, folder, kind, png, True)
        else:
            self.sent(T['send_fail'] % 'exists')

    def show_progress(self, name, done, total, what):
        pct = done * 100 // total if total else 100
        self.bar['value'] = done * 1000 // total if total else 1000
        self.status.set(T['sending'] % (name, pct, what))

    def sent(self, text):
        self.busy(False)
        self.status.set(text)

    def game_done(self, text):
        self.game_dir = ''                       # the next game is chosen again
        self.show_what()
        self.sent(text)

    # --- the private server (RP4): settings and update
    def server_dialog(self):
        d = tk.Toplevel(self.root)
        d.title(T['srv_title'])
        d.transient(self.root)
        d.resizable(False, False)
        srv = tk.StringVar(value=self.settings['server'])
        key = tk.StringVar(value=self.settings['key'])
        ttk.Label(d, text=T['srv_addr']).grid(row=0, column=0, sticky='w', padx=8, pady=(8, 0))
        ttk.Entry(d, textvariable=srv, width=40).grid(row=1, column=0, padx=8, sticky='we')
        ttk.Label(d, text=T['srv_key']).grid(row=2, column=0, sticky='w', padx=8, pady=(8, 0))
        ttk.Entry(d, textvariable=key, width=40, show='*').grid(row=3, column=0, padx=8, sticky='we')

        def ok():
            if srv.get().strip() != self.settings['server']:
                self.settings['pin'] = ''                # another server: its certificate again
            self.settings['server'] = srv.get().strip()
            self.settings['key'] = key.get()
            save_ini(self.settings)
            d.destroy()
            self.check(True)
        ttk.Button(d, text='OK', command=ok).grid(row=4, column=0, pady=8)
        d.grab_set()

    def fetch_version(self):
        s = self.settings
        try:
            body = server_get(s['server'], s['key'], s['pin'], '/pc/gameloader/' + VERSION_FILE)
        except CertUnknown as c:
            # the first connection: ask (in the window thread), the key not sent yet
            raise c
        return parse_version(body.decode('utf-8', 'replace'))

    def check(self, loud):
        if not (self.settings['server'] and self.settings['key']):
            if loud:
                self.server_dialog()
            return

        def work():
            try:
                res = ('ok', self.fetch_version())
            except CertUnknown as c:
                res = ('cert', c.sha)
            except ServerError as e:
                res = ('err', str(e))
            self.root.after(0, lambda: self.checked(res, loud))
        threading.Thread(target=work, daemon=True).start()

    def checked(self, res, loud):
        what, val = res
        if what == 'cert':
            if loud and messagebox.askyesno('WARP HUB Game Loader',
                                            T['cert_ask'] % (self.settings['server'], val)):
                self.settings['pin'] = val
                save_ini(self.settings)
                self.check(True)
            return
        if what == 'err':
            if loud:
                self.status.set(val)
            return
        v, files, notes = val
        if v and newer(v, GAME_LOADER_VERSION):
            self.new = val
            self.status.set(T['new_version'] % v)
            if FROZEN:                           # the sources (a developer) are updated by git
                self.update_btn.pack(side='right', padx=4)
        elif loud:
            self.status.set(T['up_to_date'] % GAME_LOADER_VERSION)

    def do_update(self):
        if self.new is None:
            return
        v, files, notes = self.new
        if not messagebox.askyesno('WARP HUB Game Loader',
                                   T['ask_update'] % (v, GAME_LOADER_VERSION, '\n'.join(notes))):
            return
        s = self.settings
        try:
            install_update(s['server'], s['key'], s['pin'], files)
        except (ServerError, OSError) as e:
            messagebox.showerror('WARP HUB Game Loader', str(e))
            return
        if messagebox.askyesno('WARP HUB Game Loader', T['updated'] % v):
            if FROZEN:
                subprocess.Popen([os.path.join(HERE, EXE)])
            else:
                subprocess.Popen([sys.executable, os.path.join(HERE, 'game_loader.pyw')])
            self.root.destroy()


if __name__ == '__main__':
    root = tk.Tk()
    App(root)
    root.mainloop()
