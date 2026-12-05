#!/usr/bin/env python3
"""WARP HUB Game Loader as one file: build/pc/WarpHubGameLoader.exe (Windows)
and build/pc/WarpHubGameLoader-linux.tar.gz (Linux, x86-64).

    python tools/build_game_loader.py [--windows] [--linux]   (both without one)

PyInstaller (pip install pyinstaller) packs tools/game_loader.pyw with
warphub_send.py, Python, Tk and Pillow into one exe that runs on Windows
without Python. The icon: the WARP logo over an orange box "GAME" (as the
program icon of WARP HUB). make_private.py puts the exe on the private server
(www/pc/gameloader/), from where the program updates itself and WARP HUB
0.29 gives it to the browser of the PC.

Linux: built in Docker on Debian 11 (glibc 2.31: Ubuntu 20.04, Debian 11 and
newer), with free fonts packed in (League Spartan, Liberation Sans, DejaVu
Sans; their licences in fonts/). The tar.gz keeps the program executable.
"""
import argparse
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, 'build', 'pc')
LOGO = os.path.join(HERE, 'amiga', 'icon', 'src', 'warp-logo-002.png')
ORANGE = (255, 163, 26, 255)


def icon(path):
    n = 256
    im = Image.new('RGBA', (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((4, 4, n - 5, n - 5), 40, fill=(14, 18, 30, 255))
    logo = Image.open(LOGO).convert('RGBA')
    logo.thumbnail((n - 40, 120), Image.LANCZOS)
    im.alpha_composite(logo, ((n - logo.width) // 2, 22))
    d.rounded_rectangle((26, 150, n - 27, n - 26), 22, fill=ORANGE)
    try:
        font = ImageFont.truetype(r'C:\Windows\Fonts\ariblk.ttf', 58)
    except OSError:
        font = ImageFont.load_default()
    b = d.textbbox((0, 0), 'GAME', font=font)
    d.text(((n - (b[2] - b[0])) // 2 - b[0], 150 + (n - 26 - 150 - (b[3] - b[1])) // 2 - b[1]),
           'GAME', font=font, fill=(0, 0, 0, 255))
    im.save(path, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])


LINUX_IMAGE = 'python:3.12-bullseye'
LINUX_SCRIPT = r'''
set -e
apt-get update -qq >/dev/null
apt-get install -y -qq fonts-dejavu-core fonts-liberation2 fonts-league-spartan >/dev/null
pip install -q pyinstaller==%(pyi)s pillow==%(pil)s
mkdir -p /w/fonts
cp /usr/share/fonts/opentype/league-spartan/LeagueSpartan-Black.otf \
   /usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf \
   /usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf /w/fonts/
for p in fonts-league-spartan fonts-liberation2 fonts-dejavu-core; do
  cp /usr/share/doc/$p/copyright /w/fonts/$p.copyright.txt
done
cd /w
pyinstaller --noconfirm --clean --onefile --windowed --name WarpHubGameLoader \
  --distpath /w/dist --workpath /w/work --specpath /w/work \
  --paths /src/tools --hidden-import warphub_send --hidden-import PIL._tkinter_finder --exclude-module numpy \
  --add-data /w/fonts:fonts /src/tools/game_loader.pyw >/w/pyinstaller.log 2>&1 || {
  tail -30 /w/pyinstaller.log; exit 1; }
python - <<'EOF'
import tarfile
t = tarfile.open('/out/WarpHubGameLoader-linux.tar.gz', 'w:gz')
i = t.gettarinfo('/w/dist/WarpHubGameLoader', 'WarpHubGameLoader')
i.mode, i.uid, i.gid, i.uname, i.gname = 0o755, 0, 0, '', ''
t.addfile(i, open('/w/dist/WarpHubGameLoader', 'rb'))
t.close()
EOF
'''


def build_linux():
    """The Linux build in Docker: the same PyInstaller and Pillow as on this PC."""
    from importlib.metadata import version
    script = LINUX_SCRIPT % {'pyi': version('pyinstaller'), 'pil': version('pillow')}
    out = os.path.join(OUT, 'WarpHubGameLoader-linux.tar.gz')
    if os.path.exists(out):
        os.remove(out)
    subprocess.check_call(['docker', 'run', '--rm', '-v', HERE + ':/src:ro', '-v', OUT + ':/out',
                           LINUX_IMAGE, 'bash', '-c', script.replace('\r\n', '\n')])
    print('%s: %.1f MB' % (out, os.path.getsize(out) / 1048576))


def build_windows():
    exe = os.path.join(OUT, 'WarpHubGameLoader.exe')
    if os.path.exists(exe):
        # a running exe cannot be overwritten, but it can be renamed
        if os.path.exists(exe + '.old'):
            os.remove(exe + '.old')
        os.replace(exe, exe + '.old')
    ico = os.path.join(OUT, 'game_loader.ico')
    icon(ico)
    cmd = [sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean', '--onefile', '--windowed',
           '--name', 'WarpHubGameLoader', '--icon', ico,
           '--distpath', OUT, '--workpath', os.path.join(OUT, 'work'), '--specpath', os.path.join(OUT, 'work'),
           '--paths', os.path.join(HERE, 'tools'), '--hidden-import', 'warphub_send',
           '--exclude-module', 'numpy',
           os.path.join(HERE, 'tools', 'game_loader.pyw')]
    subprocess.check_call(cmd)
    exe = os.path.join(OUT, 'WarpHubGameLoader.exe')
    print('%s: %.1f MB' % (exe, os.path.getsize(exe) / 1048576))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--windows', action='store_true')
    ap.add_argument('--linux', action='store_true')
    a = ap.parse_args()
    both = not (a.windows or a.linux)
    os.makedirs(OUT, exist_ok=True)
    if a.windows or both:
        build_windows()
    if a.linux or both:
        build_linux()
    return 0


if __name__ == '__main__':
    sys.exit(main())
