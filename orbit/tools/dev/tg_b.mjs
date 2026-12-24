// world/build.ts
var CH = 1024;
var SPEC = [[4, 2, 3.5, 1.6], [4, 2, 3.4, 0.9], [4, 2, 3.3, 0.7], [2, 2, 3.25, 0.6], [2, 1, 3.1, 0.5], [2, 1, 2.7, 0.3], [1, 1, 4.4, 0.3]];
var halfW = (c, one) => {
  const s = SPEC[c];
  return (one ? s[1] : s[0]) * s[2] / 2 + s[3];
};
var WALK = [0, 0, 2.6, 2.4, 1.9, 0, 0];
var hsh = (a, b) => {
  let h = a * 374761393 + b * 668265263 | 0;
  h = Math.imul(h ^ h >>> 13, 1274126177);
  return ((h ^ h >>> 16) >>> 0) / 4294967296;
};
var HG = class {
  constructor(a, n = 67) {
    this.a = a;
    this.n = n;
  }
  at(x, z) {
    const u = Math.min(this.n - 3, Math.max(1, (x + 512) / 32)), v = Math.min(this.n - 3, Math.max(1, (z + 512) / 32)), i = Math.floor(u), j = Math.floor(v), f = u - i, t = v - j, n = this.n, h = this.a;
    let r = 0;
    const a0 = f * (-0.5 + f * (1 - 0.5 * f)), a1 = 1 + f * f * (-2.5 + 1.5 * f), a2 = f * (0.5 + f * (2 - 1.5 * f)), a3 = f * f * (-0.5 + 0.5 * f), b = [t * (-0.5 + t * (1 - 0.5 * t)), 1 + t * t * (-2.5 + 1.5 * t), t * (0.5 + t * (2 - 1.5 * t)), t * t * (-0.5 + 0.5 * t)];
    for (let q = 0; q < 4; q++) {
      const o = (j - 1 + q) * n + i;
      r += b[q] * (a0 * h[o - 1] + a1 * h[o] + a2 * h[o + 1] + a3 * h[o + 2]);
    }
    return r;
  }
};
function ear(p, o, n, out, base) {
  const v = Array.from({ length: n }, (_, i) => i);
  let g = 0;
  const X = (i) => p[(o + v[(i + v.length) % v.length]) * 2], Z = (i) => p[(o + v[(i + v.length) % v.length]) * 2 + 1];
  while (v.length > 3 && g++ < 900) {
    let ok = false;
    for (let i = 0; i < v.length; i++) {
      const ax = X(i - 1), az = Z(i - 1), bx = X(i), bz = Z(i), cx = X(i + 1), cz = Z(i + 1), cr = (bx - ax) * (cz - az) - (cx - ax) * (bz - az);
      if (cr <= 0) {
        if (cr === 0) {
          v.splice(i, 1);
          ok = true;
          break;
        }
        continue;
      }
      let hit = false;
      for (let k = 0; k < v.length; k++) {
        if (k === i || k === (i + 1) % v.length || k === (i - 1 + v.length) % v.length) continue;
        const px = X(k), pz = Z(k);
        if ((bx - ax) * (pz - az) - (px - ax) * (bz - az) >= 0 && (cx - bx) * (pz - bz) - (px - bx) * (cz - bz) >= 0 && (ax - cx) * (pz - cz) - (px - cx) * (az - cz) >= 0) {
          hit = true;
          break;
        }
      }
      if (hit) continue;
      out.push(base + v[(i - 1 + v.length) % v.length], base + v[(i + 1) % v.length], base + v[i]);
      v.splice(i, 1);
      ok = true;
      break;
    }
    if (!ok) break;
  }
  if (v.length === 3) out.push(base + v[0], base + v[2], base + v[1]);
}
var C16 = (v) => v < 0 ? 0 : v > 65535 ? 65535 : v;
var H8 = (v) => 2.2 * Math.exp(v * 0.0212);
var BLEND = 12;
var Lots = class {
  constructor(C, k, g) {
    this.A = new Float32Array(134 * 134);
    this.B = new Float32Array(134 * 134);
    this.W = new Float32Array(134 * 134);
    const cx = k & 7, cz = k >> 3, ox = cx * CH, oz = cz * CH, N = 134;
    for (let b = -1; b <= 1; b++) for (let a = -1; a <= 1; a++) {
      if (cx + a < 0 || cx + a > 7 || cz + b < 0 || cz + b > 7) continue;
      for (const id of C.byCh[(cz + b) * 8 + cx + a]) {
        const e = C.edges[id];
        if (e.f) continue;
        let far = true;
        for (let i = 0; i < e.x.length && far; i++) {
          const x = e.x[i] - ox, z = e.z[i] - oz;
          if (x > -60 && x < CH + 60 && z > -60 && z < CH + 60) far = false;
        }
        if (far) continue;
        const l = line(e, ox, oz, g), w = halfW(e.c, e.one) + (e.link ? 0 : WALK[e.c]) + 0.5, R = w + BLEND;
        for (let q = 0; q < l.x.length - 1; q++) {
          const ax = l.x[q], az = l.z[q], dx = l.x[q + 1] - ax, dz = l.z[q + 1] - az, l2 = dx * dx + dz * dz + 1e-9, i0 = Math.max(0, Math.ceil((Math.min(ax, ax + dx) - R + 20) / 8)), i1 = Math.min(N - 1, Math.floor((Math.max(ax, ax + dx) + R + 20) / 8)), j0 = Math.max(0, Math.ceil((Math.min(az, az + dz) - R + 20) / 8)), j1 = Math.min(N - 1, Math.floor((Math.max(az, az + dz) + R + 20) / 8));
          for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) {
            const px = i * 8 - 20 - ax, pz = j * 8 - 20 - az, t = Math.max(0, Math.min(1, (px * dx + pz * dz) / l2)), d = Math.hypot(px - dx * t, pz - dz * t);
            if (d > R) continue;
            const a2 = d < w ? 1 : 1 - (d - w) / BLEND, a22 = (d < w ? 1e4 : a2 * a2 * a2 * a2) * (7 - e.c), n = j * N + i;
            if (a2 > this.A[n]) this.A[n] = a2;
            this.B[n] += (l.y[q] + (l.y[q + 1] - l.y[q]) * t) * a22;
            this.W[n] += a22;
          }
        }
      }
    }
  }
  /** street height and how much it counts at a point */
  at(x, z) {
    const u = Math.max(0, Math.min(132.99, (x + 20) / 8)), v = Math.max(0, Math.min(132.99, (z + 20) / 8)), i = Math.floor(u), j = Math.floor(v), f = u - i, t = v - j;
    let a = 0, b = 0, w = 0;
    for (const [q, r, m] of [[0, 0, (1 - f) * (1 - t)], [1, 0, f * (1 - t)], [0, 1, (1 - f) * t], [1, 1, f * t]]) {
      const n = (j + r) * 134 + i + q;
      a += this.A[n] * m;
      b += this.B[n] * m;
      w += this.W[n] * m;
    }
    return [w > 1e-6 ? b / w : 0, a];
  }
};
var Mask = class {
  constructor(C, k) {
    this.m = new Uint16Array(1056 * 1056);
    this.two = new Uint8Array(1056 * 1056);
    const cx = k & 7, cz = k >> 3, ox = cx * CH - 16, oz = cz * CH - 16, N = 1056;
    for (let b = -1; b <= 1; b++) for (let a = -1; a <= 1; a++) {
      if (cx + a < 0 || cx + a > 7 || cz + b < 0 || cz + b > 7) continue;
      for (const id of C.byCh[(cz + b) * 8 + cx + a]) {
        const e = C.edges[id];
        if (e.f) continue;
        const w = halfW(e.c, e.one);
        for (let q = 0; q < e.x.length - 1; q++) {
          const ax = e.x[q] - ox, az = e.z[q] - oz, dx = e.x[q + 1] - ox - ax, dz = e.z[q + 1] - oz - az, l2 = dx * dx + dz * dz + 1e-9, i0 = Math.max(0, Math.floor(Math.min(ax, ax + dx) - w)), i1 = Math.min(N - 1, Math.ceil(Math.max(ax, ax + dx) + w)), j0 = Math.max(0, Math.floor(Math.min(az, az + dz) - w)), j1 = Math.min(N - 1, Math.ceil(Math.max(az, az + dz) + w));
          if (i0 > i1 || j0 > j1) continue;
          const L = Math.sqrt(l2), ux = dx / L, uz = dz / L;
          for (let j = j0; j <= j1; j++) {
            const pz = j + 0.5 - az;
            let x0 = i0, x1 = i1;
            if (Math.abs(uz) > 0.02) {
              const p = (pz * ux - w) / uz, r = (pz * ux + w) / uz;
              x0 = Math.max(i0, Math.floor(ax + Math.min(p, r) - 0.5));
              x1 = Math.min(i1, Math.ceil(ax + Math.max(p, r) - 0.5));
            }
            for (let i = x0; i <= x1; i++) {
              const px = i + 0.5 - ax, t = Math.max(0, Math.min(1, (px * dx + pz * dz) / l2)), u = px - dx * t, v = pz - dz * t;
              if (u * u + v * v > w * w) continue;
              const n = j * N + i, c = this.m[n];
              if (!c) this.m[n] = id + 1;
              else if (c !== id + 1) this.two[n] = 1;
            }
          }
        }
      }
    }
  }
  /** covered by a road other than `own` */
  on(x, z, own = -1) {
    const i = Math.floor(x + 16), j = Math.floor(z + 16);
    if (i < 0 || j < 0 || i >= 1056 || j >= 1056) return false;
    const n = j * 1056 + i, c = this.m[n];
    return c > 0 && (c !== own + 1 || this.two[n] > 0);
  }
};
function buildings(C, k, g, kr) {
  const lots = new Lots(C, k, g);
  const B = C.box, a = B.off[k], b = B.off[k + 1], n = b - a, N = B.N, box = new Uint16Array(n * 8), ob = new Float32Array(n * 7);
  let lo = 1e9, hi = -1e9;
  for (let i = 0; i < n; i++) {
    const j = a + i, d = B.d, xh = d[2 * N + j], x = (d[j] | (xh & 15) << 8) / 4 + 0.125, z = (d[N + j] | xh >> 4 << 8) / 4 + 0.125, hx = d[3 * N + j] / 4, hz = d[4 * N + j] / 4, an = d[5 * N + j] / 256 * Math.PI, h = H8(d[6 * N + j]), st = d[7 * N + j], c = Math.cos(an), s = Math.sin(an);
    let y = g.at(x, z);
    if (hx > 7) for (let q = 0; q < 4; q++) {
      const u = q & 1 ? hx : -hx, w = q & 2 ? hz : -hz;
      y = Math.min(y, g.at(x + u * c - w * s, z + u * s + w * c));
    }
    y -= 0.15;
    {
      let ba = 0, by = 0;
      for (const [u, w] of [[0, 0], [hx, 0], [-hx, 0], [0, hz], [0, -hz]]) {
        const [ry, a2] = lots.at(x + u * c - w * s, z + u * s + w * c);
        if (a2 > ba) {
          ba = a2;
          by = ry;
        }
      }
      if (ba > 0) {
        const t = Math.min(1, ba * 1.6), q = t * t * (3 - 2 * t);
        y += (by + 0.03 - y) * q;
      }
    }
    const seed = Math.floor(hsh(j, C.ci * 97 + C.cj) * 4096), o = i * 8;
    box[o] = x * 64;
    box[o + 1] = z * 64;
    box[o + 2] = Math.max(0, (y + 64) * 8);
    box[o + 3] = h * 16;
    box[o + 4] = hx * 64;
    box[o + 5] = hz * 64;
    box[o + 6] = an / Math.PI * 65535;
    box[o + 7] = st | seed << 4;
    ob.set([x, z, y, h, hx, hz, an], i * 7);
    lo = Math.min(lo, y);
    hi = Math.max(hi, y + h);
  }
  const P = C.poly, pa = P.off[k], pb = P.off[k + 1];
  let nv = 0;
  for (let i = pa; i < pb; i++) nv += P.cnt[i] * 5;
  const pP = new Uint16Array(nv * 8), pI = [];
  let v = 0;
  const po = [], pn = [];
  for (let i = pa; i < pb; i++) {
    const o = P.po[i], m = P.cnt[i], h = H8(P.h[i]), st = P.st[i], seed = Math.floor(hsh(i, C.cj * 89 + C.ci) * 4096);
    let y = 1e9;
    for (let q = 0; q < m; q++) y = Math.min(y, g.at(P.p[(o + q) * 2] / 4, P.p[(o + q) * 2 + 1] / 4));
    y -= 0.15;
    {
      let ba = 0, by = 0;
      for (let q = 0; q < m; q++) {
        const [ry, a2] = lots.at(P.p[(o + q) * 2] / 4, P.p[(o + q) * 2 + 1] / 4);
        if (a2 > ba) {
          ba = a2;
          by = ry;
        }
      }
      if (ba > 0) {
        const t = Math.min(1, ba * 1.6), v2 = t * t * (3 - 2 * t);
        y += (by + 0.03 - y) * v2;
      }
    }
    lo = Math.min(lo, y);
    hi = Math.max(hi, y + h);
    pn.push(m);
    po.push(y, h, st);
    const Y0 = Math.max(0, (y + 64) * 8), Y1 = Y0 + h * 8, code = st | seed << 4;
    const cap = v;
    for (let q = 0; q < m; q++) {
      const x = P.p[(o + q) * 2] / 4, z = P.p[(o + q) * 2 + 1] / 4;
      po.push(x, z);
      pP.set([C16((x + 128) * 48), C16((z + 128) * 48), Y1, h * 16, C16(x * 16 + 8192), C16(z * 16 + 8192), 65535, code], v * 8);
      v++;
    }
    ear(P.p, o, m, pI, cap);
    for (let q = 0; q < m; q++) {
      const r = (q + 1) % m, x0 = P.p[(o + q) * 2] / 4, z0 = P.p[(o + q) * 2 + 1] / 4, x1 = P.p[(o + r) * 2] / 4, z1 = P.p[(o + r) * 2 + 1] / 4, L = Math.hypot(x1 - x0, z1 - z0), an = Math.atan2(-(x1 - x0), z1 - z0), A = (an / (2 * Math.PI) + 1) % 1 * 65e3;
      const w = v;
      for (const [x, z, Y, U] of [[x1, z1, Y0, 0], [x0, z0, Y0, L], [x0, z0, Y1, L], [x1, z1, Y1, 0]]) {
        pP.set([C16((x + 128) * 48), C16((z + 128) * 48), Y, h * 16 + (Y === Y0 ? 32768 : 0), C16(U * 32), C16(L * 32), A, code], v * 8);
        v++;
      }
      pI.push(w, w + 1, w + 2, w, w + 2, w + 3);
    }
  }
  return { box, nBox: n, pP: pP.slice(0, v * 8), pI: new Uint32Array(pI), ob, po: new Float32Array(po), pn: new Uint16Array(pn), lo, hi };
}
function line(e, ox, oz, g) {
  const n = e.x.length, X = [], Z = [], Y = [];
  const px = (i) => e.x[i] - ox, pz = (i) => e.z[i] - oz;
  const main = e.c <= 4;
  for (let i = 0; i < n - 1; i++) {
    const x1 = px(i), z1 = pz(i), x2 = px(i + 1), z2 = pz(i + 1), L = Math.hypot(x2 - x1, z2 - z1), x0 = i ? px(i - 1) : 2 * x1 - x2, z0 = i ? pz(i - 1) : 2 * z1 - z2, x3 = i < n - 2 ? px(i + 2) : 2 * x2 - x1, z3 = i < n - 2 ? pz(i + 2) : 2 * z2 - z1;
    const l0 = Math.hypot(x1 - x0, z1 - z0) || 1, l3 = Math.hypot(x3 - x2, z3 - z2) || 1;
    const c0 = ((x1 - x0) * (x2 - x1) + (z1 - z0) * (z2 - z1)) / (l0 * L || 1), c1 = ((x2 - x1) * (x3 - x2) + (z2 - z1) * (z3 - z2)) / (L * l3 || 1), bend = Math.min(c0, c1) < 0.9992 && Math.min(c0, c1) > 0.3;
    const st = Math.max(1, Math.ceil(L / (bend ? main ? 7 : 6 : e.y ? 24 : 12)));
    const k = Math.min(1, 60 / L);
    const t1x = ((x2 - x1) / L * l0 + (x1 - x0) / l0 * L) / (l0 + L) * L, t1z = ((z2 - z1) / L * l0 + (z1 - z0) / l0 * L) / (l0 + L) * L, t2x = ((x3 - x2) / l3 * L + (x2 - x1) / L * l3) / (l3 + L) * L, t2z = ((z3 - z2) / l3 * L + (z2 - z1) / L * l3) / (l3 + L) * L;
    for (let q = 0; q < st; q++) {
      const t = q / st, a = t * t * (3 - 2 * t), b = t * (1 - t) * (1 - t), c = t * t * (t - 1);
      const u = bend ? 1 : 0, lx = x1 + (x2 - x1) * t, lz = z1 + (z2 - z1) * t, hx = x1 + (x2 - x1) * a + t1x * b + t2x * c, hz = z1 + (z2 - z1) * a + t1z * b + t2z * c;
      X.push(lx + (hx - lx) * u * (k > 0.2 ? 1 : 0));
      Z.push(lz + (hz - lz) * u * (k > 0.2 ? 1 : 0));
      Y.push(e.y ? e.y[i] + (e.y[i + 1] - e.y[i]) * t : 0);
    }
  }
  X.push(px(n - 1));
  Z.push(pz(n - 1));
  Y.push(e.y ? e.y[n - 1] : 0);
  const m = X.length;
  if (!e.y) {
    for (let i = 0; i < m; i++) Y[i] = g.at(X[i], Z[i]);
    for (let r = 0; r < 3; r++) {
      let p = Y[0];
      for (let i = 1; i < m - 1; i++) {
        const c = Y[i];
        Y[i] = 0.25 * p + 0.5 * c + 0.25 * Y[i + 1];
        p = c;
      }
    }
  } else for (let r = 0; r < 2; r++) {
    let p = Y[0];
    for (let i = 1; i < m - 1; i++) {
      const c = Y[i], a = Math.hypot(X[i] - X[i - 1], Z[i] - Z[i - 1]), b = Math.hypot(X[i + 1] - X[i], Z[i + 1] - Z[i]);
      Y[i] = 0.5 * c + 0.5 * (p * b + Y[i + 1] * a) / (a + b || 1);
      p = c;
    }
  }
  return { x: X, z: Z, y: Y };
}
var EMPTY = { rP: new Float32Array(0), rA: new Int16Array(0), rB: new Uint8Array(0), rI: new Uint32Array(0), rMain: 0, eM: new Float32Array(0), eP: new Float32Array(0), pr: new Float32Array(0) };
var CELLS = /* @__PURE__ */ new Map();

