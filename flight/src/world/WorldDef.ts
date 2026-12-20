// World layout + height field: the Korean peninsula at 1:1 (real coastline + elevation, procedural detail).
// North = -Z, East = +X, Up = +Y (metres). Origin = the main airport (Gimpo, west of Seoul).
import { clamp, fbm, ridged, smoothstep, lerp, vnoise } from '../core/math';
import { coastDist, demHeight, geo, patchWeight } from './Korea';
import { waterDist, urbanCover } from './SeoulData';

export const WORLD_HALF = 524288; // ~1049 km square world

export interface RunwayDef {
  id: string;
  name: string;
  cx: number; cz: number; elev: number;
  length: number; width: number;
  /** heading (deg) of the landing direction for the primary end */
  heading: number;
  lights: boolean;
  surface: 'asphalt' | 'deck' | 'grass';
}

export const AIRPORT = { cx: 0, cz: 0, elev: 18 };
/** Daegwallyeong pass, Gangwon — a short mountain strip. Elevation resolved from the terrain below. */
const ALTI = geo(128.744, 37.684);
export const RUNWAYS: RunwayDef[] = [
  { id: 'RKSA', name: '호라이즌 국제공항', cx: 0, cz: 0, elev: AIRPORT.elev, length: 4000, width: 60, heading: 0, lights: true, surface: 'asphalt' },
  { id: 'ALTI', name: '대관령 산악 활주로', cx: Math.round(ALTI[0]), cz: Math.round(ALTI[1]), elev: 0, length: 1000, width: 30, heading: 0, lights: true, surface: 'asphalt' },
];
/** Distant airfields at real Korean locations — reachable on long flights. Elevation is resolved from the terrain at load. */
export const AIRFIELDS: { id: string; name: string; cx: number; cz: number; length: number }[] = ([
  ['RKSI', '인천 국제공항', 126.4407, 37.4602, 3800],
  ['RKTU', '청주 공항', 127.4991, 36.7166, 3000],
  ['RKNN', '강릉 비행장', 128.944, 37.7536, 3000],
  ['RKTN', '대구 공항', 128.6589, 35.8941, 3000],
  ['RKJJ', '광주 공항', 126.8089, 35.1264, 3000],
  ['RKPK', '김해 국제공항', 128.938, 35.1795, 3200],
  ['RKPC', '제주 국제공항', 126.493, 33.511, 3200],
] as const).map(([id, name, lon, lat, length]) => { const [x, z] = geo(lon, lat); return { id, name, cx: Math.round(x), cz: Math.round(z), length }; });
/** Aircraft carrier in the open Yellow Sea south-west of Incheon. */
export const CARRIER = { cx: -21000, cz: 15000, deck: 20, length: 330, width: 76, heading: 0 };
/** Seoul (OpenStreetMap buildings): the extent of the building data and the dense centre. */
export const CITY = { cx: 18000, cz: 3250, hx: 14200, hz: 8250, centerX: 17400, centerZ: 1600 };
/** A river gorge carved through the Odaesan highlands (Gangwon). Runs south → north. */
export const CANYON = { cx: 156000, cz: -29000, floor: 520, z0: 5300, z1: -5300 };
export const canyonX = (z: number) => {
  const d = z - CANYON.cz;
  return CANYON.cx + Math.sin(d * 0.00055) * 900 + Math.sin(d * 0.0017) * 220;
};

export function rectDist(x: number, z: number, cx: number, cz: number, hx: number, hz: number) {
  const dx = Math.max(Math.abs(x - cx) - hx, 0);
  const dz = Math.max(Math.abs(z - cz) - hz, 0);
  return Math.sqrt(dx * dx + dz * dz);
}

/** Large-scale climate: dry 0..1 (unused in Korea) and cold 0..1 (the far north / Manchuria). */
export function climate(x: number, z: number) {
  void x;
  return { dry: 0, cold: smoothstep(-160000, -420000, z) };
}

