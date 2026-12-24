// what a cell weighs in the helper thread: node --expose-gc memcell.cjs DATA hgrid.bin ci_cj...
import { readFileSync } from 'node:fs';
import { decodeCell, buildChunk } from '../src/world/build';
const D = process.argv[2], H = readFileSync(process.argv[3]), hv = new Float32Array(H.buffer, H.byteOffset, H.length / 4), W = 18 * 256; (globalThis as any).atob ??= (s: string) => Buffer.from(s, 'base64').toString('binary');
const M = () => { (globalThis as any).gc(); (globalThis as any).gc(); const m = process.memoryUsage(); return (m.heapUsed + m.external) / 1048576; };
const keep: any[] = []; let a = M(); console.log('start', a.toFixed(1));
for (const k of process.argv.slice(4)) { const t = readFileSync(`${D}/c_${k}.json`, 'utf8'), q: number[] = []; let i = -1; while ((i = t.indexOf('"', i + 1)) >= 0) q.push(i); const [ci, cj] = k.split('_').map(Number), t0 = performance.now(), C = decodeCell(t.slice(q[0] + 1, q[1]), t.slice(q[2] + 1, q[3]), ci, cj), t1 = performance.now(); keep.push(C); let b = M(); const l = [`${k} file ${(t.length / 1048576).toFixed(1)} edges ${C.edges.length} decoded ${(b - a).toFixed(1)} MB ${(t1 - t0).toFixed(0)} ms`]; a = b;
  let peak = 0; for (let c = 0; c < 64; c += 3) { const h = new Float32Array(67 * 67), X = (ci * 8 + (c & 7)) * 1024 - 131072, Z = (cj * 8 + (c >> 3)) * 1024 - 131072; void X; void Z; const o = buildChunk(C, c, h, new Uint8Array(4096), true); peak = Math.max(peak, (o.rP.byteLength + o.rA.byteLength + o.rB.byteLength + o.rI.byteLength + o.box.byteLength + o.ob.byteLength + o.pP.byteLength) / 1048576); } b = M(); l.push(`after building 22 chunks +${(b - a).toFixed(1)} MB, biggest chunk ${peak.toFixed(1)} MB`); a = b; console.log(l.join(' ')); }
void hv; void W;
