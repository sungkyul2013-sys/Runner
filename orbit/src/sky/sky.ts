import * as THREE from 'three';
import { LIT, PREC } from '../core/glsl';
import { U } from '../core/shared';
import { CLOUD_FN, CLOUD_U } from './clouds';
import { fsPass, FullScreen } from '../core/fs';

/** background: sky dome, sun, moon, stars and the open ocean beyond the map; from high up the real globe */
const BG = LIT + /* glsl */ `
in vec2 vUv; layout(location=0) out vec4 o; uniform vec3 uMoonDir, uRealSun; uniform float uStars, uSunDisc; uniform mat3 uStarR; uniform vec3 uDeep; uniform sampler2D uGlobe; uniform float uGlobeOn; uniform vec3 uMilky, uGlow;
vec3 star(vec3 d){ vec3 q = uStarR*d; vec3 a=abs(q); vec2 f; float face; if(a.x>a.y&&a.x>a.z){f=q.yz/a.x;face=q.x>0.?0.:1.;}else if(a.y>a.z){f=q.xz/a.y;face=q.y>0.?2.:3.;}else{f=q.xy/a.z;face=q.z>0.?4.:5.;}
  vec3 c=vec3(0.); for(int k=0;k<2;k++){ float n=k==0?64.:150.; vec2 g=(f*.5+.5)*n, i=floor(g); vec2 h=hash22(i+face*117.+float(k)*31.); float m=hash12(i+face*53.+9.+float(k)); vec2 r=g-i-(.2+h*.6); float b=pow(m,k==0?14.:22.)*(k==0?3.:1.6); c+=mix(vec3(1.,.82,.62),vec3(.7,.83,1.),h.x)*b*exp(-dot(r,r)*(k==0?210.:120.)); }
  float mw=exp(-pow(dot(q,normalize(vec3(.35,.25,.9)))*3.6,2.)); float n1=vnoise(q.xy*9.+q.z*7.)*.6+vnoise(q.yz*21.)*.4; c+=uMilky*mw*n1*n1*(.35+.65*vnoise(q.xz*44.)); return c; }
void main(){
  vec3 d = normalize(vec3((vUv*2.-1.)*uProjT,-1.)*uViewR); float alt=uCamAlt*.001; vec3 L; vec3 T=vec3(1.); float ds=1.;
  float r=Rg+max(alt,.0005), b=r*d.y, h=max(alt,.0005); float q=b*b-h*(2.*Rg+h); bool gnd = b<0.&&q>0.;
  L = skyLut(d);
  if (gnd) { float t=h*(2.*Rg+h)/(-b+sqrt(q)); vec3 p=vec3(d.x*t,h+Rg+d.y*t,d.z*t), n=normalize(p); float mu=-dot(d,n); T = transmittance(0.,mu)/max(transmittance(min(alt,99.),-d.y),vec3(1e-4)); T=clamp(T,0.,1.);
    vec3 v=-d, rf=reflect(d,n); float nv=clamp(mu,.02,1.), F=.02+.98*p5(1.-nv)*.42; vec3 sunC=uSunE*transmittance(.001,max(dot(n,uSunDir),-.1)); vec3 hh=normalize(v+uSunDir); float nl=max(dot(n,uSunDir),0.); float a=.09;
    vec3 c = uDeep*(ambientCube(n)+sunC*nl/PI) + skyLut(normalize(vec3(rf.x,abs(rf.y)+.05,rf.z)))*F + sunC*nl*min(D_GGX(saturate(dot(n,hh)),a)*V_Smith(nv,max(nl,.02),a),80.)*F_Schlick(vec3(.02),saturate(dot(v,hh)));
    L += c*T; ds = clamp(log2(1.+t*1000.)*.05,0.,.96); }
  else { float cs=dot(d,uRealSun); vec3 ts=transmittance(min(alt,99.),d.y); float sd=smoothstep(.99998915-.0000035,.99998915+.0000035,cs); L += uSunE*ts*(sd*420.*uSunDisc);
    float cm=dot(d,uMoonDir); if (cm>.9998) { vec3 mx=normalize(cross(uMoonDir,vec3(0,1,0))), my=cross(mx,uMoonDir); vec2 m=vec2(dot(d,mx),dot(d,my))/.0092; float rr=dot(m,m); if (rr<1.) { vec3 mn=normalize(mx*m.x+my*m.y-uMoonDir*sqrt(1.-rr)); float li=saturate(dot(mn,uRealSun)*1.3+.05); float cr=.62+.38*smoothstep(.3,.7,vnoise(m*2.7+3.)*.65+vnoise(m*7.)*.35); L=mix(L,L+vec3(.95,.93,.88)*cr*li*.55*ts,smoothstep(1.,.96,rr)); } }
    if (uStars>0.) L += star(d)*uStars*ts; }
  if (uGlow.x>0.) { float k = max(d.y,0.); L += uGlow*(exp(-k*9.)+.35*exp(-k*2.6)+.06)*(gnd?.4:1.); } // light of the city below on the haze
  o = vec4(L,ds);
}`;
export class SkyDome {
  mesh: THREE.Mesh; u: Record<string, THREE.IUniform>;
  constructor(deep: THREE.IUniform) {
    this.u = { ...U, uMoonDir: { value: new THREE.Vector3(0, -1, 0) }, uRealSun: { value: new THREE.Vector3(0, 1, 0) }, uStars: { value: 0 }, uSunDisc: { value: 1 }, uStarR: { value: new THREE.Matrix3() }, uDeep: deep, uGlobe: { value: null }, uGlobeOn: { value: 0 }, uMilky: { value: new THREE.Vector3(.05, .055, .07) }, uGlow: { value: new THREE.Vector3() } };
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3));
    this.mesh = new THREE.Mesh(g, new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: 'out vec2 vUv; void main(){ vUv=position.xy*.5+.5; gl_Position=vec4(position.xy,1.,1.); }', fragmentShader: BG, uniforms: this.u, depthWrite: false, depthFunc: THREE.LessEqualDepth })); this.mesh.frustumCulled = false; this.mesh.renderOrder = 900;
  }
}

