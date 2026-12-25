import * as THREE from 'three';
import type { Engine } from '../core/engine';
import { U, cam, tier } from '../core/shared';
import type { Lamp } from '../world/props';
import { CURVE, LIT, PREC } from '../core/glsl';
import { TexArray } from '../core/glx';
import { BASE } from '../world/loader';
import { fetchModel, Lod, Pack } from './pack';
/** Vehicles in the world. Every part of every model is instanced: one draw call per part and detail level however many cars are on screen. */
export const LAMP = { head: 1, tail: 2, brake: 3, left: 4, right: 5, rev: 6, nav: 7, strobe: 8, cabin: 9, drl: 10, beacon: 11, navr: 12, navg: 13 } as const;
const NI = 24;
const VI = /* glsl */ `
in vec4 aP; in vec4 aA; in vec4 aB; in vec4 iM0; in vec4 iM1; in vec4 iM2; uniform float uQ;
vec3 obj(){ return aP.xyz*uQ; }
uniform vec4 uDent[4]; // the player's bodywork: where it was hit, how deep
vec3 dent(vec3 p){ return p; }
vec3 place(vec3 p){ vec4 q = vec4(p,1.); return vec3(dot(iM0,q),dot(iM1,q),dot(iM2,q)); }`;
const VV = PREC + CURVE + VI + /* glsl */ `
in vec2 aT; in vec4 iC; in vec4 iD; in vec4 iL; uniform float uCamAlt, uUm, uIn, uCab; uniform vec4 uMir; uniform vec4 uMa[48]; uniform vec4 uMb[48]; uniform vec4 uScrB;
out vec3 vP; out vec3 vR; out vec3 vN; out vec3 vO; out vec2 vT; out vec4 vK; flat out vec4 vA; flat out vec4 vB; flat out vec4 vD; flat out float vH;
vec3 unp(float c){ return vec3(floor(c/65536.), mod(floor(c/256.),256.), mod(c,256.))/255.; }
void main(){
  vec3 p = dent(obj()); vO = p; int id = int(aA.z+.5); vec4 a = uMa[id], b = uMb[id]; vec2 e = (vec2(aA.x>127.5?aA.x-256.:aA.x, aA.y>127.5?aA.y-256.:aA.y)*16.+vec2(mod(aP.w,16.),floor(aP.w/16.)))/2032.; vec3 n = vec3(e.x,1.-abs(e.x)-abs(e.y),e.y); if (n.y < 0.) n.xz = (1.-abs(n.zx))*vec2(n.x>=0.?1.:-1., n.z>=0.?1.:-1.);
  vP = place(p); vN = vec3(dot(iM0.xyz,n),dot(iM1.xyz,n),dot(iM2.xyz,n)); vT = aT*uUm; if (int(a.w+.5) == 5) vT = (vT-uScrB.xy)*uScrB.zw; vK = vec4(aB.rgb/255.,aA.w/255.); vK.rgb *= vK.rgb;
  float fl = b.w, lamp = mod(fl,16.), slot = mod(floor(fl/16.),8.); if (slot > .5) { float c = slot < 4.5 ? iC[int(slot)-1] : iD[int(slot)-5]; if (c >= 0.) { vec3 u = unp(c); a.rgb = u*u; } }
  vA = a; float L = iL[int(lamp)>>2]; float m = mod(lamp,4.); float s4 = m < .5 ? 1. : m < 1.5 ? 4. : m < 2.5 ? 16. : 64.; vB = vec4(b.x,b.y,b.z, lamp < .5 ? 0. : lamp+mod(floor(L/s4),4.)*.25); vH = step(1.5,iD.z); vD = vec4(floor(fl/128.)>.5?1.:0., iD.z-2.*vH, iD.w, slot);
  vR = curve(vP,uCamAlt); if (uMir.w > 0.) vR.y = 2.*uMir.y-vR.y; vec4 q = projectionMatrix*viewMatrix*vec4(vR,1.); // seen in a glossy floor
  if (uIn > .5 && uCab < .5 && mod(aA.w,2.) > .5) { float d = length(vR), k = .03*smoothstep(7.,15.,d)/d; vec4 w = projectionMatrix*viewMatrix*vec4(vR*(1.+k),1.); q.z = w.z/w.w*q.w; } // from afar the lining always stays behind the skin
  gl_Position = q;
}`;
const FC = '#define MACHINE\n' + LIT + /* glsl */ `
in vec3 vP; in vec3 vR; in vec3 vN; in vec3 vO; in vec2 vT; in vec4 vK; flat in vec4 vA; flat in vec4 vB; flat in vec4 vD; flat in float vH; layout(location=0) out vec4 o;
uniform sampler2DArray uVa, uVn; uniform sampler2D uScr; uniform float uScrOn, uCab; uniform vec4 uMir; uniform vec4 uStd;
vec3 facing(vec3 N, vec3 v){ vec3 g = cross(dFdx(vP),dFdy(vP)); if (dot(g,v) < 0.) g = -g; if (dot(N,g) < 0.) N = -N; return N; }
vec3 bump(vec3 N, vec3 t){ vec3 a = dFdx(vP), b = dFdy(vP); vec2 d1 = dFdx(vT), d2 = dFdy(vT); vec3 q = cross(b,N), p = cross(N,a); vec3 T = q*d1.x+p*d2.x, B = q*d1.y+p*d2.y; float im = inversesqrt(max(dot(T,T),dot(B,B))+1e-20); return normalize(T*im*t.x-B*im*t.y+N*t.z); }
/** what a smooth surface mirrors: sky, street, sun disc */
// showroom: two long soft lights above the car and one low band on each side; they exist only as reflections
vec3 studio(vec3 p, vec3 r, float ro){
  if (uStd.w <= 0.) return vec3(0.); vec3 q = p-uStd.xyz, o = vec3(0.); float k = 0.;
  if (r.y > .03) { float t = max(3.3-q.y,.2)/r.y, w = .03+ro*t*.9; vec2 h = q.xz+r.xz*t; k += (1.-smoothstep(.26-w,.26+w,abs(abs(h.x)-1.15)))*(1.-smoothstep(3.4-w,3.7+w,abs(h.y))); }
  if (abs(r.x) > .05) { float t = (sign(r.x)*5.2-q.x)/r.x, w = .02+ro*t*.7; vec2 h = vec2(q.y+r.y*t, q.z+r.z*t); k += .62*smoothstep(.95-w,1.02+w,h.x)*(1.-smoothstep(1.62-w,1.7+w,h.x))*(1.-smoothstep(4.6-w,5.4+w,abs(h.y))); }
  return vec3(1.,.985,.955)*dot(textureLod(uEnv, octEnc(vec3(0.,.94,.34)), 5.).rgb, vec3(.25,.5,.25))*k*uStd.w;
}
uniform vec4 uLp[8]; uniform vec3 uLq[8]; uniform float uLn;
/** the nearest street lamps as small bright panes in the lacquer: they run over the body while it drives */
vec3 lampsIn(vec3 p, vec3 r, float ro){
  vec3 o = vec3(0.); if (uLn < .5) return o; float fw = min(length(fwidth(r))*.7,.2)+ro*ro*2.+.004;
  for (int i=0;i<8;i++) { if (float(i) > uLn-.5) break; vec3 L = uLp[i].xyz-p; float d = length(L), c = dot(r,L)/d; if (c < .86) continue; float a2 = 2.*(1.-c), q = uLp[i].w/d, w = q+fw; o += uLq[i]*(min(exp(-a2/(w*w)*1.4)*q*q/(w*w)*5200.,1400.)+3.2*exp(-a2*170.)+.5*exp(-a2*24.)); } return o;
}
vec3 lampSheen(vec3 p, vec3 N, vec3 v, vec3 f0, float a){
  vec3 o = vec3(0.); if (uLn < .5) return o; float nv = max(dot(N,v),.02);
  for (int i=0;i<8;i++) { if (float(i) > uLn-.5) break; vec3 L = uLp[i].xyz-p; float d2 = dot(L,L); L *= inversesqrt(d2); float nl = dot(N,L); if (nl <= 0.) continue; vec3 h = normalize(v+L); o += uLq[i]*(600./d2*nl*min(D_GGX(saturate(dot(N,h)),a)*V_Smith(nv,nl,a),60.)); } return o*f0;
}
vec3 mirrorOf(vec3 N, vec3 v, float ro, float sh, out vec3 sunS){
  vec3 r = reflect(-v,N); vec2 m = sunMask(vP); vec3 sunC = uSunE*transmittance((uCamAlt+vP.y)*.001, uSunDir.y); vec4 oc = skyOcc(vP+vec3(0.,1.,0.)); vec3 lb = bounce(sunC, oc.w, m.y);
  float near = dot(vP,vP); vec2 far = vP.xz+uCamW.xz+normalize(r.xz+1e-4)*26.; float sil = (vnoise(far*.19)*.65+vnoise(far*.61)*.35-.5)*(near < 2500. ? .3 : 0.)*(1.-ro), ew = .19*(ro+.22); // the edge between street and sky is a skyline of roofs and trees, and it moves past as the car drives
  vec3 e = mix(lb, envMap(r,ro)*mix(1.,.35+.65*m.y,.5), smoothstep(.29-ew,.29+ew,.5*oc.w+dot(oc.xyz,r)+sil)); if (near < (uTier > .5 ? 6400. : 220.)) { vec4 h = cityHit(vP+N*.4, r, sunC, m.y); e = mix(e, h.rgb, h.a*(1.-ro)); }
  if (near < 900.) e += lampsIn(vP, r, ro); if (gCv > 0.) { e = mix(e, cvEnv(r,ro,vP), gCv); sh *= 1.-gCv; }
  e += lamps(vP+r*3., vec3(0.,1.,0.))*.25*smoothstep(.2,-.5,r.y); float nl = max(dot(N,uSunDir),0.), a = max(ro*ro,.0018); vec3 h = normalize(v+uSunDir); float nh = saturate(dot(N,h)), nv = max(dot(N,v),.001), nn = max(nl,.001); sunS = sunC*(nl*(min(D_GGX(nh,a)*V_Smith(nv,nn,a),900.)+.3*D_GGX(nh,.085)*V_Smith(nv,nn,.085))*sh*m.x*m.y); return e+studio(vP,r,ro);
}
vec3 lampCol(float id){ return id < 1.5 ? vec3(1.,.93,.82) : id < 3.5 ? vec3(1.,.02,.012) : id < 5.5 ? vec3(1.,.36,.02) : id < 6.5 ? vec3(1.,.95,.9) : id < 8.5 ? vec3(1.) : id < 9.5 ? vec3(1.,.72,.42) : id < 10.5 ? vec3(.86,.93,1.) : id < 12.5 ? vec3(1.,.03,.02) : vec3(.03,1.,.25); }
`;
const FO = FC + /* glsl */ `
void main(){
  if (uMir.w > 0. && (length(vP.xz-uMir.xz) > uMir.w || vP.y < uMir.y-.02)) discard;
  gCv = uCw.w*step(.5,vH); float dist = length(vP); vec3 v = -vP/dist, N = facing(normalize(vN),v), N0 = N; int k = int(vA.w+.5); Surf s; s.alb = vA.rgb*vK.rgb; s.rough = vB.x; s.metal = vB.y; s.spec = .5; s.emit = vec3(0.); s.ao = vK.a;
  if (vB.z > -.5 && k != 5) { vec4 t = texture(uVa, vec3(vT,vB.z)); if (t.a < .25) discard; vec4 n = texture(uVn, vec3(vT,vB.z)); s.alb *= t.rgb; s.metal = saturate(t.a*2.-1.004); s.rough = clamp(n.b,.04,1.); if (vD.x > .5) { vec2 q = n.xy*2.-1.; N = bump(N, vec3(q, sqrt(max(.05,1.-dot(q,q))))); } }
  float coat = 0., cr = .025; float px = length(fwidth(vO)); vec3 q = vO;
  if (k == 1) { float fin = vD.z; coat = 1.; s.rough = .46; s.metal = fin < .5 ? .05 : fin < 1.5 ? .5 : fin < 2.5 ? .42 : fin < 3.5 ? .1 : 1.; if (fin > .5 && fin < 2.5) s.rough = .38; if (fin > 3.5) { s.rough = .1; } else if (fin > 2.5) { coat = .12; cr = .42; s.rough = .55; }
    else if (fin > .5 && uTier > 1.5 && dist < 14.) { float c = exp2(ceil(log2(max(px*.9,.0006)))); vec3 g = floor(q/c); float h = hash13(g), h2 = hash13(g+7.3); float fa = smoothstep(.006,.0012,px); s.alb *= 1.+(h-.5)*.22*fa; N = normalize(N+(vec3(h,h2,fract(h*17.+h2*3.))-.5)*.13*fa); }
    if (fin > 1.5 && fin < 2.5) s.alb = mix(s.alb, s.alb.brg*1.1+.04, .35*p5(1.-abs(dot(N0,v)))*3.); if (uCab > 1.5) { float w = smoothstep(1.75,1.3,dist); s.alb = mix(s.alb, vec3(.0105,.0115,.0125), w); s.metal *= 1.-w; s.rough = mix(s.rough,.62,w); coat *= 1.-w; } }
  else if (k == 2) { s.rough = .82; s.alb = max(s.alb,vec3(.012))*.9; s.spec = .35; }
  else if (k == 8) { float g = smoothstep(.0035,.0008,px); vec2 u = abs(N0.y) > .6 ? q.xz : abs(N0.x) > .6 ? q.zy : q.xy; float a = vnoise(u*420.)+.5*vnoise(u*860.+7.), b = vnoise(u*420.+vec2(.6,0.))+.5*vnoise(u*860.+vec2(7.9,7.)); s.alb *= .82+.24*a*g+.18*(1.-g); N = normalize(N+(a-b)*.16*g*vec3(N0.y,-N0.x,N0.z)); s.spec = .42; s.metal = 0.; }
  else if (k == 9) { vec2 u = (abs(N0.y) > .55 ? q.xz : abs(N0.x) > .55 ? q.zy : q.xy)*340.; float w = mod(floor(u.x)+floor(u.y)*1.,4.); float g = smoothstep(.006,.0012,px); float c = step(w,1.5); s.alb = vec3(.012,.0125,.0135)*mix(1.,.45+1.7*c,g); s.rough = .42; s.metal = .25; N = normalize(N+(c-.5)*.12*g*vec3(N0.y,N0.x,-N0.z)); coat = .9; }
  else if (k == 10) { float a = vnoise(vec2(q.x*9.+vnoise(q.xz*vec2(4.,22.))*3., (q.z+q.y)*140.)); s.alb *= .55+.8*a; coat = 1.; cr = .035; s.rough = .5; }
  else if (k == 3) { s.metal = 1.; if (vB.z < -.5) { s.rough = max(s.rough,.035); } }
  else if (k == 4) { float id = floor(vB.w+.001), L = fract(vB.w+.001)*4.; vec3 lc = lampCol(id); float nv = saturate(dot(N,v)), hot = .5+.5*nv*nv; if (s.rough > .45) { vec2 u = (abs(N0.x) > .7 ? q.zy : q.xy)*70., f = fract(u)-.5; float k = smoothstep(.02,.004,px); N = normalize(N+vec3(f.x,f.y,0.)*.35*k); hot = mix(.8,.55+.45*smoothstep(.55,.1,length(f)),k); } coat = 1.; cr = .03; s.rough = min(s.rough,.25); s.emit = lc*(L < .5 ? 0. : L < 1.5 ? 1.5 : L < 2.5 ? 9. : 26.)*(id > 1.5 && id < 3.5 ? mix(1.,.42,uNight) : 1.) /* red stays red for the eye that has adapted to the dark */ *hot*mix(1.,saturate(dot(s.alb,vec3(.6,.3,.1))*2.6+.25),L < 2.5 ? .7 : .35); }
  else if (k == 5) { coat = 1.; cr = .05; s.rough = .4; s.metal = 0.; vec3 t = uScrOn > .5 ? texture(uScr, vT).rgb : vec3(.004,.006,.01); s.alb = vec3(.006); s.emit = t*mix(1.6,.55,uNight); }
  else if (k == 7) { s.emit = vA.rgb*(vB.w > .5 ? (.15+1.4*uNight) : 1.); }
  if (vD.y > .01 && k != 5) { float h = saturate(1.05-vO.y*.95), nz = vnoise(q.zy*7.+q.x*3.)*.65+vnoise(q.zx*31.+q.y*23.)*.35, d = saturate(vD.y*1.5*(h*.9+.28*max(N0.y,0.)+.1)-(1.-nz)*.55); s.alb = mix(s.alb, vec3(.16,.13,.095), d*.86); s.rough = mix(s.rough,.94,d); s.metal *= 1.-d; coat *= 1.-d*.9; s.emit *= 1.-d*.7; }
  if (uWet > .01) { float w = uWet*saturate(N0.y+.4); coat = max(coat, w*.8); cr = mix(cr,.12,w*.4*vnoise(q.xz*60.)); }
  if (uCab > 1.001 && uCab < 1.5 && k != 1 && k != 5) { float w = (uCab-1.)*(1.-smoothstep(1.5,2.1,dist)); s.emit += s.alb*ambientCube(vec3(0.,1.,0.))*w*(.3+.7*s.ao)*(1.+.8*max(-N.y,0.)); }
  s.n = N; gN = N0; float sh = sunShadow(vP,N0); bool mir = s.metal > .6 && s.rough < .3; if (mir) { vec3 sn; gRefl = vec4(mirrorOf(N,v,s.rough,0.,sn),1.); }
  vec3 c = shade(s,vP,v,sh); if (k == 1 || k == 3) c += lampSheen(vP,N,v,mix(vec3(.04),s.alb,s.metal),max(s.rough*s.rough,.02)); if (uStd.w > 0.) c += studio(vP, reflect(-v,N), s.rough)*envBRDF(mix(vec3(.04),s.alb,s.metal), s.rough, max(dot(N,v),.02))*s.ao+s.alb*(1.-s.metal)*s.ao*(.35+.65*max(N.y,0.))*dot(textureLod(uEnv, vec2(.5), 5.).rgb, vec3(.33))*.03*uStd.w; if (coat > .01) { vec3 sn; vec3 e = mirrorOf(N0,v,cr,sh,sn); float F = (.055+.945*pow(1.-max(dot(N0,v),0.),4.4))*coat, oa = saturate(.35+s.ao*.75); c = (c-s.emit)*(1.-F)+(e*oa+sn)*F+s.emit; }
  o = vec4(applyAP(c,vR), encD(vR)*(1.-2.*vH)); // the player's own machine writes its distance negative: it moves with the camera and is not blurred
}`;
const FG = FC + /* glsl */ `
void main(){
  gCv = uCw.w*step(.5,vH); float dist = length(vP); vec3 v = -vP/dist, N = facing(normalize(vN),v); vec3 al = vA.rgb*vK.rgb; float a = vB.y; if (vB.z > -.5) { vec4 t = texture(uVa, vec3(vT,vB.z)); if (t.a < .25) discard; al *= t.rgb; }
  float sh = sunShadow(vP,N); vec3 sn, e = mirrorOf(N,v,max(vB.x*.5,.015),sh,sn); float F = .045+.955*p5(1.-abs(dot(N,v))); if (uCab > .5) { F *= .34; }
  vec3 dif = al*(mix(ambientCube(vec3(0.,1.,0.)), cvAmb(vec3(0.,1.,0.),vP), gCv)*.45+uSunE*transmittance(uCamAlt*.001,uSunDir.y)*max(dot(N,uSunDir),0.)*sh*(1.-gCv)*.12); float dirt = vD.y*.35*saturate(vnoise(vO.zy*9.)*1.3-.3); a = max(a,dirt); dif = mix(dif, vec3(.16,.13,.1)*ambientCube(vec3(0.,1.,0.)), dirt);
  float L = fract(vB.w+.001)*4., id = floor(vB.w+.001); vec3 em = id > .5 ? lampCol(id)*(L < .5 ? 0. : L < 1.5 ? .6 : L < 2.5 ? 5. : 14.) : vec3(0.); float A = saturate(a+F*(1.-a)); vec4 ap = aerial(vR); vec3 c = dif*a*(1.-F)+(e+sn)*F+em*a; o = vec4(c*ap.a+ap.rgb*A, A);
}`;
const DV = PREC + VI + 'void main(){ gl_Position = projectionMatrix*viewMatrix*vec4(place(dent(obj())),1.); }';
const DF = 'precision mediump float; layout(location=0) out vec4 o; void main(){ o = vec4(1.); }';
const PRE = { polygonOffset: false };

