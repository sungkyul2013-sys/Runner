/** decoder for the vehicle packs written by tools/vehicle.mjs */
import { inflateSync } from 'fflate';
import { b64 } from '../world/codec';
export interface MatDef { k: number; c: number[]; r: number; m: number; l: number; e: number; a: number; f: number; n: number }
export interface Lod { n: number; pos: Int16Array; attr: Uint8Array; uv: Int16Array | null; idx: Uint16Array | Uint32Array }
export interface PartDef { n: string; o: [number, number, number]; g: number; ax?: number[]; lods: Lod[] }
export interface Pack { name: string; q: number; um: number; lo: number[]; hi: number[]; mats: MatDef[]; parts: PartDef[]; tex: number; layers: number; img: Uint8Array[]; x: any; color: boolean; credit?: any }
/** attr: normal oct x, normal oct z, material, ao, r, g, b, pad; the fourth value of pos holds four more bits of each normal value */
export function decodePack(a: Uint8Array): Pack {
  const v = new DataView(a.buffer, a.byteOffset, a.byteLength), nh = v.getUint32(0, true), nz = v.getUint32(4, true), H = JSON.parse(new TextDecoder().decode(a.subarray(12, 12 + nh))), d = inflateSync(a.subarray(12 + nh, 12 + nh + nz)); let o = 0; const tex = H.layers > 0 || H.mats.some((m: MatDef) => m.k === 5);
  const d16 = (n: number, out: Int16Array, st: number, of: number) => { let p = 0; for (let i = 0; i < n; i++) { const z = d[o + i] | (d[o + n + i] << 8); p = ((p + ((z >>> 1) ^ -(z & 1))) << 16) >> 16; out[i * st + of] = p; } o += n * 2; };
  const d8 = (n: number, out: Uint8Array, of: number) => { let p = 0; for (let i = 0; i < n; i++) { p = (p + d[o + i]) & 255; out[i * 8 + of] = p; } o += n; };
  const parts: PartDef[] = H.parts.map((p: any) => ({ n: p.n, o: p.o, g: p.g, ax: p.ax, lods: p.L.reduce((A: Lod[], [n, ni]: [number, number]) => { if (n < 0) return [...A, A[A.length - 1]];
    const pos = new Int16Array(n * 4), attr = new Uint8Array(n * 8).fill(255), uv = tex ? new Int16Array(n * 2) : null; for (let c = 0; c < 3; c++) d16(n, pos, 4, c); d8(n, attr, 0); d8(n, attr, 1); if (H.v > 1) { for (let i = 0; i < n; i++) pos[i * 4 + 3] = d[o + i]; o += n; } else for (let i = 0; i < n; i++) pos[i * 4 + 3] = 0x88; if (uv) { d16(n, uv, 2, 0); d16(n, uv, 2, 1); } if (H.color) for (let c = 4; c < 7; c++) d8(n, attr, c); d8(n, attr, 2); d8(n, attr, 3);
    const w = n > 65000, idx = w ? new Uint32Array(ni) : new Uint16Array(ni); let hb: Uint8Array | null = null; if (w) { hb = d.subarray(o, o + ni); o += ni; } let hi = 0; for (let i = 0; i < ni; i++) { let e = d[o + i] | (d[o + ni + i] << 8); if (hb) { e |= hb[i] << 16; if (e & 0x800000) e -= 0x1000000; } else e = (e << 16) >> 16; const x = hi - e; idx[i] = x; if (x === hi) hi++; } o += ni * 2; return [...A, { n, pos, attr, uv, idx }];
  }, []) }));
  const img: Uint8Array[] = []; let q = 12 + nh + nz; for (const l of H.img) { img.push(a.subarray(q, q + l)); q += l; } return { ...H, parts, img };
}
export async function fetchModel(url: string): Promise<Pack> { const r = await fetch(url); if (!r.ok) throw new Error(url + ' ' + r.status); const t = await r.text(); return decodePack(b64(t.slice(t.indexOf('"') + 1, t.lastIndexOf('"')))); }
