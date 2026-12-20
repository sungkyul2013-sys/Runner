import * as THREE from 'three';
import type { AircraftSpec, Livery } from './specs';
import { loftBody, planformPiece, wingAt, ductShell, monotone, type Station, type WingStation, type DuctSec, type LoftResult } from './Loft';
import { buildGearLeg, mergeGeos } from './Gear';
import { hinge, flameVS, flameFS, mergeStatic, type AircraftVisual, type Hinged } from './Builder';
import { GLOW } from '../world/Airport';
import { jetSkin, planSpans, type SkinSet } from './JetSkin';

/**
 * Detailed fighter airframes (Specter: twin-engine air-superiority, Strix: single-engine naval
 * multirole). Each one is a blueprint — a lofted control cage for the fuselage plus planform
 * stations for wings and tails, intake and nozzle definitions — that is assembled into meshes with
 * physically based materials and high-resolution procedural skins (panel lines, fasteners, stencils).
 */

type Sec = number[];
const DEG = Math.PI / 180;

/** Forebody: a lens with a knife-edge chine (wc = half-width at the chine, ych = chine height). */
function lens(wc: number, ych: number, top: number, bot: number, lip = 0.12): Sec {
  const hu = top - ych, hl = ych - bot;
  return [
    0, top,
    wc * 0.42, top - hu * 0.1,
    wc * 0.79, ych + hu * 0.44,
    wc, ych,
    wc * 0.93, ych - hl * lip,
    wc * 0.82, ych - hl * 0.32,
    wc * 0.68, ych - hl * 0.56,
    wc * 0.52, ych - hl * 0.78,
    wc * 0.35, bot + hl * 0.05,
    wc * 0.17, bot + hl * 0.006,
    0, bot,
  ];
}

/** Mid body: canopy deck / spine on top, a chine shelf, a side wall (`core`) and a flat belly. */
function mid(top: number, shx: number, shy: number, chx: number, chy: number, core: number, bot: number, wallTop = -0.12, corner = 0.12): Sec {
  return [
    0, top,
    shx * 0.5, top - (top - shy) * 0.16,
    shx, shy,
    chx, chy,
    chx - 0.05, chy - 0.045,
    core + 0.015, chy + wallTop,
    core, chy + wallTop - 0.3,
    core, bot + corner * 2.4,
    core - corner * 0.8, bot + corner * 0.2,
    core * 0.5, bot,
    0, bot,
  ];
}

/** Aft body over the engines: tunnel/spine at the centre, nacelle crests, side edges where the stabilators sit. */
function aft(tun: number, crestX: number, crest: number, edgeX: number, edgeY: number, bot: number, tunB: number): Sec {
  return [
    0, tun,
    crestX * 0.75, crest,
    crestX * 1.38, crest - 0.06,
    edgeX, edgeY,
    edgeX - 0.03, edgeY - 0.07,
    edgeX - 0.07, edgeY - 0.26,
    crestX * 1.38, bot + 0.12,
    crestX * 1.1, bot + 0.01,
    crestX * 0.72, bot,
    crestX * 0.3, (bot + tunB) / 2,
    0, tunB,
  ];
}

/** Round engine body with flat tail booms at mid height (single-engine aft end). */
function boom(r: number, edgeX: number, edgeY: number, top = r, bot = -r): Sec {
  return [
    0, top,
    r * 0.62, top * 0.8,
    r * 1.05, edgeY + 0.12,
    edgeX, edgeY,
    edgeX - 0.05, edgeY - 0.06,
    r * 1.12, edgeY - 0.16,
    r * 0.98, bot * 0.5,
    r * 0.8, bot * 0.78,
    r * 0.55, bot * 0.93,
    r * 0.28, bot * 0.99,
    0, bot,
  ];
}

interface Fin { root: { x: number; y: number }; cant: number; dLE: number; chord: number; h: number; sweep: number; tipChord: number; rud: [number, number]; t: number }
interface Pylon { x: number; d: number }
export interface JetBlueprint {
  L: number;
  stations: Station[];
  crease: number[];
  seg: number[];
  canopy: { d0: number; d1: number; h: [number, number][]; w: [number, number][]; bow?: number[]; tint: 'gold' | 'clear' };
  intake: { secs: DuctSec[]; innerLen: number; bump?: { x: number; y: number; d: number; s: [number, number, number] } };
  wing: { st: WingStation[]; flap: [number, number]; ail: [number, number]; hinge: number; lef?: number };
  stab: { st: WingStation[]; pivot: number };
  fins: Fin[];
  nozzle: { kind: '2d'; x: number; y: number; d: number; len: number; w: number; h: number } | { kind: 'round'; d: number; len: number; r0: number; r1: number; petals: number };
  pylons: Pylon[];
  /** extra blade antennas (x, y, d, height, along, lean) */
  antennas: [number, number, number, number, number, number][];
  /** formation light strips: [x, y, d, length, side normal] */
  formation: [number, number, number, number][];
  hookD?: number;
}

