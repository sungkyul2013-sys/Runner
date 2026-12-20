import * as THREE from 'three';
import { ATMO_UNIFORMS, ATMO_GLSL } from './Atmosphere';
import { mulberry32, smoothstep, lerp } from '../core/math';

/** Side of the square cumulus field that wraps around the camera (m). */
const SPAN = 36000;
/** Common condensation level of the cumulus field (m). */
const BASE = 1450;

const smax = (a: number, b: number, k: number) => {
  const h = Math.max(k - Math.abs(a - b), 0) / k;
  return Math.max(a, b) + h * h * k * 0.25;
};

/** Small periodic value noise (period p lattice cells), [0,1]. */
function pnoise(x: number, y: number, px: number, py: number, seed: number): number {
  const ix = Math.floor(x), iy = Math.floor(y);
  const fx = x - ix, fy = y - iy;
  const ux = fx * fx * (3 - 2 * fx), uy = fy * fy * (3 - 2 * fy);
  const h = (i: number, j: number) => {
    i = ((i % px) + px) % px; j = ((j % py) + py) % py;
    let n = Math.imul(i, 374761393) ^ Math.imul(j, 668265263) ^ Math.imul(seed, 2246822519);
    n = Math.imul(n ^ (n >>> 13), 1274126177);
    return ((n ^ (n >>> 16)) & 0xffff) / 0xffff;
  };
  const a = h(ix, iy), b = h(ix + 1, iy), c = h(ix, iy + 1), d = h(ix + 1, iy + 1);
  return a + (b - a) * ux + (c - a) * uy + (a - b - c + d) * ux * uy;
}
/** Tileable fbm on the unit square: fx/fy lattice cells across the tile at the first octave. */
function tfbm(u: number, v: number, fx: number, fy: number, oct: number, seed: number): number {
  let s = 0, a = 0.5, n = 0;
  for (let o = 0; o < oct; o++) {
    s += pnoise(u * fx, v * fy, fx, fy, seed + o * 31) * a;
    n += a; a *= 0.5; fx *= 2; fy *= 2;
  }
  return s / n;
}

/**
 * Cumulus puff atlas (2×2 variants). Each variant is a cauliflower: a dome with a ring of bulges on its upper
 * rim and small lumps on those, built as a smooth union of sphere caps so the creases between lumps survive.
 * rg = surface normal in billboard space, b = thickness, a = coverage (wispy, noise-eroded edges).
 */
function puffAtlas(res: number): THREE.DataTexture {
  const S = res * 2;
  const out = new Uint8Array(S * S * 4);
  const H = new Float32Array(res * res);
  for (let v = 0; v < 4; v++) {
    const rnd = mulberry32(911 + v * 131);
    const cy = 0.4;
    const B: number[] = [0.5, cy, 0.24 + rnd() * 0.04, 0]; // x, y, r, base height
    const heightAt = (x: number, y: number) => {
      let h = 0;
      for (let k = 0; k < B.length; k += 4) {
        const dx = x - B[k], dy = y - B[k + 1], q = B[k + 2] * B[k + 2] - dx * dx - dy * dy;
        if (q > 0) h = Math.max(h, B[k + 3] + Math.sqrt(q));
      }
      return h;
    };
    const ring = (n: number, r0: number, r1: number, s0: number, s1: number, a0: number, a1: number, lift: number) => {
      const add: number[] = [];
      for (let i = 0; i < n; i++) {
        const a = (a0 + rnd() * (a1 - a0)) * Math.PI;
        const rr = r0 + rnd() * (r1 - r0);
        const x = 0.5 + Math.cos(a) * rr * 1.12, y = cy + Math.sin(a) * rr * 0.92;
        add.push(x, y, s0 + rnd() * (s1 - s0), heightAt(x, y) * lift);
      }
      B.push(...add);
    };
    ring(9 + Math.floor(rnd() * 5), 0.15, 0.25, 0.08, 0.15, -0.1, 1.1, 0.55);
    ring(16 + Math.floor(rnd() * 8), 0.24, 0.33, 0.035, 0.07, -0.02, 1.02, 0.8);
    ring(14, 0.08, 0.24, 0.03, 0.06, 0.1, 0.9, 0.9);
    let hmax = 0;
    for (let y = 0; y < res; y++) for (let x = 0; x < res; x++) {
      const u = (x + 0.5) / res, w = (y + 0.5) / res;
      let h = 0;
      for (let k = 0; k < B.length; k += 4) {
        const dx = u - B[k], dy = w - B[k + 1], r = B[k + 2];
        const q = r * r - dx * dx - dy * dy;
        if (q > 0) { const z = B[k + 3] + Math.sqrt(q); h = h > 0 ? smax(h, z, 0.018) : z; }
      }
      // flatten the underside: the puff is cut by the cloud base in world space, keep it soft here
      h *= smoothstep(cy - 0.3, cy - 0.12, w);
      if (h > 0) h += (tfbm(u, w, 24, 24, 3, v * 7 + 3) - 0.5) * 0.016;
      H[y * res + x] = Math.max(h, 0);
      hmax = Math.max(hmax, h);
    }
    const ox = (v & 1) * res, oy = (v >> 1) * res;
    const at = (x: number, y: number) => H[Math.min(Math.max(y, 0), res - 1) * res + Math.min(Math.max(x, 0), res - 1)];
    const k = res * 0.5;
    for (let y = 0; y < res; y++) for (let x = 0; x < res; x++) {
      const u = (x + 0.5) / res, w = (y + 0.5) / res;
      const h = H[y * res + x];
      let nx = -(at(x + 1, y) - at(x - 1, y)) * k, ny = -(at(x, y + 1) - at(x, y - 1)) * k;
      const l = Math.hypot(nx, ny, 1); nx /= l; ny /= l;
      // eroded, slightly wispy edges (more at the sides and bottom than on the sunlit cauliflower top)
      const er = (tfbm(u, w, 10, 10, 4, v * 5 + 11) - 0.5) * lerp(0.05, 0.022, smoothstep(cy, cy + 0.3, w));
      const al = smoothstep(0.004, 0.045, h + er);
      const o = ((oy + y) * S + ox + x) * 4;
      out[o] = al > 0 ? (nx * 0.5 + 0.5) * 255 : 128;
      out[o + 1] = al > 0 ? (ny * 0.5 + 0.5) * 255 : 128;
      out[o + 2] = Math.min(h / hmax, 1) * 255;
      out[o + 3] = al * 255;
    }
  }
  const t = new THREE.DataTexture(out, S, S, THREE.RGBAFormat);
  t.colorSpace = THREE.NoColorSpace;
  t.generateMipmaps = true;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  t.magFilter = THREE.LinearFilter;
  t.anisotropy = 4;
  t.needsUpdate = true;
  return t;
}