const MASK = PREC + CLOUD_FN + /* glsl */ `
uniform highp sampler2DArray uH; uniform vec3 uSunDir; uniform vec4 uMP; uniform vec2 uCam2; uniform vec3 uCamOff; in vec2 vUv; out vec4 o;
float H(vec2 w){ vec2 g=(w+131072.)/512.; if (any(lessThan(g,vec2(1.)))||any(greaterThan(g,vec2(510.)))) return 0.; vec2 g2=(w+131072.)/1024.; vec2 i=floor(g2), f=g2-i; ivec2 c=ivec2(i); 
  float a=texelFetch(uH,ivec3(c&255,8),0).r,b=texelFetch(uH,ivec3((c+ivec2(1,0))&255,8),0).r,e=texelFetch(uH,ivec3((c+ivec2(0,1))&255,8),0).r,d=texelFetch(uH,ivec3((c+ivec2(1,1))&255,8),0).r; return mix(mix(a,b,f.x),mix(e,d,f.x),f.y); }
void main(){
  vec2 rel=(vUv-.5)/uMP.z; vec2 w=rel+uCam2; float S=-100.; vec2 sd=normalize(uSunDir.xz+1e-5); float ta=max(uSunDir.y,.004)/max(length(uSunDir.xz),1e-3); float t=700.; for(int i=0;i<40;i++){ S=max(S,H(w+sd*t)-t*ta); t*=1.105; }
  float od=0.; vec3 sdn=uSunDir/max(uSunDir.y,.09); float hf; for(int i=0;i<8;i++){ float h=mix(uCB,uCT,(float(i)+.5)/8.); od+=cloudD(vec3(rel.x+sdn.x*h,h,rel.y+sdn.z*h),1.,i>5,hf); }
  o=vec4(S,mix(1.,exp(-od*(uCT-uCB)/8.*.022*min(length(sdn),3.)),.93),0.,1.);
}`;
/** terrain shadow ceiling + cloud shadow around the camera, refreshed a few times a second */
export class SunMask {
  rt = [0, 1].map(() => new THREE.WebGLRenderTarget(384, 384, { type: THREE.HalfFloatType, depthBuffer: false, magFilter: THREE.LinearFilter, minFilter: THREE.LinearFilter })); p: FullScreen; private t = 0; private k = 0; org = { x: 1e9, z: 0 }; off = { x: 0, z: 0 };
  u: Record<string, THREE.IUniform>;
  constructor(h: THREE.Texture) { this.u = { ...CLOUD_U, uH: { value: h }, uSunDir: U.uSunDir, uMP: { value: new THREE.Vector4(0, 0, 1 / 64000, 0) }, uCam2: { value: new THREE.Vector2() }, uCamOff: { value: new THREE.Vector3() } }; this.p = fsPass(MASK, this.u); }
  update(r: THREE.WebGLRenderer, c: { x: number; z: number }, dt: number, force = false) {
    this.t -= dt; if (this.t <= 0 || force || Math.hypot(c.x - this.org.x, c.z - this.org.z) > 6000) { this.t = .35; const size = 64000; (this.u.uMP.value as THREE.Vector4).z = 1 / size; (this.u.uCam2.value as THREE.Vector2).set(c.x, c.z); this.p.render(r, this.rt[this.k]); U.uSunMask.value = this.rt[this.k].texture; this.org = { x: c.x, z: c.z }; }
    U.uSunMaskP.value.set(c.x - this.org.x, c.z - this.org.z, 1 / 64000, 0);
  }
}

