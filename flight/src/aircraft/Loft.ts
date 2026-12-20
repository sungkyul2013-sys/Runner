import * as THREE from 'three';

/**
 * Control-cage lofting for detailed airframes.
 *
 * A body is described by stations along its length. Each station is a half cross-section given by
 * K control points running from the top centreline, down the right side, to the bottom centreline.
 * Every control point carries a crease weight (0 = smooth, 1 = sharp edge such as a chine), so one
 * cage can hold a rounded canopy deck, knife-edge chines and a flat weapons-bay belly at once.
 * Control points are interpolated along the body with monotone cubics (no overshoot between stations)
 * and around the section with Hermite splines; normals come from the analytic surface tangents, so
 * curved skin shades without facets while creases stay crisp.
 */
export interface Station { d: number; p: number[]; c?: number[] }

export interface LoftOpts {
  /** samples per segment between consecutive control points (K - 1 entries) */
  seg: number[];
  /** default crease weight per control point (K entries) */
  crease: number[];
  /** ring spacing along the body (m) and a finer spacing used within `fineTo` metres of the nose */
  step: number; fine?: number; fineTo?: number;
  /** body z of d = 0 (nose tip) */
  z0: number;
  /** close the tail end with a cap */
  capEnd?: boolean;
}

export interface LoftResult {
  geo: THREE.BufferGeometry;
  /** arc length from the top centreline to control point k at body distance d */
  sAt: (d: number, k: number) => number;
  /** interpolated control point k at d */
  pAt: (d: number, k: number) => [number, number];
  /** largest half-perimeter (m): the v texture scale */
  H: number;
  L: number;
  /** y of the upper/lower skin at half-width x and body distance d (searches the sampled ring) */
  upperY: (d: number, x: number) => number;
  lowerY: (d: number, x: number) => number;
  /** outermost half-width at d */
  halfWidth: (d: number) => number;
}

/** Monotone cubic (Fritsch–Carlson) interpolant through (xs, ys). */
export function monotone(xs: number[], ys: number[]) {
  const n = xs.length;
  if (n === 1) return () => ys[0];
  const dl: number[] = [], m: number[] = [];
  for (let i = 0; i < n - 1; i++) dl[i] = (ys[i + 1] - ys[i]) / Math.max(1e-9, xs[i + 1] - xs[i]);
  m[0] = dl[0]; m[n - 1] = dl[n - 2];
  for (let i = 1; i < n - 1; i++) m[i] = dl[i - 1] * dl[i] <= 0 ? 0 : (dl[i - 1] + dl[i]) / 2;
  for (let i = 0; i < n - 1; i++) {
    if (dl[i] === 0) { m[i] = 0; m[i + 1] = 0; continue; }
    const a = m[i] / dl[i], b = m[i + 1] / dl[i], s = a * a + b * b;
    if (s > 9) { const t = 3 / Math.sqrt(s); m[i] = t * a * dl[i]; m[i + 1] = t * b * dl[i]; }
  }
  return (x: number) => {
    if (x <= xs[0]) return ys[0];
    if (x >= xs[n - 1]) return ys[n - 1];
    let i = 0;
    while (i < n - 2 && x > xs[i + 1]) i++;
    const h = xs[i + 1] - xs[i], t = (x - xs[i]) / h, t2 = t * t, t3 = t2 * t;
    return (2 * t3 - 3 * t2 + 1) * ys[i] + (t3 - 2 * t2 + t) * h * m[i] + (-2 * t3 + 3 * t2) * ys[i + 1] + (t3 - t2) * h * m[i + 1];
  };
}

