import * as THREE from 'three';
import { ATMO_UNIFORMS, ATMO_GLSL } from './Atmosphere';
import { mulberry32, clamp } from '../core/math';

const SPAN = 30000;

/** Cauliflower puff: rgb = billboard-space normal (from the density gradient) + thickness, a = coverage. */
function puffTexture(): THREE.Texture {
  const s = 128;
  const rnd = mulberry32(7);
  const blobs = Array.from({ length: 22 }, (_, i) => {
    const big = i < 6;
    const a = rnd() * Math.PI * 2, rr = Math.sqrt(rnd()) * (big ? 0.12 : 0.26);
    return [0.5 + Math.cos(a) * rr, 0.48 + Math.sin(a) * rr * 0.8 + (big ? 0 : 0.03), big ? 0.2 + rnd() * 0.08 : 0.08 + rnd() * 0.1];
  });
  const D = new Float32Array(s * s);
  for (let y = 0; y < s; y++) for (let x = 0; x < s; x++) {
    const u = (x + 0.5) / s, v = (y + 0.5) / s;
    let d = 0;
    for (const [bx, by, br] of blobs) {
      const q = Math.hypot(u - bx, v - by) / br;
      if (q < 1) d += Math.sqrt(1 - q * q);
    }
    const r = Math.hypot(u - 0.5, v - 0.5) * 2;
    D[y * s + x] = d * clamp(1.15 - r * r, 0, 1);
  }
  const data = new Uint8Array(s * s * 4);
  const at = (x: number, y: number) => D[clamp(y, 0, s - 1) * s + clamp(x, 0, s - 1)];
  for (let y = 0; y < s; y++) for (let x = 0; x < s; x++) {
    const h = (xx: number, yy: number) => Math.sqrt(Math.min(at(xx, yy), 2));
    const gx = h(x + 1, y) - h(x - 1, y), gy = h(x, y + 1) - h(x, y - 1);
    // canvas rows go down while v goes up: flip the y gradient
    let nx = -gx * 9, ny = gy * 9;
    const l = Math.hypot(nx, ny, 1); nx /= l; ny /= l;
    const d = D[y * s + x];
    const k = ((s - 1 - y) * s + x) * 4;
    data[k] = (nx * 0.5 + 0.5) * 255; data[k + 1] = (ny * 0.5 + 0.5) * 255;
    const al = clamp(d * 0.62, 0, 1);
    data[k + 2] = clamp(d * 0.45, 0, 1) * 255; data[k + 3] = al * al * (3 - 2 * al) * 255;
  }
  const t = new THREE.DataTexture(data, s, s, THREE.RGBAFormat);
  t.colorSpace = THREE.NoColorSpace;
  t.generateMipmaps = true;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  t.magFilter = THREE.LinearFilter;
  t.needsUpdate = true;
  return t;
}

export class Clouds {
  readonly mesh: THREE.Mesh;
  private mat: THREE.ShaderMaterial;
  private clusters: { x: number; y: number; z: number; r: number; seed: number }[] = [];
  cover = 0.3;

