import { growTree } from './tg_b.mjs';
for (let s = 0; s < 8; s++) { const t = performance.now(), a = growTree(s, 3, 0), t1 = performance.now(), b = growTree(s, 3, 1); console.log(s, 'lod0', a.i.length / 3, 'lod1', b.i.length / 3, 'verts', a.p.length / 3, b.p.length / 3, (t1 - t).toFixed(0) + 'ms', a.p.some(Number.isNaN)); }