/** Sample a half section: returns positions (x, y), unit tangents and arc lengths per sample; segments are kept separate (duplicated joints). */
function sampleSection(px: number[], py: number[], c: number[], seg: number[], out: { x: number[]; y: number[]; tx: number[]; ty: number[]; s: number[]; sk: number[] }) {
  const K = px.length;
  out.x.length = out.y.length = out.tx.length = out.ty.length = out.s.length = 0;
  out.sk.length = 0;
  // smooth tangent directions (mirror symmetry forces horizontal tangents on the centreline)
  const sx: number[] = [], sy: number[] = [];
  for (let i = 0; i < K; i++) {
    let dx: number, dy: number;
    if (i === 0) { dx = 1; dy = 0; } else if (i === K - 1) { dx = -1; dy = 0; } else {
      // chord-weighted Catmull-Rom direction
      const ax = px[i] - px[i - 1], ay = py[i] - py[i - 1], bx = px[i + 1] - px[i], by = py[i + 1] - py[i];
      const la = Math.hypot(ax, ay) || 1e-9, lb = Math.hypot(bx, by) || 1e-9;
      dx = ax / la + bx / lb; dy = ay / la + by / lb;
    }
    const l = Math.hypot(dx, dy) || 1;
    sx.push(dx / l); sy.push(dy / l);
  }
  let s = 0;
  for (let i = 0; i < K - 1; i++) {
    const x0 = px[i], y0 = py[i], x1 = px[i + 1], y1 = py[i + 1];
    const L = Math.hypot(x1 - x0, y1 - y0);
    const ux = L > 1e-9 ? (x1 - x0) / L : sx[i], uy = L > 1e-9 ? (y1 - y0) / L : sy[i];
    // blend smooth and one-sided (sharp) directions by crease weight
    let t0x = sx[i] + (ux - sx[i]) * c[i], t0y = sy[i] + (uy - sy[i]) * c[i];
    let t1x = sx[i + 1] + (ux - sx[i + 1]) * c[i + 1], t1y = sy[i + 1] + (uy - sy[i + 1]) * c[i + 1];
    const l0 = Math.hypot(t0x, t0y) || 1, l1 = Math.hypot(t1x, t1y) || 1;
    t0x = (t0x / l0) * L; t0y = (t0y / l0) * L; t1x = (t1x / l1) * L; t1y = (t1y / l1) * L;
    const n = seg[i];
    let lx = x0, ly = y0;
    out.sk.push(s);
    for (let j = 0; j <= n; j++) {
      const t = j / n, t2 = t * t, t3 = t2 * t;
      const h00 = 2 * t3 - 3 * t2 + 1, h10 = t3 - 2 * t2 + t, h01 = -2 * t3 + 3 * t2, h11 = t3 - t2;
      const x = h00 * x0 + h10 * t0x + h01 * x1 + h11 * t1x;
      const y = h00 * y0 + h10 * t0y + h01 * y1 + h11 * t1y;
      const d00 = 6 * t2 - 6 * t, d10 = 3 * t2 - 4 * t + 1, d01 = -6 * t2 + 6 * t, d11 = 3 * t2 - 2 * t;
      let tx = d00 * x0 + d10 * t0x + d01 * x1 + d11 * t1x, ty = d00 * y0 + d10 * t0y + d01 * y1 + d11 * t1y;
      const tl = Math.hypot(tx, ty);
      if (tl < 1e-9) { tx = ux; ty = uy; } else { tx /= tl; ty /= tl; }
      if (j > 0) s += Math.hypot(x - lx, y - ly);
      lx = x; ly = y;
      out.x.push(x); out.y.push(y); out.tx.push(tx); out.ty.push(ty); out.s.push(s);
    }
  }
  out.sk.push(s);
}

