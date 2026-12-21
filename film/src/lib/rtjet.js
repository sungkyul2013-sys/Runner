// Fighters for the ray tracer. Units: 1 = jet model metre; instances carry a uniform scale.
import * as THREE from 'three';
import { buildBVH, packBVH } from './rt.js';
import { jetParts } from './jet.js';
let kit=null;const ID={skin:0,glass:1,black:2,hot:3};
export function jetKit(){if(kit)return kit;const b=buildBVH(jetParts().map(p=>({g:p.g,m:p.m,k:ID[p.k]})));kit=packBVH([b]);return kit;}
export const jetUniforms=n=>({...jetKit().uniforms,jM:{value:[...Array(n)].map(()=>new THREE.Matrix4())},jI:{value:[...Array(n)].map(()=>new THREE.Matrix4())},jV:{value:[...Array(n)].map(()=>new THREE.Vector3())},jS:{value:1},jB:{value:1}});
export function jetGLSL(n){const b=jetKit().boxes[0],f=v=>v.map(x=>x.toFixed(4)).join(',');return /*glsl*/`
  uniform mat4 jM[${n}],jI[${n}];uniform vec3 jV[${n}];uniform float jS,jB; // world->local (with 1/scale), local->world, travel over the shutter stratum, scale, burner
  const vec3 JA=vec3(${f(b.slice(0,3))}),JB=vec3(${f(b.slice(3))});struct JHit{float t;int tri;vec2 bc;int j;};
  bool traceJets(vec3 ro,vec3 rd,float dt,bool any,inout JHit h){bool r=false;for(int i=0;i<${n};i++){vec3 o=(jM[i]*vec4(ro-jV[i]*dt,1.)).xyz,d=mat3(jM[i])*rd*jS;vec3 iv=1./mix(d,vec3(1e-7),lessThan(abs(d),vec3(1e-7)));float tm=h.t/jS;if(!boxHit(o,iv,JA,JB,tm))continue;if(bvh(0,o,d,any,tm,h.tri,h.bc)){h.t=tm*jS;h.j=i;r=true;if(any)return true;}}return r;}
  float occJets(vec3 p,vec3 d,float dt){JHit h;h.t=100.;return traceJets(p,d,dt,true,h)?0.:1.;}
  struct Surf{vec3 p,n,g,base,emi;float rough,metal,coat,crough;int k;};
  Surf jetSurf(JHit h,vec3 ro,vec3 rd,float dt){Surf s;vec3 N,G;int k=triInfo(h.tri,h.bc,N,G);s.k=k;s.p=ro+rd*h.t;vec3 q=(jM[h.j]*vec4(s.p-jV[h.j]*dt,1.)).xyz;vec3 lg=abs(G);
    vec2 uv=lg.y>max(lg.x,lg.z)*.7?q.xz:lg.x>lg.z?q.zy:q.xy;vec3 bump=vec3(0);s.coat=0.;s.crough=.1;s.metal=0.;s.emi=vec3(0);s.rough=.45;s.base=vec3(.05);
    if(k==0){ // low-observable grey: panel gaps, fasteners, touch-up paint, streaked grime
      float px=h.t/jS*.0009;vec2 cell=vec2(1.18,.92);vec2 g=uv/cell;float row=floor(g.y);g.x+=h31(vec3(row,3.,1.))*.7;vec2 fr=(fract(g)-.5)*cell,ed=abs(abs(fr)-cell*.5);float w=.006+px;float line=clamp(.007/w,.15,1.)*max(smoothstep(w,0.,ed.x),smoothstep(w,0.,ed.y));
      float pan=h31(vec3(floor(g),7.));float gr=vn3(vec3(uv.x*1.3,uv.y*.35,2.))*.6+vn3(vec3(uv*4.,5.))*.4;float st=vn3(vec3(q.x*9.,q.y*9.,q.z*.5));float fine=vn3(vec3(uv*34.,1.));
      vec3 b=vec3(.128,.137,.150)*(.86+.16*pan)*(.78+.34*gr)*(.94+.12*fine);b*=mix(1.,.80,smoothstep(.40,.62,vn3(q*.38+3.)));b*=1.-.34*smoothstep(.55,.85,st)*smoothstep(-6.,4.,q.z);b*=1.-.72*line;
      vec2 rv=(fract(uv*11.)-.5)/11.;float rm=step(ed.x,.085)+step(ed.y,.085);b*=1.-.35*min(rm,1.)*smoothstep(.013,.009,length(rv))*clamp(.004/px,0.,1.);
      if(q.z>7.4)b*=.75;float tip=smoothstep(-8.35,-8.38,q.z);b=mix(b,vec3(.06,.064,.07),tip);
      float r=length((vec3(abs(q.x)-4.3,q.y,q.z-2.55)).xz);if(q.y>-.1&&lg.y>.5){b=mix(b,b*.45,smoothstep(.40,.385,r)*smoothstep(.31,.325,r));b=mix(b,b*.45,smoothstep(.17,.155,r));}
      s.base=b;s.metal=.35;s.rough=.36+.16*gr+.06*pan;s.coat=.25;s.crough=.22;
      bump=vec3(vn3(vec3(uv*1.6,9.))-.5,vn3(vec3(uv*1.6,19.))-.5,vn3(vec3(uv*1.6,29.))-.5)*.030+(vec3(pan,h31(vec3(floor(g),8.)),h31(vec3(floor(g),9.)))-.5)*.022;}
    else if(k==1){s.base=vec3(.34,.20,.07);s.metal=1.;s.rough=.07;s.coat=1.;s.crough=.012;}
    else if(k==2){s.base=vec3(.004);s.rough=.9;if(q.z>7.)s.emi=vec3(1.,.36,.09)*9.*jB;}
    else{float a=atan(q.y-.02,abs(q.x)-.8);float sg=vn3(vec3(a*7.,q.z*3.,1.));s.base=mix(vec3(.30,.25,.21),vec3(.16,.12,.13),smoothstep(8.3,9.2,q.z))*(.7+.5*sg);s.metal=1.;s.rough=.34+.2*sg;float ins=length(vec2(abs(q.x)-.8,q.y-.02));s.emi=vec3(1.,.22,.04)*jB*2.2*smoothstep(8.4,9.3,q.z)*smoothstep(.64,.56,ins);}
    N=normalize(N+bump);N=normalize(mat3(jI[h.j])*N);G=normalize(mat3(jI[h.j])*G);if(dot(G,rd)>0.){G=-G;N=-N;}if(dot(N,rd)>-.01)N=normalize(N-rd*(dot(N,rd)+.02));s.n=N;s.g=G;return s;}
`;}
