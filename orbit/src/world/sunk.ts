/** Roads below the ground: the open cut that leads down between retaining walls, the mouth with its headwall, and the tube behind it with walls, vault and lamps. Worker side. */
import { BLEND, CH, WALK, halfW } from './build';
import type { Cell, Edge, HG } from './build';
import { arms, line } from './line';
import type { Line } from './line';
/** how high the vault stands over the road, by class */
export const CEIL = [5.4, 5.4, 5.4, 5.2, 4.8, 4.4, 4.1];
/** from the edge of the carriageway to the wall */
export const GUT = .55;
const REACH = 320, ways = new WeakMap<Cell, Float32Array>(), len = (e: Edge) => { let L = 0; for (let i = 1; i < e.x.length; i++) L += Math.hypot(e.x[i] - e.x[i - 1], e.z[i] - e.z[i - 1]); return L; };
/** For every arm (road * 2 + end) the metres to the nearest tunnel mouth: along the open road outside, along the tube inside. 1e9 where none is near */
export function mouths(C: Cell): Float32Array {
  const had = ways.get(C); if (had) return had; const D = new Float32Array(C.edges.length * 2).fill(1e9), Q: number[] = []; ways.set(C, D);
  const put = (a: number, d: number) => { if (d < D[a]) { D[a] = d; Q.push(a); } };
  for (const e of C.edges) if (e.f === 2) for (const q of [0, 1]) { const A = arms(C, e.id * 2 + q), out = A.filter((a) => C.edges[a >> 1].f !== 2); if (!out.length && A.length > 1) continue; put(e.id * 2 + q, 0); for (const a of out) put(a, 0); }
  while (Q.length) { let b = 0; for (let i = 1; i < Q.length; i++) if (D[Q[i]] < D[Q[b]]) b = i; const a = Q[b]; Q[b] = Q[Q.length - 1]; Q.pop(); const e = C.edges[a >> 1], d = D[a] + len(e), o = a ^ 1; if (d >= REACH || d >= D[o]) continue; D[o] = d; for (const c of arms(C, o)) if (c !== o && (C.edges[c >> 1].f === 2) === (e.f === 2)) put(c, d); }
  return D;
}
/** can this road run in an open cut? */
export const leads = (C: Cell, e: Edge) => { if (e.f === 2) return false; const D = mouths(C); return D[e.id * 2] < REACH || D[e.id * 2 + 1] < REACH; };
/** at every cross-section how far out the ground is cut away on the left and on the right (0: not at all), and how high the land stands there (NaN: another sunken road lies right beside) */
export interface Slot { l: Float32Array; r: Float32Array; tl: Float32Array; tr: Float32Array; /** where the walls stand */ wl: Float32Array; wr: Float32Array }
export const run = (l: Line) => { const n = l.x.length, S = new Float32Array(n); for (let i = 1; i < n; i++) S[i] = S[i - 1] + Math.hypot(l.x[i] - l.x[i - 1], l.z[i] - l.z[i - 1]); return S; };
export const side = (l: Line) => { const n = l.x.length, X = new Float32Array(n), Z = new Float32Array(n); for (let i = 0; i < n; i++) { const a = Math.max(0, i - 1), b = Math.min(n - 1, i + 1); let dx = l.x[b] - l.x[a], dz = l.z[b] - l.z[a]; if (!i) { dx = l.t[0]; dz = l.t[1]; } else if (i === n - 1) { dx = l.t[2]; dz = l.t[3]; } const m = Math.hypot(dx, dz) || 1; X[i] = -dz / m; Z[i] = dx / m; } return [X, Z]; };
/** pieces of road by place: exact answers anywhere, also far outside the square the roads belong to */
export class Pieces { private G = new Map<number, number[]>(); private P: number[] = []; size = 0;
  /** one straight piece: owner, half width, ends */
  add(id: number, w: number, ax: number, az: number, ay: number, bx: number, bz: number, by: number) { const o = this.P.length; this.P.push(id, w, ax, az, ay, bx - ax, bz - az, by - ay); this.size++; for (let j = Math.floor((Math.min(az, bz) - w) / 32); j <= Math.floor((Math.max(az, bz) + w) / 32); j++) for (let i = Math.floor((Math.min(ax, bx) - w) / 32); i <= Math.floor((Math.max(ax, bx) + w) / 32); i++) { const k = (j + 512) * 1024 + i + 512, l = this.G.get(k); if (l) l.push(o); else this.G.set(k, [o]); } }
  /** every piece that covers the point: owner and height there. Ends when f says so */
  at(x: number, z: number, f: (id: number, y: number) => boolean | void) { const l = this.G.get((Math.floor(z / 32) + 512) * 1024 + Math.floor(x / 32) + 512), P = this.P; if (l) for (const o of l) { const px = x - P[o + 2], pz = z - P[o + 3], dx = P[o + 5], dz = P[o + 6], t = Math.max(0, Math.min(1, (px * dx + pz * dz) / (dx * dx + dz * dz + 1e-9))), u = px - dx * t, v = pz - dz * t, w = P[o + 1]; if (u * u + v * v <= w * w && f(P[o], P[o + 4] + P[o + 7] * t)) return; } } }
