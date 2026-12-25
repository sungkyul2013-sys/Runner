"use strict";

// src/game/body.ts
var Body = class {
  constructor() {
    this.px = 0;
    this.py = 0;
    this.pz = 0;
    this.qx = 0;
    this.qy = 0;
    this.qz = 0;
    this.qw = 1;
    this.vx = 0;
    this.vy = 0;
    this.vz = 0;
    this.wx = 0;
    this.wy = 0;
    this.wz = 0;
    this.m = 1e3;
    this.ix = 1e3;
    this.iy = 1e3;
    this.iz = 1e3;
    this.R = new Float64Array([1, 0, 0, 0, 1, 0, 0, 0, 1]);
    this.fx = 0;
    this.fy = 0;
    this.fz = 0;
    this.tx = 0;
    this.ty = 0;
    this.tz = 0;
    this.ax = 0;
    this.ay = 0;
    this.az = 0;
    this.t = [0, 0, 0];
  }
  /** rotation matrix from the quaternion, rows; columns are the body axes in the world */
  frame() {
    const { qx: x, qy: y, qz: z, qw: w, R } = this;
    R[0] = 1 - 2 * (y * y + z * z);
    R[1] = 2 * (x * y - z * w);
    R[2] = 2 * (x * z + y * w);
    R[3] = 2 * (x * y + z * w);
    R[4] = 1 - 2 * (x * x + z * z);
    R[5] = 2 * (y * z - x * w);
    R[6] = 2 * (x * z - y * w);
    R[7] = 2 * (y * z + x * w);
    R[8] = 1 - 2 * (x * x + y * y);
  }
  clear() {
    this.fx = this.fy = this.fz = this.tx = this.ty = this.tz = 0;
  }
  /** force (world) at an offset from the centre of mass (world axes) */
  push(fx, fy, fz, rx, ry, rz) {
    this.fx += fx;
    this.fy += fy;
    this.fz += fz;
    this.tx += ry * fz - rz * fy;
    this.ty += rz * fx - rx * fz;
    this.tz += rx * fy - ry * fx;
  }
  torqueB(x, y, z) {
    const R = this.R;
    this.tx += R[0] * x + R[1] * y + R[2] * z;
    this.ty += R[3] * x + R[4] * y + R[5] * z;
    this.tz += R[6] * x + R[7] * y + R[8] * z;
  }
  /** force and position in body axes */
  pushB(fx, fy, fz, x, y, z) {
    const R = this.R;
    this.push(R[0] * fx + R[1] * fy + R[2] * fz, R[3] * fx + R[4] * fy + R[5] * fz, R[6] * fx + R[7] * fy + R[8] * fz, R[0] * x + R[1] * y + R[2] * z, R[3] * x + R[4] * y + R[5] * z, R[6] * x + R[7] * y + R[8] * z);
  }
  step(h2) {
    const { R, m } = this;
    this.ax = this.fx / m;
    this.ay = this.fy / m;
    this.az = this.fz / m;
    this.vx += this.ax * h2;
    this.vy += this.ay * h2;
    this.vz += this.az * h2;
    const tx = R[0] * this.tx + R[3] * this.ty + R[6] * this.tz, ty = R[1] * this.tx + R[4] * this.ty + R[7] * this.tz, tz = R[2] * this.tx + R[5] * this.ty + R[8] * this.tz;
    let a = R[0] * this.wx + R[3] * this.wy + R[6] * this.wz, b = R[1] * this.wx + R[4] * this.wy + R[7] * this.wz, c = R[2] * this.wx + R[5] * this.wy + R[8] * this.wz;
    const { ix, iy, iz } = this, da = (tx - (iz - iy) * b * c) / ix, db = (ty - (ix - iz) * c * a) / iy, dc = (tz - (iy - ix) * a * b) / iz;
    a += da * h2;
    b += db * h2;
    c += dc * h2;
    const s = Math.hypot(a, b, c);
    if (s > 60) {
      const k = 60 / s;
      a *= k;
      b *= k;
      c *= k;
    }
    this.wx = R[0] * a + R[1] * b + R[2] * c;
    this.wy = R[3] * a + R[4] * b + R[5] * c;
    this.wz = R[6] * a + R[7] * b + R[8] * c;
    this.move(h2);
  }
  move(h2) {
    this.px += this.vx * h2;
    this.py += this.vy * h2;
    this.pz += this.vz * h2;
    const { qx, qy, qz, qw } = this, x = this.wx * h2 * 0.5, y = this.wy * h2 * 0.5, z = this.wz * h2 * 0.5;
    let a = qx + x * qw + y * qz - z * qy, b = qy + y * qw + z * qx - x * qz, c = qz + z * qw + x * qy - y * qx, d = qw - x * qx - y * qy - z * qz;
    const l = 1 / Math.sqrt(a * a + b * b + c * c + d * d);
    this.qx = a * l;
    this.qy = b * l;
    this.qz = c * l;
    this.qw = d * l;
    this.frame();
  }
  /** inverse inertia applied to a world vector */
  iInv(x, y, z, o) {
    const R = this.R, a = (R[0] * x + R[3] * y + R[6] * z) / this.ix, b = (R[1] * x + R[4] * y + R[7] * z) / this.iy, c = (R[2] * x + R[5] * y + R[8] * z) / this.iz;
    o[0] = R[0] * a + R[1] * b + R[2] * c;
    o[1] = R[3] * a + R[4] * b + R[5] * c;
    o[2] = R[6] * a + R[7] * b + R[8] * c;
    return o;
  }
  /** 1/effective mass along n at offset r */
  k(nx, ny, nz, rx, ry, rz) {
    const a = ry * nz - rz * ny, b = rz * nx - rx * nz, c = rx * ny - ry * nx, t = this.iInv(a, b, c, this.t);
    return 1 / this.m + (t[1] * rz - t[2] * ry) * nx + (t[2] * rx - t[0] * rz) * ny + (t[0] * ry - t[1] * rx) * nz;
  }
  hit(jx, jy, jz, rx, ry, rz) {
    this.vx += jx / this.m;
    this.vy += jy / this.m;
    this.vz += jz / this.m;
    const t = this.iInv(ry * jz - rz * jy, rz * jx - rx * jz, rx * jy - ry * jx, this.t);
    this.wx += t[0];
    this.wy += t[1];
    this.wz += t[2];
  }
  /** heading, 0 = north (-z), clockwise, radians */
  get yaw() {
    return Math.atan2(-this.R[2], this.R[8]);
  }
  get pitch() {
    return Math.asin(Math.max(-1, Math.min(1, -this.R[5])));
  }
  get roll() {
    return Math.atan2(-this.R[3], this.R[4]);
  }
  get speed() {
    return Math.hypot(this.vx, this.vy, this.vz);
  }
  /** metres per second along the nose */
  get fwd() {
    return -(this.R[2] * this.vx + this.R[5] * this.vy + this.R[8] * this.vz);
  }
  setYPR(yaw, pitch = 0, roll = 0) {
    const cy = Math.cos(-yaw / 2), sy = Math.sin(-yaw / 2), cp = Math.cos(pitch / 2), sp = Math.sin(pitch / 2), cr = Math.cos(-roll / 2), sr = Math.sin(-roll / 2);
    const ax = cy * sp, ay = sy * cp, az = -sy * sp, aw = cy * cp;
    this.qx = ax * cr + ay * sr;
    this.qy = ay * cr - ax * sr;
    this.qz = az * cr + aw * sr;
    this.qw = aw * cr - az * sr;
    this.frame();
  }
};
var SURF = [
  { n: "\uC544\uC2A4\uD314\uD2B8", mu: 1, crr: 0.0115, amp: 22e-4, len: 0.9, loose: 0, soft: 0, wet: 0.72, dust: 0 },
  { n: "\uCF58\uD06C\uB9AC\uD2B8", mu: 0.97, crr: 0.012, amp: 28e-4, len: 1.4, loose: 0, soft: 0, wet: 0.72, dust: 0 },
  { n: "\uB178\uBA74 \uD45C\uC2DC", mu: 0.9, crr: 0.0115, amp: 18e-4, len: 0.9, loose: 0, soft: 0, wet: 0.5, dust: 0 },
  { n: "\uC5F0\uC11D", mu: 0.93, crr: 0.014, amp: 9e-3, len: 0.5, loose: 0, soft: 0, wet: 0.62, dust: 0 },
  { n: "\uC790\uAC08", mu: 0.64, crr: 0.042, amp: 9e-3, len: 0.42, loose: 0.75, soft: 0.25, wet: 0.9, dust: 2 },
  { n: "\uD759\uAE38", mu: 0.72, crr: 0.034, amp: 0.014, len: 1.1, loose: 0.5, soft: 0.2, wet: 0.62, dust: 1 },
  { n: "\uC794\uB514", mu: 0.56, crr: 0.062, amp: 0.017, len: 1.3, loose: 0.45, soft: 0.4, wet: 0.6, dust: 3 },
  { n: "\uBAA8\uB798", mu: 0.5, crr: 0.17, amp: 0.02, len: 1.8, loose: 1, soft: 1, wet: 1.12, dust: 1 },
  { n: "\uB208", mu: 0.31, crr: 0.05, amp: 0.01, len: 1.2, loose: 0.8, soft: 0.5, wet: 0.85, dust: 4 },
  { n: "\uC5BC\uC74C", mu: 0.13, crr: 0.012, amp: 1e-3, len: 2, loose: 0.1, soft: 0, wet: 0.6, dust: 0 },
  { n: "\uC9C4\uD759", mu: 0.42, crr: 0.13, amp: 0.022, len: 1.1, loose: 0.9, soft: 0.9, wet: 0.8, dust: 5 },
  { n: "\uAC11\uD310", mu: 0.92, crr: 0.012, amp: 12e-4, len: 1.2, loose: 0, soft: 0, wet: 0.7, dust: 0 },
  { n: "\uBC14\uC704", mu: 0.82, crr: 0.026, amp: 0.03, len: 0.8, loose: 0.1, soft: 0, wet: 0.75, dust: 1 },
  { n: "\uBB3C", mu: 0.52, crr: 0.075, amp: 0.02, len: 0.9, loose: 0.8, soft: 0.35, wet: 1, dust: 6 },
  { n: "\uBCF4\uB3C4\uBE14\uB85D", mu: 0.93, crr: 0.014, amp: 4e-3, len: 0.3, loose: 0, soft: 0, wet: 0.66, dust: 0 },
  { n: "\uC800\uB9C8\uCC30 \uD0C0\uC77C", mu: 0.42, crr: 0.012, amp: 6e-4, len: 1, loose: 0, soft: 0, wet: 0.6, dust: 0 }
];
var H = (n) => {
  n = Math.imul(n ^ n >>> 15, 739982445);
  n = Math.imul(n ^ n >>> 12, 695872825);
  return ((n ^ n >>> 15) >>> 0) / 4294967296;
};
var vn = (x, z) => {
  const i = Math.floor(x), j = Math.floor(z), f2 = x - i, g = z - j, u = f2 * f2 * (3 - 2 * f2), v = g * g * (3 - 2 * g), a = Math.imul(i, 374761393) + Math.imul(j, 668265263), b = a + 374761393, c = a + 668265263, d = b + 668265263;
  return (H(a) * (1 - u) + H(b) * u) * (1 - v) + (H(c) * (1 - u) + H(d) * u) * v - 0.5;
};
var profile = (s, x, z) => s.amp ? s.amp * (2.6 * vn(x / (s.len * 3.7), z / (s.len * 3.7)) + 1.1 * vn(x / s.len + 91, z / s.len) + 0.5 * vn(x / (s.len * 0.37), z / (s.len * 0.37) + 57)) : 0;
var clamp = (x, a, b) => x < a ? a : x > b ? b : x;
var lerp = (a, b, t) => a + (b - a) * t;
var sstep = (a, b, x) => {
  const t = clamp((x - a) / (b - a), 0, 1);
  return t * t * (3 - 2 * t);
};
var G0 = 9.80665;
function hullPoint(b, w, x, y, z, g, mu = 0.45, e = 0.08) {
  const R = b.R, rx = R[0] * x + R[1] * y + R[2] * z, ry = R[3] * x + R[4] * y + R[5] * z, rz = R[6] * x + R[7] * y + R[8] * z, X2 = b.px + rx, Y = b.py + ry, Z = b.pz + rz;
  w.ground(X2, Z, Y - 0.45, g);
  const pen = (g.y - Y) * g.ny;
  if (pen <= 0) return 0;
  const vx = b.vx + b.wy * rz - b.wz * ry, vy = b.vy + b.wz * rx - b.wx * rz, vz = b.vz + b.wx * ry - b.wy * rx, vn_ = vx * g.nx + vy * g.ny + vz * g.nz;
  const kn = b.k(g.nx, g.ny, g.nz, rx, ry, rz), push = Math.min(pen * 6, 1.3), j = Math.max(0, (-vn_ * (1 + (vn_ < -1.5 ? e : 0)) + push * (vn_ > push ? 0 : 1)) / kn);
  if (j <= 0) return 0;
  b.hit(j * g.nx, j * g.ny, j * g.nz, rx, ry, rz);
  const tx = vx - vn_ * g.nx, ty = vy - vn_ * g.ny, tz = vz - vn_ * g.nz, vt = Math.hypot(tx, ty, tz);
  if (vt > 1e-3) {
    const kt2 = b.k(tx / vt, ty / vt, tz / vt, rx, ry, rz), jt = Math.min(vt / kt2, j * mu);
    b.hit(-jt * tx / vt, -jt * ty / vt, -jt * tz / vt, rx, ry, rz);
  }
  return Math.max(0, -vn_);
}