/* ------------------------------------------------------------------------------------------ */
/* Specter SF-7: twin-engine, thrust-vectoring air-superiority fighter                          */
/* ------------------------------------------------------------------------------------------ */
const SPECTER: JetBlueprint = {
  L: 18.9,
  crease: [0, 0, 0, 1, 0.2, 0, 0, 0, 0.3, 0, 0],
  seg: [5, 5, 6, 2, 4, 5, 6, 4, 5, 4],
  stations: [
    { d: 0, p: lens(0.006, -0.05, -0.044, -0.056) },
    { d: 0.22, p: lens(0.085, -0.05, 0.01, -0.1) },
    { d: 0.7, p: lens(0.2, -0.045, 0.11, -0.2) },
    { d: 1.4, p: lens(0.34, -0.03, 0.235, -0.315) },
    { d: 2.2, p: lens(0.48, -0.01, 0.36, -0.42) },
    { d: 2.95, p: lens(0.59, 0.01, 0.46, -0.5) },
    { d: 3.9, p: mid(0.5, 0.42, 0.44, 0.71, 0.04, 0.6, -0.6, -0.1, 0.18) },
    { d: 4.9, p: mid(0.52, 0.46, 0.46, 0.86, 0.06, 0.68, -0.68, -0.1, 0.16) },
    { d: 5.8, p: mid(0.56, 0.5, 0.48, 1.04, 0.09, 0.72, -0.73, -0.1, 0.14) },
    { d: 6.7, p: mid(0.68, 0.56, 0.52, 1.27, 0.12, 0.74, -0.77, -0.11, 0.12) },
    { d: 7.6, p: mid(0.76, 0.62, 0.55, 1.5, 0.14, 0.76, -0.79, -0.12, 0.12) },
    { d: 8.7, p: mid(0.78, 0.64, 0.56, 1.6, 0.15, 1.42, -0.8, -0.1, 0.16) },
    { d: 9.6, p: mid(0.78, 0.66, 0.56, 1.62, 0.15, 1.6, -0.8, -0.1, 0.2) },
    { d: 11.6, p: mid(0.74, 0.66, 0.54, 1.62, 0.15, 1.6, -0.79, -0.1, 0.22) },
    { d: 13.1, p: mid(0.66, 0.68, 0.52, 1.58, 0.14, 1.55, -0.74, -0.1, 0.24), c: [0, 0, 0, 0.8, 0.2, 0, 0, 0, 0.3, 0, 0] },
    { d: 14.6, p: aft(0.44, 0.78, 0.58, 1.5, 0.12, -0.62, -0.44), c: [0, 0, 0, 0.6, 0.2, 0, 0, 0, 0, 0, 0] },
    { d: 16.2, p: aft(0.38, 0.76, 0.5, 1.4, 0.1, -0.54, -0.38), c: [0, 0, 0, 0.6, 0.2, 0, 0, 0, 0, 0, 0] },
    { d: 17.55, p: aft(0.3, 0.74, 0.4, 1.28, 0.08, -0.42, -0.3), c: [0, 0, 0, 0.5, 0.2, 0, 0, 0, 0, 0, 0] },
    { d: 18.05, p: aft(0.27, 0.72, 0.37, 1.24, 0.07, -0.39, -0.27), c: [0, 0, 0, 0.5, 0.2, 0, 0, 0, 0, 0, 0] },
  ],
  canopy: {
    d0: 2.86, d1: 7.15, tint: 'gold',
    h: [[2.86, 0.46], [3.3, 0.78], [3.9, 1.04], [4.6, 1.19], [5.4, 1.18], [6.2, 1.05], [6.8, 0.9], [7.15, 0.79]],
    w: [[2.86, 0.3], [3.35, 0.44], [4.0, 0.5], [5.6, 0.5], [6.5, 0.43], [7.15, 0.26]],
  },
  intake: {
    innerLen: 2.7,
    secs: [
      { d: 5.95, r: 0.06, rake: [0.55, -0.5], q: [[0.79, 0.04], [1.33, -0.07], [1.25, -0.7], [0.79, -0.62]] },
      { d: 7.0, r: 0.1, q: [[0.78, 0.08], [1.42, 0.0], [1.4, -0.74], [0.78, -0.7]] },
      { d: 8.3, r: 0.16, q: [[0.78, 0.1], [1.5, 0.06], [1.48, -0.78], [0.78, -0.76]] },
      { d: 9.2, r: 0.2, q: [[0.8, 0.1], [1.52, 0.08], [1.5, -0.74], [0.8, -0.72]] },
    ],
  },
  wing: {
    // LE swept 42°, TE swept forward 17°
    st: [
      { x: 0.9, dLE: 7.04, dTE: 15.84, y: 0.15, t: 0.045 },
      { x: 6.75, dLE: 12.31, dTE: 14.05, y: 0.08, t: 0.034, tw: 0.04 },
    ],
    flap: [0.12, 0.56], ail: [0.58, 0.95], hinge: 0.8, lef: 0.12,
  },
  stab: {
    st: [
      { x: 1.1, dLE: 15.22, dTE: 18.95, y: 0.03, t: 0.04 },
      { x: 4.4, dLE: 18.18, dTE: 18.94, y: 0.03, t: 0.035 },
    ],
    pivot: 0.42,
  },
  fins: [-1, 1].map((sd) => ({ root: { x: sd * 1.3, y: 0.5 }, cant: sd * 28, dLE: 13.0, chord: 3.7, h: 2.95, sweep: 23, tipChord: 1.25, rud: [0.06, 0.58] as [number, number], t: 0.05 })),
  nozzle: { kind: '2d', x: 0.76, y: 0.0, d: 17.6, len: 1.2, w: 0.9, h: 0.6 },
  pylons: [{ x: 2.9, d: 0 }, { x: 4.3, d: 0 }],
  antennas: [[0, 0.78, 10.4, 0.2, 0.42, 0.3], [0, -0.8, 6.4, 0.16, 0.36, -0.2], [0, -0.79, 12.6, 0.12, 0.3, -0.25]],
  formation: [[0.62, 0.32, 4.2, 0.55], [1.56, -0.05, 12.2, 0.7]],
  hookD: 16.6,
};

