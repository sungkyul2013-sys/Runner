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
export function parseTiles(a: Uint8Array): TileRaw[] {
  const v = new DataView(a.buffer, a.byteOffset, a.byteLength), nh = v.getUint32(0, true), nz = v.getUint32(4, true);
  const head = JSON.parse(new TextDecoder().decode(a.subarray(12, 12 + nh))), num = inflateSync(a.subarray(12 + nh, 12 + nh + nz)), base = 12 + nh + nz;
  const out: TileRaw[] = []; let o = 0; const N = 64, M = 128;
  for (const [l, i, j, off, len] of head.t) {
    const h = new Float32Array(N * N), q = new Int32Array(N * N);
    for (let y = 0, k = 0; y < N; y++) for (let x = 0; x < N; x++, k++) {
      const z = (num[o + k] << 8) | num[o + N * N + k], d = (z >>> 1) ^ -(z & 1);
      q[k] = d + (x && y ? q[k - 1] + q[k - N] - q[k - N - 1] : x ? q[k - 1] : y ? q[k - N] : 0); h[k] = q[k] / 8;
    }
    o += N * N * 2;
    const m = new Uint8Array(M * M * 4);
    for (let c = 0; c < 3; c++) { for (let y = 0, k = 0; y < M; y++) for (let x = 0; x < M; x++, k++) m[k * 4 + c] = (num[o + k] + (x ? m[(k - 1) * 4 + c] : y ? m[(k - M) * 4 + c] : 0)) & 255; o += M * M; }
    for (let k = 3; k < m.length; k += 4) m[k] = 255;
    out.push({ l, i, j, h, m, img: a.slice(base + off, base + off + len).buffer });
  }
  return out;
}
