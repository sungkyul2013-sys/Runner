import * as THREE from 'three';
import { PREC, ATMO_CONST } from './glsl';
import { FullScreen, fsPass } from './fs';
import { U, tier } from './shared';
import { CLOUD_FN, CLOUD_U } from '../sky/clouds';

const COMP = /* glsl */ `
uniform sampler2D uHdr, uCloud; uniform mat3 uViewR; uniform vec2 uProjT; uniform float uCamAlt, uCloudIn; uniform vec3 uFogC;
float gH = 0.; // 0 where the pixel belongs to the player's own machine
float dDec(float a){ a=abs(a); return a>.985 ? 1e7 : exp2(a*20.)-1.; }
vec3 comp(vec2 uv){ vec4 h=textureLod(uHdr,uv,0.); vec4 c=textureLod(uCloud,uv,0.); vec3 d=normalize(vec3((uv*2.-1.)*uProjT,-1.)*uViewR); vec2 sp=cloudSpan(uCamAlt,d); float ds=dDec(h.a); gH=step(0.,h.a);
  float k = abs(h.a)>.985 ? 1. : (sp.x<0. ? 0. : smoothstep(sp.x,sp.x+250.,ds)*smoothstep(300.,900.,ds)); vec3 r=h.rgb*mix(1.,c.a,k)+c.rgb*k; if (uCloudIn>0.&&ds<900.) { float f=exp(-ds*uCloudIn); r=mix(uFogC,r,mix(f,1.,smoothstep(300.,900.,ds))); } return r; }
`;
const DOWN0 = PREC + CLOUD_FN + COMP + /* glsl */ `
in vec2 vUv; out vec4 o; uniform vec2 uPx; void main(){ vec4 g; vec3 a=comp(vUv+uPx*vec2(-.5,-.5)); g.x=gH; vec3 b=comp(vUv+uPx*vec2(.5,-.5)); g.y=gH; vec3 c=comp(vUv+uPx*vec2(-.5,.5)); g.z=gH; vec3 d=comp(vUv+uPx*vec2(.5,.5)); g.w=gH; a=min(a,vec3(3000.));b=min(b,vec3(3000.));c=min(c,vec3(3000.));d=min(d,vec3(3000.));
  vec4 w=1./(1.+vec4(max(a.r,max(a.g,a.b)),max(b.r,max(b.g,b.b)),max(c.r,max(c.g,c.b)),max(d.r,max(d.g,d.b)))*uExpo*0.6); o=vec4((a*w.x+b*w.y+c*w.z+d*w.w)/dot(w,vec4(1.)),dot(g,vec4(.25))); }`.replace('in vec2 vUv;', 'in vec2 vUv; uniform float uExpo;');
const DOWN = PREC + /* glsl */ `uniform sampler2D uT; uniform vec2 uPx; in vec2 vUv; out vec4 o; vec3 s(float x,float y){ return textureLod(uT,vUv+vec2(x,y)*uPx,0.).rgb; }
void main(){ vec3 c=s(0.,0.)*.125+(s(-2.,-2.)+s(2.,-2.)+s(-2.,2.)+s(2.,2.))*.03125+(s(0.,-2.)+s(-2.,0.)+s(2.,0.)+s(0.,2.))*.0625+(s(-1.,-1.)+s(1.,-1.)+s(-1.,1.)+s(1.,1.))*.125; o=vec4(c,1.); }`;
const UP = PREC + /* glsl */ `uniform sampler2D uT, uB; uniform vec2 uPx; uniform float uK; in vec2 vUv; out vec4 o; vec3 s(float x,float y){ return textureLod(uT,vUv+vec2(x,y)*uPx,0.).rgb; }
void main(){ vec3 c=(s(-1.,-1.)+s(1.,-1.)+s(-1.,1.)+s(1.,1.)+2.*(s(0.,-1.)+s(-1.,0.)+s(1.,0.)+s(0.,1.))+4.*s(0.,0.))/16.; o=vec4(mix(textureLod(uB,vUv,0.).rgb,c,uK),1.); }`;
const EXPO = PREC + /* glsl */ `uniform sampler2D uT, uP; uniform float uDt, uMin, uMax, uBias; in vec2 vUv; out vec4 o;
void main(){ float s=0.,w=0.; for(int y=0;y<10;y++)for(int x=0;x<10;x++){ vec2 q=(vec2(x,y)+.5)/10.; float k=exp(-dot(q-vec2(.5,.45),q-vec2(.5,.45))*5.); vec3 c=textureLod(uT,q,0.).rgb; s+=log2(max(dot(c,vec3(.2126,.7152,.0722)),1e-5))*k; w+=k; }
  float L=exp2(s/w), e=clamp(uBias*.16/max(L,1e-5),uMin,uMax); float p=texelFetch(uP,ivec2(0),0).r; if(!(p>0.)) p=e; o=vec4(p*exp2(clamp(log2(e/p),-8.,8.)*(1.-exp(-uDt*(e<p?2.4:1.3)))),L,0.,1.); }`;
