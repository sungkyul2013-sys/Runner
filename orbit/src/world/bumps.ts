import * as THREE from 'three';
import type { Engine } from '../core/engine';
import { CURVE, LIT, PREC } from '../core/glsl';
import { U, cam, tier } from '../core/shared';
import { S } from '../game/body';
import type { REdge } from './city';
/** What lies on ordinary roads: speed humps, potholes, trench repairs, manhole covers, gutter grates and bridge joints. Placed by rule from the road itself, so the wheels and the picture always agree. */
export const BK = { HUMP: 1, HOLE: 2, PATCH: 3, LID: 4, GRATE: 5, JOINT: 6 } as const;
/** centre along and across the road (right is positive), size along and across, height */
export interface Bump { k: number; s: number; t: number; L: number; W: number; h: number; sd: number }
export const HUMP_H = .1;
const rng = (a: number) => () => { a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
const sm = (a: number, b: number, x: number) => { x = Math.max(0, Math.min(1, (x - a) / (b - a))); return x * x * (3 - 2 * x); };
const store = new WeakMap<REdge, Bump[]>();
export function bumps(e: REdge): Bump[] {
  const had = store.get(e); if (had) return had; const o: Bump[] = [], r = rng(Math.imul(Math.round(e.ch.x0 + e.x[0]), 73856093) ^ Math.imul(Math.round(e.ch.z0 + e.z[0]), 19349663) ^ Math.round(e.L * 8)), a = (e.f0 & 16 ? 0 : e.r0) + 5, b = e.L - (e.f1 & 16 ? 0 : e.r1) - 5, n = b - a, c = e.c, hw = e.hw;
  if (e.f === 1) { const at = (s: number) => o.push({ k: BK.JOINT, s, t: 0, L: .44, W: hw * 2, h: .005, sd: r() }); if (e.L > 8) { at(.5); at(e.L - .5); const m = Math.floor(e.L / 45); for (let i = 1; i < m; i++) at(e.L * i / m); } }
  else if (e.f === 0 && n > 8) {
    const hs: number[] = []; if ((c === 5 || c === 6) && !e.link && n > 60 && r() < (c === 5 ? .62 : .45)) { const m = Math.max(1, Math.round(n / 165)); for (let i = 0; i < m; i++) { const s = a + n * (i + .5) / m + (r() - .5) * 14, big = c === 5; hs.push(s); o.push({ k: BK.HUMP, s, t: 0, L: big ? 3.6 : 2.2, W: hw * 2 - .16, h: big ? HUMP_H : .075, sd: r() }); } }
    const free = (s: number, g: number) => hs.every((h) => Math.abs(h - s) > 2 + g);
    if (c >= 2 && !e.link) {
      for (let s = a + r() * 24; s < b; s += 24 + r() * 42) { const R = r() < .75 ? .33 : .45, t = (r() * 2 - 1) * (hw - .95), h = (r() - .58) * .014, sd = r(); if (free(s, R)) o.push({ k: BK.LID, s, t, L: R * 2.6, W: R * 2.6, h, sd }); }
      if (e.walk > 0 && c <= 5) for (let s = a + 6 + r() * 10; s < b; s += 21 + r() * 4) for (const q of [-1, 1]) if (free(s, .5)) o.push({ k: BK.GRATE, s, t: q * (hw - .27), L: .62, W: .42, h: -.01, sd: r() });
      for (let s = a + r() * 60; s < b; s += 38 + r() * 70) { const L = 1.4 + r() * r() * 13, W = Math.min(hw * 1.6, .8 + r() * 1.7), t = (r() * 2 - 1) * (hw - W / 2 - .3), h = (r() < .6 ? -1 : 1) * (.003 + r() * .005), sd = r(); if (r() < (c >= 5 ? .85 : .5) && s + L / 2 < b && free(s, L / 2)) o.push({ k: BK.PATCH, s, t, L, W, h, sd }); }
    }
    if (c >= 3) for (let s = a + r() * 90; s < b; s += 70 + r() * 150) { const L = .4 + r() * .55, W = L * (.7 + r() * .4), t = (r() < .5 ? -1 : 1) * hw * (.28 + r() * .42), h = -(.032 + r() * .036), sd = r(); if (r() < (c >= 5 ? .55 : .22) && free(s, 1)) o.push({ k: BK.HOLE, s, t, L, W, h, sd }); }
  }
  o.sort((p, q) => p.s - q.s); store.set(e, o); return o;
}
/** height added at a point of the road, and what the tyre stands on there (-1 = plain road) */
export function bumpAt(e: REdge, s: number, t: number, o: { h: number; s: number }) {
  o.h = 0; o.s = -1; const l = bumps(e); if (!l.length) return; let i = 0, j = l.length; while (i < j) { const m = (i + j) >> 1; if (l[m].s < s - 7.3) i = m + 1; else j = m; }
  for (; i < l.length; i++) { const b = l[i]; if (b.s > s + 7.3) break; const x = s - b.s, y = t - b.t; if (Math.abs(x) > b.L / 2 || Math.abs(y) > b.W / 2) continue;
    switch (b.k) {
      case BK.HUMP: { const q = 2 * x / b.L; o.h += b.h * (1 - q * q) * sm(b.W / 2, b.W / 2 - .35, Math.abs(y)); o.s = S.paint; return; }
      case BK.HOLE: { const q = Math.hypot(2 * x / b.L, 2 * y / b.W); if (q < 1) { o.h += b.h * sm(1, .62, q); o.s = S.gravel; } break; }
      case BK.PATCH: o.h += b.h; break; case BK.LID: if (x * x + y * y < b.L * b.L * .148) { o.h = b.h; o.s = S.metal; } break;
      case BK.GRATE: o.h = b.h; o.s = S.metal; break; default: { const q = Math.abs(x); o.h += q < .035 ? -.016 : q < .16 ? b.h : b.h * .5; if (q < .16) o.s = S.metal; } } }
}
const NF = 12, MAXH = 64, MAXF = 1100;
const VERT = PREC + CURVE + /* glsl */ `
in vec4 iP, iQ, iR; uniform vec3 uO; uniform float uCamAlt; out vec3 vP; out vec3 vR; out vec2 vL; out vec3 vN; flat out vec4 vI; flat out vec2 vD;
void main(){
  vec2 d = vec2(iP.w, iQ.x); float a = position.z*iQ.y, c = position.x*iQ.z, h = 0., g = iR.z; vD = d; vI = vec4(iR.xy, iQ.z, iQ.y); vL = vec2(c,a);
  if (iR.x < 1.5) { float q = position.z*2., e = smoothstep(1., 1.-.7/iQ.z, abs(position.x)*2.); h = iQ.w*(1.-q*q)*e+.004; g += -iQ.w*4.*q/iQ.y*e; }
  vN = normalize(vec3(-g*d.x, 1., -g*d.y)); vP = uO+iP.xyz+vec3(d.x*a-d.y*c, iR.z*a+h, d.y*a+d.x*c); vR = curve(vP,uCamAlt); float D = length(vP);
  vec4 r = projectionMatrix*viewMatrix*vec4(vR,1.); float k = .0009+iR.w*.00022+.005*smoothstep(120.,1500.,D); vec4 q = projectionMatrix*viewMatrix*vec4(vR*(1.-k),1.); r.z = q.z/q.w*r.w; gl_Position = r;
}`;
const FRAG = LIT + /* glsl */ `
in vec3 vP; in vec3 vR; in vec2 vL; in vec3 vN; flat in vec4 vI; flat in vec2 vD; uniform float uFar; layout(location=0) out vec4 o;
vec3 relief(vec3 N, float h){ vec3 a = dFdx(vP), b = dFdy(vP), r1 = cross(b,N), r2 = cross(N,a); float d = dot(a,r1); return normalize(abs(d)*N-sign(d)*(dFdx(h)*r1+dFdy(h)*r2)+N*1e-9); }
void main(){
  float dist = length(vP); if (dist > uFar) discard; vec3 v = -vP/dist, N = normalize(vN); vec2 w = vP.xz+uCamW.xz, hs = vI.zw*.5, fw = fwidth(vL)+.0015; int k = int(vI.x+.5); float sd = vI.y, near = smoothstep(75.,22.,dist);
  Surf s; s.metal = 0.; s.emit = vec3(0.); s.spec = .45; s.ao = 1.; s.n = N; s.rough = .86; float al = saturate(min((hs.x-abs(vL.x))/fw.x,(hs.y-abs(vL.y))/fw.y)+.5); vec4 a = texture(uDet,vec3(w*.9,6.)), n4 = texture(uDet,vec3(w*.9,18.)); vec3 nn = vec3(n4.x*2.-1.,0.,n4.y*2.-1.)*near;
  if (k == 1) {
    vec3 as = vec3(.062)*mix(vec3(1.),a.rgb*2.,.7); float q = (vL.x*sign(vL.y+1e-4)+abs(vL.y))/.9+.25, f = fwidth(vL.x)/.9+.004, st = saturate((abs(fract(q)-.5)-.25)/f+.5), wt = smoothstep(.55,.2,abs(abs(vL.x)-hs.x*.52)/(hs.x*.5));
    float wear = smoothstep(.2,.62,vnoise(w*2.3)*.55+vnoise(w*9.)*.35+vnoise(w*27.)*.2*near+.12-.16*wt); s.alb = mix(as, mix(vec3(.62,.36,.035),vec3(.6,.6,.57),st)*mix(vec3(1.),a.rgb*2.,.35), wear*.95); s.rough = mix(.88,.6,wear); s.n = normalize(N+nn*.55); s.ao = mix(1.,.65+.5*a.a,near*.5);
  } else if (k == 2) {
    vec2 q = vL/hs; float r = length(q)+(vnoise(vL*7.+sd*91.)-.5)*.42+(vnoise(vL*21.+sd*37.)-.5)*.2; al = smoothstep(1.,.9,r); float in_ = smoothstep(.93,.66,r); vec4 g = texture(uDet,vec3(vL*1.1+sd*7.,5.)), gn = texture(uDet,vec3(vL*1.1+sd*7.,17.)); vec2 dir = normalize(q+1e-4); vec3 out_ = vec3(vD.x*dir.y-vD.y*dir.x,0.,vD.y*dir.y+vD.x*dir.x);
    s.alb = mix(vec3(.11,.105,.1),vec3(.085,.078,.07),in_)*mix(vec3(1.),g.rgb*2.,.9); s.n = normalize(N-out_*.85*smoothstep(.55,.72,r)*smoothstep(.98,.82,r)+vec3(gn.x*2.-1.,0.,gn.y*2.-1.)*near*1.2); s.ao = mix(1.,.42+.4*g.a,in_); s.rough = .95; float pud = uWet*smoothstep(.72,.5,r); s.alb *= 1.-.6*pud; s.rough = mix(s.rough,.04,pud); s.n = normalize(mix(s.n,N,pud));
  } else if (k == 3) {
    float rag = (vnoise(w*5.)-.5)*.05+(vnoise(w*19.)-.5)*.02; float ed = min(hs.x-abs(vL.x),hs.y-abs(vL.y))+rag-.03; float f = max(fw.x,fw.y); al = saturate(ed/f+.5)*.96; float t = .034+.05*fract(sd*7.13); s.alb = vec3(t,t,t*1.04)*mix(vec3(1.),a.rgb*2.,.6*near+.1)*(.85+.3*vnoise(w*.7+sd*40.)); s.rough = .8; s.n = normalize(N+nn*.55); float tar = saturate((.028-ed)/f+.5)*near; s.alb = mix(s.alb,vec3(.018),tar*.85); s.rough = mix(s.rough,.42,tar);
  } else if (k == 4) {
    float r = length(vL), R = hs.x*.77, f = max(fw.x,fw.y); al = saturate((hs.x-r+(vnoise(w*17.)-.5)*.02)/f+.5); float iron = saturate((R-r)/f+.5), gap = saturate((.012-abs(r-R))/f+.5); float pt = fract(sd*5.7), h; vec2 u = vL; if (sd > .5) u = vec2(u.x*.8+u.y*.6,u.y*.8-u.x*.6);
    if (pt < .4) { vec2 g = abs(fract(u*15.)-.5); h = smoothstep(.36,.3,max(g.x,g.y)); } else if (pt < .72) { float an = atan(u.y,u.x), rr = r/R*5.; h = smoothstep(.4,.33,abs(fract(rr)-.5))*smoothstep(.42,.34,abs(fract(an/6.2832*(6.+6.*floor(rr)))-.5)); } else { vec2 g = u*13.; float p = mod(floor(g.x)+floor(g.y),2.); g = fract(g)-.5; if (p > .5) g = g.yx; h = smoothstep(.2,.14,length(g*vec2(1.,2.6))); }
    h *= step(r,R*.9); vec3 col = vec3(.034,.033,.034)*mix(vec3(1.),a.rgb*2.,.7); s.alb = mix(col, mix(vec3(.115,.1,.088),vec3(.16,.15,.14),h*.8*near)*(.7+.6*vnoise(vL*9.+sd*50.)), iron); s.metal = iron*.7; s.rough = mix(.8, mix(.62,.36,h), iron); s.n = normalize(N+nn*.4*(1.-iron)); if (dist < 45.) s.n = normalize(mix(N,relief(N,h*.0045),iron*smoothstep(45.,18.,dist))+s.n-N); s.alb *= 1.-.85*gap; s.ao = 1.-.5*gap;
  } else if (k == 5) {
    float fr = min(hs.x-abs(vL.x),hs.y-abs(vL.y)), bar = saturate((abs(fract(vL.y/.044)-.5)-.2)*.044/fw.y+.5), c2 = step(abs(abs(vL.x)-.07),.008); bar = mix(.5,max(bar,c2),smoothstep(.05,.012,fw.y)); float st = max(bar,step(fr,.035)); s.alb = mix(vec3(.004),vec3(.2,.185,.17)*(.7+.6*vnoise(w*13.)),st); s.metal = .7*st; s.rough = mix(1.,.5,st);
  } else {
    float x = vL.y, z = abs(fract(vL.x/.12)-.5)*2., tooth = (smoothstep(.35,.65,z)-.5)*.07, f = fw.y, g = saturate((.011-abs(x-tooth))/f+.5), steel = saturate((.145-abs(x))/f+.5); s.alb = mix(vec3(.24,.23,.215)*mix(vec3(1.),a.rgb*2.,.6), vec3(.3,.285,.26)*(.75+.5*vnoise(vec2(vL.x*3.,x*30.))), steel)*(1.-.93*g); s.metal = .8*steel*(1.-g); s.rough = mix(.9,.42,steel); al *= smoothstep(hs.x,hs.x-.03,abs(vL.x)); if (dist > 90.) s.alb = mix(s.alb,vec3(.12),smoothstep(90.,160.,dist));
  }
  if (uWet > 0. && k != 2) { s.alb *= mix(1.,.6,uWet); s.rough = mix(s.rough,.25,uWet*.75); }
  al *= smoothstep(uFar,uFar*.72,dist); if (al < .004) discard; gN = N; o = vec4(applyAP(shade(s,vP,v,sunShadow(vP,N)),vR), al);
}`;
export class Bumps {
  private h = this.pool(MAXH, 3, 16); private f = this.pool(MAXF, 1, 1); private O = { x: 0, z: 0 }; private at = [1e9, 1e9]; private dirty = true; private tick = 0; on = true;
  constructor(private e: Engine) { e.onUpdate.push((dt) => this.update(dt)); e.city.onChunk.push(() => { this.dirty = true; }); }
  private pool(max: number, nx: number, nz: number) {
    const g = new THREE.InstancedBufferGeometry(), p: number[] = [], ix: number[] = []; for (let j = 0; j <= nz; j++) for (let i = 0; i <= nx; i++) { const x = nx === 3 ? [-.5, -.44, .44, .5][i] : i - .5; p.push(x, 0, j / nz - .5); if (i < nx && j < nz) { const a = j * (nx + 1) + i, b = a + nx + 1; ix.push(a, b, a + 1, a + 1, b, b + 1); } } g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setIndex(ix);
    const a = new Float32Array(max * NF), b = new THREE.InstancedInterleavedBuffer(a, NF); b.setUsage(THREE.DynamicDrawUsage); for (const [k, q] of [['iP', 0], ['iQ', 4], ['iR', 8]] as [string, number][]) g.setAttribute(k, new THREE.InterleavedBufferAttribute(b, 4, q)); g.instanceCount = 0;
    const u = { ...U, uO: { value: new THREE.Vector3() }, uFar: { value: 120 } }; const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: VERT, fragmentShader: FRAG, uniforms: u, side: THREE.DoubleSide, transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor })); m.frustumCulled = false; m.matrixAutoUpdate = m.matrixWorldAutoUpdate = false; m.renderOrder = max === MAXH ? 3 : 2; this.e?.fx.add(m); return { a, b, g, m, u, n: 0, max };
  }
  private build() {
    for (const p of [this.h, this.f]) if (!p.m.parent) this.e.fx.add(p.m); this.O = { x: Math.round(cam.x / 64) * 64, z: Math.round(cam.z / 64) * 64 }; this.h.n = this.f.n = 0; const q = tier.name === 'low' ? .6 : tier.name === 'mid' ? .8 : 1, Rf = 125 * q, Rh = 270 * q; this.f.u.uFar.value = Rf - 8; this.h.u.uFar.value = Rh - 8;
    this.e.city.near(cam.x, cam.z, Rh, (e) => { const l = bumps(e); let i = 0; const c = e.ch, m = e.s.length; for (const b of l) { while (i < m - 2 && e.s[i + 1] < b.s) i++; const L = e.s[i + 1] - e.s[i] || 1, t = (b.s - e.s[i]) / L, dx = (e.x[i + 1] - e.x[i]) / L, dz = (e.z[i + 1] - e.z[i]) / L, g = (e.y[i + 1] - e.y[i]) / L, x = c.x0 + e.x[i] + (e.x[i + 1] - e.x[i]) * t - dz * b.t, z = c.z0 + e.z[i] + (e.z[i + 1] - e.z[i]) * t + dx * b.t, y = e.y[i] + (e.y[i + 1] - e.y[i]) * t + (e.k[i] + (e.k[i + 1] - e.k[i]) * t) * b.t + .021, d = Math.hypot(x - cam.x, z - cam.z), hump = b.k === BK.HUMP; if (d > (hump ? Rh : Rf)) continue; const p = hump ? this.h : this.f; if (p.n >= p.max) continue; p.a.set([x - this.O.x, y, z - this.O.z, dx, dz, b.L, b.W, hump ? b.h : 0, b.k, b.sd, g, e.lev], p.n++ * NF); } });
    for (const p of [this.h, this.f]) { p.b.clearUpdateRanges(); p.b.addUpdateRange(0, p.n * NF); p.b.needsUpdate = true; p.g.instanceCount = p.n; }
  }
  private update(dt: number) {
    this.tick -= dt; const low = cam.y - Math.max(0, this.e.terrain.height(cam.x, cam.z)) < 260 && this.on; this.h.m.visible = this.f.m.visible = low; if (!low) return; if ((this.dirty && this.tick <= 0) || Math.hypot(cam.x - this.at[0], cam.z - this.at[1]) > 9) { this.dirty = false; this.tick = .3; this.at = [cam.x, cam.z]; this.build(); }
    for (const p of [this.h, this.f]) { p.m.visible = p.n > 0; p.u.uO.value.set(this.O.x - cam.x, -cam.y, this.O.z - cam.z); }
  }
}
