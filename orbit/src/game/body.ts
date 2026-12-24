/** Rigid body. World: x east, y up, z south, metres and doubles. Body axes: +x right, +y up, -z forward. */
export class Body {
  px = 0; py = 0; pz = 0; qx = 0; qy = 0; qz = 0; qw = 1; vx = 0; vy = 0; vz = 0; wx = 0; wy = 0; wz = 0; m = 1000; ix = 1000; iy = 1000; iz = 1000; R = new Float64Array([1, 0, 0, 0, 1, 0, 0, 0, 1]); fx = 0; fy = 0; fz = 0; tx = 0; ty = 0; tz = 0; ax = 0; ay = 0; az = 0;
  /** rotation matrix from the quaternion, rows; columns are the body axes in the world */
  frame() { const { qx: x, qy: y, qz: z, qw: w, R } = this; R[0] = 1 - 2 * (y * y + z * z); R[1] = 2 * (x * y - z * w); R[2] = 2 * (x * z + y * w); R[3] = 2 * (x * y + z * w); R[4] = 1 - 2 * (x * x + z * z); R[5] = 2 * (y * z - x * w); R[6] = 2 * (x * z - y * w); R[7] = 2 * (y * z + x * w); R[8] = 1 - 2 * (x * x + y * y); }
  clear() { this.fx = this.fy = this.fz = this.tx = this.ty = this.tz = 0; }
  /** force (world) at an offset from the centre of mass (world axes) */
  push(fx: number, fy: number, fz: number, rx: number, ry: number, rz: number) { this.fx += fx; this.fy += fy; this.fz += fz; this.tx += ry * fz - rz * fy; this.ty += rz * fx - rx * fz; this.tz += rx * fy - ry * fx; }
  torqueB(x: number, y: number, z: number) { const R = this.R; this.tx += R[0] * x + R[1] * y + R[2] * z; this.ty += R[3] * x + R[4] * y + R[5] * z; this.tz += R[6] * x + R[7] * y + R[8] * z; }
  /** force and position in body axes */
  pushB(fx: number, fy: number, fz: number, x: number, y: number, z: number) { const R = this.R; this.push(R[0] * fx + R[1] * fy + R[2] * fz, R[3] * fx + R[4] * fy + R[5] * fz, R[6] * fx + R[7] * fy + R[8] * fz, R[0] * x + R[1] * y + R[2] * z, R[3] * x + R[4] * y + R[5] * z, R[6] * x + R[7] * y + R[8] * z); }
  step(h: number) {
    const { R, m } = this; this.ax = this.fx / m; this.ay = this.fy / m; this.az = this.fz / m; this.vx += this.ax * h; this.vy += this.ay * h; this.vz += this.az * h;
    const tx = R[0] * this.tx + R[3] * this.ty + R[6] * this.tz, ty = R[1] * this.tx + R[4] * this.ty + R[7] * this.tz, tz = R[2] * this.tx + R[5] * this.ty + R[8] * this.tz; let a = R[0] * this.wx + R[3] * this.wy + R[6] * this.wz, b = R[1] * this.wx + R[4] * this.wy + R[7] * this.wz, c = R[2] * this.wx + R[5] * this.wy + R[8] * this.wz;
    const { ix, iy, iz } = this, da = (tx - (iz - iy) * b * c) / ix, db = (ty - (ix - iz) * c * a) / iy, dc = (tz - (iy - ix) * a * b) / iz; a += da * h; b += db * h; c += dc * h; const s = Math.hypot(a, b, c); if (s > 60) { const k = 60 / s; a *= k; b *= k; c *= k; }
    this.wx = R[0] * a + R[1] * b + R[2] * c; this.wy = R[3] * a + R[4] * b + R[5] * c; this.wz = R[6] * a + R[7] * b + R[8] * c; this.move(h);
  }
  move(h: number) {
    this.px += this.vx * h; this.py += this.vy * h; this.pz += this.vz * h; const { qx, qy, qz, qw } = this, x = this.wx * h * .5, y = this.wy * h * .5, z = this.wz * h * .5; let a = qx + x * qw + y * qz - z * qy, b = qy + y * qw + z * qx - x * qz, c = qz + z * qw + x * qy - y * qx, d = qw - x * qx - y * qy - z * qz; const l = 1 / Math.sqrt(a * a + b * b + c * c + d * d); this.qx = a * l; this.qy = b * l; this.qz = c * l; this.qw = d * l; this.frame();
  }
  /** inverse inertia applied to a world vector */
  iInv(x: number, y: number, z: number, o: number[]) { const R = this.R, a = (R[0] * x + R[3] * y + R[6] * z) / this.ix, b = (R[1] * x + R[4] * y + R[7] * z) / this.iy, c = (R[2] * x + R[5] * y + R[8] * z) / this.iz; o[0] = R[0] * a + R[1] * b + R[2] * c; o[1] = R[3] * a + R[4] * b + R[5] * c; o[2] = R[6] * a + R[7] * b + R[8] * c; return o; }
  private t = [0, 0, 0];
  /** 1/effective mass along n at offset r */
  k(nx: number, ny: number, nz: number, rx: number, ry: number, rz: number) { const a = ry * nz - rz * ny, b = rz * nx - rx * nz, c = rx * ny - ry * nx, t = this.iInv(a, b, c, this.t); return 1 / this.m + (t[1] * rz - t[2] * ry) * nx + (t[2] * rx - t[0] * rz) * ny + (t[0] * ry - t[1] * rx) * nz; }
  hit(jx: number, jy: number, jz: number, rx: number, ry: number, rz: number) { this.vx += jx / this.m; this.vy += jy / this.m; this.vz += jz / this.m; const t = this.iInv(ry * jz - rz * jy, rz * jx - rx * jz, rx * jy - ry * jx, this.t); this.wx += t[0]; this.wy += t[1]; this.wz += t[2]; }
  /** heading, 0 = north (-z), clockwise, radians */
  get yaw() { return Math.atan2(-this.R[2], this.R[8]); }
  get pitch() { return Math.asin(Math.max(-1, Math.min(1, -this.R[5]))); }
  get roll() { return Math.atan2(-this.R[3], this.R[4]); }
  get speed() { return Math.hypot(this.vx, this.vy, this.vz); }
  /** metres per second along the nose */
  get fwd() { return -(this.R[2] * this.vx + this.R[5] * this.vy + this.R[8] * this.vz); }
  setYPR(yaw: number, pitch = 0, roll = 0) { const cy = Math.cos(-yaw / 2), sy = Math.sin(-yaw / 2), cp = Math.cos(pitch / 2), sp = Math.sin(pitch / 2), cr = Math.cos(-roll / 2), sr = Math.sin(-roll / 2); /* Ry * Rx * Rz */ const ax = cy * sp, ay = sy * cp, az = -sy * sp, aw = cy * cp; this.qx = ax * cr + ay * sr; this.qy = ay * cr - ax * sr; this.qz = az * cr + aw * sr; this.qw = aw * cr - az * sr; this.frame(); }
}
/** what is under a point */
export interface Ground { y: number; nx: number; ny: number; nz: number; s: number; w: number }
export interface World { /** highest surface under a point at height y; lite skips the normal */ ground(x: number, z: number, y: number, o: Ground, lite?: boolean): Ground; /** air density ratio, wind (m/s) */ rho: number; wind: [number, number, number]; wet: number; temp: number }
/** surfaces: grip, rolling resistance, bump height and length (m), looseness (deep slip needed), softness (wheels sink), kind of dust */
export interface SurfDef { n: string; mu: number; crr: number; amp: number; len: number; loose: number; soft: number; wet: number; dust: number }
export const S = { asphalt: 0, concrete: 1, paint: 2, kerb: 3, gravel: 4, dirt: 5, grass: 6, sand: 7, snow: 8, ice: 9, mud: 10, metal: 11, rock: 12, water: 13, slab: 14, tile: 15 } as const;
export const SURF: SurfDef[] = [
  { n: '아스팔트', mu: 1, crr: .0115, amp: .0022, len: .9, loose: 0, soft: 0, wet: .72, dust: 0 }, { n: '콘크리트', mu: .97, crr: .012, amp: .0028, len: 1.4, loose: 0, soft: 0, wet: .72, dust: 0 }, { n: '노면 표시', mu: .9, crr: .0115, amp: .0018, len: .9, loose: 0, soft: 0, wet: .5, dust: 0 }, { n: '연석', mu: .93, crr: .014, amp: .009, len: .5, loose: 0, soft: 0, wet: .62, dust: 0 },
  { n: '자갈', mu: .64, crr: .042, amp: .009, len: .42, loose: .75, soft: .25, wet: .9, dust: 2 }, { n: '흙길', mu: .72, crr: .034, amp: .014, len: 1.1, loose: .5, soft: .2, wet: .62, dust: 1 }, { n: '잔디', mu: .56, crr: .062, amp: .017, len: 1.3, loose: .45, soft: .4, wet: .6, dust: 3 }, { n: '모래', mu: .5, crr: .17, amp: .02, len: 1.8, loose: 1, soft: 1, wet: 1.12, dust: 1 },
  { n: '눈', mu: .31, crr: .05, amp: .01, len: 1.2, loose: .8, soft: .5, wet: .85, dust: 4 }, { n: '얼음', mu: .13, crr: .012, amp: .001, len: 2, loose: .1, soft: 0, wet: .6, dust: 0 }, { n: '진흙', mu: .42, crr: .13, amp: .022, len: 1.1, loose: .9, soft: .9, wet: .8, dust: 5 }, { n: '갑판', mu: .92, crr: .012, amp: .0012, len: 1.2, loose: 0, soft: 0, wet: .7, dust: 0 },
  { n: '바위', mu: .82, crr: .026, amp: .03, len: .8, loose: .1, soft: 0, wet: .75, dust: 1 }, { n: '물', mu: .52, crr: .075, amp: .02, len: .9, loose: .8, soft: .35, wet: 1, dust: 6 }, { n: '보도블록', mu: .93, crr: .014, amp: .004, len: .3, loose: 0, soft: 0, wet: .66, dust: 0 }, { n: '저마찰 타일', mu: .42, crr: .012, amp: .0006, len: 1, loose: 0, soft: 0, wet: .6, dust: 0 }];
