import * as THREE from 'three';
import { LIT, PREC } from '../core/glsl';
import { FullScreen, fsPass } from '../core/fs';
import { U, cam, tier } from '../core/shared';

/** Volumetric cumulus between CB and CT, a thin cirrus sheet above, all reprojected over time. */
export const CLOUD_U = {
  uNoise3: { value: null as THREE.Texture | null }, uWeather: { value: null as THREE.Texture | null }, uCov: { value: .6 }, uDens: { value: 1 }, uCB: { value: 1350 }, uCT: { value: 3300 },
  uCloudO: { value: new THREE.Vector3() }, uCirrus: { value: .5 }, uStorm: { value: 0 },
};
const HASH = /* glsl */ `
vec3 h33(vec3 p){ p = fract(p*vec3(.1031,.1030,.0973)); p += dot(p,p.yxz+33.33); return fract((p.xxy+p.yxx)*p.zyx); }
float worley(vec3 p, float n){ vec3 i=floor(p*n), f=fract(p*n); float d=1.; for(int z=-1;z<=1;z++)for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){ vec3 o=vec3(x,y,z); vec3 r=o+h33(mod(i+o,n)+n*.137)-f; d=min(d,dot(r,r)); } return 1.-sqrt(d); }
vec3 g3(vec3 p){ return normalize(h33(p)*2.-1.+1e-4); }
float perlin(vec3 p, float n){ vec3 i=floor(p*n), f=fract(p*n), u=f*f*f*(f*(f*6.-15.)+10.); float r[8]; for(int k=0;k<8;k++){ vec3 o=vec3(k&1,(k>>1)&1,(k>>2)&1); r[k]=dot(g3(mod(i+o,n)+n*.31),f-o); }
  return mix(mix(mix(r[0],r[1],u.x),mix(r[2],r[3],u.x),u.y),mix(mix(r[4],r[5],u.x),mix(r[6],r[7],u.x),u.y),u.z); }
float rem(float v,float a,float b,float c,float d){ return c+(v-a)/(b-a)*(d-c); }
`;
const GEN3 = PREC + HASH + /* glsl */ `
uniform float uZ; in vec2 vUv; out vec4 o;
void main(){ vec3 p = vec3(vUv,uZ);
  float pf = 0., a=.5; float n=4.; for(int i=0;i<4;i++){ pf+=perlin(p,n)*a; a*=.5; n*=2.; } pf = saturate(pf*1.15+.5);
  float wf = worley(p,5.)*.625+worley(p,10.)*.25+worley(p,20.)*.125; float pw = rem(pf,0.,1.,wf*.75,1.);
  float w2 = worley(p,7.)*.55+worley(p,14.)*.3+worley(p,28.)*.15; o = vec4(saturate(rem(pw,.28,1.,0.,1.)), saturate(w2), 0., 1.); }`;
const GEN2 = PREC + HASH + /* glsl */ `
in vec2 vUv; out vec4 o;
float f(vec3 p,float n){ float s=0.,a=.5; for(int i=0;i<5;i++){ s+=perlin(p,n)*a; a*=.5; n*=2.; } return s; }
void main(){ vec3 p=vec3(vUv,.37); float cells = worley(p,7.)*.5+worley(p,15.)*.3+worley(p,31.)*.2; float big = f(p,3.)*1.3+.5; float c = saturate(cells*.62+big*.55-.08);
  float t = saturate(f(p+.21,5.)*1.5+.5); vec2 q = vUv+vec2(f(p+.4,4.),f(p+.7,4.))*.06; float ci = saturate(f(vec3(q.x*.25+q.y*.0,q.y*1.,.8),12.)*1.6+.35)*saturate(f(p+.55,3.)*2.2+.45); float m = saturate(f(vec3(q,.1),24.)*1.4+.5);
  o = vec4(c,t,ci,m); }`;

