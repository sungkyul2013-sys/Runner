def edit(p, pairs):
    s=open(p).read()
    for a,b,*n in pairs:
        n=n[0] if n else 1
        assert s.count(a)==n,(p,s.count(a),a[:110])
        s=s.replace(a,b)
    open(p,'w').write(s)
edit('world/sunk.ts',[
 ("class Raster { any = false;\n  constructor() { RI.fill(0); }","class Raster { any = false;\n  constructor(private C: Cell) { RI.fill(0); }"),
 ("""  /** another road below ground at about this height? */
  beside(x: number, z: number, y: number, own: number) { const i = Math.floor(x) + 16, j = Math.floor(z) + 16; if (i < 0 || j < 0 || i >= N || j >= N) return false; const n = j * N + i, o = RI[n]; return o > 0 && o !== own + 1 && Math.abs(RY[n] - y) < 2.4; } }""",
  """  /** another road below ground at about this height? 0 none, 1 in an open cut, 2 in a tunnel */
  beside(x: number, z: number, y: number, own: number) { const i = Math.floor(x) + 16, j = Math.floor(z) + 16; if (i < 0 || j < 0 || i >= N || j >= N) return 0; const n = j * N + i, o = RI[n]; return o > 0 && o !== own + 1 && Math.abs(RY[n] - y) < 2.4 ? (this.C.edges[o - 1].f === 2 ? 2 : 1) : 0; }
  /** how far from the edge of the carriageway the next road below ground begins, and what it is */
  gap(x: number, z: number, nx: number, nz: number, w: number, y: number, own: number): [number, number] { for (let d = .3; d < 4.6; d += .4) { const k = this.beside(x + nx * (w + d), z + nz * (w + d), y, own); if (k) return [d, k]; } return [9, 0]; } }"""),
 ("ras = new Raster(), slots","ras = new Raster(C), slots"),
 ("""const y = l.y[i] + l.k[i] * sg * w; let gap = -1; for (let d = .3; d < 4.6; d += .4) if (ras.beside(l.x[i] + nx[i] * sg * (w + d), l.z[i] + nz[i] * sg * (w + d), y, e.id)) { gap = d; break; }
      const c = gap >= 0 ? w + Math.max(.3, gap / 2 + .25) : w + GUT + .2, T = gap >= 0 ? NaN : land(""",
  """const y = l.y[i] + l.k[i] * sg * w, [gap, k] = ras.gap(l.x[i], l.z[i], nx[i] * sg, nz[i] * sg, w, y, e.id);
      const c = k === 1 ? w + Math.max(.3, gap / 2 + .25) : k === 2 ? w + Math.max(.1, Math.min(GUT, (gap - .32) / 2)) + .2 : w + GUT + .2, T = k === 1 ? NaN : land("""),
 ("wx = open ? c[i] + .1 : w + GUT, a = at(w)","wx = open ? c[i] + .1 : c[i] - .2, a = at(w)"),
 ("      if (open) { pw = -1; q0 = null; continue; } const dep","      /* towards the neighbour, who may lie a little lower: a step down */ if (open) { q0 = null; const u = put(b[0], y + .15, b[1], 2.6, 9, st, 0, 204, code, 1, sd); put(b[0], y - 2.5, b[1], 0, 9, st, 0, 204, code, 1, sd); if (ps >= 0) I.push(ps, u, u + 1, ps, u + 1, ps + 1); ps = u; pw = -1; continue; } ps = -1; const dep"),
 ("let p = -1, pw = -1, q0: number[] | null = null;\n    for (let i = 0; i < n; i++) { if (!c[i]) { p = pw = -1; q0 = null; continue; }","let p = -1, pw = -1, ps = -1, q0: number[] | null = null;\n    for (let i = 0; i < n; i++) { if (!c[i]) { p = pw = ps = -1; q0 = null; continue; }"),
 ("I: number[], wl: number[]): [number, number] {\n","I: number[], wl: number[]): number[] {\n"),
 ("/** The tube. Kinds 208","/** The tube. Returns the vault's height and its half width on the left and right at both ends. Kinds 208"),
 (" 205 kerb. Returns the vault's height at both ends */"," 205 kerb */"),
 ("let p = -1, open0 = [false, false], q0: number[] | null = null;\n  for (let i = 0; i < n; i++) { const h = H[i],","let p = -1, open0 = [false, false], q0: number[] | null = null; const ends: number[] = [];\n  for (let i = 0; i < n; i++) { const Wd = [-1, 1].map((sg) => { const [gap, k] = K.ras.gap(l.x[i], l.z[i], nx[i] * sg, nz[i] * sg, w, l.y[i], e.id); return k ? w + Math.max(.1, Math.min(.75, (gap - .32) / 2)) : W; }), h = H[i],"),
 ("const open = [-1, 1].map((sg) => K.ras.beside(l.x[i] + nx[i] * sg * (W + .4), l.z[i] + nz[i] * sg * (W + .4), y, e.id));","const open = [-1, 1].map((sg) => K.ras.beside(l.x[i] + nx[i] * sg * (W + .4), l.z[i] + nz[i] * sg * (W + .4), y, e.id) === 2); if (i === 0 || i === n - 1) ends.push(h, Wd[0], Wd[1]);"),
 ("for (const sg of [-1, 1]) { base(sg * w, -.03, 0, 0, 205);","for (const sg of [-1, 1]) { const W = Wd[sg < 0 ? 0 : 1]; base(sg * w, -.03, 0, 0, 205);"),
 ("const at = [-1, 1].map((sg) => [l.x[i] + nx[i] * sg * (W + .12), l.z[i] + nz[i] * sg * (W + .12)]);","const at = [-1, 1].map((sg, s) => [l.x[i] + nx[i] * sg * (Wd[s] + .12), l.z[i] + nz[i] * sg * (Wd[s] + .12)]);"),
 ("  return [H[0], H[n - 1]];\n","  return ends;\n"),
 ("export function mouth(l: Line, q: number, w: number, h: number, half:","export function mouth(l: Line, q: number, w: number, h: number, /** half width of the opening to the left and right, looking in */ Wl: number, Wr: number, half:"),
 ("y = l.y[i], W = w + .75, k = l.k[i]","y = l.y[i], W = Math.max(Wl, Wr), k = l.k[i]"),
 ("const P: [number, number][] = [[-W, -.4]]; for (const t of [0, .32, .62, .9, 1.18]) P.push([-W * Math.cos(t) ** (2 / 3), y1 + (h - y1) * Math.sin(t) ** (2 / 3)]); P.push([0, h]); for (let j = P.length - 2; j >= 0; j--) P.push([-P[j][0], P[j][1]]);",
  "const P: [number, number][] = [[-Wl, -.4]], Q = [0, .32, .62, .9, 1.18].map((t) => [Math.cos(t) ** (2 / 3), y1 + (h - y1) * Math.sin(t) ** (2 / 3)]); for (const [c, s] of Q) P.push([-Wl * c, s]); P.push([0, h]); for (let j = Q.length - 1; j >= 0; j--) P.push([Wr * Q[j][0], Q[j][1]]); P.push([Wr, -.4]);"),
 ("const [A, B] = [-Math.max(half[0], W + .5), Math.max(half[1], W + .5)];","const [A, B] = [-Math.max(half[0], Wl + .3), Math.max(half[1], Wr + .3)];"),
 ("quad(v(A, -.4, 0, -W - A), v(-W, -.4, 0, 0), v(-W, yt, 0, 0), v(A, yt, 0, -W - A)); quad(v(W, -.4, 0, 0), v(B, -.4, 0, B - W), v(B, yt, 0, B - W), v(W, yt, 0, 0));",
  "quad(v(A, -.4, 0, -Wl - A), v(-Wl, -.4, 0, 0), v(-Wl, yt, 0, 0), v(A, yt, 0, -Wl - A)); quad(v(Wr, -.4, 0, 0), v(B, -.4, 0, B - Wr), v(B, yt, 0, B - Wr), v(Wr, yt, 0, 0));"),
])
edit('world/build.ts',[
 ("mouth(l, q, hw, hs[q], half,","const o = q * 3; mouth(l, q, hw, hs[o], hs[o + (q ? 2 : 1)], hs[o + (q ? 1 : 2)], half,"),
])
edit('world/dress.ts',[
 ("  const cx = k & 7, cz = k >> 3;\n  for (let b = -1;","  const cx = k & 7, cz = k >> 3, K = sunk(C, around(C, k), ox, oz, g, lots);\n  for (let b = -1;"),
 ("const l = line(e, ox, oz, g, C), w = halfW(e.c, e.one, e.link) + WALK[e.c]; let s = 0, L = 0;","const l = line(e, ox, oz, g, C), w = halfW(e.c, e.one, e.link) + WALK[e.c], cut = K?.slots.get(id); let s = 0, L = 0;"),
 ("for (; nxt < s + q; nxt += 2) { const t","for (; nxt < s + q; nxt += 2) { if (cut && (cut.l[i] || cut.r[i] || cut.l[i + 1] || cut.r[i + 1])) continue; /* no shops and railings in an open cut */ const t"),
])
edit('world/citymat.ts',[
 ("if (rd && r.y > .01) { float w_ = 5./r.y, x = abs(vA.x+dot(r,R)*w_)-half_t(c, one, link)*.8, z_ = abs(fract((al+dot(r,Tn)*w_)*.2)-.5)*5., b = .22+w_*.045;","if (rd) r = reflect(-v,normalize(mix(N,s.n,.16))); if (rd && r.y > .01) { float w_ = 5./r.y, x = abs(vA.x+dot(r,R)*w_)-half_t(c, one, link)*.8, z_ = abs(fract((al+dot(r,Tn)*w_)*.2)-.5)*5., b = .4+w_*.06;"),
 ("col += vec3(1.,.95,.87)*k*2.6*(.03+.75*p5(1.-max(dot(N,v),0.)))","col += vec3(1.,.95,.87)*k*1.7*(.8+.4*a_)*(.03+.75*p5(1.-max(dot(N,v),0.)))"),
 ("s.alb = vec3(.36,.355,.34)*mix(vec3(1.),a.rgb*2.,.4)*(.72+.35*vnoise(vec2(vA.z*.21,vA.x*.6)))","s.alb = vec3(.36,.355,.34)*mix(vec3(1.),a.rgb*2.,.4)*(.84+.12*vnoise(vec2(vA.z*.9,vA.x*1.3))+.1*vnoise(vec2(vA.z*.12,vA.x*.4)))"),
])
