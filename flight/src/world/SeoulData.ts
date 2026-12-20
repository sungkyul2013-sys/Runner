// Decodes the packed OpenStreetMap extract of Seoul (see flight/scripts/extract_seoul.py). © OpenStreetMap contributors, ODbL 1.0.
// Coordinates are world metres (origin = main airport, +X east, +Z south).
import { unzlibSync } from 'three/examples/jsm/libs/fflate.module.js';
import { SEOUL_META, BLD_B64, ROAD_B64, WATER_B64, URBAN_B64 } from '../assets/seoulData';
import { hash01 } from '../core/math';

export interface OsmBuilding { ring: [number, number][]; h: number; minH: number; kind: number; tagged: boolean; area: number }
export interface OsmRoad { w: number; oneway: boolean; pts: [number, number][]; bridge: boolean }
export interface SeoulData { buildings: OsmBuilding[]; roads: OsmRoad[] }

const M = SEOUL_META;
const bytes = (b64: string) => unzlibSync(Uint8Array.from(atob(b64), (c) => c.charCodeAt(0)));

/** Split a blob written as [u32 lengths...][parts...]. */
function parts(b64: string, n: number) {
  const d = bytes(b64);
  const dv = new DataView(d.buffer, d.byteOffset, d.byteLength);
  const out: Uint8Array[] = [];
  let o = n * 4;
  for (let i = 0; i < n; i++) { const L = dv.getUint32(i * 4, true); out.push(d.subarray(o, o + L)); o += L; }
  return out;
}
class Reader {
  o = 0;
  constructor(public b: Uint8Array) {}
  u() { let v = 0, s = 0, c; do { c = this.b[this.o++]; v += (c & 0x7f) * 2 ** s; s += 7; } while (c & 0x80); return v; }
  z() { const v = this.u(); return v % 2 ? -(v + 1) / 2 : v / 2; }
}

export function polyArea(r: [number, number][]) {
  let a = 0;
  for (let i = 0; i < r.length; i++) { const [x0, z0] = r[i], [x1, z1] = r[(i + 1) % r.length]; a += x0 * z1 - x1 * z0; }
  return a / 2;
}

let cache: SeoulData | null = null;
export function seoul(): SeoulData {
  if (cache) return cache;
  const [kinds, hts, mins, cnts, crd] = parts(BLD_B64, 5);
  const hv = new DataView(hts.buffer, hts.byteOffset, hts.byteLength), mv = new DataView(mins.buffer, mins.byteOffset, mins.byteLength);
  const C = new Reader(cnts), P = new Reader(crd);
  let px = 0, pz = 0, mi = 0;
  const buildings: OsmBuilding[] = [];
  for (let i = 0; i < kinds.length; i++) {
    const f = kinds[i], kind = f & 15, tagged = (f & 16) !== 0;
    let h = hv.getUint16(i * 2, true) / 4;
    const minH = f & 32 ? mv.getUint16(mi++ * 2, true) / 4 : 0;
    const n = C.u();
    const ring: [number, number][] = [];
    for (let k = 0; k < n; k++) { px += P.z(); pz += P.z(); ring.push([px, pz]); }
    const area = Math.abs(polyArea(ring));
    if (!tagged) {
      const r = hash01(Math.round(ring[0][0] * 3), Math.round(ring[0][1] * 3));
      if (kind === 1) h = area > 350 ? 38 + r * 48 : 12 + r * 18; // apartment towers vs villas
      else if (kind === 2) h = 7 + r * 4;
      else if (kind === 3) h = 14 + Math.min(1, area / 2500) * 50 + r * 20;
      else if (kind === 4) h = 9 + r * 8;
      else if (kind === 5) h = 14 + r * 8;
      else if (kind === 7) h = 28 + r * 10;
      else h = area < 400 ? 9 + r * 10 : area < 1500 ? 12 + r * 22 : 16 + r * 30;
    }
    buildings.push({ ring, h, minH, kind, tagged, area });
  }
  const [cls, rc, rcrd] = parts(ROAD_B64, 3);
  const RC = new Reader(rc), RP = new Reader(rcrd);
  px = pz = 0;
  const roads: OsmRoad[] = [];
  for (let i = 0; i < cls.length; i++) {
    const n = RC.u();
    const pts: [number, number][] = [];
    let len = 0;
    for (let k = 0; k < n; k++) {
      px += RP.z(); pz += RP.z();
      const q = pts[pts.length - 1];
      if (q && q[0] === px && q[1] === pz) continue; // drop repeated nodes (1 m quantisation)
      if (q) len += Math.hypot(px - q[0], pz - q[1]);
      pts.push([px, pz]);
    }
    if (pts.length < 2 || len < 2) continue; // degenerate way
    roads.push({ w: cls[i] & 63, oneway: (cls[i] & 64) !== 0, pts, bridge: (cls[i] & 128) !== 0 });
  }
  cache = { buildings, roads };
  return cache;
}

