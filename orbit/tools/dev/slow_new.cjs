"use strict";
var __create = Object.create;
var __defProp = Object.defineProperty;
var __getOwnPropDesc = Object.getOwnPropertyDescriptor;
var __getOwnPropNames = Object.getOwnPropertyNames;
var __getProtoOf = Object.getPrototypeOf;
var __hasOwnProp = Object.prototype.hasOwnProperty;
var __copyProps = (to, from, except, desc) => {
  if (from && typeof from === "object" || typeof from === "function") {
    for (let key of __getOwnPropNames(from))
      if (!__hasOwnProp.call(to, key) && key !== except)
        __defProp(to, key, { get: () => from[key], enumerable: !(desc = __getOwnPropDesc(from, key)) || desc.enumerable });
  }
  return to;
};
var __toESM = (mod, isNodeMode, target) => (target = mod != null ? __create(__getProtoOf(mod)) : {}, __copyProps(
  // If the importer is in node compatibility mode or this is not an ESM
  // file that has been converted to a CommonJS file using a Babel-
  // compatible transform (i.e. "__esModule" has not been set), then set
  // "default" to the CommonJS "module.exports" for node compatibility.
  isNodeMode || !mod || !mod.__esModule ? __defProp(target, "default", { value: mod, enumerable: true }) : target,
  mod
));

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
  step(h) {
    const { R, m } = this;
    this.ax = this.fx / m;
    this.ay = this.fy / m;
    this.az = this.fz / m;
    this.vx += this.ax * h;
    this.vy += this.ay * h;
    this.vz += this.az * h;
    const tx = R[0] * this.tx + R[3] * this.ty + R[6] * this.tz, ty = R[1] * this.tx + R[4] * this.ty + R[7] * this.tz, tz = R[2] * this.tx + R[5] * this.ty + R[8] * this.tz;
    let a = R[0] * this.wx + R[3] * this.wy + R[6] * this.wz, b = R[1] * this.wx + R[4] * this.wy + R[7] * this.wz, c = R[2] * this.wx + R[5] * this.wy + R[8] * this.wz;
    const { ix, iy, iz } = this, da = (tx - (iz - iy) * b * c) / ix, db = (ty - (ix - iz) * c * a) / iy, dc = (tz - (iy - ix) * a * b) / iz;
    a += da * h;
    b += db * h;
    c += dc * h;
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
    this.move(h);
  }
  move(h) {
    this.px += this.vx * h;
    this.py += this.vy * h;
    this.pz += this.vz * h;
    const { qx, qy, qz, qw } = this, x = this.wx * h * 0.5, y = this.wy * h * 0.5, z = this.wz * h * 0.5;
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
var S = { asphalt: 0, concrete: 1, paint: 2, kerb: 3, gravel: 4, dirt: 5, grass: 6, sand: 7, snow: 8, ice: 9, mud: 10, metal: 11, rock: 12, water: 13, slab: 14, tile: 15 };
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
  const R = b.R, rx = R[0] * x + R[1] * y + R[2] * z, ry = R[3] * x + R[4] * y + R[5] * z, rz = R[6] * x + R[7] * y + R[8] * z, X = b.px + rx, Y = b.py + ry, Z = b.pz + rz;
  w.ground(X, Z, Y - 0.45, g);
  const pen = (g.y - Y) * g.ny;
  if (pen <= 0) return 0;
  const vx = b.vx + b.wy * rz - b.wz * ry, vy = b.vy + b.wz * rx - b.wx * rz, vz = b.vz + b.wx * ry - b.wy * rx, vn_ = vx * g.nx + vy * g.ny + vz * g.nz;
  const kn = b.k(g.nx, g.ny, g.nz, rx, ry, rz), push = Math.min(pen * 6, 1.3), j = Math.max(0, (-vn_ * (1 + (vn_ < -1.5 ? e : 0)) + push * (vn_ > push ? 0 : 1)) / kn);
  if (j <= 0) return 0;
  b.hit(j * g.nx, j * g.ny, j * g.nz, rx, ry, rz);
  const tx = vx - vn_ * g.nx, ty = vy - vn_ * g.ny, tz = vz - vn_ * g.nz, vt = Math.hypot(tx, ty, tz);
  if (vt > 1e-3) {
    const kt = b.k(tx / vt, ty / vt, tz / vt, rx, ry, rz), jt = Math.min(vt / kt, j * mu);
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
  strut(b, w, h) {
    const s = this.s, R = b.R, x = s.x, y = s.y + this.c, z = s.z, ox = R[0] * x + R[1] * y + R[2] * z, oy = R[3] * x + R[4] * y + R[5] * z, oz = R[6] * x + R[7] * y + R[8] * z;
    const X = b.px + ox, Y = b.py + oy, Z = b.pz + oz;
    this.px = X;
    this.py = Y;
    this.pz = Z;
    const ux = R[1], uy = R[4], uz = R[7], cs = Math.cos(this.steer + s.toe * Math.sign(-x || 1)), sn = Math.sin(this.steer + s.toe * Math.sign(-x || 1));
    let fx = R[0] * sn - R[2] * cs, fy = R[3] * sn - R[5] * cs, fz = R[6] * sn - R[8] * cs;
    const fl = Math.hypot(fx, fz) || 1, dx = fx / fl, dz = fz / fl;
    let top = -1e9, gx = 0, gy = 1, gz = 0;
    const eye = Y - 0.95 + s.R * 0.9;
    w.ground(X, Z, eye, g0);
    this.surf = g0.s;
    this.wet = g0.w;
    const sd = SURF[g0.s];
    gx = g0.nx;
    gy = g0.ny;
    gz = g0.nz;
    const sl = -(gx * dx + gz * dz) / Math.max(0.2, gy);
    const base2 = g0.y + profile(sd, X, Z);
    top = base2;
    if (gy > 0.5) for (let i = 0; i < 4; i++) {
      const d = s.R * (i < 2 ? 0.42 : 0.8) * (i & 1 ? 1 : -1), qx = X + dx * d, qz = Z + dz * d;
      w.ground(qx, qz, eye, g1, true);
      const hh = g1.y + profile(sd, qx, qz) - sl * d - (s.R - Math.sqrt(s.R * s.R - d * d));
      if (hh > top) top = hh;
    }
    this.nx = gx;
    this.ny = gy;
    this.nz = gz;
    const rise = Math.min(top - base2, 0.3), gap = (Y - (base2 + rise)) * gy, soft = sd.soft * 0.028 * clamp(this.Fz / Math.max(500, s.F0), 0, 2.2) / Math.max(0.5, s.press / 2.2 * 0.5 + 0.5) * 1;
    const ax = Math.abs(R[0] * gx + R[3] * gy + R[6] * gz), tl = ax > 0.2 ? (ax - 0.2) / 0.8 : 0, Re = tl > 0 ? s.R * Math.sqrt(1 - tl * tl) + s.W * 0.5 * tl : s.R;
    let pen = Re - gap - soft;
    const vbx = b.vx + b.wy * oz - b.wz * oy, vby = b.vy + b.wz * ox - b.wx * oz, vbz = b.vz + b.wx * oy - b.wy * ox, vu = vbx * ux + vby * uy + vbz * uz;
    const nu = Math.max(0.25, gx * ux + gy * uy + gz * uz);
    let Fz = 0;
    const side = s.R * 0.16;
    if (pen > 0) {
      const climb = Math.max(0, -(gx * b.vx + gz * b.vz) / Math.max(0.3, gy)), fall = -(vby + (this.wv - vu) * uy), most = Math.max(this.hb, 0) + (climb + fall + Math.min(0.6 + Math.hypot(b.vx, b.vz), 4)) * h;
      if (pen > most) pen = Math.max(0, most);
    }
    if (pen > 0) {
      const pr = (pen - this.hb) / h;
      const vclose = clamp(pr, -6, 6);
      Fz = s.kt * (0.55 + 0.45 * s.press / 2.3) * pen + (pen > side ? s.kt * 5 * (pen - side) : 0) + s.ct * vclose;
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
    let F = Fs + Fd + this.arb + this.geo + this.act;
    if (this.broken) F *= 0.15;
    this.Fs = Fs;
    this.wv += (Fz * nu - F - s.mass * G0 * uy) / s.mass * h;
    this.c += (this.wv - vu) * h;
    const lim = s.up * 1.15;
    if (this.c > lim) {
      this.c = lim;
      if (this.wv > vu) this.wv = vu;
    }
    if (this.c < -s.dn * 1.25) {
      this.c = -s.dn * 1.25;
      if (this.wv < vu) this.wv = vu;
    }
    b.push(ux * F, uy * F, uz * F, ox, oy, oz);
    const lx = Fz * (gx - ux * nu), ly = Fz * (gy - uy * nu), lz = Fz * (gz - uz * nu);
    b.push(lx, ly, lz, ox, oy, oz);
    if (this.c >= lim && Fz > F) b.push(ux * (Fz - F) * 0.8, uy * (Fz - F) * 0.8, uz * (Fz - F) * 0.8, ox, oy, oz);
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
  spin(T, Tb, h) {
    const s = this.s, sd = SURF[this.surf], t = s.tyre, R = s.R * 0.97, Fz = this.on ? this.Fz : 0, Vx = this.vx, Vy = this.vy, wr = this.w * R, V = Math.max(Math.abs(Vx), Math.abs(wr), 0.02), lo = 1 + sd.loose * 1.9, kp = 0.105 * t.pk * lo, ap = 0.135 * t.pk * lo * (1 + 0.22 * (Fz / s.F0 - 1)) * (15 / s.By), sX = Math.max(0.05, s.relX), sY = Math.max(0.08, s.relY * (0.75 + 0.25 * Fz / s.F0));
    const vsx = wr - Vx, vsy = -Vy;
    this.ux += h * (vsx - V / sX * this.ux) / (1 + h * V / sX);
    this.uy += h * (vsy - V / sY * this.uy) / (1 + h * V / sY);
    const mx = sX * 1.6, my = sY * 1.6;
    this.ux = clamp(this.ux, -mx, mx);
    this.uy = clamp(this.uy, -my, my);
    if (!Fz) {
      this.ux *= 0.9;
      this.uy *= 0.9;
    }
    const tau = 0.045 / (1 + V * 0.5), kx = (this.ux + vsx * tau) / sX, ky = (this.uy + vsy * tau) / sY;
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
    const slope = a < 1 ? P * B * C / kp / sX * (h + tau) : P * 0.3 / kp / sX * (h + tau), I = s.Iw + h * slope * R * R;
    this.I = I;
    this.w += (T - Fx * R) * h / I;
    const roll = (sd.crr * t.crr * (1 + 0.5 * Math.abs(2.3 - s.press)) + sd.soft * 0.05) * Fz * R, dw = (Tb + roll) * h / I;
    this.w = Math.abs(this.w) <= dw && (Tb > 0 || Math.abs(Vx) < 0.3) ? Tb > 0 ? 0 : this.w * 0.98 : this.w - Math.sign(this.w) * dw;
    this.ang = (this.ang + this.w * h) % 6283.185307;
  }
  /** heat and wear, once a step */
  heat(h, air, V) {
    const q = Math.hypot((this.w * this.s.R - this.vx) * this.Fx, this.vy * this.Fy), P = Math.min(q, 6e4), Vk = Math.abs(V);
    this.Ts += h * (P * 115e-5 + Math.abs(this.w) * this.Fz * 22e-7 - (this.Ts - this.Tc) * 1.4 - (this.Ts - air) * (0.035 + Vk * 22e-4));
    this.Tc += h * ((this.Ts - this.Tc) * 0.055 + Math.abs(this.w) * this.Fz * 105e-8 - (this.Tc - air) * 35e-4);
    this.wear = Math.min(1, this.wear + P * h * 11e-10 * this.s.tyre.wear);
  }
};

// src/game/car.ts
var TUNES = [
  { k: "power", n: "\uC5D4\uC9C4 \uB2E8\uACC4", u: "\uB2E8\uACC4", g: "\uD30C\uC6CC", min: 0, max: 5, st: 1, d: 0, t: "\uD761\uBC30\uAE30, \uC555\uCD95\uBE44, \uACFC\uAE09 \uC555\uB825. \uB2E8\uACC4\uB9C8\uB2E4 \uD1A0\uD06C\uAC00 7% \uB298\uC5B4\uC694." },
  { k: "spool", n: "\uD130\uBCF4 \uBC18\uC751", u: "%", g: "\uD30C\uC6CC", min: -30, max: 60, st: 10, d: 0, t: "\uC791\uC740 \uD130\uBE48\uC740 \uBE68\uB9AC \uB3CC\uACE0, \uD070 \uD130\uBE48\uC740 \uACE0\uD68C\uC804\uC5D0\uC11C \uC149\uB2C8\uB2E4." },
  { k: "final", n: "\uCD5C\uC885 \uAC10\uC18D\uBE44", u: "%", g: "\uAE30\uC5B4", min: -20, max: 30, st: 1, d: 0, t: "\uC62C\uB9AC\uBA74 \uAC00\uC18D\uC774, \uB0B4\uB9AC\uBA74 \uCD5C\uACE0 \uC18D\uB3C4\uAC00 \uC88B\uC544\uC838\uC694." },
  { k: "gear", n: "\uAE30\uC5B4 \uAC04\uACA9", u: "%", g: "\uAE30\uC5B4", min: -15, max: 20, st: 1, d: 0, t: "\uAC04\uACA9\uC744 \uC881\uD788\uBA74 \uBCC0\uC18D \uB4A4\uC5D0\uB3C4 \uD798\uC774 \uC774\uC5B4\uC9D1\uB2C8\uB2E4." },
  { k: "weight", n: "\uACBD\uB7C9\uD654", u: "\uB2E8\uACC4", g: "\uCC28\uCCB4", min: 0, max: 4, st: 1, d: 0, t: "\uB2E8\uACC4\uB9C8\uB2E4 \uBB34\uAC8C\uAC00 4% \uC904\uC5B4\uC694." },
  { k: "comp", n: "\uD0C0\uC774\uC5B4", u: "", g: "\uD0C0\uC774\uC5B4", min: 0, max: 8, st: 1, d: 0, t: "\uCEF4\uD30C\uC6B4\uB4DC\uB9C8\uB2E4 \uB9C8\uB978 \uAE38, \uC816\uC740 \uAE38, \uD759, \uB208\uC5D0\uC11C\uC758 \uC811\uC9C0\uB825\uACFC \uC801\uC815 \uC628\uB3C4\uAC00 \uB2EC\uB77C\uC694." },
  { k: "pf", n: "\uC55E \uACF5\uAE30\uC555", u: "bar", g: "\uD0C0\uC774\uC5B4", min: 0.8, max: 3.2, st: 0.1, d: 2.3, t: "\uB0AE\uCD94\uBA74 \uBAA8\uB798\uC640 \uC9C4\uD759\uC5D0\uC11C \uB35C \uBE60\uC9C0\uACE0, \uB192\uC774\uBA74 \uAD6C\uB984 \uC800\uD56D\uC774 \uC904\uC5B4\uC694." },
  { k: "pr", n: "\uB4A4 \uACF5\uAE30\uC555", u: "bar", g: "\uD0C0\uC774\uC5B4", min: 0.8, max: 3.2, st: 0.1, d: 2.3, t: "\uB0AE\uCD94\uBA74 \uBAA8\uB798\uC640 \uC9C4\uD759\uC5D0\uC11C \uB35C \uBE60\uC9C0\uACE0, \uB192\uC774\uBA74 \uAD6C\uB984 \uC800\uD56D\uC774 \uC904\uC5B4\uC694." },
  { k: "hf", n: "\uC55E \uCC28\uACE0", u: "mm", g: "\uC11C\uC2A4\uD39C\uC158", min: -60, max: 120, st: 5, d: 0, t: "\uB0AE\uCD94\uBA74 \uBB34\uAC8C \uC911\uC2EC\uC774 \uB0B4\uB824\uAC00\uACE0, \uB192\uC774\uBA74 \uC694\uCCA0\uC744 \uB118\uAE30 \uC26C\uC6CC\uC694." },
  { k: "hr", n: "\uB4A4 \uCC28\uACE0", u: "mm", g: "\uC11C\uC2A4\uD39C\uC158", min: -60, max: 120, st: 5, d: 0, t: "\uB4A4\uB97C \uC55E\uBCF4\uB2E4 \uB192\uC774\uBA74 \uD68C\uB450\uC131\uC774 \uC0B4\uC544\uB098\uC694." },
  { k: "kf", n: "\uC55E \uC2A4\uD504\uB9C1", u: "%", g: "\uC11C\uC2A4\uD39C\uC158", min: 50, max: 250, st: 5, d: 100, t: "\uB2E8\uB2E8\uD558\uBA74 \uBC18\uC751\uC774 \uBE60\uB974\uACE0, \uBD80\uB4DC\uB7EC\uC6B0\uBA74 \uAC70\uCE5C \uAE38\uC5D0\uC11C \uBC14\uD034\uAC00 \uBD99\uC5B4 \uC788\uC5B4\uC694." },
  { k: "kr", n: "\uB4A4 \uC2A4\uD504\uB9C1", u: "%", g: "\uC11C\uC2A4\uD39C\uC158", min: 50, max: 250, st: 5, d: 100, t: "\uB4A4\uAC00 \uB2E8\uB2E8\uD560\uC218\uB85D \uC624\uBC84\uC2A4\uD2F0\uC5B4 \uC131\uD5A5\uC774 \uCEE4\uC838\uC694." },
  { k: "bf", n: "\uC55E \uC555\uCD95 \uAC10\uC1E0", u: "%", g: "\uB310\uD37C", min: 40, max: 220, st: 5, d: 100, t: "\uBC14\uD034\uAC00 \uC62C\uB77C\uC62C \uB54C \uBC84\uD2F0\uB294 \uD798." },
  { k: "br", n: "\uB4A4 \uC555\uCD95 \uAC10\uC1E0", u: "%", g: "\uB310\uD37C", min: 40, max: 220, st: 5, d: 100, t: "\uBC14\uD034\uAC00 \uC62C\uB77C\uC62C \uB54C \uBC84\uD2F0\uB294 \uD798." },
  { k: "rf", n: "\uC55E \uC2E0\uC7A5 \uAC10\uC1E0", u: "%", g: "\uB310\uD37C", min: 40, max: 220, st: 5, d: 100, t: "\uCC28\uCCB4\uAC00 \uB418\uD280\uB294 \uAC83\uC744 \uC7A1\uC544\uC694." },
  { k: "rr", n: "\uB4A4 \uC2E0\uC7A5 \uAC10\uC1E0", u: "%", g: "\uB310\uD37C", min: 40, max: 220, st: 5, d: 100, t: "\uCC28\uCCB4\uAC00 \uB418\uD280\uB294 \uAC83\uC744 \uC7A1\uC544\uC694." },
  { k: "af", n: "\uC55E \uC548\uD2F0\uB864 \uBC14", u: "%", g: "\uB864 / \uC5BC\uB77C\uC778\uBA3C\uD2B8", min: 0, max: 300, st: 10, d: 100, t: "\uC62C\uB9AC\uBA74 \uC55E\uC774 \uB35C \uAE30\uC6B8\uACE0 \uC5B8\uB354\uC2A4\uD2F0\uC5B4 \uCABD\uC73C\uB85C \uAC00\uC694." },
  { k: "ar", n: "\uB4A4 \uC548\uD2F0\uB864 \uBC14", u: "%", g: "\uB864 / \uC5BC\uB77C\uC778\uBA3C\uD2B8", min: 0, max: 300, st: 10, d: 100, t: "\uC62C\uB9AC\uBA74 \uB4A4\uAC00 \uB35C \uAE30\uC6B8\uACE0 \uC624\uBC84\uC2A4\uD2F0\uC5B4 \uCABD\uC73C\uB85C \uAC00\uC694." },
  { k: "cf", n: "\uC55E \uCEA0\uBC84", u: "\xB0", g: "\uB864 / \uC5BC\uB77C\uC778\uBA3C\uD2B8", min: -6, max: 2, st: 0.1, d: -1, t: "\uC74C\uC218\uBA74 \uCF54\uB108\uC5D0\uC11C \uBC14\uAE65 \uD0C0\uC774\uC5B4\uAC00 \uB354 \uB113\uAC8C \uB2FF\uC544\uC694." },
  { k: "cr", n: "\uB4A4 \uCEA0\uBC84", u: "\xB0", g: "\uB864 / \uC5BC\uB77C\uC778\uBA3C\uD2B8", min: -6, max: 2, st: 0.1, d: -1.2, t: "\uC74C\uC218\uBA74 \uCF54\uB108\uC5D0\uC11C \uBC14\uAE65 \uD0C0\uC774\uC5B4\uAC00 \uB354 \uB113\uAC8C \uB2FF\uC544\uC694." },
  { k: "tf", n: "\uC55E \uD1A0", u: "\xB0", g: "\uB864 / \uC5BC\uB77C\uC778\uBA3C\uD2B8", min: -1, max: 1, st: 0.05, d: 0, t: "\uD1A0\uC544\uC6C3(\uC74C\uC218)\uC740 \uD68C\uB450\uAC00 \uBE60\uB974\uACE0, \uD1A0\uC778\uC740 \uC9C1\uC9C4\uC774 \uC548\uC815\uB3FC\uC694." },
  { k: "tr", n: "\uB4A4 \uD1A0", u: "\xB0", g: "\uB864 / \uC5BC\uB77C\uC778\uBA3C\uD2B8", min: -1, max: 1, st: 0.05, d: 0.1, t: "\uD1A0\uC778\uC740 \uB4A4\uB97C \uC548\uC815\uC2DC\uCF1C\uC694." },
  { k: "bp", n: "\uBE0C\uB808\uC774\uD06C \uD798", u: "%", g: "\uBE0C\uB808\uC774\uD06C", min: 60, max: 180, st: 5, d: 100, t: "\uB108\uBB34 \uD06C\uBA74 \uBC14\uD034\uAC00 \uC27D\uAC8C \uC7A0\uACA8\uC694." },
  { k: "bb", n: "\uC55E \uBC30\uBD84", u: "%", g: "\uBE0C\uB808\uC774\uD06C", min: 40, max: 80, st: 1, d: 60, t: "\uC55E\uC73C\uB85C \uBCF4\uB0B4\uBA74 \uC548\uC815\uC801\uC774\uACE0, \uB4A4\uB85C \uBCF4\uB0B4\uBA74 \uD68C\uC804\uC774 \uC26C\uC6CC\uC694." },
  { k: "df", n: "\uC55E \uCC28\uB3D9 \uC7A0\uAE08", u: "%", g: "\uCC28\uB3D9 \uC7A5\uCE58", min: 0, max: 100, st: 5, d: 10, t: "\uC55E\uBC14\uD034 \uC591\uCABD\uC744 \uC5BC\uB9C8\uB098 \uBB36\uC744\uC9C0." },
  { k: "dr", n: "\uB4A4 \uCC28\uB3D9 \uC7A0\uAE08", u: "%", g: "\uCC28\uB3D9 \uC7A5\uCE58", min: 0, max: 100, st: 5, d: 30, t: "\uB192\uC73C\uBA74 \uD0C8\uCD9C\uC774 \uC27D\uACE0 \uB4DC\uB9AC\uD504\uD2B8\uAC00 \uAE38\uC5B4\uC838\uC694." },
  { k: "dc", n: "\uC55E \uAD6C\uB3D9 \uBC30\uBD84", u: "%", g: "\uCC28\uB3D9 \uC7A5\uCE58", min: 0, max: 70, st: 5, d: 40, t: "\uC0AC\uB95C\uAD6C\uB3D9 \uCC28\uC758 \uC55E\uBC14\uD034 \uBAAB." },
  { k: "wf", n: "\uC55E \uB2E4\uC6B4\uD3EC\uC2A4", u: "%", g: "\uACF5\uB825", min: 0, max: 300, st: 10, d: 100, t: "\uACE0\uC18D \uCF54\uB108 \uC811\uC9C0\uB825\uACFC \uACF5\uAE30 \uC800\uD56D\uC744 \uD568\uAED8 \uB298\uB824\uC694." },
  { k: "wr", n: "\uB4A4 \uB2E4\uC6B4\uD3EC\uC2A4", u: "%", g: "\uACF5\uB825", min: 0, max: 300, st: 10, d: 100, t: "\uACE0\uC18D \uCF54\uB108 \uC811\uC9C0\uB825\uACFC \uACF5\uAE30 \uC800\uD56D\uC744 \uD568\uAED8 \uB298\uB824\uC694." },
  { k: "sl", n: "\uC870\uD5A5\uAC01", u: "%", g: "\uC870\uD5A5", min: 70, max: 170, st: 5, d: 100, t: "\uB4DC\uB9AC\uD504\uD2B8\uC5D0\uB294 \uD070 \uAC01\uB3C4\uAC00 \uC88B\uC544\uC694." }
];
var COMP = Object.keys(TYRES);
var D = Math.PI / 180;
var RPM = 30 / Math.PI;
function stock(s) {
  const t = {};
  for (const d of TUNES) t[d.k] = d.d;
  t.comp = COMP.indexOf(s.tyre);
  t.pf = t.pr = s.press;
  t.cf = +(s.camber[0] / D).toFixed(1);
  t.cr = +(s.camber[1] / D).toFixed(1);
  t.tf = +(s.toe[0] / D).toFixed(2);
  t.tr = +(s.toe[1] / D).toFixed(2);
  t.bb = Math.round(s.bias * 100);
  t.df = Math.round(s.lock[0] * 100);
  t.dr = Math.round(s.lock[1] * 100);
  t.dc = Math.round((s.drv === 0 ? 1 : s.drv === 1 ? 0 : s.split) * 100);
  return t;
}
var gq = { y: 0, nx: 0, ny: 1, nz: 0, s: 0, w: 0 };
var Car = class {
  constructor(s, wp, tune) {
    this.s = s;
    this.wp = wp;
    this.b = new Body();
    this.w = [];
    this.thr = 0;
    this.brk = 0;
    this.st = 0;
    this.hb = 0;
    this.clutchIn = 0;
    /** all-wheel holding brake, 0..1 */
    this.hold = 0;
    this.as = { abs: 1, tc: 1, esc: 1, steer: 1, auto: true };
    this.we = 80;
    this.gear = 1;
    this.gT = 0;
    this.next = 1;
    this.cl = 0;
    this.boost = 0;
    this.shiftAge = 1;
    this.cut = 0;
    this.bl = [1e9, 1e9, 1e9, 1e9];
    this.Tl = 1e9;
    this.eb = [0, 0, 0, 0];
    /** brake torque that holds a spinning wheel at low speed, Nm */
    this.bt = [0, 0, 0, 0];
    this.tcF = 1;
    this.delta = 0;
    this.on = true;
    this.rel = true;
    this.hits = [];
    this.drsOpen = false;
    this.lift = 0;
    this.dmg = 0;
    this.Te = 0;
    this.ay = 0;
    this.axg = 0;
    /** body slip angle and how fast it grows */
    this.slide = 0;
    this.sv = 0;
    this.fuel = 1;
    this.absOn = false;
    this.tcOn = false;
    this.escOn = false;
    this.msprung = 1;
    this.sm = 1;
    this.L = 2.7;
    this.hull = [];
    this.sus = 1;
    this.odo = 0;
    this.slow = 0;
    this.rideF = 0;
    this.rideR = 0;
    this.comY = 0;
    this.comZ = 0;
    this.ratios = [];
    this.fin = 1;
    this.tqMul = 1;
    this.limRpm = 6e3;
    this.brT = 1e3;
    this.down = 0;
    this.drag = 0;
    this.ringT = 0;
    this.tune = { ...stock(s), ...tune || {} };
    this.apply();
  }
  /** rebuild every derived number from the tuning sheet */
  apply(t = this.tune) {
    this.tune = t;
    const s = this.s, wp = this.wp, M = s.mass * (1 - 0.04 * t.weight), um = s.um, ms = M - 4 * um;
    this.msprung = ms;
    this.sm = ms / M;
    const zf = (wp[0][2] + wp[1][2]) / 2, zr = (wp[2][2] + wp[3][2]) / 2, L = this.L = Math.abs(zf - zr), zc = zf * s.front + zr * (1 - s.front);
    this.comY = s.h;
    this.comZ = zc;
    const [W2, H3, Ln] = s.dim, b = this.b;
    b.m = ms;
    const kI = s.I ?? 1;
    b.ix = ms * (Ln * Ln * 0.9 + H3 * H3) / 12 * kI + um * L * L;
    b.iz = ms * (W2 * W2 + H3 * H3) / 12 * kI * 1.05;
    b.iy = ms * (Ln * Ln * 0.92 + W2 * W2) / 12 * kI + um * L * L;
    const old = this.w, tr = Math.abs(wp[0][0] - wp[1][0]);
    this.w = wp.map((p, i) => {
      const f2 = i < 2, load = ms * G0 * (f2 ? s.front : 1 - s.front) / 2, fr = s.freq[f2 ? 0 : 1], k0 = Math.pow(2 * Math.PI * fr, 2) * load / G0, k = k0 * t[f2 ? "kf" : "kr"] / 100, cc = 2 * Math.sqrt(k0 * load / G0), R = p[3] ?? 0.33, Wd = p[4] ?? 0.23, mu = s.grip[f2 ? 0 : 1];
      const q = { x: p[0], y: p[1] - s.h, z: p[2] - zc, R, W: Wd, mu, F0: load, k, k3: k * 16, cb: cc * s.zeta[0] * t[f2 ? "bf" : "br"] / 100, cr: cc * s.zeta[1] * t[f2 ? "rf" : "rr"] / 100, knee: 0.12, fast: 0.42, up: s.trav[0], dn: s.trav[1], mass: um, kt: s.kt, ct: s.kt * 16e-4, Iw: Math.max(0.6, um * 0.62 * R * R), tyre: TYRES[COMP[t.comp]], By: s.By, relX: s.rel[0], relY: s.rel[1], camber: t[f2 ? "cf" : "cr"] * D, toe: t[f2 ? "tf" : "tr"] * D, rc: s.rc[f2 ? 0 : 1], gain: s.gain, press: t[f2 ? "pf" : "pr"] };
      const w = old[i] ?? new Wheel(q);
      w.s = q;
      w.ext = t[f2 ? "hf" : "hr"] / 1e3;
      return w;
    });
    this.ratios = s.gears.map((g, i) => {
      const n = s.gears.length;
      return i === n - 1 || n < 2 ? g : g * (1 - t.gear / 100 * (1 - i / (n - 1)));
    });
    this.fin = s.final * (1 + t.final / 100);
    this.tqMul = 1 + 0.07 * t.power;
    this.limRpm = s.lim + t.power * 90;
    this.brT = s.brake * t.bp / 100;
    const hw = W2 / 2 - 0.06, y0 = -s.h, z0 = -Ln / 2 - zc * 0 - zc, z1 = Ln / 2 - zc, y1 = H3 - s.h, clr = Math.min(0.16, H3 * 0.12) + (wp[0][3] > 0.6 ? 0.55 : 0);
    this.hull = [[-hw * 0.9, y0 + clr + 0.1, z0 + 0.12], [hw * 0.9, y0 + clr + 0.1, z0 + 0.12], [-hw * 0.9, y0 + clr + 0.12, z1 - 0.12], [hw * 0.9, y0 + clr + 0.12, z1 - 0.12], [-hw, y0 + H3 * 0.5, z0 + Ln * 0.16], [hw, y0 + H3 * 0.5, z0 + Ln * 0.16], [-hw, y0 + H3 * 0.55, z1 - Ln * 0.12], [hw, y0 + H3 * 0.55, z1 - Ln * 0.12], [-hw * 0.72, y1, z0 + Ln * 0.42], [hw * 0.72, y1, z0 + Ln * 0.42], [-hw * 0.72, y1 - 0.04, z1 - Ln * 0.25], [hw * 0.72, y1 - 0.04, z1 - Ln * 0.25], [0, y0 + clr, 0], [-hw * 0.9, y0 + clr, 0], [hw * 0.9, y0 + clr, 0]];
  }
  place(x, y, z, yaw, pitch = 0, roll = 0) {
    const b = this.b;
    b.setYPR(yaw, pitch, roll);
    const R = b.R, cy = this.comY + 0.01, cz = this.comZ;
    b.px = x + R[1] * cy + R[2] * cz;
    b.py = y + R[4] * cy + R[5] * cz;
    b.pz = z + R[7] * cy + R[8] * cz;
    b.vx = b.vy = b.vz = b.wx = b.wy = b.wz = 0;
    for (const w of this.w) {
      w.c = -w.ext;
      w.wv = 0;
      w.w = 0;
      w.ux = w.uy = 0;
      w.hb = 0;
      w.Fz = 0;
      w.Ts = w.Tc = Math.max(24, w.s.tyre.T - w.s.tyre.Tw * 0.75);
    }
    this.gear = 1;
    this.we = this.s.idle / RPM;
    this.cl = 0;
  }
  curve(rpm) {
    const q = this.s.tq;
    if (rpm <= q[0][0]) return q[0][1] * clamp(rpm / q[0][0] * 1.1, 0.3, 1);
    for (let i = 1; i < q.length; i++) if (rpm < q[i][0]) return lerp(q[i - 1][1], q[i][1], (rpm - q[i - 1][0]) / (q[i][0] - q[i - 1][0]));
    return q[q.length - 1][1] * Math.max(0, 1 - (rpm - q[q.length - 1][0]) / 900);
  }
  get rpm() {
    return this.we * RPM;
  }
  get kmh() {
    const b = this.b, f2 = Math.abs(b.fwd);
    return (f2 > 1 ? Math.max(f2, Math.hypot(b.vx, b.vz)) : f2) * 3.6;
  }
  ratio(g) {
    return g === 0 ? 0 : g < 0 ? -this.s.rev * this.fin : this.ratios[g - 1] * this.fin;
  }
  shiftTo(g) {
    if (g === this.gear || this.gT > 0 || g > this.ratios.length || g < -1) return;
    if (g > 0 && this.gear > g && this.vw() * this.ratio(g) * RPM > this.limRpm * 1.02) return;
    this.next = g;
    this.gT = this.s.ev ? 0.02 : this.s.shift;
    this.shiftAge = 0;
  }
  vw() {
    return Math.abs(this.b.fwd) / (this.w[2].s.R * 0.97);
  }
  box(h, V) {
    const s = this.s;
    this.shiftAge += h;
    if (this.gT > 0) {
      this.gT -= h;
      if (this.gT <= 0) {
        this.gear = this.next;
      }
      return;
    }
    if (!this.as.auto) return;
    if (Math.abs(V) < 1.2) {
      if (this.gear >= 0 && this.brk > 0.3 && this.thr < 0.05 && this.down > (this.rel ? 0.1 : Math.abs(this.b.R[5]) > 0.035 ? 1e9 : 0.5)) {
        this.shiftTo(-1);
        return;
      }
      if (this.gear <= 0 && this.thr > 0.05 && this.brk < 0.05) {
        this.shiftTo(1);
        return;
      }
    }
    if (this.gear < 0) {
      if (this.thr > 0.05 && V > -1.5) this.shiftTo(1);
      return;
    }
    if (this.gear === 0) {
      this.shiftTo(1);
      return;
    }
    if (this.ratios.length < 2 || this.shiftAge < 0.32 || !this.grounded) return;
    const g = this.gear, th = Math.max(this.thr, this.as.tc ? 0 : 0), r = this.vw() * this.ratio(g) * RPM, up = lerp(s.idle + (s.up - s.idle) * 0.27, s.up + this.tune.power * 90, Math.pow(th, 1.1));
    if (g < this.ratios.length && this.brk < 0.1 && r > up) {
      const slip = this.s.drv === 0 ? this.w[0].slip : this.w[2].slip;
      if (slip < 2.5 || r > s.up * 0.98) {
        this.shiftTo(g + 1);
        return;
      }
    }
    if (g > 1) {
      const lo = lerp(s.idle * 1.3, s.up * this.ratios[g - 1] / this.ratios[g - 2] * 0.9, Math.pow(th, 1.4)), lb = this.brk > 0.25 ? s.up * 0.5 : 0;
      if (r < Math.max(lo, lb) && r * this.ratios[g - 2] / this.ratios[g - 1] < s.up * 0.93) this.shiftTo(g - 1);
    }
  }
  get grounded() {
    return this.w[0].on || this.w[1].on || this.w[2].on || this.w[3].on;
  }
  /** one step of simulation, h about 1/240 s */
  step(h, W2) {
    const { b, s, w, t } = { b: this.b, s: this.s, w: this.w, t: this.tune }, R = b.R;
    b.clear();
    const M = this.msprung, V = b.fwd, aV = Math.abs(V);
    b.fy -= M * G0;
    const sm = this.sm;
    this.down = this.brk > 0.3 && aV < 1.2 ? this.down + h : 0;
    if (aV > 1.8) this.rel = false;
    else if (this.brk < 0.05) this.rel = true;
    let thr = this.on ? this.thr : 0, brk = this.brk;
    if (this.gear < 0 && this.as.auto) {
      const q2 = thr;
      thr = this.on ? brk : 0;
      brk = q2;
    }
    if (this.hold > brk) brk = this.hold;
    const lock = s.steer * t.sl / 100, vlat = b.vx * R[0] + b.vy * R[3] + b.vz * R[6], aid = this.as.steer, pk = 0.135 * w[0].s.tyre.pk * 15 / s.By * (1 + SURF[w[0].surf].loose * 1.6), mu = Math.max(0.15, (w[0].muN + w[1].muN) / 2), wyB = R[1] * b.wx + R[4] * b.wy + R[7] * b.wz, x = this.st, ax = Math.abs(x);
    const kin = Math.min(lock, Math.atan(this.L * mu * G0 * (1 + this.dn(aV)) / Math.max(V * V, 1))), full = Math.min(lock, kin + pk * (1.05 + 0.5 * (1 - aid))), ask = Math.sign(x) * (kin * ax + (full - kin) * ax * ax * ax), tail = V > 3 ? Math.atan2(vlat + wyB * Math.abs(w[2].s.z), aV) : 0, wide = Math.sign(tail) * Math.max(0, Math.abs(tail) - pk * 0.8), turn = lerp(x * lock, ask, 1 - (1 - aid) * (1 - aid)) + clamp(wide, -0.7, 0.7) * aid * sstep(3, 9, V);
    const cg = aV > 3 ? Math.atan2(vlat, aV) : 0, bM = Math.min(1.06, lock * 1.02);
    let sl = turn;
    this.sv += ((aV > 3 ? clamp((cg - this.slide) / h, -6, 6) : 0) - this.sv) * Math.min(1, h / 0.035);
    this.slide = cg;
    if (this.as.drift && aid > 0 && V > 2) {
      const k = sstep(0.06, 0.17, Math.abs(cg)) * sstep(3, 7, V), into = -this.st * Math.sign(cg);
      sl = clamp(cg + this.sv * 0.15, -1.2, 1.2) + this.st * pk * 1.55 * (into > 0 ? 1 - sstep(bM - 0.32, bM, Math.abs(cg)) : 1.25) + Math.sign(cg) * Math.max(0, Math.abs(cg) - bM + 0.2) * 0.9;
      sl = lerp(turn, sl, k);
    }
    const want = clamp(sl, -lock, lock);
    this.delta += clamp(want - this.delta, -h * 5.5, h * 5.5);
    const dl = this.delta, tn = Math.tan(dl), tw = Math.abs(w[0].s.x - w[1].s.x) / 2;
    w[0].steer = Math.abs(tn) < 1e-4 ? dl : Math.atan(this.L / (this.L / tn + tw * 0.7));
    w[1].steer = Math.abs(tn) < 1e-4 ? dl : Math.atan(this.L / (this.L / tn - tw * 0.7));
    if (s.rs) {
      const q2 = -dl * s.rs * (1 - 2 * sstep(14, 22, aV));
      w[2].steer = w[3].steer = q2;
    }
    for (let a = 0; a < 2; a++) {
      const l = w[a * 2], r = w[a * 2 + 1], Kb = s.arb[a] * t[a ? "ar" : "af"] / 100, df = l.c + l.ext - r.c - r.ext, F = Kb * df, tr = Math.abs(l.s.x - r.s.x), Fy = l.Fy + r.Fy, g = -Fy * l.s.rc / tr;
      l.arb = F;
      r.arb = -F;
      const an = a ? s.anti[1] : -s.anti[0];
      l.geo = -g + l.Fx * an;
      r.geo = g + r.Fx * an;
    }
    if (s.act) this.active(h, aV);
    for (const q2 of w) q2.strut(b, W2, h);
    this.box(h, V);
    this.aids(h, V, thr, brk);
    const n = 4, q = h / n;
    let f0 = 0, f1 = 0, f2 = 0, f3 = 0, g02 = 0, g12 = 0, g2 = 0, g3 = 0;
    for (let i = 0; i < n; i++) {
      this.drive(q, thr, brk, V);
      f0 += w[0].Fx;
      f1 += w[1].Fx;
      f2 += w[2].Fx;
      f3 += w[3].Fx;
      g02 += w[0].Fy;
      g12 += w[1].Fy;
      g2 += w[2].Fy;
      g3 += w[3].Fy;
    }
    w[0].Fx = f0 / n;
    w[1].Fx = f1 / n;
    w[2].Fx = f2 / n;
    w[3].Fx = f3 / n;
    w[0].Fy = g02 / n;
    w[1].Fy = g12 / n;
    w[2].Fy = g2 / n;
    w[3].Fy = g3 / n;
    for (const k of w) {
      if (k.on) {
        const fx = k.Fx * sm, fy = k.Fy * sm, tr = k.s.R * 0.1 * (1 - sstep(0.3, 1.2, k.slip)) * Math.sign(k.vx || 1);
        b.push(k.ex * fx + k.rx * fy, k.ey * fx + k.ry * fy, k.ez * fx + k.rz * fy, k.cx - k.ex * tr, k.cy - k.ey * tr, k.cz - k.ez * tr);
      }
      k.heat(h, W2.temp, V);
    }
    this.aero(h, W2);
    this.ay = (b.ax * R[0] + b.ay * R[3] + b.az * R[6]) / G0;
    b.step(h);
    this.axg = -(b.ax * R[2] + b.ay * R[5] + b.az * R[8]) / G0;
    this.odo += aV * h;
    for (let i = 0; i < 15; i++) {
      const p = this.hull[i], v = hullPoint(b, W2, p[0], p[1], p[2], gq, i > 11 ? 0.16 : 0.42, 0.1);
      if (v > 1.2) this.hits.push({ v, x: p[0], y: p[1], z: p[2] });
    }
    if (aV < 0.06 && b.speed < 0.06 && Math.abs(b.wy) < 0.02 && thr < 0.02 && this.grounded && R[4] > 0.3) this.slow += h;
    else this.slow = 0;
  }
  get still() {
    return this.slow > 1.5;
  }
  dn(V) {
    return 0.5 * 1.2 * V * V * (this.s.cla[0] * this.tune.wf + this.s.cla[1] * this.tune.wr) / 100 / (this.s.mass * G0);
  }
  aero(h, W2) {
    const b = this.b, R = b.R, s = this.s, t = this.tune, rx = b.vx - W2.wind[0], ry = b.vy - W2.wind[1], rz = b.vz - W2.wind[2], u = -(rx * R[2] + ry * R[5] + rz * R[8]), v = rx * R[0] + ry * R[3] + rz * R[6], up = rx * R[1] + ry * R[4] + rz * R[7], q = 0.5 * 1.225 * W2.rho * this.sm;
    const open = this.drsOpen ? s.drs ?? 0 : 0, wf = t.wf / 100, wr = t.wr / 100;
    let dn0 = s.cla[0] * wf, dn1 = s.cla[1] * wr * (1 - open * 0.62);
    const cd = s.cda * (1 - open * 0.16) + (dn0 + dn1 - s.cla[0] - s.cla[1]) * 0.16;
    if (s.ge) {
      const hf = clamp(0.5 * (this.w[0].c + this.w[1].c) * 1e3, -60, 60), k = 1 + s.ge * (hf > 28 ? 0.28 - (hf - 28) * 0.05 : hf * 0.01);
      dn0 *= k;
      dn1 *= k;
    }
    const u2 = u * Math.abs(u);
    b.pushB(-q * v * Math.abs(v) * s.dim[1] * s.dim[2] * 0.55, -q * up * Math.abs(up) * s.dim[0] * s.dim[2] * 0.9, q * u2 * cd, 0, 0.06, 0);
    this.drag = q * u2 * cd;
    this.down = this.down;
    const zf = this.w[0].s.z, zr = this.w[2].s.z;
    if (u > 0) {
      b.pushB(0, -q * u * u * dn0, 0, 0, 0, zf);
      b.pushB(0, -q * u * u * dn1, 0, 0, 0, zr);
    }
    b.tx -= b.wx * 30 * this.sm;
    b.tz -= b.wz * 30 * this.sm;
  }
  /** air springs hold the height, valves change damping with body motion, bars counter roll */
  active(h, V) {
    const w = this.w, k = this.s.act, b = this.b, R = b.R;
    for (let i = 0; i < 4; i++) {
      const q = w[i], up = b.vy + (b.wz * (R[0] * q.s.x + R[2] * q.s.z) - b.wx * (R[6] * q.s.x + R[8] * q.s.z)), rel = q.wv - (R[1] * b.vx + R[4] * up + R[7] * b.vz);
      const good = up * -rel > 0;
      q.cc += clamp((good ? 1.55 : 0.62) * (1 + V * 6e-3) - q.cc, -h * 45, h * 45);
    }
    const roll = this.ay * this.b.m * G0 * this.comY * 0.55 * k / Math.abs(w[0].s.x - w[1].s.x) / 2, lim = w[0].s.F0 * 0.5;
    for (let i = 0; i < 4; i++) {
      const a = clamp((i & 1 ? -1 : 1) * roll, -lim, lim);
      w[i].act += (a - w[i].act) * Math.min(1, h * 14);
    }
  }
  aids(h, V, thr, brk) {
    const { w, s, b, as } = this, aV = Math.abs(V);
    this.absOn = this.escOn = false;
    const pk = (q) => 0.105 * q.s.tyre.pk * (1 + SURF[q.surf].loose * 1.9), r = this.gT > 0 ? 0 : this.ratio(this.gear);
    for (let i = 0; i < 4; i++) {
      const q = w[i], v = Math.abs(q.vx);
      if (as.abs && (brk > 0.04 || this.eb[i] > 0.02) && v > 0.9 && q.on) {
        const la = q.sy / (0.15 * q.s.tyre.pk * (1 + SURF[q.surf].loose * 1.9)), wt = v * (1 - (as.abs > 1 ? 0.9 : 1.04) * pk(q) * Math.sqrt(Math.max(0.1, 1 - la * la)) * (i > 1 ? 0.86 : 1)) / (q.s.R * 0.97);
        this.bl[i] = Math.max(0, Math.abs(q.Fx) * q.s.R + (Math.abs(q.w) - wt) * q.s.Iw / 0.016) * (1 + 0.05 * Math.sin(this.odo * 0 + this.ringT * 75));
      } else this.bl[i] = 1e9;
    }
    this.ringT += h;
    if (as.tc && thr > 0.04 && r) {
      const dir2 = Math.sign(r), dm = !!as.drift, sp = s.drv === 0 ? 1 : s.drv === 1 ? 0 : (dm ? Math.min(12, this.tune.dc) : this.tune.dc) / 100, al = (i) => {
        const q = w[i], v = q.vx * dir2, k = dm && i > 1 ? 0.5 - 0.3 * sstep(0.6, 0.95, Math.abs(this.slide)) : (as.tc > 1 ? 0.92 : 1.18) * pk(q) * Math.sqrt(Math.max(0.05, 1 - Math.min(0.95, Math.pow(q.sy / (0.135 * q.s.tyre.pk), 2) * (as.tc > 1 ? 0.8 : 0.4)))), wt = (v + Math.max(Math.abs(v), 2.2) * k) / (q.s.R * 0.97);
        const over = q.w * dir2 - wt, cap = q.on ? q.muN * q.Fz * q.s.R * (over > 0 ? Math.max(0, 1 - over * q.s.R * 1.6 / Math.max(2.2, Math.abs(v) * 0.2)) : 1 + 0.5 * Math.min(1, -over * q.s.R / (Math.max(2.2, Math.abs(v)) * k))) : 5;
        return Math.max(0, cap * (dm && i > 1 ? 1.15 : Math.sqrt(Math.max(0.1, 1 - Math.pow(q.sy / (0.17 * q.s.tyre.pk), 2)))));
      }, ax = (i, lk) => {
        const a = al(i), b_ = al(i + 1);
        return lerp(2 * Math.min(a, b_), a + b_, clamp(Math.max(lk + 0.25, dm ? 0 : 1 - sstep(7, 13, aV)), 0, 1));
      };
      const F = sp > 0 ? ax(0, this.tune.df / 100) : 0, B = sp < 1 ? ax(2, this.tune.dr / 100) : 0;
      const T = s.drv === 0 ? F : s.drv === 1 || dm ? B / (1 - sp) : lerp(Math.min(F / Math.max(0.05, sp), B / Math.max(0.05, 1 - sp)), F + B, clamp(s.lock[2] + 0.2, 0, 1));
      this.Tl = Math.max(4, T / (Math.abs(r) * s.eff) * 1.02);
    } else this.Tl = 1e9;
    this.tcF = Math.min(1, this.tcF + h * 3);
    for (let a = 0; a < 4; a += 2) {
      const l = w[a], k = w[a + 1], vs = (q) => Math.abs(q.w) * q.s.R * 0.97 - Math.abs(q.vx), d = vs(l) - vs(k), on = as.tc && !as.drift && thr > 0.04 && r && aV < 13 && (a ? s.drv !== 0 : s.drv !== 1), T = on ? clamp((Math.abs(d) - 0.45) * 1700, 0, 6500) * (1 - sstep(8, 13, aV)) : 0;
      for (let j = 0; j < 2; j++) {
        const T1 = (j ? d < 0 : d > 0) ? T : 0;
        this.bt[a + j] += clamp(T1 - this.bt[a + j], -h * 6e4, h * 26e3);
      }
    }
    for (let i = 0; i < 4; i++) this.eb[i] = Math.max(0, this.eb[i] - h * 6);
    const kE = sstep(5, 9, V);
    if (as.esc && kE > 0 && this.grounded) {
      const R = b.R, wy = -(R[1] * b.wx + R[4] * b.wy + R[7] * b.wz), mu = (w[0].muN + w[1].muN + w[2].muN + w[3].muN) / 4, lim = mu * G0 * (1 + this.dn(aV)) / V, ref = clamp(V * this.delta / (this.L + 22e-4 * V * V), -lim, lim), beta = Math.atan2(b.vx * R[0] + b.vy * R[3] + b.vz * R[6] - wy * Math.abs(w[2].s.z), V), e = wy - ref, th = as.esc > 1 ? 0.06 : 0.12, b0 = as.esc > 1 ? 0.075 : 0.125;
      if (Math.abs(e) > th && Math.abs(wy) > Math.abs(ref) && wy * e > 0 || Math.abs(beta) > b0) {
        const sg = Math.sign(wy) || -Math.sign(beta), i = sg > 0 ? 0 : 1, p = clamp((Math.abs(e) - th) * 4 * (wy * e > 0 ? 1 : 0) + Math.max(0, Math.abs(beta) - b0) * 6, 0, 1) * kE;
        this.eb[i] = Math.max(this.eb[i], p);
        this.tcF = Math.min(this.tcF, 1 - p * 0.8);
        this.escOn = p > 0.1;
      } else if (Math.abs(ref) > 0.1 && Math.abs(wy) < Math.abs(ref) - th * 2) {
        const i = ref > 0 ? 3 : 2;
        this.eb[i] = Math.max(this.eb[i], 0.22 * kE);
        this.tcF = Math.min(this.tcF, 1 - 0.25 * kE);
        this.escOn = kE > 0.5;
      }
    }
  }
  drive(h, thr, brk, V) {
    const { s, w } = this, t = this.tune, r = this.gT > 0 ? 0 : this.ratio(this.gear), sp = s.drv === 0 ? 1 : s.drv === 1 ? 0 : (this.as.drift ? Math.min(12, t.dc) : t.dc) / 100, wF = (w[0].w + w[1].w) / 2, wR = (w[2].w + w[3].w) / 2, wg = (sp * wF + (1 - sp) * wR) * r;
    const rpm = this.we * RPM, idle = s.idle;
    let th = thr * this.tcF;
    if (this.cut > 0) {
      this.cut -= h;
      th = 0;
    } else if (rpm > this.limRpm && !s.ev) this.cut = 0.035;
    if (this.gT > 0) th *= this.next > this.gear ? 0.05 : 0.55;
    const full = this.curve(rpm) * this.tqMul;
    let boost = 1;
    if (s.turbo) {
      const tg = th * sstep(s.idle, s.idle + (s.lim - s.idle) * 0.3, rpm), tc = s.turbo[1] * (1 - t.spool / 100 * 0.7) * (tg < this.boost ? 0.6 : 1);
      this.boost += (tg - this.boost) * Math.min(1, h / tc);
      boost = 1 - s.turbo[0] + s.turbo[0] * this.boost;
      if (t.spool) boost *= 1 - t.spool / 100 * 0.12 * sstep(0.5, 1, rpm / s.lim);
    }
    let peak0 = 0;
    for (const q of s.tq) peak0 = Math.max(peak0, q[1]);
    peak0 *= this.tqMul;
    const fr = s.ev ? full * 0.04 : s.tq[s.tq.length >> 1][1] * (0.045 + 0.075 * rpm / s.lim);
    let Te = th * (full * boost + fr) - fr;
    if (s.ev) {
      Te = th * full - (th < 0.02 && Math.abs(V) > 1 ? full * 0.16 : 0);
    } else if (rpm < idle && this.on) Te += (idle - rpm) * 0.22 * s.Ie / 0.2;
    const locked = Math.abs(this.we - wg) < 14;
    this.tcOn = false;
    if (Te > this.Tl) {
      if (locked) {
        Te = this.Tl;
        this.tcOn = true;
      } else if (rpm > s.launch) {
        Te = Math.min(Te, this.Tl * (0.96 - (rpm - s.launch) * 1e-3));
        this.tcOn = true;
      }
    }
    if (!locked && !s.ev && this.gT <= 0 && this.gear === 1 && rpm > s.launch && wg < s.launch / RPM * 0.9 && thr > 0.5) Te = Math.min(Te, peak0 * (1 - (rpm - s.launch) / 300));
    const lim = s.vmax ? sstep(s.vmax / 3.6 + 0.6, s.vmax / 3.6 - 0.6, Math.abs(V)) : 1;
    if (lim < 1 && Te > 0) Te *= lim;
    this.Te = Te;
    const wi = idle / RPM;
    let cap = 0;
    const peak = peak0 * 1.5;
    const slipW = Math.abs(wg);
    if (r && this.clutchIn < 0.5) {
      if (s.ev) this.cl = 1;
      else if (wg > wi * 1.04 && (wg > this.we * 0.9 || Math.abs(this.gear) !== 1)) this.cl = Math.min(1, this.cl + h * (this.cl < 0.5 ? 14 : 9));
      else this.cl = Math.max(0, thr > 0.03 ? 0.72 * Math.pow(clamp((rpm - idle * 0.8) / (s.launch - idle * 0.8), 0, 1.3), 1.9) : brk < 0.1 && this.as.auto && this.hb < 0.1 ? 0.05 : 0);
      cap = Math.min(this.cl * peak, this.Tl + (locked ? 60 : 0));
    } else this.cl = this.gT > 0 ? 0.25 : 0;
    let Tc = 0, iw = 0;
    const a = (i) => 1 / w[i].I;
    if (cap > 0) {
      iw = sp * sp * (a(0) + a(1)) / 4 + (1 - sp) * (1 - sp) * (a(2) + a(3)) / 4;
      const load = (sp * (w[0].Fx * w[0].s.R * a(0) + w[1].Fx * w[1].s.R * a(1)) / 2 + (1 - sp) * (w[2].Fx * w[2].s.R * a(2) + w[3].Fx * w[3].s.R * a(3)) / 2) * r;
      Tc = clamp(((this.we - wg) / h * 0.5 + Te / s.Ie + load) / (1 / s.Ie + r * r * iw), -cap * 0.7, cap);
    }
    this.we = Math.max(this.on ? 20 : 0, this.we + (Te - Tc) / s.Ie * h);
    const Td = Tc * r * (Tc * r * V >= 0 ? s.eff : 1 / s.eff);
    let Tf = Td * sp, Tr = Td * (1 - sp);
    if (s.drv === 2 && s.lock[2] > 0 && !this.as.drift) {
      const c = clamp((wR - wF) * 0.4 / (h * ((a(0) + a(1)) / 4 + (a(2) + a(3)) / 4)), -1, 1) * 0 + clamp((wR - wF) * 0.25 / (h * (a(0) + a(1) + a(2) + a(3)) / 4), -1e5, 1e5), m = 60 + s.lock[2] * (Math.abs(Td) * 0.75 + 500);
      const q = clamp(c, -m, m);
      Tf += q;
      Tr -= q;
    }
    const ax = (i, T, lk) => {
      const l = w[i], k = w[i + 1], m = 25 + lk * (Math.abs(T) * 0.6 + 260), q = clamp((l.w - k.w) * 0.3 / (h * (1 / l.I + 1 / k.I)), -m, m);
      return [T / 2 - q, T / 2 + q];
    };
    const [t0, t1] = ax(0, Tf, s.drv === 1 ? 0 : t.df / 100), [t2, t3] = ax(2, Tr, s.drv === 0 ? 0 : Math.max(this.as.drift ? 0.8 : 0, t.dr / 100));
    const bf = brk * this.brT * t.bb / 200, br = brk * this.brT * (1 - t.bb / 100) / 2, hb = this.hb * this.brT * 0.42;
    const bl = this.bl;
    this.absOn = bf > bl[0] || bf > bl[1] || br > bl[2] || br > bl[3];
    const bt = this.bt;
    w[0].spin(t0, Math.min(bf + this.eb[0] * this.brT * 0.3, bl[0]) + Math.min(bt[0], Math.abs(t0) * 1.02), h);
    w[1].spin(t1, Math.min(bf + this.eb[1] * this.brT * 0.3, bl[1]) + Math.min(bt[1], Math.abs(t1) * 1.02), h);
    w[2].spin(t2, Math.min(br + this.eb[2] * this.brT * 0.22, bl[2]) + hb + Math.min(bt[2], Math.abs(t2) * 1.02), h);
    w[3].spin(t3, Math.min(br + this.eb[3] * this.brT * 0.22, bl[3]) + hb + Math.min(bt[3], Math.abs(t3) * 1.02), h);
  }
};

// src/game/cars.ts
var D2 = Math.PI / 180;
var z8 = [5, 3.2, 2.143, 1.72, 1.314, 1, 0.822, 0.64];
var base = { drv: 2, split: 0.4, lock: [0.08, 0.3, 0.4], zeta: [0.24, 0.52], rc: [0.05, 0.1], gain: 0.7, anti: [0.06, 0.1], By: 13, rel: [0.09, 0.3], kt: 29e4, press: 2.3, camber: [-1 * D2, -1.2 * D2], toe: [0, 0.1 * D2], eff: 0.9, shift: 0.14, um: 48, cla: [0.02, 0.03], grip: [1, 1], bias: 0.6, steer: 0.55 };
var CARS = [
  { ...base, id: "ghost", pack: "ghost", n: "\uB864\uC2A4\uB85C\uC774\uC2A4 \uACE0\uC2A4\uD2B8", sub: "V12 \uD2B8\uC708\uD130\uBCF4 \xB7 \uC5D0\uC5B4 \uC11C\uC2A4\uD39C\uC158 \uC138\uB2E8", cls: "\uB7ED\uC154\uB9AC", mass: 2490, front: 0.5, h: 0.58, dim: [1.98, 1.57, 5.55], um: 56, tq: [[800, 520], [1200, 700], [1600, 850], [4250, 850], [5e3, 802], [5500, 720], [5800, 660], [6e3, 600]], idle: 650, lim: 6e3, Ie: 0.38, turbo: [0.45, 0.28], gears: z8, rev: 3.456, final: 2.81, up: 5600, launch: 2100, freq: [1.18, 1.3], zeta: [0.22, 0.5], arb: [17e3, 12e3], trav: [0.1, 0.1], tyre: "tour", grip: [1.05, 1.05], vmax: 250, brake: 9400, steer: 0.6, cda: 0.74, act: 0.55, rs: 0.12, price: 0, snd: "v12" },
  { ...base, id: "gls", pack: "gls", n: "\uB9C8\uC774\uBC14\uD750 GLS 600", sub: "\uBA54\uB974\uC138\uB370\uC2A4-\uB9C8\uC774\uBC14\uD750 \xB7 V8 \uCD5C\uACE0\uAE09 SUV", cls: "\uB7ED\uC154\uB9AC", mass: 2785, front: 0.52, h: 0.7, dim: [2.03, 1.84, 5.2], um: 62, tq: [[800, 380], [1500, 560], [2500, 730], [5e3, 730], [5500, 700], [6e3, 652], [6500, 602], [6700, 560]], idle: 600, lim: 6600, Ie: 0.3, turbo: [0.5, 0.32], gears: [5.35, 3.24, 2.25, 1.64, 1.21, 1, 0.865, 0.72, 0.6], rev: 4.8, final: 3.27, up: 6200, launch: 2400, shift: 0.12, freq: [1.24, 1.34], arb: [22e3, 17e3], trav: [0.12, 0.12], tyre: "tour", grip: [1.05, 1.06], vmax: 250, brake: 10900, bias: 0.58, cda: 0.98, act: 0.7, price: 0, snd: "v8t" },
  { ...base, id: "turbo", pack: "turbo", n: "\uD3EC\uB974\uC250 911 \uD130\uBCF4 S", sub: "\uC218\uD3C9\uB300\uD5A5 6\uAE30\uD1B5 \xB7 \uC0AC\uB95C\uAD6C\uB3D9", cls: "\uC2A4\uD3EC\uCE20", mass: 1640, front: 0.39, h: 0.46, dim: [1.9, 1.3, 4.54], um: 40, tq: [[1e3, 420], [1800, 640], [2500, 800], [4e3, 800], [5500, 790], [6e3, 760], [6750, 676], [7200, 560]], idle: 800, lim: 7200, Ie: 0.2, turbo: [0.48, 0.24], gears: [4.89, 3.17, 2.15, 1.56, 1.18, 0.94, 0.76, 0.61], rev: 3.9, final: 3.02, eff: 0.92, up: 6900, launch: 4600, shift: 0.06, split: 0.3, lock: [0.1, 0.45, 0.5], freq: [1.85, 2.05], zeta: [0.3, 0.62], arb: [26e3, 21e3], trav: [0.07, 0.08], rc: [0.03, 0.09], gain: 0.85, tyre: "sport", grip: [1.09, 1.18], By: 15, rel: [0.07, 0.22], brake: 8400, bias: 0.56, cda: 0.82, cla: [0.11, 0.16], camber: [-1.4 * D2, -1.7 * D2], act: 0.35, rs: 0.1, price: 0, snd: "flat6" },
  { ...base, id: "rover", pack: "rover", n: "\uB808\uC778\uC9C0\uB85C\uBC84", sub: "V8 \uC288\uD37C\uCC28\uC800 \xB7 \uC815\uD1B5 SUV", cls: "\uC624\uD504\uB85C\uB4DC", mass: 2585, front: 0.51, h: 0.74, dim: [2.04, 1.87, 5.05], um: 60, tq: [[900, 420], [1500, 660], [1850, 750], [4600, 750], [5500, 675], [6e3, 610], [6500, 530]], idle: 650, lim: 6500, Ie: 0.3, turbo: [0.48, 0.32], gears: z8, rev: 3.46, final: 3.31, up: 6200, launch: 2400, freq: [1.2, 1.28], arb: [2e4, 15e3], trav: [0.16, 0.16], lock: [0.15, 0.5, 0.7], split: 0.42, tyre: "tour", grip: [1.05, 1.05], vmax: 250, brake: 10300, bias: 0.58, cda: 1.02, act: 0.6, price: 0, snd: "v8t" },
  { ...base, id: "monster", pack: "monster", n: "\uBAAC\uC2A4\uD130 \uD2B8\uB7ED", sub: "1,500\uB9C8\uB825 \xB7 \uC9C0\uB984 1.7 m \uBC14\uD034", cls: "\uBAAC\uC2A4\uD130", mass: 5440, front: 0.5, h: 1.35, dim: [3.6, 3.1, 5.6], um: 330, I: 1.15, tq: [[1200, 900], [2500, 1500], [4e3, 1850], [5500, 1850], [6500, 1650], [7500, 1350]], idle: 1100, lim: 7600, Ie: 0.5, gears: [1.76, 1], rev: 1.76, final: 20, eff: 0.82, up: 7200, launch: 4200, shift: 0.16, split: 0.5, lock: [0.8, 0.8, 1], freq: [0.95, 0.95], zeta: [0.34, 0.55], arb: [4e3, 4e3], trav: [0.4, 0.4], rc: [0.35, 0.35], gain: 0, anti: [0.02, 0.05], tyre: "mud", grip: [1.12, 1.12], By: 9, rel: [0.3, 0.7], kt: 26e4, press: 1.6, brake: 26e3, bias: 0.5, steer: 0.5, cda: 3.2, cla: [0, 0], camber: [0, 0], toe: [0, 0], rs: 0.45, price: 0, snd: "v8r" },
  { ...base, id: "ray", pack: "ray", n: "\uAE30\uC544 \uB808\uC774", sub: "1.0 \uACBD\uCC28 \xB7 \uC2AC\uB77C\uC774\uB529 \uB3C4\uC5B4", cls: "\uACBD\uCC28", mass: 1040, front: 0.61, h: 0.62, dim: [1.6, 1.7, 3.6], um: 26, tq: [[1e3, 70], [2e3, 84], [3750, 95], [5e3, 90], [6200, 87], [6600, 78]], idle: 700, lim: 6600, Ie: 0.09, gears: [2.92, 1.55, 1, 0.713], rev: 2.4, final: 4.34, eff: 0.88, up: 6200, launch: 2600, shift: 0.3, drv: 0, split: 1, lock: [0, 0, 0], freq: [1.45, 1.55], zeta: [0.25, 0.45], arb: [9e3, 5e3], trav: [0.09, 0.1], rc: [0.05, 0.12], tyre: "eco", grip: [1.08, 1.06], By: 11, kt: 2e5, brake: 3900, bias: 0.68, steer: 0.66, cda: 0.78, cla: [-0.02, -0.02], price: 0, snd: "i3" },
  { ...base, id: "kei", pack: "kei", n: "\uACBD\uD2B8\uB7ED 660", sub: "660 cc \xB7 \uC9D0\uCE78 \uB2EC\uB9B0 \uC77C\uAFBC", cls: "\uACBD\uCC28", mass: 760, front: 0.54, h: 0.6, dim: [1.48, 1.78, 3.4], um: 24, tq: [[1e3, 42], [2500, 56], [4e3, 60], [5500, 57], [6500, 50], [7200, 42]], idle: 850, lim: 7300, Ie: 0.06, gears: [3.85, 2.23, 1.4, 1, 0.81], rev: 3.9, final: 4.9, eff: 0.87, up: 6800, launch: 2800, shift: 0.32, split: 0.5, lock: [0, 0.2, 0.6], freq: [1.6, 2], zeta: [0.24, 0.42], arb: [6e3, 0], trav: [0.09, 0.11], tyre: "eco", grip: [1.04, 1.03], By: 10.5, kt: 19e4, brake: 2900, bias: 0.62, steer: 0.72, cda: 0.84, cla: [-0.02, -0.02], price: 0, snd: "i3" },
  { ...base, id: "kiri", pack: "kiri", n: "\uD0A4\uB9AC 86", sub: "\uD6C4\uB95C \uD130\uBCF4 \xB7 \uB4DC\uB9AC\uD504\uD2B8 \uCFE0\uD398", cls: "\uC2A4\uD3EC\uCE20", mass: 1260, front: 0.53, h: 0.48, dim: [1.76, 1.3, 4.45], um: 36, tq: [[1e3, 170], [2500, 260], [3600, 380], [5500, 385], [6500, 350], [7300, 300], [7700, 250]], idle: 900, lim: 7600, Ie: 0.15, turbo: [0.5, 0.4], gears: [3.32, 1.9, 1.31, 1, 0.76], rev: 3.38, final: 4.08, up: 7300, launch: 4200, shift: 0.16, drv: 1, split: 0, lock: [0, 0.7, 0], freq: [2, 2.1], zeta: [0.34, 0.66], arb: [21e3, 11e3], trav: [0.07, 0.08], rc: [0.04, 0.08], tyre: "sport", grip: [1.05, 1.04], By: 14, rel: [0.07, 0.22], brake: 6e3, bias: 0.6, steer: 0.82, cda: 0.64, cla: [0.05, 0.07], camber: [-2.6 * D2, -1.2 * D2], price: 0, snd: "i4t" },
  { ...base, id: "coupe", pack: "coupe", n: "\uC138\uC774\uBC84 GT", sub: "\uD504\uB7F0\uD2B8 V8 \uADF8\uB79C\uB4DC \uD22C\uC5B4\uB7EC", cls: "\uC2A4\uD3EC\uCE20", mass: 1690, front: 0.51, h: 0.49, dim: [1.92, 1.35, 4.7], um: 42, tq: [[1e3, 380], [2e3, 560], [3e3, 680], [5e3, 685], [6e3, 640], [6800, 560], [7100, 500]], idle: 750, lim: 7100, Ie: 0.22, turbo: [0.4, 0.26], gears: [4.7, 3.13, 2.1, 1.67, 1.29, 1, 0.84, 0.67], rev: 3.3, final: 2.9, up: 6800, launch: 3600, shift: 0.09, drv: 1, split: 0, lock: [0, 0.5, 0], freq: [1.7, 1.8], zeta: [0.29, 0.6], arb: [25e3, 15e3], trav: [0.08, 0.09], rc: [0.04, 0.09], tyre: "sport", grip: [1.05, 1.1], By: 14, rel: [0.07, 0.24], brake: 8200, bias: 0.6, cda: 0.66, cla: [0.06, 0.08], price: 0, snd: "v8t" },
  { ...base, id: "goblin", pack: "goblin", n: "\uACE0\uBE14\uB9B0 V12", sub: "\uBBF8\uB4DC\uC2ED \uD558\uC774\uD37C\uCE74", cls: "\uD558\uC774\uD37C", mass: 1390, front: 0.42, h: 0.42, dim: [2.02, 1.14, 4.62], um: 36, tq: [[1e3, 330], [3e3, 480], [5e3, 560], [6500, 600], [8e3, 570], [8800, 520], [9200, 440]], idle: 950, lim: 9200, Ie: 0.13, gears: [3.13, 2.18, 1.65, 1.29, 1.03, 0.84, 0.68], rev: 2.6, final: 4.3, eff: 0.92, up: 8800, launch: 5200, shift: 0.05, split: 0.32, lock: [0.15, 0.55, 0.5], freq: [2.3, 2.45], zeta: [0.33, 0.68], arb: [32e3, 24e3], trav: [0.06, 0.07], rc: [0.02, 0.06], gain: 0.9, tyre: "semi", grip: [1.05, 1.12], By: 16, rel: [0.06, 0.19], brake: 7600, bias: 0.57, cda: 0.8, cla: [0.42, 0.62], camber: [-2 * D2, -1.8 * D2], price: 0, snd: "v10" },
  { ...base, id: "ranger", pack: "ranger", n: "\uB808\uC778\uC9C0\uB85C\uBC84 \uD074\uB798\uC2DD", sub: "1980\uB144\uB300 V8 \uC0AC\uB95C\uAD6C\uB3D9", cls: "\uC624\uD504\uB85C\uB4DC", mass: 2080, front: 0.5, h: 0.78, dim: [1.82, 1.8, 4.5], um: 70, tq: [[1e3, 260], [2e3, 300], [3100, 312], [4e3, 295], [4750, 270], [5400, 210]], idle: 700, lim: 5500, Ie: 0.34, gears: [2.48, 1.48, 1, 0.73], rev: 2.09, final: 4.6, eff: 0.84, up: 5e3, launch: 2300, shift: 0.34, split: 0.5, lock: [0.1, 0.4, 1], freq: [1.15, 1.3], zeta: [0.24, 0.4], arb: [6e3, 5e3], trav: [0.19, 0.2], rc: [0.3, 0.32], gain: 0, tyre: "all", grip: [1.08, 1.08], By: 10, kt: 24e4, press: 2, brake: 6800, bias: 0.6, steer: 0.62, cda: 1.2, cla: [-0.03, -0.03], camber: [0, 0], price: 0, snd: "v8" },
  { ...base, id: "formula", pack: "formula", n: "\uD3EC\uBBAC\uB7EC 2026", sub: "1,000\uB9C8\uB825 \uC624\uD508\uD720", cls: "\uD3EC\uBBAC\uB7EC", mass: 840, front: 0.455, h: 0.29, dim: [1.98, 0.95, 5.5], um: 17, I: 0.8, tq: [[3e3, 380], [6e3, 640], [8e3, 745], [10500, 680], [11500, 622], [12500, 540]], idle: 3400, lim: 12600, Ie: 0.055, turbo: [0.3, 0.1], gears: [3.85, 3, 2.45, 2.06, 1.77, 1.55, 1.37, 1.21], rev: 3.6, final: 3.9, eff: 0.95, up: 11900, launch: 9e3, shift: 0.025, drv: 1, split: 0, lock: [0, 0.7, 0], freq: [4.4, 3.9], zeta: [0.45, 0.8], arb: [9e4, 4e4], trav: [0.035, 0.05], rc: [0.02, 0.04], gain: 1, anti: [0.1, 0.2], tyre: "slick", grip: [1.04, 1.1], By: 18, rel: [0.06, 0.17], kt: 27e4, press: 1.6, brake: 11800, bias: 0.57, steer: 0.34, cda: 1.15, cla: [2.05, 2.75], ge: 0.5, drs: 1, camber: [-3 * D2, -1.6 * D2], toe: [-0.1 * D2, 0.15 * D2], price: 0, snd: "f1" },
  { ...base, id: "formula2", pack: "formula2", n: "\uD3EC\uBBAC\uB7EC LP-830", sub: "620\uB9C8\uB825 \uC624\uD508\uD720", cls: "\uD3EC\uBBAC\uB7EC", mass: 790, front: 0.45, h: 0.3, dim: [1.9, 1.1, 5.2], um: 17, I: 0.8, tq: [[3e3, 360], [5e3, 540], [6e3, 570], [8e3, 550], [8750, 505], [9e3, 440]], idle: 2600, lim: 8900, Ie: 0.07, turbo: [0.35, 0.16], gears: [3.1, 2.38, 1.92, 1.6, 1.36, 1.18], rev: 3, final: 3.6, eff: 0.94, up: 8600, launch: 6e3, shift: 0.035, drv: 1, split: 0, lock: [0, 0.7, 0], freq: [3.8, 3.5], zeta: [0.42, 0.75], arb: [7e4, 3e4], trav: [0.04, 0.055], rc: [0.02, 0.04], gain: 1, anti: [0.1, 0.18], tyre: "slick", grip: [0.96, 1.02], By: 17, rel: [0.06, 0.18], kt: 26e4, press: 1.6, brake: 9800, bias: 0.56, steer: 0.36, cda: 1.1, cla: [1.45, 1.95], ge: 0.3, drs: 1, camber: [-2.8 * D2, -1.5 * D2], price: 0, snd: "v6t" }
];
var CAR = Object.fromEntries(CARS.map((c) => [c.id, c]));
var WHEELS = { formula2: [[-0.8, 0.335, -1.55, 0.335, 0.3], [0.8, 0.335, -1.55, 0.335, 0.3], [-0.78, 0.34, 1.5, 0.34, 0.4], [0.78, 0.34, 1.5, 0.34, 0.4]], kiri: [[-0.74, 0.31, -1.2, 0.31, 0.22], [0.74, 0.31, -1.2, 0.31, 0.22], [-0.74, 0.31, 1.28, 0.31, 0.24], [0.74, 0.31, 1.28, 0.31, 0.24]] };

// src/game/hands.ts
var Hands = class {
  constructor() {
    /** position of the wheel */
    this.cs = 0;
    this.sm = 0;
  }
  reset() {
    this.cs = this.sm = 0;
  }
  step(dt, steer, analog, V, wy, _b, o) {
    const want = clamp(steer * o.sens, -1, 1);
    const fast = sstep(6, 22, V), counter = V > 4 && want * wy < 0 && Math.abs(wy) > 0.3;
    if (analog) {
      const w = Math.sign(want) * Math.pow(Math.abs(want), lerp(1.2, 1.08, fast));
      this.sm += (w - this.sm) * Math.min(1, dt / lerp(0.075, 0.045, fast));
      const d = this.sm - this.cs, f2 = counter ? 6 : lerp(2.8, 6, fast);
      this.cs += Math.sign(d) * Math.min(Math.abs(d), f2 * dt);
    } else {
      const back = Math.abs(want) < Math.abs(this.cs) || want * this.cs < 0, f2 = counter ? 6 : back ? lerp(2.7, 4.4, fast) : lerp(1.9, 1.75, fast) * (o.sim ? 1.1 : 1);
      this.cs += clamp(want - this.cs, -f2 * dt, f2 * dt);
      this.sm = this.cs;
    }
    return this.cs;
  }
};

// test/slow.ts
var import_node_fs = __toESM(require("node:fs"), 1);
var dir = process.env.DATA;
var H2 = 1 / 240;
var wheels = (p) => {
  if (WHEELS[p]) return WHEELS[p];
  const b = Buffer.from(JSON.parse(import_node_fs.default.readFileSync(`${dir}/v_${p}.json`, "utf8")), "base64"), n = b.readUInt32LE(0);
  return JSON.parse(b.subarray(12, 12 + n).toString("utf8")).x.wheels;
};
var W = { wet: 0, temp: 20, rho: 1, wind: [0, 0, 0], ground(_x, _z, _y, o) {
  o.y = 0;
  o.nx = 0;
  o.ny = 1;
  o.nz = 0;
  o.s = S.asphalt;
  o.w = 0;
} };
var D3 = 180 / Math.PI;
var f = (x, n = 1, w = 6) => x.toFixed(n).padStart(w);
var Sim = class {
  constructor(id, analog = false) {
    this.analog = analog;
    this.h = new Hands();
    this.st = 0;
    this.tgt = 0;
    this.yaw = [];
    this.ang = 0;
    this.I = 0;
    const s = CAR[id];
    this.c = new Car(s, wheels(s.pack));
    this.c.place(0, 0, 0, 0);
    for (let i = 0; i < 480; i++) this.c.step(H2, W);
  }
  get yr() {
    const b = this.c.b, R = b.R;
    return -(R[1] * b.wx + R[4] * b.wy + R[7] * b.wz);
  }
  run(sec, v, want, on) {
    const c = this.c;
    for (let t = 0; t < sec; t += H2) {
      const e = v - c.b.fwd;
      if (v >= 0 || c.gear >= 0) {
        this.I = Math.max(-0.2, Math.min(0.6, this.I + e * H2 * 0.15));
        const u = e * 0.35 + this.I;
        c.thr = Math.max(0, Math.min(1, u));
        c.brk = Math.max(0, Math.min(0.6, -u * 0.7));
      }
      if (v < 0) {
        c.brk = c.gear >= 0 ? 0.4 : Math.max(0, Math.min(0.5, (-v + c.b.fwd) * 0.3));
        c.thr = 0;
      }
      this.h.step(H2, want, this.analog, c.b.fwd, this.yr, c.b, { sens: 1, sim: false });
      c.st = this.h.cs;
      c.step(H2, W);
      on?.(t);
    }
  }
};
var ids = process.argv.slice(2).length ? process.argv.slice(2) : ["ghost", "turbo", "rover", "ray", "kei", "formula2"];
for (const id of ids) {
  console.log("== " + id + " (" + CARS.find((c) => c.id === id).n + ")  L", new Sim(id).c.L.toFixed(2));
  const rows = [];
  for (const kmh of [8, 15, 22, 30, 40, 55]) {
    let line = f(kmh, 0, 4) + " km/h";
    for (const st of [0.2, 0.5, 1]) {
      const s = new Sim(id, true);
      s.run(4, kmh / 3.6, 0);
      s.run(5, kmh / 3.6, st);
      let n = 0, y = 0, y2 = 0, d = 0, lat = 0, rl = 0, rl2 = 0;
      s.run(2, kmh / 3.6, st, () => {
        n++;
        y += s.yr;
        y2 += s.yr ** 2;
        d += s.c.delta;
        lat += s.c.ay;
        rl += s.c.b.roll;
        rl2 += s.c.b.roll ** 2;
      });
      y /= n;
      const r = s.c.b.fwd / Math.max(1e-4, Math.abs(y));
      line += `  | st ${st}: wheel ${f(d / n * D3)}\xB0 R ${f(r, 1, 6)} m lat ${f(lat / n, 2, 5)}g jit ${f(Math.sqrt(Math.max(0, y2 / n - y * y)) * D3, 2, 5)}\xB0/s ${f(Math.sqrt(Math.max(0, rl2 / n - (rl / n) ** 2)) * D3, 2, 4)}\xB0`;
    }
    rows.push(line);
  }
  console.log(rows.join("\n"));
  let t2 = "";
  for (const kmh of [10, 20, 30, 45]) {
    const s = new Sim(id);
    s.run(4, kmh / 3.6, 0);
    const h0 = s.c.b.yaw;
    let mx = 0;
    s.run(0.25, kmh / 3.6, 1, () => {
      mx = Math.max(mx, Math.abs(s.yr));
    });
    let t9 = 0, pk = 0, un = 0;
    s.run(3, kmh / 3.6, 0, (t) => {
      pk = Math.max(pk, Math.abs(s.yr));
      if (Math.abs(s.yr) > pk * 0.1 && pk > 0.01) t9 = t;
      if (s.yr * mx < 0) un = Math.max(un, Math.abs(s.yr));
    });
    let dh = (s.c.b.yaw - h0) * D3;
    dh = (dh + 540) % 360 - 180;
    t2 += `  ${kmh} km/h: ${f(dh, 1, 5)}\xB0 (peak ${f(pk * D3, 0, 3)}\xB0/s, ${f(t9, 2, 4)} s to settle, swing back ${f(un * D3, 1, 4)})`;
  }
  console.log("  tap .25 s" + t2);
  let t3 = "";
  for (const kmh of [10, 20, 30, 45]) {
    const s = new Sim(id);
    s.run(4, kmh / 3.6, 0);
    const q = [];
    s.run(3, kmh / 3.6, 1, () => q.push(Math.abs(s.yr)));
    const end = q.slice(-120).reduce((a, b) => a + b, 0) / 120, i = q.findIndex((v) => v > end * 0.63), over = Math.max(...q) / end;
    const z = [];
    s.run(2.5, kmh / 3.6, 0, () => z.push(Math.abs(s.yr)));
    let j = z.length - 1;
    while (j > 0 && z[j] < end * 0.1) j--;
    t3 += `  ${kmh}: in ${f(i * H2, 2, 4)} s, out ${f(j * H2, 2, 4)} s, over ${f((over - 1) * 100, 0, 3)}%`;
  }
  console.log("  hold     " + t3);
  {
    const sl = (s) => {
      const b = s.c.b, R = b.R;
      return b.speed > 3 ? Math.abs(Math.atan2(b.vx * R[0] + b.vy * R[3] + b.vz * R[6], Math.abs(b.fwd))) * D3 : 0;
    }, o = [];
    for (const kmh of [80, 130]) {
      const s = new Sim(id);
      s.run(14, kmh / 3.6, 0);
      let g = 0, m = 0, r = 0;
      s.run(1.6, kmh / 3.6, 1, () => {
        g = Math.max(g, Math.abs(s.c.ay));
        m = Math.max(m, sl(s));
      });
      const v = s.c.b.speed * 3.6;
      let e = 0;
      s.run(3, kmh / 3.6, 0, (t) => {
        r = Math.max(r, sl(s));
        if (Math.abs(s.yr) > 0.05) e = t;
      });
      o.push(`full lock at ${kmh}: ${f(g, 2, 4)}g slip ${f(m, 0, 2)}\xB0 left ${f(v, 0, 3)} km/h, after ${f(r, 0, 2)}\xB0 calm ${f(e, 2, 4)} s`);
    }
    {
      const s = new Sim(id);
      s.run(12, 80 / 3.6, 0);
      let m = 0, x0 = 1e9, x1 = -1e9;
      for (let k = 0; k < 8; k++) s.run(0.75, 80 / 3.6, k & 1 ? -1 : 1, () => {
        m = Math.max(m, sl(s));
        if (k > 2) {
          x0 = Math.min(x0, s.c.b.px);
          x1 = Math.max(x1, s.c.b.px);
        }
      });
      let e = 0;
      s.run(3, 80 / 3.6, 0, (t) => {
        if (Math.abs(s.yr) > 0.05) e = t;
      });
      o.push(`slalom 80: slip ${f(m, 0, 2)}\xB0 left ${f(s.c.b.speed * 3.6, 0, 3)} km/h calm ${f(e, 2, 4)} s`);
    }
    {
      const s = new Sim(id);
      s.run(6, 30 / 3.6, 0);
      s.run(1, 30 / 3.6, 0.8);
      let m = 0;
      for (let t = 0; t < 3; t += H2) {
        s.h.step(H2, 0.8, false, s.c.b.fwd, s.yr, s.c.b, { sens: 1, sim: false });
        s.c.st = s.h.cs;
        s.c.thr = 1;
        s.c.brk = 0;
        s.c.step(H2, W);
        m = Math.max(m, sl(s));
      }
      o.push(`power out of a corner: slip ${f(m, 0, 2)}\xB0 ${f(s.c.b.speed * 3.6, 0, 3)} km/h`);
    }
    console.log("  " + o.join("\n  "));
  }
  {
    const s = new Sim(id);
    let a0 = 0, jp = 0;
    s.run(4, 30 / 3.6, 0);
    const c = s.c;
    let stop = 0, dive = 0;
    for (let t = 0; t < 5; t += H2) {
      c.thr = 0;
      c.brk = 0.5;
      c.st = 0;
      c.step(H2, W);
      dive = Math.max(dive, Math.abs(c.b.pitch));
      if (c.b.speed > 0.05) stop = t;
      if (t > 0) jp = Math.max(jp, Math.abs(c.axg - a0));
      a0 = c.axg;
    }
    let drift = 0;
    const x0 = c.b.px, z0 = c.b.pz;
    for (let t = 0; t < 4; t += H2) {
      c.brk = 0;
      c.hold = 0.6;
      c.step(H2, W);
    }
    drift = Math.hypot(c.b.px - x0, c.b.pz - z0);
    const r = new Sim(id);
    r.run(1, 0, 0);
    r.run(5, -2.2, 1);
    const rr = r.c.b.fwd / (r.yr || 1e-4);
    console.log(`  stop from 30 at half pedal ${f(stop, 2, 4)} s, dive ${f(dive * D3, 1, 4)}\xB0, creeps ${f(drift * 1e3, 0, 3)} mm; reversing full lock: ${f(r.c.b.fwd * 3.6, 1, 5)} km/h, R ${f(rr, 1, 5)} m, wheel ${f(r.c.delta * D3, 0, 3)}\xB0`);
  }
}