export function loftBody(stations: Station[], o: LoftOpts): LoftResult {
  const st = [...stations].sort((a, b) => a.d - b.d);
  const K = st[0].p.length / 2;
  const ds = st.map((s) => s.d);
  const fx: ((d: number) => number)[] = [], fy: ((d: number) => number)[] = [], fc: ((d: number) => number)[] = [];
  for (let k = 0; k < K; k++) {
    fx.push(monotone(ds, st.map((s) => s.p[k * 2])));
    fy.push(monotone(ds, st.map((s) => s.p[k * 2 + 1])));
    const cs = st.map((s) => (s.c ? s.c[k] : o.crease[k]));
    // crease weights blend linearly (they are not shapes)
    fc.push((d: number) => {
      if (d <= ds[0]) return cs[0];
      for (let i = 0; i < ds.length - 1; i++) if (d <= ds[i + 1]) return cs[i] + (cs[i + 1] - cs[i]) * ((d - ds[i]) / Math.max(1e-9, ds[i + 1] - ds[i]));
      return cs[cs.length - 1];
    });
  }
  const L = ds[ds.length - 1] - ds[0];
  const pAt = (d: number, k: number): [number, number] => [Math.max(0, fx[k](d)), fy[k](d)];
  // ring positions: fine near the nose, every station exactly
  const rings: number[] = [];
  const fine = o.fine ?? o.step * 0.4, fineTo = o.fineTo ?? 0;
  for (let d = ds[0]; d < ds[ds.length - 1] - 1e-6;) {
    rings.push(d);
    let stp = d < ds[0] + fineTo ? fine : o.step;
    // stay on stations: do not jump over one
    const next = ds.find((x) => x > d + 1e-6);
    if (next !== undefined && d + stp > next - stp * 0.35) stp = next - d;
    d += Math.max(1e-4, stp);
  }
  rings.push(ds[ds.length - 1]);
  const NR = rings.length;
  const smp = { x: [] as number[], y: [] as number[], tx: [] as number[], ty: [] as number[], s: [] as number[], sk: [] as number[] };
  const ringX: Float32Array[] = [], ringY: Float32Array[] = [], ringTX: Float32Array[] = [], ringTY: Float32Array[] = [], ringS: Float32Array[] = [], ringSK: Float32Array[] = [];
  let M = 0, H = 0;
  const px: number[] = [], py: number[] = [], pc: number[] = [];
  for (const d of rings) {
    px.length = py.length = pc.length = 0;
    for (let k = 0; k < K; k++) { const p = pAt(d, k); px.push(p[0]); py.push(p[1]); pc.push(Math.min(1, Math.max(0, fc[k](d)))); }
    // the centreline points must sit on x = 0
    px[0] = 0; px[K - 1] = 0;
    sampleSection(px, py, pc, o.seg, smp);
    M = smp.x.length;
    ringX.push(Float32Array.from(smp.x)); ringY.push(Float32Array.from(smp.y));
    ringTX.push(Float32Array.from(smp.tx)); ringTY.push(Float32Array.from(smp.ty));
    ringS.push(Float32Array.from(smp.s)); ringSK.push(Float32Array.from(smp.sk));
    H = Math.max(H, smp.s[smp.s.length - 1]);
  }
  // segment start indices inside a ring
  const segStart: number[] = [];
  { let a = 0; for (let i = 0; i < K - 1; i++) { segStart.push(a); a += o.seg[i] + 1; } }

  const pos: number[] = [], nor: number[] = [], uv: number[] = [], idx: number[] = [];
  const vRight = (s: number) => 0.5 - s / (2 * H) * 0.98;
  const vLeft = (s: number) => 0.5 + s / (2 * H) * 0.98;
  for (const side of [1, -1]) {
    const base = pos.length / 3;
    for (let r = 0; r < NR; r++) {
      const d = rings[r], z = o.z0 + d;
      const rp = Math.max(0, r - 1), rn = Math.min(NR - 1, r + 1);
      const dd = rings[rn] - rings[rp] || 1e-6;
      for (let i = 0; i < M; i++) {
        const x = ringX[r][i], y = ringY[r][i];
        pos.push(side * x, y, z);
        // tangent along the body
        const ax = (ringX[rn][i] - ringX[rp][i]) / dd, ay = (ringY[rn][i] - ringY[rp][i]) / dd;
        // tangent around the section (right side runs top → bottom)
        const bx = ringTX[r][i], by = ringTY[r][i];
        // n = (ax, ay, 1) × (bx, by, 0)
        let nx = -by, ny = bx, nz = ax * by - ay * bx;
        const l = Math.hypot(nx, ny, nz);
        if (l < 1e-9) { nx = 0; ny = 0; nz = -1; } else { nx /= l; ny /= l; nz /= l; }
        // nose tip ring: point forward
        if (r === 0 && ringS[0][M - 1] < 1e-3) { nx = 0; ny = 0; nz = -1; }
        nor.push(side * nx, ny, nz);
        uv.push(d / L, side > 0 ? vRight(ringS[r][i]) : vLeft(ringS[r][i]));
      }
    }
    for (let r = 0; r < NR - 1; r++) {
      for (let sgi = 0; sgi < K - 1; sgi++) {
        const s0 = segStart[sgi];
        for (let j = 0; j < o.seg[sgi]; j++) {
          const a = base + r * M + s0 + j, b = a + 1, c = a + M, e = c + 1;
          // counter-clockwise seen from outside (right side: a → c runs aft, a → b runs down the section)
          if (side > 0) idx.push(a, c, b, b, c, e); else idx.push(a, b, c, b, e, c);
        }
      }
    }
  }
  // nose cap (in case the first ring has some size) and tail cap
  const cap = (r: number, front: boolean) => {
    const d = rings[r], z = o.z0 + d;
    let cy = 0;
    for (let i = 0; i < M; i++) cy += ringY[r][i] / M;
    const base = pos.length / 3;
    pos.push(0, cy, z); nor.push(0, 0, front ? -1 : 1); uv.push(d / L, 0.5);
    for (const side of [1, -1]) for (let i = 0; i < M; i++) { pos.push(side * ringX[r][i], ringY[r][i], z); nor.push(0, 0, front ? -1 : 1); uv.push(d / L, 0.5); }
    for (const side of [0, 1]) for (let i = 0; i < M - 1; i++) {
      const a = base + 1 + side * M + i, b = a + 1;
      const flip = (side === 0) !== front;
      if (flip) idx.push(base, b, a); else idx.push(base, a, b);
    }
  };
  if (ringS[0][M - 1] > 1e-3) cap(0, true);
  if (o.capEnd !== false) cap(NR - 1, false);

  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  geo.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
  geo.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  geo.setIndex(idx);
  geo.computeBoundingSphere();

  const ringAt = (d: number) => {
    let r = 0;
    while (r < NR - 2 && rings[r + 1] < d) r++;
    const t = Math.min(1, Math.max(0, (d - rings[r]) / Math.max(1e-9, rings[r + 1] - rings[r])));
    return { r, t };
  };
  const sAt = (d: number, k: number) => {
    const { r, t } = ringAt(d);
    const a = ringSK[r][k], b = ringSK[Math.min(NR - 1, r + 1)][k];
    return a + (b - a) * t;
  };
  const surfY = (d: number, x: number, upper: boolean) => {
    const { r, t } = ringAt(d);
    let best = upper ? -1e9 : 1e9;
    for (const rr of [r, Math.min(NR - 1, r + 1)]) {
      let yv = upper ? -1e9 : 1e9;
      const X = ringX[rr], Y = ringY[rr];
      for (let i = 0; i < M - 1; i++) {
        const xa = X[i], xb = X[i + 1];
        if ((x - xa) * (x - xb) > 0 || xa === xb) continue;
        const y = Y[i] + (Y[i + 1] - Y[i]) * ((x - xa) / (xb - xa));
        yv = upper ? Math.max(yv, y) : Math.min(yv, y);
      }
      if (rr === r) best = yv; else if (Math.abs(yv) < 1e8 && Math.abs(best) < 1e8) best = best + (yv - best) * t;
    }
    return best;
  };
  const halfWidth = (d: number) => {
    const { r } = ringAt(d);
    let w = 0;
    for (let i = 0; i < M; i++) w = Math.max(w, ringX[r][i]);
    return w;
  };
  return { geo, sAt, pAt, H, L, upperY: (d, x) => surfY(d, x, true), lowerY: (d, x) => surfY(d, x, false), halfWidth };
}

