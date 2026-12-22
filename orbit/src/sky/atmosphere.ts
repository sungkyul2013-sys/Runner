import * as THREE from 'three';
import { PREC, ATMO_CONST } from '../core/glsl';
import { fsPass, FullScreen } from '../core/fs';
import { U } from '../core/shared';

/** Physically based sky (after Hillaire 2020): works from the runway to orbit. Units inside are km. */
const MEDIUM = ATMO_CONST + /* glsl */ `
uniform float uHaze;
void medium(float h, out vec3 sR, out float sM, out vec3 ext){
  float dR = exp(-h/8.), dM = exp(-h/1.2)*uHaze, dO = max(0., 1.-abs(h-25.)/15.);
  sR = vec3(5.802,13.558,33.1)*1e-3*dR; sM = 3.996e-3*dM;
  ext = sR + vec3(sM + .44e-3*dM) + vec3(.650,1.881,.085)*1e-3*dO;
}
float raySphere(vec3 o, vec3 d, float r){ // nearest positive hit or -1
  float b = dot(o,d), c = dot(o,o)-r*r, q = b*b-c; if (q<0.) return -1.; q = sqrt(q); float t0=-b-q, t1=-b+q; return t0>0.?t0:(t1>0.?t1:-1.);
}
vec2 transUv(float r, float mu){
  float H = sqrt(Rt*Rt-Rg*Rg), rho = sqrt(max(0.,r*r-Rg*Rg));
  float d = max(0., -r*mu + sqrt(max(0., r*r*(mu*mu-1.)+Rt*Rt))); float dmin = Rt-r, dmax = rho+H;
  return vec2((d-dmin)/(dmax-dmin), rho/H);
}
float phR(float c){ return 3./(16.*PI)*(1.+c*c); }
float phM(float c){ const float g=.78, g2=g*g; return 3./(8.*PI)*((1.-g2)*(1.+c*c))/((2.+g2)*pow(1.+g2-2.*g*c,1.5)); }
`;
const SCATTER = /* glsl */ `
uniform sampler2D uTrans, uMulti; uniform vec3 uGround;
vec3 tr(vec3 p, vec3 s){ float r = length(p); return textureLod(uTrans, transUv(clamp(r,Rg+.0005,Rt-.001), dot(p,s)/r), 0.).rgb; }
vec3 ms(vec3 p, vec3 s){ float r = length(p); vec2 uv = vec2(dot(p,s)/r*.5+.5, (r-Rg)/(Rt-Rg)); return textureLod(uMulti, (uv*31.+.5)/32., 0.).rgb; }
/** in-scattered light along a ray for unit illuminance; T returns transmittance */
vec3 march(vec3 o, vec3 d, vec3 s, float tMax, int n, float jit, out vec3 T){
  T = vec3(1.); vec3 L = vec3(0.); float c = dot(d,s), pR = phR(c), pM = phM(c), t0 = 0.;
  for (int i=0;i<n;i++){
    float u1 = float(i+1)/float(n), t1 = tMax*u1*u1; float dt = t1-t0, t = t0+dt*jit; vec3 p = o+d*t; t0 = t1;
    float h = length(p)-Rg; vec3 sR, ext; float sM; medium(max(h,0.), sR, sM, ext);
    float hit = raySphere(p + normalize(p)*.02, s, Rg); vec3 sun = hit<0. ? tr(p,s) : vec3(0.);
    vec3 S = sun*(sR*pR + sM*pM) + ms(p,s)*(sR+sM);
    vec3 e = exp(-ext*dt); L += T*(S-S*e)/max(ext,vec3(1e-7)); T *= e;
  }
  return L;
}
`;
const FS = {
  trans: PREC + MEDIUM + /* glsl */ `
in vec2 vUv; out vec4 o;
void main(){
  float H = sqrt(Rt*Rt-Rg*Rg), rho = H*vUv.y, r = sqrt(rho*rho+Rg*Rg), dmin = Rt-r, dmax = rho+H, d = dmin+vUv.x*(dmax-dmin);
  float mu = d==0. ? 1. : clamp((H*H-rho*rho-d*d)/(2.*r*d),-1.,1.);
  vec3 p = vec3(0.,r,0.), v = vec3(sqrt(1.-mu*mu),mu,0.); float tm = raySphere(p,v,Rt); vec3 od = vec3(0.);
  for (int i=0;i<40;i++){ float t = tm*(float(i)+.5)/40.; vec3 sR, e; float sM; medium(max(length(p+v*t)-Rg,0.),sR,sM,e); od += e*tm/40.; }
  o = vec4(exp(-od),1.);
}`,
  multi: PREC + MEDIUM + /* glsl */ `
uniform sampler2D uTrans; in vec2 vUv; out vec4 o;
vec3 tr(vec3 p, vec3 s){ float r = length(p); return textureLod(uTrans, transUv(clamp(r,Rg+.0005,Rt-.001), dot(p,s)/r), 0.).rgb; }
void main(){
  vec2 q = clamp((vUv*32.-.5)/31.,0.,1.); float cs = q.x*2.-1.; vec3 s = vec3(sqrt(max(0.,1.-cs*cs)),cs,0.), p0 = vec3(0.,Rg+clamp(q.y,.0005,.9995)*(Rt-Rg),0.);
  vec3 L2 = vec3(0.), f = vec3(0.);
  for (int i=0;i<64;i++){
    float a = (float(i)+.5)/64., th = acos(1.-2.*a), ph = PI*(1.+sqrt(5.))*float(i); vec3 d = vec3(cos(ph)*sin(th),cos(th),sin(ph)*sin(th));
    float tg = raySphere(p0,d,Rg), tm = tg>0.?tg:raySphere(p0,d,Rt); vec3 T = vec3(1.);
    for (int k=0;k<20;k++){
      float dt = tm/20., t = dt*(float(k)+.3); vec3 p = p0+d*t; vec3 sR, e; float sM; medium(max(length(p)-Rg,0.),sR,sM,e); vec3 x = exp(-e*dt);
      vec3 ss = sR+sM; float hit = raySphere(p+normalize(p)*.02,s,Rg); vec3 S = (hit<0.?tr(p,s):vec3(0.))*ss/(4.*PI);
      L2 += T*(S-S*x)/max(e,vec3(1e-7)); f += T*(ss-ss*x)/max(e,vec3(1e-7)); T *= x;
    }
    if (tg>0.) { vec3 p = p0+d*tg, n = normalize(p); L2 += T*tr(p,s)*saturate(dot(n,s))*.12/PI; }
  }
  o = vec4((L2/64.)/(1.-min(f/64.,vec3(.98))),1.);
}`,
  view: PREC + MEDIUM + SCATTER + /* glsl */ `
uniform vec3 uSunDir, uSunE; uniform float uCamAlt; in vec2 vUv; out vec4 o;
void main(){
  vec2 q = clamp((gl_FragCoord.xy-.5)/vec2(191.,107.),0.,1.); float vh = Rg+clamp(uCamAlt*.001,.0005,60.);
  float beta = acos(sqrt(vh*vh-Rg*Rg)/vh), zh = PI-beta, ang;
  if (q.y<.5) { float c = 1.-2.*q.y; c = 1.-c*c; ang = zh*c; } else { float c = q.y*2.-1.; ang = zh+beta*c*c; }
  float ca = -(q.x*q.x*2.-1.), sa = sqrt(max(0.,1.-ca*ca)); vec3 d = vec3(sin(ang)*ca, cos(ang), sin(ang)*sa);
  vec3 s = vec3(sqrt(max(0.,1.-uSunDir.y*uSunDir.y)), uSunDir.y, 0.), p = vec3(0.,vh,0.);
  float tg = raySphere(p,d,Rg), tm = tg>0.?tg:raySphere(p,d,Rt); vec3 T; vec3 L = march(p,d,s,tm,30,.3,T); o = vec4(L*uSunE,1.);
}`,
  ap: PREC + MEDIUM + SCATTER + /* glsl */ `
uniform vec3 uSunDir, uSunE; uniform float uCamAlt; uniform vec4 uAPp; uniform mat3 uViewR; uniform vec2 uProjT; in vec2 vUv; out vec4 o;
void main(){
  vec2 px = floor(gl_FragCoord.xy); vec2 cell = floor(px/32.), q = (px-cell*32.)/31.; float k = cell.x+cell.y*8.+.5;
  vec3 v = vec3((q*2.-1.)*uProjT,-1.); vec3 d = normalize(v*uViewR); float w = (k+.5)/32.; float t = (uAPp.y+uAPp.x*w*w)*.001;
  float vh = Rg+max(uCamAlt*.001,.0005); vec3 p = vec3(0.,vh,0.); float off = uAPp.y*.001;
  float tg = raySphere(p,d,Rg); if (tg>0. && tg<t) { t = tg; }
  vec3 T; vec3 L = march(p+d*off,d,uSunDir,max(t-off,.0001),int(min(8.+k*.6,26.)),.4,T); o = vec4(L*uSunE*uAPp.z, dot(T,vec3(1./3.)));
}`,
  ambient: PREC + ATMO_CONST + /* glsl */ `
uniform sampler2D uSkyView, uTrans, uMulti; uniform vec3 uSunDir, uSunE, uGround, uMoonAmb; uniform float uCamAlt; uniform vec4 uCloudAmb; in vec2 vUv; out vec4 o;
vec2 skyUv(vec3 d, float altKm, vec3 sun){
  float vh = Rg+max(altKm,.0005), beta = acos(clamp(sqrt(vh*vh-Rg*Rg)/vh,-1.,1.)), zh = PI-beta, ang = acos(clamp(d.y,-1.,1.)), v;
  if (ang < zh) { float c = 1.-ang/zh; v = (1.-sqrt(max(0.,c)))*.5; } else { float c = (ang-zh)/beta; v = sqrt(max(0.,c))*.5+.5; }
  vec2 a = normalize(d.xz+vec2(1e-6,0.)), b = normalize(sun.xz+vec2(1e-6,0.)); float u = sqrt(saturate(-dot(a,b)*.5+.5));
  return vec2((u*191.+.5)/192., (clamp(v,0.,1.)*107.+.5)/108.);
}
vec2 transUv(float r, float mu){ float H=sqrt(Rt*Rt-Rg*Rg), rho=sqrt(max(0.,r*r-Rg*Rg)); float d=max(0.,-r*mu+sqrt(max(0.,r*r*(mu*mu-1.)+Rt*Rt))); return vec2((d-(Rt-r))/(rho+H-(Rt-r)),rho/H); }
void main(){
  int f = int(gl_FragCoord.x); vec3 n = f==0?vec3(1,0,0):f==1?vec3(-1,0,0):f==2?vec3(0,1,0):f==3?vec3(0,-1,0):f==4?vec3(0,0,1):vec3(0,0,-1);
  vec3 t = abs(n.y)>.5?vec3(1,0,0):vec3(0,1,0), b = cross(n,t), acc = vec3(0.); float alt = min(uCamAlt*.001,60.);
  vec3 sunC = uSunE*textureLod(uTrans, transUv(Rg+max(alt,.0005),uSunDir.y),0.).rgb, gnd = uGround*(sunC*max(uSunDir.y,0.)*mix(1.,.45,uCloudAmb.w)/PI);
  vec3 up = textureLod(uSkyView, skyUv(vec3(.2,.96,.1),alt,uSunDir),0.).rgb; gnd += uGround*up*.9;
  for (int i=0;i<48;i++){
    float u = (float(i)+.5)/48., r = sqrt(u), ph = 2.39996*float(i); vec3 d = normalize(t*cos(ph)*r+b*sin(ph)*r+n*sqrt(1.-u));
    vec3 L = d.y<-.02 ? gnd : textureLod(uSkyView, skyUv(d,alt,uSunDir),0.).rgb;
    if (d.y>0.) L = mix(L, uCloudAmb.rgb, uCloudAmb.w*saturate(d.y*3.));
    acc += L;
  }
  o = vec4(acc/48. + uMoonAmb*(.6+.4*n.y), 1.);
}`,
};

