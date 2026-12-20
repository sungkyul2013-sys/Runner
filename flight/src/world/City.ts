// Seoul from OpenStreetMap — © OpenStreetMap contributors (ODbL).
// Buildings stand on the real terrain; the city is split into 4 km tiles that are generated on demand (nearest first, time-sliced)
// and drawn with distance LOD: skyline buildings far away, everything else and the roads only nearby.
// One per-building state texture (indexed by a global building id) drives collapse in the vertex shader.
import * as THREE from 'three';
import { terrainHeight } from './WorldDef';
import { mulberry32, hash01 } from '../core/math';
import { LightField, asphaltTexture } from './Airport';
import { seoul, polyArea, waterDist, type OsmBuilding, type OsmRoad } from './SeoulData';
import type { Effects } from '../combat/Effects';

export interface Building {
  id: number; x: number; z: number; w: number; d: number; h: number;
  /** ground level (lowest corner) and the collapse pivot */
  y0: number; base: number;
  hp: number; maxHp: number; alive: boolean; collapse: number; target: boolean;
  ready: boolean; skip: boolean; major: boolean;
}

const STATE_W = 128;
const TILE = 4096;

/** 4-style facade atlas (256px columns): 0 glass office · 1 Korean apartment · 2 commercial ribbon · 3 low-rise brick. */
function facadeTextures() {
  const T = 256, W = T * 4, H = 512, rows = 16, rh = H / rows;
  const c = document.createElement('canvas'), e = document.createElement('canvas');
  c.width = e.width = W; c.height = e.height = H;
  const g = c.getContext('2d')!, ge = e.getContext('2d')!;
  const r = mulberry32(11);
  ge.fillStyle = '#000'; ge.fillRect(0, 0, W, H);
  const lit = (x: number, y: number, w: number, h: number, p: number) => {
    if (r() > p) return;
    const warm = r();
    ge.fillStyle = warm < 0.7 ? `rgb(255,${185 + r() * 45},${105 + r() * 55})` : `rgb(${165 + r() * 40},${205 + r() * 30},255)`;
    ge.fillRect(x, y, w, h);
  };
  // 0 — curtain-wall office: continuous glass, slim mullions, sky reflection gradient
  {
    const x0 = 0;
    const grd = g.createLinearGradient(0, 0, 0, H);
    grd.addColorStop(0, '#2c3d4e'); grd.addColorStop(0.5, '#1d2a37'); grd.addColorStop(1, '#2a3a48');
    g.fillStyle = grd; g.fillRect(x0, 0, T, H);
    for (let y = 0; y < rows; y++) {
      g.fillStyle = 'rgba(160,190,215,0.10)'; g.fillRect(x0, y * rh, T, 3);
      for (let x = 0; x < 8; x++) { g.fillStyle = `rgba(120,150,180,${0.04 + r() * 0.08})`; g.fillRect(x0 + x * 32 + 2, y * rh + 4, 28, rh - 6); lit(x0 + x * 32 + 2, y * rh + 4, 28, rh - 6, 0.45); }
    }
    g.fillStyle = 'rgba(200,215,230,0.35)';
    for (let x = 0; x <= 8; x++) g.fillRect(x0 + x * 32 - 1, 0, 2, H);
  }
  // 1 — Korean apartment block: white walls, balcony bands, stair-core stripe
  {
    const x0 = T;
    g.fillStyle = '#e8e4dc'; g.fillRect(x0, 0, T, H);
    for (let y = 0; y < rows; y++) {
      const yy = y * rh;
      g.fillStyle = '#d4cfc6'; g.fillRect(x0, yy + rh - 5, T, 5);
      for (let x = 0; x < 4; x++) {
        const bx = x0 + x * 64 + 6;
        g.fillStyle = '#3a4550'; g.fillRect(bx, yy + 6, 44, rh - 14);
        g.fillStyle = 'rgba(255,255,255,0.55)'; g.fillRect(bx, yy + 6, 44, 2); g.fillRect(bx + 21, yy + 6, 2, rh - 14);
        g.fillStyle = '#f3f1ec'; g.fillRect(bx - 2, yy + rh - 13, 48, 4);
        lit(bx, yy + 6, 44, rh - 14, 0.55);
      }
      g.fillStyle = '#c9c3b8'; g.fillRect(x0 + 54, yy, 8, rh);
    }
    g.fillStyle = 'rgba(70,120,160,0.35)'; g.fillRect(x0 + 120, 0, 6, H);
  }
  // 2 — commercial: tan cladding, long ribbon windows
  {
    const x0 = T * 2;
    g.fillStyle = '#b7aa98'; g.fillRect(x0, 0, T, H);
    for (let y = 0; y < rows; y++) {
      const yy = y * rh;
      g.fillStyle = '#263039'; g.fillRect(x0, yy + 8, T, rh - 16);
      g.fillStyle = 'rgba(255,255,255,0.12)'; g.fillRect(x0, yy + 8, T, 2);
      for (let x = 0; x < 6; x++) { g.fillStyle = '#9d907e'; g.fillRect(x0 + x * 43, yy + 8, 3, rh - 16); }
      for (let x = 0; x < 6; x++) lit(x0 + x * 43 + 3, yy + 8, 40, rh - 16, 0.4);
    }
  }
  // 3 — low-rise brick with small windows and AC units
  {
    const x0 = T * 3;
    g.fillStyle = '#8a5a45'; g.fillRect(x0, 0, T, H);
    for (let y = 0; y < H; y += 4) { g.fillStyle = `rgba(0,0,0,${0.04 + r() * 0.05})`; g.fillRect(x0, y, T, 1); }
    for (let y = 0; y < rows; y++) {
      const yy = y * rh;
      for (let x = 0; x < 5; x++) {
        const bx = x0 + x * 51 + 10;
        g.fillStyle = '#e9e2d6'; g.fillRect(bx - 2, yy + 7, 30, rh - 12);
        g.fillStyle = '#2f353b'; g.fillRect(bx, yy + 9, 26, rh - 16);
        lit(bx, yy + 9, 26, rh - 16, 0.45);
        if (r() < 0.3) { g.fillStyle = '#d8d8d4'; g.fillRect(bx + 4, yy + rh - 9, 16, 6); }
      }
    }
  }
  const t = new THREE.CanvasTexture(c), te = new THREE.CanvasTexture(e);
  for (const k of [t, te]) { k.wrapS = k.wrapT = THREE.ClampToEdgeWrapping; k.colorSpace = THREE.SRGBColorSpace; k.anisotropy = 8; }
  return { t, te };
}

