def edit(p, pairs):
    s=open(p).read()
    for a,b,*n in pairs:
        n=n[0] if n else 1
        assert s.count(a)==n,(p,s.count(a),a[:110])
        s=s.replace(a,b)
    open(p,'w').write(s)
# distances to the mouths travel with the road list
edit('world/build.ts',[
 ("e.r0, e.r1, e.f0 | mf(0), e.f1 | mf(1), hw, L);","e.r0, e.r1, e.f0 | mf(0), e.f1 | mf(1), hw, L, K ? Math.min(999, K.D[id * 2]) : 999, K ? Math.min(999, K.D[id * 2 + 1]) : 999);"),
])
edit('world/city.ts',[
 ("/** grade at each point */ g: Float32Array; s: Float32Array; ch: Chunk }","/** grade at each point */ g: Float32Array; s: Float32Array; ch: Chunk; /** open cut: how far out the ground is taken away on the left and right of each point; null for a road on the ground */ cl: Float32Array | null; cr: Float32Array | null; /** metres from both ends to the nearest tunnel mouth, 999 where there is none */ m0: number; m1: number }"),
 ("import { BLEND, CELL, CH, HALF, ChunkOut, opCell, opChunk, opDrop } from './build';","import { BLEND, CELL, CH, HALF, ChunkOut, opCell, opChunk, opDrop } from './build';\nimport { CEIL } from './sunk';"),
 ("      if (d.rI.length) { const g = new THREE.BufferGeometry(); g.setAttribute('position', lean(new THREE.BufferAttribute(d.rP, 3))); g.setAttribute('aA', lean(new THREE.BufferAttribute(d.rA, 4))); g.setAttribute('aB', lean(new THREE.BufferAttribute(d.rB, 4))); g.setIndex(lean(new THREE.BufferAttribute(d.rI, 1))); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(CH / 2, (d.lo + d.hi) / 2, CH / 2), CH); const m = this.mesh(g, this.mats.road, x, z); m.userData.k = 2; m.renderOrder = -1; c.m.push(m); }",
  "      if (d.rI.length || d.tI.length) { const A = [lean(new THREE.BufferAttribute(d.rP, 3)), lean(new THREE.BufferAttribute(d.rA, 4)), lean(new THREE.BufferAttribute(d.rB, 4))]; for (const [I, k] of [[d.rI, 2], [d.tI, 3]] as [Uint32Array, number][]) { if (!I.length) continue; const g = new THREE.BufferGeometry(); g.setAttribute('position', A[0]); g.setAttribute('aA', A[1]); g.setAttribute('aB', A[2]); g.setIndex(lean(new THREE.BufferAttribute(I, 1))); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(CH / 2, (d.lo + d.hi) / 2, CH / 2), CH); const m = this.mesh(g, k === 2 ? this.mats.road : this.mats.tube, x, z); m.userData.k = k; m.renderOrder = k === 2 ? -1 : 1; c.m.push(m); } }"),
 ("n.rP = n.rA = n.rB = n.rI = n.eM = n.eP = null;","n.rP = n.rA = n.rB = n.rI = n.tI = n.eM = n.eP = null;"),
 ("for (let i = 0; i < M.length; i += 11) { const n = M[i + 1], fl = M[i + 2], x = new Float32Array(n), z = new Float32Array(n), y = new Float32Array(n), k = new Float32Array(n), s = new Float32Array(n); for (let q = 0; q < n; q++, p += 4) { x[q] = P[p]; z[q] = P[p + 1]; y[q] = P[p + 2]; k[q] = P[p + 3];",
  "for (let i = 0; i < M.length; i += 13) { const n = M[i + 1], fl = M[i + 2], x = new Float32Array(n), z = new Float32Array(n), y = new Float32Array(n), k = new Float32Array(n), s = new Float32Array(n); let cl: Float32Array | null = null, cr: Float32Array | null = null; for (let q = 0; q < n; q++, p += 6) { if (P[p + 4]) { cl ??= new Float32Array(n); cr ??= new Float32Array(n); cl[q] = P[p + 4]; cr[q] = P[p + 5]; } x[q] = P[p]; z[q] = P[p + 1]; y[q] = P[p + 2]; k[q] = P[p + 3];"),
 ("g: grades(x, y, z), s, ch: c }; const ei = c.edges.push(e) - 1, w = e.hw + e.walk + 1;","g: grades(x, y, z), s, ch: c, cl, cr, m0: M[i + 11], m1: M[i + 12] }; const ei = c.edges.push(e) - 1, w = e.hw + e.walk + 1 + (cl ? 2 : 0);"),
 ("  carve(x0: number, z0: number, s: number, n: number, h: Float32Array) {\n","""  /** takes the ground away over an open cut: `cut` holds the distance to its wall, negative inside */
  private slot(e: REdge, c: Chunk, q: number, x0: number, z0: number, s: number, n: number, cut: Float32Array) {
    const L0 = e.cl!, R0 = e.cr!, w = Math.max(L0[q], L0[q + 1], R0[q], R0[q + 1]), R = w + 1.5 * s + 1.5, ax = c.x0 + e.x[q] - x0, az = c.z0 + e.z[q] - z0, ex = c.x0 + e.x[q + 1] - x0 - ax, ez = c.z0 + e.z[q + 1] - z0 - az, L = Math.hypot(ex, ez) || 1e-6, dx = ex / L, dz = ez / L, i0 = Math.max(0, Math.ceil((Math.min(ax, ax + ex) - R) / s)), i1 = Math.min(n - 1, Math.floor((Math.max(ax, ax + ex) + R) / s)), j0 = Math.max(0, Math.ceil((Math.min(az, az + ez) - R) / s)), j1 = Math.min(n - 1, Math.floor((Math.max(az, az + ez) + R) / s)), last = e.x.length - 2, p0 = q === 0 && e.f0 & 64 ? .8 : 1.6, p1 = q === last && e.f1 & 64 ? .8 : 1.6;
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) { const px = i * s - ax, pz = j * s - az, u = px * dx + pz * dz, a = pz * dx - px * dz, t = Math.max(0, Math.min(1, u / L)), W = a < 0 ? L0[q] + (L0[q + 1] - L0[q]) * t : R0[q] + (R0[q + 1] - R0[q]) * t, d = Math.max(Math.abs(a) - W, -u - p0, u - L - p1), k = j * n + i; if (d < cut[k]) cut[k] = d; }
  }
  carve(x0: number, z0: number, s: number, n: number, h: Float32Array, cut: Float32Array | null = null) {
"""),
 ("for (let q = 0; q < e.x.length - 1; q++) { const ax = c.x0 + e.x[q] - x0, az = c.z0 + e.z[q] - z0, bx =","for (let q = 0; q < e.x.length - 1; q++) { if (cut && e.cl && e.cl[q] && e.cl[q + 1]) { this.slot(e, c, q, x0, z0, s, n, cut); continue; } const ax = c.x0 + e.x[q] - x0, az = c.z0 + e.z[q] - z0, bx ="),
 ("const A = new Float32Array(n * n), B = new Float32Array(n * n), W = new Float32Array(n * n), Q = new Float32Array(n * n).fill(1e9), T = s * n, cut: [REdge, number][] = [];","const A = new Float32Array(n * n), B = new Float32Array(n * n), W = new Float32Array(n * n), Q = new Float32Array(n * n).fill(1e9), T = s * n;"),
 ("    void cut; for (let k = 0; k < n * n; k++) if (W[k] > 0)","    for (let k = 0; k < n * n; k++) if (W[k] > 0)"),
 ("const e = this.e, T = e.terrain, agl = Math.max(0, cam.y - Math.max(0, T.height(cam.x, cam.z)));","const e = this.e, T = e.terrain, land = T.height(cam.x, cam.z), agl = Math.max(0, cam.y - Math.max(0, land)), below = cam.y < land - 1;"),
 ("const vis = this.fr.intersectsBox(this.box);","const vis = this.fr.intersectsBox(this.box); let near = below && c.dist < 900; if (!near && vis) { const o = c.d.mo; for (let i = 0; i < o.length; i += 8) { const u = o[i] + X, w = o[i + 2] + Z; if (u * u + w * w < 230400 && u * o[i + 3] + w * o[i + 4] > -4) { near = true; break; } } }"),
 ("for (const m of c.m) { m.visible = vis; if (!vis) continue;","for (const m of c.m) { m.visible = vis && (m.userData.k !== 3 || near); if (!m.visible) continue;"),
])
s=open('world/city.ts').read()
a="  private shadow(c: number, R: number) {"
assert s.count(a)==1
s=s.replace(a,'''  /** Is this place inside a tunnel? Height of its road, the way off its middle line (to the right), half its width, height of the vault, the direction of the road, metres to the nearest mouth */
  cave(x: number, z: number, y: number): { y: number; off: number; w: number; h: number; dx: number; dz: number; far: number; s: number } | null {
    let r: { y: number; off: number; w: number; h: number; dx: number; dz: number; far: number; s: number } | null = null, best = 1e9; this.near(x, z, 3, (e, q, d, X, Z) => { if (e.f !== 2 || d > e.hw + .9 || d > best) return; const ax = e.x[q], az = e.z[q], ex = e.x[q + 1] - ax, ez = e.z[q + 1] - az, L = Math.hypot(ex, ez) || 1e-6, u = ((X - ax) * ex + (Z - az) * ez) / L, t = Math.max(0, Math.min(1, u / L)), Y = e.y[q] + (e.y[q + 1] - e.y[q]) * t; if (u < -.2 || u > L + .2 || y < Y - 1.5 || y > Y + CEIL[e.c]) return; const s = e.s[q] + t * L; best = d; r = { y: Y, off: ((Z - az) * ex - (X - ax) * ez) / L, w: e.hw + .75, h: CEIL[e.c], dx: ex / L, dz: ez / L, far: Math.min(e.m0 + s, e.m1 + e.L - s), s }; }); return r;
  }
'''+a)
open('world/city.ts','w').write(s)
edit('world/citymat.ts',[("road: mk(ROADV, ROADF, u),","road: mk(ROADV, ROADF, u), tube: mk(ROADV, '#define TUNNEL\\n' + ROADF, u),")])