/* ------------------------------------------------------------------------------------------ */

export interface WingStation { x: number; dLE: number; dTE: number; y: number; t: number; tw?: number }

/**
 * Thin lifting surface from span stations (piecewise-linear planform with kinks). The airfoil has a
 * small leading-edge radius and a sharp trailing edge. The chord range [c0, c1] and span range
 * [s0, s1] (in station-index space, fractional) select a piece, so control surfaces and the fixed
 * part are cut from one definition and match exactly.
 * Body axes: d runs aft, so the leading edge is at the smaller d.
 */
export function airfoilHalf(c: number, t: number) {
  // NACA 64A-like thickness: modest LE radius, max thickness near 40 %, sharp TE
  const x = Math.min(1, Math.max(0, c));
  const yt = 5 * t * (0.2969 * Math.sqrt(x) - 0.126 * x - 0.3516 * x * x + 0.2843 * x * x * x - 0.1036 * x * x * x * x);
  return Math.max(yt, 0.0004);
}

/**
 * uv layout of planform pieces ("unwrapped airfoil"): u runs around the profile — upper surface from
 * the trailing edge (u = 0) to the leading edge (u = 0.5), lower surface from the leading edge to the
 * trailing edge (u = 1) — so the leading edge is seamless; v is the span coordinate mapped through
 * `uvSpan` (station x range) to 0..1. Control surfaces cut from the same planform share the layout.
 */
