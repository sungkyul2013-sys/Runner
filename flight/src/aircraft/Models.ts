import * as THREE from 'three';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import f22 from '../assets/models/f22.skm';
import f16 from '../assets/models/f16.skm';
import su57 from '../assets/models/su57.skm';
import f15e from '../assets/models/f15e.skm';
import rafale from '../assets/models/rafale.skm';

/**
 * Scanned fighter airframes (third-party models, see CREDITS) packed offline into `.skm`:
 * a JSON header (parts, pivots, fit data) followed by meshopt-compressed quantized vertex/index
 * buffers and WebP maps (albedo with insignia removed, tangent normals, metal/rough, paint mask).
 */
export interface ModelFit {
  length: number; span: number; zNose: number; zTail: number; yTop: number; yBot: number; yWing: number;
  gear: { x: number; z: number; bottom: number; r: number; n: number; nose: boolean }[];
  eye: [number, number, number]; tipL: [number, number, number]; tipR: [number, number, number];
  nozzles: { x: number; y: number; z: number; r: number }[];
  stations: { x: number; y: number; z: number; chord: number }[];
  hook: [number, number, number];
  canopy: { min: number[]; max: number[] };
}
export interface ModelPart { name: string; mat: 'paint' | 'glass' | 'hud'; geo: THREE.BufferGeometry; pivot?: [number, number, number]; side?: number }
export interface ModelAsset {
  id: string; parts: ModelPart[]; fit: ModelFit; lref: number;
  albedo: ImageBitmap | HTMLImageElement; mask: Uint8ClampedArray | null;
  normal: THREE.Texture; orm: THREE.Texture;
}

const DATA: Record<string, Uint8Array> = { f22, f16, su57, f15e, rafale };
/** Scanned airframes that replace the procedural ones (by spec id) */
export const SPEC_MODEL: Record<string, string> = { specter: 'f22', strix: 'f16' };
/** Airframes flown by hostile fighters */
export const HOSTILE_MODELS = ['su57', 'f15e', 'rafale'];

const cache = new Map<string, ModelAsset>();
const pending = new Map<string, Promise<ModelAsset | null>>();

export function getModel(id: string): ModelAsset | null { return cache.get(id) ?? null; }
export function loadModel(id: string): Promise<ModelAsset | null> {
  const hit = cache.get(id);
  if (hit) return Promise.resolve(hit);
  let p = pending.get(id);
  if (!p) {
    const data = DATA[id];
    p = data ? decode(id, data).then((a) => { cache.set(id, a); return a; }).catch((e) => { console.warn('model', id, e); return null; }) : Promise.resolve(null);
    pending.set(id, p);
  }
  return p;
}
export const preloadModels = (ids: string[]) => Promise.all(ids.map(loadModel));

async function image(bytes: Uint8Array, data: boolean): Promise<ImageBitmap | HTMLImageElement> {
  const blob = new Blob([bytes as BlobPart], { type: 'image/webp' });
  if (typeof createImageBitmap === 'function') {
    try { return await createImageBitmap(blob, data ? { colorSpaceConversion: 'none', premultiplyAlpha: 'none' } : {}); } catch { /* fall back to <img> */ }
  }
  return new Promise((res, rej) => {
    const im = new Image();
    im.onload = () => res(im); im.onerror = rej;
    im.src = URL.createObjectURL(blob);
  });
}

