#!/usr/bin/env python3
"""Prepare the private source of WARP HUB: the full packages (with the data of
the games) for the Amigas of the owner, served by tools/private_server.py.

    python tools/make_private.py [--root ../WarpHub-private (next to WarpHub)] [--only settlers,vastar]

For every game of catalog/games/ with a LOCAL project drawer it takes the
newest private/<Name>-<version>-full.zip of that project (not the -pc-full
one), unpacks it into <root>/www/files/<key>/ (only files that changed) and
writes <root>/www/catalog.txt in the format of the public catalog with
"SOURCE private": the Amiga gets the files from

    https://<server>/files/<key>/<path>

after logging in. Names, descriptions, groups and requirements are those of
catalog/games, or of <root>/games when that drawer is there (extra
descriptions; the same key: the one of <root>/games wins); the drawer icon (<Root>.info), which the full ZIPs do not have,
comes from releases/amiga/ of the project. The picture: <root>/images, then
catalog/images/. Without --only, files and pictures of games no longer in the
catalog are removed from www/.

The private root never goes into a repo: it holds the data of the games.
"""
import argparse
import hashlib
import os
import re
import shutil
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import game_files  # noqa: E402
import make_catalog  # noqa: E402
import paths  # noqa: E402

FULL = re.compile(r'^(.+)-(\d+(?:\.\d+)*)-full\.zip$')
CHUNK = 1 << 20


def newest_full(private_dir, name=None, lower=False):
    best = None
    try:
        names = os.listdir(private_dir)
    except OSError:
        return None
    for n in names:
        m = FULL.match(n)
        if m is None or m.group(1).endswith('-pc'):
            continue
        if name and (m.group(1).lower() if lower else m.group(1)) != name:
            continue
        key = make_catalog.version_key(m.group(2))
        if best is None or key > best[0]:
            best = (key, n, m.group(1), m.group(2))
    return best and best[1:]


def sha_of_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(CHUNK), b''):
            h.update(block)
    return h.hexdigest()


def unpack(zip_path, dest, extra, log, progress=None):
    """Files of the ZIP (and extra {path: bytes}) into dest; returns
    {path: (size, sha256)}. A file already there with the same size and
    SHA-256 is not written again (the copy to the server sends only changes).
    progress(done_bytes, all_bytes, path) after every file, when given."""
    out = {}
    with zipfile.ZipFile(zip_path) as z:
        infos = [zi for zi in z.infolist() if not zi.is_dir()]
        # AmigaDOS (and Windows) names are case-blind: of ReadMe.txt and readme.txt
        # of one drawer only the last is taken, as UnZip leaves it - else two catalog
        # entries of one file and a failed install (26.12.2026)
        last = {zi.filename.lower(): zi for zi in infos}
        for zi in infos:
            if last[zi.filename.lower()] is not zi:
                log('  WARNING %s is the same name as %s on the Amiga - left out'
                    % (zi.filename, last[zi.filename.lower()].filename))
        infos = [zi for zi in infos if last[zi.filename.lower()] is zi]
        total, done = sum(zi.file_size for zi in infos), 0
        for zi in infos:
            rel = zi.filename
            if not make_catalog.path_ok(rel):
                log('  WARNING bad path %s - left out' % rel)
                continue
            target = os.path.join(dest, *rel.split('/'))
            h = hashlib.sha256()
            with z.open(zi) as src:
                for block in iter(lambda: src.read(CHUNK), b''):
                    h.update(block)
            sha = h.hexdigest()
            if not (os.path.exists(target) and os.path.getsize(target) == zi.file_size
                    and sha_of_file(target) == sha):
                os.makedirs(os.path.dirname(target), exist_ok=True)
                with z.open(zi) as src, open(target + '.tmp', 'wb') as f:
                    shutil.copyfileobj(src, f, CHUNK)
                os.replace(target + '.tmp', target)
            out[rel] = (zi.file_size, sha)
            done += zi.file_size
            if progress is not None:
                progress(done, total, rel)
    taken = {r.lower() for r in out}
    for rel, data in extra.items():
        if rel.lower() in taken:
            # AmigaDOS names are case-blind: Zod.info next to ZOD.info of the ZIP
            # would be the same file, two catalog entries and a failed install
            continue
        target = os.path.join(dest, *rel.split('/'))
        sha = hashlib.sha256(data).hexdigest()
        # not written again when the same (a new time would make private_sync send it)
        if not (os.path.exists(target) and os.path.getsize(target) == len(data)
                and sha_of_file(target) == sha):
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with open(target, 'wb') as f:
                f.write(data)
        out[rel] = (len(data), sha)
    return out


