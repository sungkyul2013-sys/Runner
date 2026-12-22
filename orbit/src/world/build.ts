/** Worker side of the city: decodes a cell and turns 1024 m chunks of it into GPU-ready arrays. */
import { inflateSync } from 'fflate';
import { b64 } from './codec';
export const CELL = 8192, CH = 1024, HALF = 131072;
/** total lanes two-way, lanes one-way, lane width, shoulder */
export const SPEC: [number, number, number, number][] = [[4, 2, 3.5, 1.6], [4, 2, 3.4, .9], [4, 2, 3.3, .7], [2, 2, 3.25, .6], [2, 1, 3.1, .5], [2, 1, 2.7, .3], [1, 1, 4.4, .3]];
export const halfW = (c: number, one: boolean) => { const s = SPEC[c]; return (one ? s[1] : s[0]) * s[2] / 2 + s[3]; };
export const WALK = [0, 0, 2.6, 2.4, 1.9, 0, 0];
export interface Edge { c: number; link: boolean; one: boolean; f: number; lev: number; pc: number; r0: number; r1: number; f0: number; f1: number; x: Float32Array; z: Float32Array; y: Float32Array | null; ch: number; id: number }
export interface Cell { ci: number; cj: number; edges: Edge[]; byCh: number[][]; disc: Map<number, number>; box: { n: Uint16Array; d: Uint8Array; N: number; off: number[] }; poly: { off: number[]; cnt: Uint8Array; h: Uint8Array; st: Uint8Array; p: Int16Array; po: Uint32Array } }
const un = (a: Uint8Array, o: number, n: number) => { const r = new Int32Array(n); for (let i = 0; i < n; i++) { const z = (a[o + i] << 8) | a[o + n + i]; r[i] = (z >>> 1) ^ -(z & 1); } return r; };
export function decodeRoads(s: string, ci: number, cj: number): { edges: Edge[]; byCh: number[][]; disc: Map<number, number> } {
  const byCh: number[][] = Array.from({ length: 64 }, () => []); const edges: Edge[] = [], disc = new Map<number, number>(); if (!s) return { edges, byCh, disc };
  const a = b64(s), v = new DataView(a.buffer, a.byteOffset), ne = v.getUint32(0, true), nv = v.getUint32(4, true), ny = v.getUint32(8, true), q = inflateSync(a.subarray(16)); let o = 0; const at = q.subarray(0, ne * 6); o = ne * 6; const cnt = new Uint16Array(ne); for (let i = 0; i < ne; i++) cnt[i] = (q[o + i] << 8) | q[o + ne + i]; o += ne * 2;
  const dx = un(q, o, nv); o += nv * 2; const dz = un(q, o, nv); o += nv * 2; const dy = un(q, o, ny); let p = 0, k = 0;
  for (let i = 0; i < ne; i++) {
    const n = cnt[i], A = at[i], B = at[ne + i], x = new Float32Array(n), z = new Float32Array(n), hy = A & 128, y = hy ? new Float32Array(n) : null; let X = 0, Z = 0, Y = 0;
    for (let j = 0; j < n; j++, p++) { X += dx[p]; Z += dz[p]; x[j] = X / 4 + 4096; z[j] = Z / 4 + 4096; if (y) { Y += dy[k++]; y[j] = Y / 16; } }
    const m = n >> 1, cx = Math.min(7, Math.max(0, Math.floor((x[m] + x[m - 1]) / 2 / CH))), cz = Math.min(7, Math.max(0, Math.floor((z[m] + z[m - 1]) / 2 / CH))), ch = cz * 8 + cx;
    const e: Edge = { c: A & 7, link: !!(A & 8), one: !!(A & 16), f: (A >> 5) & 3, lev: (B & 15) - 8, pc: (B >> 4) & 3, r0: at[2 * ne + i] / 4, r1: at[3 * ne + i] / 4, f0: at[4 * ne + i], f1: at[5 * ne + i], x, z, y, ch, id: i }; edges.push(e); byCh[ch].push(i);
    for (const w of [0, 1]) if ((w ? e.f1 : e.f0) & 32) { const t = w ? n - 1 : 0, key = Math.round(x[t] * 4) * 65536 + Math.round(z[t] * 4) + (e.f ? .5 : 0), hw = halfW(e.c, e.one), cur = disc.get(key); if (cur === undefined || halfW(edges[cur >> 1].c, edges[cur >> 1].one) < hw) disc.set(key, i * 2 + w); }
  }
  void ci; void cj; return { edges, byCh, disc };
}
export function decodeCell(rs: string, bs: string, ci: number, cj: number): Cell {
  const R = decodeRoads(rs, ci, cj); const boff = [0], poff = [0]; let box: Cell['box'] = { n: new Uint16Array(128), d: new Uint8Array(0), N: 0, off: new Array(65).fill(0) }, poly: Cell['poly'] = { off: new Array(65).fill(0), cnt: new Uint8Array(0), h: new Uint8Array(0), st: new Uint8Array(0), p: new Int16Array(0), po: new Uint32Array(1) };
  if (bs) {
    const a = b64(bs), v = new DataView(a.buffer, a.byteOffset), nb = v.getUint32(0, true), np = v.getUint32(4, true), nv = v.getUint32(8, true), q = inflateSync(a.subarray(16)), n = new Uint16Array(q.slice(0, 256).buffer); let o = 256; const d = q.subarray(o, o + nb * 8); o += nb * 8; const cnt = q.subarray(o, o + np); o += np; const h = q.subarray(o, o + np); o += np; const st = q.subarray(o, o + np); o += np; const dx = un(q, o, nv); o += nv * 2; const dz = un(q, o, nv);
    for (let c = 0; c < 64; c++) { boff.push(boff[c] + n[c * 2]); poff.push(poff[c] + n[c * 2 + 1]); } const p = new Int16Array(nv * 2), po = new Uint32Array(np + 1); let k = 0; for (let i = 0; i < np; i++) { let X = 0, Z = 0; for (let j = 0; j < cnt[i]; j++, k++) { X += dx[k]; Z += dz[k]; p[k * 2] = X; p[k * 2 + 1] = Z; } po[i + 1] = k; }
    box = { n, d, N: nb, off: boff }; poly = { off: poff, cnt, h, st, p, po };
  }
  return { ci, cj, edges: R.edges, byCh: R.byCh, disc: R.disc, box, poly };
}
export const hsh = (a: number, b: number) => { let h = (a * 374761393 + b * 668265263) | 0; h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };
/** heights every 32 m, grid starts 512 m outside the chunk, 67x67 */
export class HG { constructor(public a: Float32Array, public n = 67) {}
  at(x: number, z: number) { const u = Math.min(this.n - 3, Math.max(1, (x + 512) / 32)), v = Math.min(this.n - 3, Math.max(1, (z + 512) / 32)), i = Math.floor(u), j = Math.floor(v), f = u - i, t = v - j, n = this.n, h = this.a; let r = 0; const a0 = f * (-.5 + f * (1 - .5 * f)), a1 = 1 + f * f * (-2.5 + 1.5 * f), a2 = f * (.5 + f * (2 - 1.5 * f)), a3 = f * f * (-.5 + .5 * f), b = [t * (-.5 + t * (1 - .5 * t)), 1 + t * t * (-2.5 + 1.5 * t), t * (.5 + t * (2 - 1.5 * t)), t * t * (-.5 + .5 * t)];
    for (let q = 0; q < 4; q++) { const o = (j - 1 + q) * n + i; r += b[q] * (a0 * h[o - 1] + a1 * h[o] + a2 * h[o + 1] + a3 * h[o + 2]); } return r; } }