export interface SurfOpts { z0: number; mirror?: boolean; camber?: number; ns?: number; nc?: number; capRoot?: boolean; capTip?: boolean; vertical?: boolean; uvSpan?: [number, number] }

/** Interpolate the planform at fractional station index u. */
export function wingAt(W: WingStation[], u: number) {
  const i = Math.min(W.length - 2, Math.max(0, Math.floor(u)));
  const f = Math.min(1, Math.max(0, u - i));
  const a = W[i], b = W[i + 1];
  const lerp = (p: number, q: number) => p + (q - p) * f;
  return { x: lerp(a.x, b.x), dLE: lerp(a.dLE, b.dLE), dTE: lerp(a.dTE, b.dTE), y: lerp(a.y, b.y), t: lerp(a.t, b.t), tw: lerp(a.tw ?? 0, b.tw ?? 0) };
}

/**
 * Build a piece of a planform surface. Points are generated in (span, chord, thickness) space then
 * mapped through `place` (defaults to a horizontal wing: x = span, y = height, z = chord).
 */
export function planformPiece(W: WingStation[], u0: number, u1: number, c0: number, c1: number, o: SurfOpts, place?: (x: number, y: number, d: number) => THREE.Vector3) {
  const ns = o.ns ?? Math.max(2, Math.ceil((u1 - u0) * 10)), nc = o.nc ?? 16;
  const cam = o.camber ?? 0;
  const prof: [number, number][] = [];
  // cosine spacing in chord, upper surface TE→LE then lower LE→TE
  const cs: number[] = [];
  for (let i = 0; i <= nc; i++) cs.push(c0 + (c1 - c0) * (0.5 - 0.5 * Math.cos((i / nc) * Math.PI)));
  for (let i = nc; i >= 0; i--) prof.push([cs[i], 1]);
  // a piece cut behind the leading edge (control surface) keeps its front face: start the lower side at c0 too
  for (let i = c0 > 0.001 ? 0 : 1; i <= nc; i++) prof.push([cs[i], -1]);
  const P = prof.length;
  const pl = place ?? ((x: number, y: number, d: number) => new THREE.Vector3(x, y, o.z0 + d));
  const pos: number[] = [], uvs: number[] = [], idx: number[] = [];
  const vOf = (x: number) => (o.uvSpan ? (x - o.uvSpan[0]) / (o.uvSpan[1] - o.uvSpan[0]) : x);
  for (let j = 0; j <= ns; j++) {
    const u = u0 + ((u1 - u0) * j) / ns;
    const w = wingAt(W, u);
    const ch = w.dTE - w.dLE;
    for (let i = 0; i < P; i++) {
      const [c, sgn] = prof[i];
      const th = sgn * airfoilHalf(c, w.t) * ch + cam * 4 * c * (1 - c) * ch;
      // twist about the quarter chord (washout)
      const tw = (w.tw ?? 0) * (c - 0.25) * ch;
      const v = pl(w.x, w.y + th - tw, w.dLE + c * ch);
      pos.push(v.x, v.y, v.z);
      uvs.push(sgn > 0 ? 0.5 - 0.5 * c : 0.5 + 0.5 * c, vOf(w.x));
    }
  }
  for (let j = 0; j < ns; j++) for (let i = 0; i < P - 1; i++) {
    const a = j * P + i, b = a + 1, c = a + P, d = c + 1;
    idx.push(a, c, b, b, c, d);
  }
  // trailing-edge closure (between first and last profile point) when the piece reaches the TE / starts mid-chord
  for (let j = 0; j < ns; j++) {
    const a = j * P + (P - 1), b = j * P, c = a + P, d = b + P;
    idx.push(a, c, b, b, c, d);
  }
  const capRing = (j: number, flip: boolean) => {
    // fan around the profile centroid on its own vertices (flat shading, a crisp tip edge, no uv smear)
    const base = pos.length / 3;
    let cx = 0, cy = 0, cz = 0;
    for (let i = 0; i < P; i++) { cx += pos[(j * P + i) * 3]; cy += pos[(j * P + i) * 3 + 1]; cz += pos[(j * P + i) * 3 + 2]; }
    const v = uvs[(j * P) * 2 + 1];
    pos.push(cx / P, cy / P, cz / P); uvs.push(0.5, v);
    for (let i = 0; i < P; i++) { pos.push(pos[(j * P + i) * 3], pos[(j * P + i) * 3 + 1], pos[(j * P + i) * 3 + 2]); uvs.push(0.5, v); }
    for (let i = 0; i < P; i++) {
      const a = base + 1 + i, b = base + 1 + ((i + 1) % P);
      if (flip) idx.push(base, b, a); else idx.push(base, a, b);
    }
  };
  if (o.capRoot) capRing(0, false);
  if (o.capTip !== false) capRing(ns, true);
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
  g.setIndex(idx);
  // orientation: make sure faces point outward (place() may mirror)
  g.computeVertexNormals();
  const n = g.getAttribute('normal'), p = g.getAttribute('position');
  // the first upper-surface sample of the middle span ring must face "up" in the profile sense
  const mid = Math.floor(ns / 2) * P + Math.floor(nc / 2);
  const midL = Math.floor(ns / 2) * P + P - 1 - Math.floor(nc / 2);
  const up = new THREE.Vector3(p.getX(mid) - p.getX(midL), p.getY(mid) - p.getY(midL), p.getZ(mid) - p.getZ(midL));
  if (up.dot(new THREE.Vector3(n.getX(mid), n.getY(mid), n.getZ(mid))) < 0) {
    const ix = g.getIndex()!;
    for (let k = 0; k < ix.count; k += 3) { const t = ix.getX(k + 1); ix.setX(k + 1, ix.getX(k + 2)); ix.setX(k + 2, t); }
    g.computeVertexNormals();
  }
  return g;
}

