import * as THREE from 'three';
import type { AircraftSpec, Geom } from './specs';

/**
 * Fuselage shape. Every style is described by a cross-section that varies along the body:
 * half-width, upper/lower half-heights, centre offset, separate superellipse exponents for the
 * upper and lower halves (flat bellies, boxy cabins) and an optional chine (sharp side edge).
 */
export interface Sec { w: number; ht: number; hb: number; yc: number; nU: number; nL: number; chine: number }

const sm = (a: number, b: number, x: number) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
const lerp = (a: number, b: number, t: number) => a + (b - a) * t;

/** Body z of the nose tip. */
export const noseZ = (G: Geom) => -G.length * 0.52;
const tOf = (G: Geom, z: number) => (z - noseZ(G)) / G.length;

/** Canopy extent along the body (front, max-height station, rear), for styles with a bubble canopy. */
export function canopyStations(G: Geom) {
  const C = G.canopy;
  const jet = G.style === 'jet' || G.style === 'stealth';
  const zf = C.z - C.len * (jet ? 0.62 : 0.5);
  const zr = C.z + C.len * (jet ? 0.95 : 0.62);
  return { zf, zr, vm: jet ? 0.36 : 0.42 };
}

export function fuseSection(G: Geom, t: number): Sec {
  const R = G.radius, L = G.length, hs = G.heightScale, st = G.style;
  const tn = G.noseLen / L, tt = G.tailLen / L;
  let g = 1, yc = 0, wk = 1, htk = 1, hbk = 1, nU = 2.15, nL = 2.15, chine = 0;
  if (t < tn) {
    const u = t / tn;
    switch (st) {
      case 'jet': g = 1 - Math.pow(1 - u, 2.3); yc = -Math.pow(1 - u, 2) * R * 0.14; break;
      case 'stealth': g = 1 - Math.pow(1 - u, 1.85); yc = -Math.pow(1 - u, 2) * R * 0.06; break;
      case 'prop': g = 0.4 + 0.6 * (1 - Math.pow(1 - u, 2.4)); yc = -Math.pow(1 - u, 2) * R * 0.08; break;
      default: g = Math.pow(1 - Math.pow(1 - u, 2), 0.5); yc = -Math.pow(1 - u, 2) * R * 0.35;
    }
  }
  if (t > 1 - tt) {
    const u = (t - (1 - tt)) / tt, s = u * u * (3 - 2 * u);
    const endR = st === 'jet' ? 0.72 : st === 'stealth' ? 0.62 : st === 'prop' ? 0.1 : 0.18;
    g *= 1 + (endR - 1) * s;
    yc += G.tailUp * Math.pow(u, 1.6) * R;
  }
  if (st === 'jet' || st === 'stealth') {
    // dorsal spine rising out of the canopy and running back to the fin
    const cs = canopyStations(G);
    const tcm = tOf(G, lerp(cs.zf, cs.zr, cs.vm + 0.15)), tce = tOf(G, cs.zr);
    const spine = sm(tcm, tce, t) * (1 - sm(1 - tt * 0.7, 1.02, t));
    if (st === 'jet') {
      htk = 1 + 0.24 * spine;
      hbk = 0.9; nU = 2.3; nL = 2.7;
      chine = 0.05 * (1 - sm(tn * 0.6, tn * 1.3, t));
      // slim forward fuselage that swells where the intake trunk and wing box sit
      const tw = tOf(G, G.wing.z + G.wing.root * 0.15);
      wk = lerp(0.84, 1.06, sm(tcm - 0.06, tw, t)) * (1 - 0.06 * sm(1 - tt, 1 - tt * 0.3, t));
    } else {
      const u = Math.min(1, t / tn);
      wk = 1.45 * (1 + (1 - u) * 0.12);
      htk = 0.74 * (1 + 0.2 * spine);
      hbk = 0.7; nU = 2.6; nL = 2.1;
      chine = 0.13;
    }
  } else if (st === 'prop') {
    if (G.highWing) {
      // cowling sits lower than the cabin roof: the windscreen slopes up between them
      const tw0 = tn * 1.02, tw1 = tOf(G, G.wing.z + 0.05);
      htk = lerp(0.74, 1, sm(tw0, tw1, t));
      // the cabin is boxy, the tail boom slims down behind it
      const cab = sm(tw0 - 0.05, tw1, t) * (1 - sm(tOf(G, G.wing.z + G.wing.root * 0.9), 1 - tt * 0.4, t));
      nU = lerp(2.15, 3.2, cab); nL = lerp(2.15, 2.8, cab);
      wk = lerp(1, 1.04, cab);
    } else {
      // aerobatic: cowl blends up to the canopy rail, round belly
      const tw1 = tOf(G, G.canopy.z - G.canopy.len * 0.4);
      htk = lerp(0.86, 1, sm(tn * 0.7, tw1, t));
      nU = 2.4; nL = 2.0;
    }
  } else if (st === 'airliner') {
    nU = 2.0; nL = 2.35; hbk = 0.92;
  } else {
    nU = 2.7; nL = 2.9; hbk = 0.95;
  }
  return { w: R * g * wk, ht: R * hs * g * htk, hb: R * hs * g * hbk, yc, nU, nL, chine };
}

