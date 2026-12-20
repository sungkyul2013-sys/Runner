import * as THREE from 'three';
import type { AircraftSpec, Livery, WingGeom, GearDef } from './specs';
import { GLOW } from '../world/Airport';
import { buildGearLeg, mergeGeos } from './Gear';
import { loftFuselage, fuseBottom, fuseTop, sectionAtZ, secPoint, skinPatch, canopyGeo, noseZ } from './Fuselage';
import { buildJet, JET_BLUEPRINTS } from './Jet';
import { buildModelJet } from './ModelJet';
import { getModel, loadModel, SPEC_MODEL } from './Models';
import { settings } from '../core/Save';

const DEG = Math.PI / 180;

export interface Hinged { pivot: THREE.Object3D; flap: THREE.Object3D; sign: number; max: number; /** taileron: added roll deflection per unit aileron */ roll?: number }
export interface GearVis { def: GearDef; root: THREE.Object3D; piston: THREE.Object3D; wheel: THREE.Object3D; foldAxis: THREE.Vector3; foldAngle: number; anim?: (comp: number, gearFrac: number) => void }
export interface AircraftVisual {
  root: THREE.Group;
  body: THREE.Group;
  ailerons: Hinged[]; flaps: Hinged[]; elevators: Hinged[]; rudders: Hinged[]; airbrakes: Hinged[];
  props: { hub: THREE.Object3D; blades: THREE.Object3D; disc: THREE.Mesh }[];
  flames: THREE.Mesh[];
  nozzles: THREE.Vector3[];
  gear: GearVis[];
  nav: THREE.Points;
  landingLight: THREE.SpotLight | null;
  wingL: THREE.Group; wingR: THREE.Group; tail: THREE.Group;
  tipL: THREE.Vector3; tipR: THREE.Vector3;
  paint: THREE.MeshStandardMaterial;
  canopy: THREE.Mesh | null;
  radius: number;
  flameUniforms: { uThr: { value: number }; uAB: { value: number }; uTime: { value: number } };
  /** thrust-vectoring nozzle parts (pitch with the elevator command) */
  tvc?: THREE.Object3D[];
  /** arresting hook (rotates down with fm.hook) */
  hook?: THREE.Object3D | null;
  /** pilot figure (hidden from the cockpit view) */
  pilot?: THREE.Object3D;
  /** formation light strips (glow at night) */
  formation?: THREE.Mesh[];
  /** cockpit furniture of a scanned airframe (hidden from the cockpit camera, which brings its own) */
  interior?: THREE.Object3D;
  /** gear-door cycle of a scanned airframe */
  doorAnim?: (gearFrac: number) => void;
  /** id of the scanned model in use */
  model?: string;
}

/* ---------- textures ---------- */
const liveryCache = new Map<string, THREE.Texture>();
function liveryTexture(spec: AircraftSpec, lv: Livery): THREE.Texture {
  const key = `${spec.id}:${lv.name}`;
  const hit = liveryCache.get(key);
  if (hit) return hit;
  const tex = liveryTextureRaw(spec, lv);
  liveryCache.set(key, tex);
  return tex;
}
function liveryTextureRaw(spec: AircraftSpec, lv: Livery): THREE.Texture {
  const W = 1024, H = 512;
  const c = document.createElement('canvas');
  c.width = W; c.height = H;
  const g = c.getContext('2d')!;
  const hex = (n: number) => '#' + n.toString(16).padStart(6, '0');
  g.fillStyle = hex(lv.base); g.fillRect(0, 0, W, H);
  const style = spec.geom.style;
  // v (y on canvas) = along fuselage nose(0)->tail(H); u (x) = around from top
  if (style === 'airliner' || style === 'turboprop') {
    // belly
    g.fillStyle = style === 'airliner' ? '#c8ccd2' : hex(lv.accent);
    g.fillRect(W * 0.36, 0, W * 0.28, H);
    // cheat lines
    for (const u of [0.25, 0.75]) {
      g.fillStyle = hex(lv.accent); g.fillRect(W * u - 26, H * 0.08, 52, H * 0.9);
      g.fillStyle = hex(lv.stripe); g.fillRect(W * u + (u < 0.5 ? 28 : -36), H * 0.12, 8, H * 0.86);
    }
    // cabin windows
    if (style === 'airliner') {
      g.fillStyle = '#10161d';
      for (const u of [0.205, 0.795]) for (let v = 0.2; v < 0.78; v += 0.0145) g.fillRect(W * u - 4, H * v, 8, 4);
      // doors
      g.strokeStyle = 'rgba(0,0,0,0.35)'; g.lineWidth = 2;
      for (const v of [0.17, 0.5, 0.8]) for (const u of [0.2, 0.8]) g.strokeRect(W * u - 12, H * v, 24, 11);
    }
  } else if (style === 'prop') {
    for (const u of [0.25, 0.75]) {
      g.fillStyle = hex(lv.accent); g.fillRect(W * u - 34, 0, 68, H);
      g.fillStyle = hex(lv.stripe); g.fillRect(W * u - 34, H * 0.15, 68, 14);
    }
    g.fillStyle = hex(lv.accent); g.fillRect(0, H * 0.9, W, H * 0.1); // cowling (canvas bottom = nose)
  } else {
    // military: subtle two-tone + stripe on spine
    const grd = g.createLinearGradient(0, 0, W, 0);
    grd.addColorStop(0, hex(lv.base)); grd.addColorStop(0.5, hex(lv.accent)); grd.addColorStop(1, hex(lv.base));
    g.fillStyle = grd; g.globalAlpha = 0.45; g.fillRect(0, 0, W, H); g.globalAlpha = 1;
    g.fillStyle = hex(lv.stripe); g.fillRect(W * 0.49, H * 0.25, W * 0.02, H * 0.5);
    // radome
    const rg = g.createLinearGradient(0, H * 0.9, 0, H); rg.addColorStop(0, 'rgba(40,44,50,0)'); rg.addColorStop(0.25, 'rgba(40,44,50,0.55)');
    g.fillStyle = rg; g.fillRect(0, H * 0.9, W, H * 0.1);
  }
  // markings: insignia / titles / registration
  // The texture is mirrored around the body and stretched ~5x along it (v), so text is drawn mirrored and squeezed.
  const along = (u: number, v: number, text: string, size: number, color: string, flip: boolean, sx = 0.24) => {
    g.save(); g.translate(W * u, H * v); g.rotate(flip ? -Math.PI / 2 : Math.PI / 2); g.scale(sx, -1);
    g.fillStyle = color; g.font = `bold ${size}px Arial`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(text, 0, 0); g.restore();
  };
  if (style === 'airliner' || style === 'turboprop') {
    const title = style === 'airliner' ? 'HORIZON AIR' : 'HORIZON CARGO';
    along(0.135, 0.5, title, 78, hex(lv.accent), false, 0.2);
    along(0.865, 0.5, title, 78, hex(lv.accent), true, 0.2);
    along(0.3, 0.14, 'HL7320', 30, '#2a2d31', false); along(0.7, 0.14, 'HL7320', 30, '#2a2d31', true);
  } else if (style === 'jet' || style === 'stealth') {
    for (const u of [0.3, 0.7]) {
      const x = W * u, y = H * 0.4;
      g.save(); g.translate(x, y); g.scale(1, 0.2);
      g.fillStyle = 'rgba(30,34,40,0.75)'; g.beginPath(); g.arc(0, 0, 30, 0, Math.PI * 2); g.fill();
      g.fillStyle = 'rgba(200,205,210,0.8)'; g.beginPath(); g.moveTo(-19, 10); g.lineTo(0, -17); g.lineTo(19, 10); g.lineTo(0, 0); g.closePath(); g.fill();
      g.restore();
    }
    along(0.27, 0.84, spec.id === 'specter' ? '07' : '214', 60, 'rgba(30,34,40,0.6)', false);
    along(0.73, 0.84, spec.id === 'specter' ? '07' : '214', 60, 'rgba(30,34,40,0.6)', true);
    g.fillStyle = 'rgba(200,40,30,0.7)'; g.fillRect(W * 0.2, H * 0.74, 18, 6); g.fillRect(W * 0.8 - 18, H * 0.74, 18, 6); // ejection warning
  } else {
    along(0.33, 0.36, 'HL-1172', 46, '#2b2f36', false); along(0.67, 0.36, 'HL-1172', 46, '#2b2f36', true);
  }
  // panel lines & rivets (also baked into a height map → normal map)
  const pc = document.createElement('canvas'); pc.width = W; pc.height = H;
  const pg = pc.getContext('2d')!;
  pg.fillStyle = '#808080'; pg.fillRect(0, 0, W, H);
  pg.strokeStyle = '#3a3a3a'; pg.lineWidth = 2;
  g.strokeStyle = 'rgba(0,0,0,0.11)'; g.lineWidth = 1.1;
  const vs: number[] = []; for (let v = 0.06; v < 1; v += 0.07 + Math.random() * 0.05) vs.push(v);
  for (const v of vs) {
    // a seam rarely runs all the way round: draw it in a few arcs
    let u = Math.random() * 0.2;
    while (u < 1) {
      const l = 0.15 + Math.random() * 0.35, y = H * (v + (Math.random() - 0.5) * 0.012);
      g.beginPath(); g.moveTo(W * u, y); g.lineTo(W * Math.min(1, u + l), y); g.stroke();
      pg.beginPath(); pg.moveTo(W * u, y); pg.lineTo(W * Math.min(1, u + l), y); pg.stroke();
      u += l + Math.random() * 0.12;
    }
  }
  for (let u = 0; u < 1; u += 0.0625) { const seg = Math.random(); g.beginPath(); g.moveTo(W * u, H * seg * 0.3); g.lineTo(W * u, H * (0.5 + seg * 0.5)); g.stroke(); pg.beginPath(); pg.moveTo(W * u, H * seg * 0.3); pg.lineTo(W * u, H * (0.5 + seg * 0.5)); pg.stroke(); }
  pg.fillStyle = '#5a5a5a';
  for (const v of vs) for (let x = 4; x < W; x += 9) pg.fillRect(x, H * v + 4, 1.5, 1.5);
  for (let i = 0; i < 26; i++) { pg.strokeStyle = '#404040'; pg.strokeRect(Math.random() * W, Math.random() * H, 20 + Math.random() * 60, 14 + Math.random() * 40); }
  normalCache.set(c, heightToNormal(pc));
  g.fillStyle = 'rgba(0,0,0,0.12)';
  for (let i = 0; i < 1600; i++) g.fillRect(Math.random() * W, Math.random() * H, 1.5, 1.5);
  // grime / weathering
  for (let i = 0; i < 40; i++) {
    const x = Math.random() * W, y = Math.random() * H, r = 20 + Math.random() * 80;
    const gr = g.createRadialGradient(x, y, 0, x, y, r);
    gr.addColorStop(0, 'rgba(0,0,0,0.05)'); gr.addColorStop(1, 'rgba(0,0,0,0)');
    g.fillStyle = gr; g.fillRect(x - r, y - r, r * 2, r * 2);
  }
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  t.userData.normal = normalCache.get(c);
  return t;
}