/** the roads below ground around one square */
class Deep { private P = new Pieces(); /** the next pieces of the same road are not neighbours, even round a bend */ private of = -1; private mate: number[] = []; private up = 0;
  constructor(private C: Cell) {}
  road(id: number, l: Line, w: number, on: (i: number) => boolean) { for (let q = 0; q < l.x.length - 1; q++) if (on(q) || on(q + 1)) this.P.add(id, w, l.x[q], l.z[q], l.y[q], l.x[q + 1], l.z[q + 1], l.y[q + 1]); }
  /** another road below ground at about this height? 0 none, 1 in an open cut, 2 in a tunnel */
  beside(x: number, z: number, y: number, own: number, lim = 2.4) { if (this.of !== own) { this.of = own; this.mate = [0, 1].map((q) => { const A = arms(this.C, own * 2 + q); return A.length === 2 ? (A[0] >> 1 === own ? A[1] : A[0]) >> 1 : -1; }); } let r = 0, b = lim; this.P.at(x, z, (id, Y) => { if (id === own || id === this.mate[0] || id === this.mate[1] || Math.abs(Y - y) >= b) return; b = Math.abs(Y - y); this.up = Y - y; r = this.C.edges[id].f === 2 ? 2 : 1; }); return r; }
  /** how far from the edge of the carriageway the next road below ground begins, what it is and how much higher it lies */
  gap(x: number, z: number, nx: number, nz: number, w: number, y: number, own: number): [number, number, number] { for (let d = .3; d < 4.6; d += .4) { const k = this.beside(x + nx * (w + d), z + nz * (w + d), y, own, 6); if (k) return [d, k, this.up]; } return [9, 0, 0]; } }
