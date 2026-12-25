/** how far do the roads of a square run beyond it? node reach.cjs [cells] */
import { readFileSync, readdirSync } from 'fs';
import { CELLS, CH, HALF, opCell } from '../src/world/build';
const B = process.env.DATA! + '/'; (globalThis as any).fetch = async (u: string) => ({ ok: true, text: async () => readFileSync(u, 'latin1') });
(async () => {
  const only = process.argv[2]?.split(','), files = readdirSync(B).filter((f) => /^c_\d/.test(f)).map((f) => f.slice(2, -5)).filter((k) => !only || only.includes(k)); const H = [0, 0, 0, 0, 0, 0], T: [number, number, number, number, number][] = []; let km = 0, out = 0;
  for (const key of files) { const [ci, cj] = key.split('_').map(Number); await (opCell as any)({ key, ci, cj, u: `${B}c_${key}.json` }); const C = CELLS.get(key)! as any;
    for (let k = 0; k < 64; k++) { const ox = (k & 7) * CH, oz = (k >> 3) * CH; let m = 0, at = [0, 0, 0]; for (const id of C.byCh[k]) { const e = C.edges[id]; if (e.guest) continue; const X = e.x, Z = e.z; for (let i = 0; i < X.length; i++) { const x = X[i] - ox, z = Z[i] - oz, r = Math.max(-x, x - CH, -z, z - CH); if (i) { const L = Math.hypot(X[i] - X[i - 1], Z[i] - Z[i - 1]) / 1000; km += L; if (r > 60) out += L; } if (r > m) { m = r; at = [ci * 8192 - HALF + X[i], cj * 8192 - HALF + Z[i], e.c]; } } } if (C.byCh[k].length) { H[m > 640 ? 5 : m > 320 ? 4 : m > 160 ? 3 : m > 60 ? 2 : m > 20 ? 1 : 0]++; T.push([m, at[0], at[1], at[2], 0]); } } CELLS.delete(key); }
  T.sort((a, b) => b[0] - a[0]); console.log('squares with roads', T.length, 'reach <20', H[0], '<60', H[1], '<160', H[2], '<320', H[3], '<640', H[4], 'more', H[5]); console.log('road km', km.toFixed(0), 'beyond the old margin', out.toFixed(0)); console.log(T.slice(0, 12).map((t) => t[0].toFixed(0) + ' m at ' + t[1].toFixed(0) + ',' + t[2].toFixed(0) + ' class ' + t[3]).join('\n'));
})();