/* ------------------------------------------------------------------------------------------ */
/* Strix F-9: single-engine naval multirole fighter (chined nose, caret inlets, canted tails)   */
/* ------------------------------------------------------------------------------------------ */
const STRIX: JetBlueprint = {
  L: 14.25,
  crease: [0, 0, 0, 1, 0.2, 0, 0, 0, 0.3, 0, 0],
  seg: [5, 5, 6, 2, 4, 5, 6, 4, 5, 4],
  stations: [
    { d: 0, p: lens(0.006, -0.07, -0.064, -0.076) },
    { d: 0.22, p: lens(0.09, -0.07, -0.005, -0.13) },
    { d: 0.7, p: lens(0.22, -0.06, 0.11, -0.25) },
    { d: 1.3, p: lens(0.36, -0.04, 0.24, -0.37) },
    { d: 2.0, p: lens(0.5, -0.015, 0.37, -0.48) },
    { d: 2.45, p: lens(0.58, 0.0, 0.43, -0.53) },
    { d: 3.25, p: mid(0.47, 0.42, 0.44, 0.7, 0.03, 0.6, -0.63, -0.1, 0.2) },
    { d: 4.15, p: mid(0.5, 0.46, 0.47, 0.84, 0.06, 0.66, -0.7, -0.1, 0.18) },
    { d: 5.0, p: mid(0.6, 0.52, 0.52, 1.02, 0.09, 0.7, -0.75, -0.11, 0.16) },
    { d: 5.95, p: mid(0.8, 0.58, 0.62, 1.22, 0.11, 0.86, -0.78, -0.12, 0.16) },
    { d: 6.9, p: mid(0.88, 0.62, 0.66, 1.37, 0.12, 1.3, -0.79, -0.1, 0.22) },
    { d: 8.4, p: mid(0.84, 0.64, 0.64, 1.42, 0.12, 1.42, -0.77, -0.1, 0.28) },
    { d: 10.0, p: mid(0.74, 0.62, 0.58, 1.36, 0.1, 1.32, -0.7, -0.1, 0.3), c: [0, 0, 0, 0.8, 0.2, 0, 0, 0, 0.3, 0, 0] },
    { d: 11.5, p: boom(0.78, 1.24, 0.08, 0.66, -0.62), c: [0, 0, 0, 0.7, 0.2, 0, 0, 0, 0, 0, 0] },
    { d: 12.9, p: boom(0.7, 1.16, 0.06, 0.62, -0.58), c: [0, 0, 0, 0.7, 0.2, 0, 0, 0, 0, 0, 0] },
    { d: 14.25, p: boom(0.62, 1.0, 0.04, 0.6, -0.56), c: [0, 0, 0, 0.6, 0.2, 0, 0, 0, 0, 0, 0] },
  ],
  canopy: {
    d0: 2.4, d1: 5.75, tint: 'gold', bow: [3.12],
    h: [[2.4, 0.43], [2.8, 0.74], [3.3, 0.98], [3.9, 1.1], [4.6, 1.08], [5.2, 0.96], [5.75, 0.8]],
    w: [[2.4, 0.3], [2.85, 0.43], [3.4, 0.49], [4.7, 0.48], [5.4, 0.4], [5.75, 0.26]],
  },
  intake: {
    innerLen: 2.3,
    bump: { x: 0.71, y: -0.27, d: 4.95, s: [0.11, 0.24, 0.75] },
    secs: [
      { d: 4.45, r: 0.07, rake: [0.75, -0.42], q: [[0.73, 0.02], [1.13, -0.06], [1.07, -0.63], [0.73, -0.55]] },
      { d: 5.4, r: 0.1, q: [[0.72, 0.06], [1.2, 0.0], [1.16, -0.7], [0.72, -0.66]] },
      { d: 6.6, r: 0.16, q: [[0.74, 0.08], [1.3, 0.04], [1.28, -0.74], [0.74, -0.72]] },
      { d: 7.4, r: 0.2, q: [[0.76, 0.08], [1.34, 0.06], [1.32, -0.72], [0.76, -0.7]] },
    ],
  },
  wing: {
    // LE swept 33°, TE swept forward 14°
    st: [
      { x: 0.85, dLE: 6.6, dTE: 11.57, y: 0.07, t: 0.05 },
      { x: 4.75, dLE: 9.1, dTE: 10.6, y: 0.02, t: 0.035, tw: 0.035 },
    ],
    flap: [0.14, 0.55], ail: [0.57, 0.93], hinge: 0.78, lef: 0.12,
  },
  stab: {
    st: [
      { x: 0.95, dLE: 12.03, dTE: 14.85, y: 0.05, t: 0.04 },
      { x: 2.8, dLE: 13.24, dTE: 14.14, y: 0.05, t: 0.035 },
    ],
    pivot: 0.4,
  },
  fins: [-1, 1].map((sd) => ({ root: { x: sd * 0.92, y: 0.5 }, cant: sd * 25, dLE: 10.75, chord: 2.75, h: 2.3, sweep: 33, tipChord: 1.05, rud: [0.06, 0.7] as [number, number], t: 0.05 })),
  nozzle: { kind: 'round', d: 14.2, len: 0.95, r0: 0.6, r1: 0.5, petals: 14 },
  pylons: [{ x: 2.3, d: 0 }, { x: 3.4, d: 0 }],
  antennas: [[0, 0.88, 7.2, 0.18, 0.4, 0.3], [0, -0.79, 5.6, 0.15, 0.34, -0.2]],
  formation: [[0.58, 0.3, 3.6, 0.5], [1.38, -0.05, 9.6, 0.6]],
  hookD: 13.4,
};

export const JET_BLUEPRINTS: Record<string, JetBlueprint> = { specter: SPECTER, strix: STRIX };

/* ------------------------------------------------------------------------------------------ */
/* geometry caches (per aircraft type; liveries share them)                                    */
/* ------------------------------------------------------------------------------------------ */
interface JetGeo { body: LoftResult; bp: JetBlueprint; z0: number }
const geoCache = new Map<string, JetGeo>();
export function jetGeo(spec: AircraftSpec): JetGeo {
  const hit = geoCache.get(spec.id);
  if (hit) return hit;
  const bp = JET_BLUEPRINTS[spec.id];
  const z0 = -spec.geom.length * 0.52;
  const body = loftBody(bp.stations, { seg: bp.seg, crease: bp.crease, step: 0.1, fine: 0.035, fineTo: 1.2, z0 });
  const g = { body, bp, z0 };
  geoCache.set(spec.id, g);
  return g;
}

/* ------------------------------------------------------------------------------------------ */
/* parts                                                                                        */
/* ------------------------------------------------------------------------------------------ */

