/** Bundle decoding. Runs in a worker when the host allows it, otherwise on the main thread. */
import { inflateSync } from 'fflate';
export interface TileRaw { l: number; i: number; j: number; h: Float32Array; m: Uint8Array; img: ArrayBuffer }
export function b64(s: string): Uint8Array {
  const F = (Uint8Array as any).fromBase64; if (F) return F.call(Uint8Array, s);
  const bin = atob(s), n = bin.length, a = new Uint8Array(n); for (let i = 0; i < n; i++) a[i] = bin.charCodeAt(i); return a;
}
export async function fetchPack(url: string): Promise<Uint8Array> {
  const r = await fetch(url); if (!r.ok) throw new Error(url + ' ' + r.status);
  const t = await r.text(); return b64(t.slice(t.indexOf('"') + 1, t.lastIndexOf('"')));
}
/** a bundle of terrain tiles, kept packed: pictures as they came, numbers inflated. Single tiles are taken out when they are needed */
interface Bundle { num: Uint8Array; img: Uint8Array; t: Map<string, [number, number, number]>; used: number }
function open(a: Uint8Array): Bundle {
  const v = new DataView(a.buffer, a.byteOffset, a.byteLength), nh = v.getUint32(0, true), nz = v.getUint32(4, true), head = JSON.parse(new TextDecoder().decode(a.subarray(12, 12 + nh))), num = inflateSync(a.subarray(12 + nh, 12 + nh + nz)), t = new Map<string, [number, number, number]>();
  head.t.forEach(([l, i, j, off, len]: number[], n: number) => t.set(l + '_' + i + '_' + j, [n, off, len])); return { num, img: a.slice(12 + nh + nz), t, used: 0 };
}
function take(b: Bundle, k: string): TileRaw | null {
  const e = b.t.get(k); if (!e) return null; const N = 64, M = 128, num = b.num, h = new Float32Array(N * N), q = new Int32Array(N * N), m = new Uint8Array(M * M * 4), [l, i, j] = k.split('_').map(Number); let o = e[0] * (N * N * 2 + M * M * 3);
  for (let y = 0, k = 0; y < N; y++) for (let x = 0; x < N; x++, k++) { const z = (num[o + k] << 8) | num[o + N * N + k], d = (z >>> 1) ^ -(z & 1); q[k] = d + (x && y ? q[k - 1] + q[k - N] - q[k - N - 1] : x ? q[k - 1] : y ? q[k - N] : 0); h[k] = q[k] / 8; } o += N * N * 2;
  for (let c = 0; c < 3; c++) { for (let y = 0, k = 0; y < M; y++) for (let x = 0; x < M; x++, k++) m[k * 4 + c] = (num[o + k] + (x ? m[(k - 1) * 4 + c] : y ? m[(k - M) * 4 + c] : 0)) & 255; o += M * M; }
  for (let k = 3; k < m.length; k += 4) m[k] = 255; return { l, i, j, h, m, img: b.img.slice(e[1], e[1] + e[2]).buffer };
}
const BUN = new Map<string, Promise<Bundle>>(); let clock = 0;
const bundle = (u: string) => { let p = BUN.get(u); if (!p) { p = fetchPack(u).then(open); BUN.set(u, p); p.catch(() => BUN.delete(u)); } return p; };
/** loads a bundle and keeps at most `max` of them besides the one of the whole world */
export async function opBundle(a: { u: string; max: number }): Promise<boolean> {
  const b = await bundle(a.u); b.used = ++clock; if (BUN.size > a.max + 1) { let k = '', t = Infinity; for (const [u, p] of BUN) if (!u.endsWith('/w.json')) { const q = await p.catch(() => null); if (q && q.used < t) { t = q.used; k = u; } } if (k && k !== a.u) BUN.delete(k); } return true;
}
/** one tile out of its bundle, null where there is only sea */
export async function opTile(a: { u: string; k: string }): Promise<TileRaw | null> { const b = await bundle(a.u); b.used = ++clock; return take(b, a.k); }