/** Tileable noise for the stratus deck (r: coverage, g: detail) and cirrus (b: streaks). */
function deckNoise(res: number) {
  const r = new Float32Array(res * res), g = new Float32Array(res * res);
  const data = new Uint8Array(res * res * 4);
  for (let y = 0; y < res; y++) for (let x = 0; x < res; x++) {
    const u = x / res, v = y / res, i = y * res + x;
    r[i] = tfbm(u, v, 4, 4, 5, 17);
    g[i] = tfbm(u, v, 8, 8, 4, 41);
    const b = tfbm(u, v, 2, 14, 4, 73);
    const o = i * 4;
    data[o] = r[i] * 255; data[o + 1] = g[i] * 255; data[o + 2] = b * 255; data[o + 3] = 255;
  }
  const t = new THREE.DataTexture(data, res, res, THREE.RGBAFormat);
  t.colorSpace = THREE.NoColorSpace;
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.generateMipmaps = true;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  t.magFilter = THREE.LinearFilter;
  t.anisotropy = 8;
  t.needsUpdate = true;
  return { tex: t, r, g, res };
}

/** Tileable billow relief for the top of the stratus deck: rg = normal (x,z), b = height. Worley domes at two scales. */
function billowTex(res: number): THREE.DataTexture {
  const worley = (cells: number, seed: number) => {
    const rnd = mulberry32(seed);
    const pts = new Float32Array(cells * cells * 2);
    for (let i = 0; i < pts.length; i++) pts[i] = rnd();
    const out = new Float32Array(res * res);
    for (let y = 0; y < res; y++) for (let x = 0; x < res; x++) {
      const u = (x / res) * cells, v = (y / res) * cells;
      const cx = Math.floor(u), cy = Math.floor(v);
      let d1 = 9;
      for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) {
        const gx = cx + i, gy = cy + j;
        const k = ((((gy % cells) + cells) % cells) * cells + (((gx % cells) + cells) % cells)) * 2;
        const dx = gx + pts[k] - u, dy = gy + pts[k + 1] - v;
        d1 = Math.min(d1, dx * dx + dy * dy);
      }
      const b = Math.max(0, 1 - Math.sqrt(d1) * 1.15);
      out[y * res + x] = Math.sqrt(b * (2 - b)); // round dome profile
    }
    return out;
  };
  const a = worley(7, 5), b = worley(17, 9);
  const H = new Float32Array(res * res);
  for (let i = 0; i < H.length; i++) {
    const x = i % res, y = (i / res) | 0;
    H[i] = a[i] * 0.62 + b[i] * 0.3 + tfbm(x / res, y / res, 16, 16, 3, 23) * 0.08;
  }
  const data = new Uint8Array(res * res * 4);
  const at = (x: number, y: number) => H[(((y % res) + res) % res) * res + (((x % res) + res) % res)];
  const k = res * 0.045;
  for (let y = 0; y < res; y++) for (let x = 0; x < res; x++) {
    let nx = -(at(x + 1, y) - at(x - 1, y)) * k, nz = -(at(x, y + 1) - at(x, y - 1)) * k;
    const l = Math.hypot(nx, nz, 1); nx /= l; nz /= l;
    const o = (y * res + x) * 4;
    data[o] = (nx * 0.5 + 0.5) * 255; data[o + 1] = (nz * 0.5 + 0.5) * 255; data[o + 2] = H[y * res + x] * 255; data[o + 3] = 255;
  }
  const t = new THREE.DataTexture(data, res, res, THREE.RGBAFormat);
  t.colorSpace = THREE.NoColorSpace;
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.generateMipmaps = true;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  t.magFilter = THREE.LinearFilter;
  t.anisotropy = 8;
  t.needsUpdate = true;
  return t;
}

