def edit(p, pairs):
    s=open(p).read()
    for a,b,*n in pairs:
        n=n[0] if n else 1
        assert s.count(a)==n,(p,s.count(a),a[:120]); s=s.replace(a,b)
    open(p,'w').write(s)
edit('vehicle.mjs',[
("""/** merge soups into one welded mesh; each vertex""","""/** Where a steering wheel really turns: samples the surface, keeps the outer ring, fits a plane and a circle to it. Returns centre, axis (towards the driver) and radius, or null when the part is no round wheel. */
function ringFit(list, ax) {
  const P = []; let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647, T = []; let A = 0; for (const s of list) for (let i = 0; i < s.idx.length; i += 3) { const q = [0, 1, 2].map((k) => [0, 1, 2].map((j) => s.pos[s.idx[i + k] * 3 + j])), u = q[1].map((v, j) => v - q[0][j]), w = q[2].map((v, j) => v - q[0][j]), a = Math.hypot(u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]) / 2; if (a > 0) { T.push([q[0], u, w, a]); A += a; } }
  for (const [o, u, w, a] of T) { let n = a / A * 14000; n = Math.floor(n) + (rnd() < n % 1 ? 1 : 0); for (let k = 0; k < n; k++) { let x = rnd(), y = rnd(); if (x + y > 1) { x = 1 - x; y = 1 - y; } P.push([0, 1, 2].map((j) => o[j] + u[j] * x + w[j] * y)); } } if (P.length < 500) return null;
  const mid = (k) => { const v = P.map((p) => p[k]).sort((a, b) => a - b); return (v[v.length * .02 | 0] + v[v.length * .98 | 0]) / 2; }; let c = [0, 1, 2].map(mid), R = 0;
  for (let it = 0; it < 30; it++) {
    const D = P.map((p) => { const d = p.map((v, j) => v - c[j]), a = d[0] * ax[0] + d[1] * ax[1] + d[2] * ax[2]; return [Math.sqrt(Math.max(0, d[0] ** 2 + d[1] ** 2 + d[2] ** 2 - a * a)), a]; }), near = D.filter((d) => Math.abs(d[1]) < .07 && d[0] < .27).map((d) => d[0]).sort((a, b) => a - b), mx = near[near.length * .97 | 0]; if (!mx) return null; const Q = P.filter((_, i) => D[i][0] > mx * .84 && D[i][0] < mx * 1.12 && Math.abs(D[i][1]) < .05); if (Q.length < 120) return null;
    const m = [0, 1, 2].map((k) => Q.reduce((s, q) => s + q[k], 0) / Q.length), C = [0, 0, 0]; for (const q of Q) { const y = q[1] - m[1], z = q[2] - m[2]; C[0] += y * y; C[1] += z * z; C[2] += y * z; } /* the axis stays in the car's upright plane */ let best = null; for (let g = 0; g < 88; g += .25) { const v = [0, Math.sin(g / 57.2958), Math.cos(g / 57.2958)], e = C[0] * v[1] * v[1] + C[1] * v[2] * v[2] + 2 * C[2] * v[1] * v[2]; if (!best || e < best[0]) best = [e, v]; } ax = best[1];
    const U = [1, 0, 0], W = [0, ax[2], -ax[1]]; let xx = 0, xy = 0, yy = 0, x1 = 0, y1 = 0, z1 = 0, xz = 0, yz = 0; const N = Q.length; for (const q of Q) { const d = q.map((v, j) => v - m[j]), x = d[0], y = d[1] * W[1] + d[2] * W[2], z = x * x + y * y; xx += x * x; xy += x * y; yy += y * y; x1 += x; y1 += y; z1 += z; xz += x * z; yz += y * z; } const M = [[xx, xy, x1], [xy, yy, y1], [x1, y1, N]], B = [xz, yz, z1], det = (q) => q[0][0] * (q[1][1] * q[2][2] - q[1][2] * q[2][1]) - q[0][1] * (q[1][0] * q[2][2] - q[1][2] * q[2][0]) + q[0][2] * (q[1][0] * q[2][1] - q[1][1] * q[2][0]), dd = det(M), S = [0, 1, 2].map((j) => det(M.map((r, i) => r.map((v, k) => k === j ? B[i] : v))) / dd), cx = S[0] / 2, cy = S[1] / 2; R = Math.sqrt(S[2] + cx * cx + cy * cy); c = m.map((v, j) => v + U[j] * cx + W[j] * cy);
  }
  return R > .11 && R < .27 ? { c: c.map((v) => +v.toFixed(4)), ax: ax.map((v) => +v.toFixed(4)), R } : null;
}

/** merge soups into one welded mesh; each vertex"""),
("""  for (const p of c.dropParts || []) parts.delete(p);
""","""  for (const p of c.dropParts || []) parts.delete(p);
  /* the steering wheel turns about its own middle; column, stalks and everything beyond the rim stay with the car */
  if (parts.has('steer') && !c.part?.steer?.at) { const f = ringFit(parts.get('steer'), thinAxis(parts.get('steer'))); if (f) { const K = [], O = []; for (const s of parts.get('steer')) { const a = [], b = []; for (const q of pieces(s)) { let ok = true; for (const i of q.idx) { const d = [0, 1, 2].map((k) => s.pos[i * 3 + k] - f.c[k]), h = d[0] * f.ax[0] + d[1] * f.ax[1] + d[2] * f.ax[2]; if (h < -.15 || h > .16 || Math.sqrt(Math.max(0, d[0] ** 2 + d[1] ** 2 + d[2] ** 2 - h * h)) > f.R + .045) { ok = false; break; } } (ok ? a : b).push(...q.idx); } if (a.length) K.push({ ...s, idx: Uint32Array.from(a) }); if (b.length) O.push({ ...s, idx: Uint32Array.from(b) }); } if (K.length) { parts.set('steer', K); for (const s of O) add('body', s); c.part = { ...c.part, steer: { ...(c.part?.steer || {}), at: f.c, ax: f.ax } }; console.log(name, 'steering wheel R', f.R.toFixed(3), 'at', f.c.join(' '), 'tilt', (Math.atan2(f.ax[1], f.ax[2]) * 57.3).toFixed(1), 'left with the car:', O.reduce((n, s) => n + s.idx.length / 3, 0), 'tris'); } } else console.log(name, 'steering wheel is not round: turns about its thin axis'); }
"""),
])
edit('vehicles.mjs',[
("[[/^rrghost_steer|^rrghost_wheel_c\\.004/, 'steer']","[[/^rrghost_steer_|^rrghost_wheel_c\\.004/, 'steer']"),
# gls: the reflector bowls on the tailgate are the reversing lamps
("[/gls_rear\\.|RearDoor/, { k: 'lamp', lamp: 'brake', c: [.62, .5, .5], r: .14, m: .4 }]","[/gls_rear\\.|RearDoor/, { k: 'lamp', lamp: 'brake', c: [.62, .5, .5], r: .14, m: .4 }], [/^gls_tailgatelight_[LR]\\.002_gls_rear/, { lamp: 'rev', c: [.72, .7, .7] }]"),
# 992: under the light strip the inner halves are the reversing lamps, the outer ones the indicators
("{ mat: /headlights_pattern/, box: [[-2, .742, 0], [2, 2, 3]], o: lampO('brake', { c: [.34, .06, .05], a: 1 }) },","{ mat: /headlights_pattern/, box: [[-2, .742, 0], [2, 2, 3]], o: lampO('brake', { c: [.34, .06, .05], a: 1 }) }, { mat: /headlights_pattern/, box: [[-.62, 0, 0], [.62, .742, 3]], o: lampO('rev', { c: [.5, .5, .52], a: 1 }) },"),
# Range Rover: high brake lamp, reversing lamps in the inner halves of the lower rounds
("{ node: /^Object_76$/, box: [[-2, 0, 0], [2, 2, 3]], o: lampO('tail', { c: [1, .2, .16] }) }, ...sides({ node: /^Object_75$/ }, [0, 0], [2, 3]),","{ node: /^Object_91$/, box: [[-2, 1.5, 0], [2, 2, 3]], o: lampO('brake', { c: [.45, .02, .015] }) }, { node: /^Object_76$/, box: [[-2, 0, 0], [2, 2, 3]], o: lampO('tail', { c: [1, .2, .16] }) }, { node: /^Object_75$/, box: [[-.792, 0, 0], [.792, 2, 3]], o: lampO('rev', { c: [.8, .8, .8] }) }, ...sides({ node: /^Object_75$/ }, [0, 0], [2, 3]),"),
# Ray: bar under the round lamp = indicators, lamps in the bumpers = reversing (rear) and indicators (front)
("{ mat: /^Light$/, box: [[-2, 0, -3], [2, 2, 0]], o: { k: 'lamp', lamp: 'head'","{ mat: /^Light$/, box: [[-2, 0, 0], [2, .62, 3]], o: lampO('rev', { c: [.8, .8, .8], r: .2 }) }, ...sides({ mat: /^Light$/, o: { c: [.82, .6, .4], r: .2 } }, [.62, 0], [.945, 3]), ...sides({ mat: /^Light$/, o: { c: [.84, .74, .6], r: .16 } }, [0, -3], [.62, 0]), { mat: /^Light$/, box: [[-2, 0, -3], [2, 2, 0]], o: { k: 'lamp', lamp: 'head'"),
# coupe: inner third of the clear bar = reversing lamp
("zone: [...sides({ node: /^taillight-01_Glass - Clear/, o: { c: [.62, .58, .54], a: 1 } }, [0, 0], [2, 3])],","zone: [{ node: /^taillight-01_Glass - Clear/, box: [[-.645, 0, 0], [.645, 2, 3]], o: lampO('rev', { c: [.62, .62, .63], a: 1 }) }, ...sides({ node: /^taillight-01_Glass - Clear/, o: { c: [.62, .58, .54], a: 1 } }, [0, 0], [2, 3])],"),
# ranger: round headlamps and the white lenses beside them
("{ node: /^Car\\.00[13]/, box: [[-.86, .78, -2.6], [.86, 1.1, -2.2]], col: white, o: lampO('head') }]","...[[-.79, -.55], [.55, .79]].map(([a, b]) => ({ node: /^Car\\.002$/, box: [[a, .81, -2.6], [b, 1.05, -2.2]], col: (r, g, b2) => Math.min(r, g, b2) > .44, o: lampO('head', { c: [1, 1, 1], r: .1 }) })), ...[[-.97, -.8], [.8, .97]].map(([a, b]) => ({ node: /^Car\\.002$/, box: [[a, .78, -2.6], [b, .92, -2.25]], col: white, o: lampO('drl', { c: [1, 1, 1] }) }))]"),
# kei and goblin: small round lamps of their own
("  kei: { src: sk('kei'), fwd: '+z', len: 3.4, tris: 30000,","  kei: { src: sk('kei'), fwd: '+z', len: 3.4, tris: 30000, fix: (S) => { for (const q of [-1, 1]) pod(S, [q * .482, .56, 1.634], .03, 1, { lamp: 'rev' }, .035); return S; },"),
("  goblin: { turned: 1,","  goblin: { fix: (S) => { for (const q of [-1, 1]) pod(S, [q * .172, .6, 2.212], .02, 1, { lamp: 'rev' }, .03); return S; }, turned: 1,"),
])