const H = (n: number) => { n = Math.imul(n ^ (n >>> 15), 0x2c1b3c6d); n = Math.imul(n ^ (n >>> 12), 0x297a2d39); return ((n ^ (n >>> 15)) >>> 0) / 4294967296; };
export const vn = (x: number, z: number) => { const i = Math.floor(x), j = Math.floor(z), f = x - i, g = z - j, u = f * f * (3 - 2 * f), v = g * g * (3 - 2 * g), a = Math.imul(i, 374761393) + Math.imul(j, 668265263), b = a + 374761393, c = a + 668265263, d = b + 668265263; return (H(a) * (1 - u) + H(b) * u) * (1 - v) + (H(c) * (1 - u) + H(d) * u) * v - .5; };
/** small-scale road profile in metres: long waves plus a finer one, as measured roads have */
export const profile = (s: SurfDef, x: number, z: number) => s.amp ? s.amp * (2.6 * vn(x / (s.len * 3.7), z / (s.len * 3.7)) + 1.1 * vn(x / s.len + 91, z / s.len) + .5 * vn(x / (s.len * .37), z / (s.len * .37) + 57)) : 0;
export const clamp = (x: number, a: number, b: number) => x < a ? a : x > b ? b : x;
export const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
export const sstep = (a: number, b: number, x: number) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
export const G0 = 9.80665;
/** contact of a hull point with the ground: impulse with restitution and friction, plus a gentle push out. Returns the closing speed. */
export function hullPoint(b: Body, w: World, x: number, y: number, z: number, g: Ground, mu = .45, e = .08): number {
  const R = b.R, rx = R[0] * x + R[1] * y + R[2] * z, ry = R[3] * x + R[4] * y + R[5] * z, rz = R[6] * x + R[7] * y + R[8] * z, X = b.px + rx, Y = b.py + ry, Z = b.pz + rz; w.ground(X, Z, Y - .45, g); const pen = (g.y - Y) * g.ny; if (pen <= 0) return 0;
  const vx = b.vx + b.wy * rz - b.wz * ry, vy = b.vy + b.wz * rx - b.wx * rz, vz = b.vz + b.wx * ry - b.wy * rx, vn_ = vx * g.nx + vy * g.ny + vz * g.nz; const kn = b.k(g.nx, g.ny, g.nz, rx, ry, rz), push = Math.min(pen * 6, 1.3), j = Math.max(0, (-vn_ * (1 + (vn_ < -1.5 ? e : 0)) + push * (vn_ > push ? 0 : 1)) / kn); if (j <= 0) return 0; b.hit(j * g.nx, j * g.ny, j * g.nz, rx, ry, rz);
  const tx = vx - vn_ * g.nx, ty = vy - vn_ * g.ny, tz = vz - vn_ * g.nz, vt = Math.hypot(tx, ty, tz); if (vt > 1e-3) { const kt = b.k(tx / vt, ty / vt, tz / vt, rx, ry, rz), jt = Math.min(vt / kt, j * mu); b.hit(-jt * tx / vt, -jt * ty / vt, -jt * tz / vt, rx, ry, rz); } return Math.max(0, -vn_);
}
