import * as THREE from 'three';
import type { Engine } from '../core/engine';
import { cam, tier } from '../core/shared';
import { CURVE, PREC } from '../core/glsl';
import { ATLAS, DITH, HEMI, LEAF, N6 } from './treeglsl';
/** The forest beyond the planted trees: the GPU reads tree cover and ground height straight from the terrain and stands one picture per cell. */
const B = 16; // cells per block side
const VS = PREC + CURVE + HEMI + /* glsl */ `
in vec3 position; in vec3 aB; uniform mat4 projectionMatrix, viewMatrix; uniform float uCamAlt, uR0, uR1; uniform vec2 uCw, uCs; uniform vec4 uBall[8];
uniform highp sampler2DArray uH; uniform sampler2DArray uMask, uImg; uniform vec2 uImgO[6]; uniform ivec2 uCell[9]; uniform vec2 uFrac[9]; uniform float uFade[9]; uniform vec2 uRegion;
out vec2 vU; flat out vec2 vO; out vec2 vL; out vec3 vP; out vec3 vR; flat out vec4 vX; flat out vec3 vS;
uvec2 h2(uvec2 v){ v = v*1664525u+1013904223u; v.x += v.y*1664525u; v.y += v.x*1664525u; v ^= v>>16u; v.x += v.y*1664525u; v.y += v.x*1664525u; v ^= v>>16u; return v; }
float ground(vec2 rel, int g){ vec2 q = (rel+uFrac[g])/(4.*exp2(float(g))); ivec2 c = ivec2(floor(q)); vec2 f = q-vec2(c); c += uCell[g]; float a = texelFetch(uH,ivec3(c&255,g),0).r, b = texelFetch(uH,ivec3((c+ivec2(1,0))&255,g),0).r, d = texelFetch(uH,ivec3((c+ivec2(0,1))&255,g),0).r, e = texelFetch(uH,ivec3((c+ivec2(1,1))&255,g),0).r; return mix(mix(a,b,f.x),mix(d,e,f.x),f.y); }
void main(){
  float cs = aB.z > .5 ? uCs.y : uCs.x; ivec2 cell = ivec2(aB.xy)*${B}+ivec2(int(position.z)&15, int(position.z)>>4); uvec2 r = h2(uvec2(cell+1048576)); vec4 u = vec4(float(r.x&1023u),float((r.x>>10u)&1023u),float(r.y&1023u),float((r.y>>10u)&1023u))/1023.; vec2 rel = (vec2(cell)+.5+(u.xy-.5)*.9)*cs-uCw; gl_Position = vec4(0.,0.,2.,1.);
  float d = length(rel), far = max(abs(rel.x),abs(rel.y)); float w0 = aB.z > .5 ? smoothstep(uR1*.42,uR1*.5,d) : 1.; float w = min(smoothstep(uR0*.84,uR0,d), smoothstep(uR1,uR1*.86,d)); if (aB.z < .5) w = min(w, 1.-smoothstep(uR1*.42,uR1*.5,d)); w *= w0; if (w <= .02) return;
  int g = clamp(int(ceil(log2(max(far,1.)/300.))),0,8); if (g < 8 && uFade[g] < .98) g++; if (g < 8 && uFade[g] < .98) g++; int l = max(g-3,0); vec2 uv = (rel+uImgO[l])/(8192.*exp2(float(l))); vec3 m = textureLod(uMask,vec3(uv,float(l)),0.).rgb; if (u.z > smoothstep(.28,.72,m.g)) return;
  float y = ground(rel,g); if (y < 1.) return; vec3 img = textureLod(uImg,vec3(uv,float(l)),1.).rgb/1.25; float n = sin(rel.x*.0+(rel.x+uCw.x)*.012)*cos((rel.y+uCw.y)*.0137)*.5+.5+(u.w-.5)*.5; float sp = uRegion.x > 1.5 && uRegion.x < 2.5 ? (n > .5 ? 5. : 6.) : uRegion.x > 2.5 ? 3. : n > .52 || y > 1400. ? 4. : u.w < .72 ? 6. : 0.; if (y > 2350.) return;
  float sc = (.8+u.w*.45)*(aB.z > .5 ? 1.12 : 1.02)*(y > 2000. ? 1.-(y-2000.)/600. : 1.), wd = aB.z > .5 ? cs/11. : cs/8.5; if (sp == 4.) wd *= 1.35; vec4 bl = uBall[int(sp)]; vec3 c = vec3(rel.x, y-uCamAlt+bl.x*sc-.6, rel.y); float rot = u.x*6.2832; vec3 dl = normalize(-c);
  vec2 f = floor(hemiEnc(rotY(dl,-rot))*${N6 - 1}.+.5); vec3 dd = hemiDec(f/${N6 - 1}.), rr, uu; hemiBasis(dd,rr,uu); vO = vec2(mod(sp,4.),floor(sp*.25))*${N6}.+f; vU = position.xy*.5+.5; vL = position.xy; vec3 k = rotY(rr*position.x*wd+uu*position.y*mix(wd,1.,abs(uu.y)),rot)*bl.y*sc; vP = c+k; vX = vec4(u.w,sp,w < 1. ? -w : 1.,rot); vS = img; vR = curve(vP,uCamAlt); gl_Position = projectionMatrix*viewMatrix*vec4(vR,1.);
}`;
const FS = LEAF + DITH + HEMI + ATLAS + /* glsl */ `
in vec3 vP; in vec3 vR; flat in vec4 vX; flat in vec3 vS; uniform vec3 uMean[8]; layout(location=0) out vec4 o;
void main(){
  if (vX.z < 1.) fade(vX.z); float l = lodOf(uPc); vec4 c = pick(uPc,l); float a = saturate((c.a*(1.+l*.1)-.42)/clamp(fwidth(c.a),.05,.8)+.5); if (a < mix(.5,.12,uA2)) discard; vec4 m = pick(uPn,l); vec3 n = normalize(rotY(m.xyz*2.-1.+1e-4,vX.w)); float dist = length(vP); vec3 v = -vP/dist; int s = int(vX.y); vec3 mean = uMean[s]*mix(uTint[s].rgb,uTinB[s],smoothstep(.25,.9,fract(vX.x*7.31))); vec3 alb = c.rgb*c.rgb/uMean[s]*mix(mean, clamp(vS*.92,vec3(.012,.018,.008),vec3(.3)), .62)*mix(.8,1.2,vX.x);
  o = vec4(applyAP(leafLight(alb, n, vP, v, m.a, 1., .8, .7), vR), uA2 > .5 ? a : encD(vR)); }`;