/* ------------------------------------------------------------------------------------------ */

/** A rounded quadrilateral duct section: corners (x, y) top-inner, top-outer, bottom-outer, bottom-inner. */
export interface DuctSec { d: number; q: [number, number][]; r: number; rake?: [number, number] }

function quadRing(q: [number, number][], r: number, n: number) {
  // perimeter sampling with rounded corners: each corner gets an arc, edges straight
  const pts: [number, number][] = [];
  const C = q.length;
  for (let i = 0; i < C; i++) {
    const p0 = q[(i + C - 1) % C], p1 = q[i], p2 = q[(i + 1) % C];
    const ax = p0[0] - p1[0], ay = p0[1] - p1[1], bx = p2[0] - p1[0], by = p2[1] - p1[1];
    const la = Math.hypot(ax, ay), lb = Math.hypot(bx, by);
    const rr = Math.min(r, la * 0.45, lb * 0.45);
    const sx = p1[0] + (ax / la) * rr, sy = p1[1] + (ay / la) * rr;
    const ex = p1[0] + (bx / lb) * rr, ey = p1[1] + (by / lb) * rr;
    // quadratic Bézier corner (control point at the corner)
    for (let j = 0; j < n; j++) {
      const t = j / (n - 1), u = 1 - t;
      pts.push([u * u * sx + 2 * u * t * p1[0] + t * t * ex, u * u * sy + 2 * u * t * p1[1] + t * t * ey]);
    }
  }
  return pts;
}