// src/game/tyre.ts
var TYRES = {
  eco: { n: "\uC5D0\uCF54", mu: 0.9, wet: 0.98, loose: 0.95, snow: 0.9, pk: 1.06, C: 1.28, T: 45, Tw: 45, cold: 0.03, wear: 0.5, crr: 0.8 },
  tour: { n: "\uD22C\uC5B4\uB9C1", mu: 1, wet: 1, loose: 0.97, snow: 0.95, pk: 1, C: 1.3, T: 55, Tw: 42, cold: 0.05, wear: 0.7, crr: 1 },
  sport: { n: "\uC2A4\uD3EC\uCE20", mu: 1.12, wet: 0.96, loose: 0.88, snow: 0.7, pk: 0.92, C: 1.36, T: 70, Tw: 38, cold: 0.09, wear: 1, crr: 1.08 },
  semi: { n: "\uC138\uBBF8 \uC2AC\uB9AD", mu: 1.28, wet: 0.78, loose: 0.78, snow: 0.5, pk: 0.84, C: 1.42, T: 82, Tw: 32, cold: 0.15, wear: 1.9, crr: 1.15 },
  slick: { n: "\uB808\uC774\uC2F1 \uC2AC\uB9AD", mu: 1.62, wet: 0.5, loose: 0.66, snow: 0.32, pk: 0.78, C: 1.45, T: 95, Tw: 27, cold: 0.24, wear: 3, crr: 1.2 },
  rain: { n: "\uB808\uC778", mu: 1.24, wet: 1.3, loose: 0.86, snow: 0.6, pk: 0.95, C: 1.34, T: 55, Tw: 24, cold: 0.08, wear: 2.6, crr: 1.2 },
  winter: { n: "\uC708\uD130", mu: 0.92, wet: 1.03, loose: 1.05, snow: 1.75, pk: 1.12, C: 1.24, T: 25, Tw: 40, cold: 0, wear: 1.2, crr: 1.15 },
  all: { n: "\uC62C\uD130\uB808\uC778", mu: 0.9, wet: 0.97, loose: 1.24, snow: 1.35, pk: 1.2, C: 1.2, T: 45, Tw: 48, cold: 0.02, wear: 0.8, crr: 1.4 },
  mud: { n: "\uBA38\uB4DC", mu: 0.8, wet: 0.9, loose: 1.46, snow: 1.4, pk: 1.32, C: 1.15, T: 45, Tw: 50, cold: 0, wear: 1, crr: 1.9 }
};
var g0 = { y: 0, nx: 0, ny: 1, nz: 0, s: 0, w: 0 };
var g1 = { y: 0, nx: 0, ny: 1, nz: 0, s: 0, w: 0 };
var Wheel = class {
  constructor(s) {
    this.s = s;
    /** suspension compression from the design height (m), hub speed along the strut (m/s) */
    this.c = 0;
    this.wv = 0;
    this.w = 0;
    this.steer = 0;
    this.ang = 0;
    this.ux = 0;
    this.uy = 0;
    this.Fz = 0;
    this.Fx = 0;
    this.Fy = 0;
    this.on = false;
    this.surf = 0;
    this.slip = 0;
    this.sx = 0;
    this.sy = 0;
    this.Ts = 30;
    this.Tc = 30;
    this.wear = 0;
    this.Fs = 0;
    this.arb = 0;
    this.cc = 1;
    this.lean = 0;
    this.geo = 0;
    this.I = 1;
    this.ext = 0;
    this.act = 0;
    this.brakeT = 30;
    this.sideOut = 0;
    this.bias = 0;
    this.broken = false;
    this.bump = 0;
    /** contact point and ground frame, world */
    this.cx = 0;
    this.cy = 0;
    this.cz = 0;
    this.nx = 0;
    this.ny = 1;
    this.nz = 0;
    this.ex = 0;
    this.ey = 0;
    this.ez = -1;
    this.rx = 1;
    this.ry = 0;
    this.rz = 0;
    this.vx = 0;
    this.vy = 0;
    this.Kx = 0;
    this.muN = 1;
    this.hb = 0;
    this.px = 0;
    this.py = 0;
    this.pz = 0;
    this.wet = 0;
  }
  /** suspension and vertical tyre force. Pushes the strut force into the body. */
  strut(b, w, h2) {
    const s = this.s, R = b.R, x = s.x, y = s.y + this.c, z = s.z, ox = R[0] * x + R[1] * y + R[2] * z, oy = R[3] * x + R[4] * y + R[5] * z, oz = R[6] * x + R[7] * y + R[8] * z;
    const X2 = b.px + ox, Y = b.py + oy, Z = b.pz + oz;
    this.px = X2;
    this.py = Y;
    this.pz = Z;
    const ux = R[1], uy = R[4], uz = R[7], cs = Math.cos(this.steer + s.toe * Math.sign(-x || 1)), sn = Math.sin(this.steer + s.toe * Math.sign(-x || 1));
    let fx = R[0] * sn - R[2] * cs, fy = R[3] * sn - R[5] * cs, fz = R[6] * sn - R[8] * cs;
    const fl = Math.hypot(fx, fz) || 1, dx = fx / fl, dz = fz / fl;
    let top = -1e9, gx = 0, gy = 1, gz = 0;
    const eye = Y - 0.95 + s.R * 0.9;
    w.ground(X2, Z, eye, g0);
    this.surf = g0.s;
    this.wet = g0.w;
    const sd = SURF[g0.s];
    gx = g0.nx;
    gy = g0.ny;
    gz = g0.nz;
    const sl = -(gx * dx + gz * dz) / Math.max(0.2, gy);
    const base = g0.y + profile(sd, X2, Z);
    top = base;
    if (gy > 0.5) for (let i = 0; i < 4; i++) {
      const d = s.R * (i < 2 ? 0.42 : 0.8) * (i & 1 ? 1 : -1), qx = X2 + dx * d, qz = Z + dz * d;
      w.ground(qx, qz, eye, g1, true);
      const hh = g1.y + profile(sd, qx, qz) - sl * d - (s.R - Math.sqrt(s.R * s.R - d * d));
      if (hh > top) top = hh;
    }
    this.nx = gx;
    this.ny = gy;
    this.nz = gz;
    const rise = Math.min(top - base, 0.3), gap = (Y - (base + rise)) * gy, soft = sd.soft * 0.028 * clamp(this.Fz / Math.max(500, s.F0), 0, 2.2) / Math.max(0.5, s.press / 2.2 * 0.5 + 0.5) * 1;
    const ax = Math.abs(R[0] * gx + R[3] * gy + R[6] * gz), tl = ax > 0.2 ? (ax - 0.2) / 0.8 : 0, Re = tl > 0 ? s.R * Math.sqrt(1 - tl * tl) + s.W * 0.5 * tl : s.R;
    let pen = Re - gap - soft;
    const vbx = b.vx + b.wy * oz - b.wz * oy, vby = b.vy + b.wz * ox - b.wx * oz, vbz = b.vz + b.wx * oy - b.wy * ox, vu = vbx * ux + vby * uy + vbz * uz;
    const nu = Math.max(0.25, gx * ux + gy * uy + gz * uz);
    let Fz = 0;
    const side2 = s.R * 0.16;
    if (pen > 0) {
      const climb = Math.max(0, -(gx * b.vx + gz * b.vz) / Math.max(0.3, gy)), fall = -(vby + (this.wv - vu) * uy), most = Math.max(this.hb, 0) + (climb + fall + Math.min(0.6 + Math.hypot(b.vx, b.vz), 4)) * h2;
      if (pen > most) pen = Math.max(0, most);
    }
    if (pen > 0) {
      const pr = (pen - this.hb) / h2;
      const vclose = clamp(pr, -6, 6);
      Fz = s.kt * (0.55 + 0.45 * s.press / 2.3) * pen + (pen > side2 ? s.kt * 5 * (pen - side2) : 0) + s.ct * vclose;
      if (Fz < 0) Fz = 0;
      if (Fz > s.F0 * 10) Fz = s.F0 * 10;
    }
    this.hb = Math.max(pen, -0.02);
    this.on = Fz > 1;
    this.Fz = this.Fz * 0.35 + Fz * 0.65;
    Fz = this.Fz;
    this.bump = rise;
    const c = this.c, cv = this.wv - vu, dv = Math.abs(cv), cd = (cv > 0 ? s.cb : s.cr) * this.cc;
    let Fd = dv < s.knee ? cd * dv : cd * (s.knee + (dv - s.knee) * s.fast);
    if (cv < 0) Fd = -Fd;
    let Fs = s.F0 + s.k * (c + this.ext) + s.k3 * c * c * c;
    if (Fs < 0) Fs = 0;
    const ub = s.up * 0.72;
    if (c > ub) {
      const q = c - ub;
      Fs += s.k * 3 * q + s.F0 * 420 * q * q / Math.max(0.02, s.up) + (cv > 0 ? s.cb * 1.2 * cv * Math.min(1, q / 0.02) : 0);
    }
    if (c < -s.dn) {
      const q = c + s.dn;
      Fs += s.k * 14 * q;
    }
    let F2 = Fs + Fd + this.arb + this.geo + this.act;
    if (this.broken) F2 *= 0.15;
    this.Fs = Fs;
    this.wv += (Fz * nu - F2 - s.mass * G0 * uy) / s.mass * h2;
    this.c += (this.wv - vu) * h2;
    const lim = s.up * 1.15;
    if (this.c > lim) {
      this.c = lim;
      if (this.wv > vu) this.wv = vu;
    }
    if (this.c < -s.dn * 1.25) {
      this.c = -s.dn * 1.25;
      if (this.wv < vu) this.wv = vu;
    }
    b.push(ux * F2, uy * F2, uz * F2, ox, oy, oz);
    const lx = Fz * (gx - ux * nu), ly = Fz * (gy - uy * nu), lz = Fz * (gz - uz * nu);
    b.push(lx, ly, lz, ox, oy, oz);
    if (this.c >= lim && Fz > F2) b.push(ux * (Fz - F2) * 0.8, uy * (Fz - F2) * 0.8, uz * (Fz - F2) * 0.8, ox, oy, oz);
    const fn = fx * gx + fy * gy + fz * gz;
    fx -= gx * fn;
    fy -= gy * fn;
    fz -= gz * fn;
    const l = 1 / (Math.hypot(fx, fy, fz) || 1);
    this.ex = fx * l;
    this.ey = fy * l;
    this.ez = fz * l;
    this.rx = this.ey * gz - this.ez * gy;
    this.ry = this.ez * gx - this.ex * gz;
    this.rz = this.ex * gy - this.ey * gx;
    const rr = gap;
    this.cx = ox - gx * rr;
    this.cy = oy - gy * rr;
    this.cz = oz - gz * rr;
    const cvx = b.vx + b.wy * this.cz - b.wz * this.cy, cvy = b.vy + b.wz * this.cx - b.wx * this.cz, cvz = b.vz + b.wx * this.cy - b.wy * this.cx;
    this.vx = cvx * this.ex + cvy * this.ey + cvz * this.ez;
    this.vy = cvx * this.rx + cvy * this.ry + cvz * this.rz;
    const t = s.tyre, lz_ = Fz / s.F0, wet = Math.max(w.wet, this.wet);
    let mu = s.mu * t.mu * sd.mu;
    if (sd.loose > 0.05) mu *= lerp(1, g0.s === 8 || g0.s === 9 ? t.snow : t.loose, clamp(sd.loose * 1.6, 0, 1));
    mu *= lerp(1, sd.wet * t.wet, wet);
    if (wet > 0.45) mu *= 1 - 0.55 * sstep(20, 42, Math.abs(this.vx)) * (wet - 0.45) * (t === TYRES.rain ? 0.35 : 1);
    mu *= 1 - 0.13 * (lz_ - 1) * (lz_ > 1 ? 1 : 0.6);
    const dT = Math.abs(this.Ts * 0.4 + this.Tc * 0.6 - t.T) - t.Tw;
    if (dT > 0) mu *= 1 - Math.min(0.28, (this.Tc < t.T ? t.cold : 0.22) * dT / 35);
    mu *= 1 - 0.22 * this.wear * this.wear;
    this.lean = -Math.asin(clamp(R[0] * gx + R[3] * gy + R[6] * gz, -1, 1)) + (x < 0 ? -1 : 1) * (s.camber - s.gain * c);
    const eff = this.lean * Math.sign(this.uy || 1) - 0.045;
    mu *= 1.008 - 4 * eff * eff;
    mu *= 1 - 0.12 * Math.pow((s.press - 2.3) / 1.2, 2) * (sd.soft > 0.3 && s.press < 2.3 ? -1.4 : 1);
    this.muN = Math.max(0.04, mu);
  }
  /** slip, tyre force and wheel spin over a short substep; T = drive torque, Tb = brake torque available */
  spin(T, Tb, h2) {
    const s = this.s, sd = SURF[this.surf], t = s.tyre, R = s.R * 0.97, Fz = this.on ? this.Fz : 0, Vx = this.vx, Vy = this.vy, wr = this.w * R, V = Math.max(Math.abs(Vx), Math.abs(wr), 0.02), lo = 1 + sd.loose * 1.9, kp = 0.105 * t.pk * lo, ap = 0.135 * t.pk * lo * (1 + 0.22 * (Fz / s.F0 - 1)) * (15 / s.By), sX = Math.max(0.05, s.relX), sY = Math.max(0.08, s.relY * (0.75 + 0.25 * Fz / s.F0));
    const vsx = wr - Vx, vsy = -Vy;
    this.ux += h2 * (vsx - V / sX * this.ux) / (1 + h2 * V / sX);
    this.uy += h2 * (vsy - V / sY * this.uy) / (1 + h2 * V / sY);
    const mx = sX * 1.6, my = sY * 1.6;
    this.ux = clamp(this.ux, -mx, mx);
    this.uy = clamp(this.uy, -my, my);
    if (!Fz) {
      this.ux *= 0.9;
      this.uy *= 0.9;
    }
    const tau2 = 0.045 / (1 + V * 0.5), kx = (this.ux + vsx * tau2) / sX, ky = (this.uy + vsy * tau2) / sY;
    const ax = kx / kp, ay = ky / ap, a = Math.hypot(ax, ay) + 1e-9, C = lerp(t.C, 1.12, sd.loose), B = Math.tan(Math.PI / 2 / C), f2 = Math.sin(C * Math.atan(B * a));
    let dx = ax / a, dy = ay / a;
    const bl = sstep(1.6, 4.5, a);
    if (bl > 0) {
      const l = Math.hypot(kx, ky) + 1e-9;
      dx += (kx / l - dx) * bl;
      dy += (ky / l - dy) * bl;
      const m = Math.hypot(dx, dy) || 1;
      dx /= m;
      dy /= m;
    }
    const P = this.muN * Fz;
    let Fx = P * 1.03 * f2 * dx, Fy = P * f2 * dy;
    if (Math.abs(Vx) > 0.5) Fy += this.lean * Fz * 0.7 * (1 - sstep(0.6, 1.4, a));
    if (sd.soft > 0.2) Fy -= Vy * Math.abs(Vy) * sd.soft * Fz * 4e-3;
    this.Fx = Fx;
    this.Fy = Fy;
    this.slip = a;
    this.sx = kx;
    this.sy = ky;
    const slope = a < 1 ? P * B * C / kp / sX * (h2 + tau2) : P * 0.3 / kp / sX * (h2 + tau2), I = s.Iw + h2 * slope * R * R;
    this.I = I;
    this.w += (T - Fx * R) * h2 / I;
    const roll = (sd.crr * t.crr * (1 + 0.5 * Math.abs(2.3 - s.press)) + sd.soft * 0.05) * Fz * R, dw = (Tb + roll) * h2 / I;
    this.w = Math.abs(this.w) <= dw && (Tb > 0 || Math.abs(Vx) < 0.3) ? Tb > 0 ? 0 : this.w * 0.98 : this.w - Math.sign(this.w) * dw;
    this.ang = (this.ang + this.w * h2) % 6283.185307;
  }
  /** heat and wear, once a step */
  heat(h2, air2, V) {
    const q = Math.hypot((this.w * this.s.R - this.vx) * this.Fx, this.vy * this.Fy), P = Math.min(q, 6e4), Vk = Math.abs(V);
    this.Ts += h2 * (P * 115e-5 + Math.abs(this.w) * this.Fz * 22e-7 - (this.Ts - this.Tc) * 1.4 - (this.Ts - air2) * (0.035 + Vk * 22e-4));
    this.Tc += h2 * ((this.Ts - this.Tc) * 0.055 + Math.abs(this.w) * this.Fz * 105e-8 - (this.Tc - air2) * 35e-4);
    this.wear = Math.min(1, this.wear + P * h2 * 11e-10 * this.s.tyre.wear);
  }
};