const AF = PREC + 'in vec3 vR; layout(location=0) out vec4 o; void main(){ o = vec4(0.,0.,0.,encD(vR)); }';
export class Canopy {
  m: THREE.Mesh; d: THREE.Mesh | null = null; private a = new Float32Array(900 * 3); private b: THREE.InstancedBufferAttribute; private g = new THREE.InstancedBufferGeometry(); private has = new Map<number, number>(); private fr = new THREE.Frustum(); private M = new THREE.Matrix4(); private box = new THREE.Box3(); private u: any; n = 0; private t = 0; R1 = { low: 3000, mid: 4600, high: 6500, ultra: 8000 }[tier.name];
  constructor(private e: Engine, u: Record<string, THREE.IUniform>, mean: number[][]) {
    const P: number[] = [], I: number[] = []; for (let k = 0; k < B * B; k++) { const o = k * 4; P.push(-1, -1, k, 1, -1, k, 1, 1, k, -1, 1, k); I.push(o, o + 1, o + 2, o, o + 2, o + 3); } this.g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); this.g.setIndex(I); this.b = new THREE.InstancedBufferAttribute(this.a, 3); this.b.setUsage(THREE.DynamicDrawUsage); this.g.setAttribute('aB', this.b); this.g.instanceCount = 0;
    const cs = { low: [24, 44], mid: [17, 34], high: [14, 28], ultra: [12, 24] }[tier.name]; this.u = { ...e.terrain.u, ...u, uR0: { value: tier.treeR }, uR1: { value: this.R1 }, uCw: { value: new THREE.Vector2() }, uCs: { value: new THREE.Vector2(cs[0], cs[1]) }, uRegion: { value: new THREE.Vector2() }, uMean: { value: mean.map((m) => new THREE.Vector3(...(m as [number, number, number]))) } };
    const on = tier.msaa > 0, mk = (f: string, o: any) => new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: 'invariant gl_Position;\n' + VS, fragmentShader: f, uniforms: this.u, side: THREE.DoubleSide, ...o }); const mesh = (m: THREE.Material) => { const o = new THREE.Mesh(this.g, m); o.frustumCulled = o.matrixAutoUpdate = false; e.scene.add(o); return o; };
    this.m = mesh(mk(FS, on ? { alphaToCoverage: true } : {})); if (on) { this.d = mesh(mk(AF, { depthFunc: THREE.EqualDepth, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.ZeroFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.OneFactor, blendDstAlpha: THREE.ZeroFactor })); this.d.renderOrder = 2; }
  }
  update(dt: number, region: number) {
    this.t -= dt; const C = this.e.camera, T = this.e.terrain; this.u.uCw.value.set(cam.x, cam.z); this.u.uRegion.value.x = region; this.fr.setFromProjectionMatrix(this.M.multiplyMatrices(C.projectionMatrix, C.matrixWorldInverse)); if (this.has.size > 9000) this.has.clear(); let n = 0; const o = { sd: 0, tree: 0, veg: 0 }, cs = this.u.uCs.value;
    for (const ring of [0, 1]) { const S = (ring ? cs.y : cs.x) * B, r0 = ring ? this.R1 * .42 : tier.treeR * .84, r1 = ring ? this.R1 : this.R1 * .5, i0 = Math.floor((cam.x - r1) / S), i1 = Math.floor((cam.x + r1) / S), j0 = Math.floor((cam.z - r1) / S), j1 = Math.floor((cam.z + r1) / S);
      for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) { const x = i * S - cam.x, z = j * S - cam.z, cx = x + S / 2, cz = z + S / 2, d = Math.hypot(cx, cz); if (d - S * .71 > r1 || d + S * .71 < r0 || n >= 900) continue; const y = T.height(cx + cam.x, cz + cam.z) - cam.y; this.box.min.set(x - 14, y - S * .45, z - 14); this.box.max.set(x + S + 14, y + S * .45 + 30, z + S + 14); if (!this.fr.intersectsBox(this.box)) continue;
        const k = ((i + 8192) * 16384 + j + 8192) * 2 + ring; let h = this.has.get(k); if (h === undefined) { h = 0; for (let q = 0; q < 25 && !h; q++) { T.mask(i * S + (q % 5 + .5) * S / 5, j * S + ((q / 5 | 0) + .5) * S / 5, o); if (o.tree > .22) h = 1; } if (o.sd > -499) this.has.set(k, h); } if (!h) continue; this.a[n * 3] = i; this.a[n * 3 + 1] = j; this.a[n * 3 + 2] = ring; n++; } }
    this.n = n; this.b.clearUpdateRanges(); this.b.addUpdateRange(0, n * 3); this.b.needsUpdate = true; this.g.instanceCount = n; this.m.visible = n > 0; if (this.d) this.d.visible = n > 0;
  }
}