export function ear(p: ArrayLike<number>, o: number, n: number, out: number[], base: number) { // simple polygon, positive x->z orientation
  const v = Array.from({ length: n }, (_, i) => i); let g = 0; const X = (i: number) => p[(o + v[(i + v.length) % v.length]) * 2], Z = (i: number) => p[(o + v[(i + v.length) % v.length]) * 2 + 1];
  while (v.length > 3 && g++ < 900) { let ok = false; for (let i = 0; i < v.length; i++) { const ax = X(i - 1), az = Z(i - 1), bx = X(i), bz = Z(i), cx = X(i + 1), cz = Z(i + 1), cr = (bx - ax) * (cz - az) - (cx - ax) * (bz - az); if (cr <= 0) { if (cr === 0) { v.splice(i, 1); ok = true; break; } continue; } let hit = false;
      for (let k = 0; k < v.length; k++) { if (k === i || k === (i + 1) % v.length || k === (i - 1 + v.length) % v.length) continue; const px = X(k), pz = Z(k); if ((bx - ax) * (pz - az) - (px - ax) * (bz - az) >= 0 && (cx - bx) * (pz - bz) - (px - bx) * (cz - bz) >= 0 && (ax - cx) * (pz - cz) - (px - cx) * (az - cz) >= 0) { hit = true; break; } } if (hit) continue;
      out.push(base + v[(i - 1 + v.length) % v.length], base + v[(i + 1) % v.length], base + v[i]); v.splice(i, 1); ok = true; break; } if (!ok) break; }
  if (v.length === 3) out.push(base + v[0], base + v[2], base + v[1]);
}
export interface ChunkOut { box: Uint16Array; nBox: number; pP: Uint16Array; pI: Uint32Array; ob: Float32Array; po: Float32Array; pn: Uint16Array; rP: Float32Array; rA: Int16Array; rB: Uint8Array; rI: Uint32Array; rMain: number; eM: Float32Array; eP: Float32Array; pr: Float32Array; lo: number; hi: number }
const C16 = (v: number) => v < 0 ? 0 : v > 65535 ? 65535 : v;
const H8 = (v: number) => 2.2 * Math.exp(v * .0212);
/** street heights spread over the lots beside them (12 m), so doors, kerbs and yards meet. Same rule as the terrain carver. */
export const BLEND = 12;
export class Lots { A = new Float32Array(134 * 134); B = new Float32Array(134 * 134); W = new Float32Array(134 * 134);
  constructor(C: Cell, k: number, g: HG) {
    const cx = k & 7, cz = k >> 3, ox = cx * CH, oz = cz * CH, N = 134; for (let b = -1; b <= 1; b++) for (let a = -1; a <= 1; a++) { if (cx + a < 0 || cx + a > 7 || cz + b < 0 || cz + b > 7) continue; for (const id of C.byCh[(cz + b) * 8 + cx + a]) {
      const e = C.edges[id]; if (e.f) continue; let far = true; for (let i = 0; i < e.x.length && far; i++) { const x = e.x[i] - ox, z = e.z[i] - oz; if (x > -60 && x < CH + 60 && z > -60 && z < CH + 60) far = false; } if (far) continue; const l = line(e, ox, oz, g), w = halfW(e.c, e.one) + (e.link ? 0 : WALK[e.c]) + .5, R = w + BLEND;
      for (let q = 0; q < l.x.length - 1; q++) { const ax = l.x[q], az = l.z[q], dx = l.x[q + 1] - ax, dz = l.z[q + 1] - az, l2 = dx * dx + dz * dz + 1e-9, i0 = Math.max(0, Math.ceil((Math.min(ax, ax + dx) - R + 20) / 8)), i1 = Math.min(N - 1, Math.floor((Math.max(ax, ax + dx) + R + 20) / 8)), j0 = Math.max(0, Math.ceil((Math.min(az, az + dz) - R + 20) / 8)), j1 = Math.min(N - 1, Math.floor((Math.max(az, az + dz) + R + 20) / 8));
        for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) { const px = i * 8 - 20 - ax, pz = j * 8 - 20 - az, t = Math.max(0, Math.min(1, (px * dx + pz * dz) / l2)), d = Math.hypot(px - dx * t, pz - dz * t); if (d > R) continue; const a = d < w ? 1 : 1 - (d - w) / BLEND, a2 = (d < w ? 1e4 : a * a * a * a) * (7 - e.c), n = j * N + i; if (a > this.A[n]) this.A[n] = a; this.B[n] += (l.y[q] + (l.y[q + 1] - l.y[q]) * t) * a2; this.W[n] += a2; } } } }
  }
  /** street height and how much it counts at a point */
  at(x: number, z: number): [number, number] { const u = Math.max(0, Math.min(132.99, (x + 20) / 8)), v = Math.max(0, Math.min(132.99, (z + 20) / 8)), i = Math.floor(u), j = Math.floor(v), f = u - i, t = v - j; let a = 0, b = 0, w = 0; for (const [q, r, m] of [[0, 0, (1 - f) * (1 - t)], [1, 0, f * (1 - t)], [0, 1, (1 - f) * t], [1, 1, f * t]]) { const n = (j + r) * 134 + i + q; a += this.A[n] * m; b += this.B[n] * m; w += this.W[n] * m; } return [w > 1e-6 ? b / w : 0, a]; } }