/**
 * Intake / duct shell: outer skin, rounded lip and dark inner duct from lofted quad sections.
 * `side` mirrors to the left. Returns separate geometries so the inner duct can use a dark material.
 */
export function ductShell(secs: DuctSec[], wall: number, z0: number, side: number, innerLen: number) {
  const n = 7;
  const P = quadRing(secs[0].q, secs[0].r, n).length;
  const mk = (inset: number, list: DuctSec[], dOff: number) => list.map((s, si) => {
    // inset the quad toward its centroid
    const cx = s.q.reduce((a, p) => a + p[0], 0) / 4, cy = s.q.reduce((a, p) => a + p[1], 0) / 4;
    const q = s.q.map(([x, y]) => {
      const dx = x - cx, dy = y - cy, l = Math.hypot(dx, dy) || 1;
      return [x - (dx / l) * inset * 1.25, y - (dy / l) * inset * 1.25] as [number, number];
    });
    const ring = quadRing(q, Math.max(0.01, s.r - inset), n);
    return ring.map(([x, y]) => {
      // raked lip: the front section's d varies across the face
      const rk = si === 0 && s.rake ? s.rake : [0, 0];
      return new THREE.Vector3(side * x, y, z0 + s.d + dOff + rk[0] * (x - cx) + rk[1] * (y - cy));
    });
  });
  const loftRings = (rings: THREE.Vector3[][], inward: boolean) => {
    const pos: number[] = [], uv: number[] = [], idx: number[] = [];
    rings.forEach((ring, j) => ring.forEach((v, i) => { pos.push(v.x, v.y, v.z); uv.push(i / P, j / (rings.length - 1)); }));
    for (let j = 0; j < rings.length - 1; j++) for (let i = 0; i < P; i++) {
      const a = j * P + i, b = j * P + ((i + 1) % P), c = a + P, d = b + P;
      const fwd = (side > 0) !== inward;
      if (fwd) idx.push(a, c, b, b, c, d); else idx.push(a, b, c, b, d, c);
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
    g.setIndex(idx);
    g.computeVertexNormals();
    return g;
  };
  const outerR = mk(0, secs, 0);
  const innerSecs: DuctSec[] = [secs[0], { ...secs[0], d: secs[0].d + innerLen * 0.35 }, { ...secs[0], d: secs[0].d + innerLen, q: secs[0].q.map(([x, y], i) => [x + (i === 1 || i === 2 ? -0.12 : 0.02), y + (i < 2 ? -0.06 : 0.06)] as [number, number]) }];
  const innerR = mk(wall, innerSecs, 0);
  const outer = loftRings(outerR, false);
  const inner = loftRings(innerR, true);
  // lip: a short torus-like strip joining the outer and inner front rings, bulging forward
  const lipRings: THREE.Vector3[][] = [];
  for (let k = 0; k <= 4; k++) {
    const t = k / 4, bulge = Math.sin(t * Math.PI) * wall * 0.6;
    lipRings.push(outerR[0].map((v, i) => v.clone().lerp(innerR[0][i], t).add(new THREE.Vector3(0, 0, -bulge))));
  }
  const lip = loftRings(lipRings, true); // runs outer → inner ring, so it faces forward
  // engine face (dark disc at the end of the inner duct)
  const last = innerR[innerR.length - 1];
  const c = last.reduce((a, v) => a.add(v), new THREE.Vector3()).multiplyScalar(1 / last.length);
  const fpos: number[] = [c.x, c.y, c.z], fidx: number[] = [];
  last.forEach((v) => fpos.push(v.x, v.y, v.z));
  for (let i = 0; i < P; i++) { const a = 1 + i, b = 1 + ((i + 1) % P); if (side > 0) fidx.push(0, a, b); else fidx.push(0, b, a); }
  const face = new THREE.BufferGeometry();
  face.setAttribute('position', new THREE.Float32BufferAttribute(fpos, 3));
  face.setIndex(fidx); face.computeVertexNormals();
  return { outer, inner, lip, face };
}