def build(game, projects, www, log):
    local = game['local'] if os.path.isabs(game['local']) else os.path.join(projects, *game['local'].split('/'))
    pdir = os.path.join(local, 'private')
    # two games in one project (C&C): the full ZIP whose name is the key of the game
    found = ((game.get('fullname') and newest_full(pdir, game['fullname']))
             or newest_full(pdir, game['key'], lower=True) or newest_full(pdir))
    if found is None:
        log('%s: no private/*-full.zip, left out' % game['key'])
        return None
    zip_name, root, version = found
    zip_path = os.path.join(local, 'private', zip_name)
    with zipfile.ZipFile(zip_path) as z:
        # the drawer icon next to the drawer (ZOD: ZOD/ and ZOD.info) is not a second root
        tops = {n.split('/')[0] for n in z.namelist()}
    drawers = {t for t in tops if not t.lower().endswith('.info')}
    if len(drawers) == 1:
        root = drawers.pop()
    extra = {}
    icon = os.path.join(local, 'releases', 'amiga', root + '.info')
    if not os.path.exists(icon):
        icon = os.path.join(local, 'releases-ra', 'amiga', root + '.info')
    if os.path.exists(icon):
        with open(icon, 'rb') as f:
            extra[root + '.info'] = f.read()
    dest = os.path.join(www, 'files', game['key'])
    files = unpack(zip_path, dest, extra, log)
    g = entry(game, root, version, zip_name, os.path.getsize(zip_path), files)
    log('%s %s (full): %d files, %d bytes' % (game['key'], version, len(g['files']),
                                               sum(e[1] for e in g['files'])))
    return g


def entry(game, root, version, zip_name, zip_size, files):
    """The catalog entry of a full package unpacked as files {path: (size, sha256)}."""
    names = set(files)
    entries = [(rel, files[rel][0], files[rel][1], make_catalog.flag_of(rel, root, names))
               for rel in sorted(files)]
    notes = {}
    for lang, suffix in (('pl', ''), ('en', '_en'), ('de', '_de')):
        p = '%s/doc/%s_release%s.txt' % (root, root, suffix)
        if p in files:
            notes[lang] = p
    readmes = sorted(p for p in files if p.rsplit('/', 1)[-1] == 'ReadMe.txt'
                     and p.count('/') >= 2)
    return {'key': game['key'], 'name': game.get('name', {}), 'desc': game.get('desc', {}),
            'repo': game.get('repo') or 'private/' + game['key'], 'branch': 'private',
            'version': version, 'zip': (zip_name, zip_size),
            'source': 'private', 'notes': notes, 'readmes': readmes, 'files': entries,
            'tags': game.get('tags', []), 'req': game.get('req', {}), 'run': game.get('run'),
            'firmware': game.get('firmware')}


def all_games(public_dir, extra_dir):
    """The games of catalog/games and of extra_dir (when it is there); the same
    key: the one of extra_dir wins. In gallery order."""
    games = {g['key']: g for g in game_files.load_games(public_dir)}
    if os.path.isdir(extra_dir):
        for g in game_files.load_games(extra_dir):
            games[g['key']] = g
    return sorted(games.values(), key=lambda g: (g['order'], g['key']))


def drop_old(www, keys, log):
    """files/<key>/ and images/<key>.png of games no longer in the catalog."""
    files = os.path.join(www, 'files')
    for k in sorted(os.listdir(files)) if os.path.isdir(files) else []:
        if k not in keys and os.path.isdir(os.path.join(files, k)):
            shutil.rmtree(os.path.join(files, k))
            log('%s: no longer in the catalog - files removed' % k)
    images = os.path.join(www, 'images')
    for n in sorted(os.listdir(images)) if os.path.isdir(images) else []:
        if n.endswith('.png') and n[:-4] not in keys:
            os.remove(os.path.join(images, n))


PC_SOURCES = ('game_loader.pyw', 'warphub_send.py')
PC_EXE = 'WarpHubGameLoader.exe'
# the builds of tools/build_game_loader.py: the file and its version file
# (Windows keeps version.txt: what Game Loader 1.1 asks for)
PC_BUILDS = ((PC_EXE, 'version.txt'), ('WarpHubGameLoader-linux.tar.gz', 'version-linux.txt'))