/** which ground road covers each square metre (edge id + 1), and a second one where two overlap */
export class Mask { m = new Uint16Array(1056 * 1056); two = new Uint8Array(1056 * 1056);
  constructor(C: Cell, k: number) { const cx = k & 7, cz = k >> 3, ox = cx * CH - 16, oz = cz * CH - 16, N = 1056; for (let b = -1; b <= 1; b++) for (let a = -1; a <= 1; a++) { if (cx + a < 0 || cx + a > 7 || cz + b < 0 || cz + b > 7) continue; for (const id of C.byCh[(cz + b) * 8 + cx + a]) { const e = C.edges[id]; if (e.f) continue; const w = halfW(e.c, e.one);
    for (let q = 0; q < e.x.length - 1; q++) { const ax = e.x[q] - ox, az = e.z[q] - oz, dx = e.x[q + 1] - ox - ax, dz = e.z[q + 1] - oz - az, l2 = dx * dx + dz * dz + 1e-9, i0 = Math.max(0, Math.floor(Math.min(ax, ax + dx) - w)), i1 = Math.min(N - 1, Math.ceil(Math.max(ax, ax + dx) + w)), j0 = Math.max(0, Math.floor(Math.min(az, az + dz) - w)), j1 = Math.min(N - 1, Math.ceil(Math.max(az, az + dz) + w)); if (i0 > i1 || j0 > j1) continue; const L = Math.sqrt(l2), ux = dx / L, uz = dz / L;
      for (let j = j0; j <= j1; j++) { const pz = j + .5 - az; let x0 = i0, x1 = i1; if (Math.abs(uz) > .02) { const p = (pz * ux - w) / uz, r = (pz * ux + w) / uz; x0 = Math.max(i0, Math.floor(ax + Math.min(p, r) - .5)); x1 = Math.min(i1, Math.ceil(ax + Math.max(p, r) - .5)); } for (let i = x0; i <= x1; i++) { const px = i + .5 - ax, t = Math.max(0, Math.min(1, (px * dx + pz * dz) / l2)), u = px - dx * t, v = pz - dz * t; if (u * u + v * v > w * w) continue; const n = j * N + i, c = this.m[n]; if (!c) this.m[n] = id + 1; else if (c !== id + 1) this.two[n] = 1; } } } } } }
  /** covered by a road other than `own` */
  on(x: number, z: number, own = -1): boolean { const i = Math.floor(x + 16), j = Math.floor(z + 16); if (i < 0 || j < 0 || i >= 1056 || j >= 1056) return false; const n = j * 1056 + i, c = this.m[n]; return c > 0 && (c !== own + 1 || this.two[n] > 0); } }