export class Atmosphere {
  private rt = (w: number, h: number) => { const t = new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, format: THREE.RGBAFormat, depthBuffer: false, magFilter: THREE.LinearFilter, minFilter: THREE.LinearFilter, generateMipmaps: false }); t.texture.colorSpace = THREE.NoColorSpace; return t; };
  trans = this.rt(256, 64); multi = this.rt(32, 32); view = this.rt(192, 108); ap = this.rt(256, 128); amb = this.rt(6, 1);
  private p: Record<string, FullScreen> = {};
  private haze = -1;
  u = { uHaze: { value: 1 }, uGround: { value: new THREE.Vector3(.09, .095, .08) }, uMoonAmb: { value: new THREE.Vector3() }, uCloudAmb: { value: new THREE.Vector4(0, 0, 0, 0) } };
  constructor() {
    const s = { uHaze: this.u.uHaze, uGround: this.u.uGround, uTrans: { value: this.trans.texture }, uMulti: { value: this.multi.texture }, uSunDir: U.uSunDir, uSunE: U.uSunE, uCamAlt: U.uCamAlt, uAPp: U.uAPp, uViewR: U.uViewR, uProjT: U.uProjT, uSkyView: { value: this.view.texture }, uMoonAmb: this.u.uMoonAmb, uCloudAmb: this.u.uCloudAmb };
    for (const k of Object.keys(FS)) this.p[k] = fsPass(FS[k as keyof typeof FS], s);
    U.uTrans.value = this.trans.texture; U.uSkyView.value = this.view.texture; U.uAmbient.value = this.amb.texture; U.uAP.value = this.ap.texture;
  }
  update(r: THREE.WebGLRenderer) {
    if (Math.abs(this.haze - this.u.uHaze.value) > .03) { this.haze = this.u.uHaze.value; this.p.trans.render(r, this.trans); this.p.multi.render(r, this.multi); }
    this.p.view.render(r, this.view); this.p.ap.render(r, this.ap); this.p.ambient.render(r, this.amb);
  }
}
/** scattering code reused by the space view */
export const ATMO_MARCH = MEDIUM + SCATTER;
