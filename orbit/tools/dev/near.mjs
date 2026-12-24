// near.mjs name x y z r : pieces whose box overlaps a ball
import { probe } from '/home/user/Runner/orbit/tools/vehicle.mjs';
const [n, x, y, z, r] = process.argv.slice(2), at = [+x, +y, +z]; const { S, pieces, bbox } = await probe(n);
for (const s of S) for (const p of pieces(s)) { const [l, h] = bbox([p]); if ([0, 1, 2].every((k) => l[k] < at[k] + +r && h[k] > at[k] - +r)) console.log(s.node, s.mat?.getName?.(), p.idx.length / 3, l.map((x) => x.toFixed(2)).join(' '), '|', h.map((x) => x.toFixed(2)).join(' ')); }
