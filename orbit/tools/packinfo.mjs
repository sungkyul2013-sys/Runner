// node packinfo.mjs DATA_DIR name... : triangles per part and detail level, materials, picture sizes of finished vehicle packs
import fs from 'node:fs'; import path from 'node:path'; import sharp from 'sharp';
const [dir, ...names] = process.argv.slice(2);
for (const n of names) {
  const s = JSON.parse(fs.readFileSync(path.join(dir, `v_${n}.json`), 'utf8')), a = Buffer.from(typeof s === 'string' ? s : s.d, 'base64'), nh = a.readUInt32LE(0), nz = a.readUInt32LE(4), H = JSON.parse(a.subarray(12, 12 + nh).toString());
  const T = [0, 0, 0, 0]; let q = ''; for (const p of H.parts) { let last = 0; const L = p.L.map(([v, i], k) => { if (v < 0) i = last; last = i; T[k] += (i / 3) * 1; return Math.round(i / 3); }); q += ` ${p.n}:${L.map((x) => x > 999 ? (x / 1000).toFixed(1) + 'k' : x).join('/')}`; }
  let o = 12 + nh + nz; const im = []; for (const l of H.img) { const m = await sharp(a.subarray(o, o + l)).metadata(); im.push(`${m.format} ${m.width}x${m.height} ${(l / 1024).toFixed(0)}k`); o += l; }
  console.log(`${n} ${(a.length / 1048576).toFixed(2)} MB tris ${T.filter((x) => x).map((x) => (x / 1000).toFixed(1) + 'k').join(' / ')} q ${(H.q * 1000).toFixed(3)} mm layers ${H.layers} tex ${H.tex} mats ${H.mats.length} |${process.env.SHORT ? '' : q} | ${im.slice(0, 6).join(', ')}${im.length > 6 ? ` +${im.length - 6}` : ''}`);
}
