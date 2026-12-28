import * as T from 'three'; import { OrbitControls } from './vendor/OrbitControls.js';
const $ = i => document.getElementById(i), get = async u => { const r = await fetch(u, { cache: 'no-cache' }); if (!r.ok) throw Error(u + ' ' + r.status); return r.json() };
let index = [], cur = null, D, regs = [], ys = [], only = false, digOn = false, digM = [], S;
const nice = k => k.split('[')[0].replaceAll('_', ' ');

function list() {
  $('items').replaceChildren(...index.map(e => { const a = document.createElement('a'), b = document.createElement('b'), s = document.createElement('span'); a.className = 'item'; a.href = '#' + e.slug; b.textContent = e.name;
    s.textContent = `${e.blocks} blocks, ${e.size.join(' × ')}${e.at ? ', lowest corner ' + e.at.join(' ') : ''}`; a.append(b, s); return a }));
  if (!index.length) $('items').textContent = 'No schematics yet. Publish one with: schem publish file.litematic';
}
function scene() {
  if (S) return S; const r = new T.WebGLRenderer({ antialias: true }); r.setPixelRatio(Math.min(devicePixelRatio, 2)); $('view').prepend(r.domElement);
  const s = new T.Scene(); s.background = new T.Color(0x1b1719); const cam = new T.PerspectiveCamera(45, 1, .1, 2000), o = new OrbitControls(cam, r.domElement); o.enableDamping = true; o.addEventListener('change', draw);
  let d0; r.domElement.addEventListener('pointerdown', e => d0 = [e.clientX, e.clientY]); r.domElement.addEventListener('pointerup', e => { if (d0 && Math.hypot(e.clientX - d0[0], e.clientY - d0[1]) < 8) pick(e) });
  return S = { r, s, cam, o, meshes: [] };
}
let queued = false;
function draw() { if (!queued) { queued = true; requestAnimationFrame(() => { queued = false; if (!cur) return; S.o.update(); S.r.render(S.s, S.cam) }) } }
function pick(e) {
  const c = new T.Raycaster(); c.setFromCamera(new T.Vector2(e.clientX / innerWidth * 2 - 1, 1 - e.clientY / innerHeight * 2), S.cam); const h = c.intersectObjects(S.meshes.filter(m => m.visible))[0]; if (!h) return pickDig(c);
  const b = h.object.own[h.faceIndex], k = D.states[b[3]], f = /(?:facing|orientation)=(\w+)/.exec(k), p = D.at ? D.at.map((l, i) => l + b[i]) : b.slice(0, 3); $('pick').textContent = `${nice(k)}${f ? ', facing ' + f[1].split('_')[0] : ''} at ${p.join(' ')}`;
}
// ---- what to dig out: the outline of every area, cut at the layer that is showing
const world = b => { const a = D.at || [0, 0, 0]; return [0, 1, 2, 3, 4, 5].map(i => b[i] + a[i % 3]) };
const bounds = d => { const q = [0, 1, 2, 3, 4, 5].map(i => Math[i < 3 ? 'min' : 'max'](...d.boxes.map(b => b[i]))); return q };
function describe(q) { const w = world(q), n = [0, 1, 2].map(i => q[i + 3] - q[i] + 1), a = w.slice(0, 3).join(' '); return n.every(v => v === 1) ? '1 block at ' + a : `${n.join(' × ')}, from ${a} to ${w.slice(3).join(' ')}` }
const volume = d => d.boxes.reduce((n, b) => n + (b[3] - b[0] + 1) * (b[4] - b[1] + 1) * (b[5] - b[2] + 1), 0);
function pickDig(c) { const h = c.intersectObjects(digM.filter(m => m.isMesh))[0]; if (!h) return; const near = b => [0, 1, 2].reduce((n, i) => n + Math.max(0, b[i] - h.point['xyz'[i]], h.point['xyz'[i]] - b[i + 3] - 1), 0), d = h.object.dig, b = [...d.boxes].sort((a, c) => near(a) - near(c))[0]; $('pick').textContent = `Dig: ${d.name}, ${describe(b)}` }
function drawDig(lo, hi) {
  for (const m of digM) { S.s.remove(m); m.geometry.dispose() } digM = []; if (!digOn) return;
  for (const d of D.dig) {
    const cells = new Set(), k = (x, y, z) => x + ',' + y + ',' + z, P = [], F = [];
    for (const b of d.boxes) for (let y = Math.max(b[1], lo); y <= Math.min(b[4], hi); y++) for (let x = b[0]; x <= b[3]; x++) for (let z = b[2]; z <= b[5]; z++) cells.add(k(x, y, z));
    const seen = new Set();
    for (const c of cells) { const p = c.split(',').map(Number);
      for (let a = 0; a < 3; a++) { const u = (a + 1) % 3, v = (a + 2) % 3;
        for (const [i, j] of [[0, 0], [1, 0], [0, 1], [1, 1]]) {        // the four edges along axis a: drawn where the surface turns
          const e = [...p]; e[u] += i; e[v] += j; const id = a + ':' + e; if (seen.has(id)) continue; seen.add(id);
          const at = (m, n) => { const q = [...e]; q[u] -= m; q[v] -= n; return cells.has(q.join(',')) }, w = [at(0, 0), at(1, 0), at(0, 1), at(1, 1)], n = w.filter(Boolean).length;
          if (n === 1 || n === 3 || (n === 2 && w[0] === w[3])) { const f = [...e]; f[a]++; P.push(...e, ...f) }
        }
        for (const s of [0, 1]) { const q = [...p]; q[a] += s ? 1 : -1; if (cells.has(q.join(','))) continue; const o = [...p]; o[a] += s; const A = [...o], B = [...o], C = [...o], E = [...o]; B[u]++; C[u]++; C[v]++; E[v]++; F.push(...A, ...B, ...C, ...A, ...C, ...E) } } }
    if (!P.length) continue; const geo = q => new T.BufferGeometry().setAttribute('position', new T.Float32BufferAttribute(q, 3));
    const line = new T.LineSegments(geo(P), S.digLine ??= new T.LineBasicMaterial({ color: 0xf2b632 })), fill = new T.Mesh(geo(F), S.digFill ??= new T.MeshBasicMaterial({ color: 0xf2b632, transparent: true, opacity: .13, side: T.DoubleSide, depthWrite: false }));
    fill.dig = d; digM.push(line, fill); S.s.add(line, fill);
  }
}
function mesh(bl, mat) {
  const P = [], U = [], C = [], I = [], own = [], col = new T.Color(), key = (x, z) => x * 4096 + z, solid = new Set(bl.filter(b => D.solid[b[3]]).map(b => key(b[0], b[2])));
  for (const b of bl) for (const [p, u, t, sh, ti] of D.geo[b[3]]) {
    if (D.solid[b[3]]) { const mx = (p[0] + p[3] + p[6] + p[9]) / 4, mz = (p[2] + p[5] + p[8] + p[11]) / 4, dx = mx < .01 ? -1 : mx > .99 ? 1 : 0, dz = mz < .01 ? -1 : mz > .99 ? 1 : 0; if ((dx || dz) && solid.has(key(b[0] + dx, b[2] + dz))) continue }
    const k = P.length / 3; for (let i = 0; i < 4; i++) { P.push(p[i * 3] + b[0], p[i * 3 + 1] + b[1], p[i * 3 + 2] + b[2]); const c = v => Math.min(.99, Math.max(.01, v)); U.push((t % D.n + c(u[i * 2])) / D.n, 1 - (Math.floor(t / D.n) + c(u[i * 2 + 1])) / D.n); col.set(ti || 0xffffff).multiplyScalar(sh * sh); C.push(col.r, col.g, col.b) }
    I.push(k, k + 1, k + 2, k, k + 2, k + 3); own.push(b, b)
  }
  const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new T.Float32BufferAttribute(U, 2)); g.setAttribute('color', new T.Float32BufferAttribute(C, 3)); g.setIndex(I);
  const m = new T.Mesh(g, mat); m.own = own; return m;
}
function layers() {   // layers of the regions switched on; layers with nothing but scaffolding go together with the next one
  const top = ys[+$('y').value]; const all = new Set(), real = new Set();
  D.regions.forEach((r, i) => { if (regs[i]) for (const b of r.blocks) { all.add(b[1]); if (!D.states[b[3]].startsWith('scaffolding')) real.add(b[1]) } });
  if (digOn) for (const d of D.dig) for (const b of d.boxes) for (let y = b[1]; y <= b[4]; y++) real.add(y);
  ys = [...(real.size ? real : all)].sort((a, b) => a - b); $('y').max = Math.max(0, ys.length - 1); let i = ys.findLastIndex(y => y <= top); $('y').value = top === undefined || i < 0 ? ys.length - 1 : i;
}
function show() {
  const i = +$('y').value, y = ys[i], from = i ? ys[i - 1] + 1 : -1e9, last = i === ys.length - 1;
  for (const m of S.meshes) m.visible = regs[m.reg] && (only ? m.y <= y && m.y >= (i ? from : y) : m.y <= y || last);
  drawDig(only && i ? from : -1e9, only || !last ? y : 1e9);
  $('lab').textContent = y === undefined ? '' : (only ? 'y ' : 'up to ') + (y + (D.at ? D.at[1] : 0)); draw();
}
function view() {
  const box = new T.Box3(); D.regions.forEach((r, i) => { if (regs[i]) for (const b of r.blocks) if (!D.states[b[3]].startsWith('scaffolding')) box.expandByPoint(new T.Vector3(b[0], b[1], b[2])) }); box.max.addScalar(1);
  if (digOn) for (const d of D.dig) { const q = bounds(d); box.expandByPoint(new T.Vector3(q[0], q[1], q[2])); box.expandByPoint(new T.Vector3(q[3] + 1, q[4] + 1, q[5] + 1)) } if (box.isEmpty()) return; const c = box.getCenter(new T.Vector3()), rad = box.getSize(new T.Vector3()).length() / 2, free = innerHeight - $('bar').offsetHeight - 40, half = Math.atan(Math.tan(S.cam.fov * Math.PI / 360) * Math.min(free, innerWidth) / innerHeight), d = rad / Math.sin(half) * .95;
  S.o.target.copy(c); S.cam.position.copy(c).add(new T.Vector3(-.6, .45, .66).normalize().multiplyScalar(d)); S.o.update(); draw();
}
function size() { if (!S) return; const bar = $('bar').offsetHeight; S.r.setSize(innerWidth, innerHeight); S.cam.aspect = innerWidth / innerHeight; S.cam.setViewOffset(innerWidth, innerHeight, 0, bar / 2 - 20, innerWidth, innerHeight); draw() }   // centred in the part above the controls
function mats() {
  const n = {}; D.regions.forEach((r, i) => { if (regs[i]) for (const b of r.blocks) { const k = nice(D.states[b[3]]); n[k] = (n[k] || 0) + 1 } }); const on = D.regions.filter((_, i) => regs[i]).map(r => r.name);
  $('shown').textContent = (on.length ? 'For: ' + on.join(', ') + '.' : 'No region is switched on.') + (D.note ? ' ' + D.note : '');
  $('mats').replaceChildren(...Object.entries(n).sort((a, b) => b[1] - a[1]).map(([k, v]) => { const li = document.createElement('li'), a = document.createElement('span'), c = document.createElement('span'); a.textContent = k; c.textContent = v >= 64 ? `${v} (${Math.floor(v / 64)}×64${v % 64 ? ' + ' + v % 64 : ''})` : v; li.append(a, c); return li }));
}
function digs() {
  D.dig ||= []; $('dig').hidden = $('digs').hidden = !D.dig.length; if (!D.dig.length) digOn = false; $('dig').setAttribute('aria-pressed', digOn);
  $('diglist').replaceChildren(...D.dig.map(d => { const li = document.createElement('li'), n = volume(d); li.append(`${d.name}: ${n} block${n === 1 ? '' : 's'}`, ...d.boxes.map(b => { const s = document.createElement('small'); s.textContent = describe(b); return s })); return li }));
}
function chips() {
  $('regs').replaceChildren(...(D.regions.length > 1 ? D.regions.map((r, i) => { const b = document.createElement('button'); b.textContent = r.name; b.setAttribute('aria-pressed', regs[i]); b.onclick = () => { regs[i] = !regs[i]; b.setAttribute('aria-pressed', regs[i]); layers(); show(); mats() }; return b }) : []));
}
async function open(e, keep) {
  let data, tx; try { data = await get(`data/${e.slug}.json?v=${e.updated}`); tx = await new T.TextureLoader().loadAsync(`data/${e.slug}.png?v=${e.updated}`) } catch (x) { $('pick').textContent = 'Could not load this schematic: ' + x.message; return }
  if (location.hash.slice(1) !== e.slug) return; scene(); cur = e; D = data; if (!keep || regs.length !== D.regions.length) regs = D.regions.map(() => true);
  for (const m of S.meshes) { S.s.remove(m); m.geometry.dispose() } S.mat?.map.dispose(); S.mat?.dispose(); S.meshes = []; tx.magFilter = tx.minFilter = T.NearestFilter; tx.generateMipmaps = false; tx.colorSpace = T.SRGBColorSpace;
  S.mat = new T.MeshBasicMaterial({ map: tx, vertexColors: true, alphaTest: .3, side: T.DoubleSide });
  D.regions.forEach((r, i) => { const by = new Map(); for (const b of r.blocks) { if (!by.has(b[1])) by.set(b[1], []); by.get(b[1]).push(b) } for (const [y, bl] of by) { const m = mesh(bl, S.mat); m.y = y; m.reg = i; S.s.add(m); S.meshes.push(m) } });
  $('title').textContent = D.name; $('pick').textContent = keep ? 'Updated just now' : 'Tap a block for its name and position'; $('dl').href = `data/${e.slug}.litematic`; if (!keep) ys = [];
  if (!keep) digOn = !!D.dig?.length; digs(); chips(); layers(); if (!keep) $('y').value = ys.length - 1; mats(); size(); show(); if (!keep) view(); document.body.dataset.ready = e.slug + ':' + e.updated;
}
function route() {
  const e = index.find(q => q.slug === location.hash.slice(1)); $('list').hidden = !!e; $('view').hidden = !e; $('sheet').hidden = true;
  if (e) { $('title').textContent = e.name; $('pick').textContent = 'Loading…'; document.title = e.name; open(e) } else { cur = null; document.title = 'Schematics'; list() }
}
async function poll() {   // live update: a newly published version shows up by itself
  if (document.hidden) return; try { const n = await get('data/index.json'); if (JSON.stringify(n) === JSON.stringify(index)) return; index = n } catch { return }
  const e = cur && index.find(q => q.slug === cur.slug); if (e && e.updated !== cur.updated) open(e, true); else if (!cur) route();
}
const step = d => { $('y').value = +$('y').value + d; show() };
$('y').oninput = show; $('dn').onclick = () => step(-1); $('up').onclick = () => step(1); $('reset').onclick = view; $('back').onclick = () => location.hash = '';
$('only').onclick = e => { only = !only; e.target.setAttribute('aria-pressed', only); show() }; $('dig').onclick = () => { digOn = !digOn; $('dig').setAttribute('aria-pressed', digOn); layers(); show() }; $('mat').onclick = () => { $('sheet').hidden = false; $('mat').setAttribute('aria-expanded', true) }; $('close').onclick = () => { $('sheet').hidden = true; $('mat').setAttribute('aria-expanded', false) };
addEventListener('hashchange', route); addEventListener('resize', size); document.addEventListener('visibilitychange', poll);
try { index = await get('data/index.json') } catch { $('items').textContent = 'Can’t reach the server. Is Tailscale on?' } if (index.length || !$('items').textContent) route();
setInterval(poll, 4000); navigator.serviceWorker?.register('sw.js');
