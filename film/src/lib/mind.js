// A mind: a small sun that grows dendrites. Tendrils are streamlines of (outward pull + curl turbulence) that fork as they climb,
// thoughts are pulses running out along them, and a breath of luminous gas hangs between the branches. Unit radius, centred on 0.
import * as THREE from 'three';
import { RayPass, bokehPoints, rng, clamp, sstep, lerp } from './util.js';
import { noise3D } from './noise3d.js';
const curl=(()=>{const K=[];const R=rng(91);for(let i=0;i<14;i++){const f=i<6?1.4+R()*1.6:3.6+R()*4.5;const d=new THREE.Vector3(R()-.5,R()-.5,R()-.5).normalize();const a=new THREE.Vector3(R()-.5,R()-.5,R()-.5).cross(d).normalize();K.push([d.x*f,d.y*f,d.z*f,a.x,a.y,a.z,R()*6.283,i<6?1:.55]);}
  return(x,y,z,o)=>{let a=0,b=0,c=0;for(const k of K){const s=Math.sin(x*k[0]+y*k[1]+z*k[2]+k[6])*k[7];a+=k[3]*s;b+=k[4]*s;c+=k[5]*s;}o[0]=a*.42;o[1]=b*.42;o[2]=c*.42;return o;};})();
export function dendrites(seed=5){const R=rng(seed),seg=[],o=[0,0,0];
  const grow=(p,d,s,L,w,depth,id,far)=>{const h=.020+.006*depth;let x=p[0],y=p[1],z=p[2],dx=d[0],dy=d[1],dz=d[2];const S1=s+L;let k=0;
    while(s<S1){const r=Math.hypot(x,y,z)+1e-4;curl(x*1.15+id*.013,y*1.15,z*1.15,o);const pull=far?.16:.40*(1-Math.min(1,r*.55));let nx=dx*1.9+x/r*pull+o[0]*.40,ny=dy*1.9+y/r*pull+o[1]*.40,nz=dz*1.9+z/r*pull+o[2]*.40;if(far){nx+=-z/r*.20;nz+=x/r*.20;ny-=y*.10;}const l=Math.hypot(nx,ny,nz);dx=nx/l;dy=ny/l;dz=nz/l;
      const X=x+dx*h,Y=y+dy*h,Z=z+dz*h;const u=1-(s-(S1-L))/L;seg.push([x,y,z,X-x,Y-y,Z-z,s,w*(.35+.65*u),id,depth,S1]);x=X;y=Y;z=Z;s+=h;k++;
      if(depth<4&&k>3&&R()<(far?.030:.040)){const q=.55+R()*.5;const t=[R()-.5,R()-.5,R()-.5];grow([x,y,z],[dx+t[0]*1.1,dy+t[1]*1.1,dz+t[2]*1.1].map((v,i,a)=>v/Math.hypot(...a)),s,(S1-s)*q+.05,w*.66,depth+1,id+R()*.3,false);}}};
  const n=58;for(let i=0;i<n;i++){const y=1-2*(i+.5)/n,ph=i*2.39996+R()*.7,q=Math.sqrt(1-y*y);const d=[Math.cos(ph)*q+(R()-.5)*.5,y+(R()-.5)*.5,Math.sin(ph)*q+(R()-.5)*.5];const l=Math.hypot(...d);const e=d.map(v=>v/l);grow(e.map(v=>v*.05),e,.05,.42+.62*Math.pow(R(),1.3),1,0,i,false);}
  for(let i=0;i<0;i++){const a=i/9*6.283+R()*.5,y=(R()-.5)*.9;const l=Math.hypot(1,y);const e=[Math.cos(a)/l,y/l,Math.sin(a)/l];grow(e.map(v=>v*.05),e,.05,1.7+R()*1.1,1.25,0,100+i,true);}
  return seg;}