interface Tower { x: number; z: number; w: number; h: number }
interface Cluster { x: number; z: number; base: number; seed: number; towers: Tower[] }

const DECK_SCALE = 1 / 9000;

/** Stratus deck presence (0..1) and altitude for a weather state — shared with the sky (clear above the deck). */
export function deckState(cover: number, overcast: number) {
  return { amt: smoothstep(0.7, 0.95, cover), y: lerp(3200, 2700, smoothstep(0.5, 0.9, overcast)) };
}

/**
 * Sky clouds: a wrapping field of cumulus built from sorted, lit billboard puffs (flat grey bases, sunlit
 * cauliflower tops, self-shadowing through the cluster, silver lining), plus a stratus deck for overcast
 * weather and a high cirrus layer. `densityAt` drives the in-cloud whiteout and turbulence.
 */
export class Clouds {
  readonly mesh = new THREE.Group();
  private cu: THREE.Mesh;
  private mat: THREE.ShaderMaterial;
  private deck: THREE.Mesh;
  private cirrus: THREE.Mesh;
  private deckMat: THREE.ShaderMaterial;
  private cirrusMat: THREE.ShaderMaterial;
  private noise: { tex: THREE.DataTexture; r: Float32Array; g: Float32Array; res: number };
  private clusters: Cluster[] = [];
  cover = 0.3;
  private deckAmt = 0;
  private deckY = 3000;
  private deckCov = 0.8;
  // per-instance source data and sorted upload buffers
  private n: number;
  private src: { off: Float32Array; data: Float32Array; rel: Float32Array; nrm: Float32Array };
  private attr: { off: THREE.InstancedBufferAttribute; data: THREE.InstancedBufferAttribute; rel: THREE.InstancedBufferAttribute; nrm: THREE.InstancedBufferAttribute };
  private keys: Float64Array;
  private lastSort = new THREE.Vector3(1e9, 0, 0);
  private lastCover = -1;
  private sinceSort = 0;