/** Point on a cross-section at angle th (0 = top, π/2 = right side). */
export function secPoint(S: Sec, th: number, out = new THREE.Vector2()) {
  const s = Math.sin(th), c = Math.cos(th);
  const n = c >= 0 ? S.nU : S.nL;
  let x = Math.sign(s) * Math.pow(Math.abs(s), 2 / n) * S.w;
  const y = S.yc + Math.sign(c) * Math.pow(Math.abs(c), 2 / n) * (c >= 0 ? S.ht : S.hb);
  if (S.chine) {
    const a = ((th % (2 * Math.PI)) + 2 * Math.PI) % (2 * Math.PI);
    const d = Math.min(Math.abs(a - Math.PI / 2), Math.abs(a - 1.5 * Math.PI));
    x += Math.sign(s) * S.chine * S.w * Math.exp(-(d / 0.17) * (d / 0.17));
  }
  return out.set(x, y);
}

export function sectionAtZ(spec: AircraftSpec, z: number) {
  const G = spec.geom;
  return fuseSection(G, Math.min(1, Math.max(0, tOf(G, z))));
}

/** Height of the fuselage lower surface on the centreline at body z. */
export function fuseBottom(spec: AircraftSpec, z: number) {
  const S = sectionAtZ(spec, z);
  return S.yc - S.hb;
}

/** Height of the fuselage upper surface on the centreline at body z. */
export function fuseTop(spec: AircraftSpec, z: number) {
  const S = sectionAtZ(spec, z);
  return S.yc + S.ht;
}

/** Where the loft starts: prop aircraft begin just behind the propeller. */
function loftStart(G: Geom) {
  const e = G.engines[0];
  if (G.style === 'prop' && e && e.kind === 'prop') return Math.max(0, tOf(G, e.z + 0.1));
  return 0;
}

