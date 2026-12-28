"""Just enough NBT to read .litematic files."""
import gzip, io, struct


def load(path):
    f = io.BytesIO(gzip.open(path).read())
    unpack = lambda s: struct.unpack('>' + s, f.read(struct.calcsize('>' + s)))
    text = lambda: f.read(unpack('H')[0]).decode('utf8', 'replace')

    def value(t):
        if 1 <= t <= 6: return unpack('_bhiqfd'[t])[0]
        if t == 7: return f.read(unpack('i')[0])
        if t == 8: return text()
        if t == 9:
            kind, n = unpack('bi')
            return [value(kind) for _ in range(n)]
        if t == 10:
            d = {}
            while kind := unpack('b')[0]:
                key = text(); d[key] = value(kind)
            return d
        if t in (11, 12): return list(unpack(f"{unpack('i')[0]}{'i' if t == 11 else 'q'}"))
        raise ValueError(f'unknown NBT tag {t}')
    unpack('b'); text()
    return value(10)


def regions(path):
    """-> [(region name, {(x, y, z): 'block[state]'})], positions counted from the lowest corner of the whole schematic"""
    out = []
    for name, g in load(path)['Regions'].items():
        size = [g['Size'][k] for k in 'xyz']; ax, ay, az = map(abs, size)
        corner = [g['Position'][k] + (s + 1 if s < 0 else 0) for k, s in zip('xyz', size)]
        pal = []
        for e in g['BlockStatePalette']:
            props = ','.join(f'{a}={b}' for a, b in sorted((e.get('Properties') or {}).items()))
            pal.append(e['Name'].removeprefix('minecraft:') + (f'[{props}]' if props else ''))
        bits = max(2, (len(pal) - 1).bit_length()); data = [v & (2**64 - 1) for v in g['BlockStates']] + [0]; blocks = {}
        for i in range(ax * ay * az):
            o = i * bits; k = pal[((data[o // 64] | data[o // 64 + 1] << 64) >> (o % 64)) & ((1 << bits) - 1)]
            if k.split('[')[0] in ('air', 'cave_air', 'void_air', 'structure_void'): continue
            y, q = divmod(i, ax * az); z, x = divmod(q, ax); blocks[x + corner[0], y + corner[1], z + corner[2]] = k
        out.append((name, blocks))
    lo = [min(p[i] for _, b in out for p in b) for i in range(3)]
    return [(n, {tuple(a - c for a, c in zip(p, lo)): k for p, k in b.items()}) for n, b in out]