  constructor(clusterCount: number) {
    const lowQ = clusterCount <= 120; // low and medium presets skip the per-pixel crease tracing
    const rnd = mulberry32(1234);
    const off: number[] = [], data: number[] = [], rel: number[] = [], nrm: number[] = [];
    for (let c = 0; c < clusterCount; c++) {
      const cx = (rnd() - 0.5) * SPAN, cz = (rnd() - 0.5) * SPAN;
      const t = rnd();
      // 0 humilis (small, flat), 1 mediocris, 2 congestus (towering); bigger kinds only appear at higher cover
      const kind = t < 0.13 ? 2 : t < 0.55 ? 1 : 0;
      const W = kind === 2 ? 950 + rnd() * 550 : kind === 1 ? 650 + rnd() * 550 : 340 + rnd() * 320;
      const Hc = Math.min(W * (kind === 2 ? 0.95 + rnd() * 0.45 : kind === 1 ? 0.5 + rnd() * 0.25 : 0.3 + rnd() * 0.15), 1650);
      const base = BASE + (rnd() - 0.5) * 160;
      const seed = kind === 0 ? rnd() * 0.62 : kind === 1 ? 0.12 + rnd() * 0.78 : 0.42 + rnd() * 0.56;
      const nt = kind === 0 ? 1 + Math.floor(rnd() * 2) : 2 + Math.floor(rnd() * (kind === 2 ? 3 : 2));
      const towers: Tower[] = [];
      let We = 1;
      for (let i = 0; i < nt; i++) {
        const a = rnd() * Math.PI * 2, d = i === 0 ? 0 : (0.32 + rnd() * 0.38) * W;
        const tw = { x: cx + Math.cos(a) * d, z: cz + Math.sin(a) * d * 0.8, w: W * (i === 0 ? 0.62 : 0.36 + rnd() * 0.22), h: Hc * (i === 0 ? 1 : 0.5 + rnd() * 0.38) };
        towers.push(tw);
        We = Math.max(We, d + tw.w * 0.85);
      }
      this.clusters.push({ x: cx, z: cz, base, seed, towers });
      const push = (x: number, y: number, z: number, size: number, tw: Tower) => {
        const variant = Math.floor(rnd() * 4) + (rnd() < 0.5 ? 4 : 0);
        off.push(x, y, z);
        data.push(size, variant + 0.5 + (rnd() - 0.5) * 0.7, seed, We);
        rel.push((x - cx) / We, (y - base) / Hc, (z - cz) / We, Hc);
        nrm.push((x - tw.x) / tw.w, (y - base) / tw.h, (z - tw.z) / tw.w, base);
      };
      for (const tw of towers) {
        const np = (kind === 0 ? 4 : kind === 1 ? 6 : 8) + Math.floor(rnd() * 3) - (lowQ ? 1 : 0);
        for (let k = 0; k < np; k++) {
          // puffs on the dome surface: smaller toward the top, wide near the base
          const az = rnd() * Math.PI * 2, el = Math.asin(Math.pow(rnd(), 0.8)) * 0.92;
          const rr = 0.5 + rnd() * 0.32;
          const x = tw.x + Math.cos(el) * Math.cos(az) * tw.w * rr;
          const y = base + Math.sin(el) * tw.h * rr * 0.92 + tw.h * 0.06;
          const z = tw.z + Math.cos(el) * Math.sin(az) * tw.w * rr;
          push(x, y, z, Math.max(tw.w, tw.h * 0.55) * (0.78 + rnd() * 0.42) * (1 - 0.32 * Math.sin(el)), tw);
        }
        // crown
        push(tw.x + (rnd() - 0.5) * tw.w * 0.2, base + tw.h * (0.72 + rnd() * 0.08), tw.z + (rnd() - 0.5) * tw.w * 0.2, Math.max(tw.w, tw.h * 0.5) * (0.85 + rnd() * 0.25), tw);
        // a wide puff at the base fills the flat underside
        push(tw.x, base + tw.h * 0.12, tw.z, tw.w * (1.3 + rnd() * 0.3), tw);
      }
    }
    this.n = off.length / 3;
    this.src = { off: new Float32Array(off), data: new Float32Array(data), rel: new Float32Array(rel), nrm: new Float32Array(nrm) };
    this.keys = new Float64Array(this.n);
    const mk = (a: Float32Array, s: number) => {
      const at = new THREE.InstancedBufferAttribute(new Float32Array(a.length), s);
      at.setUsage(THREE.DynamicDrawUsage);
      return at;
    };
    this.attr = { off: mk(this.src.off, 3), data: mk(this.src.data, 4), rel: mk(this.src.rel, 4), nrm: mk(this.src.nrm, 4) };
    const quad = new THREE.PlaneGeometry(1, 1);
    const g = new THREE.InstancedBufferGeometry();
    g.index = quad.index;
    g.setAttribute('position', quad.getAttribute('position'));
    g.setAttribute('uv', quad.getAttribute('uv'));
    g.setAttribute('aOff', this.attr.off);
    g.setAttribute('aData', this.attr.data);
    g.setAttribute('aRel', this.attr.rel);
    g.setAttribute('aNrm', this.attr.nrm);
    g.instanceCount = 0;

    const shared = {
      uSun: { value: new THREE.Vector3(0, 1, 0) },
      uSunCol: { value: new THREE.Color(1, 1, 1) },
      uAmb: { value: new THREE.Color(0.6, 0.65, 0.75) },
      uAmbLow: { value: new THREE.Color(0.3, 0.32, 0.36) },
      uDark: { value: 0 },
      uFlash: { value: 0 },
      uGain: { value: 1.4 },
    };
    this.mat = new THREE.ShaderMaterial({
      transparent: true,
      depthWrite: false,
      defines: lowQ ? {} : { CLOUD_TRACE: 1 },
      uniforms: {
        ...shared,
        ...ATMO_UNIFORMS,
        uTex: { value: puffAtlas(lowQ ? 128 : 256) },
        uCam: { value: new THREE.Vector3() },
        uCover: { value: 0.3 },
        uSpan: { value: SPAN },
      },
      vertexShader: /* glsl */ `
        #include <common>
        #include <logdepthbuf_pars_vertex>
        attribute vec3 aOff; attribute vec4 aData; attribute vec4 aRel; attribute vec4 aNrm;
        uniform vec3 uCam; uniform vec3 uSun; uniform float uSpan; uniform float uCover;
        varying vec2 vUv; varying vec2 vCell; varying vec3 vRel; varying vec3 vAx; varying vec3 vAy; varying vec3 vNc;
        varying float vFade; varying float vFlat; varying float vH; varying float vChord;
        void main(){
          vec3 c = aOff;
          c.xz = mod(c.xz - uCam.xz + uSpan * 0.5, uSpan) - uSpan * 0.5 + uCam.xz;
          float sz = aData.x * step(aData.z, uCover) * (0.8 + uCover * 0.32);
          float var = floor(aData.y), r = (fract(aData.y) - 0.5) * 0.9;
          float mir = var >= 4.0 ? -1.0 : 1.0;
          var = mod(var, 4.0);
          vec2 cell = vec2(mod(var, 2.0), floor(var * 0.5));
          vUv = (vec2(mir < 0.0 ? 1.0 - uv.x : uv.x, uv.y) * 0.98 + 0.01 + cell) * 0.5;
          vCell = cell * 0.5;
          float cr = cos(r), sr = sin(r);
          vec2 p = vec2(position.x * cr - position.y * sr, position.x * sr + position.y * cr);
          vec3 camR = vec3(viewMatrix[0][0], viewMatrix[1][0], viewMatrix[2][0]);
          vec3 camU = vec3(viewMatrix[0][1], viewMatrix[1][1], viewMatrix[2][1]);
          vAx = (camR * cr + camU * sr) * mir;
          vAy = camU * cr - camR * sr;
          vec3 wp = c + (camR * p.x + camU * p.y) * sz;
          vFlat = wp.y - aNrm.w;
          vH = vFlat / aRel.w;
          vRel = wp - cameraPosition;
          vNc = normalize(aNrm.xyz * vec3(1.0, 1.1, 1.0) + vec3(0.0, 0.32, 0.0));
          // optical path toward the light through the cluster's half-ellipsoid, in cluster-normalised space
          vec3 Ld = normalize(vec3(uSun.x, uSun.y * aData.w / aRel.w, uSun.z));
          float b = dot(aRel.xyz, Ld), q = dot(aRel.xyz, aRel.xyz) - 1.0, disc = b * b - q, s = sqrt(max(disc, 0.0));
          vChord = q > 0.0 ? (b < 0.0 && disc > 0.0 ? 2.0 * s : 0.0) : max(s - b, 0.0);
          float dist = length(c - cameraPosition);
          vFade = smoothstep(sz * 0.12, sz * 0.62, dist) * (1.0 - smoothstep(uSpan * 0.36, uSpan * 0.49, length(c.xz - uCam.xz)));
          gl_Position = projectionMatrix * viewMatrix * vec4(wp, 1.0);
          #include <logdepthbuf_vertex>
        }`,
      fragmentShader: /* glsl */ `
        #include <logdepthbuf_pars_fragment>
        uniform sampler2D uTex; uniform vec3 uSun; uniform vec3 uSunCol; uniform vec3 uAmb; uniform vec3 uAmbLow;
        uniform float uDark; uniform float uFlash; uniform float uGain;
        ${ATMO_GLSL}
        varying vec2 vUv; varying vec2 vCell; varying vec3 vRel; varying vec3 vAx; varying vec3 vAy; varying vec3 vNc;
        varying float vFade; varying float vFlat; varying float vH; varying float vChord;
        void main(){
          #include <logdepthbuf_fragment>
          vec4 t = texture2D(uTex, vUv);
          float a = t.a * vFade * smoothstep(-12.0, 48.0, vFlat);
          if (a < 0.004) discard;
          vec3 V = normalize(vRel);
          vec2 nt = t.rg * 2.0 - 1.0;
          vec3 Np = normalize(vAx * nt.x + vAy * nt.y - V * sqrt(max(1.0 - dot(nt, nt), 0.04)));
          vec3 N = normalize(vNc * 0.8 + Np);
          float ndl = dot(N, uSun);
          float b = t.b;
          // cluster-scale self shadow (optical path through the cloud toward the light)
          float trans = exp(-1.8 * vChord);
          // puff-scale: trace the puff's thickness field toward the light (soft shadows in the cauliflower creases;
          // light from behind sinks into the puff, so thick cores go dark and thin edges glow)
          float lz = dot(uSun, -V);
          vec2 ld = vec2(dot(uSun, vAx), dot(uSun, vAy));
          float hl = max(length(ld), 1e-3);
          float occ = 0.0;
          #ifdef CLOUD_TRACE
          vec2 st = ld / hl * 0.021;
          float rise = lz / hl * 0.14;
          vec2 lo = vCell + 0.006, hi = vCell + 0.494;
          for (int i = 1; i <= 4; i++) {
            float fi = float(i);
            occ += max(texture2D(uTex, clamp(vUv + st * fi, lo, hi)).b - (b + rise * fi), 0.0);
          }
          occ *= 1.6;
          #else
          occ = max(-lz, 0.0) * b * 2.0;
          #endif
          float vis = trans * exp(-2.2 * occ);
          float direct = vis * (0.45 + 0.55 * clamp(ndl * 0.6 + 0.4, 0.0, 1.0));
          // light scattered around inside the cloud: keeps the shaded side luminous, darker in thick cores
          float ms = 0.2 * (0.35 + 0.65 * trans) * (1.0 - 0.45 * b);
          // forward scattering: silver lining on thin edges when looking toward the light
          float fwd = pow(max(dot(V, uSun), 0.0), 5.0);
          float silver = fwd * (1.0 - b) * (1.0 - t.a * 0.5) * 2.4 * (0.3 + 0.7 * trans);
          float h = clamp(vH, 0.0, 1.0);
          vec3 amb = mix(uAmbLow, uAmb, clamp(N.y * 0.5 + 0.5, 0.0, 1.0)) * mix(0.62, 1.0, smoothstep(0.0, 0.7, h));
          vec3 col = amb + uSunCol * uGain * (direct * (1.0 + 0.4 * fwd) + ms + silver);
          col *= mix(0.72, 1.0, smoothstep(0.0, 120.0, vFlat)); // flat grey base
          col = mix(col, col * 0.58, uDark);
          col += vec3(0.8, 0.85, 1.0) * uFlash * 1.5;
          col = atmoApply(col, vRel);
          gl_FragColor = vec4(col, a * 0.96);
        }`,
    });
    this.cu = new THREE.Mesh(g, this.mat);
    this.cu.frustumCulled = false;
    this.cu.renderOrder = 5;

    // stratus deck + cirrus: one horizontal plane each, following the camera
    this.noise = deckNoise(lowQ ? 128 : 256);
    const billow = billowTex(lowQ ? 128 : 256);
    const layer = (kind: number, R: number) => {
      const m = new THREE.ShaderMaterial({
        transparent: true,
        depthWrite: false,
        uniforms: {
          ...shared,
          ...ATMO_UNIFORMS,
          uNoise: { value: this.noise.tex },
          uBillow: { value: billow },
          uKind: { value: kind },
          uY: { value: 3000 },
          uR: { value: R },
          uCov: { value: 0.5 },
          uAlpha: { value: 0 },
          uScale: { value: kind ? 1 / 16000 : DECK_SCALE },
          uRot: { value: new THREE.Vector2(1, 0) },
        },
        vertexShader: /* glsl */ `
          #include <common>
          #include <logdepthbuf_pars_vertex>
          varying vec3 vW;
          void main(){
            vec4 w = modelMatrix * vec4(position, 1.0);
            vW = w.xyz;
            gl_Position = projectionMatrix * viewMatrix * w;
            #include <logdepthbuf_vertex>
          }`,
        fragmentShader: /* glsl */ `
          #include <logdepthbuf_pars_fragment>
          uniform sampler2D uNoise; uniform sampler2D uBillow; uniform vec3 uSun; uniform vec3 uSunCol; uniform vec3 uAmb; uniform vec3 uAmbLow;
          uniform float uDark; uniform float uFlash; uniform float uGain;
          uniform float uKind; uniform float uY; uniform float uR; uniform float uCov; uniform float uAlpha; uniform float uScale;
          uniform vec2 uRot;
          ${ATMO_GLSL}
          varying vec3 vW;
          float cov(vec2 p) { return texture2D(uNoise, p).r * 0.68 + texture2D(uNoise, p * 3.3 + 0.37).g * 0.32; }
          void main(){
            #include <logdepthbuf_fragment>
            vec3 rel = vW - cameraPosition;
            float fade = (1.0 - smoothstep(uR * 0.8, uR * 0.99, length(rel.xz))) * smoothstep(40.0, 260.0, abs(rel.y));
            vec2 p = vW.xz * uScale;
            vec3 col; float a;
            if (uKind < 0.5) {
              float n = cov(p);
              float c = smoothstep(0.9 - uCov, 1.25 - uCov, n);
              a = c * uAlpha * fade;
              if (a < 0.003) discard;
              vec4 b1 = texture2D(uBillow, p * 2.3 + 0.13), b2 = texture2D(uBillow, p * 6.1 + 0.71);
              float hb = b1.b * 0.65 + b2.b * 0.35;
              if (cameraPosition.y > uY) {
                // sunlit billows: round domes, bluish shade in the valleys between them
                vec2 g = (b1.rg - 0.5) * 1.3 + (b2.rg - 0.5) * 0.7;
                vec3 N = normalize(vec3(g.x, 0.55 + 0.35 * c, g.y));
                float ndl = clamp(dot(N, uSun), 0.0, 1.0);
                float occl = mix(0.55, 1.0, hb) * (0.6 + 0.4 * c);
                col = uAmb * (0.4 + 0.45 * occl) + uSunCol * uGain * ndl * occl;
              } else {
                // ceiling seen from below: thick parts dark, thin parts glow with transmitted light
                float thick = clamp(smoothstep(0.25, 0.8, n) * 0.75 + hb * 0.35, 0.0, 1.0);
                col = uAmbLow * (1.45 - 0.85 * thick) + uSunCol * uGain * 0.22 * (1.0 - thick) * max(uSun.y, 0.0);
              }
              // the deck runs to the horizon: blend into the haze before its edge
              col = mix(col, atmoInscatter(normalize(rel)), smoothstep(uR * 0.3, uR * 0.85, length(rel.xz)));
            } else {
              vec2 q = vec2(p.x * uRot.x - p.y * uRot.y, p.x * uRot.y + p.y * uRot.x);
              float n = texture2D(uNoise, q).b * 0.72 + texture2D(uNoise, q * 2.7 + 0.21).b * 0.28;
              float c = smoothstep(1.0 - uCov, 1.0 - uCov + 0.36, n);
              a = c * uAlpha * fade;
              if (a < 0.003) discard;
              col = uAmb * 0.8 + uSunCol * uGain * 0.7;
            }
            col = mix(col, col * 0.6, uDark);
            col += vec3(0.8, 0.85, 1.0) * uFlash;
            col = atmoApply(col, rel);
            gl_FragColor = vec4(col, a);
          }`,
      });
      const geo = new THREE.PlaneGeometry(2 * R, 2 * R).rotateX(-Math.PI / 2);
      const mesh = new THREE.Mesh(geo, m);
      mesh.frustumCulled = false;
      return { mesh, m };
    };
    const d = layer(0, 90000), ci = layer(1, 90000);
    this.deck = d.mesh; this.deckMat = d.m;
    this.cirrus = ci.mesh; this.cirrusMat = ci.m;
    this.cirrusMat.uniforms.uY.value = 9000;
    this.cirrusMat.uniforms.uCov.value = 0.6;
    this.cirrus.position.y = 9000;
    const ang = 0.6;
    this.cirrusMat.uniforms.uRot.value.set(Math.cos(ang), Math.sin(ang));
    this.mesh.add(this.cirrus, this.cu, this.deck);
  }

