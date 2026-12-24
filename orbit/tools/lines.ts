/** Writes down where the game really draws each road (after rounding its corners), so that buildings are kept clear of that and not of the raw map line.
 * npx esbuild tools/lines.ts --bundle --platform=node --format=cjs --outfile=lines.cjs && node lines.cjs DATA_DIR hgrid.bin OUT.bin */
import { readFileSync, readdirSync, writeFileSync } from 'fs';
import { CELLS, CH, HALF, HG, opCell } from '../src/world/build';
import { line } from '../src/world/line';
const B = process.argv[2] + '/', NX = 18 * 256, NZ = 11 * 256, X0 = -HALF + 7 * 8192, Z0 = -HALF + 12 * 8192, b = readFileSync(process.argv[3]), H = new Float32Array(b.buffer, b.byteOffset, NX * NZ);
const str = (f: string) => { const t = readFileSync(f, 'latin1'); return t.slice(t.indexOf('"') + 1, t.lastIndexOf('"')); }; (globalThis as any).fetch = async (u: string) => ({ ok: true, text: async () => `["${str(u)}",""]` });
(async () => {
  const head: number[] = [], pts: Float32Array[] = []; let tot = 0;
  for (const f of readdirSync(B).filter((f) => /^r_\d/.test(f))) { const key = f.slice(2, -5), [ci, cj] = key.split('_').map(Number); await (opCell as any)({ key, ci, cj, u: B + f }); const C = CELLS.get(key)!;
    for (let k = 0; k < 64; k++) { if (!C.byCh[k].length) continue; const i = ci * 8 + (k & 7), j = cj * 8 + (k >> 3), x0 = i * CH - HALF, z0 = j * CH - HALF, h = new Float32Array(67 * 67); for (let q = 0; q < 67; q++) for (let a = 0; a < 67; a++) h[q * 67 + a] = H[Math.max(0, Math.min(NZ - 1, (z0 - 512 - Z0) / 32 + q)) * NX + Math.max(0, Math.min(NX - 1, (x0 - 512 - X0) / 32 + a))]; const g = new HG(h);
      for (const id of C.byCh[k]) { const e = C.edges[id], l = line(e, (k & 7) * CH, (k >> 3) * CH, g, C), n = l.x.length, o = new Float32Array(n * 4); for (let q = 0; q < n; q++) { o[q * 4] = l.x[q] + x0; o[q * 4 + 1] = l.z[q] + z0; o[q * 4 + 2] = l.y[q]; o[q * 4 + 3] = e.f === 1 ? g.at(l.x[q], l.z[q]) : 0; } head.push(e.c | (e.one ? 8 : 0) | (e.f << 4) | (e.link ? 64 : 0), n); pts.push(o); tot += n; } }
    CELLS.delete(key); }
  const u = new Uint32Array(2 + head.length); u[0] = head.length / 2; u[1] = tot; u.set(head, 2); writeFileSync(process.argv[4], Buffer.concat([Buffer.from(u.buffer), ...pts.map((p) => Buffer.from(p.buffer))])); console.log('roads', head.length / 2, 'points', tot);
})();