  constructor(clusterCount: number) {
    const rnd = mulberry32(1234);
    const offs: number[] = [], data: number[] = [], bases: number[] = [];
    for (let c = 0; c < clusterCount; c++) {
      const cx = (rnd() - 0.5) * SPAN, cz = (rnd() - 0.5) * SPAN;
      const strat = rnd() < 0.18; // some flat stratus sheets
      const cy = strat ? 2600 + rnd() * 600 : 1250 + rnd() * 500;
      const seed = rnd();
      const R = strat ? 900 + rnd() * 700 : 280 + rnd() * 420;
      this.clusters.push({ x: cx, y: cy + R * 0.3, z: cz, r: R, seed });
      const puffs = strat ? 10 : 9 + Math.floor(rnd() * 9);
      for (let p = 0; p < puffs; p++) {
        const a = rnd() * Math.PI * 2, rr = Math.sqrt(rnd()) * R;
        const up = strat ? rnd() * 60 : Math.pow(rnd(), 1.4) * R * 0.75 * (1 - rr / R * 0.6);
        offs.push(cx + Math.cos(a) * rr, cy + up, cz + Math.sin(a) * rr * (strat ? 1 : 0.8));
        const size = strat ? 650 + rnd() * 500 : (R * 0.55 + rnd() * R * 0.5) * (1 - up / (R * 1.6));
        data.push(size, strat ? 0.7 : clamp(up / (R * 0.75), 0, 1), seed, rnd() * Math.PI * 2);
        bases.push(strat ? cy - 120 : cy - 20, strat ? 0 : R);
      }
    }
    const count = offs.length / 3;
    const base = new THREE.PlaneGeometry(1, 1);
    const g = new THREE.InstancedBufferGeometry();
    g.index = base.index;
    g.setAttribute('position', base.getAttribute('position'));
    g.setAttribute('uv', base.getAttribute('uv'));
    g.setAttribute('aOff', new THREE.InstancedBufferAttribute(new Float32Array(offs), 3));
    g.setAttribute('aData', new THREE.InstancedBufferAttribute(new Float32Array(data), 4));
    g.setAttribute('aBase', new THREE.InstancedBufferAttribute(new Float32Array(bases), 2));
    g.instanceCount = count;

    this.mat = new THREE.ShaderMaterial({
      transparent: true,
      depthWrite: false,
      uniforms: {
        uTex: { value: puffTexture() },
        uCam: { value: new THREE.Vector3() },
        uSun: { value: new THREE.Vector3(0, 1, 0) },
        uSunCol: { value: new THREE.Color(1, 1, 1) },
        uAmb: { value: new THREE.Color(0.6, 0.65, 0.75) },
        uAmbLow: { value: new THREE.Color(0.3, 0.32, 0.36) },
        ...ATMO_UNIFORMS,
        uCover: { value: 0.3 },
        uDark: { value: 0 },
        uSpan: { value: SPAN },
        uFlash: { value: 0 },
      },
      vertexShader: `
        #include <common>
        #include <logdepthbuf_pars_vertex>
        attribute vec3 aOff; attribute vec4 aData; attribute vec2 aBase;
        uniform vec3 uCam; uniform float uSpan; uniform float uCover;
        varying vec2 vUv; varying vec3 vRel; varying vec3 vDir; varying float vNear; varying float vH; varying float vRot; varying float vFlat;
        void main(){
          vUv = uv;
          vec3 c = aOff;
          c.xz = mod(c.xz - uCam.xz + uSpan*0.5, uSpan) - uSpan*0.5 + uCam.xz;
          float on = step(aData.z, uCover);
          float sz = aData.x * on * (0.7 + uCover*0.45);
          vec4 mv = viewMatrix * vec4(c,1.0);
          float r = aData.w;
          vec2 p = vec2(position.x*cos(r)-position.y*sin(r), position.x*sin(r)+position.y*cos(r));
          mv.xy += p * sz;
          // world position of this corner: lets the puff be cut flat at the cloud base
          vec3 wp = c + (vec4(p * sz, 0.0, 0.0) * viewMatrix).xyz;
          vH = aBase.y > 0.0 ? (wp.y - aBase.x) / aBase.y : 0.5;
          vFlat = aBase.y > 0.0 ? (wp.y - aBase.x) : 1e4;
          vRel = wp - cameraPosition;
          vDir = normalize(c - uCam);
          vRot = r;
          vNear = smoothstep(sz*0.25, sz*0.9, length(c-uCam));
          float edge = length(vec2(c.x,c.z)-vec2(uCam.x,uCam.z));
          vNear *= 1.0 - smoothstep(uSpan*0.38, uSpan*0.5, edge);
          gl_Position = projectionMatrix * mv;
          #include <logdepthbuf_vertex>
        }`,
      fragmentShader: `
        #include <logdepthbuf_pars_fragment>
        uniform sampler2D uTex; uniform vec3 uSun, uSunCol, uAmb, uAmbLow; uniform float uDark, uFlash;
        ${ATMO_GLSL}
        varying vec2 vUv; varying vec3 vRel; varying vec3 vDir; varying float vNear; varying float vH; varying float vRot; varying float vFlat;
        void main(){
          #include <logdepthbuf_fragment>
          vec4 t = texture2D(uTex, vUv);
          // flat cumulus base
          float a = t.a * vNear * smoothstep(-25.0, 70.0, vFlat);
          if(a < 0.01) discard;
          vec2 nt = t.rg * 2.0 - 1.0;
          float cr = cos(vRot), sr = sin(vRot);
          vec3 n = normalize(vec3(nt.x*cr - nt.y*sr, nt.x*sr + nt.y*cr, 1.0));
          vec3 sv = (viewMatrix * vec4(uSun, 0.0)).xyz;
          float wrap = clamp(dot(n, sv) * 0.45 + 0.55, 0.0, 1.0);
          // self shadowing: thick cores and low parts receive less direct light
          float h = clamp(vH, 0.0, 1.0);
          float direct = wrap * mix(0.55, 1.0, smoothstep(0.0, 0.8, h)) * mix(1.0, 0.75, t.b);
          vec3 amb = mix(uAmbLow, uAmb, smoothstep(-0.05, 0.7, h));
          vec3 col = amb * (0.85 + 0.15 * wrap) + uSunCol * direct;
          // silver lining where the puff is thin and the sun is behind it
          float fwd = pow(max(dot(vDir, uSun), 0.0), 6.0);
          col += uSunCol * fwd * (0.45 + (1.0 - t.a) * 0.45);
          col = mix(col, col * 0.6, uDark);
          col += vec3(0.8,0.85,1.0) * uFlash * 1.5;
          col = atmoApply(col, vRel);
          gl_FragColor = vec4(col, a * (0.86 + uDark*0.12));
        }`,
    });
    this.mesh = new THREE.Mesh(g, this.mat);
    this.mesh.frustumCulled = false;
    this.mesh.renderOrder = 5;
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
    u.uAmb.value.copy(horizon).multiplyScalar(1.55);
    u.uAmbLow.value.copy(horizon).multiplyScalar(0.95);
    u.uCover.value = cover;
    u.uDark.value = overcast;
    u.uFlash.value = flash;
  }

  /** 0..1 — how deep inside a cloud the point is (used for whiteout + turbulence). */
  densityAt(p: THREE.Vector3): number {
    let best = 0;
    for (const c of this.clusters) {
      if (c.seed > this.cover) continue;
      let dx = ((p.x - c.x + SPAN * 0.5) % SPAN + SPAN) % SPAN - SPAN * 0.5;
      let dz = ((p.z - c.z + SPAN * 0.5) % SPAN + SPAN) % SPAN - SPAN * 0.5;
      const dy = (p.y - c.y) * 1.8;
      const d = Math.sqrt(dx * dx + dy * dy + dz * dz) / (c.r * 0.9);
      if (d < 1) best = Math.max(best, 1 - d);
    }
    return best;
  }
}