// world/flora.ts
var SPEC_T = [
  { H: 14.5, R: 5.6, h0: 3.1, tr: 0.27, env: [[0, 0.22], [0.25, 0.6], [0.55, 0.95], [0.75, 1], [0.92, 0.7], [1, 0.25]], lead: 0.22, up: 0.95, tip: 0.1, bark: 0, n: 250, card: 1.75, cards: 3, wob: 0.1, clump: 0.3 },
  { H: 15, R: 3.7, h0: 2.8, tr: 0.24, env: [[0, 0.6], [0.18, 1], [0.5, 0.82], [0.8, 0.46], [1, 0.05]], lead: 1, up: 0.42, tip: 0.12, bark: 0, n: 230, card: 1.45, cards: 3, wob: 0.05, clump: 0.25 },
  { H: 8, R: 5, h0: 1.9, tr: 0.26, env: [[0, 0.45], [0.3, 0.95], [0.6, 1], [0.85, 0.7], [1, 0.25]], lead: 0.12, up: 0.38, tip: -0.12, bark: 0, n: 210, card: 1.45, cards: 3, wob: 0.16, clump: 0.3 },
  { H: 14, R: 6.6, h0: 2.9, tr: 0.42, env: [[0, 0.55], [0.25, 0.96], [0.55, 1], [0.82, 0.72], [1, 0.2]], lead: 0.35, up: 0.5, tip: 0.1, bark: 0, n: 290, card: 1.85, cards: 3, wob: 0.16, clump: 0.5 },
  { H: 23, R: 3.3, h0: 4.2, tr: 0.24, env: [[0, 0.72], [0.08, 1], [0.45, 0.7], [0.8, 0.32], [1, 0.03]], lead: 1, up: -0.12, tip: 0.18, bark: 0, n: 300, card: 1.7, cards: 2, wob: 0.02, clump: 0.2 },
  { H: 11.5, R: 4.6, h0: 4, tr: 0.24, env: [[0, 0.55], [0.3, 1], [0.6, 0.95], [0.85, 0.7], [1, 0.35]], lead: 0.75, up: 0.1, tip: 0.22, bark: 1, n: 180, card: 1.35, cards: 4, lay: 5, wob: 0.3, clump: 0.35 },
  { H: 13, R: 5.3, h0: 2.6, tr: 0.28, env: [[0, 0.5], [0.25, 0.92], [0.55, 1], [0.82, 0.72], [1, 0.22]], lead: 0.45, up: 0.5, tip: 0.08, bark: 0, n: 260, card: 1.75, cards: 3, wob: 0.14, clump: 0.45 },
  { H: 7, R: 3.9, h0: 1.4, tr: 0.15, env: [[0, 0.4], [0.3, 0.9], [0.6, 1], [0.85, 0.72], [1, 0.28]], lead: 0.15, up: 0.42, tip: -0.08, bark: 0, n: 170, card: 1.35, cards: 3, wob: 0.18, clump: 0.3, lay: 6 }
];
var envAt = (s, t) => {
  const e = s.env;
  for (let i = 1; i < e.length; i++) if (t <= e[i][0]) return e[i - 1][1] + (e[i][1] - e[i - 1][1]) * (t - e[i - 1][0]) / (e[i][0] - e[i - 1][0]);
  return e[e.length - 1][1];
};
var add = (a, b, k = 1) => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k];
var dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
var cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
var nor = (a) => {
  const l = Math.hypot(...a) || 1;
  return [a[0] / l, a[1] / l, a[2] / l];
};
var mix = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
function growTree(sp, seed, lod) {
  const s = SPEC_T[sp];
  let q = seed * 7919 + sp * 104729 + 1;
  const rnd = () => {
    q = q + 1831565813 | 0;
    let t = Math.imul(q ^ q >>> 15, 1 | q);
    t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
    return ((t ^ t >>> 14) >>> 0) / 4294967296;
  };
  const P = [], par = [], dir = [], len = [], w = [], chains = [];
  const node = (p, pa, d) => {
    P.push(p);
    par.push(pa);
    dir.push(d);
    len.push(pa < 0 ? 0 : len[pa] + Math.hypot(p[0] - P[pa][0], p[1] - P[pa][1], p[2] - P[pa][2]));
    w.push(0);
    return P.length - 1;
  };
  const Hc = s.H - s.h0, top = s.h0 + s.lead * Hc * 0.97, nt = Math.ceil(top / 0.7), trunk = [node([0, -0.25, 0], -1, [0, 1, 0])];
  let tx = 0, tz = 0;
  const la = rnd() * 6.28, le = s.wob * 0.35;
  for (let i = 1; i <= nt; i++) {
    tx += (rnd() - 0.5) * s.wob * 0.7 + Math.cos(la) * le * 0.12;
    tz += (rnd() - 0.5) * s.wob * 0.7 + Math.sin(la) * le * 0.12;
    trunk.push(node([tx, top * i / nt, tz], trunk[i - 1], [0, 1, 0]));
  }
  chains.push(trunk);
  const E = [];
  for (let i = 0; i < s.n; i++) {
    let b = [0, 0, 0], bd = -1;
    for (let c = 0; c < 7; c++) {
      let t = rnd();
      if (s.lay) t = (Math.floor(t * s.lay) + 0.5 + (rnd() - 0.5) * 0.42) / s.lay;
      const r = envAt(s, t) * s.R * Math.sqrt(0.1 + 0.9 * rnd()), a = rnd() * 6.2832, p = [Math.cos(a) * r + tx * t, s.h0 + Hc * t * (1 - 0.12 * (r / s.R) ** 2 * (s.up > 0.3 ? 1 : 0)), Math.sin(a) * r + tz * t];
      let d = 1e9;
      for (const e of E) d = Math.min(d, (e[0] - p[0]) ** 2 + (e[1] - p[1]) ** 2 * 1.2 + (e[2] - p[2]) ** 2);
      if (d > bd) {
        bd = d;
        b = p;
      }
    }
    E.push(b);
  }
  E.sort((a, b) => Math.hypot(a[0], a[2]) - Math.hypot(b[0], b[2]));
  for (const e of E) {
    let b = 0, bc = 1e9;
    for (let i = 1; i < P.length; i++) {
      const p = P[i], dh = Math.hypot(e[0] - p[0], e[2] - p[2]), dy = e[1] - p[1], d2 = Math.hypot(dh, dy);
      if (p[1] < s.h0 * 0.72 && i > 2) continue;
      const c = d2 + 0.16 * len[i] + Math.max(0, s.up * dh - dy) * 1.7 + (dh < 0.2 ? 1 : 0);
      if (c < bc) {
        bc = c;
        b = i;
      }
    }
    const a = P[b], d = Math.hypot(e[0] - a[0], e[1] - a[1], e[2] - a[2]) || 0.1, D = nor(add(e, a, -1)), d0 = nor(mix(dir[b], D, 0.62)), d1 = nor(add(D, [0, s.tip, 0], 1.4)), k = Math.max(2, Math.ceil(d / 0.85)), ch = [b];
    let pr = b;
    for (let i = 1; i <= k; i++) {
      const t = i / k, t2 = t * t, t3 = t2 * t, h0 = 2 * t3 - 3 * t2 + 1, h1 = t3 - 2 * t2 + t, h2 = 3 * t2 - 2 * t3, h3 = t3 - t2, j = i < k ? d * 0.035 : 0, p = [0, 1, 2].map((c) => a[c] * h0 + d0[c] * d * h1 + e[c] * h2 + d1[c] * d * h3 + (rnd() - 0.5) * j);
      pr = node(p, pr, nor(add(p, P[pr], -1)));
      ch.push(pr);
    }
    chains.push(ch);
    for (let i = pr; i >= 0; i = par[i]) w[i]++;
  }
  const W = Math.max(...w), rad = (i) => Math.max(7e-3, s.tr * Math.pow(w[i] / W, 0.52)) * (P[i][1] < 1 ? 1 + 0.55 * (1 - Math.max(0, P[i][1])) ** 2 : 1);
  const G = { p: [], n: [], t: [], x: [], i: [] };
  const vert = (p, n, u, v, l, ph, ao, fl) => {
    G.p.push(...p);
    G.n.push(...n);
    G.t.push(u, v, l, ph);
    G.x.push(ao, Math.pow(Math.max(0, p[1]) / s.H, 1.6), fl, 0);
    return G.p.length / 3 - 1;
  };
  const C = [tx * 0.5, s.h0 + Hc * 0.46, tz * 0.5], ell = (p) => [(p[0] - C[0]) / s.R, (p[1] - C[1]) / (Hc * 0.56), (p[2] - C[2]) / s.R], aoAt = (p) => {
    const e = Math.min(1.15, Math.hypot(...ell(p))), u = Math.max(0, Math.min(1, (e - 0.2) / 0.85));
    return (0.3 + 0.7 * u * u * (3 - 2 * u)) * (0.78 + 0.22 * Math.max(0, Math.min(1, (p[1] - s.h0) / Hc)));
  };
  const cut = lod ? 0.034 : 95e-4;
  for (const c of chains) {
    const r0 = rad(c[c.length > 1 ? 1 : 0]);
    if (r0 < cut) continue;
    const sd = lod ? r0 > 0.1 ? 6 : 3 : r0 > 0.16 ? 10 : r0 > 0.06 ? 6 : r0 > 0.025 ? 4 : 3;
    let U = Math.abs(dir[c[1]][1]) > 0.9 ? [1, 0, 0] : [0, 1, 0], prev = -1, L = 0;
    const st = lod && c !== chains[0] ? 2 : 1;
    for (let i = 0; i < c.length; i += st) {
      const n = c[i], p = P[n], a = P[c[Math.max(0, i - 1)]], b = P[c[Math.min(c.length - 1, i + 1)]], T = nor(add(b, a, -1));
      U = nor(add(U, T, -dot(U, T)));
      const B = cross(T, U);
      let r = i === 0 && c !== chains[0] ? Math.min(rad(c[1]) * 1.15, rad(n)) : rad(n);
      if (i === c.length - 1 && c !== chains[0]) r = 4e-3;
      const base = G.p.length / 3;
      if (i) L += Math.hypot(p[0] - P[c[i - st]][0], p[1] - P[c[i - st]][1], p[2] - P[c[i - st]][2]);
      const ao = p[1] < s.h0 ? 0.85 : 0.25 + 0.55 * aoAt(p);
      for (let k = 0; k <= sd; k++) {
        const an = k / sd * 6.28319, co = Math.cos(an), si = Math.sin(an), nn = [U[0] * co + B[0] * si, U[1] * co + B[1] * si, U[2] * co + B[2] * si];
        vert(add(p, nn, r), nn, k / sd * Math.max(1, Math.round(r0 * 6)), L / 1.6, 1, 0, ao, 0);
      }
      if (prev >= 0) for (let k = 0; k < sd; k++) G.i.push(prev + k, base + k, prev + k + 1, prev + k + 1, base + k, base + k + 1);
      prev = base;
      if (r < cut * 0.9 && i > 0) break;
    }
  }
  const card = (o, d, S, ph) => {
    const m = nor(add(o, C, -1));
    let n = nor(cross(d, nor([rnd() - 0.5, rnd() - 0.5, rnd() - 0.5])));
    if (dot(n, [m[0], m[1] + 0.6, m[2]]) < 0) n = [-n[0], -n[1], -n[2]];
    const upn = nor(add([0, 1, 0], d, -d[1]));
    n = nor(mix(n, dot(n, upn) < 0 ? n : upn, 0.3));
    n = nor(add(n, d, -dot(n, d)));
    const sx = cross(d, n), rows = lod ? 1 : 2, e = ell(add(o, d, S * 0.4)), cn = nor([e[0] / s.R, e[1] / (Hc * 0.56), e[2] / s.R]), N = nor(add([cn[0] * 1, cn[1] * 1 + 0.12, cn[2] * 1], n, 0.42)), base = G.p.length / 3, sag = (0.12 + rnd() * 0.2) * S, flip = rnd() < 0.5;
    for (let r = 0; r <= rows; r++) {
      const v = r / rows;
      for (let c = 0; c < 2; c++) {
        const p = add(add(add(o, d, (v - 0.16) * S), sx, (c - 0.5) * S), [0, 1, 0], -sag * v * v);
        vert(p, N, flip ? 1 - c : c, v, 0, ph, aoAt(p), 0.25 + v);
      }
      if (r) {
        const a = base + r * 2 - 2;
        G.i.push(a, a + 1, a + 2, a + 1, a + 3, a + 2);
      }
    }
  };
  chains.slice(1).forEach((c, ci) => {
    if (lod && ci % 3) return;
    const e = P[c[c.length - 1]], D = dir[c[c.length - 1]], m = nor(add(e, C, -1)), nc = lod ? s.cards : s.cards + ci % 2;
    for (let k = 0; k < nc; k++) {
      const o = lod || k < 2 ? e : P[c[Math.max(1, c.length - 1 - k)]];
      const d = nor([D[0] * 0.55 + m[0] * 0.5 + (rnd() - 0.5) * 1.5, D[1] * 0.4 + m[1] * 0.35 + s.tip + (rnd() - 0.4) * 0.9, D[2] * 0.55 + m[2] * 0.5 + (rnd() - 0.5) * 1.5]);
      card(add(o, [rnd() - 0.5, rnd() - 0.5, rnd() - 0.5], s.clump), d, s.card * (lod ? 1.72 : 1) * (0.8 + rnd() * 0.4), rnd());
    }
  });
  return G;
}
var ball = (sp) => {
  const s = SPEC_T[sp], r = Math.max(s.H * 0.5 + 0.5, s.R + 1.6);
  return [s.H * 0.5, Math.hypot(r, 0) * 1.04];
};
var noise = (x, z) => {
  const i = Math.floor(x), j = Math.floor(z), f = x - i, t = z - j, u = f * f * (3 - 2 * f), v = t * t * (3 - 2 * t);
  return (hsh(i, j) * (1 - u) + hsh(i + 1, j) * u) * (1 - v) + (hsh(i, j + 1) * (1 - u) + hsh(i + 1, j + 1) * u) * v;
};
function species(reg, x, z, y, r, city) {
  const p = noise(x / 170, z / 170) * 0.65 + noise(x / 47 + 9, z / 47) * 0.35;
  if (reg === 2) return r < 0.1 ? 7 : r < 0.16 ? 1 : r < 0.28 ? 0 : p > 0.5 ? r < 0.85 ? 5 : 6 : r < 0.85 ? 6 : 5;
  if (reg === 3) return p > 0.55 ? 5 : r < 0.6 ? 3 : 6;
  if (city) return r < 0.26 ? 3 : r < 0.5 ? 0 : r < 0.62 ? 2 : r < 0.72 ? 1 : r < 0.82 ? 7 : r < 0.92 ? 6 : 5;
  if (y > 1500) return r < 0.82 ? 4 : 6;
  if (y < 12) return r < 0.5 ? 5 : r < 0.75 ? 3 : 6;
  return p > 0.47 ? r < 0.93 ? 4 : 6 : r < 0.56 ? 6 : r < 0.74 ? 7 : r < 0.86 ? 0 : 5;
}
function opFlora(a) {
  const g = new HG(a.h), C = a.city ? CELLS.get(a.key) : void 0;
  if (a.city && !C) throw new Error("cell gone");
  const mk = C ? new Mask(C, a.k) : null, lots = C ? new Lots(C, a.k, g) : null;
  const NB = 516, occ = new Uint8Array(NB * NB);
  if (C) {
    const B = buildings(C, a.k, g, a.reg === 2), mark = (cx, cz, hx, hz, an) => {
      const c = Math.cos(an), s = Math.sin(an), R = Math.hypot(hx, hz);
      for (let j = Math.max(0, Math.floor((cz - R + 4) / 2)); j <= Math.min(NB - 1, (cz + R + 4) / 2); j++) for (let i = Math.max(0, Math.floor((cx - R + 4) / 2)); i <= Math.min(NB - 1, (cx + R + 4) / 2); i++) {
        const x = i * 2 - 3 - cx, z = j * 2 - 3 - cz;
        if (Math.abs(x * c + z * s) < hx + 1.3 && Math.abs(-x * s + z * c) < hz + 1.3) occ[j * NB + i] = 1;
      }
    };
    for (let i = 0; i < B.nBox; i++) {
      const o2 = i * 7;
      mark(B.ob[o2], B.ob[o2 + 1], B.ob[o2 + 4], B.ob[o2 + 5], B.ob[o2 + 6]);
    }
    let p = 0;
    for (let i = 0; i < B.pn.length; i++) {
      const m2 = B.pn[i];
      p += 3;
      let x0 = 1e9, z0 = 1e9, x1 = -1e9, z1 = -1e9;
      for (let q = 0; q < m2; q++) {
        const x = B.po[p + q * 2], z = B.po[p + q * 2 + 1];
        x0 = Math.min(x0, x);
        x1 = Math.max(x1, x);
        z0 = Math.min(z0, z);
        z1 = Math.max(z1, z);
      }
      mark((x0 + x1) / 2, (z0 + z1) / 2, (x1 - x0) / 2, (z1 - z0) / 2, 0);
      p += m2 * 2;
    }
  }
  const bl = (m2, x, z) => {
    const u = Math.max(0, Math.min(62.99, x / 16 - 0.5)), v = Math.max(0, Math.min(62.99, z / 16 - 0.5)), i = Math.floor(u), j = Math.floor(v), f = u - i, t = v - j;
    return ((m2[j * 64 + i] * (1 - f) + m2[j * 64 + i + 1] * f) * (1 - t) + (m2[j * 64 + 64 + i] * (1 - f) + m2[j * 64 + 65 + i] * f) * t) / 255;
  };
  const S = 6.4, n = CH / S, bins = Array.from({ length: 64 }, () => []);
  const free = (x, z, m2) => {
    if (!C) return true;
    if (occ[Math.floor((z + 4) / 2) * NB + Math.floor((x + 4) / 2)]) return false;
    for (const [u, v] of [[0, 0], [m2, 0], [-m2, 0], [0, m2], [0, -m2]]) if (mk.on(x + u, z + v)) return false;
    return true;
  };
  const put = (x, z, sc, sp, tint, rot) => {
    let y = g.at(x, z);
    if (lots) {
      const [ry, w] = lots.at(x, z);
      y += (ry - y) * w * w * (3 - 2 * w);
    }
    bins[Math.min(7, z >> 7) * 8 + Math.min(7, x >> 7)].push(x, y, z, rot, sc, sp, tint);
  };
  for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) {
    const wx = Math.round((a.ox + i * S) / S), wz = Math.round((a.oz + j * S) / S), r0 = hsh(wx, wz), x = (i + 0.5 + (hsh(wx + 71, wz) - 0.5) * 0.86) * S, z = (j + 0.5 + (hsh(wx, wz + 53) - 0.5) * 0.86) * S;
    if (x < 0 || z < 0 || x >= CH || z >= CH) continue;
    const T = bl(a.tree, x, z), V = bl(a.veg, x, z);
    const den = T > 0.3 ? Math.min(1, (T - 0.3) * 2.6) : 0;
    const r1 = hsh(wx + 13, wz + 29), rs = hsh(wx + 5, wz + 97);
    let sc = 0, sp = 0;
    if (r0 < den * (C ? 0.8 : 0.93)) {
      const y = g.at(x, z);
      if (y < 0.8) continue;
      if (!free(x, z, 1.8)) continue;
      if (y > 2450 && a.reg === 1) continue;
      sp = species(a.reg, a.ox + x, a.oz + z, y, r1, !!C && T < 0.95 && y < 60);
      sc = (C ? 0.62 : 0.74) + rs * 0.5;
      if (y > 2e3) sc *= 1 - (y - 2e3) / 700;
    } else if (C && V > 0.22 && r0 > 0.5 && r0 < 0.5 + Math.min(0.16, V * 0.3)) {
      if (!free(x, z, 1.4)) continue;
      sp = r1 < 0.3 ? 7 : r1 < 0.55 ? 5 : r1 < 0.7 ? 2 : r1 < 0.85 ? 6 : 3;
      sc = 0.34 + rs * 0.32;
      if (g.at(x, z) < 1) continue;
    }
    if (sc > 0) put(x, z, sc, sp, hsh(wx + 31, wz + 17), hsh(wx + 3, wz + 11) * 6.2832);
  }
  let m = 0;
  for (const b of bins) m += b.length;
  const r = new Float32Array(m), off = new Uint32Array(65);
  let o = 0;
  bins.forEach((b, i) => {
    off[i] = o / 7;
    r.set(b, o);
    o += b.length;
  });
  off[64] = o / 7;
  return { r, off };
}
export {
  SPEC_T,
  ball,
  envAt,
  growTree,
  opFlora,
  species
};