// src/game/aero.ts
function isa(h2, o) {
  if (h2 < 11e3) {
    o.T = 288.15 - 65e-4 * Math.max(-500, h2);
    o.s = Math.pow(o.T / 288.15, 4.2559);
  } else if (h2 < 2e4) {
    o.T = 216.65;
    o.s = 0.29708 * Math.exp(-(h2 - 11e3) / 6341.6);
  } else if (h2 < 32e3) {
    o.T = 216.65 + 1e-3 * (h2 - 2e4);
    o.s = 0.07186 * Math.pow(216.65 / o.T, 35.163);
  } else if (h2 < 47e3) {
    o.T = 228.65 + 28e-4 * (h2 - 32e3);
    o.s = 0.010797 * Math.pow(228.65 / o.T, 13.201);
  } else {
    o.T = h2 < 51e3 ? 270.65 : Math.max(186.9, 270.65 - 26e-4 * (h2 - 51e3));
    o.s = 11653e-7 * Math.exp(-(h2 - 47e3) / 7400);
  }
  o.a = 20.0468 * Math.sqrt(o.T);
  return o;
}
var D = Math.PI / 180;
var STEP = 0.05;
var NT = 81;
var Surf = class {
  constructor(s) {
    this.s = s;
    /** lift slope and drag due to lift by Mach number */
    this.cla = new Float64Array(NT);
    this.K = new Float64Array(NT);
    /** current lift coefficient on its own area */
    this.CL = 0;
    this.L = 0;
    this.S = (s.cr + s.ct) / 2 * s.b * (s.one ? 1 : 2);
    this.AR = s.ar || (s.one ? 1.6 * s.b * s.b / this.S : 4 * s.b * s.b / this.S);
    const t = s.ct / s.cr;
    this.c = s.cr * 2 / 3 * (1 + t + t * t) / (1 + t);
    const eta = (1 + 2 * t) / (3 * (1 + t));
    this.zq = s.at[2] + s.b * eta * Math.tan(s.sw * D);
    const sw = s.sw * D, cs = this.cs = Math.cos(sw), A = this.AR, th = Math.tan(sw) - (1 - t) / (1 + t) / Math.max(1.2, A);
    const e = 0.83 - 3e-3 * Math.max(0, s.sw - 10) - 3e-3 * Math.max(0, A - 6);
    const sub = (M) => {
      const b2 = 1 - M * M, k = 0.97;
      return 2 * Math.PI * A / (2 + Math.sqrt(A * A * b2 / (k * k) * (1 + th * th / b2) + 4));
    }, sup = (M) => {
      const b = Math.sqrt(M * M - 1), q = A * b;
      return Math.min(4 / b * (q > 1 ? 1 - 0.5 / q : 0.5 * q), 2 * A);
    };
    for (let i = 0; i < NT; i++) {
      const M = i * STEP, a = M < 0.9 ? sub(M) : M > 1.2 ? sup(M) : lerp(sub(0.9), sup(1.2), sstep(0.9, 1.2, M)) * (1 + 0.06 * Math.sin((M - 0.9) / 0.3 * Math.PI));
      this.cla[i] = a;
      this.K[i] = lerp(1 / (Math.PI * A * e), 0.92 / a, sstep(0.92, 1.25, M));
    }
  }
  at(T, M) {
    const q = clamp(M / STEP, 0, NT - 1.001), i = q | 0;
    return T[i] + (T[i + 1] - T[i]) * (q - i);
  }
};
var tau = (c) => {
  const t = Math.acos(clamp(2 * c - 1, -1, 1));
  return 1 - (t - Math.sin(t)) / Math.PI;
};
var F = 35;
var TL = 34;
var RX = 0;
var RY = 1;
var RZ = 2;
var FX = 3;
var FY = 4;
var FZ = 5;
var NX = 6;
var NY = 7;
var NZ = 8;
var DA = 9;
var CH = 10;
var A0 = 11;
var AS = 12;
var KA = 13;
var KE = 14;
var KR = 15;
var KF = 16;
var KL = 17;
var KS = 18;
var KFA = 19;
var KFD = 20;
var X = 21;
var AP = 22;
var AD = 23;
var WS = 24;
var SD = 25;
var KM = 26;
var PW = 27;
var PX = 28;
var PY = 29;
var ETA = 30;
var UA = 31;
var UE = 32;
var UR = 33;
var Strips = class {
  constructor(sp, cg, wash) {
    this.s = [];
    this.own = [];
    this.n = 0;
    /** sums in body axes */
    this.fx = 0;
    this.fy = 0;
    this.fz = 0;
    this.mx = 0;
    this.my = 0;
    this.mz = 0;
    /** moment per unit of roll, pitch and yaw command */
    this.Ba = 0;
    this.Be = 0;
    this.Br = 0;
    /** cross moments: yaw from roll command */
    this.Bay = 0;
    this.eps = 0;
    /** least attached share on the wing, left and right */
    this.xl = 1;
    this.xr = 1;
    this.CLw = 0;
    this.Sw = 1;
    /** lift still made by each half, for damage */
    this.gl = 1;
    this.gr = 1;
    this.gt = 1;
    const out = [];
    let id = 0;
    for (const s of sp) {
      const S2 = new Surf(s);
      this.s.push(S2);
      if (s.k === "w") this.Sw += S2.S;
      const n = s.n || (s.k === "w" ? 9 : 4), sw = s.sw * D, di = (s.di ?? (s.k === "v" ? 90 : 0)) * D, cs = Math.cos(sw), sn = Math.sin(sw);
      for (const side2 of s.one ? [1] : [1, -1]) for (let i = 0; i < n; i++) {
        const u = (i + 0.5) / n, c = s.cr + (s.ct - s.cr) * u, inc = ((s.inc || 0) + (s.tw || 0) * u) * D, y = s.b * u, tx = side2 * Math.cos(di), ty = Math.sin(di);
        const p = [side2 * s.at[0] + tx * y - cg[0], s.at[1] + ty * y - cg[1], s.at[2] + Math.tan(sw) * y - cg[2]];
        const ci = Math.cos(inc), si = Math.sin(inc);
        const nx = -ty * side2, ny = side2 * tx;
        const f2 = [nx * si, ny * si, -ci], N = [nx * ci, ny * ci, si];
        const e = [tx * cs - f2[0] * sn, ty * cs - f2[1] * sn, -f2[2] * sn];
        const q = side2 > 0 ? 1 : -1;
        let fp = [q * (N[1] * e[2] - N[2] * e[1]), q * (N[2] * e[0] - N[0] * e[2]), q * (N[0] * e[1] - N[1] * e[0])];
        if (fp[2] > 0) fp = fp.map((v) => -v);
        const r = new Array(F).fill(0);
        r[RX] = p[0];
        r[RY] = p[1];
        r[RZ] = p[2];
        r[FX] = fp[0];
        r[FY] = fp[1];
        r[FZ] = fp[2];
        r[NX] = N[0];
        r[NY] = N[1];
        r[NZ] = N[2];
        r[DA] = c * s.b / n;
        r[CH] = c;
        r[TL] = 0.5 * (1 + (s.one ? 4 : 2) * S2.S / (Math.PI * s.b) * Math.sqrt(1 - u * u) / c);
        r[A0] = (s.a0 || 0) * D / cs;
        r[AS] = s.as * D / cs;
        r[X] = 1;
        r[ETA] = u;
        r[SD] = side2;
        r[WS] = s.k === "h" ? s.dw ?? 0.9 : 0;
        const yaw = s.one ? 1 : side2, roll = -side2 * (s.k === "w" ? 0.8 : 1), pit = s.k === "c" || s.k === "w" && p[2] < -1.5 ? 1 : -1;
        if (s.all) {
          r[KA] += (s.all.a || 0) * D / cs * roll;
          r[KE] += (s.all.e || 0) * D / cs * (s.k === "c" ? 1 : -1);
          r[KR] += (s.all.r || 0) * D / cs * yaw;
        }
        for (const g of s.fl || []) {
          const lo = Math.max(g.y0, i / n), hi = Math.min(g.y1, (i + 1) / n), w = Math.max(0, hi - lo) * n;
          if (w <= 0) continue;
          const k = tau(g.c) * w * g.max * D / cs;
          if (g.ch === "a") {
            r[KA] += k * roll * 0.82;
            r[UA] += w * g.c;
          } else if (g.ch === "e") {
            r[KE] += k * (s.k === "w" ? -1 : pit) * 0.82;
            r[UE] += w * g.c;
          } else if (g.ch === "r") {
            r[KR] += k * 0.82 * yaw;
            r[UR] += w * g.c;
          } else if (g.ch === "f") {
            r[KF] += k * 0.74;
            r[KFA] += w * g.c * 0.55;
            r[KFD] += w * 1.1 * Math.pow(g.c, 1.38) * Math.pow(Math.sin(g.max * D), 2);
          } else if (g.ch === "l") r[KL] += w * g.max * D / cs;
          else r[KS] += w;
        }
        if (s.fl) r[KM] = 1;
        wash.forEach((q2, j) => {
          if (r[PW]) return;
          const dx = p[0] + cg[0] - q2.x, dy = p[1] + cg[1] - q2.y, dz = p[2] + cg[2] - q2.z, rr = Math.hypot(dx, dy);
          if (dz < -0.1) return;
          const w = 1 - sstep(q2.R * 0.72, q2.R * 1.12, rr);
          if (w > 0.02) {
            r[PW] = j + 1 + w * 0.999;
            r[PX] = dx / Math.max(0.2, rr);
            r[PY] = dy / Math.max(0.2, rr);
          }
        });
        out.push(...r);
        this.own.push(id);
        this.n++;
      }
      id++;
    }
    this.Sw -= 1;
    this.d = new Float64Array(out);
    this.dw = this.s.map((q) => q.s.k === "w" ? 2 / (Math.PI * q.AR) : 0).reduce((a, b) => Math.max(a, b), 0);
  }
  /** forces for the given motion. v, w in body axes; c controls -1..1 (flaps etc. 0..1); h = 0 takes the settled flow */
  run(vx, vy, vz, wx, wy, wz, rho, a, c, gnd, wash, h2) {
    const d = this.d, V0 = Math.sqrt(vx * vx + vy * vy + vz * vz), M = V0 / a, eps = this.eps * (0.35 + 0.65 * gnd);
    let fx = 0, fy = 0, fz = 0, mx = 0, my = 0, mz = 0, Ba = 0, Be = 0, Br = 0, Bay = 0, Lw = 0, xl = 1, xr = 1, si = -1, S2 = this.s[0], sl0 = 0, K0 = 0, cs = 1;
    const mshift = 0.23 * sstep(0.9, 1.2, M), kg = this.dw * 2.9, ge = (1 + kg) / (1 + kg * gnd);
    for (const q of this.s) q.L = 0;
    const soft = 1 - 0.45 * sstep(0.75, 1.2, M);
    for (let i = 0, o = 0; i < this.n; i++, o += F) {
      if (this.own[i] !== si) {
        si = this.own[i];
        S2 = this.s[si];
        sl0 = S2.at(S2.cla, M) / S2.cs;
        K0 = S2.at(S2.K, M);
        cs = S2.cs;
      }
      const k = S2.s.k, rx = d[o], ry = d[o + 1], rz = d[o + 2], f0 = d[o + FX], f1 = d[o + FY], f2 = d[o + FZ], n0 = d[o + NX], n1 = d[o + NY], n2 = d[o + NZ];
      let ux = vx + wy * rz - wz * ry, uy = vy + (k === "w" ? 0.8 : 1) * wz * rx - wx * rz, uz = vz + wx * ry - wy * rx;
      const pw = d[o + PW];
      if (pw) {
        const j = (pw | 0) - 1, w = (pw - j - 1) / 0.999, q3 = wash[j];
        if (q3) {
          uz -= q3.v * w;
          ux -= q3.w * w * d[o + PY];
          uy += q3.w * w * d[o + PX];
        }
      }
      const Vf = ux * f0 + uy * f1 + uz * f2;
      let Vn = ux * n0 + uy * n1 + uz * n2;
      if (d[o + WS]) Vn += d[o + WS] * eps * Math.abs(Vf);
      const q2 = Vf * Vf + Vn * Vn;
      if (q2 < 0.04) continue;
      const an = Math.atan2(-Vn, Vf), Vp = Math.sqrt(q2), ch = d[o + CH];
      const um = c.a * d[o + KA] + c.e * d[o + KE] + c.r * d[o + KR], hinge = d[o + KM], uc = S2.s.all ? um : um * soft, uf = c.f * d[o + KF], u = uc + uf;
      const sgn = an < 0 ? -1 : 1, as = (d[o + AS] + c.l * d[o + KL] - (S2.s.all ? 0 : 0.3 * u * sgn) - (S2.s.all ? um * sgn : 0)) * (1 - 0.16 * sstep(0.45, 0.95, M) + 0.5 * sstep(1, 1.5, M));
      let rate = 0;
      if (h2 > 0) {
        rate = (an - d[o + AP]) / h2;
        if (rate > 40 || rate < -40) rate = 0;
        d[o + AD] += (rate - d[o + AD]) * Math.min(1, h2 * 40);
        rate = d[o + AD];
      }
      d[o + AP] = an;
      const t2 = Math.min(0.12, 3.6 * ch / Math.max(8, Vp)), z = (Math.abs(an) - as - t2 * rate * sgn) * (S2.s.st || 34);
      const x0 = 1 / (1 + Math.exp(clamp(z, -40, 40)));
      let x = d[o + X];
      if (h2 > 0) {
        x += (x0 - x) * h2 / (h2 + Math.min(0.9, 6 * ch / Math.max(6, Vp)));
      } else x = x0;
      d[o + X] = x;
      const rt = 1 + Math.sqrt(x), kx = 0.25 * rt * rt, ae = an - d[o + A0] + u;
      const lift = side(k, d[o + SD], this);
      let cl = sl0 * d[o + TL] * (k === "w" ? ge : 1) * kx * Math.sin(ae) * (Math.abs(an) > 1.2 ? 0 : 1);
      const far = sstep(0.42, 0.85, Math.abs(an));
      if (far > 0) cl += (1.15 * Math.sin(2 * an) - cl) * far;
      const vk = S2.s.vk;
      if (vk) {
        const sa = Math.sin(an), b = 1 - sstep((S2.s.vb || 34) * D, (S2.s.vb || 34) * D + 0.3, Math.abs(an));
        cl += vk * sa * Math.abs(sa) * Math.cos(an) * b * (1 - 0.8 * sstep(0.8, 1.3, M));
      }
      if (c.s > 0 && d[o + KS]) cl *= 1 - 0.75 * c.s * d[o + KS];
      cl *= lift;
      const dA = d[o + DA] * (1 + c.f * d[o + KFA]), q = 0.5 * rho * q2 * dA, L = q * cl, clv = cl * cs * cs;
      S2.L += L;
      if (k === "w") {
        Lw += L;
        if (d[o + SD] > 0) xr = Math.min(xr, x);
        else xl = Math.min(xl, x);
      }
      let cd = (S2.s.cd0 ?? 62e-4) + c.f * c.f * d[o + KFD] + (1 - x) * 1.25 * Math.sin(an) * Math.sin(an) + 0.09 * um * um + (c.s > 0 ? 0.11 * c.s * d[o + KS] : 0);
      const di = clv * cl * K0 * (k === "w" ? gnd : 1);
      const Vt = Math.sqrt(ux * ux + uy * uy + uz * uz), D1 = q * (cd + di) / Vt;
      const l0 = (Vf * n0 - Vn * f0) / Vp, l1 = (Vf * n1 - Vn * f1) / Vp, l2 = (Vf * n2 - Vn * f2) / Vp;
      const Fx = L * l0 - D1 * ux, Fy = L * l1 - D1 * uy, Fz = L * l2 - D1 * uz, sh = ((1 - x) * 0.17 + mshift) * ch, px = rx - f0 * sh, py = ry - f1 * sh, pz = rz - f2 * sh;
      fx += Fx;
      fy += Fy;
      fz += Fz;
      mx += py * Fz - pz * Fy;
      my += pz * Fx - px * Fz;
      mz += px * Fy - py * Fx;
      const cm = ((S2.s.cm || 0) * kx - 0.2 * sl0 * kx * u * hinge * (S2.s.all ? 0 : 1)) * q * ch;
      if (cm) {
        mx += cm * (f1 * n2 - f2 * n1);
        my += cm * (f2 * n0 - f0 * n2);
        mz += cm * (f0 * n1 - f1 * n0);
      }
      const g = q * sl0 * d[o + TL] * kx * lift * (S2.s.all ? 1 : soft), t0 = py * n2 - pz * n1, t1 = pz * n0 - px * n2, t3 = px * n1 - py * n0;
      Ba += g * d[o + KA] * t3;
      Bay += g * d[o + KA] * t1;
      Be += g * d[o + KE] * t0;
      Br += g * d[o + KR] * t1;
    }
    this.fx = fx;
    this.fy = fy;
    this.fz = fz;
    this.mx = mx;
    this.my = my;
    this.mz = mz;
    this.Ba = -Ba;
    this.Be = Be;
    this.Br = -Br;
    this.Bay = -Bay;
    this.xl = xl;
    this.xr = xr;
    const Q = 0.5 * rho * V0 * V0;
    this.CLw = Q > 1 ? Lw / (Q * this.Sw) : 0;
    for (const s of this.s) s.CL = Q > 1 ? s.L / (Q * s.S) : 0;
    const e1 = clamp(this.CLw, -1.6, 2.4) * this.dw * (1 - 0.75 * sstep(1, 1.4, M));
    if (h2 > 0) this.eps += (e1 - this.eps) * Math.min(1, h2 * V0 / 7 + h2 * 0.5);
    else this.eps = e1;
  }
};
var side = (k, s, S2) => k === "w" ? s > 0 ? S2.gr : S2.gl : S2.gt;