export function loftFuselage(spec: AircraftSpec): THREE.BufferGeometry {
  const G = spec.geom;
  const NA = 80, NL = 150;
  const t0 = loftStart(G);
  const pos: number[] = [], uv: number[] = [], idx: number[] = [];
  const p = new THREE.Vector2();
  for (let j = 0; j <= NL; j++) {
    // denser rings toward the nose, where curvature is highest
    const k = j / NL, t = t0 + (1 - t0) * (k * k * 0.35 + k * 0.65);
    const S = fuseSection(G, t);
    const z = noseZ(G) + t * G.length;
    for (let i = 0; i <= NA; i++) {
      secPoint(S, (i / NA) * Math.PI * 2, p);
      pos.push(p.x, p.y, z);
      uv.push(i / NA, t);
    }
  }
  for (let j = 0; j < NL; j++) for (let i = 0; i < NA; i++) {
    const a = j * (NA + 1) + i, b = a + 1, c = a + NA + 1, d = c + 1;
    idx.push(a, c, b, b, c, d);
  }
  // close the front of a prop cowling with a recessed face
  if (t0 > 0 || G.style === 'prop') {
    const S = fuseSection(G, t0), z = noseZ(G) + t0 * G.length;
    const base = pos.length / 3;
    pos.push(0, S.yc, z + 0.14); uv.push(0.5, 0.004);
    for (let i = 0; i <= NA; i++) { secPoint(S, (i / NA) * Math.PI * 2, p); pos.push(p.x, p.y, z); uv.push(i / NA, 0.004); }
    for (let i = 0; i < NA; i++) idx.push(base, base + 1 + i, base + 2 + i);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(idx);
  g.computeVertexNormals();
  return g;
}

/**
 * A patch that hugs the skin (windscreens, cabin windows, panels).
 * map(a, b) → (z, th) for a, b ∈ [0,1]; the patch floats `lift` metres off the surface.
 */
export function skinPatch(spec: AircraftSpec, map: (a: number, b: number) => [number, number], na = 8, nb = 8, lift = 0.012): THREE.BufferGeometry {
  const pos: number[] = [], uv: number[] = [], idx: number[] = [];
  const p = new THREE.Vector2(), q = new THREE.Vector2();
  for (let j = 0; j <= nb; j++) for (let i = 0; i <= na; i++) {
    const [z, th] = map(i / na, j / nb);
    const S = sectionAtZ(spec, z);
    secPoint(S, th, p);
    // outward normal of the section curve
    secPoint(S, th + 0.01, q);
    const tx = q.x - p.x, ty = q.y - p.y, l = Math.hypot(tx, ty) || 1;
    pos.push(p.x - (ty / l) * lift, p.y + (tx / l) * lift, z);
    uv.push(i / na, j / nb);
  }
  for (let j = 0; j < nb; j++) for (let i = 0; i < na; i++) {
    const a = j * (na + 1) + i, b = a + 1, c = a + na + 1, d = c + 1;
    idx.push(a, c, b, b, c, d);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(idx);
  g.computeVertexNormals();
  // make sure the patch faces outward whatever the (z, th) orientation of the map
  const n = g.getAttribute('normal'), P = g.getAttribute('position');
  const mid = Math.floor(P.count / 2);
  const S = sectionAtZ(spec, P.getZ(mid));
  const ox = P.getX(mid), oy = P.getY(mid) - S.yc;
  if (n.getX(mid) * ox + n.getY(mid) * oy < 0) {
    for (let k = 0; k < idx.length; k += 3) { const t = idx[k + 1]; idx[k + 1] = idx[k + 2]; idx[k + 2] = t; }
    g.setIndex(idx);
    g.computeVertexNormals();
  }
  return g;
}

/** Lofted teardrop canopy: glass shell plus the frame curves (bow, rear arch) for tubes. */
export function canopyGeo(spec: AircraftSpec) {
  const G = spec.geom, C = G.canopy;
  const { zf, zr, vm } = canopyStations(G);
  const jet = G.style === 'jet' || G.style === 'stealth';
  const topY = C.y + C.r * (C.bubble ? 1.05 : 0.8) + (jet ? 0.08 : 0);
  const halfW = C.r * (jet ? 0.86 : 0.9);
  const NA = 28, NL = 36;
  const prof = (v: number) => v < vm ? Math.pow(Math.sin((Math.PI / 2) * v / vm), jet ? 0.62 : 0.5) : Math.pow(Math.cos((Math.PI / 2) * (v - vm) / (1 - vm)), jet ? 1.15 : 0.8);
  const wprof = (v: number) => v < vm ? Math.pow(Math.sin((Math.PI / 2) * v / vm), 0.42) : Math.pow(Math.cos((Math.PI / 2) * (v - vm) / (1 - vm)), jet ? 0.55 : 0.45);
  const base = (z: number) => { const S = sectionAtZ(spec, z); return S.yc + S.ht * 0.7; };
  const pt = (v: number, a: number) => {
    const z = lerp(zf, zr, v);
    const yb = base(z);
    const h = Math.max(0.001, (topY - yb) * prof(v));
    const w = Math.max(0.001, halfW * wprof(v));
    const th = (a - 0.5) * Math.PI; // -π/2..π/2 over the top
    const s = Math.sin(th), c = Math.cos(th);
    const n = 2.3;
    return new THREE.Vector3(Math.sign(s) * Math.pow(Math.abs(s), 2 / n) * w, yb + Math.pow(Math.abs(c), 2 / n) * h, z);
  };
  const pos: number[] = [], uv: number[] = [], idx: number[] = [];
  for (let j = 0; j <= NL; j++) for (let i = 0; i <= NA; i++) {
    const v = j / NL;
    const P = pt(v, i / NA);
    pos.push(P.x, P.y, P.z); uv.push(i / NA, v);
  }
  for (let j = 0; j < NL; j++) for (let i = 0; i < NA; i++) {
    const a = j * (NA + 1) + i, b = a + 1, c = a + NA + 1, d = c + 1;
    idx.push(a, c, b, b, c, d);
  }
  const glass = new THREE.BufferGeometry();
  glass.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  glass.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  glass.setIndex(idx);
  glass.computeVertexNormals();
  const arch = (v: number, grow = 1.012) => {
    const pts: THREE.Vector3[] = [];
    for (let i = 0; i <= 16; i++) { const P = pt(v, 0.02 + (i / 16) * 0.96); const yb = base(P.z); pts.push(new THREE.Vector3(P.x * grow, yb + (P.y - yb) * grow, P.z)); }
    return new THREE.CatmullRomCurve3(pts);
  };
  const frames: THREE.Curve<THREE.Vector3>[] = [];
  if (jet) { frames.push(arch(vm * 0.72)); frames.push(arch(0.8)); }
  else { frames.push(arch(vm * 0.55)); frames.push(arch(0.86)); }
  const headY = base(C.z) + (topY - base(C.z)) * 0.5;
  return { glass, frames, topY, headY, zf, zr, vm, pilotZ: lerp(zf, zr, vm + 0.08) };
}