function unpred(d: Uint8Array, nx: number, nz: number) {
  const a = new Uint8Array(nx * nz);
  for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) {
    const k = j * nx + i;
    const p = j > 0 && i > 0 ? a[k - 1] + a[k - nx] - a[k - nx - 1] : i > 0 ? a[k - 1] : j > 0 ? a[k - nx] : 0;
    a[k] = (d[k] + p) & 255;
  }
  return a;
}
const R = M.raster;
const WN = M.water.nx, WZ = M.water.nz, WS = M.water.step, WU = M.water.unit;
const water = new Int8Array(unpred(bytes(WATER_B64), WN, WZ).buffer);
const UN = M.urban.nx, UZ = M.urban.nz, US = M.urban.step;
const urban = unpred(bytes(URBAN_B64), UN, UZ);

// The Han beyond the extract: downstream to the estuary (Natural Earth coast) and upstream to the Paldang reservoir.
const HAN: [number, number, number][][] = [
  [[-1700, -7000, 330], [-3300, -8500, 340], [-5000, -10300, 360]],
  [[34400, -2600, 330], [37600, -1900, 300], [40400, 200, 280], [42200, 2600, 300], [43300, 3900, 520]],
];
function hanDist(x: number, z: number) {
  let best = 999;
  for (const line of HAN) for (let i = 1; i < line.length; i++) {
    const [ax, az, ar] = line[i - 1], [bx, bz, br] = line[i];
    const dx = bx - ax, dz = bz - az;
    const t = clamp01(((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz));
    const d = Math.hypot(x - ax - dx * t, z - az - dz * t) - (ar + (br - ar) * t);
    if (d < best) best = d;
  }
  return best;
}
const clamp01 = (v: number) => (v < 0 ? 0 : v > 1 ? 1 : v);

/** Signed distance (m) to OSM rivers/lakes around Seoul: negative inside water, saturates at ±160 m; 999 far from any. */
export function waterDist(x: number, z: number): number {
  const fx = (x - R.x0) / WS, fz = (z - R.z0) / WS;
  if (x < -7000 || x > 46000 || z < -17000 || z > 16000) return 999;
  if (fx < 0 || fz < 0 || fx >= WN - 1 || fz >= WZ - 1) return Math.min(160, hanDist(x, z));
  const i = fx | 0, j = fz | 0, u = fx - i, v = fz - j, k = j * WN + i;
  const a = water[k], b = water[k + 1], c = water[k + WN], d = water[k + WN + 1];
  const w = (a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v) * WU;
  return fx < 40 || fx > WN - 40 ? Math.min(w, hanDist(x, z)) : w;
}

/** Urban fabric 0..1 (bilinear, 64 m cells): footprints, street density and land use, minus parks and forest. */
export function urbanCover(x: number, z: number): number {
  const fx = (x - R.x0) / US - 0.5, fz = (z - R.z0) / US - 0.5;
  if (fx < 0 || fz < 0 || fx >= UN - 1 || fz >= UZ - 1) return 0;
  const i = fx | 0, j = fz | 0, u = fx - i, v = fz - j, k = j * UN + i;
  const a = urban[k], b = urban[k + 1], c = urban[k + UN], d = urban[k + UN + 1];
  return (a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v) / 255;
}

export const SEOUL_RASTER = R;
