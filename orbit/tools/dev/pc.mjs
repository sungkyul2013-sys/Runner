// node pc.mjs NAME nodeRegex : connected pieces of matching nodes in game space
import { probe } from '/home/user/Runner/orbit/tools/vehicle.mjs';
const [name, rx] = process.argv.slice(2); const { S, pieces, bbox } = await probe(name); const r = new RegExp(rx);
for (const s of S) if (r.test(s.node)) { const P = pieces(s); console.log(s.node, s.mat?.getName(), 'pieces', P.length); for (const p of P.slice(0, 24)) { const [a, b] = bbox([p]); console.log('  ', p.idx.length / 3, a.map((x) => x.toFixed(3)).join(','), '..', b.map((x) => x.toFixed(3)).join(',')); } }