const normalCache = new WeakMap<HTMLCanvasElement, THREE.Texture>();
/** Sobel height → tangent-space normal map. */
function heightToNormal(src: HTMLCanvasElement): THREE.Texture {
  const W = src.width, H = src.height;
  const d = src.getContext('2d')!.getImageData(0, 0, W, H).data;
  const out = new ImageData(W, H);
  const hgt = (x: number, y: number) => d[(((y + H) % H) * W + ((x + W) % W)) * 4] / 255;
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const dx = (hgt(x + 1, y) - hgt(x - 1, y)) * 3, dy = (hgt(x, y + 1) - hgt(x, y - 1)) * 3;
    const l = Math.hypot(dx, dy, 1);
    const k = (y * W + x) * 4;
    out.data[k] = (-dx / l * 0.5 + 0.5) * 255; out.data[k + 1] = (dy / l * 0.5 + 0.5) * 255; out.data[k + 2] = (1 / l * 0.5 + 0.5) * 255; out.data[k + 3] = 255;
  }
  const c = document.createElement('canvas'); c.width = W; c.height = H;
  c.getContext('2d')!.putImageData(out, 0, 0);
  const t = new THREE.CanvasTexture(c); t.anisotropy = 4;
  return t;
}

function finTexture(spec: AircraftSpec, lv: Livery): THREE.Texture {
  const c = document.createElement('canvas'); c.width = c.height = 256;
  const g = c.getContext('2d')!;
  const hex = (n: number) => '#' + n.toString(16).padStart(6, '0');
  g.fillStyle = hex(spec.geom.style === 'airliner' || spec.geom.style === 'turboprop' ? lv.accent : lv.base); g.fillRect(0, 0, 256, 256);
  g.fillStyle = hex(lv.stripe);
  if (spec.geom.style === 'airliner') { g.beginPath(); g.arc(150, 120, 48, 0, Math.PI * 2); g.fill(); g.fillStyle = hex(lv.base); g.beginPath(); g.arc(150, 120, 30, 0, Math.PI * 2); g.fill(); }
  else if (spec.geom.style === 'prop') { g.fillRect(0, 160, 256, 18); g.fillRect(0, 186, 256, 6); }
  else { g.font = 'bold 54px Arial'; g.fillStyle = 'rgba(0,0,0,0.45)'; g.fillText(spec.id === 'specter' ? 'SF' : 'F9', 120, 120); g.fillStyle = hex(lv.stripe); g.fillRect(0, 200, 256, 10); }
  g.strokeStyle = 'rgba(0,0,0,0.25)';
  for (let i = 0; i < 256; i += 40) { g.beginPath(); g.moveTo(i, 0); g.lineTo(i, 256); g.stroke(); }
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

let fanTex: THREE.Texture | null = null;
function fanTexture() {
  if (fanTex) return fanTex;
  const c = document.createElement('canvas'); c.width = c.height = 256;
  const g = c.getContext('2d')!;
  g.fillStyle = '#16181b'; g.fillRect(0, 0, 256, 256);
  g.translate(128, 128);
  for (let i = 0; i < 24; i++) {
    g.rotate((Math.PI * 2) / 24);
    const gr = g.createLinearGradient(0, 0, 120, 0); gr.addColorStop(0, '#3a3e44'); gr.addColorStop(1, '#5d636b');
    g.fillStyle = gr; g.beginPath(); g.moveTo(20, -3); g.quadraticCurveTo(70, 4, 126, 12); g.lineTo(126, 2); g.quadraticCurveTo(70, -8, 20, -9); g.fill();
  }
  fanTex = new THREE.CanvasTexture(c); fanTex.colorSpace = THREE.SRGBColorSpace;
  return fanTex;
}

/* ---------- geometry primitives ---------- */
function naca(x: number, t: number) {
  return 5 * t * (0.2969 * Math.sqrt(Math.max(x, 0)) - 0.126 * x - 0.3516 * x * x + 0.2843 * x * x * x - 0.1036 * x * x * x * x);
}

/** Lofted airfoil surface. map(s, c, t) returns a point for span s∈[0,1], chord frac c, signed half-thickness t (fraction of chord). */
function surface(s0: number, s1: number, c0: number, c1: number, ns: number, nc: number, thick: number, camber: number, map: (s: number, c: number, t: number) => THREE.Vector3, caps = true): THREE.BufferGeometry {
  const prof: [number, number][] = [];
  for (let i = 0; i <= nc; i++) { const k = 0.5 - 0.5 * Math.cos((i / nc) * Math.PI); const c = c0 + (c1 - c0) * k; prof.push([c, naca(c, thick) + camber * 4 * c * (1 - c)]); }
  for (let i = nc - 1; i >= 1; i--) { const k = 0.5 - 0.5 * Math.cos((i / nc) * Math.PI); const c = c0 + (c1 - c0) * k; prof.push([c, -naca(c, thick) + camber * 4 * c * (1 - c)]); }
  const P = prof.length;
  const pos: number[] = [], uv: number[] = [], idx: number[] = [];
  for (let j = 0; j <= ns; j++) {
    const s = s0 + ((s1 - s0) * j) / ns;
    for (let i = 0; i < P; i++) {
      const v = map(s, prof[i][0], prof[i][1]);
      pos.push(v.x, v.y, v.z);
      uv.push(v.x / 8, v.z / 8);
    }
  }
  for (let j = 0; j < ns; j++) for (let i = 0; i < P; i++) {
    const a = j * P + i, b = j * P + ((i + 1) % P), c = (j + 1) * P + i, d = (j + 1) * P + ((i + 1) % P);
    idx.push(a, b, c, b, d, c);
  }
  if (caps) {
    for (const j of [0, ns]) {
      const base = pos.length / 3;
      let cx = 0, cy = 0, cz = 0;
      for (let i = 0; i < P; i++) { cx += pos[(j * P + i) * 3]; cy += pos[(j * P + i) * 3 + 1]; cz += pos[(j * P + i) * 3 + 2]; }
      pos.push(cx / P, cy / P, cz / P); uv.push(0, 0);
      for (let i = 0; i < P; i++) {
        const a = j * P + i, b = j * P + ((i + 1) % P);
        if (j === 0) idx.push(base, b, a); else idx.push(base, a, b);
      }
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(idx);
  g.computeVertexNormals();
  return g;
}

function wingMap(w: WingGeom, side: number) {
  const half = w.span / 2;
  const tanS = Math.tan(w.sweep * DEG), tanD = Math.tan(w.dihedral * DEG);
  return (s: number, c: number, t: number) => {
    const chord = w.root + (w.tip - w.root) * s;
    const x = side * s * half;
    return new THREE.Vector3(x, w.y + Math.abs(x) * tanD + t * chord, w.z + s * half * tanS + c * chord);
  };
}

export function hinge(geo: THREE.BufferGeometry, a: THREE.Vector3, b: THREE.Vector3, mat: THREE.Material, sign: number, max: number, parent: THREE.Object3D): Hinged {
  const dir = b.clone().sub(a).normalize();
  const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(1, 0, 0), dir);
  geo.translate(-a.x, -a.y, -a.z);
  geo.applyQuaternion(q.clone().invert());
  const pivot = new THREE.Object3D();
  pivot.position.copy(a);
  pivot.quaternion.copy(q);
  const flap = new THREE.Object3D();
  const m = new THREE.Mesh(geo, mat);
  m.castShadow = true; m.receiveShadow = true;
  flap.add(m);
  pivot.add(flap);
  parent.add(pivot);
  return { pivot, flap, sign, max };
}

export const flameVS = `
  #include <common>
  #include <logdepthbuf_pars_vertex>
  varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0);
  #include <logdepthbuf_vertex>
  }`;
export const flameFS = `
  #include <logdepthbuf_pars_fragment>
  uniform float uThr, uAB, uTime; varying vec2 vUv;
  void main(){
    #include <logdepthbuf_fragment>
    float v = 1.0 - vUv.y; // 0 at nozzle
    float len = mix(0.25, 1.0, uAB);
    float body = smoothstep(len, 0.0, v);
    float diamonds = 0.6 + 0.4*sin(v*48.0 - uTime*30.0);
    vec3 core = mix(vec3(1.0,0.55,0.25), vec3(0.45,0.6,1.0), smoothstep(0.0, 0.5, v*(1.0-uAB*0.5)));
    float a = body * (uThr*0.35 + uAB*0.9) * mix(1.0, diamonds, uAB);
    a *= 0.85 + 0.15*sin(uTime*90.0 + v*10.0);
    gl_FragColor = vec4(core*a*2.2, a);
  }`;

/** Twisted, tapered propeller blade (root at origin, tip at +Y·r). */
function bladeGeo(r: number, y0 = 0, y1 = 1) {
  const g = new THREE.BoxGeometry(1, 1, 1, 2, 12, 1).translate(0, 0.5, 0);
  const p = g.getAttribute('position');
  for (let i = 0; i < p.count; i++) {
    const y = y0 + (y1 - y0) * p.getY(i);
    const chord = r * (0.05 + 0.085 * Math.sin(Math.PI * Math.min(1, 0.18 + y * 0.8))) * (y > 0.9 ? 1 - (y - 0.9) * 4 : 1);
    const th = 0.75 - 0.6 * y;
    const x = p.getX(i) * chord, z = p.getZ(i) * 0.04 * (1 - 0.6 * y);
    p.setXYZ(i, x * Math.cos(th) - z * Math.sin(th), y * r, x * Math.sin(th) + z * Math.cos(th));
  }
  g.computeVertexNormals();
  return g;
}

/** Lofted rounded-rectangle duct shell from z0 to z1. sec(t) → centre y, half-width, half-height. */
function ductGeo(z0: number, z1: number, sec: (t: number) => { y: number; x?: number; hw: number; hh: number }, n = 3, inner = false) {
  const NA = 28, NL = 18;
  const pos: number[] = [], uv: number[] = [], idx: number[] = [];
  for (let j = 0; j <= NL; j++) {
    const t = j / NL, z = z0 + (z1 - z0) * t;
    const c = sec(t);
    for (let i = 0; i <= NA; i++) {
      const th = (i / NA) * Math.PI * 2, sn = Math.sin(th), cs = Math.cos(th);
      pos.push((c.x ?? 0) + Math.sign(sn) * Math.pow(Math.abs(sn), 2 / n) * c.hw, c.y + Math.sign(cs) * Math.pow(Math.abs(cs), 2 / n) * c.hh, z);
      uv.push(i / NA, t);
    }
  }
  for (let j = 0; j < NL; j++) for (let i = 0; i < NA; i++) {
    const a = j * (NA + 1) + i, b = a + 1, c = a + NA + 1, d = c + 1;
    if (inner) idx.push(a, b, c, b, d, c); else idx.push(a, c, b, b, c, d);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(idx);
  g.computeVertexNormals();
  return g;
}

/** Convergent-divergent exhaust nozzle (outer shell, lip and inner wall), axis along +Z. */
function nozzleGeo(r: number, len: number) {
  const P = (x: number, y: number) => new THREE.Vector2(x, y);
  const pts = [P(r * 1.0, -len / 2), P(r * 0.99, -len / 4), P(r * 0.93, len / 4), P(r * 0.84, len / 2 + 0.28), P(r * 0.8, len / 2 + 0.31), P(r * 0.77, len / 2 + 0.24), P(r * 0.7, len / 2 - 0.15), P(r * 0.62, 0), P(r * 0.6, -len / 3)];
  const g = new THREE.LatheGeometry(pts, 18);
  g.rotateX(Math.PI / 2);
  return g;
}

/** Merge static child meshes that share a material into one draw call each. */
export function mergeStatic(parent: THREE.Object3D) {
  const byMat = new Map<THREE.Material, THREE.Mesh[]>();
  for (const o of parent.children) {
    const m = o as THREE.Mesh;
    if (!m.isMesh || m.children.length || m.name || Array.isArray(m.material) || m.userData.keep) continue;
    const mat = m.material as THREE.Material;
    if (mat.transparent || (mat as THREE.ShaderMaterial).isShaderMaterial) continue;
    const list = byMat.get(mat) ?? [];
    list.push(m); byMat.set(mat, list);
  }
  for (const [mat, list] of byMat) {
    if (list.length < 2) continue;
    const geos = list.map((m) => { m.updateMatrix(); const g = m.geometry.clone(); g.applyMatrix4(m.matrix); return g; });
    const mm = new THREE.Mesh(mergeGeos(geos), mat);
    mm.castShadow = true; mm.receiveShadow = true;
    for (const m of list) parent.remove(m);
    parent.add(mm);
  }
}

export function buildAircraft(spec: AircraftSpec, liveryIdx = 0, withLights = false, hostileModel?: string): AircraftVisual {
  // scanned airframes on medium and up (the procedural jet stays as the low-quality / loading fallback)
  const mid = hostileModel ?? SPEC_MODEL[spec.id];
  if (mid && settings.quality !== 'low') {
    const asset = getModel(mid);
    if (asset) return buildModelJet(spec, asset, hostileModel ? -1 : liveryIdx, withLights, true);
    void loadModel(mid);
  }
  if (JET_BLUEPRINTS[spec.id]) {
    // detailed fighter airframes: texture size by quality (other aircraft get half), physical paint unless on low
    const q = settings.quality;
    const res = (q === 'low' ? 512 : q === 'medium' ? 1024 : 2048) / (withLights ? 1 : 2);
    return buildJet(spec, liveryIdx, withLights, Math.max(512, res), q !== 'low');
  }
  const G = spec.geom;
  const lv = spec.liveries[liveryIdx % spec.liveries.length];
  const root = new THREE.Group();
  const body = new THREE.Group();
  root.add(body);
  const liv = liveryTexture(spec, lv);
  const paint = new THREE.MeshPhysicalMaterial({ map: liv, normalMap: liv.userData.normal ?? null, normalScale: new THREE.Vector2(0.6, 0.6), metalness: lv.metal, roughness: lv.rough, clearcoat: G.style === 'airliner' || G.style === 'prop' ? 0.8 : 0.2, clearcoatRoughness: 0.18, sheen: 0 });
  const wingMat = new THREE.MeshPhysicalMaterial({ color: G.style === 'airliner' ? 0xd5d8dc : lv.base, metalness: lv.metal, roughness: lv.rough + 0.05, clearcoat: paint.clearcoat * 0.6 });
  const surfMat = wingMat.clone();
  surfMat.color.multiplyScalar(0.93);
  const finMat = new THREE.MeshPhysicalMaterial({ map: finTexture(spec, lv), metalness: lv.metal, roughness: lv.rough, clearcoat: paint.clearcoat });
  const darkMetal = new THREE.MeshStandardMaterial({ color: 0x2a2c30, metalness: 0.85, roughness: 0.35 });
  const tyre = new THREE.MeshStandardMaterial({ color: 0x1b1b1c, roughness: 0.93 });
  const chrome = new THREE.MeshStandardMaterial({ color: 0xdddddd, metalness: 1, roughness: 0.15 });
  const nacMat = new THREE.MeshPhysicalMaterial({ color: 0xdfe2e5, metalness: 0.15, roughness: 0.32, clearcoat: 0.6, clearcoatRoughness: 0.2 });
  const lipMat = new THREE.MeshStandardMaterial({ color: 0xd6dade, metalness: 1, roughness: 0.18 });
  const lipMetal = new THREE.MeshStandardMaterial({ color: 0x9aa0a6, metalness: 0.9, roughness: 0.3 });
  const ductMat = new THREE.MeshStandardMaterial({ color: 0x141518, roughness: 0.9, metalness: 0.1 });
  const nozMat = new THREE.MeshStandardMaterial({ color: 0x6d6862, metalness: 0.85, roughness: 0.4, flatShading: true });
  const spinMat = new THREE.MeshStandardMaterial({ color: 0x2a2c30, metalness: 0.6, roughness: 0.3 });
  const fanMat = new THREE.MeshStandardMaterial({ map: fanTexture(), metalness: 0.7, roughness: 0.35 });
  const smooth = (a: number, b: number, x: number) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
  const mesh = (g: THREE.BufferGeometry, m: THREE.Material, parent: THREE.Object3D = body) => { const o = new THREE.Mesh(g, m); o.castShadow = true; o.receiveShadow = true; parent.add(o); return o; };

  // Fuselage
  mesh(loftFuselage(spec), paint);

  // Wings
  const W = G.wing;
  const wingL = new THREE.Group(), wingR = new THREE.Group();
  body.add(wingL, wingR);
  const ailerons: Hinged[] = [], flaps: Hinged[] = [], elevators: Hinged[] = [], rudders: Hinged[] = [], airbrakes: Hinged[] = [];
  const camber = G.style === 'prop' || G.style === 'turboprop' || G.style === 'airliner' ? 0.02 : 0;
  const hc = 0.74, ff = W.flapFrac ?? 0.4;
  for (const side of [-1, 1]) {
    const grp = side < 0 ? wingL : wingR;
    const map = wingMap(W, side);
    mesh(surface(0, 1, 0, hc, 24, 22, W.thick, camber, map), wingMat, grp);
    const tipS = 0.94;
    mesh(surface(tipS, 1, hc, 1, 1, 6, W.thick, camber, map), wingMat, grp);
    const ail0 = Math.max(ff, 0.5);
    const a = map(ail0, hc, 0), b = map(tipS, hc, 0);
    ailerons.push(hinge(surface(ail0, tipS, hc, 1, 4, 6, W.thick, camber, map), a, b, surfMat, side, 20 * DEG, grp));
    if (ff > 0.05) {
      const f0 = 0.08;
      flaps.push(hinge(surface(f0, ff, hc, 1, 4, 6, W.thick, camber, map), map(f0, hc, 0), map(ff, hc, 0), surfMat, side, 38 * DEG, grp));
      if (ail0 > ff + 0.01) mesh(surface(ff, ail0, hc, 1, 2, 6, W.thick, camber, map), wingMat, grp);
      mesh(surface(0, f0, hc, 1, 1, 6, W.thick, camber, map), wingMat, grp);
    } else mesh(surface(0, ail0, hc, 1, 4, 6, W.thick, camber, map), wingMat, grp);
    // wing struts (high-wing light aircraft)
    if (G.struts) {
      const p0 = new THREE.Vector3(side * G.radius * 0.9, -G.radius * 0.8, W.z + W.root * 0.4);
      const p1 = map(0.55, 0.35, -0.05);
      const len = p0.distanceTo(p1);
      const st = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.04, len, 6), wingMat);
      st.position.copy(p0).add(p1).multiplyScalar(0.5);
      st.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), p1.clone().sub(p0).normalize());
      grp.add(st);
    }
    // missiles on rails for fighters
    if (spec.missiles > 0) {
      const per = spec.missiles / 2;
      for (let k = 0; k < per; k++) {
        const s = 0.35 + (k / Math.max(1, per - 1)) * 0.6;
        const p = map(Math.min(s, 0.97), 0.45, -0.6);
        const ms = new THREE.Group();
        const tube = new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.09, 2.9, 10), new THREE.MeshStandardMaterial({ color: 0xe8e8e8, roughness: 0.4, metalness: 0.3 }));
        tube.rotation.x = Math.PI / 2;
        const tip = new THREE.Mesh(new THREE.ConeGeometry(0.09, 0.35, 10), darkMetal);
        tip.rotation.x = -Math.PI / 2; tip.position.z = -1.6;
        const fins = new THREE.Mesh(new THREE.BoxGeometry(0.5, 0.02, 0.3), darkMetal); fins.position.z = 1.2;
        const fins2 = fins.clone(); fins2.rotation.z = Math.PI / 2;
        ms.add(tube, tip, fins, fins2);
        ms.position.copy(p); ms.position.y -= 0.18;
        ms.name = 'missile';
        ms.userData.slot = k * 2 + (side > 0 ? 1 : 0);
        grp.add(ms);
      }
    }
  }

  // Tail
  const tail = new THREE.Group();
  body.add(tail);
  const H = G.hstab;
  for (const side of [-1, 1]) {
    const map = wingMap(H, side);
    const allMoving = G.style === 'jet' || G.style === 'stealth';
    if (allMoving) {
      const a = map(0, 0.35, 0), b = map(1, 0.35, 0);
      elevators.push(hinge(surface(0.12, 1, 0, 1, 6, 10, H.thick, 0, map), a, b, surfMat, side, 22 * DEG, tail));
    } else {
      mesh(surface(0, 1, 0, 0.65, 6, 10, H.thick, 0, map), wingMat, tail);
      elevators.push(hinge(surface(0.04, 0.98, 0.65, 1, 4, 6, H.thick, 0, map), map(0.04, 0.65, 0), map(0.98, 0.65, 0), surfMat, side, 25 * DEG, tail));
    }
  }
  const V = G.vstab;
  const fins = V.twin ? [-1, 1] : [0];
  for (const f of fins) {
    const cant = (V.cant ?? 0) * DEG * f;
    const yb = G.radius * (G.style === 'stealth' ? 0.5 : 0.75) + (G.tailUp * G.radius) * 0.9;
    const vmap = (s: number, c: number, t: number) => {
      const chord = V.root + (V.tip - V.root) * s;
      const h = s * V.h;
      const v = new THREE.Vector3(t * chord, yb + h, V.z + h * Math.tan(V.sweep * DEG) + c * chord);
      v.applyAxisAngle(new THREE.Vector3(0, 0, 1), -cant);
      v.x += f * (V.twin ?? 0);
      return v;
    };
    mesh(surface(0, 1, 0, 0.68, 6, 10, 0.08, 0, vmap), finMat, tail);
    rudders.push(hinge(surface(0.06, 0.96, 0.68, 1, 4, 6, 0.08, 0, vmap), vmap(0.06, 0.68, 0), vmap(0.96, 0.68, 0), surfMat, 1, 25 * DEG, tail));
  }

  // Canopy / windows
  let canopy: THREE.Mesh | null = null;
  const C = G.canopy;
  const winMat = new THREE.MeshPhysicalMaterial({ color: 0x0b1117, metalness: 0.2, roughness: 0.05, clearcoat: 1, clearcoatRoughness: 0.03, envMapIntensity: 1.8 });
  const frameMat = new THREE.MeshStandardMaterial({ color: 0x24272b, metalness: 0.5, roughness: 0.45 });
  const pane = (map: (a: number, b: number) => [number, number], na = 6, nb = 6) => { const m = mesh(skinPatch(spec, map, na, nb, 0.012), winMat); m.castShadow = false; return m; };
  if (C.bubble) {
    const cg = canopyGeo(spec);
    const jetC = G.style === 'jet' || G.style === 'stealth';
    const glassMat = new THREE.MeshPhysicalMaterial({ color: G.style === 'stealth' ? 0xc4a15c : jetC ? 0x9aa39a : 0xa9c4d6, metalness: 0, roughness: 0.02, transparent: true, opacity: jetC ? 0.5 : 0.36, envMapIntensity: 2.6, clearcoat: 1, clearcoatRoughness: 0.02, depthWrite: false });
    canopy = new THREE.Mesh(cg.glass, glassMat); canopy.renderOrder = 2; body.add(canopy);
    for (const f of cg.frames) mesh(new THREE.TubeGeometry(f, 20, jetC ? 0.024 : 0.03, 5, false), frameMat);
    // dark cockpit coaming under the glass, ejection seat and pilot
    const cockZ0 = cg.zf + (cg.zr - cg.zf) * 0.1, cockZ1 = cg.zf + (cg.zr - cg.zf) * (jetC ? 0.7 : 0.8);
    const cw = (C.r * 0.62) / Math.max(0.3, sectionAtZ(spec, C.z).w);
    mesh(skinPatch(spec, (a, b) => [cockZ0 + (cockZ1 - cockZ0) * b, (a - 0.5) * 2 * Math.min(1.1, cw * 1.5)], 6, 10, 0.006), new THREE.MeshStandardMaterial({ color: 0x15181c, roughness: 0.8 }));
    const suit = new THREE.MeshStandardMaterial({ color: jetC ? 0x4a5240 : 0x3c4a5c, roughness: 0.85 });
    const helmetY = cg.topY - (jetC ? 0.27 : 0.24);
    const helmet = new THREE.Mesh(new THREE.SphereGeometry(0.15, 14, 10), new THREE.MeshStandardMaterial({ color: jetC ? 0xd9dad3 : 0x2d2f33, roughness: 0.35, metalness: 0.1 }));
    helmet.position.set(0, helmetY, cg.pilotZ);
    const visor = new THREE.Mesh(new THREE.SphereGeometry(0.152, 14, 8, -Math.PI * 0.42, Math.PI * 0.84, Math.PI * 0.32, Math.PI * 0.3), new THREE.MeshStandardMaterial({ color: 0x1a1408, metalness: 0.9, roughness: 0.1 }));
    visor.rotation.y = Math.PI; visor.position.copy(helmet.position);
    const torso = new THREE.Mesh(new THREE.CylinderGeometry(0.17, 0.21, 0.55, 10), suit);
    torso.position.set(0, helmetY - 0.4, cg.pilotZ + 0.08);
    const seat = new THREE.Mesh(new THREE.BoxGeometry(0.46, 0.78, 0.14), new THREE.MeshStandardMaterial({ color: 0x1c1e21, roughness: 0.7 }));
    seat.position.set(0, helmetY - 0.28, cg.pilotZ + 0.27); seat.rotation.x = -0.2;
    body.add(helmet, visor, torso, seat);
  } else if (G.style === 'prop') {
    // high-wing cabin: split windscreen, door and rear windows
    const S0 = sectionAtZ(spec, C.z);
    const zw0 = noseZ(G) + G.noseLen * 1.06, zw1 = G.wing.z - 0.02;
    for (const sd of [-1, 1]) {
      pane((a, b) => [zw0 + (zw1 - zw0) * b, sd * (0.03 + a * (0.98 - 0.1 * b))], 5, 6);
      const side = (z0: number, z1: number, th0: number, th1: number, slant = 0) => pane((a, b) => { const z = z0 + (z1 - z0) * a + slant * b; return [z, sd * (th0 + (th1 - th0) * b)]; }, 6, 4);
      side(zw1 - 0.02, zw1 + 0.78, 1.0, 1.5, -0.12);
      side(zw1 + 0.86, zw1 + 1.6, 1.0, 1.48);
      side(zw1 + 1.68, zw1 + 2.15, 1.05, 1.42, 0.1);
    }
    void S0;
  } else if (G.style === 'airliner' || G.style === 'turboprop') {
    // flight-deck windscreen on the curved nose: front, side and (transport) eyebrow panes with frame gaps between them
    const big = G.style === 'turboprop';
    const zN0 = noseZ(G), NL0 = G.noseLen;
    const row = (thA: number, thB: number, uLoA: number, uHiA: number, uLoB: number, uHiB: number) => {
      for (const sd of [-1, 1]) pane((a, b) => {
        const th = thA + (thB - thA) * a;
        const uLo = uLoA + (uLoB - uLoA) * a, uHi = uHiA + (uHiB - uHiA) * a;
        return [zN0 + NL0 * (uLo + (uHi - uLo) * b), sd * th];
      }, 6, 5);
    };
    if (!big) {
      row(0.05, 0.47, 0.27, 0.43, 0.3, 0.45);
      row(0.54, 0.93, 0.32, 0.47, 0.39, 0.53);
      row(1.0, 1.28, 0.43, 0.55, 0.47, 0.6);
    } else {
      row(0.04, 0.34, 0.24, 0.41, 0.25, 0.42);
      row(0.4, 0.72, 0.26, 0.43, 0.29, 0.45);
      row(0.78, 1.1, 0.31, 0.46, 0.36, 0.5);
      row(0.08, 0.5, 0.47, 0.55, 0.48, 0.56);
    }
  }

  // chin intake geometry (used by the intake and to seat the nose-gear doors under it)
  const hasChin = G.engines.some((e) => e.kind === 'jet' && (e as { intake?: string }).intake === 'chin');
  const noseGearZ = spec.gear.find((gg) => gg.nose)?.p[2] ?? 0;
  const chinZ0 = noseGearZ - 0.75;
  const chinSec = (t: number, k = 0) => {
    const R0 = G.radius;
    const yb0 = fuseBottom(spec, chinZ0);
    return { y: yb0 - R0 * 0.08 + R0 * 0.36 * smooth(0.3, 1, t), hw: R0 * 0.6 * (1 - 0.22 * t * t) - k, hh: R0 * 0.34 * (1 - 0.5 * smooth(0.4, 1, t)) - k };
  };
  const chinZ1 = W.z + W.root * 0.55;
  const belly = (z: number) => {
    const fb = fuseBottom(spec, z);
    if (!hasChin || z < chinZ0 || z > chinZ1) return fb;
    const c = chinSec((z - chinZ0) / (chinZ1 - chinZ0));
    return Math.min(fb, c.y - c.hh);
  };

  // Engines
  const props: AircraftVisual['props'] = [];
  const flames: THREE.Mesh[] = [];
  const nozzles: THREE.Vector3[] = [];
  const flameUniforms = { uThr: { value: 0 }, uAB: { value: 0 }, uTime: { value: 0 } };
  const flameMat = new THREE.ShaderMaterial({ uniforms: flameUniforms, vertexShader: flameVS, fragmentShader: flameFS, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide });
  const discTex = (() => {
    const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d')!;
    const gr = g.createRadialGradient(64, 64, 8, 64, 64, 64);
    gr.addColorStop(0, 'rgba(30,30,30,0.0)'); gr.addColorStop(0.3, 'rgba(40,40,40,0.25)'); gr.addColorStop(0.92, 'rgba(60,60,60,0.3)'); gr.addColorStop(0.97, 'rgba(240,200,40,0.5)'); gr.addColorStop(1, 'rgba(0,0,0,0)');
    g.fillStyle = gr; g.fillRect(0, 0, 128, 128);
    return new THREE.CanvasTexture(c);
  })();
  const bladeMat = new THREE.MeshStandardMaterial({ color: 0x1d1f22, metalness: 0.55, roughness: 0.45, side: THREE.DoubleSide });
  const tipMat = new THREE.MeshStandardMaterial({ color: 0xf2c200, roughness: 0.5, side: THREE.DoubleSide });
  const spinMat2 = new THREE.MeshPhysicalMaterial({ color: G.style === 'prop' ? lv.accent : 0x30343a, metalness: 0.3, roughness: 0.25, clearcoat: 0.8 });
  const makeProp = (x: number, y: number, z: number, r: number, blades: number, parent: THREE.Object3D) => {
    const hub = new THREE.Group(); hub.position.set(x, y, z);
    const rs = Math.min(r * 0.24, G.radius * 0.42), ls = rs * 1.9;
    const sp: THREE.Vector2[] = [];
    for (let i = 0; i <= 14; i++) { const u = i / 14; sp.push(new THREE.Vector2(rs * Math.pow(Math.max(0, 1 - u * u), 0.55) + 0.0001, u * ls)); }
    sp.unshift(new THREE.Vector2(0.0001, -0.02)); sp.splice(1, 0, new THREE.Vector2(rs * 0.98, -0.02));
    const spinG = new THREE.LatheGeometry(sp, 24); spinG.rotateX(-Math.PI / 2);
    const spin = new THREE.Mesh(spinG, spinMat2); spin.position.z = 0.04; spin.castShadow = true;
    hub.add(spin);
    const bl = new THREE.Group();
    for (let i = 0; i < blades; i++) {
      const b = new THREE.Mesh(bladeGeo(r, 0.08, 0.92), bladeMat);
      b.rotation.z = (i / blades) * Math.PI * 2;
      const tipM = new THREE.Mesh(bladeGeo(r, 0.92, 1.0), tipMat);
      tipM.rotation.copy(b.rotation);
      b.castShadow = true;
      bl.add(b, tipM);
    }
    hub.add(bl);
    const disc = new THREE.Mesh(new THREE.CircleGeometry(r * 1.02, 32), new THREE.MeshBasicMaterial({ map: discTex, transparent: true, depthWrite: false, side: THREE.DoubleSide }));
    hub.add(disc);
    parent.add(hub);
    props.push({ hub, blades: bl, disc });
  };
  for (const e of G.engines) {
    if (e.kind === 'prop') makeProp(0, 0, e.z, e.r, e.blades, body);
    else if (e.kind === 'turboprop') {
      const side = e.x < 0 ? wingL : wingR;
      const np: THREE.Vector2[] = [];
      for (let i = 0; i <= 20; i++) { const u = i / 20; np.push(new THREE.Vector2(0.0001 + 0.8 * (u < 0.18 ? 0.62 + 0.38 * Math.sin((u / 0.18) * Math.PI / 2) : 1 - 0.45 * Math.pow((u - 0.18) / 0.82, 1.8)), u * 6.8)); }
      const nacG = new THREE.LatheGeometry(np, 24); nacG.rotateX(Math.PI / 2);
      const nac = mesh(nacG, wingMat, side); nac.position.set(e.x, e.y - 0.38, e.z - 0.55);
      nac.scale.set(1, 1.12, 1);
      const scoop = mesh(new THREE.CapsuleGeometry(0.22, 1.1, 4, 10), wingMat, side); scoop.rotation.x = Math.PI / 2; scoop.position.set(e.x, e.y - 1.15, e.z + 0.6);
      const ex = mesh(new THREE.CylinderGeometry(0.16, 0.2, 0.7, 10, 1, true), darkMetal, side); ex.rotation.z = Math.PI / 2 * 0.0; ex.rotation.x = Math.PI / 2 - 0.5; ex.position.set(e.x + (e.x < 0 ? -0.62 : 0.62), e.y - 0.2, e.z + 2.4);
      makeProp(e.x, e.y - 0.3, e.z - 0.8, e.r, e.blades, side);
    } else if (e.kind === 'jet') {
      const parent = e.pod ? (e.x < 0 ? wingL : wingR) : body;
      if (e.pod) {
        const pts: THREE.Vector2[] = [];
        for (let i = 0; i <= 16; i++) { const t = i / 16; pts.push(new THREE.Vector2(e.r * (1 - 0.25 * Math.pow(t, 2)) * (i === 0 ? 0.92 : 1), -e.len / 2 + t * e.len)); }
        const nac = mesh(new THREE.LatheGeometry(pts, 32), nacMat, parent);
        nac.rotation.x = Math.PI / 2; nac.position.set(e.x, e.y, e.z);
        const lip = mesh(new THREE.TorusGeometry(e.r * 0.93, e.r * 0.075, 10, 32), lipMat, parent); lip.position.set(e.x, e.y, e.z - e.len / 2 + 0.02);
        const fan = new THREE.Mesh(new THREE.CircleGeometry(e.r * 0.9, 32), fanMat);
        fan.position.set(e.x, e.y, e.z - e.len / 2 + 0.3); fan.rotation.y = Math.PI; parent.add(fan);
        const sp = new THREE.Mesh(new THREE.ConeGeometry(e.r * 0.27, 0.7, 20), spinMat); sp.rotation.x = -Math.PI / 2; sp.position.set(e.x, e.y, e.z - e.len / 2 + 0.0); parent.add(sp);
        {
          // swept, thin pylon from the nacelle crown up into the wing underside
          const wy = W.y + Math.abs(e.x) * Math.tan(W.dihedral * DEG), wle = W.z + Math.abs(e.x) * Math.tan(W.sweep * DEG);
          const y0 = e.y + e.r * 0.8, y1 = wy + 0.05;
          const pmap = (s2: number, c: number, t: number) => {
            const zf = e.z - e.len / 2 + 0.9 + s2 * 0.9, zb = Math.max(wle + 2.2, e.z + e.len / 2 + 0.4) - s2 * 0.4;
            const ch = zb - zf;
            return new THREE.Vector3(e.x + t * ch, y0 + (y1 - y0) * s2, zf + c * ch);
          };
          mesh(surface(0, 1, 0, 1, 3, 10, 0.07, 0, pmap), nacMat, parent);
        }
        const noz = mesh(new THREE.CylinderGeometry(e.r * 0.56, e.r * 0.7, 1.0, 24), nozMat, parent); noz.rotation.x = Math.PI / 2; noz.position.set(e.x, e.y, e.z + e.len / 2 + 0.35);
        const plug = mesh(new THREE.ConeGeometry(e.r * 0.36, 1.1, 20), nozMat, parent); plug.rotation.x = Math.PI / 2; plug.position.set(e.x, e.y, e.z + e.len / 2 + 1.25);
        nozzles.push(new THREE.Vector3(e.x, e.y, e.z + e.len / 2 + 1));
      } else {
        const noz = mesh(nozzleGeo(e.r, e.len), nozMat, parent);
        noz.position.set(e.x, e.y, e.z);
        const inner = new THREE.Mesh(new THREE.CircleGeometry(e.r * 0.8, 20), new THREE.MeshBasicMaterial({ color: 0x0a0605 }));
        inner.position.set(e.x, e.y, e.z - e.len * 0.3); parent.add(inner);
        const glow = new THREE.Mesh(new THREE.CircleGeometry(e.r * 0.7, 20), new THREE.MeshBasicMaterial({ color: 0xff6a20, transparent: true, opacity: 0.0, toneMapped: false }));
        glow.position.set(e.x, e.y, e.z - e.len * 0.28); glow.name = 'nozzleGlow'; parent.add(glow);
        const fl = new THREE.Mesh(new THREE.CylinderGeometry(e.r * 0.25, e.r * 0.72, 9, 18, 8, true).translate(0, -4.5, 0), flameMat);
        fl.rotation.x = -Math.PI / 2; fl.position.set(e.x, e.y, e.z + e.len / 2 + 0.25);
        fl.frustumCulled = false;
        parent.add(fl);
        flames.push(fl);
        nozzles.push(new THREE.Vector3(e.x, e.y, e.z + e.len / 2 + 0.5));
        // intakes
        if (e.intake === 'chin') {
          // chin scoop ahead of the nose gear: oval mouth with a raked lip, fairing into the belly aft
          const R0 = G.radius, z0 = chinZ0, z1 = W.z + W.root * 0.55;
          mesh(ductGeo(z0, z1, (t) => chinSec(t)), wingMat);
          mesh(ductGeo(z0 + 0.012, z0 + 1.6, (t) => chinSec(t * 0.22, 0.05), 3, true), ductMat);
          const s0 = chinSec(0.2);
          const back = new THREE.Mesh(new THREE.PlaneGeometry(s0.hw * 2, s0.hh * 2), ductMat); back.position.set(0, s0.y, z0 + 1.55); back.rotation.y = Math.PI; body.add(back);
          mesh(ductGeo(z0 - 0.015, z0 + 0.03, (t) => { const a = chinSec(0); return { y: a.y, hw: a.hw - 0.03 * t, hh: a.hh - 0.03 * t }; }), lipMetal);
          // boundary-layer splitter between scoop and belly
          const sp = mesh(new THREE.BoxGeometry(0.04, 0.14, 1.2), wingMat); sp.position.set(0, chinSec(0.05).y + chinSec(0.05).hh - 0.02, z0 + 0.5);
          void R0;
        } else if (e.intake === 'side') {
          // caret intakes along the forward fuselage
          const sd = Math.sign(e.x), R0 = G.radius, z0 = -4.2, z1 = 3.0;
          const sec = (t: number, k = 0) => ({ x: sd * (R0 * 1.42 - 0.2 * t), y: -0.08 - 0.05 * t, hw: 0.42 * (1 - 0.35 * smooth(0.5, 1, t)) - k, hh: 0.5 * (1 - 0.3 * t) - k });
          mesh(ductGeo(z0, z1, (t) => sec(t), 1.6), wingMat);
          mesh(ductGeo(z0 + 0.01, z0 + 1.2, (t) => sec(t * 0.2, 0.04), 1.6, true), ductMat);
          const back = new THREE.Mesh(new THREE.PlaneGeometry(0.7, 0.85), ductMat); back.position.set(sd * R0 * 1.42, -0.09, z0 + 1.18); back.rotation.y = Math.PI; body.add(back);
        }
      }
    }
  }

  // Airbrake (fighters) — spine panel
  if (spec.brakeCD > 0 && G.style !== 'airliner') {
    const g = new THREE.BoxGeometry(G.radius * 1.1, 0.05, 1.6);
    const a = new THREE.Vector3(-G.radius * 0.55, G.radius * G.heightScale * 0.95, 1.0), b = new THREE.Vector3(G.radius * 0.55, G.radius * G.heightScale * 0.95, 1.0);
    g.translate(0, 0, 0.8 + 1.0);
    g.translate(0, G.radius * G.heightScale * 0.95, 0);
    airbrakes.push(hinge(g, a, b, paint, 1, 55 * DEG, body));
  } else if (G.style === 'airliner') {
    // spoilers on the wing upper surface
    for (const side of [-1, 1]) {
      const map = wingMap(W, side);
      airbrakes.push(hinge(surface(0.25, 0.6, 0.55, hc, 3, 4, W.thick * 0.6, 0, map), map(0.25, 0.55, 0.05), map(0.6, 0.55, 0.05), surfMat, side, 45 * DEG, side < 0 ? wingL : wingR));
    }
  }

  // ---- detail parts ----
  const R0 = G.radius, zNose = -G.length * 0.52;
  // wing-root fairings blend the wing into the fuselage (a high wing sits on the cabin roof instead)
  if (!G.highWing) for (const side of [-1, 1]) {
    const f = new THREE.Mesh(new THREE.SphereGeometry(1, 24, 14), paint);
    f.scale.set(R0 * 0.55, R0 * 0.32 * G.heightScale, W.root * 0.62);
    f.position.set(side * R0 * 0.72, W.y, W.z + W.root * 0.5);
    f.castShadow = true; body.add(f);
  }
  if (G.style === 'jet') {
    // leading-edge root extensions: thin ogee strakes from the cockpit sides into the wing root
    const tanS = Math.tan(W.sweep * DEG);
    const xIn = R0 * 0.55, xOut = R0 * 1.05 + 0.75;
    const zA = C.z - C.len * 0.25, zEnd = W.z + xOut * tanS + 0.05;
    for (const side of [-1, 1]) {
      const lmap = (s2: number, c: number, t: number) => {
        const x = xIn + (xOut - xIn) * s2;
        const zle = zA + (zEnd - zA) * Math.pow(s2, 1.7);
        const zte = W.z + W.root * 0.35;
        const ch = zte - zle;
        return new THREE.Vector3(side * x, W.y + 0.01 + t * ch * 0.5, zle + c * ch);
      };
      mesh(surface(0, 1, 0, 1, 10, 10, 0.05, 0, lmap), wingMat);
    }
  }
  if (G.style === 'jet' || G.style === 'stealth') {
    // pitot boom
    const pit = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.04, 1.4, 8), chrome);
    pit.rotation.x = Math.PI / 2; pit.position.set(0, 0, zNose - 0.6); body.add(pit);
    // centreline + wing fuel tanks and wingtip rails
    if (G.style === 'jet') {
      const tankMat = new THREE.MeshStandardMaterial({ color: (paint.color.getHex() & 0xfefefe) || 0x8d99a6, map: null, roughness: 0.45, metalness: 0.4 });
      tankMat.color.copy(new THREE.Color(lv.base));
      const tank = (x: number, y: number, z: number, r: number, l: number) => {
        const pts: THREE.Vector2[] = [];
        for (let i = 0; i <= 18; i++) { const t = i / 18; pts.push(new THREE.Vector2(r * Math.sin(Math.PI * Math.pow(t, 0.8)) ** 0.7, -l / 2 + t * l)); }
        const m = new THREE.Mesh(new THREE.LatheGeometry(pts, 18), tankMat); m.rotation.x = Math.PI / 2; m.position.set(x, y, z); m.castShadow = true; body.add(m);
        const py = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.35, l * 0.4), darkMetal); py.position.set(x, y + r + 0.12, z); body.add(py);
      };
      const half = W.span / 2;
      for (const sd of [-1, 1]) tank(sd * half * 0.44, W.y - 0.56, W.z + W.root * 0.4 + half * 0.44 * Math.tan((W.sweep * Math.PI) / 180) * 0.6, 0.31, 4.1);
    }
    // antennas
    const ant = new THREE.Mesh(new THREE.BoxGeometry(0.03, 0.35, 0.25), darkMetal); ant.position.set(0, R0 * G.heightScale + 0.15, 1.5); body.add(ant);
  }
  if (G.style === 'airliner') {
    // winglets
    const half = W.span / 2;
    const tip = new THREE.Vector3(half, W.y + half * Math.tan((W.dihedral * Math.PI) / 180), W.z + half * Math.tan((W.sweep * Math.PI) / 180));
    for (const sd of [-1, 1]) {
      // blended winglet: curves up out of the tip, swept and tapered
      const wmap = (s2: number, c: number, t: number) => {
        const bend = Math.sin(Math.min(1, s2 * 1.6) * Math.PI / 2);
        const chord = W.tip * (1 - 0.62 * s2);
        return new THREE.Vector3(sd * (tip.x - 0.02 + 0.32 * bend + t * chord * 0.6), tip.y + 2.3 * s2 * s2 * 0.6 + 2.3 * s2 * 0.4, tip.z + 1.25 * s2 + c * chord + W.tip * 0.1 * s2);
      };
      mesh(surface(0, 1, 0, 1, 8, 10, 0.09, 0, wmap), finMat, sd < 0 ? wingL : wingR);
    }
    // belly anti-collision light housing + APU exhaust
    const apu = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.25, 0.4, 12), darkMetal); apu.rotation.x = Math.PI / 2; apu.position.set(0, G.tailUp * R0, -zNose + 0.1); body.add(apu);
  }
  if (G.style === 'prop') {
    // cowling exhaust stubs + whip antenna
    for (const sd of [-1, 1]) { const ex = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.05, 0.3, 8), darkMetal); ex.rotation.z = Math.PI / 2; ex.position.set(sd * R0 * 0.85, -R0 * 0.4, zNose + G.noseLen * 0.7); body.add(ex); }
    const wh = new THREE.Mesh(new THREE.CylinderGeometry(0.01, 0.015, 0.9, 5), darkMetal); wh.position.set(0, R0 * G.heightScale + 0.4, 0.6); wh.rotation.x = -0.25; body.add(wh);
  }

  // Landing gear
  const gearMats = {
    strut: new THREE.MeshStandardMaterial({ color: G.style === 'stealth' ? 0xc9ccd0 : 0xdfe1e3, metalness: 0.25, roughness: 0.42 }),
    chrome, dark: darkMetal, tyre,
    hub: new THREE.MeshStandardMaterial({ color: G.style === 'prop' ? 0xe4e4e4 : 0xb9bec4, metalness: G.style === 'prop' ? 0.2 : 0.75, roughness: 0.32 }),
    door: wingMat,
    well: new THREE.MeshStandardMaterial({ color: 0x3a3e44, roughness: 0.75, metalness: 0.3, side: THREE.DoubleSide }),
    pant: wingMat,
  };
  const gear: GearVis[] = spec.gear.map((gd) => buildGearLeg(spec, gd, gearMats, body, belly));

  // Nav lights (points) + optional landing light
  const navG = new THREE.BufferGeometry();
  const tipL = wingMap(W, -1)(1, 0.5, 0), tipR = wingMap(W, 1)(1, 0.5, 0);
  const tailP = new THREE.Vector3(0, G.radius * 0.5, -G.length * 0.52 + G.length + 0.1);
  navG.setAttribute('position', new THREE.Float32BufferAttribute([tipL.x, tipL.y, tipL.z, tipR.x, tipR.y, tipR.z, tailP.x, tailP.y, tailP.z, tipL.x, tipL.y, tipL.z + 0.2, tipR.x, tipR.y, tipR.z + 0.2, 0, -G.radius, 0], 3));
  navG.setAttribute('color', new THREE.Float32BufferAttribute([1, 0.05, 0.05, 0.05, 1, 0.2, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0], 3));
  const nav = new THREE.Points(navG, new THREE.PointsMaterial({ size: 9, sizeAttenuation: false, map: GLOW, vertexColors: true, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false }));
  nav.frustumCulled = false;
  body.add(nav);
  let landingLight: THREE.SpotLight | null = null;
  if (withLights) {
    landingLight = new THREE.SpotLight(0xfff4e0, 0, 900, 0.32, 0.5, 1.2);
    landingLight.position.set(0, -G.radius * 0.6, -G.length * 0.3);
    landingLight.target.position.set(0, -G.length * 0.6, -G.length * 3);
    body.add(landingLight, landingLight.target);
  }

  root.traverse((o) => { if ((o as THREE.Mesh).isMesh) o.castShadow = o.castShadow || false; });
  return {
    root, body, ailerons, flaps, elevators, rudders, airbrakes, props, flames, nozzles, gear, nav, landingLight,
    wingL, wingR, tail, tipL, tipR, paint, canopy, radius: Math.max(G.length, W.span) / 2, flameUniforms,
  };
}