export async function mind(ctx){const seg=dendrites();const R=rng(12);const N=seg.length;console.log('mind segments',N);
  const pt=bokehPoints(N+2600,{chain:1}),sc=new THREE.Scene();sc.add(pt);const dust=[...Array(700)].map(()=>{const r=Math.pow(R(),.75)*1.75+.05,a=R()*6.283,y=(R()+R()-1)*.85;return[r,a,y,R(),R(),R()];});
  const gas=new RayPass(/*glsl*/`uniform vec4 uO;uniform float uI,uG,uNr,uFr;uniform highp sampler3D uV;
    vec3 swirl(vec3 p){float a=uTime*.55+1.1*exp(-length(p)*1.6);float c=cos(a),s=sin(a);p.xz=mat2(c,-s,s,c)*p.xz;return p;}
    void main(){vec3 ro,rd;camRay(gl_FragCoord.xy,ro,rd);vec3 o=(ro-uO.xyz)/uO.w;float b=dot(o,rd),d2=max(dot(o,o)-b*b,0.);float RR=.95;if(d2>9.){discard;}vec3 c=vec3(0);float h=RR*RR-d2;
      if(h>0.){h=sqrt(h);float t0=max(-b-h,0.),t1=-b+h;const int N=26;float dt=(t1-t0)/float(N);float j=dither();for(int i=0;i<N;i++){vec3 p=o+rd*(t0+(float(i)+j)*dt);float r=length(p);if(r>RR)continue;vec3 q=swirl(p);
          vec4 w=textureLod(uV,q*.21+vec3(0,-uTime*.02,.3),0.);vec3 k=q*.34+(w.rgb-.5)*.16-normalize(q+1e-4)*uTime*.035;vec4 a=textureLod(uV,k,0.),e=textureLod(uV,k*2.3+.37,0.);
          float f1=a.r*.6+a.g*.4,f2=a.b*.45+e.g*.55;float fil=exp(-(pow((f1-.5)*13.,2.)+pow((f2-.5)*10.,2.)*.5));float veil=smoothstep(.50,.78,f1*.6+f2*.4);
          float en=smoothstep(uG*1.45,uG*.75,r)*smoothstep(RR*.92,RR*.30,r);float hot=exp(-r*2.4);
          vec3 col=mix(vec3(.10,.20,.62),vec3(1.,.33,.07),smoothstep(1.05,.45,r+(e.r-.5)*.8));col=mix(col,vec3(1.,.80,.52),hot*.8);
          c+=col*(fil*(1.5+5.*hot)+veil*veil*.16+hot*hot*.9)*en*dt;}}
      // the sun at the centre: granular disc, breathing corona
      vec3 pc=o+rd*max(-b,0.);float d=sqrt(d2);vec3 up=vec3(uCam[1].xyz),rt_=vec3(uCam[0].xyz);float an=atan(dot(pc,up),dot(pc,rt_));float cr=.55+.9*textureLod(uV,vec3(cos(an)*.30,sin(an)*.30,uTime*.16+d*.35),0.).g*textureLod(uV,vec3(cos(an)*.9,sin(an)*.9,uTime*.3-d*.8),0.).r*2.4;float R0=.052;
      c+=vec3(1.,.83,.60)*16.*smoothstep(R0*1.25,R0*.7,d)+vec3(1.,.56,.24)*(2.6*pow(R0/max(d,R0),1.7)*cr+.045*exp(-d*1.6));
      float z=dot(uO.xyz-ro,-uCam[2].xyz);gl_FragDepth=clamp(.5+.5*((uFr+uNr)*z-2.*uFr*uNr)/((uFr-uNr)*z),0.,.999);O=vec4(c*uI,1);}`,{uO:{value:new THREE.Vector4(0,0,0,1)},uI:{value:1},uG:{value:1},uNr:{value:.02},uFr:{value:60},uV:{value:await noise3D()}},{blending:THREE.AdditiveBlending,transparent:true,depthTest:true,depthWrite:false});
  const mu=pt.material.uniforms;
  return{N,draw(r,cam,target,c,{t,o,S,g,I,H,foc,ap,fine=1}){
    const ca=Math.cos(t*.42),sa=Math.sin(t*.42),ti=.30,ct=Math.cos(ti),st=Math.sin(ti);const br=1+.018*Math.sin(t*5.2);const T=(x,y,z,O)=>{const X=x*ca-z*sa,Z=x*sa+z*ca;O[0]=X*S*br;O[1]=(y*ct-Z*st)*S*br;O[2]=(y*st+Z*ct)*S*br;return O;};const P=[0,0,0],D=[0,0,0];let n=0;
    if(g>.01){const front=g*2.9;for(const q of seg){const s=q[6];if(s>front)continue;const own=Math.min(q[10],front);T(q[0],q[1],q[2],P);T(q[3],q[4],q[5],D);
        const id=q[8]*7.31;const p1=((s*.95-t*1.05+id)%1+1)%1,p2=((s*.6-t*1.75+id*1.7)%1+1)%1;const pulse=Math.exp(-(1-p1)*13)*3.4+Math.exp(-(1-p2)*22)*2.2;const end=lerp(1,sstep(-.01,.26,own-s),fine);const tip=Math.exp(-(own-s)*30)*2.6*(front<3?1:.35)*lerp(1,.30,fine);const near=Math.exp(-s*3.1);
        const v=(.34*Math.exp(-s*.55)+.95*near+pulse*(.55+.65*Math.exp(-s*.6))+tip)*q[7]*I*(.35+.65*end);const k=clamp((s-.62)*.62);const w=(.0026+.0044*q[7]*q[7]*(.5+near))*S*(.30+.70*end);
        const R_=lerp(1,.50,k*k),G_=lerp(.47,.62,k)+near*.26,B_=lerp(.13,1.05,k*k)+near*.30;pt.setP(n++,o[0]+P[0],o[1]+P[1],o[2]+P[2],w,R_*v*5,G_*v*4.2,B_*v*4.0,1,D[0],D[1],D[2]);}
      for(const q of dust){const r0=q[0]*(.35+.65*g);if(r0>g*1.9)continue;const a=q[1]+t*.55/(.35+q[0]);const y=q[2]*r0+.04*Math.sin(t*1.7+q[3]*30);T(Math.cos(a)*r0,y,Math.sin(a)*r0,P);const tw=Math.pow(.5+.5*Math.sin(t*(3+q[4]*7)+q[5]*40),3);const v=(.10+2.2*tw)*q[3]*q[3]*I*sstep(0,.25,g)*Math.exp(-r0*.55);const k=clamp(r0*.75);pt.setP(n++,o[0]+P[0],o[1]+P[1],o[2]+P[2],(.0011+.0022*q[4]*q[4])*Math.sqrt(S),v*3.6,v*lerp(1.9,2.1,k),v*lerp(.7,1.5,k),1);}}
    gas.u.uO.value.set(o[0],o[1],o[2],Math.max(S,.02));gas.u.uI.value=I*.26;gas.u.uG.value=Math.max(g,.02);gas.u.uTime.value=t;gas.cam(cam,target,c).render(r,target);
    mu.uPx.value=1/H;mu.uFocus.value=foc;mu.uAperture.value=ap;mu.uMaxCoc.value=.05;pt.commit(n);r.setRenderTarget(target);r.render(sc,cam);}};
}