/** Raw natural terrain (before man-made flattening). */
function natural(x: number, z: number): number {
  const cd = coastDist(x, z);
  if (cd < -1950) return -128 + vnoise(x * 0.0007, z * 0.0007) * 8; // open sea
  // fractal coastline below the 256 m source raster
  const s = cd + fbm(x * 0.0019 + 7.3, z * 0.0019 - 1.1, 4) * 210;
  if (s < 0) {
    const d = -s;
    return -Math.min(128, d * 0.045 + d * d * 0.000012) + vnoise(x * 0.004, z * 0.004) * Math.min(2, d * 0.02);
  }
  const base = demHeight(x, z);
  const pw = patchWeight(x, z); // the Seoul patch already carries real 128 m relief
  const mtn = smoothstep(60, 750, base);
  let h = base;
  if (mtn > 0) {
    const wx = x + fbm(x * 0.00035 + 3.3, z * 0.00035, 2) * 700, wz = z + fbm(x * 0.00035 - 8.1, z * 0.00035 + 2, 2) * 700;
    const rg = ridged(wx * 0.00042, wz * 0.00042, 5);
    h += (rg - 0.4) * (90 + base * 0.6) * mtn * (1 - 0.7 * pw);
  }
  h += fbm(x * 0.0021, z * 0.0021, 4) * (5 + 50 * mtn) * (1 - 0.5 * pw);
  h += fbm(x * 0.0093, z * 0.0093, 2) * (1.2 + 7 * mtn);
  // rolling lowland hills
  h += Math.max(0, fbm(x * 0.0011 + 5, z * 0.0011 - 3, 3)) * 48 * (1 - mtn) * (1 - pw) * smoothstep(300, 2000, s);
  // beaches / sea cliffs near the coast (the distance field saturates ~2 km inland), and land always above the water line
  const cw = 1 - smoothstep(800, 1850, s);
  if (cw > 0) h = lerp(h, Math.min(h, s * (0.025 + 0.1 * smoothstep(40, 320, base))), cw);
  h = Math.max(h, Math.min(2.2, s * 0.025));
  // Seoul's rivers and lakes (OpenStreetMap water) cut down to sea level
  const wd = waterDist(x, z);
  if (wd < 160) h = Math.min(h, wd >= 0 ? 0.3 + wd * 0.12 : Math.max(-11, wd * 0.3));
  return h;
}

// resolve the altiport + distant airfield elevations and register their runways
RUNWAYS[1].elev = Math.max(20, Math.round(demHeight(RUNWAYS[1].cx, RUNWAYS[1].cz)));
for (const a of AIRFIELDS) {
  const elev = Math.max(6, Math.round(demHeight(a.cx, a.cz)));
  RUNWAYS.push({ id: a.id, name: a.name, cx: a.cx, cz: a.cz, elev, length: a.length, width: 45, heading: 0, lights: true, surface: 'asphalt' });
}