/** Bubble canopy lofted on the body deck: section arcs from rail to rail. */
function canopyGeo(J: JetGeo, inflate = 0) {
  const C = J.bp.canopy, B = J.body;
  const hf = monotone(C.h.map((p) => p[0]), C.h.map((p) => p[1]));
  const wf = monotone(C.w.map((p) => p[0]), C.w.map((p) => p[1]));
  const NL = 40, NA = 30;
  const pos: number[] = [], uv: number[] = [], idx: number[] = [];
  const rail = (d: number) => {
    const w = wf(d);
    return { w, y: B.upperY(d, w * 0.98) - 0.015 };
  };
  for (let j = 0; j <= NL; j++) {
    const t = j / NL, d = C.d0 + (C.d1 - C.d0) * (0.5 - 0.5 * Math.cos(t * Math.PI));
    const { w, y: yr } = rail(d);
    const top = Math.max(yr + 0.005, hf(d)) + inflate;
    const ww = w + inflate;
    for (let i = 0; i <= NA; i++) {
      const a = (i / NA - 0.5) * Math.PI; // -π/2 (left rail) .. π/2 (right rail)
      const s = Math.sin(a), c = Math.cos(a);
      const n = 2.35;
      const x = Math.sign(s) * Math.pow(Math.abs(s), 2 / n) * ww;
      const y = yr + Math.pow(Math.abs(c), 2 / n) * (top - yr);
      pos.push(x, y, J.z0 + d);
      uv.push(i / NA, t);
    }
  }
  for (let j = 0; j < NL; j++) for (let i = 0; i < NA; i++) {
    const a = j * (NA + 1) + i, b = a + 1, c = a + NA + 1, e = c + 1;
    idx.push(a, c, b, b, c, e); // outward (a → c aft, a → b toward the right rail)
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(idx);
  g.computeVertexNormals();
  return { g, hf, wf, rail };
}

/** Rectangular 2D thrust-vectoring nozzle: sidewalls + upper/lower flaps with saw-tooth trailing edges. */
function nozzle2D(w: number, h: number, len: number, teeth = 4) {
  const parts: THREE.BufferGeometry[] = [];
  const flap = (sgn: number) => {
    // a thin plate in the xz plane, tapered toward the exit, with a saw-tooth trailing edge
    const shape = new THREE.Shape();
    const hw = w / 2 - 0.02;
    shape.moveTo(-hw, 0);
    shape.lineTo(hw, 0);
    shape.lineTo(hw, len * 0.82);
    for (let k = teeth; k >= 0; k--) {
      const x = -hw + (2 * hw * k) / teeth;
      shape.lineTo(x, len * (k % 2 === 0 ? 0.82 : 1.0));
    }
    shape.lineTo(-hw, 0);
    const g = new THREE.ExtrudeGeometry(shape, { depth: 0.035, bevelEnabled: true, bevelThickness: 0.012, bevelSize: 0.012, bevelSegments: 1 });
    g.rotateX(Math.PI / 2); // shape y → +z (aft), extrusion along -y
    // converge toward the exit (the plate's outer face sits at h/2)
    const p = g.getAttribute('position');
    for (let i = 0; i < p.count; i++) {
      const z = p.getZ(i);
      p.setY(i, p.getY(i) + sgn * (h / 2 - (z / len) * h * 0.18));
    }
    g.computeVertexNormals();
    return g;
  };
  const up = flap(1);
  // the lower flap is the upper one turned half a turn about the axis (keeps the winding outward)
  parts.push(up, up.clone().rotateZ(Math.PI));
  for (const sx of [-1, 1]) {
    const s = new THREE.Shape();
    s.moveTo(0, -h / 2 - 0.04); s.lineTo(len * 0.62, -h * 0.42); s.lineTo(len * 1.02, h * 0.18); s.lineTo(len * 0.9, h / 2 + 0.04); s.lineTo(0, h / 2 + 0.04);
    const g = new THREE.ExtrudeGeometry(s, { depth: 0.04, bevelEnabled: false });
    g.rotateY(-Math.PI / 2); // shape x → +z
    g.translate(sx * (w / 2) + (sx > 0 ? 0.04 : 0), 0, 0);
    parts.push(g);
  }
  return parts;
}

/** Round convergent-divergent nozzle with serrated petals; axis +z. */
function nozzleRound(r0: number, r1: number, len: number, petals: number) {
  const NA = petals * 8, NL = 10;
  const pos: number[] = [], uv: number[] = [], idx: number[] = [];
  const ringR = (t: number, a: number) => {
    // petals bulge slightly between their seams
    const ph = (a * petals) / (2 * Math.PI);
    const seam = Math.abs(ph - Math.round(ph));
    return (r0 + (r1 - r0) * t) * (1 - 0.012 * (1 - seam * 2) * t);
  };
  for (let j = 0; j <= NL; j++) for (let i = 0; i <= NA; i++) {
    const a = (i / NA) * Math.PI * 2;
    // saw-tooth exit: tips at petal centres
    const ph = (i / NA) * petals, fr = ph - Math.floor(ph);
    const tooth = 1 - Math.abs(fr - 0.5) * 2;
    const t = j / NL;
    const zl = len * (0.84 + 0.16 * tooth);
    const z = t * zl;
    const r = ringR(z / len, a);
    pos.push(Math.cos(a) * r, Math.sin(a) * r, z);
    uv.push(i / NA, z / len);
  }
  for (let j = 0; j < NL; j++) for (let i = 0; i < NA; i++) {
    const a = j * (NA + 1) + i, b = a + 1, c = a + NA + 1, e = c + 1;
    idx.push(a, b, c, b, e, c); // outward: a → b runs counter-clockwise around +z, a → c aft
  }
  const outer = new THREE.BufferGeometry();
  outer.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  outer.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  outer.setIndex(idx); outer.computeVertexNormals();
  // inner liner (dark, slightly smaller, open both ends) shown from inside
  const inner = outer.clone();
  const p = inner.getAttribute('position');
  for (let i = 0; i < p.count; i++) { p.setX(i, p.getX(i) * 0.965); p.setY(i, p.getY(i) * 0.965); }
  const ix = inner.getIndex()!;
  for (let k = 0; k < ix.count; k += 3) { const t = ix.getX(k + 1); ix.setX(k + 1, ix.getX(k + 2)); ix.setX(k + 2, t); }
  inner.computeVertexNormals();
  return { outer, inner };
}

/** Missile: ogive body, seeker window, mid-body wings and tail fins. Axis -z forward, length l. */
export function missileGeo(l: number, r: number) {
  const pts: THREE.Vector2[] = [];
  const nose = r * 4.2;
  for (let i = 0; i <= 12; i++) { const t = i / 12; pts.push(new THREE.Vector2(r * Math.sqrt(1 - (1 - t) * (1 - t)) + 0.0005, -l / 2 + nose * t)); }
  pts.push(new THREE.Vector2(r, l / 2 - 0.06), new THREE.Vector2(r * 0.84, l / 2), new THREE.Vector2(0.0005, l / 2));
  const body = new THREE.LatheGeometry(pts, 18);
  body.rotateX(Math.PI / 2); // profile runs tip (y = -l/2) → tail: tip ends up at -z (forward)
  const fins: THREE.BufferGeometry[] = [];
  const fin = (z: number, span: number, root: number, tip: number) => {
    for (let k = 0; k < 4; k++) {
      const s = new THREE.Shape();
      s.moveTo(0, 0); s.lineTo(root, 0); s.lineTo(root, span * 0.15); s.lineTo(root - tip * 0.3, span); s.lineTo(root - tip, span); s.lineTo(0, 0);
      const g = new THREE.ExtrudeGeometry(s, { depth: 0.008, bevelEnabled: false });
      g.translate(0, r * 0.9, -0.004);
      g.rotateY(-Math.PI / 2);
      g.rotateZ((k / 4) * Math.PI * 2 + Math.PI / 4);
      g.translate(0, 0, z);
      fins.push(g);
    }
  };
  fin(-l * 0.12, r * 1.6, l * 0.11, l * 0.05);
  fin(l * 0.36, r * 1.9, l * 0.12, l * 0.07);
  return { body, fins: mergeGeos(fins) };
}

/* ------------------------------------------------------------------------------------------ */
/* assembly                                                                                     */
/* ------------------------------------------------------------------------------------------ */
export function buildJet(spec: AircraftSpec, liveryIdx: number, withLights: boolean, res: number, physical: boolean): AircraftVisual {
  const J = jetGeo(spec);
  const { bp, z0, body: B } = J;
  const lv: Livery = spec.liveries[liveryIdx % spec.liveries.length];
  const skin: SkinSet = jetSkin(spec, J, lv, res, physical);
  const sp = planSpans(J);
  const detail = withLights; // the player's aircraft gets the cockpit interior and formation lights
  const root = new THREE.Group();
  const body = new THREE.Group();
  root.add(body);
  const add = (g: THREE.BufferGeometry, m: THREE.Material, parent: THREE.Object3D = body, shadow = true) => {
    const o = new THREE.Mesh(g, m); o.castShadow = shadow; o.receiveShadow = true; parent.add(o); return o;
  };
  const { paint, wingPaint, finPaint, stabPaint, plain, plainBelly, metal, dark, duct, glass, glassRefl, heat, liner, frame, glow } = skin.mats;

  // ---- fuselage (kept indexed: it is excluded from the static merge)
  add(B.geo, paint).userData.keep = true;

  // ---- canopy (two layers: tinted glass + reflective coating), sill frame, cockpit tub
  const cg = canopyGeo(J);
  const canopy = new THREE.Mesh(cg.g, glass); canopy.renderOrder = 3; body.add(canopy);
  const refl = new THREE.Mesh(canopyGeo(J, 0.004).g, glassRefl); refl.renderOrder = 4; body.add(refl);
  {
    // sill frames along both rails
    const C = bp.canopy;
    for (const sd of [-1, 1]) {
      const pts: THREE.Vector3[] = [];
      for (let i = 0; i <= 24; i++) { const d = C.d0 + 0.05 + ((C.d1 - C.d0 - 0.1) * i) / 24; const r = cg.rail(d); pts.push(new THREE.Vector3(sd * (r.w - 0.005), r.y + 0.012, z0 + d)); }
      add(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 40, 0.022, 5, false), frame);
    }
    for (const bd of C.bow ?? []) {
      const pts: THREE.Vector3[] = [];
      const r = cg.rail(bd), top = cg.hf(bd);
      for (let i = 0; i <= 18; i++) {
        const a = (i / 18 - 0.5) * Math.PI, s = Math.sin(a), c = Math.cos(a);
        pts.push(new THREE.Vector3(Math.sign(s) * Math.pow(Math.abs(s), 2 / 2.35) * (r.w + 0.01), r.y + Math.pow(Math.abs(c), 2 / 2.35) * (top - r.y + 0.012), z0 + bd));
      }
      add(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 30, 0.035, 6, false), frame);
    }
  }
  const pilot = buildCockpit(J, spec, skin, body, detail);

  // ---- intakes
  const kv = 0.98 / (2 * B.H);
  const projectBodyUV = (g: THREE.BufferGeometry, sd: number) => {
    const p = g.getAttribute('position'), uv = g.getAttribute('uv');
    for (let i = 0; i < p.count; i++) {
      const d = p.getZ(i) - z0, ch = B.pAt(d, 3);
      const s = B.sAt(d, 3) + Math.max(0, ch[1] - p.getY(i)) + Math.max(0, Math.abs(p.getX(i)) - ch[0]) * 0.3;
      uv.setXY(i, d / B.L, sd > 0 ? 0.5 - s * kv : 0.5 + s * kv);
    }
    uv.needsUpdate = true;
  };
  for (const sd of [-1, 1]) {
    const dsh = ductShell(bp.intake.secs, 0.05, z0, sd, bp.intake.innerLen);
    // the intake walls take the fuselage skin (projected onto the body atlas below the chine)
    projectBodyUV(dsh.outer, sd); projectBodyUV(dsh.lip, sd);
    add(dsh.outer, paint);
    add(dsh.lip, paint);
    add(dsh.inner, duct, body, false);
    add(dsh.face, dark, body, false);
    const bm = bp.intake.bump;
    if (bm) {
      const s = new THREE.Mesh(new THREE.SphereGeometry(1, 20, 14), plain);
      s.scale.set(...bm.s); s.position.set(sd * bm.x, bm.y, z0 + bm.d); body.add(s);
    }
  }

  // ---- wings with flaperons, ailerons and leading-edge flaps
  const W = bp.wing;
  const wingL = new THREE.Group(), wingR = new THREE.Group();
  body.add(wingL, wingR);
  const ailerons: Hinged[] = [], flaps: Hinged[] = [], elevators: Hinged[] = [], rudders: Hinged[] = [], airbrakes: Hinged[] = [];
  const wingPlace = (sd: number) => (x: number, y: number, d: number) => new THREE.Vector3(sd * x, y, z0 + d);
  for (const sd of [-1, 1]) {
    const grp = sd < 0 ? wingL : wingR;
    const pl = wingPlace(sd);
    const o = { z0, nc: 18, uvSpan: sp.wing };
    const lef = W.lef ?? 0;
    // fixed box between the LE flap and the hinge line, full span
    add(planformPiece(W.st, 0, 1, lef, W.hinge, { ...o, ns: 14, capRoot: false }, pl), wingPaint, grp);
    // LE flap (animated with flaps)
    if (lef > 0) {
      const a = (u: number) => { const w = wingAt(W.st, u); return pl(w.x, w.y, w.dLE + lef * (w.dTE - w.dLE)); };
      flaps.push(hinge(planformPiece(W.st, 0.1, 1, 0, lef, { ...o, nc: 6, ns: 10, capRoot: true }, pl), a(1), a(0.1), wingPaint, sd, 12 * DEG, grp));
      add(planformPiece(W.st, 0, 0.1, 0, lef, { ...o, nc: 6, ns: 2, capRoot: false, capTip: true }, pl), wingPaint, grp);
    }
    // TE pieces: root stub, flaperon, gap stub, aileron, tip
    const te = (u0: number, u1: number) => planformPiece(W.st, u0, u1, W.hinge, 1, { ...o, nc: 8, ns: Math.max(2, Math.ceil((u1 - u0) * 10)), capRoot: true }, pl);
    const hp = (u: number) => { const w = wingAt(W.st, u); return pl(w.x, w.y, w.dLE + W.hinge * (w.dTE - w.dLE)); };
    add(te(0, W.flap[0]), wingPaint, grp);
    flaps.push(hinge(te(W.flap[0], W.flap[1]), hp(W.flap[0]), hp(W.flap[1]), wingPaint, sd, 30 * DEG, grp));
    if (W.ail[0] > W.flap[1] + 0.005) add(te(W.flap[1], W.ail[0]), wingPaint, grp);
    ailerons.push(hinge(te(W.ail[0], W.ail[1]), hp(W.ail[0]), hp(W.ail[1]), wingPaint, sd, 22 * DEG, grp));
    add(te(W.ail[1], 1), wingPaint, grp);
  }

  // ---- all-moving stabilators
  const tail = new THREE.Group();
  body.add(tail);
  for (const sd of [-1, 1]) {
    const pl = wingPlace(sd);
    const S = bp.stab;
    const piv = (u: number) => { const w = wingAt(S.st, u); return pl(w.x, w.y, w.dLE + S.pivot * (w.dTE - w.dLE)); };
    elevators.push(hinge(planformPiece(S.st, 0, 1, 0, 1, { z0, ns: 8, nc: 14, capRoot: true, uvSpan: sp.stab }, pl), piv(0), piv(1), stabPaint, sd, 24 * DEG, tail));
  }

  // ---- canted twin fins with rudders (rudders splay outward as the speed brake)
  for (const F of bp.fins) {
    const sd = Math.sign(F.root.x);
    const tipLE = F.dLE + F.h * Math.tan(F.sweep * DEG);
    const st: WingStation[] = [
      { x: -0.25, dLE: F.dLE - 0.25 * Math.tan(F.sweep * DEG), dTE: F.dLE + F.chord + 0.04, y: 0, t: F.t },
      { x: F.h, dLE: tipLE, dTE: tipLE + F.tipChord, y: 0, t: F.t * 0.8 },
    ];
    const ca = Math.cos(F.cant * DEG), sa = Math.sin(F.cant * DEG);
    // fin local: span h → up the canted fin, thickness → across it
    const place = (h: number, th: number, d: number) => new THREE.Vector3(F.root.x + h * sa + th * ca, F.root.y + h * ca - th * sa, z0 + d);
    const o = { z0, nc: 14, uvSpan: sp.fin };
    const hingeC = 0.72;
    const u0 = (F.rud[0] * F.h + 0.25) / (F.h + 0.25), u1 = (F.rud[1] * F.h + 0.25) / (F.h + 0.25);
    add(planformPiece(st, 0, 1, 0, hingeC, { ...o, ns: 10, capRoot: false }, place), finPaint, tail);
    add(planformPiece(st, 0, u0, hingeC, 1, { ...o, nc: 6, ns: 2, capRoot: false }, place), finPaint, tail);
    add(planformPiece(st, u1, 1, hingeC, 1, { ...o, nc: 6, ns: 4 }, place), finPaint, tail);
    const hp = (u: number) => { const w = wingAt(st, u); return place(w.x, 0, w.dLE + hingeC * (w.dTE - w.dLE)); };
    // speed brake pivot (same hinge line) holding the rudder pivot: deflections add up
    const brake = pivotOnly(hp(u0), hp(u1), -sd, 32 * DEG, tail);
    const rud = hinge(planformPiece(st, u0, u1, hingeC, 1, { ...o, nc: 6, ns: 5, capRoot: true }, place), hp(u0), hp(u1), finPaint, 1, 25 * DEG, tail);
    // re-parent the rudder under the brake flap: both pivots share the hinge line, so the rudder pivot is the identity there
    brake.flap.add(rud.pivot);
    rud.pivot.position.set(0, 0, 0); rud.pivot.quaternion.identity();
    airbrakes.push(brake); rudders.push(rud);
  }

  // ---- engine nozzles
  const flames: THREE.Mesh[] = [];
  const nozzles: THREE.Vector3[] = [];
  const tvc: THREE.Object3D[] = [];
  const flameUniforms = { uThr: { value: 0 }, uAB: { value: 0 }, uTime: { value: 0 } };
  const flameMat = new THREE.ShaderMaterial({ uniforms: flameUniforms, vertexShader: flameVS, fragmentShader: flameFS, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide });
  const N = bp.nozzle;
  if (N.kind === '2d') {
    for (const sd of [-1, 1]) {
      const grp = new THREE.Group(); grp.position.set(sd * N.x, N.y, z0 + N.d - 0.05);
      body.add(grp);
      const parts = nozzle2D(N.w, N.h, N.len);
      // flaps vector with pitch: they live in a group pivoting at the nozzle throat
      const vec = new THREE.Group(); vec.position.z = N.len * 0.25; grp.add(vec);
      parts.slice(0, 2).forEach((g) => { g.translate(0, 0, -N.len * 0.25); const m = new THREE.Mesh(g, heat); m.castShadow = true; vec.add(m); });
      parts.slice(2).forEach((g) => { const m = new THREE.Mesh(g, heat); m.castShadow = true; grp.add(m); });
      tvc.push(vec);
      // dark liner box + afterburner glow at the throat
      const lin = new THREE.Mesh(new THREE.BoxGeometry(N.w - 0.08, N.h - 0.08, N.len * 0.9), liner); lin.position.z = N.len * 0.45; grp.add(lin);
      const gl = new THREE.Mesh(new THREE.PlaneGeometry(N.w - 0.12, N.h - 0.14), glow.clone()); gl.position.z = N.len * 0.12; gl.name = 'nozzleGlow'; grp.add(gl);
      const fl = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.5, 9, 18, 8, true).translate(0, -4.5, 0), flameMat);
      fl.rotation.x = -Math.PI / 2; fl.scale.set(1.25, 1, 0.62); fl.position.set(sd * N.x, N.y, z0 + N.d + N.len * 0.95); fl.frustumCulled = false;
      body.add(fl); flames.push(fl);
      nozzles.push(new THREE.Vector3(sd * N.x, N.y, z0 + N.d + N.len));
    }
    // central stinger between the nozzles
    const st = new THREE.Mesh(new THREE.ConeGeometry(0.2, 1.0, 12), plain); st.rotation.x = Math.PI / 2; st.scale.set(1, 0.55, 1); st.position.set(0, 0.0, z0 + N.d + 0.45); body.add(st);
  } else {
    const nz = nozzleRound(N.r0, N.r1, N.len, N.petals);
    const grp = new THREE.Group(); grp.position.set(0, 0.02, z0 + N.d - 0.06); body.add(grp);
    const o = new THREE.Mesh(nz.outer, heat); o.castShadow = true; grp.add(o);
    grp.add(new THREE.Mesh(nz.inner, liner));
    // turbine face with flame-holder rings deep inside, and the burner glow
    const tf = new THREE.Mesh(new THREE.CircleGeometry(N.r0 * 0.9, 28), liner); tf.position.z = 0.1; grp.add(tf);
    const gl = new THREE.Mesh(new THREE.CircleGeometry(N.r0 * 0.82, 28), glow.clone()); gl.position.z = 0.14; gl.name = 'nozzleGlow'; grp.add(gl);
    const fl = new THREE.Mesh(new THREE.CylinderGeometry(0.2, N.r1 * 0.92, 9, 18, 8, true).translate(0, -4.5, 0), flameMat);
    fl.rotation.x = -Math.PI / 2; fl.position.set(0, 0.02, z0 + N.d + N.len * 0.9); fl.frustumCulled = false;
    body.add(fl); flames.push(fl);
    nozzles.push(new THREE.Vector3(0, 0.02, z0 + N.d + N.len));
    tvc.push(grp);
  }

  // ---- weapons: pylons + missiles under the wings
  const mg = missileGeo(3.65, 0.09);
  const mBody = skin.mats.missile, mFin = skin.mats.missileFin;
  for (const sd of [-1, 1]) {
    const grp = sd < 0 ? wingL : wingR;
    bp.pylons.forEach((py, k) => {
      const u = (py.x - W.st[0].x) / (W.st[W.st.length - 1].x - W.st[0].x);
      const w = wingAt(W.st, u);
      const ch = w.dTE - w.dLE, dm = w.dLE + ch * 0.45 + py.d;
      const yb = w.y - ch * w.t * 0.35;
      const pyl = new THREE.Mesh(new THREE.BoxGeometry(0.07, 0.22, Math.min(2.4, ch * 0.7)), plainBelly);
      pyl.position.set(sd * py.x, yb - 0.1, z0 + dm); grp.add(pyl);
      const rail = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.05, Math.min(2.2, ch * 0.6)), dark); rail.position.set(sd * py.x, yb - 0.22, z0 + dm); grp.add(rail);
      const ms = new THREE.Group();
      const b = new THREE.Mesh(mg.body, mBody); b.castShadow = true; ms.add(b);
      ms.add(new THREE.Mesh(mg.fins, mFin));
      ms.position.set(sd * py.x, yb - 0.34, z0 + dm - 0.2);
      ms.name = 'missile';
      ms.userData.slot = k * 2 + (sd > 0 ? 1 : 0);
      grp.add(ms);
    });
  }

  // ---- antennas, probes, formation lights, arresting hook
  const det = new THREE.Group(); body.add(det);
  for (const [x, y, d, hgt, along, lean] of bp.antennas) {
    const s = new THREE.Shape();
    s.moveTo(0, 0); s.lineTo(along, 0); s.lineTo(along * 0.62 + lean * hgt, hgt * Math.sign(y || 1)); s.lineTo(along * 0.28 + lean * hgt, hgt * Math.sign(y || 1)); s.lineTo(0, 0);
    const g = new THREE.ExtrudeGeometry(s, { depth: 0.018, bevelEnabled: false }); g.translate(0, 0, -0.009); g.rotateY(-Math.PI / 2);
    const m = new THREE.Mesh(g, dark); m.position.set(x, y, z0 + d); det.add(m);
  }
  // AoA / pitot probes on the nose sides
  for (const sd of [-1, 1]) {
    const pd = bp.canopy.d0 - 0.9;
    const p = B.pAt(pd, 3);
    const pr = new THREE.Mesh(new THREE.CylinderGeometry(0.008, 0.014, 0.32, 6), metal);
    pr.rotation.x = Math.PI / 2; pr.rotation.y = sd * 0.25; pr.position.set(sd * (p[0] * 0.82), p[1] + 0.06, z0 + pd - 0.1); det.add(pr);
  }
  const formation: THREE.Mesh[] = [];
  if (detail) for (const [x, y, d, l] of bp.formation) for (const sd of [-1, 1]) {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(l, 0.045), skin.mats.formation);
    m.position.set(sd * (B.halfWidth(d) + 0.004 > x ? Math.min(B.halfWidth(d) + 0.006, x + 0.3) : x), y, z0 + d);
    m.rotation.y = sd * Math.PI / 2;
    det.add(m); formation.push(m);
  }
  // fin-tip formation strips
  if (detail) for (const F of bp.fins) {
    const ca = Math.cos(F.cant * DEG), sa = Math.sin(F.cant * DEG);
    const tipLE = F.dLE + F.h * Math.tan(F.sweep * DEG);
    const m = new THREE.Mesh(new THREE.PlaneGeometry(F.tipChord * 0.5, 0.04), skin.mats.formation);
    const sd = Math.sign(F.root.x);
    m.position.set(F.root.x + (F.h - 0.25) * sa + sd * 0.03 * ca, F.root.y + (F.h - 0.25) * ca, z0 + tipLE + F.tipChord * 0.35);
    m.rotation.y = sd * Math.PI / 2; m.rotation.x = -sd * F.cant * DEG * 0;
    tail.add(m); formation.push(m);
  }
  let hookObj: THREE.Object3D | null = null;
  if (spec.hook && bp.hookD) {
    const yb = B.lowerY(bp.hookD, 0);
    const h = new THREE.Group(); h.position.set(0, yb + 0.06, z0 + bp.hookD);
    const arm = new THREE.Mesh(new THREE.BoxGeometry(0.07, 0.06, 1.5).translate(0, 0, 0.75), metal);
    const shoe = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.08, 0.2).translate(0, -0.02, 1.5), dark);
    h.add(arm, shoe);
    body.add(h); hookObj = h;
  }

  // ---- landing gear (bay doors seat on the local belly height at each leg)
  // static parts that share a material become one draw call each (before the gear adds animated wells)
  for (const g of [body, wingL, wingR, tail, det]) mergeStatic(g);
  const gearMats = {
    strut: skin.mats.gear, chrome: skin.mats.chrome, dark, tyre: skin.mats.tyre,
    hub: skin.mats.hub, door: plainBelly, well: skin.mats.well, pant: plainBelly,
  };
  const gear = spec.gear.map((gd) => buildGearLeg(spec, gd, gearMats, body, (z: number) => B.lowerY(z - z0, Math.abs(gd.p[0]) * 0.9)));

  // ---- nav lights (wing tips, tail) + optional landing light
  const tipW = wingAt(W.st, 1);
  const tipL = new THREE.Vector3(-tipW.x, tipW.y, z0 + (tipW.dLE + tipW.dTE) / 2), tipR = tipL.clone(); tipR.x = tipW.x;
  const tailP = new THREE.Vector3(0, 0.1, z0 + bp.L + 0.2);
  const navG = new THREE.BufferGeometry();
  navG.setAttribute('position', new THREE.Float32BufferAttribute([tipL.x - 0.05, tipL.y, tipL.z, tipR.x + 0.05, tipR.y, tipR.z, tailP.x, tailP.y, tailP.z, tipL.x, tipL.y, tipL.z + 0.3, tipR.x, tipR.y, tipR.z + 0.3, 0, B.lowerY(bp.L * 0.5, 0) - 0.05, z0 + bp.L * 0.5], 3));
  navG.setAttribute('color', new THREE.Float32BufferAttribute(new Array(18).fill(0), 3));
  const nav = new THREE.Points(navG, new THREE.PointsMaterial({ size: 9, sizeAttenuation: false, map: GLOW, vertexColors: true, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false }));
  nav.frustumCulled = false;
  body.add(nav);
  let landingLight: THREE.SpotLight | null = null;
  if (withLights) {
    landingLight = new THREE.SpotLight(0xfff4e0, 0, 900, 0.32, 0.5, 1.2);
    const ng = spec.gear.find((g) => g.nose);
    landingLight.position.set(0, (ng?.p[1] ?? -1) + 0.6, (ng?.p[2] ?? -4) - 0.2);
    landingLight.target.position.set(0, -spec.geom.length * 0.6, -spec.geom.length * 3);
    body.add(landingLight, landingLight.target);
  }

  return {
    root, body, ailerons, flaps, elevators, rudders, airbrakes, props: [], flames, nozzles, gear, nav, landingLight,
    wingL, wingR, tail, tipL, tipR, paint, canopy, radius: Math.max(spec.geom.length, spec.geom.wing.span) / 2, flameUniforms,
    tvc, hook: hookObj, pilot, formation,
  };
}

