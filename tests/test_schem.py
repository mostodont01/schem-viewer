import gzip, io, json, struct, zipfile
import pytest
from PIL import Image
from schem import nbt, convert
from schem.__main__ import main


def pay(t, v):
    if t in (3, 4): return struct.pack('>' + ' bhiq'[t], v)
    if t == 8: return struct.pack('>H', len(v)) + v.encode()
    if t == 9: return struct.pack('>bi', v[0], len(v[1])) + b''.join(pay(v[0], x) for x in v[1])
    if t == 10: return b''.join(struct.pack('>b', a) + pay(8, k) + pay(a, w) for k, (a, w) in v.items()) + b'\0'
    if t == 12: return struct.pack('>i', len(v)) + struct.pack(f'>{len(v)}q', *v)


def region(pos, size, palette, cells):
    v3 = lambda a: (10, {k: (3, v) for k, v in zip('xyz', a)}); bits = max(2, (len(palette) - 1).bit_length()); big = 0
    for i, c in enumerate(cells): big |= c << (i * bits)
    longs = [struct.unpack('>q', struct.pack('>Q', big >> 64 * i & 2**64 - 1))[0] for i in range((len(cells) * bits + 63) // 64)]
    pal = [{'Name': (8, 'minecraft:' + n), **({'Properties': (10, {k: (8, v) for k, v in p.items()})} if p else {})} for n, p in palette]
    return (10, {'Position': v3(pos), 'Size': v3(size), 'BlockStatePalette': (9, (10, pal)), 'BlockStates': (12, longs)})


@pytest.fixture
def schematic(tmp_path):
    stone = [('air', {}), ('stone', {}), ('redstone_wire', {}), ('odd', {'facing': 'up'})]
    # the second region has a negative size, as Litematica saves it when dragged the other way
    regs = {'Low': region((0, 0, 0), (2, 1, 2), stone, [1, 1, 0, 2]), 'High': region((1, 6, 1), (-2, -1, -1), stone, [3, 1])}
    f = tmp_path / 'my-farm.litematic'; f.write_bytes(gzip.compress(b'\x0a\0\0' + pay(10, {'Regions': (10, regs)}))); return f


@pytest.fixture
def jar(tmp_path):
    f = tmp_path / 'client.jar'; png = io.BytesIO(); Image.new('RGBA', (16, 16), 'gray').save(png, 'PNG')
    face = {d: {'texture': '#all', 'cullface': d} for d in convert.FACES}
    files = {'blockstates/stone.json': {'variants': {'': {'model': 'minecraft:block/stone'}}}, 'models/block/stone.json': {'parent': 'block/cube', 'textures': {'all': 'minecraft:block/stone'}},
             'models/block/cube.json': {'elements': [{'from': [0, 0, 0], 'to': [16, 16, 16], 'faces': face}]}, 'models/block/dot.json': {'textures': {'all': 'block/stone'}, 'elements': [{'from': [4, 0, 4], 'to': [12, 1, 12], 'faces': {'up': {'texture': '#all', 'tintindex': 0}}}]},
             'blockstates/redstone_wire.json': {'multipart': [{'when': {'north': 'none', 'east': 'none'}, 'apply': {'model': 'block/dot'}}, {'when': {'north': 'side|up'}, 'apply': {'model': 'block/cube'}}]}}
    with zipfile.ZipFile(f, 'w') as z:
        for k, v in files.items(): z.writestr(convert.A + k, json.dumps(v))
        for t in ('stone', 'oak_planks'): z.writestr(convert.A + f'textures/block/{t}.png', png.getvalue())
    return f


def test_regions(schematic):
    low, high = nbt.regions(schematic)
    assert low == ('Low', {(0, 0, 0): 'stone', (1, 0, 0): 'stone', (1, 0, 1): 'redstone_wire'})
    assert high == ('High', {(0, 6, 1): 'odd[facing=up]', (1, 6, 1): 'stone'})


def test_convert(schematic, jar):
    d, atlas, missing = convert.convert(schematic, jar); geo = dict(zip(d['states'], d['geo'])); solid = dict(zip(d['states'], d['solid']))
    assert missing == ['odd[facing=up]'] and geo['odd[facing=up]']          # unknown blocks are still drawn
    assert len(geo['stone']) == 6 and solid['stone'] and not solid['redstone_wire']
    assert len(geo['redstone_wire']) == 1 and geo['redstone_wire'][0][4] == 0xe01808   # no properties = the default state, a dot
    assert dict(d['materials']) == {'stone': 3, 'redstone_wire': 1, 'odd': 1} and atlas.width == d['n'] * 16


def test_publish_and_remove(schematic, jar, tmp_path, monkeypatch, capsys):
    import schem.__main__ as m
    monkeypatch.setattr(m, 'SITE', tmp_path / 'site'); monkeypatch.setattr(m, 'CONF', tmp_path / 'none.json')
    main(['publish', str(schematic), '--jar', str(jar), '--at', '1', '-2', '3']); main(['publish', str(schematic), '--jar', str(jar)])
    e, = json.loads((tmp_path / 'site/data/index.json').read_text())            # published twice, listed once
    assert (e['slug'], e['name'], e['at'], e['blocks'], e['size']) == ('my-farm', 'My farm', [1, -2, 3], 5, [2, 7, 2])
    assert (tmp_path / 'site/app.js').exists() and (tmp_path / 'site/data/my-farm.litematic').read_bytes() == schematic.read_bytes()
    main(['remove', 'my-farm']); assert not list((tmp_path / 'site/data').glob('my-farm*'))


def test_dig_outline(schematic, jar, tmp_path, monkeypatch):
    import schem.__main__ as m
    monkeypatch.setattr(m, 'SITE', tmp_path / 'site'); monkeypatch.setattr(m, 'CONF', tmp_path / 'none.json')
    f = tmp_path / 'dig.json'; f.write_text(json.dumps([{'name': 'Room', 'boxes': [[-7, 38, 5, -10, 36, 2]]}])); base = ['publish', str(schematic), '--jar', str(jar), '--dig', str(f)]
    with pytest.raises(SystemExit): main(base)                                  # a hole needs a place in the world
    main(base + ['--at', '-10', '30', '0'])
    assert json.loads((tmp_path / 'site/data/my-farm.json').read_text())['dig'] == [{'name': 'Room', 'boxes': [[0, 6, 2, 3, 8, 5]]}]