// src/game/plane.ts
var DEG = Math.PI / 180;
var g02 = { y: 0, nx: 0, ny: 1, nz: 0, s: 0, w: 0 };
var table = (t, x) => {
  if (x <= t[0][0]) return t[0][1];
  for (let i = 1; i < t.length; i++) if (x < t[i][0]) {
    const [a, b] = t[i - 1], [c, d] = t[i], u = (x - a) / (c - a);
    return b + (d - b) * u;
  }
  return t[t.length - 1][1];
};
var Plane = class {
  constructor(s) {
    this.s = s;
    this.b = new Body();
    this.air = { s: 1, a: 340, T: 288 };
    this.w = [];
    this.wash = [];
    /** engine state: spool 0..1, reheat 0..1, rpm, thrust N, broken */
    this.e = [];
    /** pilot: stick and pedals -1..1, lever 0..1 */
    this.stick = { p: 0, r: 0, y: 0 };
    this.thr = 0;
    this.brake = 0;
    this.law = "easy";
    this.level = true;
    this.trim = 0;
    /** what an autopilot asks for: path angle and bank */
    this.want = null;
    /** levers: flap detent, gear, speed brake, hook, parking brake */
    this.flapI = 0;
    this.gearDn = true;
    this.sb = false;
    this.hookDn = false;
    this.park = false;
    this.dump = false;
    this.revOn = false;
    /** positions of the moving parts */
    this.c = { a: 0, e: 0, r: 0, f: 0, l: 0, s: 0 };
    this.gear = 1;
    this.brk = 0;
    this.hook = 0;
    /** readings */
    this.V = 0;
    this.ias = 0;
    this.mach = 0;
    this.alpha = 0;
    this.beta = 0;
    this.nz = 1;
    this.ny = 0;
    this.gam = 0;
    this.agl = 99;
    this.q = 0;
    this.stall = 0;
    this.p = 0;
    this.qr = 0;
    this.r = 0;
    this.T = 0;
    this.wow = false;
    this.wowT = 0;
    this.air_ = 0;
    this.gs = 0;
    this.cl = 0;
    this.onWater = false;
    this.float = 0;
    /** damage: gear legs, wing halves, tail 0..1; wrecked = no longer flies */
    this.hurt = { wl: 0, wr: 0, t: 0, n: 0, l: 0, r: 0, body: 0 };
    this.wreck = false;
    this.burning = 0;
    this.bangs = [];
    this.touch = null;
    this.onTouch = null;
    this.inv = false;
    this.turb = 0;
    this.gu = [0, 0, 0, 0];
    this.pp = [0, 0, 0];
    this.pd = [0, 0, 0];
    this.af = [0, 0, 0];
    this.hold = { b: 0, g: 0, rolling: false, pitching: false };
    this.sh = { y: 0, s: 0 };
    this.n1 = 0;
    this.sp = 0;
    this.hdg = 0;
    this.bmin = [0, 0, 0];
    this.clm0 = 1.5;
    this.clm1 = 2.2;
    this.fl = 0;
    this.lastVy = 0;
    this.seen = 0;
    /** surface of the water below, seconds the engines have been in the spray */
    this.level_ = -1e9;
    this.soak = 0;
    this.dig = 0;
    this.sore = [[0, -9], [0, -9], [0, -9], [0, -9], [0, -9]];
    this.clock = 0;
    /** the tanks stay as they are */
    this.inf = false;
    /** how it ended: speed and sink in m/s, load, and against what (g ground, w water, b building or another machine, a in the air) */
    this.fate = null;
    /** speed and climb at the start of the step */
    this.was = [0, 0];
    this.fuel = s.fuel;
    this.dry = s.m;
    this.m0 = s.m + s.fuel;
    this.J0 = s.J;
    this.aero = new Strips(s.surf, s.cg, s.eng.filter((e) => e.d).map((e) => ({ x: e.at[0], y: e.at[1], z: e.at[2], R: e.d / 2 })));
    for (const e of s.eng) {
      this.e.push({ n: 0, ab: 0, rpm: 0, T: 0, dead: false, tv: 0 });
      if (e.d) this.wash.push({ v: 0, w: 0, x: e.at[0], y: e.at[1], z: e.at[2], R: e.d / 2 });
    }
    this.mass();
    const G2 = s.gear, zs = G2.map((q) => q.at[2] - s.cg[2]), nose = G2.filter((_, i) => zs[i] < 0), main = G2.filter((_, i) => zs[i] >= 0), zn = nose.reduce((a, q) => a + q.at[2] - s.cg[2], 0) / Math.max(1, nose.length), zm = main.reduce((a, q) => a + q.at[2] - s.cg[2], 0) / Math.max(1, main.length), wt = this.m0 * G0;
    this.wx = [zn, zm];
    for (const q of G2) {
      const z = q.at[2] - s.cg[2], F0 = wt * (z < 0 ? zm / (zm - zn) / nose.length : -zn / (zm - zn) / main.length), me = F0 / G0, k = F0 * 0.82 / q.dn, cc = 2 * 0.62 * Math.sqrt(k * me), mw = Math.max(1.2, me * 0.02), press = 2.3;
      const W2 = { x: q.at[0] - s.cg[0], y: q.at[1] - s.cg[1], z, R: q.R, W: q.W * q.n, mu: 0.82, F0, k, k3: F0 * 2.6 / Math.pow(q.up, 3), cb: cc * 0.75, cr: cc * 1.35, knee: 1.2, fast: 0.55, up: q.up, dn: q.dn, mass: mw * 1.4, kt: F0 / Math.max(0.012, q.R * 0.11), ct: F0 * 0.012, Iw: 0.5 * mw * q.R * q.R + 0.02, tyre: TYRES.tour, By: 14, relX: q.R * 0.6, relY: q.R * 1.2, camber: 0, toe: 0, rc: 0, gain: 0, press };
      const w = new Wheel(W2);
      w.Ts = w.Tc = 40;
      this.w.push(w);
    }
  }
  get m() {
    return this.dry + this.fuel;
  }
  mass() {
    const b = this.b, k = this.m / this.m0;
    b.m = this.m;
    b.ix = this.J0[0] * k;
    b.iy = this.J0[1] * k;
    b.iz = this.J0[2] * k;
  }
  /** put on the ground or into the air. v along the nose. */
  place(x, y, z, yaw, v = 0, pitch = 0) {
    const b = this.b, s = this.s;
    b.setYPR(yaw, pitch);
    const R = b.R;
    b.px = x;
    b.pz = z;
    b.vx = -R[2] * v;
    b.vy = -R[5] * v;
    b.vz = -R[8] * v;
    b.wx = b.wy = b.wz = 0;
    this.wreck = false;
    this.fate = null;
    this.burning = 0;
    this.hurt = { wl: 0, wr: 0, t: 0, n: 0, l: 0, r: 0, body: 0 };
    this.aero.gl = this.aero.gr = this.aero.gt = 1;
    this.bangs.length = 0;
    this.touch = null;
    this.hold = { b: 0, g: 0, rolling: false, pitching: false };
    this.want = null;
    this.pd = [0, 0, 0];
    this.pp = [0, 0, 0];
    this.af = [0, 0, 0];
    this.c.a = this.c.e = this.c.r = 0;
    this.trim = 0;
    this.nz = 1;
    this.float = this.soak = this.dig = 0;
    this.level_ = -1e9;
    this.sore = this.sore.map(() => [0, -9]);
    this.sh.s = 0;
    this.dump = this.revOn = false;
    this.hookDn = false;
    this.hook = 0;
    this.sb = false;
    this.brk = 0;
    this.c.s = 0;
    this.fuel = s.fuel;
    isa(y, this.air);
    this.V = this.gs = v;
    this.ias = v * Math.sqrt(this.air.s);
    this.mach = v / this.air.a;
    this.alpha = this.beta = 0;
    this.agl = 99;
    for (const w of this.w) {
      w.c = 0;
      w.wv = b.vy;
      w.broken = false;
      w.w = 0;
      w.Fz = 0;
      w.hb = 0;
      w.ux = w.uy = 0;
      w.steer = 0;
    }
    for (const e of this.e) {
      e.dead = false;
      e.ab = 0;
      e.tv = 0;
    }
    if (v < 5) {
      b.py = y + s.cg[1];
      this.gearDn = true;
      this.gear = 1;
      this.flapI = this.toFlap();
      this.c.f = this.flap();
      this.thr = 0;
      this.wowT = 9;
      this.wow = true;
      for (const e of this.e) {
        e.n = 0.03;
        e.rpm = (s.eng[0].rpm || 2700) * 0.26;
      }
    } else {
      b.py = y;
      this.gearDn = !!s.fixed;
      this.gear = s.fixed ? 1 : 0;
      this.flapI = 0;
      this.c.f = 0;
      this.wowT = 0;
      this.wow = false;
      this.settle(v);
    }
    this.mass();
  }
  toFlap() {
    return Math.min(1, this.s.flaps.length - 1);
  }
  flap() {
    return this.s.flaps[this.flapI] || 0;
  }
  /** level flight: finds the angle, the elevator and the power for this speed */
  settle(v) {
    const b = this.b, A = this.aero, yaw = b.yaw;
    isa(b.py, this.air);
    const rho = 1.225 * this.air.s;
    let al = 3 * DEG, e = 0;
    this.mass();
    const c = this.c;
    c.l = 0;
    const run = () => {
      A.run(0, -v * Math.sin(al), -v * Math.cos(al), 0, 0, 0, rho, this.air.a, c, 1, [], 0);
      A.run(0, -v * Math.sin(al), -v * Math.cos(al), 0, 0, 0, rho, this.air.a, c, 1, [], 0);
    };
    for (let i = 0; i < 40; i++) {
      c.e = e;
      if (this.s.lef) c.l = sstep(3 * DEG, 15 * DEG, al) * (1 - sstep(0.7, 1.1, v / this.air.a));
      run();
      const L = A.fy * Math.cos(al) - A.fz * Math.sin(al), qS = 0.5 * rho * v * v * A.Sw;
      al = clamp(al + (this.m * G0 - L) / (qS * 4.2), -0.1, 0.4);
      e = clamp(e - A.mx / Math.max(1, A.Be) * 0.7, -1, 1);
    }
    c.e = e;
    this.trim = e;
    this.af[1] = e;
    const D3 = -(A.fy * Math.sin(-al) + A.fz * Math.cos(al) * -1) + 0.5 * rho * v * v * table(this.s.cda, v / this.air.a);
    b.setYPR(yaw, al);
    this.T = D3;
    let F2 = 0;
    for (const q of this.s.eng) F2 += this.maxT(q, v / this.air.a, false, v);
    this.thr = clamp(D3 / Math.max(1, F2), 0.05, 1) * (this.hasAb() ? 0.88 : 1);
    this.e.forEach((q) => {
      q.n = clamp(D3 / Math.max(1, F2), 0.05, 1);
      q.rpm = (this.s.eng[0].rpm || 2700) * 0.9;
    });
  }
  /** wing span, for the ground effect and the marks */
  get span() {
    return this.sp || (this.sp = 2 * Math.max(...this.s.surf.filter((q) => q.k === "w").map((q) => q.at[0] + q.b)));
  }
  hasAb() {
    return this.s.eng.some((e) => e.A);
  }
  /** thrust at full dry power (or with reheat) for this Mach number and height */
  maxT(e, M, ab, V) {
    const s = this.air.s, d = s > 0.297 ? Math.pow(s, 0.7) : Math.pow(0.297, 0.7) * s / 0.297, rec = M > 1 ? e.inl ? 1 - 0.075 * Math.pow(M - 1, 1.35) : 1 - 0.24 * Math.pow(M - 1, 1.5) : 1;
    if (e.t === "rocket") return e.F * (1 + 0.14 * (1 - s));
    if (e.t === "fan") return e.F * Math.max(0.05, 0.568 + 0.25 * Math.pow(Math.max(0, 1.2 - M), 3)) * (s > 0.297 ? Math.pow(s, 0.62) : Math.pow(0.297, 0.62) * s / 0.297);
    if (e.t === "jet") return (ab ? e.A * (0.952 + 0.3 * (M - 0.4) * (M - 0.4)) : e.F * (0.907 + 0.262 * Math.pow(Math.abs(M - 0.5), 1.5)) / 0.95) * d * rec;
    if (e.t === "ab") return (ab ? e.A * (0.94 + 0.38 * (M - 0.4) * (M - 0.4)) : e.F * (0.88 + 0.245 * Math.pow(Math.abs(M - 0.6), 1.4)) / 0.9) * d * rec * (1 - 0.42 * sstep(1.75, 2.75, M));
    return this.disc(e.P * this.shaft(e), V, e.d, 0) || 1;
  }
  shaft(e) {
    const s = this.air.s;
    return e.flat ? Math.min(1, s / e.flat) : Math.max(0, s - (1 - s) / 7.55);
  }
  /** thrust of a propeller disc fed with this power, from momentum theory */
  disc(P, V, d, T0) {
    const k = 2 * 1.225 * this.air.s * Math.PI * d * d / 4, Pe = P * 0.86;
    let T = T0 || Math.min(Pe / Math.max(8, V), Math.cbrt(Pe * Pe * k));
    for (let i = 0; i < 4; i++) {
      const r = Math.sqrt(V * V / 4 + Math.max(0, T) / k), f2 = T * (V / 2 + r) - Pe, g = V / 2 + r + T / (2 * k * Math.max(0.5, r));
      T = Math.max(0, T - f2 / g);
    }
    return T;
  }
  /** one physics step */
  step(h2, W2) {
    const b = this.b, s = this.s, R = b.R, A = this.aero;
    this.clock += h2;
    this.was[0] = b.speed;
    this.was[1] = b.vy;
    b.clear();
    isa(b.py, this.air);
    const air2 = this.air, rho = 1.225 * air2.s * (W2.rho || 1);
    this.mass();
    const gz = G0 * Math.pow(6371e3 / (6371e3 + Math.max(0, b.py)), 2);
    b.fy -= b.m * gz;
    this.sh.y -= h2;
    if (this.sh.y <= 0) {
      this.sh.y = this.agl > 300 ? 0.1 : 0.02;
      W2.ground(b.px, b.pz, b.py + 2, g02, true);
      this.sh.s = g02.y;
    }
    this.agl = b.py - s.cg[1] - Math.max(this.sh.s, this.level_);
    const hw = clamp(Math.pow(Math.max(2, this.agl) / 60, 0.16), 0.5, 1.7), G2 = this.gu, ts = (this.turb + 0.03 * Math.hypot(W2.wind[0], W2.wind[2]) * (1 - sstep(300, 1600, this.agl))) * 3.2;
    for (let i = 0; i < 3; i++) {
      const Lt = 60 + Math.min(400, this.agl), k = h2 * Math.max(12, this.V) / Lt;
      G2[i] += -G2[i] * k + ts * Math.sqrt(2 * k) * (Math.random() + Math.random() + Math.random() - 1.5) * 1.15;
    }
    const ax = b.vx - W2.wind[0] * hw - G2[0], ay = b.vy - W2.wind[1] - G2[1] * 0.6, az = b.vz - W2.wind[2] * hw - G2[2];
    const ux = R[0] * ax + R[3] * ay + R[6] * az, uy = R[1] * ax + R[4] * ay + R[7] * az, uz = R[2] * ax + R[5] * ay + R[8] * az, wx = R[0] * b.wx + R[3] * b.wy + R[6] * b.wz, wy = R[1] * b.wx + R[4] * b.wy + R[7] * b.wz, wz = R[2] * b.wx + R[5] * b.wy + R[8] * b.wz;
    const V = this.V = Math.sqrt(ux * ux + uy * uy + uz * uz), M = this.mach = V / air2.a;
    this.ias = V * Math.sqrt(air2.s);
    this.q = 0.5 * rho * V * V;
    this.alpha = V > 2 ? Math.atan2(-uy, -uz) : 0;
    this.beta = V > 2 ? Math.asin(clamp(ux / V, -1, 1)) : 0;
    const gs = this.gs = Math.hypot(b.vx, b.vz);
    this.gam = Math.atan2(b.vy, Math.max(1, gs));
    this.p = -wz;
    this.qr = wx;
    this.r = -wy;
    this.control(h2, gz);
    this.levers(h2);
    this.engines(h2, M, V, rho, wx, wy, wz);
    const bw = this.span, hb = Math.max(0.02, (this.agl + s.surf[0].at[1]) / bw), gnd = Math.pow(16 * hb, 2) / (1 + Math.pow(16 * hb, 2));
    A.run(ux, uy, uz, wx, wy, wz, rho, air2.a, this.c, gnd, this.wash, h2);
    let fx = A.fx, fy = A.fy, fz = A.fz, mx = A.mx, my = A.my, mz = A.mz;
    this.cl = A.CLw;
    this.stall = clamp(1.25 - Math.min(A.xl, A.xr) * 1.45, 0, 1) * (V > 12 ? 1 : 0);
    const Q = 0.5 * rho * V, cd = table(s.cda, M) + this.gear * s.gd * (s.fixed ? 0 : 1) + (this.hurt.body + this.hurt.wl + this.hurt.wr) * 0.4, D3 = Q * cd;
    fx -= D3 * ux;
    fy -= D3 * uy;
    fz -= D3 * uz;
    if (s.bd && !s.spoil && this.brk > 0) {
      const B = Q * s.bd * this.brk, p = s.bat || [0, s.cg[1] + 0.5, s.cg[2] + 1];
      fx -= B * ux;
      fy -= B * uy;
      fz -= B * uz;
      mx += -(p[1] - s.cg[1]) * B * uz + (p[2] - s.cg[2]) * B * uy * 0.3;
    }
    const [L, bwid, bhei, zn, yc] = s.fus, vol = 0.78 * bwid * bhei * L * 0.68;
    mx += rho * vol * 0.82 * -uz * -uy;
    my += rho * vol * 0.82 * -uz * ux;
    for (let i = 0; i < 5; i++) {
      const z = zn + L * (i + 0.5) / 5 - s.cg[2], t = 1 - Math.pow(Math.abs(i - 2) / 2.6, 3) * 0.8, cx = ux + wy * z, cy = uy - wx * z, cc = Math.hypot(cx, cy), k = -0.5 * rho * 0.72 * cc * L / 5 * t, Fx = k * cx * bhei, Fy = k * cy * bwid;
      fx += Fx;
      fy += Fy;
      mx += -z * Fy;
      my += z * Fx;
      mz -= (yc - s.cg[1]) * Fx;
    }
    b.fx += R[0] * fx + R[1] * fy + R[2] * fz;
    b.fy += R[3] * fx + R[4] * fy + R[5] * fz;
    b.fz += R[6] * fx + R[7] * fy + R[8] * fz;
    b.torqueB(mx, my, mz);
    this.legs(h2, W2);
    b.step(h2);
    this.touchHull(h2, W2);
    const nz = (R[1] * b.ax + R[4] * (b.ay + gz) + R[7] * b.az) / G0;
    this.nz += (nz - this.nz) * Math.min(1, h2 * 14);
    this.ny += ((R[0] * b.ax + R[3] * (b.ay + gz) + R[6] * b.az) / G0 - this.ny) * Math.min(1, h2 * 10);
    this.strain(h2);
  }
  // ---------------------------------------------------------------- engines
  engines(h2, M, V, rho, wx, wy, wz) {
    const s = this.s, b = this.b, ab0 = this.hasAb(), dry = ab0 ? clamp(this.thr / 0.88, 0, 1) : this.thr, wet = ab0 ? clamp((this.thr - 0.9) / 0.1, 0, 1) : 0;
    let sum = 0, j = 0;
    const f0 = this.fuel, tank = f0 > 0;
    s.eng.forEach((e, i) => {
      const q = this.e[i], on = tank && !q.dead;
      let T = 0, mx = 0, my = 0, mz = 0;
      const p = [e.at[0] - s.cg[0], e.at[1] - s.cg[1], e.at[2] - s.cg[2]];
      if (e.t === "prop" || e.t === "cs") {
        const D3 = e.d, w0 = e.rpm / 9.5493, dir = e.dir || 1, w = this.wash[j++], Ax = Math.PI * D3 * D3 / 4;
        let P = 0, om = q.rpm / 9.5493;
        q.n += ((on ? dry : 0) - q.n) * Math.min(1, h2 / (e.up * (1.2 - q.n * 0.7)));
        const I = 0.55 * Math.pow(D3 / 1.9, 4.2) * (e.t === "cs" ? 1.6 : 1) * 1.3;
        if (e.t === "prop") {
          const n = Math.max(1, om / 6.2832), Jd = V / (n * D3), r2 = Math.pow(Jd / 1.03, 2), ct = 0.092 * (1 - Math.pow(Jd, 2.6)), cp = 0.0575 * Math.max(0.05, 1 - 0.03 * r2 - 0.6 * r2 * r2), Qp = cp * rho * n * n * Math.pow(D3, 5) / 6.2832;
          const full = e.P / w0 * this.shaft(e), Qe = on ? full * (0.075 + 0.925 * Math.pow(q.n, 0.85)) * clamp(1.3 - 0.3 * om / w0, 0.6, 1.15) - full * 0.055 * om / w0 : -full * 0.12 * Math.sign(om);
          om += (Qe - Qp) / I * h2;
          if (om < 0) om = 0;
          T = ct * rho * n * n * Math.pow(D3, 4);
          P = Qp * om;
        } else {
          P = on ? e.P * this.shaft(e) * (0.06 + 0.94 * Math.pow(q.n, 1.1)) : 0;
          om += ((on ? w0 * (0.72 + 0.28 * Math.min(1, q.n * 2.2)) : w0 * 0.1) - om) * Math.min(1, h2 * 1.6);
          T = P > 0 ? this.disc(P, V, D3, q.T > 0 ? q.T : 0) : -0.5 * rho * V * V * Ax * 0.04;
          if (q.n < 0.08 && V > 25) T -= 0.5 * rho * V * V * Ax * 0.035;
          T = Math.min(T, 0.22 * rho * om * om * Math.pow(D3, 4) / 39.5);
        }
        q.rpm = om * 9.5493;
        const vi = -V / 2 + Math.sqrt(Math.max(0, V * V / 4 + T / (2 * rho * Ax))), Qs = om > 5 ? P / om : 0;
        w.v = 1.7 * vi;
        w.w = dir * Math.min(14, Qs / (rho * Ax * Math.max(4, V + vi) * D3 * 0.33)) * 0.55;
        const H2 = I * om * dir, al = clamp(this.alpha, -0.5, 0.5), be = clamp(this.beta, -0.5, 0.5);
        mz += Qs * dir;
        my += T * D3 * 0.16 * Math.sin(al) * dir;
        mx += T * D3 * 0.16 * Math.sin(be) * dir;
        mx += H2 * wy;
        my += -H2 * wx;
        if (q.n > 0.02 && on) this.fuel -= P * 84e-9 * h2;
      } else if (e.t === "rocket") {
        q.n += ((on && dry > 0.02 ? Math.max(0.4, dry) : 0) - q.n) * Math.min(1, h2 / e.up);
        T = this.maxT(e, M, false, V) * q.n;
        this.fuel -= T * e.sfc * h2;
      } else {
        const tg = on ? dry : 0, fast = 0.55 + 1.9 * q.n;
        q.n += clamp((tg - q.n) * fast / e.up, -0.9 / e.up, 0.9 / e.up) * h2;
        q.ab += ((on && wet > 0 && q.n > 0.9 ? 0.25 + 0.75 * wet : 0) - q.ab) * Math.min(1, h2 * 3.2);
        const mil = this.maxT(e, M, false, V), idle = 0.055 * (1 - Math.min(1.6, M * 1.7));
        T = mil * (idle + (1 - idle) * Math.pow(q.n, 1.35));
        if (e.A && q.ab > 0.01) T += (this.maxT(e, M, true, V) - mil) * q.ab;
        if (!on) T = -0.5 * rho * V * V * 0.02 * (e.r || 0.5);
        if (this.revOn && s.rev) T = -Math.abs(T) * 0.42;
        this.fuel -= Math.max(0, T) * (q.ab > 0.05 && e.sfcA ? e.sfcA : e.sfc) * h2;
      }
      q.T = T;
      sum += T;
      let fy = 0;
      if (e.tv) {
        const lim = e.tv * DEG, tv = clamp(-this.c.e, -1, 1) * lim * (1 - 0.6 * sstep(0.9, 1.6, M));
        q.tv += clamp(tv - q.tv, -1.2 * h2, 1.2 * h2);
        fy = T * Math.sin(q.tv);
      }
      b.pushB(0, fy, -T * Math.cos(q.tv), p[0], p[1], p[2]);
      b.torqueB(mx, my, mz);
    });
    this.T = sum;
    if (this.inf) this.fuel = f0 > 0 ? f0 : this.s.fuel;
    else if (this.fuel < 0) this.fuel = 0;
  }
  /** pitching moment per unit of elevator that the swinging nozzles add */
  tvB() {
    let k = 0;
    this.s.eng.forEach((e, i) => {
      if (e.tv) k += Math.max(0, this.e[i].T) * Math.sin(e.tv * DEG) * (e.at[2] - this.s.cg[2]) * (1 - 0.6 * sstep(0.9, 1.6, this.mach));
    });
    return k;
  }
  // ---------------------------------------------------------------- levers that take time
  levers(h2) {
    const s = this.s, c = this.c, V = this.ias;
    if (!s.fixed) {
      const tg = this.gearDn ? 1 : 0;
      this.gear += clamp(tg - this.gear, -h2 / (s.tGear || 6), h2 / (s.tGear || 6));
    }
    const ft = this.flap();
    c.f += clamp(ft - c.f, -h2 / s.tFlap, h2 / s.tFlap);
    const lt = s.lef ? sstep(3 * DEG, 15 * DEG, this.alpha) * (1 - sstep(0.7, 1.1, this.mach)) : Math.min(1, ft * 2.2);
    c.l += clamp(lt - c.l, -h2 * (s.lef ? 1.6 : 0.25), h2 * (s.lef ? 1.6 : 0.25));
    const idle = this.thr < 0.06;
    if (this.wow && s.spoil && idle && this.gs > 14 && this.wowT > 0.15) this.dump = true;
    if (!idle || this.gs < 8) this.dump = false;
    const bt = this.dump ? 1 : this.sb ? s.spoil ? 0.55 : 1 : 0;
    this.brk += clamp(bt - this.brk, -h2 * 1.1, h2 * (this.dump ? 2.6 : 1.1));
    if (s.spoil) c.s = this.brk;
    this.hook += clamp((this.hookDn ? 1 : 0) - this.hook, -h2, h2);
    this.revOn = !!s.rev && this.wow && idle && this.brake > 0.25 && this.gs > 26;
  }
  // ---------------------------------------------------------------- flight controls
  control(h2, gz) {
    const s = this.s, b = this.b, R = b.R, st = this.stick, V = Math.max(12, this.V), A = this.aero, real = this.law === "real", easy = this.law === "easy", direct = real && !s.fbw, fly = !this.wow || this.gs > s.vr * 0.55;
    const w = 45, F2 = Math.min(1, w * h2), act = this.c;
    const P = [this.p, this.qr, this.r], acts = [act.a, act.e, act.r];
    for (let i = 0; i < 3; i++) {
      this.pd[i] += ((P[i] - this.pp[i]) / h2 - this.pd[i]) * F2;
      this.pp[i] = P[i];
      this.af[i] += (acts[i] - this.af[i]) * F2;
    }
    let a = st.r, e = st.p, r = st.y;
    const phi = b.roll, th = b.pitch, H2 = this.hold;
    if (this.wreck) {
      a = e = r = 0;
    } else if (direct && !this.want) {
      e = clamp(st.p + this.trim, -1, 1);
    } else if (!fly) {
      a = clamp(st.r - phi * 1.5, -1, 1);
      e = clamp(st.p * 0.8, -1, 1);
      r = this.keep();
    } else {
      const W2 = this.want, K = G0 / V, up = R[4], sP = Math.abs(st.p) > 0.02, sR = Math.abs(st.r) > 0.02, lim = this.wow ? 6 : s.roll;
      let pc;
      if (W2) {
        pc = clamp((W2.b - phi) * 1.6, -s.bank * 0.5 * DEG, s.bank * 0.5 * DEG);
        H2.b = phi;
      } else if (easy) {
        const bc = sR ? st.r * s.bank * DEG : this.level ? 0 : H2.b;
        pc = clamp((bc - phi) * 2.4, -s.roll * 0.62 * DEG, s.roll * 0.62 * DEG);
        if (sR) {
          if (Math.abs(phi) > s.bank * 1.25 * DEG) pc = clamp((bc - phi) * 2.4, -s.roll * DEG, s.roll * DEG);
          H2.b = clamp(phi, -s.bank * DEG, s.bank * DEG);
          H2.rolling = true;
        }
      } else {
        if (sR) {
          pc = st.r * Math.abs(st.r) ** 0.35 * lim * DEG;
          H2.rolling = true;
        } else {
          if (H2.rolling) {
            H2.b = phi + this.p * 0.12;
            H2.rolling = false;
          }
          const t = this.level && !real ? 0 : H2.b;
          let d = t - phi;
          if (d > Math.PI) d -= 6.2832;
          if (d < -Math.PI) d += 6.2832;
          pc = clamp(d * 2.2, -s.roll * 0.4 * DEG, s.roll * 0.4 * DEG);
        }
      }
      const cap = this.q * A.Sw * this.clMax() / (b.m * G0), gm = Math.min(s.g[1] * (easy ? 0.8 : 1), Math.max(1.05, cap)), gn = Math.max(s.g[0] * (easy ? 0.4 : 0.9), -cap * 0.7), cph = Math.cos(phi), turn = 1 - sstep(62 * DEG, 82 * DEG, Math.abs(phi));
      const n0 = real ? Math.max(-1, Math.min(1, up / Math.max(0.3, Math.abs(Math.cos(th))) * 1)) : lerp(up, Math.cos(this.gam) / Math.max(0.36, cph), turn);
      let nc;
      if (W2) {
        nc = n0 + clamp((W2.g - this.gam) * V / G0 * 0.75, -0.55, 0.75);
        H2.g = this.gam;
      } else if (sP) {
        nc = st.p > 0 ? n0 + st.p * (gm - n0) * (st.p < 1 ? 0.35 + 0.65 * st.p : 1) : n0 + st.p * (n0 - gn) * (0.4 - 0.6 * st.p);
        H2.pitching = true;
        H2.g = this.gam;
      } else {
        if (H2.pitching) {
          H2.pitching = false;
          H2.g = this.gam;
        }
        if (this.level && !real) H2.g += clamp(-H2.g, -0.045 * h2 * 8, 0.045 * h2 * 8);
        nc = n0 + (real ? 0 : clamp((H2.g - this.gam) * V / G0 * 0.8, -0.6, 0.8) * turn);
      }
      if (this.wow) {
        const top = (s.cls === "jet" ? 13 : s.cls === "prop" ? 11 : 10.5) * DEG, tc = this.gs < s.vr * 0.8 ? 0 : W2 ? 0.15 : clamp(st.p * 17 * DEG, 0, top);
        const qc = clamp((tc - th) * 1.4, -4 * DEG, (s.cls === "jet" ? 7 : 4) * DEG);
        e = this.inv_(1, qc, s.kq, A.Be + this.tvB(), b.ix, h2);
        a = this.inv_(0, clamp((st.r * 4 * DEG - phi) * 2, -0.2, 0.2), s.kp, A.Ba, b.iz, h2);
        r = clamp(this.keep() - this.r * 0.8, -1, 1);
        H2.b = 0;
        H2.g = 0.06;
      } else {
        nc = clamp(nc, Math.min(gn, n0), Math.max(gm, 0.3));
        let qc = K * (nc - up) + (nc - this.nz) * Math.min(0.32, K * 1.4);
        const aM = s.am * (easy ? 0.86 : 1) * DEG, base = K * (this.nz - up);
        qc = Math.min(qc, base + (aM - this.alpha) * 2.1);
        qc = Math.max(qc, base + (-s.am * 0.45 * DEG - this.alpha) * 2.1);
        if (easy || W2) {
          const slow = sstep(1.12, 0.98, this.ias / this.vs1());
          qc -= slow * 0.12 * (1 - sstep(4, 30, 30 - this.agl));
        }
        this.n1 = nc;
        const bc = -st.y * 11 * DEG, rc = K * Math.sin(phi) * Math.cos(th) + (this.beta - bc) * 1.6;
        const pd = pc;
        e = this.inv_(1, qc, s.kq, A.Be + this.tvB(), b.ix, h2);
        a = this.inv_(0, pd, s.kp, A.Ba, b.iz, h2);
        r = this.inv_(2, rc, s.kr, A.Br, b.iy, h2);
      }
    }
    const v = s.act * h2, k = this.hurt;
    act.a += clamp(clamp(a, -1, 1) - act.a, -v, v);
    act.e += clamp(clamp(e, -1, 1) * (1 - k.t * 0.6) - act.e, -v, v);
    act.r += clamp(clamp(r, -1, 1) - act.r, -v * 1.4, v * 1.4);
  }
  /** runway heading: held while the pedals are free, so torque and crosswind do not push the plane off the centre line */
  keep() {
    const y = this.stick.y, w = this.b.yaw;
    if (Math.abs(y) > 0.03 || this.gs < 2.5) {
      this.hdg = w;
      return y;
    }
    let d = this.hdg - w;
    if (d > Math.PI) d -= 6.2832;
    if (d < -Math.PI) d += 6.2832;
    return clamp(d * 5 - this.r * 1.2, -0.8, 0.8);
  }
  /** incremental inversion: how far to move the surface from where it is to get the wanted rate */
  inv_(i, want, k, B, J, _h) {
    const q = Math.max(this.q, 250), min = this.bmin[i] * q;
    const eff = Math.max(B, min) / J;
    return clamp(this.af[i] + clamp((k * (want - this.pp[i]) - this.pd[i]) / eff, -1.2, 1.2), -1, 1);
  }
  /** highest lift coefficient with the flaps as they are */
  clMax() {
    return this.clm0 + (this.clm1 - this.clm0) * this.c.f;
  }
  /** stalling speed (EAS) now, at one g */
  vs1() {
    return Math.sqrt(2 * this.b.m * G0 / (1.225 * this.aero.Sw * this.clMax()));
  }
  /** measures the wing once: highest lift clean and with flaps, control power */
  calibrate() {
    const A = this.aero, c = { a: 0, e: 0, r: 0, f: 0, l: 0, s: 0 }, v = this.s.vref, best = (f2) => {
      let m = 0;
      for (let a = 2; a <= this.s.am + 1; a += 0.5) {
        const al = a * DEG;
        c.f = f2;
        c.l = this.s.lef ? sstep(3, 15, a) : Math.min(1, f2 * 2.2);
        A.run(0, -v * Math.sin(al), -v * Math.cos(al), 0, 0, 0, 1.225, 340, c, 1, [], 0);
        A.run(0, -v * Math.sin(al), -v * Math.cos(al), 0, 0, 0, 1.225, 340, c, 1, [], 0);
        m = Math.max(m, (A.fy * Math.cos(al) - A.fz * Math.sin(al)) / (0.5 * 1.225 * v * v * A.Sw));
      }
      return m;
    };
    this.clm0 = best(0);
    this.clm1 = best(1);
    c.f = c.l = 0;
    A.run(0, -v * 0.05, -v, 0, 0, 0, 1.225, 340, c, 1, [], 0);
    const q = 0.5 * 1.225 * v * v;
    this.bmin = [A.Ba * 0.12 / q, A.Be * 0.15 / q, A.Br * 0.15 / q];
    for (let i = 0; i < A.n; i++) A.d[i * 35 + 21] = 1;
    A.eps = 0;
    return this;
  }
  // ---------------------------------------------------------------- legs, belly, water
  legs(h2, W2) {
    const b = this.b, s = this.s, was = this.wow;
    let on = 0, main = false;
    if (this.gear > 0.97 && this.agl < 12) {
      const vs = -b.vy;
      this.w.forEach((w, i) => {
        if (w.broken) {
          w.on = false;
          w.Fz = 0;
          return;
        }
        const q = s.gear[i];
        w.strut(b, W2, h2);
        if (w.on) {
          on++;
          if (q.at[2] > s.cg[2] || s.gear.length < 3) main = true;
        }
        if (q.steer) {
          const lim = lerp(q.steer, 5, sstep(4, 34, this.gs)) * DEG, t = clamp(this.law === "real" ? this.stick.y : this.keep(), -1, 1) * lim;
          w.steer += clamp(t - w.steer, -1.2 * h2, 1.2 * h2);
        }
        const skid = w.on && Math.abs(w.vx) > 3 && w.w * w.s.R < Math.abs(w.vx) * 0.84, pr = (this.park ? 1 : this.brake) * (q.brake ?? 0), Tb = pr * w.s.F0 * 0.62 * q.R * (skid ? 0.15 : 1);
        w.spin(0, Tb, h2 / 2);
        w.spin(0, Tb, h2 / 2);
        if (w.on) b.push(w.ex * w.Fx + w.rx * w.Fy, w.ey * w.Fx + w.ry * w.Fy, w.ez * w.Fx + w.rz * w.Fy, w.cx, w.cy, w.cz);
        w.heat(h2, 20, this.gs);
        if (w.Fz > w.s.F0 * 5.4 && vs > 3.8 && !this.inv) {
          w.broken = true;
          const n = q.id;
          this.hurt[n] = 1;
          this.bangs.push({ v: vs, x: w.px, y: w.py, z: w.pz, k: 3 });
        }
      });
    } else for (const w of this.w) {
      w.on = false;
      w.Fz = 0;
      w.w *= 1 - h2 * 0.4;
      w.ang += w.w * h2;
      w.c += (-w.s.dn - w.c) * Math.min(1, h2 * 6);
      w.wv = b.vy;
      w.hb = -0.02;
    }
    this.wow = main;
    this.wowT = main ? this.wowT + h2 : 0;
    this.air_ = on ? 0 : this.air_ + h2;
    if (main && !was && this.air_ === 0 && this.fl > 1.2) {
      this.touch = { vs: -this.lastVy, v: this.ias, p: b.pitch, b: b.roll, t: 0, x: b.px, z: b.pz, g: this.nz };
      this.fl = 0;
      this.onTouch?.();
    }
    if (this.touch) {
      this.touch.t += h2;
      if (this.touch.t < 0.6) this.touch.g = Math.max(this.touch.g, this.nz);
    }
    if (!on) this.fl += h2;
    else this.fl = 0;
    this.lastVy = b.vy;
  }
  touchHull(h2, W2) {
    const b = this.b, s = this.s, R = b.R, r = s.fus[0] * 0.7 + 3, sea = W2.sea?.(b.px, b.pz) ?? -1e9;
    this.level_ = sea;
    this.onWater = sea > -1e8;
    if (this.agl > r && !(this.onWater && b.py - sea < r)) return;
    const n = s.hull.length, area = s.fus[0] * s.fus[1] * 0.9 / n;
    let wet = 0;
    for (const p of s.hull) {
      const x = p[0] - s.cg[0], y = p[1] - s.cg[1], z = p[2] - s.cg[2], ox = R[0] * x + R[1] * y + R[2] * z, oy = R[3] * x + R[4] * y + R[5] * z, oz = R[6] * x + R[7] * y + R[8] * z, d = sea - (b.py + oy);
      if (d > 0) {
        wet++;
        const vx = b.vx + b.wy * oz - b.wz * oy, vy = b.vy + b.wz * ox - b.wx * oz, vz = b.vz + b.wx * oy - b.wy * ox, V = Math.hypot(vx, vz), A = p[3] === 1 ? area * 0.5 : area;
        this.dip(d, V, vy, b.px + ox, b.pz + oz, h2);
        const cap = b.m * 45 / n, up = clamp(1025 * G0 * A * Math.min(d, s.fus[2]) * (1 - this.float) + 512 * A * ((vy < 0 ? 1 : -0.5) * vy * vy + V * V * 0.012 * Math.min(1, d / 0.3) + (vy < 0 ? 0.3 * V * -vy : 0)), -cap, cap), back = Math.min(cap / Math.max(1, V), 512 * A * V * (45e-4 + 0.075 * Math.min(1.4, d)) + b.m * 0.16 / n * (0.4 + this.float));
        b.hit(0, up * h2, 0, ox, oy, oz);
        b.hit(-back * vx * h2, 0, -back * vz * h2, ox * 0.5, oy * 0.3, oz * 0.5);
      }
      const v = hullPoint(b, W2, x, y, z, g02, p[3] === 1 ? 0.5 : 0.42, 0.05);
      if (v > 0.4) this.bang(d > 0 ? v * 0.5 : v, p[3], b.px + ox, b.py + oy, b.pz + oz);
      else if (v > 0 && b.speed > 4 && Math.random() < h2 * 30) this.bangs.push({ v: 0.5, x: b.px + ox, y: b.py + oy, z: b.pz + oz, k: 9 });
    }
    if (this.onWater && this.gear > 0.5) for (let i = 0; i < this.w.length; i++) {
      const w = this.w[i], q = s.gear[i];
      if (w.broken) continue;
      const x = q.at[0] - s.cg[0], y = q.at[1] - s.cg[1], z = q.at[2] - s.cg[2], ox = R[0] * x + R[1] * y + R[2] * z, oy = R[3] * x + R[4] * y + R[5] * z, oz = R[6] * x + R[7] * y + R[8] * z, d = sea - (b.py + oy) + q.R;
      if (d < 0.05) continue;
      const V = Math.hypot(b.vx, b.vz), F2 = Math.min(b.m * 30, 512 * V * V * q.R * q.W * q.n * 1.5 * Math.min(1, d / q.R));
      if (V > 0.5) b.hit(-F2 * b.vx / V * h2, 0, -F2 * b.vz / V * h2, ox, oy, oz);
      wet += 0.34;
      this.dip(d, V, b.vy, b.px + ox, b.pz + oz, h2);
      if (F2 > w.s.F0 * 5 && !this.inv && (this.dig += h2) > 0.09) {
        this.dig = 0;
        w.broken = true;
        this.hurt[q.id] = 1;
        this.bangs.push({ v: 5, x: b.px + ox, y: sea, z: b.pz + oz, k: 3 });
      }
    }
    this.seen -= h2;
    if (wet >= 1) {
      b.wx *= 1 - h2 * 1.1;
      b.wy *= 1 - h2 * 1.1;
      b.wz *= 1 - h2 * 1.1;
      this.float = Math.min(1, this.float + h2 * (this.wreck ? 0.12 : 0.04));
      this.soak += h2;
      if (this.soak > 0.7) for (const e of this.e) e.dead = true;
    } else {
      this.soak = Math.max(0, this.soak - h2 * 0.5);
      if (!wet) this.float = Math.max(0, this.float - h2 * 0.02);
    }
  }
  /** a part goes into the water: spray, and a blow when it is hit hard. Fast, water is as hard as ground. */
  dip(d, V, vy, x, z, h2) {
    const sp = Math.hypot(V, vy);
    if (sp < 6 || d > 0.5 + sp * h2 * 2 || this.seen > 0) return;
    this.seen = 0.1;
    this.bangs.push({ v: Math.max(-vy * 1.6, sp * 0.07), x, y: this.level_, z, k: 6 });
    if (this.inv) return;
    const blow = Math.max(-vy > 4 ? -vy * 2 : 0, V > this.s.vref * 1.45 ? V * 0.17 : 0);
    if (blow > 6) this.smash(blow, "w");
    else this.hurt.body = Math.min(1, this.hurt.body + sp * 6e-4);
  }
  /** a hard contact: scrapes are survivable, only very hard ones end the flight */
  bang(v, k, x, y, z) {
    this.bangs.push({ v, x, y, z, k });
    if (this.inv) return;
    const H2 = this.hurt;
    if (k === 1) {
      if (v > 3) {
        const l = (x - this.b.px) * this.b.R[0] + (z - this.b.pz) * this.b.R[6] < 0;
        if (l) H2.wl = Math.min(1, H2.wl + v * 0.05);
        else H2.wr = Math.min(1, H2.wr + v * 0.05);
        this.aero.gl = 1 - 0.55 * H2.wl;
        this.aero.gr = 1 - 0.55 * H2.wr;
      }
    } else if (k === 2) {
      if (v > 3) {
        H2.t = Math.min(1, H2.t + v * 0.05);
        this.aero.gt = 1 - 0.5 * H2.t;
      }
    } else if (k === 3 && v > 3.5) {
      let best = 0, d = 1e9;
      this.s.eng.forEach((e, i) => {
        const q = this.b.R, ex = e.at[0] - this.s.cg[0], ez = e.at[2] - this.s.cg[2], dx = this.b.px + q[0] * ex + q[2] * ez - x, dz = this.b.pz + q[6] * ex + q[8] * ez - z, D3 = dx * dx + dz * dz;
        if (D3 < d) {
          d = D3;
          best = i;
        }
      });
      this.e[best].dead = true;
    }
    if (v > 7) this.smash(v);
    else if (v > 2.5) H2.body = Math.min(1, H2.body + v * 0.04);
  }
  /** something solid was run into: v closing speed, k the part (0 body, 1 left wing, 2 right wing, 3 tail, 4 leg) */
  struck(v, k, x, y, z, leg = 0) {
    const old = this.sore[k];
    if (this.clock - old[1] < 0.16 && v < old[0] * 1.3) return;
    this.sore[k] = [v, this.clock];
    if (v > 0.7) this.bangs.push({ v, x, y, z, k: k === 4 ? 3 : k === 3 ? 2 : k ? 1 : 0 });
    if (this.inv || v < 1.5) return;
    const H2 = this.hurt;
    if (k === 4) {
      if (v > 5) {
        this.w[leg].broken = true;
        H2[this.s.gear[leg].id] = 1;
      }
      return;
    }
    if (k === 1) {
      H2.wl = Math.min(1, H2.wl + v * 0.06);
      this.aero.gl = 1 - 0.7 * H2.wl;
    } else if (k === 2) {
      H2.wr = Math.min(1, H2.wr + v * 0.06);
      this.aero.gr = 1 - 0.7 * H2.wr;
    } else if (k === 3) {
      H2.t = Math.min(1, H2.t + v * 0.06);
      this.aero.gt = 1 - 0.6 * H2.t;
    }
    if (v > (k ? 13 : 7)) this.smash(v * (k ? 0.95 : 1.6), "b");
    else H2.body = Math.min(1, H2.body + v * 0.02);
  }
  /** an engine has gone out (or there is nothing left to burn) and could be lit again */
  get out() {
    return !this.wreck && !(this.float > 0.05) && (this.fuel <= 0 || this.e.some((e) => e.dead));
  }
  relight() {
    if (this.fuel <= 0) this.fuel = Math.max(20, this.s.fmax * 0.15);
    for (const e of this.e) if (e.dead) {
      e.dead = false;
      e.n = Math.max(e.n, 0.04);
    }
  }
  smash(v, k = "g") {
    const H2 = this.hurt;
    H2.body = Math.min(1, H2.body + v * 0.06);
    if (this.wreck) return;
    if (v > 11) {
      this.wreck = true;
      this.fate = { v: this.was[0], vs: this.was[1], n: Math.max(Math.abs(this.nz), Math.min(180, v * 2.4)), k };
      this.aero.gl = Math.min(this.aero.gl, 0.3) * (0.5 + Math.random() * 0.5);
      this.aero.gr = Math.min(this.aero.gr, 0.3) * (0.5 + Math.random() * 0.5);
      this.aero.gt = Math.min(this.aero.gt, 0.45);
      for (const e of this.e) e.dead = true;
      for (const w of this.w) if (Math.random() < 0.7) w.broken = true;
      if (v > 26 && this.fuel > 5) this.burning = 1;
    }
  }
  /** loads beyond the limit bend the wing; far beyond, it breaks */
  strain(h2) {
    if (this.inv) return;
    const s = this.s, n = this.nz, hi = s.g[1] * 1.5, lo = s.g[0] * 1.5;
    if (n > hi || n < lo) {
      const o = Math.max(n - hi, lo - n);
      const k = o * h2 * 1.6;
      this.hurt.wl = Math.min(1, this.hurt.wl + k);
      this.hurt.wr = Math.min(1, this.hurt.wr + k * 0.7);
      this.aero.gl = 1 - 0.55 * this.hurt.wl;
      this.aero.gr = 1 - 0.55 * this.hurt.wr;
    }
    if (this.gear > 0.3 && !s.fixed && this.ias > s.vle * 1.25 && Math.random() < h2 * 0.3) {
      const i = Math.random() * this.w.length | 0;
      if (!this.w[i].broken) {
        this.w[i].broken = true;
        this.hurt[s.gear[i].id] = 1;
        this.bangs.push({ v: 4, x: this.b.px, y: this.b.py, z: this.b.pz, k: 3 });
      }
    }
  }
};

