#!/usr/bin/env python3
"""WARP HUB Game Loader as one file: build/pc/WarpHubGameLoader.exe.

    python tools/build_game_loader.py

PyInstaller (pip install pyinstaller) packs tools/game_loader.pyw with
warphub_send.py, Python, Tk and Pillow into one exe that runs on Windows
without Python. The icon: the WARP logo over an orange box "GAME" (as the
program icon of WARP HUB). make_private.py puts the exe on the private server
(www/pc/gameloader/), from where the program updates itself.
"""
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


def main():
    os.makedirs(OUT, exist_ok=True)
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
    return 0


if __name__ == '__main__':
    sys.exit(main())