export interface PartGeo { n: string; o: [number, number, number]; g: number; lods: { pos: THREE.BufferAttribute; ab: THREE.InterleavedBuffer; uv: THREE.BufferAttribute; idx: THREE.BufferAttribute; tris: number }[] }
export interface LampAt { id: number; p: [number, number, number]; r: number }
export class VehModel {
  /** when somebody last needed it */ used = 0; parts: PartGeo[] = []; mat!: THREE.ShaderMaterial; glass!: THREE.ShaderMaterial; r = 3; lamps: LampAt[] = []; names = new Set<string>(); ready = false; private va: TexArray | null = null; private vn: TexArray | null = null; scr = { value: null as THREE.Texture | null }; scrOn = { value: 0 }; cab = { value: 0 };
  constructor(public name: string, public p: Pack) {
    this.r = Math.hypot(...p.hi.map((x, i) => (x - p.lo[i]) / 2));
    for (const q of p.parts) { this.names.add(q.n); const seen = new Map<Lod, PartGeo['lods'][0]>(); this.parts.push({ n: q.n, o: q.o, g: q.g, lods: q.lods.map((l) => { let G = seen.get(l); if (!G) seen.set(l, (G = { pos: new THREE.BufferAttribute(l.pos, 4), ab: new THREE.InterleavedBuffer(l.attr, 8), uv: new THREE.BufferAttribute(l.uv || new Int16Array(l.n * 2), 2), idx: new THREE.BufferAttribute(l.idx, 1), tris: l.idx.length / 3 })); return G; }) }); }
    const ma = new Float32Array(48 * 4), mb = new Float32Array(48 * 4); p.mats.slice(0, 48).forEach((m, i) => { ma.set([m.c[0], m.c[1], m.c[2], m.k], i * 4); mb.set([m.r, m.k === 6 ? m.a : m.m, m.l, m.e + m.f * 16 + m.n * 128], i * 4); });
    const sb = this.scan(); const u: any = { ...U, uMir: { value: new THREE.Vector4(0, 0, 0, 0) }, uQ: { value: p.q }, uUm: { value: p.um }, uMa: { value: ma }, uMb: { value: mb }, uVa: { value: null }, uVn: { value: null }, uScr: this.scr, uScrOn: this.scrOn, uScrB: { value: new THREE.Vector4(...sb) }, uCab: this.cab, uIn: { value: (p as any).v > 2 ? 1 : 0 }, uDent: { value: [0, 1, 2, 3].map(() => new THREE.Vector4()) } };
    this.mat = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: VV, fragmentShader: FO, uniforms: u, side: THREE.DoubleSide, ...PRE });
    this.glass = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: VV, fragmentShader: FG, uniforms: u, side: THREE.DoubleSide, transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor });
  }
  /** finds the lamps (left and right centre of every lamp material) and the picture area of the screens */
  private scan(): [number, number, number, number] {
    const p = this.p, B = new Map<string, number[]>(); let u0 = 1e9, v0 = 1e9, u1 = -1e9, v1 = -1e9; for (const q of p.parts) { const l: Lod = q.lods[0]; for (let i = 0; i < l.n; i++) { const m = p.mats[l.attr[i * 8 + 2]]; if (!m) continue; if (m.k === 5 && l.uv) { const u = l.uv[i * 2] * p.um, v = l.uv[i * 2 + 1] * p.um; u0 = Math.min(u0, u); u1 = Math.max(u1, u); v0 = Math.min(v0, v); v1 = Math.max(v1, v); } if (!m.e || m.e === LAMP.cabin) continue; const x = l.pos[i * 4] * p.q + q.o[0], y = l.pos[i * 4 + 1] * p.q + q.o[1], z = l.pos[i * 4 + 2] * p.q + q.o[2]; if ((m.e === LAMP.head || m.e === LAMP.drl) && z > 0 || (m.e === LAMP.tail || m.e === LAMP.brake || m.e === LAMP.rev) && z < 0) continue; const k = m.e + (x < -.12 ? 'l' : x > .12 ? 'r' : 'c') + (z < 0 ? 'f' : 'b'); let b = B.get(k); if (!b) B.set(k, (b = [0, 0, 0, 0, m.e])); b[0] += x; b[1] += y; b[2] += z; b[3]++; } }
    for (const b of B.values()) this.lamps.push({ id: b[4], p: [b[0] / b[3], b[1] / b[3], b[2] / b[3]], r: .1 }); return u1 > u0 ? [u0, v0, 1 / Math.max(1e-4, u1 - u0), 1 / Math.max(1e-4, v1 - v0)] : [0, 0, 1, 1];
  }
  /** gives the pictures and buffers back to the graphics card */
  dispose() { this.mat.dispose(); this.glass.dispose(); this.va?.dispose(); this.vn?.dispose(); this.va = this.vn = null; this.ready = false; }
  async load(r: THREE.WebGLRenderer, size: number) {
    this.used = performance.now();
    const p = this.p, n = p.img.length / 2; const gl = r.getContext() as WebGL2RenderingContext; if (n) {
      const S = Math.min(p.tex, size), lv = Math.floor(Math.log2(S)) + 1; const va = (this.va = new TexArray(r, S, S, n, gl.SRGB8_ALPHA8, gl.RGBA, gl.UNSIGNED_BYTE, lv, true, tier.name === 'low' ? 2 : 6)), vn = (this.vn = new TexArray(r, S, S, n, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, lv, true, 2));
      const get = async (b: Uint8Array): Promise<TexImageSource> => { const bl = new Blob([b as any], { type: 'image/webp' }); try { return await createImageBitmap(bl, { resizeWidth: S, resizeHeight: S, resizeQuality: 'medium', premultiplyAlpha: 'none', colorSpaceConversion: 'none' }); } catch { const im = new Image(); im.src = URL.createObjectURL(bl); await im.decode(); const c = document.createElement('canvas'); c.width = c.height = S; c.getContext('2d')!.drawImage(im, 0, 0, S, S); return c; } };
      for (let i = 0; i < n; i++) { const [a, b] = await Promise.all([get(p.img[i * 2]), get(p.img[i * 2 + 1])]); va.putImage(0, 0, i, a, S, S); vn.putImage(0, 0, i, b, S, S); (a as any).close?.(); (b as any).close?.(); if (i % 3 === 2) await new Promise((q) => setTimeout(q, 0)); } va.allMips(); vn.allMips(); r.state.reset(); this.mat.uniforms.uVa.value = va.tex; this.mat.uniforms.uVn.value = vn.tex; p.img = [];
    } else { const d = (srgb: boolean) => { const t = new TexArray(r, 1, 1, 1, srgb ? gl.SRGB8_ALPHA8 : gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, 1); t.put(0, 0, 0, 1, 1, new Uint8Array([255, 255, 255, 255])); return t; }; this.va = d(true); this.vn = d(false); r.state.reset(); this.mat.uniforms.uVa.value = this.va.tex; this.mat.uniforms.uVn.value = this.vn.tex; }
    const w = document.createElement('canvas'); w.width = w.height = 2; if (!this.scr.value) this.scr.value = new THREE.CanvasTexture(w); this.ready = true;
  }
}