/** Final ground height at (x,z) — terrain including flattened airfields and the gorge. */
export function terrainHeight(x: number, z: number): number {
  let h = natural(x, z);
  // Main airport plateau
  {
    const d = rectDist(x, z, AIRPORT.cx + 160, AIRPORT.cz, 560, 2700);
    const k = 1 - smoothstep(0, 900, d);
    if (k > 0) h = lerp(h, AIRPORT.elev + (d > 0 ? vnoise(x * 0.01, z * 0.01) * 2 * (d / 900) : 0), k);
  }
  // Approach corridors (RWY 36 from the south, RWY 18 from the north) kept clear of hills
  {
    const ax = Math.abs(x - AIRPORT.cx);
    const kS = (1 - smoothstep(350, 1400, ax)) * smoothstep(2200, 3100, z) * (1 - smoothstep(14000, 17000, z));
    if (kS > 0) h = lerp(h, Math.min(h, AIRPORT.elev + (z - 2200) * 0.012), kS);
    const kN = (1 - smoothstep(350, 1400, ax)) * smoothstep(-2200, -3100, z) * (1 - smoothstep(-7000, -9000, z));
    if (kN > 0) h = lerp(h, Math.min(h, AIRPORT.elev + (-2200 - z) * 0.02), kN);
  }
  // Mountain altiport + a valley for its southern approach
  {
    const r = RUNWAYS[1];
    if (Math.abs(x - r.cx) < 4000 && Math.abs(z - r.cz) < 14000) {
      const d = rectDist(x, z, r.cx, r.cz, 70, r.length / 2 + 60);
      const k = 1 - smoothstep(0, 650, d);
      if (k > 0) h = lerp(h, r.elev, k);
      const along = z - r.cz - r.length / 2;
      const kc = (1 - smoothstep(300, 1500, Math.abs(x - r.cx))) * smoothstep(-200, 400, along) * (1 - smoothstep(9000, 12000, along));
      if (kc > 0) h = lerp(h, Math.min(h, r.elev - 10 + Math.max(0, along) * 0.035), kc);
    }
  }
  // Distant airfields: plateau + clear approach corridors
  for (let i = 2; i < RUNWAYS.length; i++) {
    const r = RUNWAYS[i];
    if (Math.abs(x - r.cx) > 9000 || Math.abs(z - r.cz) > 14000) continue;
    const d = rectDist(x, z, r.cx + 150, r.cz, 500, r.length / 2 + 400);
    const k = 1 - smoothstep(0, 1500, d);
    if (k > 0) h = lerp(h, r.elev, k);
    const ax = Math.abs(x - r.cx), along = Math.abs(z - r.cz) - r.length / 2 - 300;
    const kc = (1 - smoothstep(300, 1500, ax)) * smoothstep(0, 900, along) * (1 - smoothstep(9000, 12000, along));
    if (kc > 0) h = lerp(h, Math.min(h, r.elev + along * 0.025), kc);
  }
  // The gorge
  if (Math.abs(z - CANYON.cz) < 9500 && Math.abs(x - CANYON.cx) < 2600) {
    const along = z - CANYON.cz;
    const ends = smoothstep(-9000, -7600, along) * (1 - smoothstep(7600, 9000, along));
    if (ends > 0) {
      const d = Math.abs(x - canyonX(z));
      const floor = CANYON.floor + along * 0.004 + vnoise(z * 0.003, 1.7) * 6;
      const wall = floor + Math.pow(smoothstep(85, 560, d + vnoise(x * 0.01, z * 0.01) * 25), 1.5) * 950;
      h = Math.min(h, lerp(h, wall, ends));
    }
  }
  return h;
}

/** Runway (if any) containing point. Returns local coords along/across. */
export function runwayAt(x: number, z: number): { rw: RunwayDef; along: number; across: number } | null {
  for (const rw of RUNWAYS) {
    // all runways are aligned to the Z axis
    const along = rw.cz - z; // + towards north
    const across = x - rw.cx;
    if (Math.abs(along) <= rw.length / 2 + 60 && Math.abs(across) <= rw.width / 2 + 20) return { rw, along, across };
  }
  return null;
}

export function onCarrierDeck(x: number, z: number): boolean {
  return Math.abs(x - CARRIER.cx) < CARRIER.width / 2 - 2 && Math.abs(z - CARRIER.cz) < CARRIER.length / 2;
}

/** Surface height for physics (terrain, carrier deck, water returns 0 as "sea"). */
export function surfaceHeight(x: number, z: number): { h: number; water: boolean; deck: boolean } {
  if (onCarrierDeck(x, z)) return { h: CARRIER.deck, water: false, deck: true };
  const t = terrainHeight(x, z);
  if (t < 0) return { h: 0, water: true, deck: false };
  return { h: t, water: false, deck: false };
}

export function terrainNormal(x: number, z: number, e = 2): [number, number, number] {
  const hx = terrainHeight(x + e, z) - terrainHeight(x - e, z);
  const hz = terrainHeight(x, z + e) - terrainHeight(x, z - e);
  const nx = -hx, ny = 2 * e, nz = -hz;
  const l = Math.hypot(nx, ny, nz);
  return [nx / l, ny / l, nz / l];
}

/** Built-up / paved areas where trees and clutter must not spawn. */
export const isFlatZone = (x: number, z: number) => {
  if (rectDist(x, z, AIRPORT.cx + 160, AIRPORT.cz, 560, 2250) < 40) return true;
  for (let i = 1; i < RUNWAYS.length; i++) {
    const r = RUNWAYS[i];
    if (rectDist(x, z, r.cx + (i > 1 ? 150 : 0), r.cz, i > 1 ? 420 : 90, r.length / 2 + 120) < 1) return true;
  }
  return urbanCover(x, z) > 0.18;
};

export const headingDeg = (fx: number, fz: number) => {
  const h = (Math.atan2(fx, -fz) * 180) / Math.PI;
  return h < 0 ? h + 360 : h;
};
export const clampWorld = (v: number) => clamp(v, -WORLD_HALF, WORLD_HALF);