// src/game/planes.ts
var PLANES = [
  {
    id: "cessna",
    n: "\uC138\uC2A4\uB098 172",
    sub: "\uB2E8\uBC1C \uD504\uB85C\uD3A0\uB7EC\uAE30",
    pack: "cessna",
    cls: "prop",
    m: 960,
    fuel: 110,
    fmax: 144,
    J: [1900, 2720, 1330],
    cg: [0, 1.18, 0],
    fixed: true,
    surf: [{ k: "w", at: [0, 2.02, -0.03], b: 5.5, cr: 1.7, ct: 1.24, sw: 0, di: 1.7, inc: 1.6, tw: -2.6, n: 10, a0: -2.2, as: 19.8, st: 32, cd0: 85e-4, cm: -0.045, fl: [{ ch: "f", y0: 0.08, y1: 0.52, c: 0.34, max: 34 }, { ch: "a", y0: 0.54, y1: 0.97, c: 0.22, max: 18 }] }, { k: "h", at: [0, 1.32, 4.42], b: 1.72, cr: 1.22, ct: 0.76, sw: 5, inc: -2.4, as: 17, cd0: 8e-3, dw: 0.8, fl: [{ ch: "e", y0: 0, y1: 1, c: 0.42, max: 26 }] }, { k: "v", one: true, at: [0, 1.42, 4.35], b: 1.5, cr: 1.5, ct: 0.8, sw: 35, as: 19, cd0: 8e-3, fl: [{ ch: "r", y0: 0, y1: 1, c: 0.4, max: 17 }] }],
    eng: [{ t: "prop", at: [0, 1.3, -2.1], F: 2650, P: 134e3, d: 1.93, rpm: 2700, up: 0.5, sfc: 0 }],
    gear: [{ id: "n", at: [0, 0.19, -1.2], R: 0.19, W: 0.13, n: 1, up: 0.14, dn: 0.1, steer: 28 }, { id: "l", at: [-1.27, 0.21, 0.44], R: 0.21, W: 0.16, n: 1, up: 0.16, dn: 0.12, brake: 1 }, { id: "r", at: [1.27, 0.21, 0.44], R: 0.21, W: 0.16, n: 1, up: 0.16, dn: 0.12, brake: 1 }],
    cda: [[0, 0.38], [0.3, 0.39]],
    gd: 0,
    bd: 0,
    fus: [7.2, 1.07, 1.3, -2, 1.3],
    hull: [[0, 0.72, -1.9, 0], [0, 0.62, 0.4, 0], [0, 0.95, 5.4, 2], [-5.5, 2.2, 0, 1], [5.5, 2.2, 0, 1], [0, 2.6, 5.7, 2], [0, 2.3, 0, 4], [0, 0.4, -2.15, 3]],
    g: [-1.52, 3.8],
    am: 17,
    vmo: 84,
    mmo: 0.3,
    vle: 99,
    vfe: 44,
    vs: 26,
    vr: 28.5,
    vref: 33.5,
    roll: 65,
    bank: 40,
    kp: 5,
    kq: 4.5,
    kr: 2.6,
    act: 3.5,
    flaps: [0, 0.33, 0.66, 1],
    tFlap: 6,
    eye: [-0.25, 1.72, -0.35],
    mark: "N"
  },
  {
    id: "a320",
    n: "A320",
    sub: "\uC5EC\uAC1D\uAE30",
    pack: "a320",
    cls: "air",
    m: 55600,
    fuel: 8400,
    fmax: 18700,
    J: [378e4, 488e4, 128e4],
    cg: [0, 3.5, 0],
    fbw: true,
    rev: true,
    spoil: true,
    tGear: 9,
    surf: [{ k: "w", at: [0, 2.75, -2.8], b: 6.3, cr: 6.5, ct: 3.95, sw: 19, di: 5, inc: 4.2, tw: -1.5, n: 4, a0: -2.6, as: 17.2, st: 34, cd0: 62e-4, cm: -0.06, ar: 9.6, fl: [{ ch: "l", y0: 0.25, y1: 1, c: 0.15, max: 8 }, { ch: "f", y0: 0.28, y1: 1, c: 0.3, max: 38 }] }, { k: "w", at: [6.28, 3.3, -0.63], b: 10.75, cr: 3.95, ct: 1.6, sw: 24.5, di: 5, inc: 2.7, tw: -3, n: 7, a0: -2.6, as: 17.2, st: 30, cd0: 62e-4, cm: -0.06, ar: 9.6, fl: [{ ch: "l", y0: 0, y1: 1, c: 0.15, max: 8 }, { ch: "f", y0: 0, y1: 0.6, c: 0.3, max: 38 }, { ch: "s", y0: 0, y1: 0.58, c: 0.2, max: 50 }, { ch: "a", y0: 0.68, y1: 0.92, c: 0.24, max: 22 }, { ch: "a", y0: 0.15, y1: 0.5, c: 0.1, max: 8 }] }, { k: "h", at: [0, 4.9, 15.3], b: 6.22, cr: 3.7, ct: 1.3, sw: 29, di: 6, inc: -1, as: 16, dw: 0.95, all: { e: 3 }, fl: [{ ch: "e", y0: 0.1, y1: 1, c: 0.3, max: 24 }] }, { k: "v", one: true, at: [0, 5.6, 13.1], b: 6, cr: 5.3, ct: 1.9, sw: 35, as: 19, fl: [{ ch: "r", y0: 0, y1: 1, c: 0.3, max: 24 }] }],
    eng: [{ t: "fan", at: [-5.75, 1.75, -4.3], F: 12e4, up: 2.1, sfc: 155e-7, r: 0.8 }, { t: "fan", at: [5.75, 1.75, -4.3], F: 12e4, up: 2.1, sfc: 155e-7, r: 0.8 }],
    gear: [{ id: "n", at: [0, 0.38, -11.69], R: 0.38, W: 0.22, n: 2, up: 0.18, dn: 0.25, steer: 75 }, { id: "l", at: [-3.8, 0.57, 0.95], R: 0.57, W: 0.41, n: 2, up: 0.2, dn: 0.27, brake: 1 }, { id: "r", at: [3.8, 0.57, 0.95], R: 0.57, W: 0.41, n: 2, up: 0.2, dn: 0.27, brake: 1 }],
    cda: [[0, 1.12], [0.68, 1.14], [0.78, 1.36], [0.82, 2], [0.86, 3.6], [0.9, 6.4], [0.96, 10], [1.05, 14], [1.4, 13]],
    gd: 2.3,
    bd: 0,
    fus: [37.5, 3.95, 4.14, -16.8, 3.6],
    hull: [[0, 2.2, -16.2, 0], [0, 1.65, -8, 0], [0, 1.5, 0, 0], [0, 1.6, 8, 0], [0, 2.8, 14.5, 2], [0, 4.4, 20, 2], [-17.5, 5.2, 4.8, 1], [17.5, 5.2, 4.8, 1], [-5.75, 0.62, -4.3, 3], [5.75, 0.62, -4.3, 3], [0, 5.7, -4, 4], [0, 11.7, 19, 4]],
    g: [-1, 2.5],
    am: 17,
    vmo: 180,
    mmo: 0.82,
    vle: 129,
    vfe: 91,
    vs: 76,
    vr: 72,
    vref: 70,
    roll: 16,
    bank: 33,
    kp: 2,
    kq: 1.7,
    kr: 1,
    act: 1.3,
    flaps: [0, 0.28, 0.5, 0.75, 1],
    tFlap: 11,
    eye: [-0.53, 4.55, -14.4]
  },
  {
    id: "f16",
    n: "F-16C",
    sub: "\uACBD\uC804\uD22C\uAE30",
    pack: "f16",
    cls: "jet",
    m: 9600,
    fuel: 2800,
    fmax: 3160,
    J: [92e3, 104e3, 15e3],
    cg: [0, 1.873, 0],
    fbw: true,
    lef: true,
    hook: 1,
    tGear: 4.5,
    surf: [{ k: "w", at: [0, 1.95, -1.52], b: 4.72, cr: 4.95, ct: 1, sw: 32, n: 8, as: 20.5, st: 13, cd0: 52e-4, vk: 1.55, vb: 38, fl: [{ ch: "l", y0: 0.22, y1: 1, c: 0.15, max: 7 }, { ch: "f", y0: 0.24, y1: 0.74, c: 0.22, max: 20 }, { ch: "a", y0: 0.24, y1: 0.74, c: 0.22, max: 21 }] }, { k: "h", at: [0.85, 1.8, 4.35], b: 1.95, cr: 2.25, ct: 0.75, sw: 33, di: -8, n: 4, as: 22, st: 16, cd0: 52e-4, dw: 0.45, all: { e: 25, a: 5.4 } }, { k: "v", one: true, at: [0, 2.75, 3.3], b: 2.75, cr: 2.95, ct: 0.9, sw: 41, n: 4, as: 24, st: 14, cd0: 52e-4, fl: [{ ch: "r", y0: 0.05, y1: 1, c: 0.26, max: 30 }] }, { k: "v", at: [0.55, 1.05, 3.7], b: 0.62, cr: 1.4, ct: 0.85, sw: 25, di: -75, n: 2, as: 24, cd0: 6e-3 }],
    eng: [{ t: "ab", at: [0, 1.95, 5.4], F: 76300, A: 131e3, up: 1, sfc: 21e-6, sfcA: 56e-6, r: 0.46 }],
    gear: [{ id: "n", at: [0, 0.23, -3.56], R: 0.23, W: 0.14, n: 1, up: 0.16, dn: 0.16, steer: 32 }, { id: "l", at: [-1.18, 0.35, 0.56], R: 0.35, W: 0.22, n: 1, up: 0.2, dn: 0.22, brake: 1 }, { id: "r", at: [1.18, 0.35, 0.56], R: 0.35, W: 0.22, n: 1, up: 0.2, dn: 0.22, brake: 1 }],
    cda: [[0, 0.35], [0.85, 0.37], [0.93, 0.54], [1, 0.95], [1.1, 1.24], [1.3, 1.25], [1.6, 1.08], [2, 0.98], [2.4, 0.97]],
    gd: 0.75,
    bd: 1.35,
    bat: [0, 1.9, 5.3],
    fus: [14.4, 1.75, 1.7, -8.4, 1.95],
    hull: [[0, 1.5, -8.6, 0], [0, 0.92, -3.5, 0], [0, 0.92, 0, 0], [0, 1.02, 3, 0], [0, 1.35, 5.9, 2], [-4.8, 1.95, 2.2, 1], [4.8, 1.95, 2.2, 1], [0, 3.1, -3.5, 4], [0, 5.2, 5.9, 4], [-0.8, 1.1, 4.4, 2], [0.8, 1.1, 4.4, 2]],
    g: [-3, 9],
    am: 25,
    vmo: 411,
    mmo: 2.05,
    vle: 154,
    vfe: 190,
    vs: 70,
    vr: 78,
    vref: 83,
    roll: 270,
    bank: 76,
    kp: 8,
    kq: 5,
    kr: 2.6,
    act: 2.6,
    flaps: [0, 1],
    tFlap: 2.6,
    eye: [0, 2.95, -4.25]
  },
  {
    id: "f22",
    n: "F-22",
    sub: "\uC2A4\uD154\uC2A4 \uC804\uD22C\uAE30",
    pack: "f22",
    cls: "jet",
    m: 20900,
    fuel: 6500,
    fmax: 8200,
    J: [318e3, 372e3, 66e3],
    cg: [0, 2.166, 0],
    fbw: true,
    lef: true,
    hook: 1,
    tGear: 5,
    surf: [{ k: "w", at: [0, 2.35, -1.9], b: 6.78, cr: 9.85, ct: 1.66, sw: 30.9, n: 8, as: 24, st: 12, cd0: 48e-4, vk: 1.75, vb: 44, fl: [{ ch: "l", y0: 0.3, y1: 1, c: 0.13, max: 8 }, { ch: "f", y0: 0.3, y1: 0.68, c: 0.2, max: 25 }, { ch: "a", y0: 0.3, y1: 0.68, c: 0.2, max: 15 }, { ch: "a", y0: 0.7, y1: 0.95, c: 0.22, max: 25 }] }, { k: "h", at: [1.9, 2.2, 6.3], b: 2.55, cr: 3.4, ct: 1.4, sw: 34, n: 4, as: 25, st: 13, cd0: 48e-4, dw: 0.4, all: { e: 30, a: 9 } }, { k: "v", at: [1.8, 3, 3.7], b: 3.05, cr: 3.9, ct: 1.55, sw: 30, di: 62, n: 4, as: 26, st: 13, cd0: 48e-4, fl: [{ ch: "r", y0: 0, y1: 1, c: 0.28, max: 30 }] }],
    eng: [{ t: "ab", at: [-0.62, 2.23, 6.3], F: 116e3, A: 156e3, up: 1.05, tv: 20, sfc: 2e-5, sfcA: 54e-6, r: 0.42 }, { t: "ab", at: [0.62, 2.23, 6.3], F: 116e3, A: 156e3, up: 1.05, tv: 20, sfc: 2e-5, sfcA: 54e-6, r: 0.42 }],
    gear: [{ id: "n", at: [0, 0.29, -5.28], R: 0.29, W: 0.2, n: 1, up: 0.19, dn: 0.18, steer: 45 }, { id: "l", at: [-1.62, 0.47, 0.98], R: 0.47, W: 0.29, n: 1, up: 0.22, dn: 0.24, brake: 1 }, { id: "r", at: [1.62, 0.47, 0.98], R: 0.47, W: 0.29, n: 1, up: 0.22, dn: 0.24, brake: 1 }],
    cda: [[0, 0.82], [0.87, 0.86], [0.95, 1.35], [1.02, 2.3], [1.15, 2.85], [1.4, 2.45], [1.8, 1.9], [2.3, 1.7]],
    gd: 1.5,
    bd: 2.2,
    bat: [0, 2.6, 4.5],
    fus: [18.3, 3.4, 1.8, -10.6, 2.35],
    hull: [[0, 1.8, -10.8, 0], [0, 1.2, -5, 0], [0, 1.15, 0, 0], [0, 1.25, 4, 0], [0, 1.8, 7, 2], [-6.8, 2.35, 3.1, 1], [6.8, 2.35, 3.1, 1], [0, 3.7, -6, 4], [-3.2, 5.7, 5.9, 4], [3.2, 5.7, 5.9, 4]],
    g: [-3, 9],
    am: 36,
    vmo: 411,
    mmo: 2.25,
    vle: 129,
    vfe: 170,
    vs: 61,
    vr: 74,
    vref: 79,
    roll: 220,
    bank: 76,
    kp: 7,
    kq: 4.6,
    kr: 2.4,
    act: 2.2,
    flaps: [0, 1],
    tFlap: 2.8,
    eye: [0, 3.3, -6.8]
  },
  {
    id: "f15e",
    n: "F-15E",
    sub: "\uC804\uD3ED\uAE30",
    pack: "f15e",
    cls: "jet",
    m: 16400,
    fuel: 7200,
    fmax: 10300,
    J: [292e3, 34e4, 46e3],
    cg: [0, 2.35, 0],
    fbw: true,
    hook: 1,
    tGear: 5,
    surf: [{ k: "w", at: [0, 2.75, -2.05], b: 6.52, cr: 6.95, ct: 1.72, sw: 38, n: 8, as: 22, st: 12, cd0: 56e-4, vk: 1.3, vb: 38, fl: [{ ch: "f", y0: 0.24, y1: 0.52, c: 0.24, max: 30 }, { ch: "a", y0: 0.54, y1: 0.84, c: 0.24, max: 20 }] }, { k: "h", at: [2.1, 2.4, 5.9], b: 2.25, cr: 3.05, ct: 1.15, sw: 42, n: 4, as: 25, st: 14, dw: 0.45, all: { e: 27, a: 7 } }, { k: "v", at: [2.1, 3.3, 4.7], b: 3.1, cr: 2.95, ct: 0.85, sw: 30, di: 90, n: 4, as: 25, fl: [{ ch: "r", y0: 0.1, y1: 0.7, c: 0.28, max: 30 }] }],
    eng: [{ t: "ab", at: [-0.62, 2.3, 6.6], F: 79e3, A: 129700, up: 1.05, sfc: 21e-6, sfcA: 56e-6, inl: 1, r: 0.5 }, { t: "ab", at: [0.62, 2.3, 6.6], F: 79e3, A: 129700, up: 1.05, sfc: 21e-6, sfcA: 56e-6, inl: 1, r: 0.5 }],
    gear: [{ id: "n", at: [0, 0.28, -4.55], R: 0.28, W: 0.19, n: 1, up: 0.18, dn: 0.18, steer: 40 }, { id: "l", at: [-1.37, 0.47, 0.88], R: 0.47, W: 0.28, n: 1, up: 0.22, dn: 0.24, brake: 1 }, { id: "r", at: [1.37, 0.47, 0.88], R: 0.47, W: 0.28, n: 1, up: 0.22, dn: 0.24, brake: 1 }],
    cda: [[0, 0.98], [0.86, 1.02], [0.95, 1.7], [1.03, 2.5], [1.15, 2.9], [1.5, 2.45], [2, 2.05], [2.6, 1.9]],
    gd: 1.3,
    bd: 2.6,
    bat: [0, 3.4, -0.8],
    fus: [18.9, 3, 1.9, -11.5, 2.5],
    hull: [[0, 1.9, -11.6, 0], [0, 1.3, -5, 0], [0, 1.25, 0, 0], [0, 1.35, 4.5, 0], [0, 1.8, 7, 2], [-6.5, 2.75, 3.2, 1], [6.5, 2.75, 3.2, 1], [0, 3.9, -6, 4], [-2.1, 6.3, 7, 4], [2.1, 6.3, 7, 4]],
    g: [-3, 9],
    am: 30,
    vmo: 411,
    mmo: 2.5,
    vle: 129,
    vfe: 129,
    vs: 76,
    vr: 84,
    vref: 88,
    roll: 210,
    bank: 74,
    kp: 6.4,
    kq: 4.4,
    kr: 2.4,
    act: 2.2,
    flaps: [0, 1],
    tFlap: 3.5,
    eye: [0, 3.55, -7.2]
  },
  {
    id: "su57",
    n: "Su-57",
    sub: "\uC2A4\uD154\uC2A4 \uC804\uD22C\uAE30",
    pack: "su57",
    cls: "jet",
    m: 19600,
    fuel: 6800,
    fmax: 10300,
    J: [33e4, 392e3, 72e3],
    cg: [0, 2.35, 0],
    fbw: true,
    lef: true,
    tGear: 5,
    surf: [{ k: "w", at: [0, 2.55, -1.7], b: 7.05, cr: 9.3, ct: 1.85, sw: 35, n: 8, as: 24, st: 12, cd0: 5e-3, vk: 1.7, vb: 44, fl: [{ ch: "l", y0: 0.3, y1: 1, c: 0.14, max: 8 }, { ch: "f", y0: 0.28, y1: 0.6, c: 0.2, max: 28 }, { ch: "a", y0: 0.28, y1: 0.6, c: 0.2, max: 13 }, { ch: "a", y0: 0.64, y1: 0.94, c: 0.22, max: 25 }] }, { k: "h", at: [2.2, 2.3, 6.5], b: 2.9, cr: 3.2, ct: 1.2, sw: 36, n: 4, as: 25, st: 13, dw: 0.4, all: { e: 28, a: 9 } }, { k: "v", at: [2.1, 3, 5], b: 2.45, cr: 2.9, ct: 1.3, sw: 36, di: 64, n: 3, as: 26, st: 13, all: { r: 18 } }],
    eng: [{ t: "ab", at: [-1.55, 2.2, 6.9], F: 88300, A: 142200, up: 1.1, tv: 15, sfc: 22e-6, sfcA: 58e-6, inl: 1, r: 0.5 }, { t: "ab", at: [1.55, 2.2, 6.9], F: 88300, A: 142200, up: 1.1, tv: 15, sfc: 22e-6, sfcA: 58e-6, inl: 1, r: 0.5 }],
    gear: [{ id: "n", at: [0, 0.33, -5.4], R: 0.33, W: 0.2, n: 2, up: 0.19, dn: 0.18, steer: 45 }, { id: "l", at: [-2.65, 0.52, 1], R: 0.52, W: 0.32, n: 1, up: 0.22, dn: 0.24, brake: 1 }, { id: "r", at: [2.65, 0.52, 1], R: 0.52, W: 0.32, n: 1, up: 0.22, dn: 0.24, brake: 1 }],
    cda: [[0, 0.9], [0.87, 0.94], [0.95, 1.5], [1.03, 2.5], [1.15, 3], [1.5, 2.7], [2, 2.55], [2.4, 2.6]],
    gd: 1.5,
    bd: 2.2,
    bat: [0, 2.8, 4.5],
    fus: [19.4, 3.6, 1.8, -11.2, 2.5],
    hull: [[0, 1.9, -11.4, 0], [0, 1.3, -5, 0], [0, 1.2, 0, 0], [0, 1.3, 4.5, 0], [0, 1.9, 8, 2], [-7, 2.55, 3.4, 1], [7, 2.55, 3.4, 1], [0, 3.9, -6, 4], [-3.2, 5.3, 7, 4], [3.2, 5.3, 7, 4]],
    g: [-3, 9],
    am: 38,
    vmo: 389,
    mmo: 2.05,
    vle: 129,
    vfe: 150,
    vs: 61,
    vr: 74,
    vref: 78,
    roll: 220,
    bank: 76,
    kp: 6.6,
    kq: 4.4,
    kr: 2.4,
    act: 2.2,
    flaps: [0, 1],
    tFlap: 2.8,
    eye: [0, 3.5, -7.3]
  },
  {
    id: "rafale",
    n: "\uB77C\uD314 C",
    sub: "\uB2E4\uBAA9\uC801 \uC804\uD22C\uAE30",
    pack: "rafale",
    cls: "jet",
    m: 10900,
    fuel: 3900,
    fmax: 4700,
    J: [98e3, 112e3, 22e3],
    cg: [0, 2.1, 0],
    fbw: true,
    lef: true,
    hook: 1,
    tGear: 4.5,
    surf: [{ k: "w", at: [0, 2.2, -0.98], b: 5.4, cr: 7.4, ct: 0.95, sw: 38, n: 8, as: 24, st: 12, cd0: 5e-3, vk: 1.65, vb: 42, fl: [{ ch: "l", y0: 0.25, y1: 1, c: 0.12, max: 7 }, { ch: "e", y0: 0.18, y1: 0.9, c: 0.16, max: 24 }, { ch: "a", y0: 0.18, y1: 0.9, c: 0.16, max: 24 }] }, { k: "c", at: [0.95, 2.75, -3.35], b: 1.95, cr: 2, ct: 0.6, sw: 45, n: 4, as: 28, st: 12, all: { e: 22 } }, { k: "v", one: true, at: [0, 3, 3.7], b: 2.75, cr: 3.2, ct: 0.95, sw: 42, n: 4, as: 25, fl: [{ ch: "r", y0: 0.05, y1: 1, c: 0.26, max: 28 }] }],
    eng: [{ t: "ab", at: [-0.48, 2.05, 5.7], F: 5e4, A: 75e3, up: 0.9, sfc: 22e-6, sfcA: 5e-5, r: 0.36 }, { t: "ab", at: [0.48, 2.05, 5.7], F: 5e4, A: 75e3, up: 0.9, sfc: 22e-6, sfcA: 5e-5, r: 0.36 }],
    gear: [{ id: "n", at: [0, 0.26, -4.3], R: 0.26, W: 0.15, n: 2, up: 0.19, dn: 0.18, steer: 60 }, { id: "l", at: [-1.35, 0.39, 0.75], R: 0.39, W: 0.25, n: 1, up: 0.22, dn: 0.24, brake: 1 }, { id: "r", at: [1.35, 0.39, 0.75], R: 0.39, W: 0.25, n: 1, up: 0.22, dn: 0.24, brake: 1 }],
    cda: [[0, 0.55], [0.87, 0.58], [0.95, 0.85], [1.03, 1.5], [1.15, 1.75], [1.4, 1.6], [1.8, 1.45], [2.2, 1.45]],
    gd: 0.9,
    bd: 1.6,
    bat: [0, 2.6, 3.5],
    fus: [14.6, 2.1, 1.7, -8.6, 2.2],
    hull: [[0, 1.8, -9, 0], [0, 1.2, -4, 0], [0, 1.15, 0, 0], [0, 1.25, 3.5, 0], [0, 1.7, 6, 2], [-5.4, 2.2, 3.6, 1], [5.4, 2.2, 3.6, 1], [0, 3.6, -5, 4], [0, 5.5, 6, 4]],
    g: [-3.2, 9],
    am: 29,
    vmo: 386,
    mmo: 1.82,
    vle: 129,
    vfe: 190,
    vs: 62,
    vr: 74,
    vref: 77,
    roll: 270,
    bank: 76,
    kp: 7.6,
    kq: 5,
    kr: 2.6,
    act: 2.6,
    flaps: [0],
    tFlap: 2,
    eye: [0, 3.3, -5.2]
  },
  {
    id: "sst",
    n: "\uC624\uBC84\uCD94\uC5B4",
    sub: "\uCD08\uC74C\uC18D \uC5EC\uAC1D\uAE30",
    pack: "sst",
    cls: "fast",
    m: 45e3,
    fuel: 26e3,
    fmax: 38e3,
    J: [98e5, 109e5, 115e4],
    cg: [0, 4.6, 0],
    fbw: true,
    rev: true,
    tGear: 10,
    surf: [{ k: "w", at: [0, 4, -5.3], b: 16, cr: 17.6, ct: 3.2, sw: 41, di: 2, inc: 1, n: 9, a0: -0.5, as: 19, st: 12, cd0: 46e-4, vk: 1.25, vb: 32, fl: [{ ch: "f", y0: 0.15, y1: 0.55, c: 0.13, max: 22 }, { ch: "e", y0: 0.3, y1: 0.7, c: 0.1, max: 14 }, { ch: "a", y0: 0.5, y1: 0.95, c: 0.16, max: 22 }] }, { k: "h", at: [0, 5.4, 22.5], b: 5.9, cr: 6, ct: 2.6, sw: 38, n: 4, as: 22, st: 14, dw: 0.5, all: { e: 12 }, fl: [{ ch: "e", y0: 0.1, y1: 1, c: 0.3, max: 20 }] }, { k: "v", one: true, at: [0, 6, 19.5], b: 6.6, cr: 8.6, ct: 3.4, sw: 41, n: 4, as: 24, fl: [{ ch: "r", y0: 0.05, y1: 1, c: 0.28, max: 25 }] }],
    eng: [-9.9, -4.6, 4.6, 9.9].map((x) => ({ t: "jet", at: [x, 2.9, 5.6], F: 142e3, up: 1.9, sfc: 23e-6, inl: 1, r: 0.62 })),
    gear: [{ id: "n", at: [0, 0.46, -20], R: 0.46, W: 0.24, n: 2, up: 0.22, dn: 0.28, steer: 70 }, { id: "l", at: [-3.4, 0.55, 2.2], R: 0.55, W: 0.38, n: 4, up: 0.24, dn: 0.3, brake: 1 }, { id: "r", at: [3.4, 0.55, 2.2], R: 0.55, W: 0.38, n: 4, up: 0.24, dn: 0.3, brake: 1 }],
    cda: [[0, 1.5], [0.9, 1.6], [0.98, 2.6], [1.08, 3.4], [1.3, 2.9], [1.7, 2.3], [2.1, 2.3]],
    gd: 3,
    bd: 0,
    fus: [59, 3, 3.4, -35, 4.8],
    hull: [[0, 4.2, -34, 0], [0, 3, -20, 0], [0, 2.9, 0, 0], [0, 3.1, 14, 0], [0, 4.6, 26, 2], [-16, 4.6, 12.5, 1], [16, 4.6, 12.5, 1], [-9.9, 2.2, 3, 3], [9.9, 2.2, 3, 3], [0, 6.6, -10, 4], [0, 12.6, 27, 4]],
    g: [-1, 2.5],
    am: 19,
    vmo: 257,
    mmo: 1.75,
    vle: 139,
    vfe: 140,
    vs: 58,
    vr: 82,
    vref: 78,
    roll: 25,
    bank: 33,
    kp: 2.2,
    kq: 1.5,
    kr: 0.9,
    act: 1.4,
    flaps: [0, 0.5, 1],
    tFlap: 9,
    eye: [-0.4, 5.1, -29.5]
  }
];
var PLANE = Object.fromEntries(PLANES.map((p) => [p.id, p]));