async function decode(id: string, buf: Uint8Array): Promise<ModelAsset> {
  const dv = new DataView(buf.buffer, buf.byteOffset, buf.byteLength);
  const jl = dv.getUint32(4, true);
  const head = JSON.parse(new TextDecoder().decode(buf.subarray(8, 8 + jl)));
  const base = 8 + jl;
  const blob = (r: [number, number]) => buf.subarray(base + r[0], base + r[0] + r[1]);
  await MeshoptDecoder.ready;
  const { min, max, umin, umax } = head as { min: number[]; max: number[]; umin: number[]; umax: number[] };
  const parts: ModelPart[] = head.parts.map((p: { name: string; mat: ModelPart['mat']; nv: number; ni: number; i32: boolean; v: [number, number]; i: [number, number]; pivot?: [number, number, number]; side?: number }) => {
    const vb = new Uint8Array(p.nv * 16);
    MeshoptDecoder.decodeVertexBuffer(vb, p.nv, 16, blob(p.v));
    const ib = new Uint8Array(p.ni * (p.i32 ? 4 : 2));
    MeshoptDecoder.decodeIndexBuffer(ib, p.ni, p.i32 ? 4 : 2, blob(p.i));
    const v = new DataView(vb.buffer);
    const pos = new Float32Array(p.nv * 3), nor = new Float32Array(p.nv * 3), uv = new Float32Array(p.nv * 2);
    for (let i = 0; i < p.nv; i++) {
      const o = i * 16;
      for (let a = 0; a < 3; a++) pos[i * 3 + a] = ((v.getInt16(o + a * 2, true) + 32768) / 65535) * (max[a] - min[a]) + min[a];
      const nx = v.getInt8(o + 8), ny = v.getInt8(o + 9), nz = v.getInt8(o + 10);
      const l = Math.hypot(nx, ny, nz) || 1;
      nor[i * 3] = nx / l; nor[i * 3 + 1] = ny / l; nor[i * 3 + 2] = nz / l;
      for (let a = 0; a < 2; a++) uv[i * 2 + a] = (v.getUint16(o + 12 + a * 2, true) / 65535) * (umax[a] - umin[a]) + umin[a];
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    g.setAttribute('normal', new THREE.BufferAttribute(nor, 3));
    g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    g.setIndex(new THREE.BufferAttribute(p.i32 ? new Uint32Array(ib.buffer) : new Uint16Array(ib.buffer), 1));
    g.computeBoundingSphere();
    return { name: p.name, mat: p.mat, geo: g, pivot: p.pivot, side: p.side };
  });
  const [albedo, nrm, orm, msk] = await Promise.all([image(blob(head.tex.albedo), false), image(blob(head.tex.normal), true), image(blob(head.tex.orm), true), image(blob(head.tex.mask), true)]);
  const tex = (im: ImageBitmap | HTMLImageElement) => {
    const t = new THREE.Texture(im as HTMLImageElement);
    t.flipY = false; t.colorSpace = THREE.NoColorSpace; t.anisotropy = 4; t.needsUpdate = true;
    return t;
  };
  // paint mask at albedo resolution (drives livery recolouring)
  let mask: Uint8ClampedArray | null = null;
  try {
    const c = document.createElement('canvas'); c.width = albedo.width; c.height = albedo.height;
    const g = c.getContext('2d', { willReadFrequently: true })!;
    g.drawImage(msk, 0, 0, c.width, c.height);
    const d = g.getImageData(0, 0, c.width, c.height).data;
    mask = new Uint8ClampedArray(c.width * c.height);
    for (let i = 0; i < mask.length; i++) mask[i] = d[i * 4];
  } catch { mask = null; }
  if ('close' in msk) msk.close();
  return { id, parts, fit: head.fit, lref: head.lref ?? 0.5, albedo, mask, normal: tex(nrm), orm: tex(orm) };
}

/* ---------- livery albedo: recolour the paint by luminance ratio, then our own markings ---------- */
export interface Marking { kind: 'roundel' | 'emblem'; x: number; y: number; r: number }
const albedoCache = new Map<string, THREE.Texture>();

export function modelAlbedo(a: ModelAsset, key: string, base: number | null, marks: Marking[], hostile: boolean): THREE.Texture {
  const k = `${a.id}:${key}`;
  const hit = albedoCache.get(k);
  if (hit) return hit;
  const W = a.albedo.width, H = a.albedo.height;
  const c = document.createElement('canvas'); c.width = W; c.height = H;
  const g = c.getContext('2d', { willReadFrequently: base !== null })!;
  g.drawImage(a.albedo, 0, 0);
  let paintL = a.lref;
  if (base !== null && a.mask) {
    const img = g.getImageData(0, 0, W, H), d = img.data, m = a.mask;
    const br = (base >> 16) & 255, bg = (base >> 8) & 255, bb = base & 255;
    const toLin = (v: number) => Math.pow(v / 255, 2.2);
    const lb = 0.2126 * toLin(br) + 0.7152 * toLin(bg) + 0.0722 * toLin(bb);
    const lr = Math.pow(a.lref, 2.2);
    for (let i = 0, j = 0; j < m.length; i += 4, j++) {
      const w = m[j] / 255;
      if (w < 0.02) continue;
      const L = (0.2126 * toLin(d[i]) + 0.7152 * toLin(d[i + 1]) + 0.0722 * toLin(d[i + 2])) / lr;
      const f = Math.pow(L, 1 / 2.2);
      d[i] += (Math.min(255, br * f) - d[i]) * w;
      d[i + 1] += (Math.min(255, bg * f) - d[i + 1]) * w;
      d[i + 2] += (Math.min(255, bb * f) - d[i + 2]) * w;
    }
    g.putImageData(img, 0, 0);
    paintL = Math.pow(lb, 1 / 2.2);
  }
  // fictional markings (low-visibility on our own jets, a red-ringed emblem on hostiles)
  const s = W / 1024;
  const ink = hostile ? 'rgba(150,26,24,0.9)' : paintL > 0.42 ? 'rgba(38,42,48,0.6)' : 'rgba(176,182,190,0.55)';
  for (const mk of marks) {
    g.save();
    g.translate(mk.x * s, mk.y * s);
    const R = mk.r * s;
    if (mk.kind === 'roundel') {
      if (hostile) { g.fillStyle = 'rgba(32,30,30,0.85)'; g.beginPath(); g.arc(0, 0, R, 0, Math.PI * 2); g.fill(); }
      g.strokeStyle = ink; g.lineWidth = R * 0.16; g.beginPath(); g.arc(0, 0, R * 0.92, 0, Math.PI * 2); g.stroke();
      g.fillStyle = hostile ? 'rgba(210,40,32,0.92)' : ink; g.beginPath();
      for (let i = 0; i < 10; i++) { const an = -Math.PI / 2 + (i * Math.PI) / 5, r = i % 2 ? R * 0.3 : R * 0.72; g.lineTo(Math.cos(an) * r, Math.sin(an) * r); }
      g.closePath(); g.fill();
    } else {
      // unit emblem: ringed arrowhead
      g.strokeStyle = ink; g.lineWidth = R * 0.12; g.beginPath(); g.arc(0, 0, R, 0, Math.PI * 2); g.stroke();
      g.fillStyle = ink; g.beginPath(); g.moveTo(0, -R * 0.7); g.lineTo(R * 0.5, R * 0.45); g.lineTo(0, R * 0.18); g.lineTo(-R * 0.5, R * 0.45); g.closePath(); g.fill();
    }
    g.restore();
  }
  const t = new THREE.CanvasTexture(c);
  t.flipY = false; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  albedoCache.set(k, t);
  return t;
}
