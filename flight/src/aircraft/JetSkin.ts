import * as THREE from 'three';
import type { AircraftSpec, Livery } from './specs';
import type { JetBlueprint } from './Jet';
import type { LoftResult, WingStation } from './Loft';

/**
 * Procedural skins for the detailed fighters: albedo with counter-shading, camouflage, low-visibility
 * markings and stencils; a height field (recessed panel lines, fastener rows, raised gap tape)
 * converted to a normal map; and an ORM map (R = ambient occlusion in seams, G = roughness varying per
 * panel, B = metalness) so reflections break up the way they do on a real airframe.
 * Panel layouts are cached per aircraft type, colour textures per livery; materials are created per
 * aircraft so one airframe can be tinted without touching another.
 */
export interface SkinSet {
  mats: {
    paint: THREE.MeshStandardMaterial; wingPaint: THREE.MeshStandardMaterial; finPaint: THREE.MeshStandardMaterial; stabPaint: THREE.MeshStandardMaterial;
    plain: THREE.MeshStandardMaterial; plainBelly: THREE.MeshStandardMaterial;
    glass: THREE.Material; glassRefl: THREE.Material; heat: THREE.Material; liner: THREE.Material; glow: THREE.MeshBasicMaterial;
    metal: THREE.Material; dark: THREE.Material; duct: THREE.Material; frame: THREE.Material;
    missile: THREE.Material; missileFin: THREE.Material; formation: THREE.MeshBasicMaterial;
    gear: THREE.Material; chrome: THREE.Material; tyre: THREE.Material; hub: THREE.Material; well: THREE.Material;
    cockpit: THREE.Material; display: THREE.Material; hudGlass: THREE.Material; seat: THREE.Material; handle: THREE.Material;
    helmet: THREE.Material; visor: THREE.Material; suit: THREE.Material; suitDark: THREE.Material;
  };
}

type G2 = CanvasRenderingContext2D;
interface JetGeoLike { body: LoftResult; bp: JetBlueprint; z0: number }