/** A hinge line without its own mesh (a parent pivot that other hinged parts ride on). */
function pivotOnly(a: THREE.Vector3, b: THREE.Vector3, sign: number, max: number, parent: THREE.Object3D): Hinged {
  const pivot = new THREE.Object3D();
  pivot.position.copy(a);
  pivot.quaternion.setFromUnitVectors(new THREE.Vector3(1, 0, 0), b.clone().sub(a).normalize());
  const flap = new THREE.Object3D();
  pivot.add(flap);
  parent.add(pivot);
  return { pivot, flap, sign, max };
}

/** Cockpit visible through the canopy: tub, coaming, panoramic display, HUD glass, ejection seat and pilot. */
function buildCockpit(J: JetGeo, spec: AircraftSpec, skin: SkinSet, body: THREE.Object3D, detail: boolean): THREE.Object3D {
  const { bp, z0, body: B } = J;
  const C = bp.canopy;
  const eye = new THREE.Vector3(...spec.eye);
  const dEye = eye.z - z0;
  const grp = new THREE.Group();
  const M = skin.mats;
  // tub: a dark shell just below the rails from the windscreen to behind the seat
  const d0 = C.d0 + 0.35, d1 = Math.min(C.d1 - 0.1, dEye + 1.0);
  const cw = monotone(C.w.map((p) => p[0]), C.w.map((p) => p[1]));
  const pts: number[] = [], idx: number[] = [];
  const NL = 10, NA = 10;
  for (let j = 0; j <= NL; j++) {
    const d = d0 + ((d1 - d0) * j) / NL;
    const w = Math.max(0.15, Math.min(0.46, cw(Math.min(C.d1, Math.max(C.d0, d))) - 0.03));
    const yr = B.upperY(d, w) - 0.02;
    for (let i = 0; i <= NA; i++) {
      const a = (i / NA) * Math.PI;
      pts.push(-Math.cos(a) * w * 0.98, yr - Math.sin(a) * 0.55, z0 + d);
    }
  }
  for (let j = 0; j < NL; j++) for (let i = 0; i < NA; i++) { const a = j * (NA + 1) + i, b = a + 1, c = a + NA + 1, e = c + 1; idx.push(a, c, b, b, c, e); }
  const tub = new THREE.BufferGeometry(); tub.setAttribute('position', new THREE.Float32BufferAttribute(pts, 3)); tub.setIndex(idx); tub.computeVertexNormals();
  grp.add(new THREE.Mesh(tub, M.cockpit));
  // coaming + panoramic display
  const pz = z0 + dEye - 0.78;
  const coam = new THREE.Mesh(new THREE.BoxGeometry(0.84, 0.1, 0.42), M.cockpit); coam.position.set(0, eye.y - 0.2, pz - 0.05);
  const disp = new THREE.Mesh(new THREE.PlaneGeometry(0.74, 0.24), M.display); disp.position.set(0, eye.y - 0.38, pz + 0.18); disp.rotation.x = -0.35;
  const hud = new THREE.Mesh(new THREE.PlaneGeometry(0.16, 0.16), M.hudGlass); hud.position.set(0, eye.y - 0.05, pz + 0.02); hud.rotation.x = -0.45;
  if (detail) grp.add(coam, disp, hud);
  // ejection seat
  const seat = new THREE.Group();
  const bucket = new THREE.Mesh(new THREE.BoxGeometry(0.5, 0.18, 0.5), M.seat); bucket.position.set(0, -0.62, 0.12);
  const back = new THREE.Mesh(new THREE.BoxGeometry(0.52, 0.85, 0.16), M.seat); back.position.set(0, -0.2, 0.36); back.rotation.x = -0.28;
  const head = new THREE.Mesh(new THREE.BoxGeometry(0.34, 0.3, 0.2), M.seat); head.position.set(0, 0.2, 0.5); head.rotation.x = -0.28;
  const handle = new THREE.Mesh(new THREE.TorusGeometry(0.06, 0.012, 6, 12), M.handle); handle.position.set(0, -0.5, -0.12); handle.rotation.x = Math.PI / 2;
  seat.add(bucket, back, head, handle);
  seat.position.set(0, eye.y, z0 + dEye);
  grp.add(seat);
  const pilot = buildPilot(M, eye.y, z0 + dEye);
  grp.add(pilot);
  mergeStatic(grp);
  body.add(grp);
  return pilot;
}