// test/fly.ts
var W = { ground: (_x, _z, _y, o) => {
  o.y = 0;
  o.nx = 0;
  o.ny = 1;
  o.nz = 0;
  o.s = 1;
  o.w = 0;
  return o;
}, rho: 1, wind: [0, 0, 0], wet: 0, temp: 15 };
var D2 = Math.PI / 180;
var h = 1 / 240;
var pick = process.argv.slice(2).filter((a) => !a.startsWith("-"));
var f = (x, n = 1) => x.toFixed(n);
var kt = (v) => f(v * 1.94384, 0);
Math.random = () => 0.5;
var air = (s, alt, v, law = "std") => {
  const p = new Plane(s).calibrate();
  p.place(0, alt, 0, 0, v);
  p.law = law;
  for (const e of p.e) if (p.hasAb()) e.n = Math.min(1, p.thr);
  return p;
};
var hold = (p, alt, b = 0) => {
  p.want = { g: Math.max(-0.12, Math.min(0.12, (alt - p.b.py) / Math.max(120, p.V * 5) - p.b.vy / p.V * 0.6)), b };
};
for (const s of PLANES) {
  if (pick.length && !pick.includes(s.id)) continue;
  const out = [];
  const T0 = Date.now();
  {
    const p = new Plane(s).calibrate();
    p.place(0, 0, 0, 0);
    p.law = "std";
    let t = 0, roll = 0, f50 = 0, vl = 0;
    for (; t < 3; t += h) {
      p.brake = 1;
      p.step(h, W);
    }
    const z0 = p.b.pz, y0 = p.b.py, th0 = p.b.pitch;
    let sag = p.w.map((w) => f(w.c * 100, 0)).join("/");
    for (t = 0; t < 90; t += h) {
      p.brake = 0;
      p.thr = 1;
      p.stick.p = p.ias > s.vr * 0.98 ? 0.55 : 0;
      p.step(h, W);
      if (process.env.TR && Math.abs(t % 2) < h) console.log(t.toFixed(1), "ias", kt(p.ias), "pitch", f(p.b.pitch / D2, 1), "agl", f(p.agl, 2), "wow", p.wow, "T", f(p.T / 1e3, 0), "Fz", p.w.map((w) => f(w.Fz / 1e3, 0)).join("/"), "nz", f(p.nz, 2), "e", f(p.c.e, 2));
      if (!roll && !p.wow && p.agl > 0.5) {
        roll = Math.hypot(z0 - p.b.pz, p.b.px);
        vl = p.ias;
      }
      if (p.agl > 15) {
        f50 = Math.hypot(z0 - p.b.pz, p.b.px);
        break;
      }
    }
    out.push(`rest y ${f(y0, 2)} pitch ${f(th0 / D2)} sag ${sag}  | roll ${f(roll, 0)} m at ${kt(vl)} kt, 15 m after ${f(f50, 0)} m, ${f(t)} s, pitch ${f(p.b.pitch / D2)}, off centre ${f(p.b.px)} m`);
    if (p.hurt.t || p.hurt.body) out.push("   TAIL STRIKE " + JSON.stringify(p.hurt));
  }
  {
    for (const fl of [0, s.flaps.length - 1]) {
      const p = air(s, 2e3, s.vs * 1.45);
      p.flapI = fl;
      if (fl) p.gearDn = true;
      let mn = 99, al = 0;
      for (let t = 0; t < 70; t += h) {
        hold(p, 2e3);
        p.thr = p.ias > s.vs * 1.18 ? 0 : 0.02;
        p.step(h, W);
        if (p.b.vy > -2.5 && p.ias < mn) {
          mn = p.ias;
          al = p.alpha;
        }
        if (p.b.vy < -8) break;
      }
      out.push(`stall ${fl ? "landing" : "clean  "} ${kt(mn)} kt at ${f(al / D2, 0)} deg (formula ${kt(p.vs1())})`);
    }
  }
  {
    const alts = s.cls === "prop" ? [100, 2400] : s.cls === "air" ? [300, 10700] : s.cls === "fast" ? [300, 17500] : [150, 11500];
    const r = [];
    for (const a of alts) for (const ab of s.eng[0].A && a > 1e3 ? [0.88, 1] : [1]) {
      const p = air(s, a, s.cls === "jet" ? a > 1e3 ? 330 : 300 : s.cls === "fast" ? a > 1e3 ? 420 : 200 : s.cls === "air" ? a > 1e3 ? 225 : 170 : 55);
      p.inv = true;
      let v0 = 0;
      for (let t = 0; t < 420; t += h) {
        hold(p, a);
        p.thr = ab;
        p.fuel = s.fuel * 0.6;
        p.step(h, W);
        if (Math.abs(t % 60) < h) {
          if (Math.abs(p.V - v0) < 0.25) break;
          v0 = p.V;
        }
      }
      r.push(`${f(a / 1e3, 1)} km${ab === 0.88 ? " dry" : ""}: ${kt(p.V)} kt ${f(p.V * 3.6, 0)} km/h M${f(p.mach, 2)} alt ${f(p.b.py, 0)} a ${f(p.alpha / D2)}`);
    }
    out.push("top  " + r.join("  |  "));
  }
  {
    const v = s.cls === "prop" ? 38 : s.cls === "air" ? 145 : s.cls === "fast" ? 170 : 270, p = air(s, 300, v);
    let g = 0.12, y1 = 0, t1 = 0;
    p.inv = true;
    for (let t = 0; t < 40; t += h) {
      p.thr = 1;
      g += (p.V - v) * (s.cls === "jet" ? 0.02 : 0.012) * h;
      g = Math.max(-0.1, Math.min(1.5, g));
      p.want = { g, b: 0 };
      p.step(h, W);
      if (t < 22) {
        y1 = p.b.py;
        t1 = t;
      }
    }
    out.push(`climb ${f((p.b.py - y1) / (40 - t1))} m/s (${f((p.b.py - y1) / (40 - t1) * 196.85, 0)} fpm) at ${kt(p.V)} kt`);
  }
  {
    const v = s.cls === "prop" ? 55 : s.cls === "jet" ? 220 : 130, p = air(s, 1500, v);
    let m = 0, t90 = 0;
    for (let t = 0; t < 2.5; t += h) {
      p.stick.r = 1;
      p.thr = 0.7;
      p.step(h, W);
      m = Math.max(m, p.p);
      if (!t90 && Math.abs(p.b.roll) > Math.PI / 2) t90 = t;
    }
    const q = air(s, 1500, s.cls === "jet" ? 230 : v);
    let w = 0, n = 0, wi = 0;
    const bk = s.cls === "jet" ? 82 : s.cls === "prop" ? 60 : 45;
    let y = q.b.yaw;
    for (let t = 0; t < 40; t += h) {
      q.thr = 1;
      q.want = null;
      const e = bk * D2 - q.b.roll;
      q.stick.r = Math.max(-1, Math.min(1, e * 2.5));
      q.stick.p = s.cls === "jet" ? Math.abs(e) < 0.3 ? 1 : 0 : Math.abs(e) < 0.2 ? 0.9 : 0;
      q.step(h, W);
      let d = q.b.yaw - y;
      if (d < -3) d += 6.2832;
      if (d > 3) d -= 6.2832;
      y = q.b.yaw;
      n = Math.max(n, q.nz);
      wi = Math.max(wi, q.ias > 0 ? G(q) : 0);
      if (t > 30) w += d / 10;
    }
    out.push(`roll max ${f(m / D2, 0)} deg/s, 90 deg in ${f(t90, 2)} s | turn: ${f(n)} g peak, ${f(w / D2)} deg/s after 30 s at ${kt(q.V)} kt alt ${f(q.b.py, 0)}`);
    const gl = air(s, 2500, s.vs * (s.cls === "jet" ? 1.75 : 1.4));
    let y0 = 0, d0 = 0, g = -0.06;
    for (let t = 0; t < 40; t += h) {
      gl.thr = 0;
      g += (gl.V - s.vs * (s.cls === "jet" ? 1.75 : 1.4)) * 0.012 * h;
      gl.want = { g: Math.max(-0.3, Math.min(0, g)), b: 0 };
      gl.step(h, W);
      if (t < 20) {
        y0 = gl.b.py;
        d0 = -gl.b.pz;
      }
    }
    out.push(`glide ${f((-gl.b.pz - d0) / (y0 - gl.b.py))}:1 at ${kt(gl.V)} kt`);
  }
  {
    const p = air(s, 150 + s.cg[1], s.vref * 1.02);
    p.gearDn = true;
    p.gear = 1;
    p.flapI = s.flaps.length - 1;
    p.c.f = p.flap();
    p.thr = 0.3;
    let z = 0, vt = 0, stop = 0, I = 0;
    for (let t = 0; t < 140; t += h) {
      if (!p.touch) {
        const ag = p.agl, gs = 3 * D2, hd = 150 + p.b.pz * Math.tan(gs), e = ag - hd;
        const fl = ag < s.vref * 0.16 + (s.cls === "air" || s.cls === "fast" ? 3 : 0);
        p.want = { g: fl ? -Math.max(6e-3, ag * 32e-4) : -gs - e * 4e-3, b: 0 };
        const sp = s.vref - p.ias;
        I += sp * h * 0.02;
        p.thr = fl ? Math.max(0, p.thr - h * 0.3) : Math.max(0, Math.min(0.88, 0.25 + sp * 0.06 + I));
      } else {
        if (!z) {
          z = p.b.pz;
          vt = p.ias;
        }
        p.want = null;
        p.stick.p = 0;
        p.thr = 0;
        p.brake = p.wowT > 0.8 ? 0.8 : 0;
        if (p.gs < 0.5) {
          stop = z - p.b.pz;
          break;
        }
      }
      p.step(h, W);
    }
    const T = p.touch;
    out.push(T ? `land ${kt(vt)} kt, ${f(T.vs * 196.85, 0)} fpm, ${f(T.g, 2)} g, pitch ${f(T.p / D2)}, stops in ${f(stop, 0)} m, hurt ${Object.values(p.hurt).some((x) => x) ? JSON.stringify(p.hurt) : "none"}` : `NO TOUCHDOWN alt ${f(p.agl)} v ${f(p.ias)}`);
  }
  console.log(`== ${s.id} (${Date.now() - T0} ms)
   ` + out.join("\n   "));
}
function G(p) {
  return p.qr;
}
