// The Korean peninsula: coastline distance field + elevation grids decoded from koreaData (see flight/scripts/build_korea.py).
// World origin is the main airport (Gimpo, Seoul); +X east, +Z south, metres. Sinusoidal projection around the origin.
import { unzlibSync } from 'three/examples/jsm/libs/fflate.module.js';
import { KOREA, SDF_B64, DEM_B64, SEOUL_B64 } from '../assets/koreaData';

function unpack(b64: string, nx: number, nz: number): Uint8Array {
  const raw = Uint8Array.from(atob(b64), (c) => c.charCodeAt(0));
  const d = unzlibSync(raw);
  const a = new Uint8Array(nx * nz);
  for (let j = 0; j < nz; j++) {
    for (let i = 0; i < nx; i++) {
      const k = j * nx + i;
      const p = j > 0 && i > 0 ? a[k - 1] + a[k - nx] - a[k - nx - 1] : i > 0 ? a[k - 1] : j > 0 ? a[k - nx] : 0;
      a[k] = (d[k] + p) & 255;
    }
  }
  return a;
}

const H = KOREA.half;
const SN = KOREA.sdf.n, SSTEP = KOREA.sdf.step, SUNIT = KOREA.sdf.unit;
const sdfQ = new Int8Array(unpack(SDF_B64, SN, SN).buffer);

const DN = KOREA.dem.n, DSTEP = KOREA.dem.step;
const dem = (() => {
  const q = unpack(DEM_B64, DN, DN);
  const f = new Float32Array(DN * DN);
  for (let i = 0; i < f.length; i++) { const v = q[i] / 255; f[i] = v * v * KOREA.dem.max; }
  return f;
})();

const P = KOREA.seoul;
const patch = (() => {
  const q = unpack(SEOUL_B64, P.nx, P.nz);
  const f = new Float32Array(P.nx * P.nz);
  for (let i = 0; i < f.length; i++) { const v = q[i] / 255; f[i] = v * v * P.max; }
  return f;
})();

/** Signed distance to the coastline in metres (+ on land), saturating at about ±2 km. */
export function coastDist(x: number, z: number): number {
  const fx = (x + H) / SSTEP, fz = (z + H) / SSTEP;
  if (fx < 0 || fz < 0 || fx >= SN - 1 || fz >= SN - 1) return -2000;
  const i = fx | 0, j = fz | 0, u = fx - i, v = fz - j;
  const k = j * SN + i;
  const a = sdfQ[k], b = sdfQ[k + 1], c = sdfQ[k + SN], d = sdfQ[k + SN + 1];
  return (a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v) * SUNIT;
}

// Catmull-Rom weights
function cr(t: number, w: Float64Array) {
  const t2 = t * t, t3 = t2 * t;
  w[0] = -0.5 * t3 + t2 - 0.5 * t;
  w[1] = 1.5 * t3 - 2.5 * t2 + 1;
  w[2] = -1.5 * t3 + 2 * t2 + 0.5 * t;
  w[3] = 0.5 * t3 - 0.5 * t2;
}
const wx = new Float64Array(4), wz = new Float64Array(4);
function bicubic(g: Float32Array, nx: number, nz: number, fx: number, fz: number) {
  const i = Math.floor(fx), j = Math.floor(fz);
  cr(fx - i, wx); cr(fz - j, wz);
  let s = 0;
  for (let b = 0; b < 4; b++) {
    const jj = Math.min(nz - 1, Math.max(0, j - 1 + b)) * nx;
    let r = 0;
    for (let a = 0; a < 4; a++) r += g[jj + Math.min(nx - 1, Math.max(0, i - 1 + a))] * wx[a];
    s += r * wz[b];
  }
  return s;
}

/** Smooth real elevation (metres) from the coarse grid, refined by the high-resolution Seoul patch where available. */
export function demHeight(x: number, z: number): number {
  const fx = (x + H) / DSTEP, fz = (z + H) / DSTEP;
  let h = bicubic(dem, DN, DN, fx, fz);
  const px = (x - P.x0) / P.step, pz = (z - P.z0) / P.step;
  if (px > 0 && pz > 0 && px < P.nx - 1 && pz < P.nz - 1) {
    const edge = Math.min(px, pz, P.nx - 1 - px, P.nz - 1 - pz);
    const k = Math.min(1, edge / 24);
    if (k > 0) h += (bicubic(patch, P.nx, P.nz, px, pz) - h) * k;
  }
  return h > 0 ? h : 0;
}

/** 0..1 weight of the high-resolution Seoul elevation patch at (x,z). */
export function patchWeight(x: number, z: number) {
  const px = (x - P.x0) / P.step, pz = (z - P.z0) / P.step;
  if (px <= 0 || pz <= 0 || px >= P.nx - 1 || pz >= P.nz - 1) return 0;
  return Math.min(1, Math.min(px, pz, P.nx - 1 - px, P.nz - 1 - pz) / 24);
}

/** True when (x,z) lies inside the high-resolution Seoul elevation patch. */
export function inSeoulPatch(x: number, z: number) {
  return x > P.x0 && z > P.z0 && x < P.x0 + (P.nx - 1) * P.step && z < P.z0 + (P.nz - 1) * P.step;
}

/** Geographic → world metres (same projection as the data builder). */
export function geo(lon: number, lat: number): [number, number] {
  const r = (lat * Math.PI) / 180;
  const kx = 111412.84 * Math.cos(r) - 93.5 * Math.cos(3 * r);
  return [(lon - KOREA.lon0) * kx, -(lat - KOREA.lat0) * KOREA.kz];
}