/** density field shared by the marcher, the shadow map and the probe */
export const CLOUD_FN = /* glsl */ `
uniform highp sampler3D uNoise3; uniform sampler2D uWeather; uniform float uCov, uDens, uCB, uCT, uCirrus, uStorm; uniform vec3 uCloudO;
float crem(float v,float a,float b,float c,float d){ return c+(v-a)/(b-a)*(d-c); }
/** p.xz world metres relative to the camera, p.y altitude */
float cloudD(vec3 p, float lod, bool cheap, out float hf){
  hf = (p.y-uCB)/(uCT-uCB); if (hf<=0.||hf>=1.) return 0.;
  vec2 xz = p.xz+uCloudO.xz; vec2 w = textureLod(uWeather, xz/98304., 0.).rg; float cov = saturate((w.r-(1.-uCov))/.42+.02); if (cov<=0.) return 0.;
  float top = mix(.38,1.,w.g)*mix(.55,1.,cov); float g = smoothstep(0.,.07,hf)*smoothstep(top,top*.45,hf);
  vec3 q = vec3(xz.x,p.y*1.15,xz.y)/6144.; float n = textureLod(uNoise3, q, lod).r; float d = saturate(crem(n*g, 1.-cov*.86, 1., 0., 1.));
  if (d<=0.) return 0.; if (!cheap) { float e = textureLod(uNoise3, q*vec3(5.7)+vec3(0.,uCloudO.y,0.), lod).g; e = mix(e,1.-e,saturate(hf*5.)*.0+step(.5,0.)); d = saturate(crem(d, (1.-e)*.42*(1.-d*.6), 1., 0., 1.)); }
  return d*mix(.55,1.35,hf)*uDens;
}
float shellT(float h, float dy, float H){ // distance to the shell at altitude H, -1 if none
  const float R=6360000.; float b=(R+h)*dy, c=(h-H)*(2.*R+h+H), q=b*b-c; if (q<0.) return -1.; q=sqrt(q);
  if (h<H) return b>0. ? -c/(b+q) : q-b; float t = -b-q; return b<0. ? c/(-b+q) : -1.; }
vec2 cloudSpan(float h, vec3 d){ // entry and exit of the layer
  float hx=d.y; float a,b; if (h<uCB) { a=shellT(h,hx,uCB); b=shellT(h,hx,uCT); float g=shellT(h,hx,0.); if (g>0.&&g<a) return vec2(-1.); }
  else if (h>uCT) { a=shellT(h,hx,uCT); if (a<0.) return vec2(-1.); b=shellT(h,hx,uCB); if (b<0.) { b = -2.*(6360000.+h)*hx-a; } }
  else { a=0.; b=shellT(h,hx,uCB); float t=shellT(h,hx,uCT); if (b<0.) b=t; }
  return vec2(a,b); }
float altAt(float h, vec3 d, float t){ return h+t*d.y+t*t*(1.-d.y*d.y)/(2.*6360000.); }
`;
const MARCH = LIT + CLOUD_FN + /* glsl */ `
uniform sampler2D uHdr; uniform vec2 uRes; uniform float uJit; uniform int uSteps; in vec2 vUv; out vec4 o;
float hg(float c,float g){ float g2=g*g; return (1.-g2)/(4.*PI*pow(1.+g2-2.*g*c,1.5)); }
void main(){
  vec3 d = normalize(vec3((vUv*2.-1.)*uProjT,-1.)*uViewR); vec2 sp = cloudSpan(uCamAlt,d); o = vec4(0.,0.,0.,1.);
  float T=1., tw=0., tt=0.; vec3 L=vec3(0.); float c = dot(d,uSunDir); vec3 up=ambientCube(vec3(0,1,0)), dn=ambientCube(vec3(0,-1,0));
  if (sp.x>=0. && sp.x<120000.) {
    float sd = exp2(abs(textureLod(uHdr,vUv,0.).a)*20.)-1.; float t0=sp.x, t1=min(sp.y,t0+46000.); if (sd>t0+400. && sd<300000.) t1=min(t1,sd);
    vec3 sunC = uSunE*transmittance(2.4,uSunDir.y); float ph1 = mix(hg(c,.82),hg(c,-.25),.32), ph2 = mix(hg(c,.45),hg(c,-.12),.4), ph3 = 1./(4.*PI);
    float n = float(uSteps), len=t1-t0; float dt = max(len/n, 26.+t0*.0016); float t = t0+dt*uJitF(); int empty=0; float big=1.;
    for (int i=0;i<uSteps*2;i++){ if (t>t1||T<.012) break; float hf; vec3 p = vec3(d.x*t, altAt(uCamAlt,d,t), d.z*t); float lod = clamp(log2(t/9000.+.4)+.3,0.,3.);
      float den = cloudD(p,lod,t>42000.,hf);
      if (den>.002) { if (big>1.) { t -= dt*(big-1.); big=1.; empty=0; continue; }
        float od=0.; float ls=70.; vec3 q=p; for (int k=0;k<5;k++){ q += uSunDir*ls; float h2; od += cloudD(q,lod+float(k)*.5,k>1,h2)*ls; ls*=1.9; }
        const float K=.042; float tau=od*K; float s = ph1*exp(-tau)+ph2*.52*exp(-tau*.42)+ph3*.36*exp(-tau*.13); float pw = 1.-.55*exp(-den*42.);
        vec3 S = sunC*s*3.4*mix(1.,pw,.65) + (up*(.35+.65*hf)+dn*(1.-hf)*.4)*.30*mix(1.,.6,uStorm); float ex = exp(-den*K*dt); vec3 a = S*(1.-ex); L += T*a; tw += T*(1.-ex); tt += T*(1.-ex)*t; T *= ex;
      } else { empty++; if (empty>3) big=2.2; }
      t += dt*big; dt *= 1.012;
    }
    T = saturate((T-.012)/.988);
  }
  if (tw>0.) { vec4 a = aerial(d*(tt/tw)); L = L*a.a + a.rgb*(1.-T); float far = smoothstep(120000.,60000.,tt/tw); L*=far; T=mix(1.,T,far); }
  // cirrus sheet
  float tc = shellT(uCamAlt,d.y,8600.); if (uCirrus>0. && tc>0. && tc<260000. && uCamAlt<8600. && d.y>0.) { vec2 q=(d.xz*tc+uCloudO.xz*.6)/90000.; vec4 w=texture(uWeather,q); vec4 w2=texture(uWeather,q*3.7+.3); float ci = w.b*(.55+.9*w2.a*w2.b)*uCirrus; ci = 1.-exp(-ci*ci*1.6); ci *= smoothstep(260000.,60000.,tc);
    vec3 sc = uSunE*transmittance(8.6,uSunDir.y)*(hg(c,.7)*.8+.06)+up*.22; vec4 a = aerial(d*tc); vec3 cl = (sc*a.a+a.rgb)*ci; L += T*cl; T *= 1.-ci; }
  o = vec4(L,T);
}`.replace('uJitF()', '(fract(uJit+fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))))))');
const RESOLVE = PREC + CLOUD_FN + /* glsl */ `
uniform sampler2D uRaw, uHist; uniform mat3 uViewR, uPrevR; uniform vec2 uProjT, uPrevT; uniform vec3 uMove; uniform float uCamAlt, uKeep; in vec2 vUv; out vec4 o;
void main(){
  vec2 px = 1./vec2(textureSize(uRaw,0)); vec4 c = textureLod(uRaw,vUv,0.), m1=c, m2=c*c; vec4 b=c;
  for (int i=0;i<8;i++){ int k=i<4?i:i+1; vec2 of=vec2(float(k%3)-1.,float(k/3)-1.); vec4 s=textureLod(uRaw,vUv+of*px,0.); m1+=s; m2+=s*s; b+=s*(abs(of.x)+abs(of.y)<1.5?1.:.5); }
  m1/=9.; vec4 sd=sqrt(max(m2/9.-m1*m1,0.)); b/=7.; 
  vec3 d = normalize(vec3((vUv*2.-1.)*uProjT,-1.)*uViewR); float H=(uCB+uCT)*.5; float t = shellT(uCamAlt,d.y,H); if (t<0.) t=60000.; if (uCamAlt>uCB&&uCamAlt<uCT) t=2500.;
  vec3 v = uPrevR*(d*min(t,120000.)+uMove); vec2 q = v.xy/(max(-v.z,1e-3)*uPrevT)*.5+.5; bool ok = v.z<0.&&q.x>0.&&q.x<1.&&q.y>0.&&q.y<1.;
  vec4 h = textureLod(uHist,q,0.); h = clamp(h, m1-sd*1.6-.004, m1+sd*1.6+.004); o = ok ? mix(b*.5+c*.5,h,uKeep) : b;
}`;
export class Clouds {
  raw!: THREE.WebGLRenderTarget; hist: THREE.WebGLRenderTarget[] = []; march: FullScreen; res: FullScreen; private f = 0; private prevR = new THREE.Matrix3(); private prevT = new THREE.Vector2(); private prev = { x: 0, y: 0, z: 0 }; off = { x: 0, z: 0 }; fresh = true;
  mu: Record<string, THREE.IUniform>; ru: Record<string, THREE.IUniform>;
  constructor(r: THREE.WebGLRenderer) {
    const gl = r.getContext() as WebGL2RenderingContext, S = 96, n3 = new THREE.WebGL3DRenderTarget(S, S, S, { depthBuffer: false }); n3.texture.format = THREE.RGBAFormat; n3.texture.wrapS = n3.texture.wrapT = n3.texture.wrapR = THREE.RepeatWrapping; n3.texture.magFilter = THREE.LinearFilter; n3.texture.minFilter = THREE.LinearFilter; n3.texture.generateMipmaps = false;
    const g3 = fsPass(GEN3, { uZ: { value: 0 } }); for (let z = 0; z < S; z++) { g3.mat.uniforms.uZ.value = (z + .5) / S; g3.render(r, n3 as any, z); }
    const w = new THREE.WebGLRenderTarget(512, 512, { depthBuffer: false, wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping, magFilter: THREE.LinearFilter, minFilter: THREE.LinearFilter }); fsPass(GEN2, {}).render(r, w); r.setRenderTarget(null); void gl;
    CLOUD_U.uNoise3.value = n3.texture; CLOUD_U.uWeather.value = w.texture;
    this.mu = { ...U, ...CLOUD_U, uHdr: { value: null }, uRes: { value: new THREE.Vector2() }, uJit: { value: 0 }, uSteps: { value: 32 } };
    this.ru = { ...CLOUD_U, uViewR: U.uViewR, uProjT: U.uProjT, uCamAlt: U.uCamAlt, uRaw: { value: null }, uHist: { value: null }, uPrevR: { value: this.prevR }, uPrevT: { value: this.prevT }, uMove: { value: new THREE.Vector3() }, uKeep: { value: .9 } };
    this.march = fsPass(MARCH, this.mu); this.res = fsPass(RESOLVE, this.ru);
  }
  size(w: number, h: number) {
    const o = { type: THREE.HalfFloatType, depthBuffer: false, magFilter: THREE.LinearFilter, minFilter: THREE.LinearFilter }; [this.raw, ...this.hist].forEach((t) => t?.dispose());
    this.raw = new THREE.WebGLRenderTarget(w, h, o); this.hist = [0, 1].map(() => new THREE.WebGLRenderTarget(w, h, o)); this.fresh = true;
  }
  get tex() { return this.hist[this.f & 1].texture; }
  drift(dt: number) { this.off.x += U.uWind.value.x * dt * 2.2; this.off.z += U.uWind.value.y * dt * 2.2; const m = (v: number) => ((v % 98304) + 98304) % 98304; CLOUD_U.uCloudO.value.set(m(cam.x + this.off.x), CLOUD_U.uCloudO.value.y + dt * .004, m(cam.z + this.off.z)); }
  render(r: THREE.WebGLRenderer, hdr: THREE.Texture) {
    this.f++; this.mu.uHdr.value = hdr; this.mu.uJit.value = (this.f * .61803398875) % 1; this.mu.uSteps.value = tier.cloudSteps; this.march.render(r, this.raw);
    this.ru.uRaw.value = this.raw.texture; this.ru.uHist.value = this.hist[(this.f + 1) & 1].texture; (this.ru.uMove.value as THREE.Vector3).set(cam.x - this.prev.x, cam.y - this.prev.y, cam.z - this.prev.z); const jump = (this.ru.uMove.value as THREE.Vector3).length() > 3000;
    this.ru.uKeep.value = this.fresh || jump ? 0 : .9; this.fresh = false; this.res.render(r, this.hist[this.f & 1]);
    this.prevR.copy(U.uViewR.value); this.prevT.copy(U.uProjT.value); this.prev = { ...cam };
  }
}
