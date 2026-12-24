// node pcs.mjs car nodeRegex x0,y0,z0 x1,y1,z1 : connected pieces of matching nodes whose centre lies in the box
import { probe } from '/home/user/Runner/orbit/tools/vehicle.mjs';
const [car, re, A, B] = process.argv.slice(2); const a = A.split(',').map(Number), b = B.split(',').map(Number), R = new RegExp(re); const { S, pieces, bbox } = await probe(car);
for (const s of S.filter((q) => R.test(q.node))) for (const p of pieces(s)) { const [l, h] = bbox([p]); if (l.some((x, i) => (x + h[i]) / 2 < a[i] || (x + h[i]) / 2 > b[i])) continue; console.log(s.node.slice(-30), String(p.idx.length / 3).padStart(5), l.map((x) => x.toFixed(3)).join(','), '|', h.map((x, i) => ((x - l[i]) * 1000).toFixed(0)).join('x') + ' mm'); }