  update(cam: THREE.Vector3, sunDir: THREE.Vector3, sun: THREE.DirectionalLight, moon: THREE.DirectionalLight, horizon: THREE.Color, cover: number, overcast: number, night: number, flash: number) {
    const u = this.mat.uniforms;
    this.cover = cover;
    u.uCam.value.copy(cam);
    // light from the sun by day, from the moon (opposite direction) by night
    if (night < 0.5) {
      u.uSun.value.copy(sunDir);
      u.uSunCol.value.copy(sun.color).multiplyScalar((sun.intensity / Math.PI) * 0.9);
    } else {
      u.uSun.value.copy(sunDir).negate();
      u.uSunCol.value.copy(moon.color).multiplyScalar((moon.intensity / Math.PI) * 0.9);
    }
    u.uAmb.value.copy(horizon).multiplyScalar(1.2);
    u.uAmbLow.value.copy(horizon).multiplyScalar(0.6);
    u.uCover.value = cover;
    u.uDark.value = overcast;
    u.uFlash.value = flash;

    // stratus deck for overcast skies, lower and denser as the weather worsens; cirrus on fair days
    const ds = deckState(cover, overcast);
    this.deckAmt = ds.amt;
    this.deckY = ds.y;
    this.deckCov = 0.62 + 0.38 * overcast;
    const du = this.deckMat.uniforms;
    du.uAlpha.value = this.deckAmt * 0.97;
    du.uY.value = this.deckY;
    du.uCov.value = this.deckCov;
    this.deck.visible = this.deckAmt > 0.01;
    this.deck.position.set(cam.x, this.deckY, cam.z);
    // whichever layer is nearer the camera draws last
    this.deck.renderOrder = cam.y > this.deckY ? 6 : 4;
    const cir = smoothstep(0.05, 0.3, cover) * (1 - smoothstep(0.75, 0.95, cover));
    this.cirrusMat.uniforms.uAlpha.value = cir * 0.55;
    this.cirrus.visible = cir > 0.01;
    this.cirrus.position.set(cam.x, 9000, cam.z);
    this.cirrus.renderOrder = cam.y > 9000 ? 7 : 3;

    this.sort(cam, cover);
  }