/** Growable vertex soup for one tile mesh (compact attributes: bytes for normals/colours/style). */
class Buf {
  pos: number[] = []; nor: number[] = []; col: number[] = []; bb: number[] = []; sg: number[] = []; idx: number[] = []; ext: number[] = [];
  get n() { return this.pos.length / 3; }
  v(x: number, y: number, z: number, nx: number, ny: number, nz: number, r: number, g: number, b: number, bid: number, base: number, sg: number) {
    this.pos.push(x, y, z); this.nor.push(nx * 127, ny * 127, nz * 127); this.col.push(r * 255, g * 255, b * 255); this.bb.push(bid, base); this.sg.push(sg);
    return this.n - 1;
  }
  geometry(ox: number, oz: number) {
    const n = this.n;
    const p = new Float32Array(this.pos);
    for (let i = 0; i < n; i++) { p[i * 3] -= ox; p[i * 3 + 2] -= oz; }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(p, 3));
    g.setAttribute('normal', new THREE.BufferAttribute(new Int8Array(this.nor), 3, true));
    g.setAttribute('color', new THREE.BufferAttribute(new Uint8Array(this.col), 3, true));
    g.setAttribute('aB', new THREE.BufferAttribute(new Float32Array(this.bb), 2));
    g.setAttribute('aSG', new THREE.BufferAttribute(new Uint8Array(this.sg), 1));
    g.setIndex(n > 65535 ? new THREE.BufferAttribute(new Uint32Array(this.idx), 1) : new THREE.BufferAttribute(new Uint16Array(this.idx), 1));
    g.computeBoundingSphere();
    return g;
  }
}
/** Road soup: position + (across −1..1 | −1 for concrete, along metres, width metres). */
class RoadBuf {
  pos: number[] = []; r: number[] = []; idx: number[] = [];
  get n() { return this.pos.length / 3; }
  v(x: number, y: number, z: number, across: number, along: number, w: number) { this.pos.push(x, y, z); this.r.push(across, along, w); return this.n - 1; }
  quad(a: number, b: number, c: number, d: number) { this.idx.push(a, c, b, a, d, c); }
  geometry(ox: number, oz: number) {
    const p = new Float32Array(this.pos);
    for (let i = 0; i < this.n; i++) { p[i * 3] -= ox; p[i * 3 + 2] -= oz; }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(p, 3));
    const nor = new Int8Array(this.n * 3);
    for (let i = 0; i < this.n; i++) nor[i * 3 + 1] = 127;
    g.setAttribute('normal', new THREE.BufferAttribute(nor, 3, true));
    g.setAttribute('aR', new THREE.BufferAttribute(new Float32Array(this.r), 3));
    g.setIndex(this.n > 65535 ? new THREE.BufferAttribute(new Uint32Array(this.idx), 1) : new THREE.BufferAttribute(new Uint16Array(this.idx), 1));
    g.computeBoundingSphere();
    return g;
  }
}