const FINAL = PREC + CLOUD_FN + COMP + /* glsl */ `
in vec2 vUv; out vec4 o; uniform sampler2D uBloom, uExp, uBlur; uniform vec2 uRes; uniform float uTime, uBloomK, uVig, uGrain, uCA, uRad, uSat, uCon, uFade, uDof, uFocus, uDmg, uSpeed; uniform vec3 uLift, uGain, uSunS, uFadeC, uSunDir2; uniform vec4 uLetter;
uniform sampler2D uHalf; uniform vec3 uMvV, uMvW; uniform vec4 uMvS, uWhC[4], uWhA[4];
// AgX (Troy Sobotka), minimal form by Benjamin Wrensch
vec3 agxC(vec3 x){ vec3 x2=x*x,x4=x2*x2; return 15.5*x4*x2-40.14*x4*x+31.96*x4-6.868*x2*x+.4298*x2+.1191*x-.00232; }
vec3 agx(vec3 v){ const mat3 M=mat3(.842479062253094,.0423282422610123,.0423756549057051,.0784335999999992,.878468636469772,.0784336,.0792237451477643,.0791661274605434,.879142973793104); v=M*v; v=clamp(log2(max(v,1e-10)),-12.47393,4.026069); v=(v+12.47393)/16.5; return agxC(v); }
vec3 agxE(vec3 v){ const mat3 M=mat3(1.19687900512017,-.0528968517574562,-.0529716355144438,-.0980208811401368,1.15190312990417,-.0980434501171241,-.0990297440797205,-.0989611768448433,1.15107367264116); return M*v; }
float ign(vec2 p){ return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715)))); }
/** one exposure of the film. The street streaks past by what the camera travels while the shutter is open, the player's own machine stays sharp, its wheels smear around their axles.
    uMvV, uMvW: speed and turning of the camera in its own axes; uMvS: shutter time, share of the turning that counts, longest streak in pixels, half the tyre width */
vec3 film(vec2 uv, vec3 col){
  float a=textureLod(uHdr,uv,0.).a; vec3 n=vec3((uv*2.-1.)*uProjT,-1.); float ln=length(n), j=ign(gl_FragCoord.xy);
  if (a >= 0.) { float iz=a>.985 ? 0. : ln/max(dDec(a),.3); vec3 q=-uMvV*iz; vec2 v=(q.xy+n.xy*q.z)/uProjT; q=-cross(uMvW,n); v=(v+(q.xy+n.xy*q.z)/uProjT*uMvS.y)*.5*uMvS.x; float m=length(v*uRes); if (m < 1.5) return col; v*=min(1.,uMvS.z/m);
    vec3 s=vec3(0.); float w=0.; for (int i=0;i<MVN;i++) { vec4 t=textureLod(uHalf,uv+v*((float(i)+j)/float(MVN)-.5),0.); float k=t.a*t.a; s+=min(t.rgb,vec3(200.))*k; w+=k; } return w > .3 ? mix(col,s/w,smoothstep(1.5,5.,m)) : col; }
  vec3 P=n*(dDec(a)/ln); for (int i=0;i<4;i++) { vec3 A=uWhA[i].xyz, d=P-uWhC[i].xyz; float h=dot(d,A), R=uWhC[i].w, r2=dot(d,d)-h*h, arc=uWhA[i].w; if (R < .01 || abs(h) > uMvS.w || r2 > R*R) continue;
    float m=abs(arc)*sqrt(r2)*uRes.y/(2.*uProjT.y*-P.z); if (m < 1.) return col; vec3 X=cross(A,d), D=d-A*h, s=vec3(0.); float w=0.;
    for (int k=0;k<WHN;k++) { float t=arc*((float(k)+j)/float(WHN)-.5); vec3 Q=uWhC[i].xyz+A*h+D*cos(t)+X*sin(t); vec4 c=textureLod(uHdr,Q.xy/-Q.z/uProjT*.5+.5,0.); float g=c.a < 0. ? smoothstep(.2,.08,abs(dDec(c.a)-length(Q))) : 0.; s+=min(c.rgb,vec3(200.))*g; w+=g; } return w > .8 ? mix(col,s/w,smoothstep(1.,3.,m)) : col; }
  return col;
}
float h12(vec2 p){ vec3 p3=fract(vec3(p.xyx)*.1031); p3+=dot(p3,p3.yzx+33.33); return fract((p3.x+p3.y)*p3.z); }
void main(){
  vec2 uv=vUv, c=uv-.5; vec3 col; float r2=dot(c,c);
  if (uCA>0.) { vec2 k=c*r2*uCA; col=vec3(comp(uv-k).r,comp(uv).g,comp(uv+k).b); } else col=comp(uv);
  if (uRad>.001) { float m=smoothstep(.02,.32,r2)*uRad; if (m>.002) { float j=h12(gl_FragCoord.xy+fract(uTime)*61.); vec3 s=vec3(0.); for(int i=0;i<6;i++) s+=min(comp(uv-c*m*(float(i)+j)/6.),vec3(200.)); col=mix(col,s/6.,smoothstep(0.,.02,m)); } }
  if (uMvS.x>0.) col=film(uv,col);
  if (uDof>.001) { float ds=dDec(textureLod(uHdr,uv,0.).a); float k=saturate(abs(1.-uFocus/max(ds,.1))*1.2-.12)*uDof; vec3 b=textureLod(uBlur,uv,0.).rgb; col=mix(col,b,saturate(k)); }
  float ex=texelFetch(uExp,ivec2(0),0).r; vec3 bl=textureLod(uBloom,uv,0.).rgb; col=mix(col,bl,uBloomK);
  // sun ghosts
  if (uSunS.z>0.) { vec2 s=uSunS.xy-.5; float as=uRes.x/uRes.y; vec3 f=vec3(0.); for(int i=0;i<5;i++){ float k=float(i)*.42-.9; vec2 q=(c+s*k*1.1)*vec2(as,1.); float R=.018+.026*float((i*3)%5); float g=smoothstep(R,R*.86,length(q))*.6+exp(-dot(q,q)/(R*R*2.))*.5; f+=g*(i%2==0?vec3(.9,.55,.3):vec3(.35,.7,.9))*.0016*(1.+float(i)*.2); } vec2 q=(uv-uSunS.xy)*vec2(as,1.); f+=vec3(1.,.82,.6)*.0011/(.02+abs(q.y)*8.+dot(q,q)*3.); col+=f*uSunS.z; }
  col*=ex*uGain; col=agx(max(col,0.)); float l=dot(col,vec3(.2126,.7152,.0722)); col=pow(max(col+uLift*(1.-col),0.),vec3(uCon)); l=dot(col,vec3(.2126,.7152,.0722)); { float hi=max(col.r,max(col.g,col.b)), ch=(hi-min(col.r,min(col.g,col.b)))/max(hi,1e-3); col=max(l+(col-l)*mix(1.,uSat,smoothstep(.16,.46,ch)*smoothstep(.015,.16,l)),0.); } col=agxE(col); col=pow(max(col,0.),vec3(2.2));
  col*=mix(1.,smoothstep(.95,.12,r2*1.25),uVig); if (uDmg>0.) col=mix(col,vec3(.42,.02,.01)*(.25+l),smoothstep(.08,.5,r2)*uDmg);
  col=mix(col,uFadeC,uFade); col=mix(col*12.92,1.055*pow(max(col,0.),vec3(1./2.4))-.055,step(.0031308,col)); col+=(h12(gl_FragCoord.xy+fract(uTime*7.13)*317.)-.5)*(uGrain*(1.-l*.6)+1./255.);
  if (uLetter.x>0.) { col*=step(uLetter.x,uv.y)*step(uLetter.x,1.-uv.y); } o=vec4(col,1.);
}`;
const N = 6;
export class Post {
  mips: THREE.WebGLRenderTarget[] = []; ups: THREE.WebGLRenderTarget[] = []; exp = [0, 1].map(() => new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, depthBuffer: false, magFilter: THREE.NearestFilter, minFilter: THREE.NearestFilter })); private k = 0;
  d0: FullScreen; d: FullScreen; up: FullScreen; ex: FullScreen; fin: FullScreen; u: Record<string, THREE.IUniform>; w = 0; h = 0;
  constructor() {
    const c = { ...CLOUD_U, uHdr: { value: null }, uCloud: { value: null }, uViewR: U.uViewR, uProjT: U.uProjT, uCamAlt: U.uCamAlt, uCloudIn: { value: 0 }, uFogC: { value: new THREE.Vector3() } };
    this.d0 = fsPass(DOWN0, { ...c, uPx: { value: new THREE.Vector2() }, uExpo: { value: .1 } }); this.d = fsPass(DOWN, { uT: { value: null }, uPx: { value: new THREE.Vector2() } }); this.up = fsPass(UP, { uT: { value: null }, uB: { value: null }, uPx: { value: new THREE.Vector2() }, uK: { value: .5 } });
    this.ex = fsPass(EXPO, { uT: { value: null }, uP: { value: null }, uDt: { value: .016 }, uMin: { value: .02 }, uMax: { value: 4 }, uBias: { value: 1 } });
    this.u = { ...c, uBloom: { value: null }, uBlur: { value: null }, uExp: { value: null }, uRes: { value: new THREE.Vector2() }, uTime: U.uTime, uBloomK: { value: .05 }, uVig: { value: .5 }, uGrain: { value: .018 }, uCA: { value: .006 }, uRad: { value: 0 }, uSat: { value: 1.22 }, uCon: { value: 1.16 }, uFade: { value: 0 }, uFadeC: { value: new THREE.Vector3() }, uDof: { value: 0 }, uFocus: { value: 5 }, uDmg: { value: 0 }, uSpeed: { value: 0 }, uLift: { value: new THREE.Vector3(0, 0, .004) }, uGain: { value: new THREE.Vector3(1.03, 1, .97) }, uSunS: { value: new THREE.Vector3() }, uSunDir2: { value: new THREE.Vector3() }, uLetter: { value: new THREE.Vector4() }, uHalf: { value: null }, uMvV: { value: new THREE.Vector3() }, uMvW: { value: new THREE.Vector3() }, uMvS: { value: new THREE.Vector4(0, .35, 60, .2) }, uWhC: { value: [0, 1, 2, 3].map(() => new THREE.Vector4()) }, uWhA: { value: [0, 1, 2, 3].map(() => new THREE.Vector4()) } };
    const N1 = { low: 6, mid: 8, high: 12, ultra: 16 }[tier.name as 'low'] || 8; this.fin = fsPass(FINAL.replace(/\bMVN\b/g, String(N1)).replace(/\bWHN\b/g, String(N1 + 3)), this.u);
  }
  size(w: number, h: number) { this.w = w; this.h = h; [...this.mips, ...this.ups].forEach((t) => t.dispose()); const mk = (i: number) => new THREE.WebGLRenderTarget(Math.max(2, w >> (i + 1)), Math.max(2, h >> (i + 1)), { type: THREE.HalfFloatType, depthBuffer: false, magFilter: THREE.LinearFilter, minFilter: THREE.LinearFilter }); this.mips = Array.from({ length: N }, (_, i) => mk(i)); this.ups = Array.from({ length: N - 1 }, (_, i) => mk(i)); this.u.uRes.value.set(w, h); }
  render(r: THREE.WebGLRenderer, hdr: THREE.Texture, cloud: THREE.Texture, out: THREE.WebGLRenderTarget | null, dt: number) {
    const D = this.d0.mat.uniforms; D.uHdr.value = this.u.uHdr.value = hdr; D.uCloud.value = this.u.uCloud.value = cloud; D.uPx.value.set(1 / this.w, 1 / this.h); this.d0.render(r, this.mips[0]);
    for (let i = 1; i < N; i++) { const s = this.mips[i - 1]; this.d.mat.uniforms.uT.value = s.texture; this.d.mat.uniforms.uPx.value.set(1 / s.width, 1 / s.height); this.d.render(r, this.mips[i]); }
    const E = this.ex.mat.uniforms; E.uT.value = this.mips[N - 1].texture; E.uP.value = this.exp[this.k].texture; E.uDt.value = dt; this.k ^= 1; this.ex.render(r, this.exp[this.k]); this.u.uExp.value = this.exp[this.k].texture;
    let t = this.mips[N - 1]; for (let i = N - 2; i >= 0; i--) { const q = this.up.mat.uniforms; q.uT.value = t.texture; q.uB.value = this.mips[i].texture; q.uPx.value.set(1 / t.width, 1 / t.height); q.uK.value = [.5, .55, .6, .62, .6][i] ?? .5; this.up.render(r, this.ups[i]); t = this.ups[i]; }
    this.u.uHalf.value = this.mips[0].texture; this.u.uBloom.value = this.ups[0].texture; this.u.uBlur.value = this.ups[1].texture; this.fin.render(r, out);
  }
}
void ATMO_CONST;