  /** Back-to-front order for the visible puffs (re-sorted when the camera has moved or the cover changed). */
  private sort(cam: THREE.Vector3, cover: number) {
    this.sinceSort++;
    if (cam.distanceToSquared(this.lastSort) < 400 && Math.abs(cover - this.lastCover) < 0.004 && this.sinceSort < 90) return;
    this.lastSort.copy(cam); this.lastCover = cover; this.sinceSort = 0;
    const { off, data, rel, nrm } = this.src;
    const keys = this.keys, H = SPAN * 0.5;
    let n = 0;
    for (let i = 0; i < this.n; i++) {
      if (data[i * 4 + 2] > cover) continue;
      const dx = ((((off[i * 3] - cam.x + H) % SPAN) + SPAN) % SPAN) - H;
      const dz = ((((off[i * 3 + 2] - cam.z + H) % SPAN) + SPAN) % SPAN) - H;
      const dy = off[i * 3 + 1] - cam.y;
      keys[n++] = Math.floor(Math.sqrt(dx * dx + dy * dy + dz * dz)) * 16384 + i;
    }
    const sk = keys.subarray(0, n).sort();
    const A = this.attr;
    const o3 = A.off.array as Float32Array, d4 = A.data.array as Float32Array, r4 = A.rel.array as Float32Array, n4 = A.nrm.array as Float32Array;
    for (let j = 0; j < n; j++) {
      const i = sk[n - 1 - j] % 16384;
      o3[j * 3] = off[i * 3]; o3[j * 3 + 1] = off[i * 3 + 1]; o3[j * 3 + 2] = off[i * 3 + 2];
      for (let k = 0; k < 4; k++) { d4[j * 4 + k] = data[i * 4 + k]; r4[j * 4 + k] = rel[i * 4 + k]; n4[j * 4 + k] = nrm[i * 4 + k]; }
    }
    for (const at of [A.off, A.data, A.rel, A.nrm]) {
      at.clearUpdateRanges();
      at.addUpdateRange(0, n * at.itemSize);
      at.needsUpdate = true;
    }
    (this.cu.geometry as THREE.InstancedBufferGeometry).instanceCount = n;
  }

