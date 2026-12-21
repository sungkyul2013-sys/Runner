// II. Life. The ember becomes the light inside a nucleus; we ride the double helix while it is being read.
import * as THREE from 'three';
import { RayPass, bokehPoints, rng, key, sstep, smoother, lerp, clamp, fbm1, lookAt } from '../lib/util.js';
import { NOISE } from '../lib/glsl.js';
import { bakeSpheres, sphereMesh } from '../lib/spheres.js';

export default async function(ctx){
  const { renderer:r, H }=ctx;const R=rng(5);
  // centreline of the chromatin fibre
  const axis=s=>[Math.sin(s*.115)*2.6+Math.sin(s*.31+1)*.35,Math.cos(s*.093+.6)*1.7+Math.sin(s*.23)*.3,-s];
  const frameAt=s=>{const a=axis(s),b=axis(s+.05);let t=[b[0]-a[0],b[1]-a[1],b[2]-a[2]];let L=Math.hypot(...t);t=t.map(v=>v/L);
    let u=[t[1]*0-t[2]*1,t[2]*0-t[0]*0,t[0]*1-t[1]*0];u=[-t[2],0,t[0]];L=Math.hypot(...u);u=u.map(v=>v/L);const v=[t[1]*u[2]-t[2]*u[1],t[2]*u[0]-t[0]*u[2],t[0]*u[1]-t[1]*u[0]];return{a,u,v};};
  const list=[];const rise=.3,turn=Math.PI*2/10.5;
  const at=(s,ang,rad)=>{const f=frameAt(s);const c=Math.cos(ang)*rad,d=Math.sin(ang)*rad;return[f.a[0]+f.u[0]*c+f.v[0]*d,f.a[1]+f.u[1]*c+f.v[1]*d,f.a[2]+f.u[2]*c+f.v[2]*d];};
  const pal=[[.78,.46,.24],[.42,.50,.50],[.66,.28,.24],[.80,.68,.50]];
  for(let i=-20;i<175;i++){const s=i*rise,a=i*turn;
    for(const side of[0,1]){const A=a+side*2.45;
      const n=20;for(let k=0;k<n;k++){const o=k/n;const rad=1.03+(R()-.5)*.26,an=A+(o-.5)*turn*1.0+(R()-.5)*.14;
        list.push({p:at(s+(o-.5)*rise+(R()-.5)*.13,an,rad),r:.060+R()*.045,c:side?[.90,.74,.58]:[.74,.33,.19],k:0});}
      list.push({p:at(s,A,1.13),r:.105,c:side?[.96,.82,.62]:[.86,.46,.24],k:0});
    }
    const m=pal[Math.floor(R()*4)],m2=pal[Math.floor(R()*4)];const p0=at(s,a,.82),p1=at(s,a+2.45,.82);
    for(let k=0;k<=12;k++){const u=k/12;const c=u<.5?m:m2;const j=.045;const w=[0,1,2].map(q=>lerp(p0[q],p1[q],u)+(R()-.5)*j);
      for(const off of[-1,1]){const f=frameAt(s);const e=.075*off*(k%2?1:.5);list.push({p:[w[0]+f.u[0]*e+f.v[0]*e*.4,w[1]+f.u[1]*e+f.v[1]*e*.4,w[2]+(R()-.5)*.05],r:.058+R()*.022,c:c.map(v=>v*(.8+R()*.3)),k:0});}}
  }
  // polymerase: a lobed protein crawling along the strand
  const blob=(s0,rad,N,col)=>{const f=frameAt(s0);const lobes=[...Array(7)].map(()=>[R()-.5,R()-.5,R()-.5].map(v=>v*rad*1.5));
    for(let i=0;i<N;i++){const l=lobes[i%7];let v=[R()*2-1,R()*2-1,R()*2-1];const L=Math.hypot(...v)||1;const rr=rad*(.62+.1*R());v=v.map(x=>x/L*rr);
      const p=[f.a[0]+l[0]+v[0],f.a[1]+l[1]+v[1],f.a[2]+l[2]+v[2]];const q=Math.hypot(p[0]-f.a[0],p[1]-f.a[1]);if(q<.95)continue;list.push({p,r:.10+R()*.07,c:col.map(x=>x*(.75+R()*.4)),k:1});}};
  blob(24,1.45,3400,[.34,.42,.50]);blob(43,1.4,2200,[.52,.36,.44]);
  // loose proteins in the nucleoplasm
  for(let i=0;i<46;i++){const s=R()*52,a=R()*6.28,d=2.6+R()*4.5;const c=at(s,a,d);const N=60+R()*90|0,rr=.22+R()*.4;const col=R()>.5?[.5,.20,.14]:[.30,.26,.30];
    for(let k=0;k<N;k++){let v=[R()*2-1,R()*2-1,R()*2-1];const L=Math.hypot(...v)||1;const q=rr*(.75+R()*.35);list.push({p:c.map((x,j)=>x+v[j]/L*q*(j==1?.8:1)),r:.07+R()*.06,c:col.map(x=>x*(.7+R()*.5)),k:2});}}
  bakeSpheres(list,{cell:.35,reach:.6});
  const lit=`${NOISE}
    uniform vec3 uL,uE;uniform float uEI,uTime;uniform vec3 uGlow;
    vec3 shade(vec3 P,vec3 n,vec3 v,vec4 B,vec4 C,vec3 O0,float dist){
      vec3 q=O0*3.+n*2.2;vec3 b=vec3(vn3(q*3.1),vn3(q*3.1+9.),vn3(q*3.1+19.))-.5;n=normalize(n+b*.55);
      vec3 N=normalize(mix(n,B.xyz,.42));float ao=B.w;vec3 alb=C.rgb*C.rgb*(.75+.5*vn3(q*1.3));
      vec3 L=normalize(uL-P);float nl=dot(N,L);float wrap=max((nl+.05)/1.05,0.);wrap*=sqrt(wrap);
      vec3 key=vec3(1.,.62,.36)*4.6;vec3 c=alb*key*wrap*mix(.35,1.,ao);
      float tr=pow(max(dot(-v,L)*.5+.5,0.),5.)*(.25+.75*ao);c+=alb*sqrt(C.rgb)*vec3(1.,.34,.12)*tr*1.9;         // light bleeding through tissue
      vec3 h=normalize(L+v);float nh=max(dot(n,h),0.);float f=.04+.96*pow(1.-max(dot(n,v),0.),5.);c+=key*pow(nh,70.)*1.6*max(nl+.2,0.)*ao;
      c+=mix(vec3(.03,.07,.11),vec3(1.1,.52,.25),smoothstep(-.6,.8,dot(reflect(-v,n),normalize(vec3(uL-P)))))*f*1.5*ao;  // wet fresnel
      c+=alb*vec3(.10,.19,.28)*(.5+.5*N.y)*ao*.55;                                                                // cool fill
      vec3 d=uE-P;float D=dot(d,d);c+=(alb*max(dot(N,d)/sqrt(D)*.6+.4,0.)*.95+.025)*vec3(1.,.55,.20)*uEI/(D*.9+.10)*mix(.5,1.,ao);
      float fog=1.-exp(-pow(dist*.045,2.0));vec3 fc=uGlow*(.022+.34*pow(max(dot(-v,normalize(uL-cameraPosition)),0.),7.));return mix(c,fc,fog);}`;
  const U={uL:{value:new THREE.Vector3()},uE:{value:new THREE.Vector3()},uEI:{value:1},uTime:{value:0},uGlow:{value:new THREE.Color(1.15,.33,.09)}};
  const atoms=sphereMesh(list,lit,U);const sc=new THREE.Scene();sc.add(atoms);
  // the crowded nucleus: chromatin fibres (intersections of two warped gyroids) coiling away into the glow
  const bg=new RayPass(/*glsl*/`uniform vec3 uL;uniform vec3 uGlow;
     float gy(vec3 p){return dot(sin(p),cos(p.yzx));}
     float fib(vec3 p){p+=1.1*sin(p.yzx*.23+vec3(0,1.,2.)+uTime*.05);vec3 q=p*.40;float a=gy(q),b=gy(q*1.13+vec3(2.1,4.2,1.3));float d=length(vec2(a,b*.9))/(.40*1.55);return d-.40-.10*sin(p.x*2.6+a*9.)*sin(p.y*2.6+b*9.)*sin(p.z*2.6);}
     void main(){vec3 ro,rd;lensRay(gl_FragCoord.xy,ro,rd);vec3 l=normalize(uL-ro);float m=max(dot(rd,l),0.);
     float f=fbm3(rd*4.+vec3(0,0,uTime*.12),5);vec3 c=uGlow*(.022*(.3+1.4*f)+.34*pow(m,7.)*(.35+1.3*f)+1.1*pow(m,70.));
     float t=15.+dither()*.8;bool h=false;for(int i=0;i<46;i++){float d=fib(ro+rd*t);if(d<.03){h=true;break;}t+=max(d*.62,.10);if(t>58.)break;}
     if(h){vec3 p=ro+rd*t;vec2 e=vec2(.06,0);vec3 n=normalize(vec3(fib(p+e.xyy)-fib(p-e.xyy),fib(p+e.yxy)-fib(p-e.yxy),fib(p+e.yyx)-fib(p-e.yyx)));n=normalize(n+(vec3(vn3(p*2.3),vn3(p*2.3+7.),vn3(p*2.3+15.))-.5)*.9);vec3 L=normalize(uL-p);
       float nl=max(dot(n,L),0.),rim=pow(1.-max(dot(n,-rd),0.),3.);vec3 al=mix(vec3(.62,.24,.14),vec3(.34,.30,.36),smoothstep(.35,.65,vn3(p*.13)));vec3 k=al*(vec3(1.,.60,.34)*1.5*nl+vec3(.05,.075,.11))+vec3(1.,.42,.16)*rim*(.10+1.1*pow(max(dot(rd,L),0.),3.));
       float fog=1.-exp(-pow(t*.036,1.7));vec3 g=vec3(dot(k,vec3(.33)));k=mix(g,k,.72)*vec3(1.,.86,.78)*.34;c=mix(c,mix(k,c*1.06,fog),smoothstep(15.,20.,t));}
     gl_FragDepth=1.;O=vec4(c,1);}`,{uL:U.uL,uGlow:U.uGlow});
  const dust=bokehPoints(700),ds=new THREE.Scene();ds.add(dust);const D=[...Array(700)].map(()=>({s:R()*54,a:R()*6.28,d:.5+R()*6,r:.012+R()*.03,g:R(),w:R()*6}));
  const cam=new THREE.PerspectiveCamera(36,ctx.asp,.03,120);
  return {spp:60,shutter:.40,
    look:t=>({exposure:1.12,bloom:.30,halation:.09,streak:.04,streakC:[1,.55,.3],grain:.034,vig:.5,contrast:1.22,sat:1.1,bloomThr:.8}),
    draw(t,target,c){
      const s=key([[-.5,2],[0,3.8],[1.3,10.5],[2.67,19.5],[3.1,24.5]],t);const ang=key([[-.5,-.95],[.6,-.35],[1.6,.35],[2.7,1.05],[3.2,1.3]],t);
      const rad=key([[-.5,5.4],[.5,4.7],[1.6,4.2],[2.4,3.6],[3.2,1.6]],t);const p=at(s,ang,rad);const la=key([[-.5,8],[1.3,6.0],[2.7,7.5]],t);const q=at(s+la,ang+.9,.5);
      p[0]+=.02*fbm1(t*2,1);p[1]+=.02*fbm1(t*2,2);
      lookAt(cam,p,q,key([[-.5,-.35],[1.2,.1],[2.8,.55]],t));
      const e=at(s+key([[-.5,14],[.7,8.5],[2.0,6.5],[2.9,5]],t),0,0);U.uE.value.set(...e);U.uEI.value=(2.6+.5*fbm1(t*9,4))*sstep(-.3,.6,t);U.uTime.value=t;
      const L=axis(s+38);U.uL.value.set(L[0]+5.5,L[1]+6.5,L[2]+4);
      const foc=key([[-.4,8.0],[.8,6.4],[1.7,5.2],[2.7,4.4]],t);c.lens(cam,foc,.036);
      bg.u.uTime.value=t;bg.u.uLens.value.set(foc,.060,0);bg.cam(cam,target,c).render(r,target);r.autoClear=false;r.setRenderTarget(target);r.clearDepth();r.render(sc,cam);
      let n=0;for(const k of D){const z=at(k.s+Math.sin(t*.7+k.w)*.25,k.a+t*.12,k.d);const g=.3+1.8*k.g*k.g*k.g;dust.setP(n++,z[0],z[1]+Math.sin(t+k.w)*.1,z[2],k.r,g,g*.42,g*.14,.8);}
      dust.setP(n++,e[0],e[1],e[2],.13,30,13,4,1);dust.setP(n++,e[0],e[1],e[2],1.2,.42,.14,.04,1);
      dust.material.uniforms.uPx.value=1/H;dust.commit(n);r.render(ds,cam);r.autoClear=true;
    }};
}
