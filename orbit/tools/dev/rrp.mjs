import { probe } from '/home/user/Runner/orbit/tools/vehicle.mjs';
const { S, pieces, bbox } = await probe('ghost');
for (const s of S.filter((q) => /rrlogo|rolls_royce/.test(q.node + (q.mat?.getName() || '')))) { const p = pieces(s); console.log(s.node.slice(0, 60), 'tris', s.idx.length / 3, 'pieces', p.length); p.sort((a, b) => b.idx.length - a.idx.length).slice(0, 14).forEach((e) => { const [l, h] = bbox([e]); console.log('   ', e.idx.length / 3, l.map((x) => x.toFixed(3)).join(' '), '|', h.map((x, i) => ((x - l[i]) * 1000).toFixed(0)).join('x'), 'mm'); }); }