const PROBE = LIT + CLOUD_FN + /* glsl */ `
uniform float uLevel; uniform sampler2D uPrev; uniform vec3 uGroundC; in vec2 vUv; out vec4 o;
vec3 octDec(vec2 e){ e=e*2.-1.; vec3 v=vec3(e.x,1.-abs(e.x)-abs(e.y),e.y); if(v.y<0.) v.xz=(1.-abs(v.zx))*vec2(v.x>=0.?1.:-1.,v.z>=0.?1.:-1.); return normalize(v); }
vec3 sky(vec3 d){ vec3 L=skyLut(vec3(d.x,abs(d.y)<.004?.004:d.y,d.z)); vec3 sunC=uSunE*transmittance(.05,uSunDir.y);
  if (d.y<0.) { vec3 g=uGroundC*(sunC*max(uSunDir.y,0.)/PI+ambientCube(vec3(0,1,0))); return mix(L,g,smoothstep(-.005,-.12,d.y)); }
  vec2 sp=cloudSpan(min(uCamAlt,uCB-50.),d); if (sp.x>=0.&&sp.x<70000.) { float t=sp.x,dt=(min(sp.y,sp.x+16000.)-sp.x)/9.; float od=0.,hf,w=0.; for(int i=0;i<9;i++){ float den=cloudD(vec3(d.x*t,altAt(min(uCamAlt,uCB-50.),d,t),d.z*t),1.5,true,hf); od+=den*dt; w+=den*hf; t+=dt; } float T=exp(-od*.03); float c=dot(d,uSunDir); vec3 cl=sunC*(.10+.32*pow(saturate(c*.5+.5),10.)*T)+ambientCube(vec3(0,1,0))*.34; L=mix(cl,L,mix(1.,T,smoothstep(70000.,20000.,sp.x))); }
  return L; }
void main(){
  vec3 n = octDec((gl_FragCoord.xy-1.)/(exp2(7.-uLevel)-2.)*1.); 
  if (uLevel<.5) { vec3 L=sky(n); float c=dot(n,uSunDir); L+=uSunE*transmittance(.05,uSunDir.y)*smoothstep(.9992,.9997,c)*26.; o=vec4(min(L,vec3(400.)),1.); return; }
  float a=uLevel/5.; a=a*a; vec3 t=normalize(cross(abs(n.y)<.9?vec3(0,1,0):vec3(1,0,0),n)), b=cross(n,t); vec3 acc=vec3(0.); float ws=0.; float rot=hash12(gl_FragCoord.xy)*6.283;
  for(int i=0;i<40;i++){ float u=(float(i)+.5)/40., ph=2.39996*float(i)+rot; float ct=sqrt((1.-u)/(1.+(a*a-1.)*u)), st=sqrt(1.-ct*ct); vec3 h=t*cos(ph)*st+b*sin(ph)*st+n*ct; vec3 l=reflect(-n,h); float nl=dot(n,l); if(nl>0.){ acc+=min(textureLod(uPrev,octEnc(l)*(126./128.)+1./128.,0.).rgb,vec3(60.))*nl; ws+=nl; } }
  o=vec4(acc/max(ws,1e-3),1.);
}`;
/** small sky reflection probe with roughness mips, one level per frame */
export class Probe {
  tex: THREE.WebGLRenderTarget; src: THREE.WebGLRenderTarget; p: FullScreen; u: Record<string, THREE.IUniform>; private k = 0; private fb: WebGLFramebuffer | null = null;
  constructor(private r: THREE.WebGLRenderer) {
    this.tex = new THREE.WebGLRenderTarget(128, 128, { type: THREE.HalfFloatType, depthBuffer: false, magFilter: THREE.LinearFilter, minFilter: THREE.LinearMipmapLinearFilter, generateMipmaps: false }); (this.tex.texture as any).mipmaps = Array.from({ length: 8 }, () => ({}));
    this.src = new THREE.WebGLRenderTarget(128, 128, { type: THREE.HalfFloatType, depthBuffer: false, magFilter: THREE.LinearFilter, minFilter: THREE.LinearFilter });
    this.u = { ...U, ...CLOUD_U, uLevel: { value: 0 }, uPrev: { value: this.src.texture }, uGroundC: { value: new THREE.Vector3(.09, .1, .08) } }; this.p = fsPass(PROBE, this.u); U.uEnv.value = this.tex.texture;
  }
  update(all = false) {
    const n = all ? 7 : 1; for (let i = 0; i < n; i++) { const k = this.k; this.k = (k + 1) % 7; this.u.uPrev.value = k === 0 ? U.uTrans.value : this.src.texture; if (k === 0) { this.u.uLevel.value = 0; this.p.render(this.r, this.src); continue; }
      const lv = k - 1; this.u.uLevel.value = lv; this.tex.viewport.set(0, 0, 128 >> lv, 128 >> lv); this.p.render(this.r, this.tex, 0, lv); } void this.fb;
  }
}