/** buildings of one chunk. Coordinates are metres from the chunk corner */
export function buildings(C: Cell, k: number, g: HG, kr: boolean) {
  const lots = new Lots(C, k, g);
  const B = C.box, a = B.off[k], b = B.off[k + 1], n = b - a, N = B.N, box = new Uint16Array(n * 8), ob = new Float32Array(n * 7); let lo = 1e9, hi = -1e9;
  for (let i = 0; i < n; i++) {
    const j = a + i, d = B.d, xh = d[2 * N + j], x = (d[j] | ((xh & 15) << 8)) / 4 + .125, z = (d[N + j] | ((xh >> 4) << 8)) / 4 + .125, hx = d[3 * N + j] / 4, hz = d[4 * N + j] / 4, an = d[5 * N + j] / 256 * Math.PI, h = H8(d[6 * N + j]), st = d[7 * N + j], c = Math.cos(an), s = Math.sin(an);
    let y = g.at(x, z); if (hx > 7) for (let q = 0; q < 4; q++) { const u = q & 1 ? hx : -hx, w = q & 2 ? hz : -hz; y = Math.min(y, g.at(x + u * c - w * s, z + u * s + w * c)); } y -= .15; { let ba = 0, by = 0; for (const [u, w] of [[0, 0], [hx, 0], [-hx, 0], [0, hz], [0, -hz]]) { const [ry, a] = lots.at(x + u * c - w * s, z + u * s + w * c); if (a > ba) { ba = a; by = ry; } } if (ba > 0) { const t = Math.min(1, ba * 1.6), q = t * t * (3 - 2 * t); y += (by + .03 - y) * q; } } const seed = Math.floor(hsh(j, C.ci * 97 + C.cj) * 4096), o = i * 8;
    box[o] = x * 64; box[o + 1] = z * 64; box[o + 2] = Math.max(0, (y + 64) * 8); box[o + 3] = h * 16; box[o + 4] = hx * 64; box[o + 5] = hz * 64; box[o + 6] = an / Math.PI * 65535; box[o + 7] = st | (seed << 4); ob.set([x, z, y, h, hx, hz, an], i * 7); lo = Math.min(lo, y); hi = Math.max(hi, y + h);
  }
  const P = C.poly, pa = P.off[k], pb = P.off[k + 1]; let nv = 0; for (let i = pa; i < pb; i++) nv += P.cnt[i] * 5; const pP = new Uint16Array(nv * 8), pI: number[] = []; let v = 0; const po: number[] = [], pn: number[] = [];
  for (let i = pa; i < pb; i++) {
    const o = P.po[i], m = P.cnt[i], h = H8(P.h[i]), st = P.st[i], seed = Math.floor(hsh(i, C.cj * 89 + C.ci) * 4096); let y = 1e9; for (let q = 0; q < m; q++) y = Math.min(y, g.at(P.p[(o + q) * 2] / 4, P.p[(o + q) * 2 + 1] / 4)); y -= .15; { let ba = 0, by = 0; for (let q = 0; q < m; q++) { const [ry, a] = lots.at(P.p[(o + q) * 2] / 4, P.p[(o + q) * 2 + 1] / 4); if (a > ba) { ba = a; by = ry; } } if (ba > 0) { const t = Math.min(1, ba * 1.6), v2 = t * t * (3 - 2 * t); y += (by + .03 - y) * v2; } } lo = Math.min(lo, y); hi = Math.max(hi, y + h); pn.push(m); po.push(y, h, st);
    const Y0 = Math.max(0, (y + 64) * 8), Y1 = Y0 + h * 8, code = st | (seed << 4); const cap = v; for (let q = 0; q < m; q++) { const x = P.p[(o + q) * 2] / 4, z = P.p[(o + q) * 2 + 1] / 4; po.push(x, z); pP.set([C16((x + 128) * 48), C16((z + 128) * 48), Y1, h * 16, C16(x * 16 + 8192), C16(z * 16 + 8192), 65535, code], v * 8); v++; } ear(P.p, o, m, pI, cap);
    for (let q = 0; q < m; q++) { const r = (q + 1) % m, x0 = P.p[(o + q) * 2] / 4, z0 = P.p[(o + q) * 2 + 1] / 4, x1 = P.p[(o + r) * 2] / 4, z1 = P.p[(o + r) * 2 + 1] / 4, L = Math.hypot(x1 - x0, z1 - z0), an = Math.atan2(-(x1 - x0), z1 - z0), A = ((an / (2 * Math.PI) + 1) % 1) * 65000; const w = v;
      for (const [x, z, Y, U] of [[x1, z1, Y0, 0], [x0, z0, Y0, L], [x0, z0, Y1, L], [x1, z1, Y1, 0]]) { pP.set([C16((x + 128) * 48), C16((z + 128) * 48), Y, h * 16 + (Y === Y0 ? 32768 : 0), C16(U * 32), C16(L * 32), A, code], v * 8); v++; } pI.push(w, w + 1, w + 2, w, w + 2, w + 3); }
  }
  void kr; return { box, nBox: n, pP: pP.slice(0, v * 8), pI: new Uint32Array(pI), ob, po: new Float32Array(po), pn: new Uint16Array(pn), lo, hi };
}
/** smooth centre line with heights, at most ~8 m steps in bends */
export function line(e: Edge, ox: number, oz: number, g: HG): { x: number[]; z: number[]; y: number[] } {
  const n = e.x.length, X: number[] = [], Z: number[] = [], Y: number[] = []; const px = (i: number) => e.x[i] - ox, pz = (i: number) => e.z[i] - oz; const main = e.c <= 4;
  for (let i = 0; i < n - 1; i++) {
    const x1 = px(i), z1 = pz(i), x2 = px(i + 1), z2 = pz(i + 1), L = Math.hypot(x2 - x1, z2 - z1), x0 = i ? px(i - 1) : 2 * x1 - x2, z0 = i ? pz(i - 1) : 2 * z1 - z2, x3 = i < n - 2 ? px(i + 2) : 2 * x2 - x1, z3 = i < n - 2 ? pz(i + 2) : 2 * z2 - z1; const l0 = Math.hypot(x1 - x0, z1 - z0) || 1, l3 = Math.hypot(x3 - x2, z3 - z2) || 1;
    const c0 = ((x1 - x0) * (x2 - x1) + (z1 - z0) * (z2 - z1)) / (l0 * L || 1), c1 = ((x2 - x1) * (x3 - x2) + (z2 - z1) * (z3 - z2)) / (L * l3 || 1), bend = Math.min(c0, c1) < .9992 && Math.min(c0, c1) > .3; const st = Math.max(1, Math.ceil(L / (bend ? (main ? 7 : 6) : (e.y ? 24 : 12)))); const k = Math.min(1, 60 / L);
    // hermite with chord-scaled tangents keeps long straights straight
    const t1x = ((x2 - x1) / L * l0 + (x1 - x0) / l0 * L) / (l0 + L) * L, t1z = ((z2 - z1) / L * l0 + (z1 - z0) / l0 * L) / (l0 + L) * L, t2x = ((x3 - x2) / l3 * L + (x2 - x1) / L * l3) / (l3 + L) * L, t2z = ((z3 - z2) / l3 * L + (z2 - z1) / L * l3) / (l3 + L) * L;
    for (let q = 0; q < st; q++) { const t = q / st, a = t * t * (3 - 2 * t), b = t * (1 - t) * (1 - t), c = t * t * (t - 1); const u = bend ? 1 : 0, lx = x1 + (x2 - x1) * t, lz = z1 + (z2 - z1) * t, hx = x1 + (x2 - x1) * a + t1x * b + t2x * c, hz = z1 + (z2 - z1) * a + t1z * b + t2z * c; X.push(lx + (hx - lx) * u * (k > .2 ? 1 : 0)); Z.push(lz + (hz - lz) * u * (k > .2 ? 1 : 0)); Y.push(e.y ? e.y[i] + (e.y[i + 1] - e.y[i]) * t : 0); }
  }
  X.push(px(n - 1)); Z.push(pz(n - 1)); Y.push(e.y ? e.y[n - 1] : 0); const m = X.length;
  if (!e.y) { for (let i = 0; i < m; i++) Y[i] = g.at(X[i], Z[i]); for (let r = 0; r < 3; r++) { let p = Y[0]; for (let i = 1; i < m - 1; i++) { const c = Y[i]; Y[i] = .25 * p + .5 * c + .25 * Y[i + 1]; p = c; } } }
  else for (let r = 0; r < 2; r++) { let p = Y[0]; for (let i = 1; i < m - 1; i++) { const c = Y[i], a = Math.hypot(X[i] - X[i - 1], Z[i] - Z[i - 1]), b = Math.hypot(X[i + 1] - X[i], Z[i + 1] - Z[i]); Y[i] = .5 * c + .5 * (p * b + Y[i + 1] * a) / (a + b || 1); p = c; } }
  return { x: X, z: Z, y: Y };
}
export const PR = { LAMP: 1, POLE: 2, TREE: 3, SIGNAL: 4, PIER: 5, CAR: 6, VEND: 7, SIGN: 8, GANTRY: 9, RAIL: 10, HYDRANT: 11, BIN: 12, BENCH: 13 };
function roads(C: Cell, k: number, g: HG, urban: (x: number, z: number) => number) {
  const ox = (k & 7) * CH, oz = (k >> 3) * CH, P: number[] = [], A: number[] = [], B: number[] = [], pr: number[] = [], eM: number[] = [], eP: number[] = []; const idx: number[][] = Array.from({ length: 11 }, () => []); let v = 0;
  // vertex: pos, (t, hw, d0, d1), (kind, code, layer, seed)
  const put = (x: number, y: number, z: number, t: number, hw: number, d0: number, d1: number, kind: number, code: number, layer: number, sd: number) => { P.push(x, y, z); A.push(t * 64, hw * 64, Math.max(-32000, Math.min(32000, d0 * 16)), Math.max(-32000, Math.min(32000, d1 * 16))); B.push(kind, code, layer, sd); return v++; };
  const mk = new Mask(C, k);
  // ground roads near a pier decide where its legs may stand
  const free = (x: number, z: number, r: number) => { let m = 1e9; for (const q of C.byCh[k]) { const e = C.edges[q]; if (e.f) continue; const w = halfW(e.c, e.one) + (WALK[e.c] ? .3 : 0); for (let i = 0; i < e.x.length - 1; i++) { const ax = e.x[i] - ox, az = e.z[i] - oz, dx = e.x[i + 1] - ox - ax, dz = e.z[i + 1] - oz - az, t = Math.max(0, Math.min(1, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz + 1e-9))), d = Math.hypot(x - ax - dx * t, z - az - dz * t); m = Math.min(m, d - w); if (m < r) return false; } } return true; };
  const slab = (x: number, z: number, ax: number, az: number, a0: number, a1: number, d: number, y0: number, y1: number, b0: number, b1: number, code: number, sd: number) => { // tapered block across the deck: a0..a1 at the bottom, b0..b1 at the top, d half depth
    const fx = -az, fz = ax, C8: [number, number, number][] = [[a0, -d, y0], [a1, -d, y0], [a1, d, y0], [a0, d, y0], [b0, -d, y1], [b1, -d, y1], [b1, d, y1], [b0, d, y1]]; const F = [[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7], [3, 2, 1, 0]]; for (const f of F) { const w = f.map((q, i) => put(x + ax * C8[q][0] + fx * C8[q][1], C8[q][2], z + az * C8[q][0] + fz * C8[q][1], 1 + (i > 1 ? 1 : 0), 0, (C8[q][0] + C8[q][1]) * .7 + 3, 0, 202, code, 9, sd)); idx[10].push(w[0], w[1], w[2], w[0], w[2], w[3]); } };
  const pier = (x: number, gy: number, z: number, ax: number, az: number, top: number, hw: number, code: number, sd: number) => { const cap = Math.min(1.7, (top - gy) * .3), W = Math.min(hw * .9, 9), r = hw > 6 ? 1.35 : .95; for (const o of [0, -1.6, 1.6, 3.2, -3.2]) if (Math.abs(o) < W * .5 && free(x + ax * o, z + az * o, r + .4)) { slab(x, z, ax, az, o - r, o + r, r * .8, gy - 1.5, top - cap, o - r, o + r, code, sd); slab(x, z, ax, az, o - r * 1.1, o + r * 1.1, r * .9, top - cap, top, -W, W, code, sd); return; } for (let o = 3; o < hw + 9; o += 1.5) if (free(x + ax * o, z + az * o, 1.2) && free(x - ax * o, z - az * o, 1.2)) { for (const g of [-o, o]) slab(x, z, ax, az, g - .85, g + .85, .85, gy - 1.5, top - 1.2, g - .85, g + .85, code, sd); const e = Math.max(W, o + 1); slab(x, z, ax, az, -e, e, .95, top - 1.3, top, -e, e, code, sd); return; } };
  for (const id of C.byCh[k]) {
    const e = C.edges[id], hw = halfW(e.c, e.one), l = line(e, ox, oz, g), n = l.x.length, S = new Float32Array(n); for (let i = 1; i < n; i++) S[i] = S[i - 1] + Math.hypot(l.x[i] - l.x[i - 1], l.z[i] - l.z[i - 1]); const L = S[n - 1]; if (L < .4) continue;
    eM.push(id, n, e.c | (e.link ? 8 : 0) | (e.one ? 16 : 0) | (e.f << 5), e.pc, e.lev, e.r0, e.r1, e.f0, e.f1, hw, L); for (let i = 0; i < n; i++) eP.push(l.x[i], l.z[i], l.y[i]);
    const code = e.c | (e.link ? 8 : 0) | (e.one ? 16 : 0) | (e.pc === 2 ? 32 : 0) | ((e.f0 & 1) || (e.f1 & 1) ? 0 : 0) | (e.f === 1 ? 64 : 0), sd = Math.floor(hsh(id, C.ci * 31 + C.cj) * 255), layer = 2 + (6 - e.c), zz = (e.f0 & 7) | ((e.f1 & 7) << 3); const nx = new Float32Array(n), nz = new Float32Array(n);
    for (let i = 0; i < n; i++) { const a = Math.max(0, i - 1), b = Math.min(n - 1, i + 1); let dx = l.x[b] - l.x[a], dz = l.z[b] - l.z[a]; const m = Math.hypot(dx, dz) || 1; dx /= m; dz /= m; nx[i] = -dz; nz[i] = dx; } // right-hand side of travel: (-dz, dx)
    const cy = e.f === 2 ? 0 : .02; let pl = -1; const I = idx[layer];
    for (let i = 0; i < n; i++) { const d0 = e.f0 & 16 ? 900 + S[i] : S[i] - e.r0, d1 = e.f1 & 16 ? 900 + L - S[i] : L - S[i] - e.r1; const a = put(l.x[i] - nx[i] * hw, l.y[i] + cy, l.z[i] - nz[i] * hw, -hw, hw, d0, d1, zz, code, layer, sd), b = put(l.x[i] + nx[i] * hw, l.y[i] + cy, l.z[i] + nz[i] * hw, hw, hw, d0, d1, zz, code, layer, sd); if (pl >= 0) I.push(pl, a, b, pl, b, pl + 1); pl = a; }
    // sidewalks with kerbs that ramp down towards junctions
    const w = e.f === 0 && !e.link ? WALK[e.c] : 0, urb = w ? urban(l.x[n >> 1], l.z[n >> 1]) : 0;
    if (w && urb > .35) for (const sg of [-1, 1]) { let p = -1; for (let i = 0; i < n; i++) { const d0 = e.f0 & 16 ? 2000 : S[i] - e.r0, d1 = e.f1 & 16 ? 2000 : L - S[i] - e.r1, r = Math.max(0, Math.min(1, (Math.min(d0, d1) - 1) / 4)), y = l.y[i] + .02, kx = l.x[i] + nx[i] * sg * hw, kz = l.z[i] + nz[i] * sg * hw; if (mk.on(l.x[i] + nx[i] * sg * (hw + w * .55), l.z[i] + nz[i] * sg * (hw + w * .55), id)) { p = -1; continue; } const fx = l.x[i] + nx[i] * sg * (hw + w), fz = l.z[i] + nz[i] * sg * (hw + w);
        const a = put(kx, y - .03, kz, 0, w, S[i] % 2000, 0, 201, code, 1, sd); put(kx, y + .15 * r, kz, 0, w, S[i] % 2000, .2, 201, code, 1, sd); put(kx + nx[i] * sg * .001, y + .15 * r, kz + nz[i] * sg * .001, 0, w, S[i] % 2000, 0, 200, code, 1, sd); put(fx, y + .15 * r, fz, w, w, S[i] % 2000, 0, 200, code, 1, sd); put(fx, y - .5, fz, w, w, S[i] % 2000, 0, 201, code, 1, sd);
        if (p >= 0) for (const [u, q] of [[0, 1], [2, 3], [3, 4]]) { const a0 = p + u, b0 = p + q, a1 = a + u, b1 = a + q; if (sg > 0) idx[1].push(a0, a1, b1, a0, b1, b0); else idx[1].push(a0, b1, a1, a0, b0, b1); } p = a; } }
    // decks: barriers, girder, underside, piers
    if (e.f === 1) { const bh = e.c <= 1 ? 1.05 : .95, th = e.c <= 1 ? 1.7 : 1.2, W = hw + .35; let p = -1; for (let i = 0; i < n; i++) { const X = (s: number) => l.x[i] + nx[i] * s, Z = (s: number) => l.z[i] + nz[i] * s, y = l.y[i], s = S[i] % 2000; const cs: [number, number, number][] = [[-hw, y, 0], [-hw - .12, y + bh, 1], [-W, y + bh, 1.3], [-W, y - .5, 2.8], [-W * .55, y - th, 5], [W * .55, y - th, 8], [W, y - .5, 10], [W, y + bh, 11.5], [hw + .12, y + bh, 11.8], [hw, y, 12.8]]; let a = 0; cs.forEach(([t, yy, u], q) => { const c = put(X(t), yy, Z(t), u, hw, s, 0, 202, code, 9, sd); if (!q) a = c; }); if (p >= 0) for (let q = 0; q < 9; q++) idx[10].push(p + q, p + q + 1, a + q + 1, p + q, a + q + 1, a + q); p = a; }
      const step = e.c <= 1 ? 34 : 26; for (let s = step * .5; s < L; s += step) { let i = 1; while (i < n - 1 && S[i] < s) i++; const t = (s - S[i - 1]) / (S[i] - S[i - 1] || 1), x = l.x[i - 1] + (l.x[i] - l.x[i - 1]) * t, z = l.z[i - 1] + (l.z[i] - l.z[i - 1]) * t, y = l.y[i - 1] + (l.y[i] - l.y[i - 1]) * t, gy = g.at(x, z); if (y - gy > 4.4) pier(x, gy, z, nx[i], nz[i], y - th + .1, hw, code, sd); } }
    // street furniture
    if (e.f !== 2 && L > 12) {
      const along = (s: number, t: number): [number, number, number, number, number, number] => { let i = 1; while (i < n - 1 && S[i] < s) i++; const f = (s - S[i - 1]) / (S[i] - S[i - 1] || 1); return [l.x[i - 1] + (l.x[i] - l.x[i - 1]) * f + nx[i] * t, l.y[i - 1] + (l.y[i] - l.y[i - 1]) * f, l.z[i - 1] + (l.z[i] - l.z[i - 1]) * f + nz[i] * t, nx[i], nz[i], i]; };
      const ok = (x: number, z: number) => e.f !== 0 || !mk.on(x, z, id); const s0 = e.f0 & 16 ? 0 : e.r0 + 7, s1 = L - (e.f1 & 16 ? 0 : e.r1 + 7), u = urban(l.x[n >> 1], l.z[n >> 1]);
      if (e.c <= 4 && !(e.c <= 1 && u < .2)) { const sp = e.c <= 1 ? 42 : 33; let q = 0; for (let s = s0 + (id % 7); s < s1; s += sp, q++) { const sg = q & 1 ? 1 : -1; const [x, y, z, a, b] = along(s, sg * (hw + (e.f === 1 ? .1 : .55))); if (ok(x, z)) pr.push(PR.LAMP, x, y, z, Math.atan2(-a * sg, -b * sg), e.c <= 1 ? 1 : 0, sd, 0); } }
      if (w && u > .35) { const tree = hsh(id >> 2, 77) < .72, sp = 8 + (id % 3) * 1.5; if (tree) for (const sg of [-1, 1]) for (let s = s0 + 2 + (sg > 0 ? sp / 2 : 0); s < s1; s += sp) { if (hsh(id * 31 + (s | 0), sg + 5) < .12) continue; const [x, y, z] = along(s, sg * (hw + .95)); if (ok(x, z)) pr.push(PR.TREE, x, y + .1, z, hsh(s | 0, id) * 6.28, .8 + hsh(id, s | 0) * .5, 10 + (id >> 3) % 4, 0); } for (let s = s0 + 5 + hsh(id, 3) * 20; s < s1; s += 38 + hsh(id, s | 0) * 60) { const sg = hsh(s | 0, id + 1) < .5 ? -1 : 1, [x, y, z, a, b] = along(s, sg * (hw + w - .55)); if (ok(x, z)) pr.push(hsh(id, s | 0) < .45 ? PR.VEND : hsh(id + 9, s | 0) < .5 ? PR.BIN : PR.BENCH, x, y + .16, z, Math.atan2(-a * sg, -b * sg), sd, 0, 0); } }
      if (e.c >= 5 && e.f === 0 && u > .18 && L > 24) { const sg = id & 1 ? 1 : -1; for (let s = 8 + (id % 9); s < L - 5; s += 30) { const [x, y, z, a, b] = along(s, sg * (hw + .35)); if (ok(x, z)) pr.push(PR.POLE, x, y, z, Math.atan2(-a * sg, -b * sg), 0, sd, s + 30 < L - 5 ? 1 : 0); } for (let s = 10; s < L - 8; s += 13) if (hsh(id * 7 + (s | 0), 3) < (e.c === 5 ? .12 : .07)) { const [x, y, z, a, b] = along(s, -sg * (hw - 1.05)); pr.push(PR.CAR, x, y + .03, z, Math.atan2(b, -a), hsh(id, s | 0) * 1000 | 0, 0, 0); } }
      for (const q of [0, 1]) if ((q ? e.f1 : e.f0) & 4 && !(e.one && !q)) { const r = q ? e.r1 : e.r0, s = q ? L - r - .8 : r + .8, rh = e.pc === 2 ? 1 : -1; if (s > 1 && s < L - 1) { const sd2 = q ? rh : -rh, [x, y, z, a, b] = along(s, sd2 * (hw + .7)); const fx = q ? b : -b, fz = q ? -a : a; if (ok(x, z)) pr.push(PR.SIGNAL, x, y + .1, z, Math.atan2(-fx, -fz), sd2 * (q ? 1 : -1), Math.abs(Math.round(Math.atan2(fz, fx) / (Math.PI / 2))) & 1, hw); } }
    }
  }
  // junction plates
  for (const [key, w] of C.disc) { const id = w >> 1; if (C.edges[id].ch !== k) continue; const e = C.edges[id], q = w & 1 ? e.x.length - 1 : 0, x = e.x[q] - ox, z = e.z[q] - oz, hw = halfW(e.c, e.one), y = e.y ? e.y[q] : g.at(x, z); const R = hw * 1.12, lay = 2 + (6 - e.c), sd = id % 255, m = hw > 5 ? 20 : 12, u = e.c <= 4 && e.f === 0 && !e.link && WALK[e.c] && urban(x, z) > .35; void key;
    const fan = (r: number, dy: number, kind: number, I: number[]) => { const c = put(x, y + dy, z, 0, r, -9, -9, kind, e.c, kind === 200 ? 0 : lay, sd); for (let i = 0; i <= m; i++) { const a = i / m * Math.PI * 2; put(x + Math.cos(a) * r, y + dy, z + Math.sin(a) * r, kind === 200 ? r : 0, r, -9, -9, kind, e.c, kind === 200 ? 0 : lay, sd); if (i) I.push(c, c + i + 1, c + i); } }; fan(R, .02, 0, idx[lay]); if (u) fan(R + WALK[e.c] + .6, .012, 200, idx[0]); }
  const all: number[] = []; for (const i of [0, 1, 2, 3]) for (const q of idx[i]) all.push(q); const minor = all.length; for (const i of [4, 5, 6, 7, 8, 10]) for (const q of idx[i]) all.push(q); void minor;
  return { rP: new Float32Array(P), rA: new Int16Array(A), rB: new Uint8Array(B), rI: new Uint32Array(all), rMain: minor, eM: new Float32Array(eM), eP: new Float32Array(eP), pr: new Float32Array(pr) };
}
const EMPTY = { rP: new Float32Array(0), rA: new Int16Array(0), rB: new Uint8Array(0), rI: new Uint32Array(0), rMain: 0, eM: new Float32Array(0), eP: new Float32Array(0), pr: new Float32Array(0) };
export function buildChunk(C: Cell, k: number, h: Float32Array, veg: Uint8Array, full = true): ChunkOut {
  const g = new HG(h), u = (x: number, z: number) => { const i = Math.min(63, Math.max(0, Math.floor(x / 16))), j = Math.min(63, Math.max(0, Math.floor(z / 16))); let s = 0; for (let b = -2; b <= 2; b += 2) for (let a = -2; a <= 2; a += 2) s += veg[Math.min(63, Math.max(0, j + b)) * 64 + Math.min(63, Math.max(0, i + a))]; return 1 - s / 9 / 255; };
  return { ...buildings(C, k, g, false), ...(full ? roads(C, k, g, u) : EMPTY) } as ChunkOut;
}
export const CELLS = new Map<string, Cell>();
export async function opCell(a: { key: string; ci: number; cj: number; r: string; b: string }): Promise<boolean> {
  const get = async (u: string) => { if (!u) return ''; const r = await fetch(u); if (!r.ok) throw new Error(u + ' ' + r.status); const t = await r.text(); return t.slice(t.indexOf('"') + 1, t.lastIndexOf('"')); };
  const [r, b] = await Promise.all([get(a.r), get(a.b)]); CELLS.set(a.key, decodeCell(r, b, a.ci, a.cj)); return true;
}
export function opChunk(a: { key: string; k: number; h: Float32Array; veg: Uint8Array; full: boolean }): ChunkOut { const C = CELLS.get(a.key); if (!C) throw new Error('cell gone'); return buildChunk(C, a.k, a.h, a.veg, a.full); }
export function opDrop(key: string) { CELLS.delete(key); return true; }