export interface Sunk { slots: Map<number, Slot>; ras: Deep; land: (x: number, z: number) => number; D: Float32Array }
/** finds the open cuts around one square. `lots` gives the height of the streets beside a place and how much it counts there */
export function sunk(C: Cell, nigh: number[], ox: number, oz: number, g: HG, lots: { at(x: number, z: number): [number, number] }): Sunk | null {
  const D = mouths(C); let any = false; for (const id of nigh) if (C.edges[id].f === 2 || leads(C, C.edges[id])) { any = true; break; } if (!any) return null;
  const land = (x: number, z: number) => { const y = g.at(x, z), [h, a] = lots.at(x, z), t = a > .985 ? 1 : a * a * (3 - 2 * a); return a > 0 ? y + (h - y) * t : y; }, ras = new Deep(C), slots = new Map<number, Slot>(), hit = (x: number, z: number) => x > -90 && z > -90 && x < CH + 90 && z < CH + 90;
  const own: [Edge, Line, Uint8Array][] = [], way = new Map<number, { e: Edge; l: Line; S: Float32Array; on: Uint8Array; deep: (i: number) => number; w: number }>(), go: [number, number][] = [];
  for (const id of nigh) { const e = C.edges[id], l = line(e, ox, oz, g, C), n = l.x.length, w = halfW(e.c, e.one, e.link); if (e.f === 2) { if (l.x.some((x, i) => hit(x, l.z[i]))) ras.road(id, l, w, () => true); continue; } if (!leads(C, e)) continue;
    // against the land as it was: a street beside that is banked up a little makes no cut
    const [nx, nz] = side(l), deep = (i: number) => { const o = w + GUT + 1.2; return Math.max(g.at(l.x[i] + nx[i] * o, l.z[i] + nz[i] * o), g.at(l.x[i] - nx[i] * o, l.z[i] - nz[i] * o)) - l.y[i]; }; way.set(id, { e, l, S: run(l), on: new Uint8Array(n), deep, w }); for (const q of [0, 1]) if (D[id * 2 + q] === 0) go.push([id * 2 + q, 0]); }
  // from the mouths outwards, for as long as the road lies below the land
  const seen = new Set<number>(); while (go.length) { const [a, d0] = go.shift()!, W = way.get(a >> 1); if (!W || seen.has(a)) continue; seen.add(a); const n = W.S.length, L = W.S[n - 1], q = a & 1, lim = W.e.f ? 14 : REACH; let end = true; for (let j = 0; j < n; j++) { const i = q ? n - 1 - j : j, d = d0 + (q ? L - W.S[i] : W.S[i]); if (d > lim || (d > 5 && W.deep(i) < .35)) { end = false; break; } W.on[i] = 1; } if (end) for (const b of arms(C, a ^ 1)) if (b !== (a ^ 1) && C.edges[b >> 1].f !== 2) go.push([b, d0 + L]); }
  for (const [id, W] of way) { if (!W.on.includes(1) || !W.l.x.some((x, i) => hit(x, W.l.z[i]))) continue; own.push([W.e, W.l, W.on]); ras.road(id, W.l, W.w, (i) => W.on[i] === 1); }
  for (const [e, l, on] of own) { const n = l.x.length, w = halfW(e.c, e.one, e.link), [nx, nz] = side(l), s: Slot = { l: new Float32Array(n), r: new Float32Array(n), tl: new Float32Array(n).fill(NaN), tr: new Float32Array(n).fill(NaN), wl: new Float32Array(n), wr: new Float32Array(n) }; slots.set(e.id, s);
    for (let i = 0; i < n; i++) if (on[i]) for (const sg of [-1, 1]) { const y = l.y[i] + l.k[i] * sg * w, [gap, k, up] = ras.gap(l.x[i], l.z[i], nx[i] * sg, nz[i] * sg, w, y, e.id), wx = w + Math.max(.1, Math.min(GUT, (gap - .32) / 2));
      const c = k === 1 ? Math.max(wx + .2, w + gap / 2 + .25) : wx + .2, /* two open roads side by side: the lower one gets the wall that carries the higher one */ T = k === 1 ? (up > .3 ? y + up + .15 : NaN) : land(l.x[i] + nx[i] * sg * (w + GUT + 1.2), l.z[i] + nz[i] * sg * (w + GUT + 1.2)); if (sg < 0) { s.l[i] = c; s.tl[i] = T; s.wl[i] = wx; } else { s.r[i] = c; s.tr[i] = T; s.wr[i] = wx; } } }
  return { slots, ras, land, D };
}
type Put = (x: number, y: number, z: number, t: number, hw: number, d0: number, d1: number, kind: number, code: number, layer: number, sd: number) => number;
/** a wall that holds the land back, seen from the road: gutter, face, coping with its parapet, and the back of it above the ground. Kind 204: height over the road, height of the wall, along, 205: across, 0, along */
export function walls(l: Line, s: Slot, w: number, code: number, sd: number, put: Put, I: number[], wl: number[]) {
  const n = l.x.length, S = run(l), [nx, nz] = side(l); for (const sg of [-1, 1]) { const c = sg < 0 ? s.l : s.r, T = sg < 0 ? s.tl : s.tr, WX = sg < 0 ? s.wl : s.wr; let p = -1, pw = -1, ps = -1, q0: number[] | null = null;
    for (let i = 0; i < n; i++) { if (!c[i]) { p = pw = ps = -1; q0 = null; continue; } const at = (o: number) => [l.x[i] + nx[i] * sg * o, l.z[i] + nz[i] * sg * o], y = l.y[i] + l.k[i] * sg * w + .02, open = Number.isNaN(T[i]), wx = open ? c[i] + .1 : WX[i], a = at(w), b = at(wx), st = S[i] % 2000;
      const v = put(a[0], y - .03, a[1], 0, 0, st, 0, 205, code, 1, sd); put(a[0], y + .15, a[1], .15, 0, st, 0, 205, code, 1, sd); put(b[0], y + .15, b[1], wx - w, 0, st, 0, 205, code, 1, sd); if (p >= 0) for (let q = 0; q < 2; q++) I.push(p + q, v + q, v + q + 1, p + q, v + q + 1, p + q + 1); p = v;
      /* towards the neighbour, who may lie a little lower: a step down */ if (open) { q0 = null; const u = put(b[0], y + .15, b[1], 2.6, 9, st, 0, 204, code, 1, sd); put(b[0], y - 2.5, b[1], 0, 9, st, 0, 204, code, 1, sd); if (ps >= 0) I.push(ps, u, u + 1, ps, u + 1, ps + 1); ps = u; pw = -1; continue; } ps = -1; const dep = T[i] - y, ph = dep > .5 ? .25 + .8 * Math.min(1, (dep - .5) / .7) : .12, top = Math.max(T[i], y + .2) + ph, H = top - y, o = at(wx + .32), u = put(b[0], y + .1, b[1], .1, H, st, ph, 204, code, 1, sd); put(b[0], top, b[1], H, H, st, ph, 204, code, 1, sd); put(b[0], top, b[1], H + .02, H, st, ph, 204, code, 1, sd); put(o[0], top, o[1], H + .34, H, st, ph, 204, code, 1, sd); put(o[0], top, o[1], H, H, st, ph, 204, code, 1, sd); put(o[0], Math.min(top - ph, T[i]) - .8, o[1], H - ph - .8, H, st, ph, 204, code, 1, sd);
      if (pw >= 0) for (const q of [0, 2, 4]) I.push(pw + q, u + q, u + q + 1, pw + q, u + q + 1, pw + q + 1); const m = at(wx + .16); if (q0 && (dep > .3 || q0[3] > .3)) wl.push(q0[0], q0[1], m[0], m[1], Math.min(q0[2], y) - .5, Math.max(q0[4], top)); q0 = [m[0], m[1], y, dep, top]; pw = u; } }
}
/** The tube. Returns the vault's height and its half width on the left and right at both ends. Kinds 208 wall (height, which side, along, way to the mouth), 206 vault (across in tenths of its half width, slope of its normal, along, way to the mouth), 205 kerb */
export function tube(C: Cell, e: Edge, l: Line, K: Sunk, over: (x: number, z: number, y: number) => number, code: number, sd: number, put: Put, I: number[], wl: number[]): number[] {
  const w = halfW(e.c, e.one, e.link), W = w + .75, n = l.x.length, S = run(l), L = S[n - 1], [nx, nz] = side(l), D0 = K.D[e.id * 2], D1 = K.D[e.id * 2 + 1], H = new Float32Array(n).fill(CEIL[e.c]); void C;
  for (let i = 0; i < n; i++) { const m = i < n - 1 ? Math.max(1, Math.ceil((S[i + 1] - S[i]) / 4)) : 1; for (let q = 0; q < m; q++) { const f = q / m, j = Math.min(n - 1, i + 1), x = l.x[i] + (l.x[j] - l.x[i]) * f, z = l.z[i] + (l.z[j] - l.z[i]) * f, y = l.y[i] + (l.y[j] - l.y[i]) * f; let r = 1e9; for (const o of [-W * .8, 0, W * .8]) { const X = x + nx[i] * o, Z = z + nz[i] * o; r = Math.min(r, K.land(X, Z) - y, over(X, Z, y + 2.2) - y); } r = Math.max(2.5, r - .4); if (f < 1) H[i] = Math.min(H[i], r); if (f > 0) H[j] = Math.min(H[j], r); } }
  const TH = [0, .32, .62, .9, 1.18], pw = 2 / 3; let p = -1, open0 = [false, false], q0: number[] | null = null; const ends: number[] = [];
  for (let i = 0; i < n; i++) { const Wd = [-1, 1].map((sg) => { const [gap, k] = K.ras.gap(l.x[i], l.z[i], nx[i] * sg, nz[i] * sg, w, l.y[i], e.id); return k ? w + Math.max(.1, Math.min(.75, (gap - .32) / 2)) : W; }), h = H[i], y1 = h * .5, dm = Math.min(120, D0 + S[i], D1 + L - S[i]), st = S[i] % 2000, y = l.y[i], base = v0(i); let first = -1;
    function v0(i: number) { return (t: number, yy: number, u: number, v: number, kind: number) => { const a = put(l.x[i] + nx[i] * t, l.y[i] + l.k[i] * Math.max(-w, Math.min(w, t)) + yy, l.z[i] + nz[i] * t, u, v, S[i] % 2000, dm, kind, code, 0, sd); if (first < 0) first = a; return a; }; }
    const open = [-1, 1].map((sg) => K.ras.beside(l.x[i] + nx[i] * sg * (W + .4), l.z[i] + nz[i] * sg * (W + .4), y, e.id) === 2); if (i === 0 || i === n - 1) ends.push(h, Wd[0], Wd[1]);
    // left side from the kerb to the crown, right side the same mirrored: 3 + 2 + 5 points each, and the crown
    for (const sg of [-1, 1]) { const W = Wd[sg < 0 ? 0 : 1]; base(sg * w, -.03, 0, 0, 205); base(sg * w, .18, .18, 0, 205); base(sg * W, .18, .93, 0, 205); base(sg * W, .16, .16, -sg, 208); base(sg * W, y1, y1, -sg, 208); for (const t of TH) { const cx = Math.cos(t) ** pw, cy = Math.sin(t) ** pw, X = W * cx, Y = y1 + (h - y1) * cy, gx = Math.cos(t) ** (2 - pw) / W, gy = Math.sin(t) ** (2 - pw) / (h - y1), m = Math.hypot(gx, gy) || 1; base(sg * X, Y, sg * cx * 10, -sg * gx / m, 206); } base(0, h, 0, 0, 206); }
    if (p >= 0) for (const s of [0, 1]) { const o = s * 11, shut = !(open[s] && open0[s]); for (const q of shut ? [0, 1, 3, 5, 6, 7, 8, 9] : [8, 9]) I.push(p + o + q, first + o + q, first + o + q + 1, p + o + q, first + o + q + 1, p + o + q + 1); }
    const at = [-1, 1].map((sg, s) => [l.x[i] + nx[i] * sg * (Wd[s] + .12), l.z[i] + nz[i] * sg * (Wd[s] + .12)]); if (q0) for (const s of [0, 1]) if (!(open[s] && open0[s])) wl.push(q0[s * 2], q0[s * 2 + 1], at[s][0], at[s][1], Math.min(y, q0[4]) - 1, Math.max(y, q0[4]) + 4.5); q0 = [at[0][0], at[0][1], at[1][0], at[1][1], y]; open0 = open; p = first; }
  return ends;
}
/** the headwall around a mouth. Kind 207: distance from the opening, height over the road, across, distance from the top. out: place, height, direction into the hill, half width of the opening, its height, top of the wall */
export function mouth(l: Line, q: number, w: number, h: number, /** half width of the opening to the left and right, looking in */ Wl: number, Wr: number, half: [number, number], land: (x: number, z: number) => number, code: number, sd: number, put: Put, I: number[], out: number[]) {
  const n = l.x.length, i = q ? n - 1 : 0, dx = q ? -l.t[2] : l.t[0], dz = q ? -l.t[3] : l.t[1], rx = -dz, rz = dx, x = l.x[i], z = l.z[i], y = l.y[i], W = Math.max(Wl, Wr), k = l.k[i] * (q ? -1 : 1), y1 = h * .5; let T = y + h + .8; for (const o of [-W, 0, W]) T = Math.max(T, Math.min(land(x + dx * 2 + rx * o, z + dz * 2 + rz * o) + 1, y + h + 5)); const yt = T - y;
  const P: [number, number][] = [[-Wl, -.4]], Q = [0, .32, .62, .9, 1.18].map((t) => [Math.cos(t) ** (2 / 3), y1 + (h - y1) * Math.sin(t) ** (2 / 3)]); for (const [c, s] of Q) P.push([-Wl * c, s]); P.push([0, h]); for (let j = Q.length - 1; j >= 0; j--) P.push([Wr * Q[j][0], Q[j][1]]); P.push([Wr, -.4]);
  const v = (t: number, yy: number, d: number, e: number) => put(x + rx * t + dx * d, y + yy + k * Math.max(-w, Math.min(w, t)), z + rz * t + dz * d, e, yy, t, yt - yy, 207, code, 0, sd); const quad = (a: number, b: number, c: number, d: number) => I.push(a, b, c, a, c, d);
  const [A, B] = [-Math.max(half[0], Wl + .3), Math.max(half[1], Wr + .3)]; // the two panels beside the opening, then a strip over each piece of the vault
  quad(v(A, -.4, 0, -Wl - A), v(-Wl, -.4, 0, 0), v(-Wl, yt, 0, 0), v(A, yt, 0, -Wl - A)); quad(v(Wr, -.4, 0, 0), v(B, -.4, 0, B - Wr), v(B, yt, 0, B - Wr), v(Wr, yt, 0, 0));
  for (let j = 1; j < P.length - 2; j++) { const a = P[j], b = P[j + 1]; quad(v(a[0], a[1], 0, 0), v(b[0], b[1], 0, 0), v(b[0], yt, 0, yt - b[1]), v(a[0], yt, 0, yt - a[1])); }
  quad(v(A, yt, 0, 9), v(B, yt, 0, 9), v(B, yt, 1.3, 9), v(A, yt, 1.3, 9)); quad(v(A, yt, 1.3, 9), v(B, yt, 1.3, 9), v(B, yt - 2.2, 1.3, 9), v(A, yt - 2.2, 1.3, 9)); for (const s of [A, B]) quad(v(s, -.4, 0, 9), v(s, yt, 0, 9), v(s, yt, 1.3, 9), v(s, -.4, 1.3, 9));
  /* a sill under the joint between the open road and the tube, so that no light comes through it */ const j1 = q ? i - 1 : i + 1, gr = (l.y[j1] - y) / (Math.hypot(l.x[j1] - x, l.z[j1] - z) || 1); quad(v(-Wl - .1, -.05 - gr * .6, -.6, 0), v(Wr + .1, -.05 - gr * .6, -.6, 0), v(Wr + .1, -.05 + gr * .6, .6, 0), v(-Wl - .1, -.05 + gr * .6, .6, 0)); for (const s of [-Wl - .1, Wr + .1]) quad(v(s, -.4, -.4, 0), v(s, .5, -.4, 0), v(s, .5, .4, 0), v(s, -.4, .4, 0));
  out.push(x, y, z, dx, dz, W, h, T);
}
void BLEND; void WALK;