  /** Stratus deck coverage at a world position (matches the shader). */
  private deckCover(x: number, z: number): number {
    const { r, g, res } = this.noise;
    const smp = (arr: Float32Array, u: number, v: number) => {
      u = (u - Math.floor(u)) * res - 0.5; v = (v - Math.floor(v)) * res - 0.5;
      const x0 = Math.floor(u), y0 = Math.floor(v), fx = u - x0, fy = v - y0;
      const X0 = ((x0 % res) + res) % res, Y0 = ((y0 % res) + res) % res, X1 = (X0 + 1) % res, Y1 = (Y0 + 1) % res;
      const a = arr[Y0 * res + X0], b = arr[Y0 * res + X1], c = arr[Y1 * res + X0], d = arr[Y1 * res + X1];
      return a + (b - a) * fx + (c - a) * fy + (a - b - c + d) * fx * fy;
    };
    const px = x * DECK_SCALE, pz = z * DECK_SCALE;
    const n = smp(r, px, pz) * 0.68 + smp(g, px * 3.3 + 0.37, pz * 3.3 + 0.37) * 0.32;
    return smoothstep(0.9 - this.deckCov, 1.25 - this.deckCov, n);
  }

  /** 0..1 — how deep inside a cloud the point is (used for whiteout + turbulence). */
  densityAt(p: THREE.Vector3): number {
    let best = 0;
    const H = SPAN * 0.5;
    for (const c of this.clusters) {
      if (c.seed > this.cover) continue;
      const dy = p.y - c.base;
      if (dy < -40) continue;
      for (const t of c.towers) {
        const dx = ((((p.x - t.x + H) % SPAN) + SPAN) % SPAN) - H;
        const dz = ((((p.z - t.z + H) % SPAN) + SPAN) % SPAN) - H;
        if (Math.abs(dx) > t.w || Math.abs(dz) > t.w || dy > t.h) continue;
        const d = Math.sqrt((dx * dx + dz * dz) / (t.w * t.w) + (dy * dy) / (t.h * t.h));
        if (d < 1) best = Math.max(best, Math.min(1, (1 - d) * 1.6));
      }
    }
    if (this.deckAmt > 0.01) {
      const dy = Math.abs(p.y - this.deckY);
      if (dy < 260) best = Math.max(best, this.deckAmt * this.deckCover(p.x, p.z) * (1 - smoothstep(90, 260, dy)));
    }
    return best;
  }
}