def pc_program(tools, www, log, exe_dir=None):
    """WARP HUB Game Loader (the PC program, made by tools/build_game_loader.py
    in build/pc: the exe for Windows, a tar.gz for Linux) into
    www/pc/gameloader/, each with its version file: VERSION <v>
    (GAME_LOADER_VERSION of game_loader.pyw), FILE <name> <size> <sha256>, NOTE
    lines from tools/game_loader_notes.txt. The program asks for its version
    file (with the same key as WARP HUB) and updates itself; WARP HUB 0.29
    takes the file from there for the browser of the PC. A build older than
    its sources is not sent (built again first). Unchanged files are not
    written again (private_sync sends only changed ones)."""
    src = os.path.join(tools, PC_SOURCES[0])
    exe_dir = exe_dir or os.path.join(os.path.dirname(tools), 'build', 'pc')
    if not os.path.exists(src):
        return
    with open(src, encoding='utf-8') as f:
        m = re.search(r"^GAME_LOADER_VERSION = '([0-9.]+)'", f.read(), re.M)
    if m is None:
        log('game_loader.pyw: no GAME_LOADER_VERSION - not on the server')
        return
    newest = max(os.path.getmtime(os.path.join(tools, n)) for n in PC_SOURCES)
    builds = []
    for name, vname in PC_BUILDS:
        b = os.path.join(exe_dir, name)
        if not os.path.exists(b):
            log('WARP HUB Game Loader: no %s - python tools/build_game_loader.py' % name)
        elif os.path.getmtime(b) < newest:
            log('WARP HUB Game Loader: %s is older than its sources - build it again '
                '(python tools/build_game_loader.py); not sent' % name)
        else:
            builds.append((name, vname, b))
    if not builds:
        return
    out = os.path.join(www, 'pc', 'gameloader')
    os.makedirs(out, exist_ok=True)
    keep = {n for n, _ in PC_BUILDS} | {v for _, v in PC_BUILDS}
    for old in os.listdir(out):                 # the Python files of version 1.0
        if old not in keep:
            os.remove(os.path.join(out, old))
    notes = []
    nf = os.path.join(tools, 'game_loader_notes.txt')
    if os.path.exists(nf):
        with open(nf, encoding='utf-8') as f:
            notes = ['NOTE ' + ln.rstrip('\n') for ln in f]
    for name, vname, b in builds:
        d = os.path.join(out, name)
        if not (os.path.exists(d) and sha_of_file(d) == sha_of_file(b)):
            shutil.copyfile(b, d)
        lines = ['VERSION %s' % m.group(1), 'FILE %s %d %s' % (name, os.path.getsize(b), sha_of_file(b))]
        text = '\n'.join(lines + notes) + '\n'
        v = os.path.join(out, vname)
        old = open(v, encoding='utf-8').read() if os.path.exists(v) else None
        if old != text:
            with open(v, 'w', encoding='utf-8', newline='\n') as f:
                f.write(text)
    log('WARP HUB Game Loader %s: www/pc/gameloader (%s)' % (m.group(1), ', '.join(n for n, _, _ in builds)))


def main(argv=None):
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    projects = paths.GAMES
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--root', default=os.path.join(os.path.dirname(here), 'WarpHub-private'))
    ap.add_argument('--games', default=os.path.join(here, 'catalog', 'games'))
    ap.add_argument('--only', help='comma separated keys')
    args = ap.parse_args(argv)
    www = os.path.join(args.root, 'www')
    os.makedirs(www, exist_ok=True)
    only = set(args.only.split(',')) if args.only else None
    games = []
    for game in all_games(args.games, os.path.join(args.root, 'games')):
        if not game.get('local') or (only and game['key'] not in only):
            continue
        g = build(game, projects, www, print)
        if g is None:
            continue
        if game.get('flat'):
            make_catalog.apply_flat(g)          # WARP HUB itself: a file in SYS:WarpApps
        img = os.path.join(args.root, 'images', game['key'] + '.png')
        if not os.path.exists(img):
            img = os.path.join(here, 'catalog', 'images', game['key'] + '.png')
        if os.path.exists(img):
            os.makedirs(os.path.join(www, 'images'), exist_ok=True)
            out = os.path.join(www, 'images', game['key'] + '.png')
            if not (os.path.exists(out) and sha_of_file(out) == sha_of_file(img)):
                shutil.copyfile(img, out)       # the same: not again (private_sync)
            g['image'] = make_catalog.image_of(www, game['key'])
        games.append(g)
    if only is None:
        drop_old(www, {g['key'] for g in games}, print)
    pc_program(os.path.join(here, 'tools'), www, print)
    text = make_catalog.write_catalog(games).replace(
        '# made by tools/make_catalog.py from catalog/games/ (do not edit)',
        '# private: made by tools/make_private.py (do not edit, never in a repo)')
    with open(os.path.join(www, 'catalog.txt.tmp'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)
    os.replace(os.path.join(www, 'catalog.txt.tmp'), os.path.join(www, 'catalog.txt'))
    print('%s: %d games' % (os.path.join(www, 'catalog.txt'), len(games)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