const hex = (n: number) => '#' + n.toString(16).padStart(6, '0');
const shade = (n: number, k: number) => {
  const c = new THREE.Color(n);
  c.r = Math.min(1, c.r * k); c.g = Math.min(1, c.g * k); c.b = Math.min(1, c.b * k);
  return '#' + c.getHexString();
};
function rng(seed: number) { let s = seed >>> 0; return () => { s = (s + 0x6d2b79f5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const canvas = (w: number, h: number) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; };
/** 2D context for canvases that are read back pixel by pixel */
const readCtx = (c: HTMLCanvasElement) => c.getContext('2d', { willReadFrequently: true })!;
/** Panel-line mask for the colour maps: white where the skin is flat, darker in grooves (multiply). */
const maskCache = new WeakMap<HTMLCanvasElement, HTMLCanvasElement>();
function grooveMask(height: HTMLCanvasElement) {
  const hit = maskCache.get(height);
  if (hit) return hit;
  const W = height.width, H = height.height;
  const id = readCtx(height).getImageData(0, 0, W, H);
  const d = id.data;
  for (let i = 0; i < d.length; i += 4) {
    const h = d[i] / 255;
    const v = h < 0.5 ? 255 * (1 - (0.5 - h) * 2 * 0.85) : 255;
    d[i] = d[i + 1] = d[i + 2] = v; d[i + 3] = 255;
  }
  const c = canvas(W, H);
  c.getContext('2d')!.putImageData(id, 0, 0);
  maskCache.set(height, c);
  return c;
}
const isCamo = (lv: Livery) => /카모|camo/i.test(lv.name);
const isDesert = (lv: Livery) => /사막|desert/i.test(lv.name);
const bellyCol = (lv: Livery) => shade(lv.base, isDesert(lv) ? 1.18 : 1.14);

function heightToNormal(src: HTMLCanvasElement, strength: number): THREE.Texture {
  const W = src.width, H = src.height;
  const d = readCtx(src).getImageData(0, 0, W, H).data;
  const out = new ImageData(W, H);
  const o = out.data;
  const at = (x: number, y: number) => d[(y * W + x) * 4] / 255;
  for (let y = 0; y < H; y++) {
    const ym = y > 0 ? y - 1 : y, yp = y < H - 1 ? y + 1 : y;
    for (let x = 0; x < W; x++) {
      const xm = x > 0 ? x - 1 : x, xp = x < W - 1 ? x + 1 : x;
      const dx = (at(xp, y) - at(xm, y)) * strength, dy = (at(x, yp) - at(x, ym)) * strength;
      const l = Math.sqrt(dx * dx + dy * dy + 1);
      const k = (y * W + x) * 4;
      // canvas y grows downward while texture v grows upward: +dy in canvas is -dv
      o[k] = (-dx / l * 0.5 + 0.5) * 255; o[k + 1] = (dy / l * 0.5 + 0.5) * 255; o[k + 2] = (1 / l * 0.5 + 0.5) * 255; o[k + 3] = 255;
    }
  }
  const c = canvas(W, H);
  c.getContext('2d')!.putImageData(out, 0, 0);
  const t = new THREE.CanvasTexture(c);
  t.anisotropy = 8;
  t.colorSpace = THREE.NoColorSpace;
  return t;
}

/** ORM from a height field: AO darkens grooves, roughness varies per panel, metalness from the livery (paint is mostly dielectric). */
function ormFromHeight(height: HTMLCanvasElement, lv: Livery, seed: number): THREE.Texture {
  const W = height.width, H = height.height;
  const hd = readCtx(height).getImageData(0, 0, W, H).data;
  // roughness variation: a coarse random panel field, blurred by bilinear upsampling
  const GW = 48, GH = 24, rnd = rng(seed);
  const grid = new Float32Array(GW * GH).map(() => (rnd() - 0.5) * 0.16);
  const out = new ImageData(W, H), o = out.data;
  const rough = lv.rough, metal = Math.min(0.32, lv.metal * 0.4);
  for (let y = 0; y < H; y++) {
    const gy = (y / H) * (GH - 1), y0 = Math.floor(gy), fy = gy - y0, y1 = Math.min(GH - 1, y0 + 1);
    for (let x = 0; x < W; x++) {
      const gx = (x / W) * (GW - 1), x0 = Math.floor(gx), fx = gx - x0, x1 = Math.min(GW - 1, x0 + 1);
      const v = (grid[y0 * GW + x0] * (1 - fx) + grid[y0 * GW + x1] * fx) * (1 - fy) + (grid[y1 * GW + x0] * (1 - fx) + grid[y1 * GW + x1] * fx) * fy;
      const k = (y * W + x) * 4;
      const h = hd[k] / 255;
      const groove = Math.max(0, 0.5 - h) * 2; // 0 flat .. 1 deepest groove
      o[k] = 255 * (1 - groove * 0.55);
      o[k + 1] = 255 * Math.min(1, Math.max(0.05, rough + v + groove * 0.25));
      o[k + 2] = 255 * metal;
      o[k + 3] = 255;
    }
  }
  const c = canvas(W, H);
  c.getContext('2d')!.putImageData(out, 0, 0);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.NoColorSpace;
  t.anisotropy = 4;
  return t;
}

/* ------------------------------------------------------------------------------------------ */
/* fuselage                                                                                     */
/* ------------------------------------------------------------------------------------------ */

/** Canvas mapping for the lofted body: (d along the body, s arc length from the top centreline, side). */
class BodyMap {
  k: number;
  constructor(public W: number, public H: number, public L: number, public Hm: number) { this.k = 0.98 / (2 * Hm); }
  X(d: number) { return (d / this.L) * this.W; }
  Y(s: number, side: number) { return (0.5 + side * s * this.k) * this.H; }
  pxD(m: number) { return (m / this.L) * this.W; }
  pxS(m: number) { return m * this.k * this.H; }
  /** run `f` in a metre frame centred at (d, s) on `side`; +x reads toward the viewer's right, +y downward, as seen from outside */
  local(g: G2, d: number, s: number, side: number, f: () => void) {
    g.save();
    g.translate(this.X(d), this.Y(s, side));
    // right side (+x body): viewer's right is toward the nose (-d) and down the side is +s; left side: right is +d, canvas is upside down
    g.scale((side > 0 ? -1 : 1) * this.pxD(1), (side > 0 ? 1 : -1) * this.pxS(1));
    f();
    g.restore();
  }
}
const both = (f: (side: number) => void) => { f(1); f(-1); };

interface BodyLayout { height: HTMLCanvasElement; normal: THREE.Texture; tape: [number, number, number, number][] }
const bodyLayoutCache = new Map<string, BodyLayout>();

function bodyLayout(spec: AircraftSpec, J: JetGeoLike, W: number, H: number): BodyLayout {
  const key = `${spec.id}:${W}`;
  const hit = bodyLayoutCache.get(key);
  if (hit) return hit;
  const B = J.body, bp = J.bp;
  const M = new BodyMap(W, H, B.L, B.H);
  const hc = canvas(W, H);
  const h = readCtx(hc);
  h.fillStyle = '#808080'; h.fillRect(0, 0, W, H);
  const lw = Math.max(1.1, W / 1150);
  const groove = (path: () => void, width = lw) => { path(); h.strokeStyle = '#363636'; h.lineWidth = width; h.stroke(); };
  const rnd = rng(spec.id.length * 977 + 13);
  const sCh = (d: number) => B.sAt(d, 3); // arc length to the chine
  const sBot = (d: number) => B.sAt(d, 10);
  const L = B.L;
  const cd0 = bp.canopy.d0, cd1 = bp.canopy.d1;
  const dr = cd0 - 0.55; // radome joint
  // circumferential frames: upper half (deck → chine) and lower half (chine → belly), staggered
  const frames: number[] = [];
  for (let d = dr + 0.5; d < L - 0.4; d += 0.55 + rnd() * 0.45) frames.push(d);
  for (const d of frames) both((sd) => {
    const top = d > cd0 - 0.2 && d < cd1 + 0.1 ? 0.5 : 0;
    if (rnd() < 0.8) groove(() => { h.beginPath(); h.moveTo(M.X(d), M.Y(top, sd)); h.lineTo(M.X(d), M.Y(sCh(d) - 0.03, sd)); });
    const d2 = d + (rnd() - 0.5) * 0.3;
    if (rnd() < 0.85) groove(() => { h.beginPath(); h.moveTo(M.X(d2), M.Y(sCh(d2) + 0.04, sd)); h.lineTo(M.X(d2), M.Y(sBot(d2), sd)); });
  });
  both((sd) => groove(() => { h.beginPath(); h.moveTo(M.X(dr), M.Y(0, sd)); h.lineTo(M.X(dr), M.Y(sBot(dr), sd)); }, lw * 1.6));
  // longitudinal seams following the chine, the spine and the belly
  const longi = (f: (d: number) => number, d0: number, d1: number) => both((sd) => groove(() => {
    h.beginPath();
    let first = true;
    for (let d = d0; d <= d1; d += 0.08) { const x = M.X(d), y = M.Y(f(d), sd); if (first) h.moveTo(x, y); else h.lineTo(x, y); first = false; }
  }));
  longi((d) => sCh(d) - 0.16, dr, L - 0.4);
  longi((d) => sCh(d) + 0.12, dr, L - 0.4);
  longi(() => 0.3, cd1 + 0.15, L - 0.6);
  longi((d) => sBot(d) - 0.35, dr + 0.4, L - 0.6);
  // access panels with rounded corners
  for (let i = 0; i < 52; i++) {
    const d = dr + 0.3 + rnd() * (L - dr - 1.2);
    const lo = rnd() < 0.5;
    const s = lo ? sCh(d) + 0.18 + rnd() * Math.max(0.1, sBot(d) - sCh(d) - 0.6) : 0.15 + rnd() * Math.max(0.1, sCh(d) - 0.45);
    if (d > cd0 - 0.2 && d < cd1 && s < 0.62) continue;
    const w = 0.18 + rnd() * 0.5, hh = 0.12 + rnd() * 0.32;
    both((sd) => groove(() => {
      const x0 = M.X(d), y0 = M.Y(s, sd), x1 = M.X(d + w), y1 = M.Y(s + hh, sd), r = M.pxS(0.035);
      const ya = Math.min(y0, y1), yb = Math.max(y0, y1);
      h.beginPath();
      h.moveTo(x0 + r, ya); h.lineTo(x1 - r, ya); h.quadraticCurveTo(x1, ya, x1, ya + r); h.lineTo(x1, yb - r); h.quadraticCurveTo(x1, yb, x1 - r, yb);
      h.lineTo(x0 + r, yb); h.quadraticCurveTo(x0, yb, x0, yb - r); h.lineTo(x0, ya + r); h.quadraticCurveTo(x0, ya, x0 + r, ya); h.closePath();
    }, lw * 0.9));
  }
  // weapons-bay and gear doors with saw-tooth fore/aft edges on the belly
  const saw = (d0: number, d1: number, s0: number, s1: number, n: number) => both((sd) => groove(() => {
    const amp = Math.min(0.25, (d1 - d0) * 0.08);
    h.beginPath();
    h.moveTo(M.X(d0), M.Y(s0, sd));
    for (let i = 1; i <= n * 2; i++) h.lineTo(M.X(d0 + (i % 2 ? amp : 0)), M.Y(s0 + ((s1 - s0) * i) / (n * 2), sd));
    h.lineTo(M.X(d1), M.Y(s1, sd));
    for (let i = n * 2 - 1; i >= 0; i--) h.lineTo(M.X(d1 - (i % 2 ? amp : 0)), M.Y(s0 + ((s1 - s0) * i) / (n * 2), sd));
    h.closePath();
  }, lw * 1.25));
  const bay0 = bp.intake.secs[0].d + 1.3, bay1 = Math.min(bp.wing.st[0].dTE - 2.2, bay0 + 4.4);
  const sb = (d: number) => sBot(d);
  saw(bay0, bay1, sb((bay0 + bay1) / 2) - 0.85, sb((bay0 + bay1) / 2) - 0.06, 3);
  const ng = spec.gear.find((g) => g.nose);
  if (ng) { const d = ng.p[2] - J.z0; saw(d - 0.6, d + 0.8, sb(d) - 0.3, sb(d) - 0.02, 2); }
  for (const g of spec.gear.filter((q) => !q.nose && q.p[0] > 0)) { const d = g.p[2] - J.z0; saw(d - 0.9, d + 0.7, sb(d) - 0.95, sb(d) - 0.45, 2); }
  // gap tape: slightly raised, smoother strips along some seams
  const tape: [number, number, number, number][] = [];
  for (const d of frames.filter((_, i) => i % 3 === 1)) tape.push([d, 0.05, d, sCh(d) - 0.05]);
  h.strokeStyle = '#949494';
  for (const [d0, s0, d1, s1] of tape) both((sd) => { h.lineWidth = M.pxD(0.05); h.beginPath(); h.moveTo(M.X(d0), M.Y(s0, sd)); h.lineTo(M.X(d1), M.Y(s1, sd)); h.stroke(); });
  // fastener rows along the lower frames and the chine seam
  h.fillStyle = '#5a5a5a';
  const fs = lw * 1.15;
  for (const d of frames) both((sd) => { for (let s = sCh(d) + 0.06; s < sBot(d); s += 0.055) { h.fillRect(M.X(d) + 2.4 * lw, M.Y(s, sd) - fs / 2, fs, fs); h.fillRect(M.X(d) - 3.4 * lw, M.Y(s, sd) - fs / 2, fs, fs); } });
  for (let d = dr; d < L - 0.5; d += 0.05) both((sd) => h.fillRect(M.X(d), M.Y(sCh(d) - 0.16, sd) - lw * 2.6, fs, fs));
  const normal = heightToNormal(hc, W >= 2048 ? 2.6 : W >= 1024 ? 1.8 : 1.2);
  const out = { height: hc, normal, tape };
  bodyLayoutCache.set(key, out);
  return out;
}

function bodyAlbedo(spec: AircraftSpec, J: JetGeoLike, lv: Livery, W: number, H: number, lay: BodyLayout) {
  const B = J.body, bp = J.bp;
  const M = new BodyMap(W, H, B.L, B.H);
  const c = canvas(W, H);
  const g = c.getContext('2d')!;
  const sCh = (d: number) => B.sAt(d, 3), sBot = (d: number) => B.sAt(d, 10);
  const rnd = rng(lv.base ^ 0x5bd1e995);
  // counter-shading: base above, lighter belly below a soft wavy line just under the chine
  g.fillStyle = hex(lv.base); g.fillRect(0, 0, W, H);
  const belly = bellyCol(lv);
  const step = Math.max(2, W / 1024);
  for (let x = 0; x < W; x += step) {
    const d = (x / W) * B.L;
    both((sd) => {
      const s0 = sCh(d) + 0.12 + Math.sin(d * 1.7 + sd) * 0.05;
      const y0 = M.Y(s0, sd), y1 = M.Y(sBot(d) + 0.2, sd), ym = M.Y(s0 + 0.35, sd);
      const gr = g.createLinearGradient(0, y0, 0, ym);
      gr.addColorStop(0, hex(lv.base)); gr.addColorStop(1, belly);
      g.fillStyle = gr; g.fillRect(x, Math.min(y0, y1), step + 0.5, Math.abs(y1 - y0));
    });
  }
  if (isCamo(lv) || isDesert(lv)) {
    const camo = isCamo(lv);
    const cols = camo ? [shade(lv.base, 0.8), hex(lv.accent), shade(lv.stripe, 1.08)] : [hex(lv.accent), shade(lv.base, 0.88)];
    if (camo) {
      // digital pattern: clustered square pixels of ~9 cm
      const cell = M.pxD(0.09), cellS = M.pxS(0.09);
      for (let i = 0; i < 1500; i++) {
        const d = rnd() * B.L, sd = rnd() < 0.5 ? 1 : -1, s = rnd() * (sCh(d) + 0.15);
        g.fillStyle = cols[Math.floor(rnd() * cols.length)];
        const x = Math.round(M.X(d) / cell) * cell, y = Math.round(M.Y(s, sd) / cellS) * cellS;
        for (let k = 0; k < 6; k++) g.fillRect(x + Math.floor(rnd() * 4 - 2) * cell, y + Math.floor(rnd() * 4 - 2) * cellS, cell, cellS);
      }
    } else {
      for (let i = 0; i < 60; i++) {
        const d = rnd() * B.L, sd = rnd() < 0.5 ? 1 : -1, s = rnd() * (sCh(d) + 0.1);
        g.fillStyle = cols[i % cols.length];
        g.beginPath();
        const x = M.X(d), y = M.Y(s, sd), r = M.pxD(0.7);
        g.moveTo(x, y);
        for (let k = 0; k < 6; k++) g.lineTo(x + (rnd() - 0.3) * r * 2, y + (rnd() - 0.5) * r * 1.4);
        g.closePath(); g.fill();
      }
    }
  }
  // gentle large-scale tonal mottling (paint batches, touch-ups)
  for (let i = 0; i < 170; i++) {
    const x = rnd() * W, y = rnd() * H, r = W * (0.008 + rnd() * 0.035);
    const gr = g.createRadialGradient(x, y, 0, x, y, r);
    const a = 0.02 + rnd() * 0.035;
    gr.addColorStop(0, rnd() < 0.55 ? `rgba(0,0,0,${a})` : `rgba(255,255,255,${a * 0.8})`); gr.addColorStop(1, 'rgba(0,0,0,0)');
    g.fillStyle = gr; g.fillRect(x - r, y - r, r * 2, r * 2);
  }
  // radome a touch different, dark anti-glare panel ahead of the windscreen
  const dr = bp.canopy.d0 - 0.55;
  g.fillStyle = shade(lv.base, 0.92); g.globalAlpha = 0.5; g.fillRect(0, 0, M.X(dr), H); g.globalAlpha = 1;
  both((sd) => {
    g.fillStyle = 'rgba(26,28,31,0.72)';
    g.beginPath(); g.moveTo(M.X(dr + 0.25), M.Y(0, sd)); g.lineTo(M.X(bp.canopy.d0 + 0.08), M.Y(0, sd)); g.lineTo(M.X(bp.canopy.d0 + 0.08), M.Y(0.42, sd)); g.lineTo(M.X(dr + 0.75), M.Y(0.13, sd)); g.closePath(); g.fill();
  });
  // gap tape in a slightly lighter tone
  g.strokeStyle = shade(lv.base, 1.07); g.globalAlpha = 0.55;
  for (const [d0, s0, d1, s1] of lay.tape) both((sd) => { g.lineWidth = M.pxD(0.05); g.beginPath(); g.moveTo(M.X(d0), M.Y(s0, sd)); g.lineTo(M.X(d1), M.Y(s1, sd)); g.stroke(); });
  g.globalAlpha = 1;
  // panel lines read faintly in the colour too
  g.globalCompositeOperation = 'multiply';
  g.globalAlpha = 0.6;
  g.drawImage(grooveMask(lay.height), 0, 0);
  g.globalAlpha = 1;
  g.globalCompositeOperation = 'source-over';
  // walkway outline on the spine behind the canopy
  g.strokeStyle = 'rgba(25,27,30,0.5)'; g.lineWidth = Math.max(1, W / 1400);
  both((sd) => { const y0 = M.Y(0.04, sd), y1 = M.Y(0.38, sd); g.strokeRect(M.X(bp.canopy.d1 + 0.15), Math.min(y0, y1), M.pxD(1.6), Math.abs(y1 - y0)); });
  // markings (all fictional): low-vis roundel, nose number, rescue arrow, warning triangles, stencils
  const lowvis = lv.base > 0x606060 ? 'rgba(40,44,50,0.55)' : 'rgba(170,176,184,0.5)';
  const dIn = bp.intake.secs[0].d;
  both((sd) => M.local(g, dIn + 2.4, sCh(dIn + 2.4) + 0.42, sd, () => {
    const R = 0.27;
    g.strokeStyle = lowvis; g.lineWidth = R * 0.13; g.beginPath(); g.arc(0, 0, R, 0, Math.PI * 2); g.stroke();
    g.fillStyle = lowvis; g.beginPath();
    for (let k = 0; k < 10; k++) { const a = -Math.PI / 2 + (k * Math.PI) / 5, r = k % 2 ? R * 0.33 : R * 0.78; g.lineTo(Math.cos(a) * r, Math.sin(a) * r); }
    g.closePath(); g.fill();
  }));
  const text = (str: string, d: number, s: number, sd: number, size: number, color: string, weight = '700') => M.local(g, d, s, sd, () => {
    g.scale(0.01, 0.01);
    g.fillStyle = color; g.font = `${weight} ${Math.round(size * 100)}px Arial, Helvetica, sans-serif`; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.fillText(str, 0, 0);
  });
  const num = spec.id === 'specter' ? '07' : '214';
  both((sd) => text(num, bp.canopy.d0 - 0.35, sCh(bp.canopy.d0 - 0.35) + 0.17, sd, 0.22, lowvis));
  both((sd) => text('RESCUE', bp.canopy.d0 + 0.75, 0.66, sd, 0.045, 'rgba(165,45,32,0.75)'));
  both((sd) => text('DANGER  INTAKE', dIn + 0.45, sCh(dIn) + 0.12, sd, 0.04, 'rgba(170,38,28,0.75)'));
  both((sd) => M.local(g, bp.canopy.d0 + 0.35, 0.7, sd, () => {
    g.fillStyle = 'rgba(200,62,32,0.85)'; g.beginPath(); g.moveTo(0, -0.06); g.lineTo(0.065, 0.05); g.lineTo(-0.065, 0.05); g.closePath(); g.fill();
  }));
  // small stencil blocks that read as detail up close
  g.fillStyle = 'rgba(30,32,36,0.45)';
  for (let i = 0; i < 40; i++) {
    const d = 1 + rnd() * (B.L - 2), sd = rnd() < 0.5 ? 1 : -1, s = rnd() * sBot(d);
    for (let k = 0; k < 3; k++) g.fillRect(M.X(d), M.Y(s + k * 0.018, sd), M.pxD(0.07 + rnd() * 0.1), Math.max(1, M.pxS(0.008)));
  }
  // exhaust soot toward the tail and grime streaks trailing aft on the lower sides
  const gr = g.createLinearGradient(M.X(B.L - 2.4), 0, M.X(B.L), 0);
  gr.addColorStop(0, 'rgba(22,19,16,0)'); gr.addColorStop(1, 'rgba(22,19,16,0.32)');
  g.fillStyle = gr; g.fillRect(M.X(B.L - 2.4), 0, M.pxD(2.4), H);
  for (let i = 0; i < 90; i++) {
    const d = 2 + rnd() * (B.L - 3), sd = rnd() < 0.5 ? 1 : -1, s = sCh(d) + rnd() * (sBot(d) - sCh(d));
    const x = M.X(d), y = M.Y(s, sd), l = M.pxD(0.4 + rnd() * 1.4);
    const sg = g.createLinearGradient(x, 0, x + l, 0);
    sg.addColorStop(0, 'rgba(30,26,22,0.1)'); sg.addColorStop(1, 'rgba(30,26,22,0)');
    g.fillStyle = sg; g.fillRect(x, y, l, Math.max(1, M.pxS(0.012 + rnd() * 0.02)));
  }
  return c;
}

/* ------------------------------------------------------------------------------------------ */
/* wings, stabilators and fins ("unwrapped airfoil" layout, see Loft.SurfOpts)                 */
/* ------------------------------------------------------------------------------------------ */
interface PlanSpec { st: WingStation[]; span: [number, number]; sweepTan: number; hinge?: number; lef?: number; emblem?: boolean; code?: { big: string; small: string }; belly: boolean }
const planLayoutCache = new Map<string, HTMLCanvasElement>();

function planAt(st: WingStation[], x: number) {
  let i = 0;
  while (i < st.length - 2 && x > st[i + 1].x) i++;
  const a = st[i], b = st[i + 1], f = Math.min(1, Math.max(0, (x - a.x) / (b.x - a.x)));
  const le = a.dLE + (b.dLE - a.dLE) * f, te = a.dTE + (b.dTE - a.dTE) * f;
  return { le, te, ch: te - le };
}

/** Canvas helpers for the unwrapped layout: side +1 = upper (+thickness) surface, -1 = lower. */
function planMap(P: PlanSpec, W: number, H: number) {
  const X = (c: number, side: number) => (side > 0 ? 0.5 - 0.5 * c : 0.5 + 0.5 * c) * W;
  const Y = (x: number) => (1 - (x - P.span[0]) / (P.span[1] - P.span[0])) * H;
  /**
   * Metre frame at (span x, chord fraction c) on `side`: +x runs toward the leading edge on the upper
   * side and toward the trailing edge on the lower side (both read left-to-right from outside), +y runs
   * toward the root. The frame is sheared by the sweep so glyphs stay upright on swept surfaces.
   */
  const local = (g: G2, x: number, c: number, side: number, f: () => void) => {
    const ch = planAt(P.st, x).ch;
    const a = (0.5 * W) / ch, dY = H / (P.span[1] - P.span[0]);
    g.save();
    // moving one metre up the span shifts the leading edge aft by sweepTan metres: compensate in chord
    g.setTransform(a, 0, (side > 0 ? -1 : 1) * a * P.sweepTan, dY, X(c, side), Y(x));
    f();
    g.restore();
  };
  return { X, Y, local };
}

function planLayout(key: string, P: PlanSpec, W: number, H: number) {
  const hit = planLayoutCache.get(key);
  if (hit) return hit;
  const M = planMap(P, W, H);
  const hc = canvas(W, H);
  const h = readCtx(hc);
  h.fillStyle = '#808080'; h.fillRect(0, 0, W, H);
  const lw = Math.max(1, W / 1300);
  h.strokeStyle = '#383838'; h.lineWidth = lw;
  const x0 = P.span[0] + 0.05, x1 = P.span[1] - 0.05;
  const hingeC = P.hinge ?? 0.78;
  for (const side of [1, -1]) {
    // spars: constant chord fraction
    for (const c of [P.lef ?? 0.1, 0.3, 0.52, hingeC - 0.03]) { h.beginPath(); h.moveTo(M.X(c, side), M.Y(x0)); h.lineTo(M.X(c, side), M.Y(x1)); h.stroke(); }
    // ribs between the front spar and the rear spar
    for (let x = x0 + 0.5; x < x1 - 0.2; x += 0.6) { h.beginPath(); h.moveTo(M.X(0.3, side), M.Y(x)); h.lineTo(M.X(hingeC - 0.03, side), M.Y(x)); h.stroke(); }
    // fasteners along the spars
    h.fillStyle = '#5a5a5a';
    for (const c of [0.3, 0.52]) for (let x = x0 + 0.2; x < x1; x += 0.05) h.fillRect(M.X(c, side) + lw * 2.2, M.Y(x) - lw / 2, lw * 1.1, lw * 1.1);
    // access panels between the spars
    for (let x = x0 + 0.7, k = 0; x < x1 - 0.5; x += 0.9, k++) {
      const c0 = 0.34 + (k % 3) * 0.05, c1 = c0 + 0.12;
      const xa = M.X(c0, side), xb = M.X(c1, side);
      h.strokeRect(Math.min(xa, xb), M.Y(x + 0.32), Math.abs(xb - xa), M.Y(x) - M.Y(x + 0.32));
    }
  }
  planLayoutCache.set(key, hc);
  return hc;
}

function planAlbedo(P: PlanSpec, lv: Livery, W: number, H: number, layout: HTMLCanvasElement) {
  const M = planMap(P, W, H);
  const c = canvas(W, H);
  const g = c.getContext('2d')!;
  g.fillStyle = hex(lv.base); g.fillRect(0, 0, W / 2, H);
  g.fillStyle = P.belly ? bellyCol(lv) : hex(lv.base); g.fillRect(W / 2, 0, W / 2, H);
  const rnd = rng(lv.base + 77 + W);
  if (isCamo(lv)) {
    const cols = [shade(lv.base, 0.8), hex(lv.accent), shade(lv.stripe, 1.08)];
    const cw = W / 150, chh = H / 60;
    for (let i = 0; i < 1100; i++) {
      g.fillStyle = cols[i % 3];
      const x = Math.floor(rnd() * 75) * cw + (P.belly ? 0 : rnd() < 0.5 ? W / 2 : 0), y = Math.floor(rnd() * 60) * chh;
      g.fillRect(x, y, cw * (1 + Math.floor(rnd() * 3)), chh);
    }
  }
  for (let i = 0; i < 70; i++) {
    const x = rnd() * W, y = rnd() * H, r = W * (0.015 + rnd() * 0.04);
    const gr = g.createRadialGradient(x, y, 0, x, y, r);
    gr.addColorStop(0, rnd() < 0.55 ? 'rgba(0,0,0,0.04)' : 'rgba(255,255,255,0.03)'); gr.addColorStop(1, 'rgba(0,0,0,0)');
    g.fillStyle = gr; g.fillRect(x - r, y - r, r * 2, r * 2);
  }
  g.globalCompositeOperation = 'multiply'; g.globalAlpha = 0.6; g.drawImage(grooveMask(layout), 0, 0); g.globalAlpha = 1; g.globalCompositeOperation = 'source-over';
  const lowvis = lv.base > 0x606060 ? 'rgba(40,44,50,0.55)' : 'rgba(170,176,184,0.5)';
  if (P.emblem) {
    const xe = P.span[0] + (P.span[1] - P.span[0]) * 0.66;
    for (const side of [1, -1]) M.local(g, xe, 0.42, side, () => {
      const R = 0.38;
      g.strokeStyle = lowvis; g.lineWidth = R * 0.13; g.beginPath(); g.arc(0, 0, R, 0, Math.PI * 2); g.stroke();
      g.fillStyle = lowvis; g.beginPath();
      for (let k = 0; k < 10; k++) { const a = -Math.PI / 2 + (k * Math.PI) / 5, r = k % 2 ? R * 0.33 : R * 0.78; g.lineTo(Math.cos(a) * r, Math.sin(a) * r); }
      g.closePath(); g.fill();
    });
    // no-step outline near the root on the upper surface
    g.strokeStyle = 'rgba(30,32,36,0.45)'; g.lineWidth = Math.max(1, W / 1400);
    const xa = M.X(0.36, 1), xb = M.X(0.7, 1);
    g.strokeRect(Math.min(xa, xb), M.Y(P.span[0] + 1.6), Math.abs(xb - xa), M.Y(P.span[0] + 0.5) - M.Y(P.span[0] + 1.6));
  }
  if (P.code) {
    // tail code and serial on both faces, plus a thin band near the tip
    for (const side of [1, -1]) {
      const xs = P.span[1] - 0.32;
      const xa = M.X(0.12, side), xb = M.X(0.95, side);
      g.fillStyle = hex(lv.stripe); g.globalAlpha = 0.85;
      g.fillRect(Math.min(xa, xb), M.Y(xs + 0.09), Math.abs(xb - xa), M.Y(xs) - M.Y(xs + 0.09)); g.globalAlpha = 1;
      M.local(g, P.span[0] + (P.span[1] - P.span[0]) * 0.52, 0.5, side, () => {
        g.scale(0.01, 0.01);
        g.fillStyle = lowvis; g.font = '700 62px Arial, Helvetica, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
        g.fillText(P.code!.big, 0, 0);
        g.font = '700 15px Arial, Helvetica, sans-serif';
        g.fillText(P.code!.small, 0, 50);
      });
    }
  }
  return c;
}

/* ------------------------------------------------------------------------------------------ */
/* small shared textures                                                                         */
/* ------------------------------------------------------------------------------------------ */
let heatTex: THREE.Texture | null = null;
/** Heat-tinted exhaust metal: straw/bronze near the throat fading through blue to grey, petal seams. */
function heatTexture() {
  if (heatTex) return heatTex;
  const c = canvas(256, 128);
  const g = c.getContext('2d')!;
  const gr = g.createLinearGradient(0, 128, 0, 0); // v: 0 at the throat (bottom), 1 at the exit
  gr.addColorStop(0, '#3c3a38'); gr.addColorStop(0.22, '#5f5446'); gr.addColorStop(0.42, '#58525e'); gr.addColorStop(0.6, '#4c5566'); gr.addColorStop(0.8, '#6b6e72'); gr.addColorStop(1, '#85878a');
  g.fillStyle = gr; g.fillRect(0, 0, 256, 128);
  const rnd = rng(99);
  for (let i = 0; i < 400; i++) { g.fillStyle = `rgba(${rnd() < 0.5 ? '0,0,0' : '255,240,220'},${0.03 + rnd() * 0.05})`; g.fillRect(rnd() * 256, rnd() * 128, 2 + rnd() * 10, 1 + rnd() * 2); }
  g.strokeStyle = 'rgba(0,0,0,0.45)'; g.lineWidth = 1.5;
  for (let i = 0; i < 14; i++) { const x = (i / 14) * 256; g.beginPath(); g.moveTo(x, 0); g.lineTo(x, 128); g.stroke(); }
  heatTex = new THREE.CanvasTexture(c); heatTex.colorSpace = THREE.SRGBColorSpace; heatTex.wrapS = THREE.RepeatWrapping;
  return heatTex;
}

let glowTex: THREE.Texture | null = null;
export function glowTexture() {
  if (glowTex) return glowTex;
  const c = canvas(128, 128);
  const g = c.getContext('2d')!;
  const gr = g.createRadialGradient(64, 64, 4, 64, 64, 64);
  gr.addColorStop(0, 'rgba(255,240,200,1)'); gr.addColorStop(0.35, 'rgba(255,150,60,0.9)'); gr.addColorStop(0.7, 'rgba(200,60,20,0.5)'); gr.addColorStop(1, 'rgba(60,10,0,0)');
  g.fillStyle = gr; g.fillRect(0, 0, 128, 128);
  g.strokeStyle = 'rgba(40,20,10,0.6)'; g.lineWidth = 3;
  for (const r of [22, 38, 52]) { g.beginPath(); g.arc(64, 64, r, 0, Math.PI * 2); g.stroke(); }
  glowTex = new THREE.CanvasTexture(c); glowTex.colorSpace = THREE.SRGBColorSpace;
  return glowTex;
}

let displayTex: THREE.Texture | null = null;
function displayTexture() {
  if (displayTex) return displayTex;
  const c = canvas(256, 96);
  const g = c.getContext('2d')!;
  g.fillStyle = '#05080a'; g.fillRect(0, 0, 256, 96);
  const pane = (x: number, col: string) => {
    g.fillStyle = '#0b1a1e'; g.fillRect(x + 3, 6, 58, 84);
    g.strokeStyle = col; g.lineWidth = 1.2;
    for (let i = 0; i < 5; i++) { g.beginPath(); g.moveTo(x + 8, 18 + i * 14); g.lineTo(x + 56, 14 + i * 15 + (i % 2) * 6); g.stroke(); }
    g.beginPath(); g.arc(x + 32, 48, 18, 0, Math.PI * 2); g.stroke();
  };
  pane(0, '#3fe08a'); pane(64, '#47b6ff'); pane(128, '#f2c94c'); pane(192, '#3fe08a');
  displayTex = new THREE.CanvasTexture(c); displayTex.colorSpace = THREE.SRGBColorSpace;
  return displayTex;
}

let missileTex: THREE.Texture | null = null;
function missileTexture() {
  if (missileTex) return missileTex;
  const c = canvas(64, 256);
  const g = c.getContext('2d')!;
  g.fillStyle = '#d6d8da'; g.fillRect(0, 0, 64, 256);
  // lathe v runs nose (0) → tail (1); the canvas bottom is the nose
  g.fillStyle = '#c9a43a'; g.fillRect(0, 256 - 70, 64, 6); // warhead band
  g.fillStyle = '#8a6b3c'; g.fillRect(0, 256 - 126, 64, 5); // rocket motor band
  g.fillStyle = '#34373c'; g.fillRect(0, 256 - 20, 64, 20); // seeker dome
  g.fillStyle = 'rgba(0,0,0,0.25)'; for (let y = 40; y < 230; y += 46) g.fillRect(0, y, 64, 1);
  missileTex = new THREE.CanvasTexture(c); missileTex.colorSpace = THREE.SRGBColorSpace;
  return missileTex;
}

/* ------------------------------------------------------------------------------------------ */
/* material set                                                                                  */
/* ------------------------------------------------------------------------------------------ */
interface TexSet { body: THREE.Texture; bodyN: THREE.Texture; bodyO: THREE.Texture; wing: THREE.Texture; wingN: THREE.Texture; wingO: THREE.Texture; stab: THREE.Texture; stabN: THREE.Texture; stabO: THREE.Texture; fin: THREE.Texture; finN: THREE.Texture; finO: THREE.Texture }
const texCache = new Map<string, TexSet>();
const normalCache = new Map<string, THREE.Texture>();

export interface PlanUV { wing: [number, number]; stab: [number, number]; fin: [number, number] }
export function planSpans(J: JetGeoLike): PlanUV {
  const bp = J.bp;
  const F = bp.fins[0];
  return { wing: [bp.wing.st[0].x, bp.wing.st[bp.wing.st.length - 1].x], stab: [bp.stab.st[0].x, bp.stab.st[bp.stab.st.length - 1].x], fin: [-0.25, F.h] };
}

function textures(spec: AircraftSpec, J: JetGeoLike, lv: Livery, res: number): TexSet {
  const key = `${spec.id}:${lv.name}:${res}`;
  const hit = texCache.get(key);
  if (hit) return hit;
  const bp = J.bp, sp = planSpans(J);
  const W = res, H = res / 2;
  const lay = bodyLayout(spec, J, W, H);
  const body = new THREE.CanvasTexture(bodyAlbedo(spec, J, lv, W, H, lay));
  body.colorSpace = THREE.SRGBColorSpace; body.anisotropy = 8;
  const seed = lv.base * 3 + 1;
  const plan = (name: string, P: PlanSpec, w: number, h: number) => {
    const L = planLayout(`${spec.id}:${name}:${w}`, P, w, h);
    const t = new THREE.CanvasTexture(planAlbedo(P, lv, w, h, L)); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
    const nk = `${spec.id}:${name}:${w}:n`;
    let n = normalCache.get(nk);
    if (!n) { n = heightToNormal(L, w >= 2048 ? 2.2 : 1.6); normalCache.set(nk, n); }
    return { t, n, o: ormFromHeight(L, lv, seed + w + name.length) };
  };
  const F = bp.fins[0];
  const tanS = Math.tan((F.sweep * Math.PI) / 180);
  const wing = plan('wing', { st: bp.wing.st, span: sp.wing, sweepTan: 0, hinge: bp.wing.hinge, lef: bp.wing.lef, emblem: true, belly: true }, W, H);
  const stab = plan('stab', { st: bp.stab.st, span: sp.stab, sweepTan: 0, hinge: 0.97, lef: 0.1, belly: true }, W / 2, H / 2);
  const finSt: WingStation[] = [
    { x: -0.25, dLE: F.dLE - 0.25 * tanS, dTE: F.dLE + F.chord, y: 0, t: F.t },
    { x: F.h, dLE: F.dLE + F.h * tanS, dTE: F.dLE + F.h * tanS + F.tipChord, y: 0, t: F.t },
  ];
  const fin = plan('fin', { st: finSt, span: sp.fin, sweepTan: tanS, hinge: 0.72, lef: 0.08, belly: false, code: spec.id === 'specter' ? { big: 'SK', small: '07-1107' } : { big: 'HX', small: '19-0214' } }, W / 2, H / 2);
  const set: TexSet = {
    body, bodyN: lay.normal, bodyO: ormFromHeight(lay.height, lv, seed),
    wing: wing.t, wingN: wing.n, wingO: wing.o, stab: stab.t, stabN: stab.n, stabO: stab.o, fin: fin.t, finN: fin.n, finO: fin.o,
  };
  texCache.set(key, set);
  return set;
}

/** Livery-independent materials shared by the procedural and the scanned airframes. */
export function sharedMats(physical: boolean, gold: boolean) {
  const glass = new THREE.MeshStandardMaterial({ color: gold ? 0x6b5422 : 0x26323c, metalness: 0, roughness: 0.08, transparent: true, opacity: gold ? 0.62 : 0.32, depthWrite: false, envMapIntensity: 0.2 });
  const glassRefl = physical
    ? new THREE.MeshPhysicalMaterial({ color: 0x000000, metalness: 0, roughness: 0.03, specularColor: new THREE.Color(gold ? 0xffd27a : 0xe8f0ff), specularIntensity: 1, iridescence: gold ? 0.8 : 0.25, iridescenceIOR: 1.8, iridescenceThicknessRange: [250, 620], transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, envMapIntensity: 1.8 })
    : new THREE.MeshStandardMaterial({ color: 0x000000, metalness: 1, roughness: 0.06, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, envMapIntensity: 1.2 });
  return {
    glass, glassRefl,
    heat: new THREE.MeshStandardMaterial({ map: heatTexture(), metalness: 0.92, roughness: 0.34, envMapIntensity: 1.1 }),
    liner: new THREE.MeshStandardMaterial({ color: 0x1a1612, metalness: 0.6, roughness: 0.6, side: THREE.DoubleSide }),
    glow: new THREE.MeshBasicMaterial({ map: glowTexture(), color: 0xffffff, transparent: true, opacity: 0, toneMapped: false, depthWrite: false, blending: THREE.AdditiveBlending }),
    metal: new THREE.MeshStandardMaterial({ color: 0xb8bcc2, metalness: 1, roughness: 0.22 }),
    dark: new THREE.MeshStandardMaterial({ color: 0x24272b, metalness: 0.4, roughness: 0.55 }),
    duct: new THREE.MeshStandardMaterial({ color: 0x9aa0a6, metalness: 0.1, roughness: 0.7, side: THREE.DoubleSide }),
    frame: new THREE.MeshStandardMaterial({ color: 0x2a2d31, metalness: 0.5, roughness: 0.4 }),
    missile: new THREE.MeshStandardMaterial({ map: missileTexture(), metalness: 0.25, roughness: 0.42 }),
    missileFin: new THREE.MeshStandardMaterial({ color: 0xcfd2d4, metalness: 0.3, roughness: 0.45 }),
    formation: new THREE.MeshBasicMaterial({ color: 0x9dff6a, transparent: true, opacity: 0, toneMapped: false, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide }),
    gear: new THREE.MeshStandardMaterial({ color: 0xd9dcdf, metalness: 0.25, roughness: 0.42 }),
    chrome: new THREE.MeshStandardMaterial({ color: 0xe8e8e8, metalness: 1, roughness: 0.12 }),
    tyre: new THREE.MeshStandardMaterial({ color: 0x1b1b1c, roughness: 0.93 }),
    hub: new THREE.MeshStandardMaterial({ color: 0xb9bec4, metalness: 0.75, roughness: 0.32 }),
    well: new THREE.MeshStandardMaterial({ color: 0xb4b8bc, roughness: 0.7, metalness: 0.2, side: THREE.DoubleSide }),
    cockpit: new THREE.MeshStandardMaterial({ color: 0x1d2024, roughness: 0.85, metalness: 0.1, side: THREE.DoubleSide }),
    display: new THREE.MeshBasicMaterial({ map: displayTexture() }),
    hudGlass: new THREE.MeshBasicMaterial({ color: 0x7dffb0, transparent: true, opacity: 0.12, depthWrite: false, blending: THREE.AdditiveBlending }),
    seat: new THREE.MeshStandardMaterial({ color: 0x2b2e2a, roughness: 0.8 }),
    handle: new THREE.MeshStandardMaterial({ color: 0xd8b818, roughness: 0.5 }),
    helmet: new THREE.MeshStandardMaterial({ color: 0x5b6150, roughness: 0.45, metalness: 0.1 }),
    visor: physical ? new THREE.MeshPhysicalMaterial({ color: 0x0c0a06, metalness: 1, roughness: 0.05, iridescence: 1, iridescenceIOR: 1.6, iridescenceThicknessRange: [300, 500] }) : new THREE.MeshStandardMaterial({ color: 0x0c0a06, metalness: 1, roughness: 0.08 }),
    suit: new THREE.MeshStandardMaterial({ color: 0x4f5643, roughness: 0.9 }),
    suitDark: new THREE.MeshStandardMaterial({ color: 0x2b2f2a, roughness: 0.85 }),
  };
}
export type SharedMats = ReturnType<typeof sharedMats>;

/**
 * Materials for one airframe. `res` is the body texture width (2048 high / 1024 medium / 512 low);
 * `physical` selects clear-coated MeshPhysicalMaterial paint (otherwise a cheaper standard material).
 */
export function jetSkin(spec: AircraftSpec, J: JetGeoLike, lv: Livery, res: number, physical: boolean): SkinSet {
  const T = textures(spec, J, lv, res);
  const glossy = lv.rough < 0.36;
  const mk = (map: THREE.Texture, normal: THREE.Texture, orm: THREE.Texture, ns = 1): THREE.MeshStandardMaterial => {
    const common = { map, normalMap: normal, roughnessMap: orm, metalnessMap: orm, aoMap: orm, aoMapIntensity: 0.9, roughness: 1, metalness: 1 };
    const m = physical
      ? new THREE.MeshPhysicalMaterial({ ...common, normalScale: new THREE.Vector2(ns, ns), clearcoat: glossy ? 1 : 0.5, clearcoatRoughness: glossy ? 0.05 : 0.22, envMapIntensity: 1 })
      : new THREE.MeshStandardMaterial({ ...common, normalScale: new THREE.Vector2(ns * 0.8, ns * 0.8) });
    m.userData.livery = true;
    return m;
  };
  const plainOf = (col: string | number) => {
    const m = physical
      ? new THREE.MeshPhysicalMaterial({ color: col, roughness: lv.rough, metalness: Math.min(0.32, lv.metal * 0.4), clearcoat: glossy ? 1 : 0.5, clearcoatRoughness: glossy ? 0.05 : 0.22 })
      : new THREE.MeshStandardMaterial({ color: col, roughness: lv.rough, metalness: Math.min(0.32, lv.metal * 0.4) });
    m.userData.livery = true;
    return m;
  };
  const mats: SkinSet['mats'] = {
    paint: mk(T.body, T.bodyN, T.bodyO, 1),
    wingPaint: mk(T.wing, T.wingN, T.wingO, 0.9),
    stabPaint: mk(T.stab, T.stabN, T.stabO, 0.8),
    finPaint: mk(T.fin, T.finN, T.finO, 0.8),
    plain: plainOf(hex(lv.base)),
    plainBelly: plainOf(bellyCol(lv)),
    ...sharedMats(physical, J.bp.canopy.tint === 'gold'),
  };
  return { mats };
}
