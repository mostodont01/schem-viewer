"""Turn a .litematic into data for the web viewer, with the models and textures of an installed Minecraft client.
The output holds Minecraft textures: keep it private."""
import io, json, math, zipfile
from PIL import Image
from . import nbt
A = 'assets/minecraft/'
nn = lambda s: s.replace('minecraft:', '')


class Pack:
    """Block models and textures of one client jar"""
    def __init__(self, jar): self.zip = zipfile.ZipFile(jar); self.tex = {}
    def json(self, path): return json.loads(self.zip.read(A + path))
    def model(self, name):
        m = self.json(f'models/{nn(name)}.json'); p = m.get('parent'); r = self.model(p) if p and 'builtin' not in p else {'textures': {}, 'elements': []}
        return {'textures': {**r['textures'], **m.get('textures', {})}, 'elements': m.get('elements') or r['elements']}
    def texture(self, textures, ref):
        while True:
            if isinstance(ref, dict): ref = ref.get('sprite')
            if not ref.startswith('#'): return self.tex.setdefault(nn(ref), len(self.tex))
            ref = textures[ref[1:]]
    def atlas(self):
        n = max(1, math.ceil(math.sqrt(len(self.tex)))); im = Image.new('RGBA', (n * 16, n * 16))
        for t, i in self.tex.items():
            tile = Image.open(io.BytesIO(self.zip.read(f'{A}textures/{t}.png'))).convert('RGBA'); w = tile.width
            im.paste(tile.crop((0, 0, w, w)).resize((16, 16), Image.NEAREST), (i % n * 16, i // n * 16))
        return n, im


# ---- geometry
DIRS=dict(down=(0,-1,0),up=(0,1,0),north=(0,0,-1),south=(0,0,1),west=(-1,0,0),east=(1,0,0)); SH=dict(up=1,down=.55,north=.8,south=.8,west=.66,east=.66)
def quad(d,a,b):   # corners: top-left, bottom-left, bottom-right, top-right seen from outside; default uv
    x,y,z=a;X,Y,K=b
    return {'up':([(x,Y,z),(x,Y,K),(X,Y,K),(X,Y,z)],[x,z,X,K]),'down':([(x,y,K),(x,y,z),(X,y,z),(X,y,K)],[x,16-K,X,16-z]),'north':([(X,Y,z),(X,y,z),(x,y,z),(x,Y,z)],[16-X,16-Y,16-x,16-y]),'south':([(x,Y,K),(x,y,K),(X,y,K),(X,Y,K)],[x,16-Y,X,16-y]),
     'west':([(x,Y,z),(x,y,z),(x,y,K),(x,Y,K)],[z,16-Y,K,16-y]),'east':([(X,Y,K),(X,y,K),(X,y,z),(X,Y,z)],[16-K,16-Y,16-z,16-y])}[d]
def rot(p,ax,deg,o=(8,8,8),sc=False):
    t=math.radians(deg); c,s=math.cos(t),math.sin(t); x,y,z=(q-w for q,w in zip(p,o)); k=1/max(abs(c),1e-6) if sc else 1
    if ax=='x': y,z=(y*c-z*s)*k,(y*s+z*c)*k
    elif ax=='y': x,z=(x*c+z*s)*k,(-x*s+z*c)*k
    else: x,y=(x*c-y*s)*k,(x*s+y*c)*k
    return (x+o[0],y+o[1],z+o[2])
def quads(pack,v,tint):
    m=pack.model(v['model']); R=[]
    for e in m['elements']:
        for d,f in e['faces'].items():
            P,uv=quad(d,e['from'],e['to']); uv=f.get('uv',uv); r=e.get('rotation')
            if r and 'axis' in r: P=[rot(p,r['axis'],r['angle'],r['origin'],r.get('rescale')) for p in P]
            for ax in 'xy':
                if v.get(ax): P=[rot(p,ax,-v[ax]) for p in P]
            U=[(uv[0],uv[1]),(uv[0],uv[3]),(uv[2],uv[3]),(uv[2],uv[1])]; k=f.get('rotation',0)//90; U=U[k:]+U[:k]
            a,b,c=P[:3]; n=[(b[i]-a[i]) for i in range(3)]; q=[(c[i]-a[i]) for i in range(3)]; N=(n[1]*q[2]-n[2]*q[1],n[2]*q[0]-n[0]*q[2],n[0]*q[1]-n[1]*q[0]); D=max(DIRS,key=lambda w:sum(i*j for i,j in zip(DIRS[w],N)))
            R.append([[round(i/16,4) for p in P for i in p],[round(i/16,4) for u in U for i in u],pack.texture(m['textures'],f['texture']),SH[D],tint if 'tintindex' in f else 0])
    return R
def box(pack,a,b,t,d=1): return [[[i/16 for p in quad(f,a,b)[0] for i in p],[0,0,0,1,1,1,1,0],pack.texture({},t),SH[f]*d,0] for f in DIRS]
def state(pack,k):
    n,_,p=nn(k).partition('['); pr=dict(a.split('=') for a in p[:-1].split(',')) if p else {}
    if n in ('lava','water'): return box(pack,(0,0,0),(16,14,16),f'block/{n}_still',1 if n=='lava' else .7)
    if n=='trapped_chest': n='chest'
    if n=='ender_chest' and 'facing' in pr: n='chest'
    if n=='chest':
        a,b=[1,0,1],[15,14,15]; t,f=pr.get('type'),pr['facing']; ax={'north':(0,1),'south':(0,-1),'east':(2,1),'west':(2,-1)}[f]
        if t in('left','right'):
            hi=(ax[1]>0)==(t=='left')
            if hi: b[ax[0]]=16
            else: a[ax[0]]=0
        L=[7,7,7],[9,11,9]; i,s={'north':(2,-1),'south':(2,1),'west':(0,-1),'east':(0,1)}[f]; L[0][i],L[1][i]=(15,16) if s>0 else (0,1)
        if t in('left','right'): L[0][ax[0]],L[1][ax[0]]=(15,16) if hi else (0,1)
        return box(pack,a,b,'block/oak_planks',.85)+box(pack,*L,'block/iron_block')
    bs=pack.json(f'blockstates/{n}.json'); tint={'redstone_wire':0xe01808,'water':0x3f76e4,'lily_pad':0x208030,'sugar_cane':0x91bd59,'grass_block':0x91bd59,'short_grass':0x91bd59,'vine':0x59ae30}.get(n,0x59ae30 if n.endswith('_leaves') else 0xffffff); one=lambda v:v[0] if isinstance(v,list) else v
    ok=lambda w:any(ok(q) for q in w['OR']) if 'OR' in w else all(ok(q) for q in w['AND']) if 'AND' in w else all(str(pr.get(a,'none' if n=='redstone_wire' else 'false')).lower() in str(v).lower().split('|') for a,v in w.items())
    if 'variants' in bs:
        v=next(one(v) for key,v in bs['variants'].items() if all(pr.get(q.split('=')[0],q.split('=')[1])==q.split('=')[1] for q in key.split(',') if q)); return quads(pack,v,tint)
    return sum((quads(pack,one(q['apply']),tint) for q in bs['multipart'] if 'when' not in q or ok(q['when'])),[])


FACES = ('down', 'up', 'north', 'south', 'west', 'east')
def full(geo): return len(geo) == 6 and all(set(q[0]) <= {0, 1, 0.0, 1.0} for q in geo)
SEE_THROUGH = ('glass', 'leaves', 'spawner', 'ice', 'slime', 'honey')


def convert(path, jar):
    """-> (data for the page, atlas image, blocks without a model)"""
    pack = Pack(jar); states = {}; missing = []; regs = []; count = {}
    for name, blocks in nbt.regions(path):
        rows = []
        for (x, y, z), k in sorted(blocks.items(), key=lambda t: t[0][1]):
            rows.append([x, y, z, states.setdefault(k, len(states))]); n = k.split('[')[0]; count[n] = count.get(n, 0) + 1
        regs.append(dict(name=name, blocks=rows))
    geo = []
    for k in states:
        try: g = state(pack, k)
        except (KeyError, StopIteration, TypeError, AttributeError): g = []
        if not g: missing.append(k); g = box(pack, (2, 0, 2), (14, 12, 14), 'block/oak_planks')
        geo.append(g)
    n, atlas = pack.atlas()
    solid = [full(g) and not any(s in k for s in SEE_THROUGH) for k, g in zip(states, geo)]
    return dict(n=n, states=list(states), geo=geo, solid=solid, regions=regs, materials=sorted(count.items(), key=lambda t: -t[1])), atlas, missing
