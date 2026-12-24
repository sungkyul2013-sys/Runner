// node ends.mjs car [front|rear] [depth] : small pieces near an end of the car, in game space
import { probe } from '/home/user/Runner/orbit/tools/vehicle.mjs';
const [car, end = 'rear', dep = '.55', ymin = '.3', ymax = '1.25'] = process.argv.slice(2); const { S, pieces, bbox } = await probe(car); const [lo, hi] = bbox(S);
console.log(car, end, 'box', lo.map((x) => x.toFixed(2)).join(','), hi.map((x) => x.toFixed(2)).join(','));
for (const s of S) { const [a, b] = bbox([s]), zc = (a[2] + b[2]) / 2, yc = (a[1] + b[1]) / 2, near = end === 'rear' ? a[2] > hi[2] - +dep : b[2] < lo[2] + +dep; if (!near || yc < +ymin || yc > +ymax) continue; const n = s.idx.length / 3; const c = s.mat?.getBaseColorFactor?.() || []; console.log((s.node.slice(-44)).padEnd(45), (s.mat?.getName() || '').slice(-28).padEnd(29), String(n).padStart(6), a.map((x) => x.toFixed(2)).join(','), '|', b.map((x) => x.toFixed(2)).join(','), c.map((x) => x.toFixed(2)).join('/')); }