const M4 = new THREE.Matrix4(), W4 = new THREE.Matrix4(), V3 = new THREE.Vector3(), ONE = new THREE.Vector3(1, 1, 1);
/** one vehicle in the world */
export class VehInst {
  x = 0; y = 0; z = 0; q = new THREE.Quaternion(); local = new Map<string, THREE.Matrix4>(); hide = new Set<string>(); wheels: THREE.Matrix4[] = []; hubs: THREE.Matrix4[] = []; private flip = false; col = [-1, -1, -1, -1, -1, -1]; finish = 1; dirt = 0; lamp = new Uint8Array(16); visible = true; inside = false; noShadow = false; lod = -1; near = 0; hero = false; /** seen from the seat: sharp shadows fall around this point (x, y, z in the body, radius) */ cabin: number[] | null = null; /** light thrown about inside the cabin, for whoever sits in it */ fill = 0; /** 0 on its wheels, 1 clear of the ground */ gnd = 0;
  constructor(public m: VehModel) { const w: number[][] = m.p.x?.wheels || []; this.flip = m.names.has('wheel') || m.names.has('wf'); w.forEach((c, i) => { this.wheels.push(new THREE.Matrix4()); this.hubs.push(new THREE.Matrix4()); this.setWheel(i, c[0], c[1], c[2], 0, 0, 0); }); const st = m.p.parts.find((q) => q.n === 'steer'); if (st?.ax) this.sax.set(st.ax[0], st.ax[1], st.ax[2]); }
  private sax = new THREE.Vector3(0, .4, .92).normalize();
  /** wheel i with its hub at (x, y, z), turned by steer (right +), leaning by camber (top outwards +) and rolled by spin; discs and tyres roll, calipers do not */
  setWheel(i: number, x: number, y: number, z: number, steer: number, camber: number, spin: number) { const s = i % 2 ? 1 : -1, H = this.hubs[i]; H.makeRotationY(-steer).multiply(M4.makeRotationZ(-camber * s)).setPosition(x, y, z); const W = this.wheels[i]; W.copy(H).multiply(M4.makeRotationX(-spin)); if (this.flip && i % 2) W.multiply(M4.makeRotationY(Math.PI)); }
  /** steering wheel turned by a (right +) */
  setSteer(a: number) { if (!this.m.names.has('steer')) return; const o = this.origin('steer'); this.part('steer').makeRotationAxis(this.sax, -a).setPosition(o[0], o[1], o[2]); }
  part(n: string): THREE.Matrix4 { let a = this.local.get(n); if (!a) { const p = this.m.parts.find((q) => q.n === n); this.local.set(n, (a = new THREE.Matrix4().makeTranslation(...(p?.o ?? [0, 0, 0])))); } return a; }
  origin(n: string): [number, number, number] { return this.m.parts.find((q) => q.n === n)?.o ?? [0, 0, 0]; }
  /** body to world */
  toWorld(p: number[], o = new THREE.Vector3()) { o.set(p[0], p[1], p[2]).applyQuaternion(this.q); o.x += this.x; o.y += this.y; o.z += this.z; return o; }
}
export const pack3 = (hex: number) => hex; // 0xRRGGBB is exact in a float
interface Batch { m: THREE.Mesh; mm?: THREE.Mesh; b: THREE.InstancedInterleavedBuffer; a: Float32Array; n: number; used: number }
const WN = ['wfl', 'wfr', 'wrl', 'wrr'], CN = ['cfl', 'cfr', 'crl', 'crr'];
export class Vehicles {
  models = new Map<string, Promise<VehModel>>(); insts = new Set<VehInst>(); private batches = new Map<string, Batch>(); private dep: THREE.ShaderMaterial; private deps = new Map<VehModel, THREE.ShaderMaterial>(); tris = 0; /** the same cars seen in a polished floor: its plane and centre relative to the camera, radius in w */ mirror = new THREE.Scene(); mir = { value: new THREE.Vector4(0, 0, 0, 0) }; mirrorOn = false; private mmat = new Map<VehModel, THREE.ShaderMaterial>(); private fr = new THREE.Frustum(); private sp = new THREE.Sphere(); glow: Glow; /** more small lights, asked for every frame */ onGlow: (() => void)[] = [];
  constructor(private e: Engine) { this.dep = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: DV, fragmentShader: DF, side: THREE.DoubleSide }); this.glow = new Glow(e); e.onLamps.push(() => this.lamps()); e.stageLamps.push(() => this.lamps()); }
  model(name: string, size = 0): Promise<VehModel> {
    let p = this.models.get(name); if (!p) { p = fetchModel(new URL(BASE + `v_${name}.json`, location.href).href).then(async (k) => { const m = new VehModel(name, k); const many = k.img.length > 24; await m.load(this.e.r, size || (tier.name === 'low' ? (many ? 256 : 512) : tier.name === 'mid' ? (many ? 512 : 1024) : 1024)); this.live.add(m); return m; }); this.models.set(name, p); p.catch(() => this.models.delete(name)); } return p;
  }
  private live = new Set<VehModel>();
  async spawn(name: string): Promise<VehInst> { const v = new VehInst(await this.model(name)); this.insts.add(v); v.m.used = performance.now(); setTimeout(() => this.prune(), 2500); return v; }
  /** a phone has little memory: models nobody drives any more are let go, the oldest first */
  private prune() {
    const keep = tier.name === 'low' ? 2 : tier.name === 'mid' ? 3 : 6, now = performance.now(), used = new Set<VehModel>(); for (const v of this.insts) { used.add(v.m); v.m.used = now; } const idle = [...this.live].filter((m) => !used.has(m) && now - m.used > 1500).sort((a, b) => a.used - b.used);
    while (this.live.size > keep && idle.length) { const m = idle.shift()!; for (const [k, b] of this.batches) if (k.startsWith(m.name + '/')) { b.m.removeFromParent(); b.mm?.removeFromParent(); b.m.geometry.dispose(); this.batches.delete(k); } this.mmat.get(m)?.dispose(); this.mmat.delete(m); this.deps.get(m)?.dispose(); this.deps.delete(m); m.dispose(); this.live.delete(m); this.models.delete(m.name); }
  }
  private batch(m: VehModel, pi: number, li: number, inside: number): Batch {
    const k = `${m.name}/${pi}/${li}/${inside}`; let b = this.batches.get(k); if (b) return b; const P = m.parts[pi], L = P.lods[li], a = new Float32Array(NI * 4), ib = new THREE.InstancedInterleavedBuffer(a, NI); ib.setUsage(THREE.DynamicDrawUsage); const g = new THREE.InstancedBufferGeometry();
    g.setIndex(L.idx); g.setAttribute('aP', L.pos); g.setAttribute('aA', new THREE.InterleavedBufferAttribute(L.ab, 4, 0)); g.setAttribute('aB', new THREE.InterleavedBufferAttribute(L.ab, 4, 4)); g.setAttribute('aT', L.uv); ['iM0', 'iM1', 'iM2', 'iC', 'iD', 'iL'].forEach((n, i) => g.setAttribute(n, new THREE.InterleavedBufferAttribute(ib, 4, i * 4))); g.instanceCount = 0;
    const mk = (mat: THREE.Material) => { const o = new THREE.Mesh(g, mat); o.frustumCulled = false; o.matrixAutoUpdate = false; o.matrixWorldAutoUpdate = false; o.layers.enable(1); return o; }; let M: THREE.Mesh; if (inside === 2) { let d = this.deps.get(m); if (!d) { d = this.dep.clone(); d.uniforms = { uQ: { value: m.p.q }, uDent: m.mat.uniforms.uDent }; this.deps.set(m, d); } M = mk(d); this.e.shadows.scene.add(M); } else { M = mk(P.g ? m.glass : m.mat); M.renderOrder = P.g ? 5 : 0; (inside ? this.e.cockpit : P.g ? this.e.fx : this.e.scene).add(M); }
    b = { m: M, b: ib, a, n: 0, used: 0 }; if (!inside && !P.g) { let q = this.mmat.get(m); if (!q) { q = m.mat.clone(); q.uniforms = { ...m.mat.uniforms, uMir: this.mir }; this.mmat.set(m, q); } b.mm = mk(q); b.mm.visible = false; this.mirror.add(b.mm); } this.batches.set(k, b); return b;
  }
  private put(b: Batch, W: THREE.Matrix4, v: VehInst) {
    const need = (b.n + 1) * NI; if (need > b.a.length) { const a = new Float32Array(b.a.length * 2); a.set(b.a); b.a = a; const ib = new THREE.InstancedInterleavedBuffer(a, NI); ib.setUsage(THREE.DynamicDrawUsage); const g = b.m.geometry as THREE.InstancedBufferGeometry; ['iM0', 'iM1', 'iM2', 'iC', 'iD', 'iL'].forEach((n, i) => g.setAttribute(n, new THREE.InterleavedBufferAttribute(ib, 4, i * 4))); b.b = ib; }
    const e = W.elements, a = b.a; let o = b.n++ * NI; for (let r = 0; r < 3; r++) for (let c = 0; c < 4; c++) a[o++] = e[c * 4 + r]; for (let i = 0; i < 6; i++) a[o++] = v.col[i]; a[o++] = v.dirt + (v.hero ? 2 : 0); a[o++] = v.finish; const L = v.lamp; for (let i = 0; i < 4; i++) a[o++] = L[i * 4] + L[i * 4 + 1] * 4 + L[i * 4 + 2] * 16 + L[i * 4 + 3] * 64;
  }
  /** the lamps that will show in the paint of the machine in front of the camera */
  private bright() {
    const n = U.uNight.value; if (n < .02) { U.uLn.value = 0; return; } let h: VehInst | null = null; for (const v of this.insts) if (v.visible && v.hero) h = v; const hx = h ? h.x : cam.x, hz = h ? h.z : cam.z, B: [number, Lamp][] = [];
    for (const q of this.e.props.near) { if (q.r < 13) continue; const d = Math.hypot(q.x - hx, q.z - hz); if (d > 62 || (B.length === 8 && d >= B[7][0])) continue; let i = B.length; while (i > 0 && B[i - 1][0] > d) i--; B.splice(i, 0, [d, q]); if (B.length > 8) B.pop(); }
    B.forEach(([d, q], i) => { const k = n * Math.min(1, Math.max(0, (62 - d) / 16)); U.uLp.value[i].set(q.x - cam.x, q.y - cam.y, q.z - cam.z, .22); U.uLq.value[i].set(q.c[0] * k, q.c[1] * k, q.c[2] * k); }); U.uLn.value = B.length;
  }
  update() {
    this.bright(); const C = this.e.camera, K = Math.tan(C.fov * Math.PI / 360), sm = this.e.shadows.scene, f = tier.name === 'low' ? 1.9 : tier.name === 'mid' ? 1.35 : tier.name === 'high' ? 1 : .7; void sm; this.fr.setFromProjectionMatrix(M4.multiplyMatrices(C.projectionMatrix, C.matrixWorldInverse)); for (const b of this.batches.values()) b.n = 0; this.tris = 0; const HR = this.e.shadows.hero; HR.on = false;
    for (const v of this.insts) v.m.cab.value = 0; for (const v of this.insts) if (v.inside && v.visible) v.m.cab.value = v.fill ? 1 + v.fill : v.cabin ? 2 : 1;
    for (const v of this.insts) { const m = v.m; if (!v.visible || !m.ready) continue; const X = v.x - cam.x, Y = v.y - cam.y, Z = v.z - cam.z, d = Math.hypot(X, Y, Z); v.near = d; const far = m.r * 420; if (d > far) continue; if (v.hero && v.inside && v.cabin && !v.noShadow) { const c = v.cabin; v.toWorld(c, this.L); HR.on = true; HR.x = this.L.x; HR.y = this.L.y; HR.z = this.L.z; HR.R = c[3]; } else if (v.hero && !v.noShadow && !HR.on && d < 45 + m.r * 4) { HR.on = true; HR.x = v.x; HR.y = v.y + m.r * .25; HR.z = v.z; HR.R = Math.ceil((m.r * 1.22 + .5) * 2) / 2; } this.sp.center.set(X, Y + m.r * .3, Z); this.sp.radius = m.r * 1.1; if (d > 60 + m.r * 2 && !this.fr.intersectsSphere(this.sp)) continue; if (d > 1500) this.sp.center.y -= 0;
      const size = m.r / (Math.max(d - m.r * .6, .1) * K); let li = size > (v.hero ? .1 : .3) * f ? 0 : size > .1 * f ? 1 : size > .032 * f ? 2 : 3; if (v.lod >= 0) li = v.lod; const sh = !v.noShadow && d < 160 + m.r * 6; W4.compose(V3.set(X, Y, Z), v.q, ONE);
      for (let i = 0; i < m.parts.length; i++) { const P = m.parts[i]; if (v.hide.has(P.n)) continue; const l = Math.min(li, P.lods.length - 1); if (!P.lods[l].tris) continue; const b = this.batch(m, i, l, v.inside ? 1 : 0), S = sh && !P.g ? this.batch(m, i, Math.min(li + 1, P.lods.length - 1), 2) : null; const w0 = P.n === 'wr' ? 2 : 0, w1 = P.n === 'wheel' ? 4 : P.n === 'wf' ? 2 : P.n === 'wr' ? 4 : 0; if (w1) { for (let w = w0; w < w1 && w < v.wheels.length; w++) { this.put(b, M4.multiplyMatrices(W4, v.wheels[w]), v); if (S) this.put(S, M4, v); this.tris += P.lods[l].tris; } continue; } const wi = WN.indexOf(P.n), ci = CN.indexOf(P.n); if (ci >= 0 && v.hubs[ci]) { const c = m.p.x.wheels[ci]; M4.multiplyMatrices(W4, v.hubs[ci]); const e = M4.elements, a = P.o[0] - c[0], q = P.o[1] - c[1], z = P.o[2] - c[2]; e[12] += e[0] * a + e[4] * q + e[8] * z; e[13] += e[1] * a + e[5] * q + e[9] * z; e[14] += e[2] * a + e[6] * q + e[10] * z; this.put(b, M4, v); this.tris += P.lods[l].tris; continue; } const L = wi >= 0 ? v.wheels[wi] : v.local.get(P.n); if (L) M4.multiplyMatrices(W4, L); else { M4.copy(W4); const e = M4.elements, [a, c, z] = P.o; e[12] += e[0] * a + e[4] * c + e[8] * z; e[13] += e[1] * a + e[5] * c + e[9] * z; e[14] += e[2] * a + e[6] * c + e[10] * z; } this.put(b, M4, v); if (S) this.put(S, M4, v); this.tris += P.lods[l].tris; } }
    for (const b of this.batches.values()) { const g = b.m.geometry as THREE.InstancedBufferGeometry; g.instanceCount = b.n; b.m.visible = b.n > 0; if (b.mm) b.mm.visible = b.m.visible && this.mirrorOn; if (b.n) { b.b.clearUpdateRanges(); b.b.addUpdateRange(0, b.n * NI); b.b.needsUpdate = true; } } this.glows();
  }
  private L = new THREE.Vector3();
  /** light on the road: headlight cones and red pools behind braking cars */
  private lamps() { const l = this.e.lamps, L = this.L; for (const v of this.insts) { if (!v.visible || v.near > 380) continue; const fx = v.q; V3.set(0, 0, -1).applyQuaternion(fx); const a = Math.atan2(V3.x, -V3.z); for (const q of v.m.lamps) { const s = v.lamp[q.id]; if (!s) continue; if (q.id === LAMP.head) { v.toWorld(q.p, L); l.add(L.x, L.z, s > 2 ? -95 : -62, 1.5 * s, 1.42 * s, 1.25 * s, a); } else if (q.id === LAMP.tail || q.id === LAMP.brake) { v.toWorld(q.p, L); l.add(L.x - V3.x * .5, L.z - V3.z * .5, 3.4, .13 * s, 0, 0, 0, 1); } else if (q.id === LAMP.rev) { v.toWorld(q.p, L); l.add(L.x, L.z, -11, .55 * s, .52 * s, .46 * s, a + Math.PI); } else if ((q.id === LAMP.left || q.id === LAMP.right) && s > 1) { const o = q.p[2] < 0 ? .7 : -.7; v.toWorld(q.p, L); l.add(L.x + V3.x * o, L.z + V3.z * o, 3.6, .5, .2, .015); } } } }
  private glows() { const G = this.glow, L = this.L, nt = U.uNight.value, near = this.e.stage ? .5 : 1; G.n = 0; for (const v of this.insts) { if (!v.visible || v.near > 6000) continue; V3.set(0, 0, -1).applyQuaternion(v.q); for (const q of v.m.lamps) { const s = v.lamp[q.id]; if (s < 2 && !(s && nt > .3)) continue; v.toWorld(q.p, L); const X = L.x - cam.x, Y = L.y - cam.y, Z = L.z - cam.z, d = Math.hypot(X, Y, Z) || 1; const c = -(X * V3.x + Y * V3.y + Z * V3.z) / d, front = q.p[2] < 0 ? c : -c; const k = q.id >= 7 && q.id !== 10 ? 1 : Math.pow(Math.max(0, front), q.id === 1 ? 3 : 1.5); if (k < .02 || (v.inside && d < 6)) continue; const p = q.id === 1 ? [1, .92, .8, 1.1] : q.id <= 3 ? [1, .04, .02, .34] : q.id <= 5 ? [1, .42, .04, .34] : q.id === 6 ? [1, .95, .9, .3] : q.id === 12 || q.id === 11 ? [1, .04, .03, 1.2] : q.id === 13 ? [.04, 1, .3, 1.2] : [1, 1, 1, 1.35];
    // from close by the lamp itself is the picture and the halo only softens its edge; far away the halo is all there is. By day small lamps have none
    const lv = (s < 2 ? .6 : s < 3 ? .8 : 1) * (.42 + .58 * Math.min(1, d / 34)), dim = q.id === 1 || q.id >= 7 ? 1 : .12 + .88 * nt; G.add(X, Y, Z, p[0] * dim, p[1] * dim, p[2] * dim, p[3] * k * lv * near); } } for (const f of this.onGlow) f(); G.flush(); }
  free(v: VehInst) { this.insts.delete(v); }
}
/** soft halos of small bright lights, additive, never smaller than a pixel */
export class Glow {
  n = 0; private a = new Float32Array(2048 * 8); private b: THREE.InterleavedBuffer; private m: THREE.Points; private mat: THREE.ShaderMaterial;
  constructor(private e: Engine) { this.b = new THREE.InterleavedBuffer(this.a, 8); this.b.setUsage(THREE.DynamicDrawUsage); const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.InterleavedBufferAttribute(this.b, 3, 0)); g.setAttribute('aC', new THREE.InterleavedBufferAttribute(this.b, 4, 4));
    this.mat = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, uniforms: { ...U, uPx: { value: 800 } }, transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor, vertexShader: PREC + CURVE + 'in vec4 aC; uniform float uCamAlt, uPx, uNight; out vec3 c; void main(){ vec3 r = curve(position*.985,uCamAlt); float d = length(r), f = projectionMatrix[1][1]*uPx*.5/d, s = aC.w*(.5+.5*uNight)*f, px = max(s,1.6); c = aC.rgb*min(1.,pow(s/px,1.2))*mix(.5,2.6,uNight)*smoothstep(6000.,3500.,d); gl_PointSize = clamp(px*2.2,2.,160.); gl_Position = projectionMatrix*viewMatrix*vec4(r,1.); }', fragmentShader: PREC + 'in vec3 c; layout(location=0) out vec4 o; void main(){ vec2 q = gl_PointCoord*2.-1.; float r = dot(q,q); if (r > 1.) discard; o = vec4(c*(exp(-r*7.)*1.6+.12*(1.-r)*(1.-r)),0.); }' });
    this.m = new THREE.Points(g, this.mat); this.m.frustumCulled = false; this.m.matrixAutoUpdate = this.m.matrixWorldAutoUpdate = false; this.m.renderOrder = 8; this.m.layers.enable(1); e.fx.add(this.m); }
  add(x: number, y: number, z: number, r: number, g: number, b: number, s: number) { if (this.n < 2048) this.a.set([x, y, z, 0, r, g, b, s], this.n++ * 8); }
  flush() { this.m.visible = this.n > 0; if (!this.n) return; this.mat.uniforms.uPx.value = this.e.h; this.m.geometry.setDrawRange(0, this.n); this.b.clearUpdateRanges(); this.b.addUpdateRange(0, this.n * 8); this.b.needsUpdate = true; }
}