interface Tile {
  i: number; j: number; cx: number; cz: number; ids: number[]; roads: number[];
  major: THREE.Mesh | null; minor: THREE.Mesh | null; road: THREE.Mesh | null; lights: LightField | null;
  /** 0 = not built, 1 = building, 2 = built — for the skyline mesh and for the detail (small buildings + roads) */
  sMajor: 0 | 1 | 2; sDetail: 0 | 1 | 2; dist: number;
}

const DEPTH_BIAS = /* glsl */ `
  // pull draped geometry toward the camera so coarse terrain LODs never swallow it (screen position unchanged)
  mvPosition.xyz *= 1.0 - min(0.0026, 1.2 / max(-mvPosition.z, 1.0) + 0.0012);
  gl_Position = projectionMatrix * mvPosition;`;

export class City {
  readonly group = new THREE.Group();
  readonly buildings: Building[] = [];
  readonly lights = new LightField(); // rooftop beacons
  private osm: OsmBuilding[];
  private roads: OsmRoad[];
  private grid = new Map<number, number[]>();
  private tiles: Tile[] = [];
  private nightU = { value: 0 };
  private stateTex: THREE.DataTexture;
  private state: Uint8Array<ArrayBuffer>;
  private stateDirty = false;
  private beacons: number[] = [];
  private t = 0;
  private bmat: THREE.MeshStandardMaterial;
  private rmat: THREE.MeshStandardMaterial;
  private gen: Generator<void, void, unknown> | null = null;
  private lastNight = -1;
  private collapsing: Building[] = [];
  /** distance (m) within which small buildings and roads are drawn — scaled by the quality profile */
  detail = 1;

  constructor() {
    const data = seoul();
    this.osm = data.buildings;
    this.roads = data.roads;
    const nB = this.osm.length;
    const rows = Math.ceil(nB / STATE_W);
    this.state = new Uint8Array(STATE_W * rows * 4);
    this.stateTex = new THREE.DataTexture(this.state, STATE_W, rows, THREE.RGBAFormat);
    this.stateTex.needsUpdate = true;
    const tileOf = (x: number, z: number) => {
      const i = Math.floor(x / TILE), j = Math.floor(z / TILE), key = i * 1000 + j;
      let t = tmap.get(key);
      if (!t) { t = { i, j, cx: (i + 0.5) * TILE, cz: (j + 0.5) * TILE, ids: [], roads: [], major: null, minor: null, road: null, lights: null, sMajor: 0, sDetail: 0, dist: 1e9 }; tmap.set(key, t); }
      return t;
    };
    const tmap = new Map<number, Tile>();
    this.osm.forEach((ob, id) => {
      let minx = 1e9, maxx = -1e9, minz = 1e9, maxz = -1e9;
      for (const [x, z] of ob.ring) { if (x < minx) minx = x; if (x > maxx) maxx = x; if (z < minz) minz = z; if (z > maxz) maxz = z; }
      const hp = 60 + ob.h * 2.2 + Math.sqrt(ob.area);
      const b: Building = {
        id, x: (minx + maxx) / 2, z: (minz + maxz) / 2, w: maxx - minx, d: maxz - minz, h: ob.h, y0: 0, base: 0,
        hp, maxHp: hp, alive: true, collapse: 0, target: false, ready: false, skip: false, major: ob.h >= 38 || ob.area >= 2500,
      };
      this.buildings.push(b);
      this.index(b);
      tileOf(b.x, b.z).ids.push(id);
    });
    this.roads.forEach((r, k) => {
      const m = r.pts[Math.floor(r.pts.length / 2)];
      tileOf(m[0], m[1]).roads.push(k);
    });
    this.tiles = [...tmap.values()];
    this.bmat = this.buildingMaterial();
    this.rmat = this.roadMaterial();
    // blinking obstruction beacons on the supertall towers
    for (const b of this.buildings) if (b.h > 150) { this.prepare(b); if (!b.skip) this.beacons.push(this.lights.add(b.x, b.y0 + b.h + 3, b.z, 1, 0.08, 0.05)); }
    this.lights.finish();
    this.group.add(this.lights.points);
  }