/** Pilot figure (helmet, visor, mask, torso) seated with the eye at (0, eyeY, eyeZ). */
export function buildPilot(M: { helmet: THREE.Material; visor: THREE.Material; suit: THREE.Material; suitDark: THREE.Material }, eyeY: number, eyeZ: number): THREE.Group {
  const pilot = new THREE.Group(); pilot.name = 'pilot';
  const helmet = new THREE.Mesh(new THREE.SphereGeometry(0.15, 18, 14), M.helmet); helmet.position.set(0, 0.02, 0.05); helmet.scale.set(1, 1.05, 1.12);
  const visor = new THREE.Mesh(new THREE.SphereGeometry(0.155, 18, 10, -Math.PI * 0.42, Math.PI * 0.84, Math.PI * 0.3, Math.PI * 0.3), M.visor); visor.rotation.y = Math.PI; visor.position.copy(helmet.position); visor.scale.copy(helmet.scale);
  const mask = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.07, 0.12, 10), M.suitDark); mask.rotation.x = Math.PI / 2 + 0.4; mask.position.set(0, -0.09, -0.1);
  const torso = new THREE.Mesh(new THREE.CapsuleGeometry(0.17, 0.32, 4, 10), M.suit); torso.position.set(0, -0.42, 0.14); torso.scale.set(1.25, 1, 0.8);
  const vest = new THREE.Mesh(new THREE.CapsuleGeometry(0.175, 0.2, 4, 10), M.suitDark); vest.position.set(0, -0.36, 0.12); vest.scale.set(1.28, 1, 0.84);
  pilot.add(helmet, visor, mask, torso, vest);
  pilot.position.set(0, eyeY - 0.02, eyeZ + 0.02);
  return pilot;
}
