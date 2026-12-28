"""schem publish <file.litematic> [--name NAME] [--at X Y Z] [--note TEXT] | schem remove <slug> | schem list | schem sync"""
import argparse, json, os, pathlib, re, shutil, subprocess, sys, time
from .convert import convert

HERE = pathlib.Path(__file__).resolve().parent.parent
SITE = pathlib.Path(os.environ.get('SCHEM_SITE', '~/.local/share/schem-viewer/site')).expanduser()
CONF = pathlib.Path('~/.config/schem-viewer.json').expanduser()      # {"jar": ..., "target": "server:schem-viewer/site/"}


def conf(): return json.loads(CONF.read_text()) if CONF.exists() else {}
def index(): return json.loads((SITE / 'data/index.json').read_text()) if (SITE / 'data/index.json').exists() else []
def write(path, text): tmp = path.with_suffix('.tmp'); tmp.write_text(text); tmp.replace(path)


def sync():
    """App files into the site folder, then the whole site to the server"""
    (SITE / 'data').mkdir(parents=True, exist_ok=True); shutil.copytree(HERE / 'web', SITE, dirs_exist_ok=True)
    if not (SITE / 'data/index.json').exists(): write(SITE / 'data/index.json', '[]')
    if target := conf().get('target'):
        # the list goes last, so the page never sees an entry whose files are still on the way
        for extra in (['--exclude=data/index.json'], []): subprocess.run(['rsync', '-a', '--delete', *extra, f'{SITE}/', target], check=True, timeout=120)
        print('sent to', target)


def digging(path, at):
    """Dig file: [{"name": ..., "boxes": [[x0, y0, z0, x1, y1, z1], ...]}] in world coordinates, ends included -> counted from the lowest corner"""
    if not at: sys.exit('--dig needs the position in the world: --at X Y Z')
    return [dict(name=d['name'], boxes=[[min(b[i], b[i + 3]) - at[i] for i in range(3)] + [max(b[i], b[i + 3]) - at[i] for i in range(3)] for b in d['boxes']]) for d in json.loads(pathlib.Path(path).read_text())]


def publish(a):
    jar = a.jar or conf().get('jar') or sys.exit(f'no client jar: give --jar or set it in {CONF}')
    name = a.name or pathlib.Path(a.file).stem.replace('-', ' ').capitalize(); slug = a.slug or re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')
    data, atlas, missing = convert(a.file, os.path.expanduser(jar)); old = next((e for e in index() if e['slug'] == slug), {})
    data.update(name=name, at=a.at or old.get('at'), note=a.note if a.note is not None else old.get('note', '')); (SITE / 'data').mkdir(parents=True, exist_ok=True)
    dig = data['dig'] = digging(a.dig, data['at']) if a.dig else []
    pts = [b for r in data['regions'] for b in r['blocks']]; size = [max(p[i] for p in pts) + 1 for i in range(3)]
    atlas.save(SITE / f'data/{slug}.png'); write(SITE / f'data/{slug}.json', json.dumps(data, separators=(',', ':'))); shutil.copy(a.file, SITE / f'data/{slug}.litematic')
    entry = dict(slug=slug, name=name, at=data['at'], blocks=len(pts), size=size, regions=[r['name'] for r in data['regions']], updated=int(time.time()))
    write(SITE / 'data/index.json', json.dumps([entry] + [e for e in index() if e['slug'] != slug]))
    print(f'{name}: {len(pts)} blocks, size {size}, regions {entry["regions"]}' + (f', {len(dig)} areas to dig' if dig else '') + (f'; no model for {missing}' if missing else ''))
    if not a.no_sync: sync()


def main(argv=None):
    p = argparse.ArgumentParser(prog='schem', description='Minecraft schematics on the phone'); s = p.add_subparsers(dest='cmd', required=True)
    q = s.add_parser('publish'); q.add_argument('file'); q.add_argument('--name'); q.add_argument('--slug'); q.add_argument('--at', nargs=3, type=int, metavar=('X', 'Y', 'Z')); q.add_argument('--note'); q.add_argument('--dig', help='JSON file with the boxes to dig out, see README'); q.add_argument('--jar'); q.add_argument('--no-sync', action='store_true')
    q = s.add_parser('remove'); q.add_argument('slug'); s.add_parser('list'); s.add_parser('sync'); a = p.parse_args(argv)
    if a.cmd == 'publish': publish(a)
    elif a.cmd == 'list': [print(f"{e['slug']:24} {e['blocks']:6} blocks  {e['name']}") for e in index()]
    elif a.cmd == 'sync': sync()
    else:
        if a.slug not in [e['slug'] for e in index()]: sys.exit(f'no schematic {a.slug}')
        write(SITE / 'data/index.json', json.dumps([e for e in index() if e['slug'] != a.slug])); [f.unlink() for x in ('json', 'png', 'litematic') if (f := SITE / f'data/{a.slug}.{x}').exists()]; sync()


if __name__ == '__main__': main()