  /* ---------------- materials ---------------- */
  private buildingMaterial() {
    const { t, te } = facadeTextures();
    const mat = new THREE.MeshStandardMaterial({ map: t, emissiveMap: te, emissive: 0xffffff, emissiveIntensity: 1, vertexColors: true, roughness: 0.6, metalness: 0.2 });
    const st = this.stateTex;
    mat.onBeforeCompile = (sh) => {
      sh.uniforms.uNight = this.nightU;
      sh.uniforms.uState = { value: st };
      sh.vertexShader = sh.vertexShader
        .replace('#include <common>', `#include <common>
          attribute vec2 aB; attribute float aSG; varying float vStyle;
          uniform sampler2D uState;
          varying vec3 vBPos; varying vec3 vBN; varying float vGlass; varying float vH; varying float vDead; varying float vSeed;`)
        .replace('#include <begin_vertex>', `#include <begin_vertex>
          float aBid = aB.x, aBase = aB.y;
          ivec2 sc = ivec2(int(mod(aBid, ${STATE_W}.0)), int(floor(aBid / ${STATE_W}.0)));
          vec4 stt = texelFetch(uState, sc, 0);
          float col = stt.r;
          vDead = stt.g;
          transformed.y = aBase + (transformed.y - aBase) * (1.0 - col * 0.96);
          transformed.x += sin(aBid * 12.7 + transformed.y * 0.05) * col * 2.0;
          vGlass = step(3.5, aSG); vStyle = mod(aSG, 4.0); vH = transformed.y - aBase; vSeed = aBid;`)
        .replace('#include <worldpos_vertex>', `#include <worldpos_vertex>
          vBPos = (modelMatrix * vec4(transformed, 1.0)).xyz; vBN = normal;`);
      sh.fragmentShader = sh.fragmentShader
        .replace('#include <common>', `#include <common>
          uniform float uNight; varying vec3 vBPos; varying vec3 vBN; varying float vGlass; varying float vH; varying float vDead; varying float vSeed; varying float vStyle;
          float bh(float n){ return fract(sin(n)*43758.5453); }`)
        .replace('#include <map_fragment>', `
          float roof = step(0.5, vBN.y);
          float u = dot(vBPos.xz, vec2(-vBN.z, vBN.x));
          vec2 gg = vec2(u / 32.0 + bh(vSeed), vH / 54.4);
          vec2 fuv = vec2((fract(gg.x) + floor(vStyle + 0.5)) * 0.25, fract(gg.y));
          vec2 gdx = dFdx(gg) * vec2(0.25, 1.0), gdy = dFdy(gg) * vec2(0.25, 1.0);
          vec4 fac = textureGrad(map, fuv, gdx, gdy);
          float glassy = vGlass;
          vec3 wall = mix(fac.rgb * 1.15, fac.rgb * 1.05, glassy);
          // ground floor shopfronts
          wall = mix(wall, vec3(0.08,0.09,0.1), step(vH, 4.2) * (1.0-roof) * 0.7);
          // rooftops: concrete with equipment blocks, some painted green (waterproofing)
          vec2 rq = floor(vBPos.xz / 4.0);
          float rr = bh(dot(rq, vec2(12.9898, 78.233)) + vSeed);
          vec3 rc = mix(vec3(0.42,0.42,0.43), vec3(0.3,0.44,0.36), step(0.72, bh(vSeed * 0.7)));
          rc *= 0.86 + 0.14 * rr;
          diffuseColor.rgb *= mix(wall, rc, roof);
          diffuseColor.rgb *= mix(1.0, 0.18, vDead);`)
        .replace('#include <emissivemap_fragment>', `
          vec3 em = textureGrad(emissiveMap, vec2(fuv.x, fract(fuv.y + floor(bh(vSeed*1.3)*8.0)/16.0)), gdx, gdy).rgb;
          float on = step(0.25, bh(vSeed * 3.1));
          totalEmissiveRadiance = em * uNight * 2.4 * (1.0 - roof) * step(4.2, vH) * on * (1.0 - vDead);
          totalEmissiveRadiance += vec3(1.0,0.45,0.15) * vDead * 0.25 * step(vH, 8.0) * (0.6 + 0.4*sin(vBPos.x*3.0 + vBPos.y));`)
        .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
          float win = step(fac.r, 0.28) * step(fac.b, 0.4);
          roughnessFactor = mix(roughnessFactor, 0.06, (1.0 - roof) * max(win * 0.8, glassy * 0.9));`)
        .replace('#include <metalnessmap_fragment>', `#include <metalnessmap_fragment>
          metalnessFactor = mix(metalnessFactor, 0.85, (1.0 - roof) * glassy * 0.8);`);
    };
    return mat;
  }

  private roadMaterial() {
    const tex = asphaltTexture(52);
    tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
    const mat = new THREE.MeshStandardMaterial({ map: tex, color: 0xc4c4ca, roughness: 0.9 });
    mat.onBeforeCompile = (sh) => {
      sh.vertexShader = sh.vertexShader
        .replace('#include <common>', '#include <common>\nattribute vec3 aR; varying vec3 vR;')
        .replace('#include <uv_vertex>', '#include <uv_vertex>\nvR = aR;')
        .replace('#include <project_vertex>', '#include <project_vertex>' + DEPTH_BIAS);
      sh.fragmentShader = sh.fragmentShader
        .replace('#include <common>', '#include <common>\nvarying vec3 vR;')
        .replace('#include <map_fragment>', `
          float concrete = step(vR.x, -1.5);
          float a = abs(vR.x) * vR.z * 0.5;          // metres from the centre line
          float halfW = vR.z * 0.5;
          vec3 asp = texture2D(map, vec2(a * sign(vR.x + 1e-4), vR.y) / 9.0).rgb;
          float aaw = fwidth(a) + 1e-3;
          float fade = clamp(1.0 - aaw * 3.0, 0.0, 1.0) * (1.0 - concrete);
          float wide = step(12.5, vR.z) * (1.0 - step(0.1, fract(vR.z)));   // two-way roads carry whole-metre widths
          float yel = wide * (1.0 - smoothstep(0.09, 0.09 + aaw, abs(a - 0.22)));
          float edge = step(8.0, vR.z) * (1.0 - smoothstep(0.1, 0.1 + aaw, abs(a - (halfW - 0.7))));
          float lp = mod(a - (wide > 0.5 ? 0.22 : 0.0) + 1.65, 3.3) - 1.65;
          float lane = step(9.5, vR.z) * step(0.8, a) * step(a, halfW - 1.4) * (1.0 - smoothstep(0.08, 0.08 + aaw, abs(lp))) * step(fract(vR.y / 12.0), 0.45);
          vec3 rc = asp * vec3(0.96, 0.96, 1.0);
          rc = mix(rc, vec3(0.78, 0.6, 0.18), yel * fade);
          rc = mix(rc, vec3(0.85), max(edge, lane) * fade * 0.9);
          rc = mix(rc, vec3(0.56, 0.55, 0.52), concrete);
          diffuseColor.rgb *= rc / vec3(0.77);`);
    };
    return mat;
  }

  /* ---------------- tiles ---------------- */
  /** Ground level for a building (lowest sampled corner) + the centroid height. Cheap enough to run lazily. */
  prepare(b: Building) {
    if (b.ready) return;
    b.ready = true;
    const ob = this.osm[b.id];
    if (waterDist(b.x, b.z) < 4) { b.skip = true; b.alive = false; }
    let lo = terrainHeight(b.x, b.z);
    const step = Math.max(1, Math.floor(ob.ring.length / 6));
    for (let i = 0; i < ob.ring.length; i += step) lo = Math.min(lo, terrainHeight(ob.ring[i][0], ob.ring[i][1]));
    b.y0 = lo;
    b.base = lo - 2.5 + ob.minH;
    if (lo < 0.3) { b.skip = true; b.alive = false; }
  }

  private *buildTile(t: Tile, detail: boolean): Generator<void, void, unknown> {
    const buf = new Buf();
    let t0 = performance.now();
    const palette = {
      apt: [[0.88, 0.86, 0.82], [0.82, 0.8, 0.76], [0.9, 0.88, 0.85]],
      office: [[0.45, 0.55, 0.66], [0.38, 0.47, 0.56], [0.6, 0.65, 0.7], [0.32, 0.38, 0.44]],
      other: [[0.72, 0.68, 0.62], [0.62, 0.6, 0.58], [0.78, 0.74, 0.7], [0.55, 0.52, 0.5]],
    };
    for (const id of t.ids) {
      const b = this.buildings[id];
      if (b.major === detail) continue;
      this.prepare(b);
      if (b.skip) continue;
      const ob = this.osm[id];
      let r = ob.ring;
      if (r.length < 3) continue;
      if (polyArea(r) < 0) r = [...r].reverse();
      const yb = b.base, yt = b.y0 + ob.h;
      const tall = ob.h > 80;
      const k = hash01(id * 7, id * 13);
      const pal = ob.kind === 1 ? palette.apt : tall || ob.kind === 3 ? palette.office : palette.other;
      const style = tall ? 0 : ob.kind === 1 ? 1 : ob.kind === 3 ? (k < 0.5 ? 0 : 2) : ob.h < 14 ? (k < 0.6 ? 3 : 2) : k < 0.35 ? 1 : k < 0.7 ? 2 : 3;
      const sh = 0.9 + hash01(id, 3) * 0.16;
      const pc = style === 1 || style === 3 ? [1, 1, 1] : pal[Math.floor(k * pal.length)];
      const cr = Math.min(1, pc[0] * sh), cg = Math.min(1, pc[1] * sh), cb = Math.min(1, pc[2] * sh);
      const sg = style + (style === 0 ? 4 : 0);
      // walls: one quad per edge
      for (let i = 0; i < r.length; i++) {
        const [ax, az] = r[i], [bx, bz] = r[(i + 1) % r.length];
        const dx = bx - ax, dz = bz - az, L = Math.hypot(dx, dz) || 1;
        const nx = dz / L, nz = -dx / L;
        const v0 = buf.v(ax, yb, az, nx, 0, nz, cr, cg, cb, id, yb, sg);
        buf.v(bx, yb, bz, nx, 0, nz, cr, cg, cb, id, yb, sg);
        buf.v(bx, yt, bz, nx, 0, nz, cr, cg, cb, id, yb, sg);
        buf.v(ax, yt, az, nx, 0, nz, cr, cg, cb, id, yb, sg);
        buf.idx.push(v0, v0 + 2, v0 + 1, v0, v0 + 3, v0 + 2);
      }
      // roof (fan for convex rings, ear clipping otherwise)
      const r0 = buf.n;
      for (const [x, z] of r) buf.v(x, yt, z, 0, 1, 0, cr * 0.55, cg * 0.55, cb * 0.55, id, yb, sg);
      if (convex(r)) { for (let i = 1; i < r.length - 1; i++) buf.idx.push(r0, r0 + i + 1, r0 + i); }
      else {
        const tris = THREE.ShapeUtils.triangulateShape(r.map(([x, z]) => new THREE.Vector2(x, z)), []);
        for (const tr of tris) buf.idx.push(r0 + tr[0], r0 + tr[2], r0 + tr[1]);
      }
      if (performance.now() - t0 > 3) { yield; t0 = performance.now(); }
    }
    let mesh: THREE.Mesh | null = null;
    if (buf.n) {
      mesh = new THREE.Mesh(buf.geometry(t.cx, t.cz), this.bmat);
      mesh.position.set(t.cx, 0, t.cz);
      mesh.castShadow = true; mesh.receiveShadow = true;
      mesh.matrixAutoUpdate = false; mesh.updateMatrix();
      mesh.visible = false;
      this.group.add(mesh);
    }
    if (!detail) { t.major = mesh; t.sMajor = 2; return; }
    t.minor = mesh;
    // roads + street lights
    const road = new RoadBuf();
    const lights = new LightField();
    for (const k of t.roads) {
      this.emitRoad(this.roads[k], road, lights);
      if (performance.now() - t0 > 3) { yield; t0 = performance.now(); }
    }
    if (road.n) {
      const m = new THREE.Mesh(road.geometry(t.cx, t.cz), this.rmat);
      m.position.set(t.cx, 0, t.cz);
      m.receiveShadow = true;
      m.matrixAutoUpdate = false; m.updateMatrix();
      m.visible = false;
      this.group.add(m);
      t.road = m;
    }
    lights.finish();
    t.lights = lights;
    lights.points.visible = false;
    this.group.add(lights.points);
    this.lastNight = -1;
    t.sDetail = 2;
  }

  private dropDetail(t: Tile) {
    for (const m of [t.minor, t.road]) if (m) { this.group.remove(m); m.geometry.dispose(); }
    if (t.lights) { this.group.remove(t.lights.points); t.lights.points.geometry.dispose(); (t.lights.points.material as THREE.Material).dispose(); }
    t.minor = t.road = null; t.lights = null; t.sDetail = 0;
  }

  /** Drape one road over the terrain (subdivided), with bridge decks, side skirts, piers and street lights. */
  private emitRoad(rd: OsmRoad, B: RoadBuf, lights: LightField) {
    const pts = rd.pts;
    // resample to ≤ 22 m
    const P: [number, number][] = [pts[0]];
    for (let i = 1; i < pts.length; i++) {
      const [x0, z0] = pts[i - 1], [x1, z1] = pts[i];
      const L = Math.hypot(x1 - x0, z1 - z0), n = Math.max(1, Math.ceil(L / 22));
      for (let s = 1; s <= n; s++) P.push([x0 + ((x1 - x0) * s) / n, z0 + ((z1 - z0) * s) / n]);
    }
    const n = P.length;
    const S = new Float32Array(n); // along distance
    for (let i = 1; i < n; i++) S[i] = S[i - 1] + Math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1]);
    const H = new Float32Array(n);
    const wet = new Uint8Array(n);
    for (let i = 0; i < n; i++) { H[i] = terrainHeight(P[i][0], P[i][1]) + 0.35; wet[i] = waterDist(P[i][0], P[i][1]) < 0 ? 1 : 0; }
    if (rd.bridge && n > 1) {
      // deck: straight between the abutments, humped over roads, at least 12 m over water
      let anyWet = 0;
      for (let i = 0; i < n; i++) anyWet |= wet[i];
      const L = Math.max(S[n - 1], 1e-3), ha = wet[0] ? Math.max(H[0], 13) : H[0], hb = wet[n - 1] ? Math.max(H[n - 1], 13) : H[n - 1];
      for (let i = 0; i < n; i++) {
        const t = S[i] / L, lin = ha + (hb - ha) * t;
        const bump = 1 - Math.pow(2 * t - 1, 8);
        const clear = anyWet ? Math.max(0, 13 - lin) : Math.min(7, L * 0.04);
        H[i] = lin + clear * bump;
      }
    } else {
      // never dip into rivers: span across water at bank level
      for (let i = 0; i < n; i++) if (H[i] < 1) H[i] = Math.max(H[i], 2);
    }
    const w = rd.w + (rd.oneway ? 0.25 : 0); // fractional width tags one-way roads for the marking shader
    const hw = rd.w * 0.5;
    let li = 0;
    for (let i = 0; i < n; i++) {
      const a = P[Math.max(0, i - 1)], b = P[Math.min(n - 1, i + 1)];
      const dx = b[0] - a[0], dz = b[1] - a[1], L = Math.hypot(dx, dz) || 1;
      const nx = -dz / L, nz = dx / L;
      const [x, z] = P[i], y = H[i];
      const v = B.v(x + nx * hw, y, z + nz * hw, 1, S[i], w);
      B.v(x - nx * hw, y, z - nz * hw, -1, S[i], w);
      if (i > 0) B.quad(v - 2, v - 1, v + 1, v);
      if (rd.bridge) {
        // deck edges
        const s0 = B.v(x + nx * hw, y, z + nz * hw, -2, S[i], 0);
        B.v(x + nx * hw, y - 1.8, z + nz * hw, -2, S[i], 0);
        B.v(x - nx * hw, y, z - nz * hw, -2, S[i], 0);
        B.v(x - nx * hw, y - 1.8, z - nz * hw, -2, S[i], 0);
        if (i > 0) { B.quad(s0 - 4, s0, s0 + 1, s0 - 3); B.quad(s0 - 2, s0 - 1, s0 + 3, s0 + 2); }
        // piers in the river every ~66 m
        if (wet[i] && i % 3 === 0) {
          const pw = Math.max(2.2, hw * 0.55), pd = 1.6;
          const cx = [-pw, pw, pw, -pw], cz = [-pd, -pd, pd, pd];
          const tx = dx / L, tz = dz / L;
          const base = B.n;
          for (let c = 0; c < 4; c++) {
            const px = x + nx * cx[c] + tx * cz[c], pz = z + nz * cx[c] + tz * cz[c];
            B.v(px, y - 1.8, pz, -2, 0, 0); B.v(px, -12, pz, -2, 0, 0);
          }
          for (let c = 0; c < 4; c++) { const c2 = (c + 1) % 4; B.quad(base + c * 2, base + c2 * 2, base + c2 * 2 + 1, base + c * 2 + 1); }
        }
      }
      // street lights on major roads, alternating sides every ~66 m
      if (rd.w >= 12 && i % 3 === 0 && S[i] > 1) {
        const side = li++ % 2 ? 1 : -1;
        lights.add(x + nx * (hw + 1) * side, y + 9, z + nz * (hw + 1) * side, 1, 0.66, 0.3);
      }
    }
  }

  private index(b: Building) {
    const k0x = Math.floor((b.x - b.w / 2) / 200), k1x = Math.floor((b.x + b.w / 2) / 200), k0z = Math.floor((b.z - b.d / 2) / 200), k1z = Math.floor((b.z + b.d / 2) / 200);
    for (let i = k0x; i <= k1x; i++) for (let j = k0z; j <= k1z; j++) {
      const k = i * 65536 + j;
      let l = this.grid.get(k);
      if (!l) { l = []; this.grid.set(k, l); }
      l.push(b.id);
    }
  }

  /** Returns the building whose volume contains the point (with margin). */
  hit(p: THREE.Vector3, margin = 0): Building | null {
    const list = this.grid.get(Math.floor(p.x / 200) * 65536 + Math.floor(p.z / 200));
    if (!list) return null;
    for (const id of list) {
      const b = this.buildings[id];
      if (Math.abs(p.x - b.x) >= b.w / 2 * 0.85 + margin || Math.abs(p.z - b.z) >= b.d / 2 * 0.85 + margin) continue;
      this.prepare(b);
      if (b.skip) continue;
      const top = b.y0 + (b.alive ? b.h * (1 - b.collapse * 0.96) : 4);
      if (p.y < top + margin && p.y > b.y0 - 3) return b;
    }
    return null;
  }

  damage(b: Building, amount: number, at: THREE.Vector3, fx: Effects): boolean {
    if (!b.alive || b.collapse > 0) return false;
    this.prepare(b);
    b.hp -= amount;
    if (b.hp <= 0) {
      b.collapse = 0.0001;
      this.collapsing.push(b);
      fx.explosion(at, 2.2);
      fx.addFire(new THREE.Vector3(b.x, b.y0 + 2, b.z), Math.min(4, Math.max(b.w, b.d) / 12), 60);
      return true;
    }
    return false;
  }

  private writeState(b: Building) {
    const i = b.id * 4;
    this.state[i] = Math.round(Math.min(1, b.collapse) * 255);
    this.state[i + 1] = b.alive ? (b.collapse > 0 ? Math.round(b.collapse * 255) : 0) : 255;
    this.stateDirty = true;
  }

  private near(camY: number) { return 7000 * this.detail + Math.max(0, camY) * 1.5; }

  private measure(cam: THREE.Vector3) {
    for (const t of this.tiles) {
      const dx = Math.max(Math.abs(cam.x - t.cx) - TILE / 2, 0), dz = Math.max(Math.abs(cam.z - t.cz) - TILE / 2, 0);
      t.dist = Math.hypot(dx, dz);
    }
  }

  /** Nearest pending job: a tile's skyline (within 30 km) or its detail (within the near range). */
  private nextJob(near: number): [Tile, boolean] | null {
    let best: Tile | null = null, det = false;
    for (const t of this.tiles) {
      if (t.sMajor === 0 && t.dist < 30000 && (!best || t.dist < best.dist)) { best = t; det = false; }
      else if (t.sDetail === 0 && t.dist < near + 2000 && (!best || t.dist < best.dist)) { best = t; det = true; }
    }
    return best ? [best, det] : null;
  }

  /** Build the city around a point now (spawn / loading), within a time budget. */
  prewarm(p: THREE.Vector3, ms = 1500) {
    const t0 = performance.now();
    if (this.gen) { while (!this.gen.next().done) { /* finish */ } this.gen = null; }
    this.measure(p);
    const near = this.near(p.y);
    while (performance.now() - t0 < ms) {
      const job = this.nextJob(near);
      if (!job || job[0].dist > 5000) break;
      const [t, det] = job;
      if (det) t.sDetail = 1; else t.sMajor = 1;
      const g = this.buildTile(t, det);
      while (!g.next().done) { /* run to completion */ }
    }
  }

  update(dt: number, night: number, fx: Effects | null, cam?: THREE.Vector3) {
    this.t += dt;
    this.nightU.value = night;
    if (cam) {
      this.measure(cam);
      const near = this.near(cam.y);
      for (const t of this.tiles) {
        if (t.major) t.major.visible = t.dist < 34000;
        if (t.minor) t.minor.visible = t.dist < near;
        if (t.road) t.road.visible = t.dist < near + 1500;
        if (t.lights) t.lights.points.visible = t.dist < near + 6000;
        if (t.sDetail === 2 && t.dist > near + 7000) this.dropDetail(t);
      }
      // time-sliced generation, nearest job first
      if (!this.gen) {
        const job = this.nextJob(near);
        if (job) { const [t, det] = job; if (det) t.sDetail = 1; else t.sMajor = 1; this.gen = this.buildTile(t, det); }
      }
      if (this.gen && this.gen.next().done) this.gen = null;
    }
    // collapsing buildings
    if (fx) {
      for (let i = this.collapsing.length - 1; i >= 0; i--) {
        const b = this.collapsing[i];
        b.collapse = Math.min(1, b.collapse + dt * (0.22 + 8 / (b.h + 20)));
        const topY = b.y0 + b.h * (1 - b.collapse);
        if (Math.random() < 0.7) fx.dust(new THREE.Vector3(b.x + (Math.random() - 0.5) * b.w, topY, b.z + (Math.random() - 0.5) * b.d), new THREE.Vector3(), 1);
        if (Math.random() < 0.5) fx.dust(new THREE.Vector3(b.x + (Math.random() - 0.5) * b.w * 1.5, b.y0 + 2, b.z + (Math.random() - 0.5) * b.d * 1.5), new THREE.Vector3((Math.random() - 0.5) * 20, 0, (Math.random() - 0.5) * 20), 1);
        if (Math.random() < 0.15) fx.hitSparks(new THREE.Vector3(b.x, topY, b.z), 4);
        if (b.collapse >= 1) { b.alive = false; this.collapsing.splice(i, 1); }
        this.writeState(b);
      }
    }
    if (this.stateDirty) { this.stateTex.needsUpdate = true; this.stateDirty = false; }
    // street lights: only re-colour when the night level moves
    const lv = 0.05 + night * 1.25;
    if (Math.abs(lv - this.lastNight) > 0.01) {
      this.lastNight = lv;
      for (const t of this.tiles) if (t.lights) { t.lights.apply(lv); t.lights.size = 1.2 + night * 1.4; }
    }
    const blink = Math.sin(this.t * 3) > 0.3;
    this.lights.apply(blink ? 2.5 : 0);
    this.lights.size = 1.2 + night * 1.4;
  }

  reset() {
    for (const b of this.buildings) {
      if (b.collapse > 0 || (!b.alive && !b.skip) || b.hp < b.maxHp || b.target) {
        b.alive = !b.skip; b.collapse = 0; b.hp = b.maxHp; b.target = false;
        this.writeState(b);
      }
    }
    this.collapsing.length = 0;
    this.stateTex.needsUpdate = true;
  }
}

function convex(r: [number, number][]) {
  let sign = 0;
  for (let i = 0; i < r.length; i++) {
    const [ax, az] = r[i], [bx, bz] = r[(i + 1) % r.length], [cx, cz] = r[(i + 2) % r.length];
    const c = (bx - ax) * (cz - bz) - (bz - az) * (cx - bx);
    if (Math.abs(c) < 1e-6) continue;
    const s = c > 0 ? 1 : -1;
    if (sign && s !== sign) return false;
    sign = s;
  }
  return true;
}
