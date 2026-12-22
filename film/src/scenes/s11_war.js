// XI. The fire turns on us. Low along our own hull, over the bow, and into it.
import * as THREE from 'three';
import { bokehPoints, beamRibbons, rng, key, sstep, smoother, lerp, clamp, fbm1 } from '../lib/util.js';
import { spacePass, globe, NE } from '../lib/space.js';
import { setShip } from '../lib/fleet.js';
export default async function(ctx){
  const{renderer:r,W,H}=ctx;const R=rng(77);const p=await spacePass(['cruiser','raider','fighter','wreck0','wreck1'],14);const U=p.u;U.uPR.value.copy(globe(16,-72,62));
  const cam=new THREE.PerspectiveCamera(50,ctx.asp,p.near,p.far),e=new THREE.Euler(),q=new THREE.Quaternion(),M=new THREE.Matrix4(),v=new THREE.Vector3(),w=new THREE.Vector3(),e3=new THREE.Vector3();
  const pt=bokehPoints(5200,{soft:1}),ps=new THREE.Scene();ps.add(pt);const bm=beamRibbons(90);ps.add(bm);const gl=bokehPoints(500,{soft:2,pull:1.6}),gls=new THREE.Scene();gls.add(gl);
  const mk=(x,y,z,rx=0,ry=0,rz=0,s=1)=>new THREE.Matrix4().compose(new THREE.Vector3(x,y,z),new THREE.Quaternion().setFromEuler(new THREE.Euler(rx,ry,rz,'YXZ')),new THREE.Vector3(s,s,s));
  // the doomed sister ship, broadside on
  const A1=t=>mk(-9-1.2*t,-3.5+.6*t,-104,.05+.03*t,1.12+.05*t,-.10-.10*sstep(1.9,3.3,t)*t*.4),R0=t=>mk(25-2*t,9,-98,.02,2.75,.12+.35*sstep(1.6,3.2,t)),R1=t=>mk(46-3*t,20,-190,0,2.4,.1),R2=t=>mk(-62+3*t,17,-215,.03,-2.5,-.16),A2=t=>mk(-46,-16,-150-2*t,0,.35,.05),A3=t=>mk(70,-13,-250-2*t,0,-.2,0);
  const on=(m,x,y,z)=>new THREE.Vector3(x,y,z).applyMatrix4(m);
  const T1=1.46; // the spinal gun
  const CORE=2.80;
  const boom=[ // t0, life, position, radius, heat
    [-.15,1.1,t=>[-7,5.5,-30],2.6,1.0],[.28,.9,t=>[6.5,6.5,-36],2.2,1.0],[.62,1.0,t=>[-9,2.8,-52],3.4,1.0],[1.02,1.0,t=>[9,4,-60],3.0,1.05],
    [T1+.05,1.5,t=>on(R0(t),0,.5,-4).toArray(),15,1.12],[T1+.32,1.3,t=>on(R0(t),2,0,6).toArray(),12,1.05],
    [1.92,1.2,t=>on(A1(t),1.8,1.2,-7).toArray(),6.5,1.05],[2.16,1.1,t=>on(A1(t),2.6,.4,1.5).toArray(),7.5,1.08],[2.40,1.1,t=>on(A1(t),1.6,1.5,12).toArray(),8.5,1.1],[2.58,1.2,t=>on(A1(t),2.2,-.6,6).toArray(),9.5,1.12]];
  const seeds=boom.map(()=>R());const sp=[...Array(1400)].map(()=>[R(),R(),R(),R(),R()]);
  // beam: from, to, start, duration, colour, radius
  const beams=[];const OR=[1,.42,.12],BL=[.35,.62,1.];
  for(let i=0;i<40;i++){const t0=-.3+i*.088+R()*.05;const s=i%3;const a=s===0?t=>on(A2(t),(i%2?.8:-.8),1.6,-6+i%4*3).toArray():s===1?t=>on(R1(t),-1,1.2,-6).toArray():t=>on(R2(t),1,1,-4).toArray();const j=[(R()-.5)*9,(R()-.5)*5,(R()-.5)*9];const b=s===0?t=>[...on(i%2?R1(t):R2(t),...j)]:s===1?t=>[...on(i%2?A2(t):A1(t),...j)]:t=>[...on(A2(t),...j)];beams.push([a,b,t0,.10+.08*R(),s===0?OR:BL,.045]);}
  for(const[i,z]of[[0,-7],[1,1.5],[2,12],[3,6]])beams.push([t=>on(i%2?R2(t):R1(t),0,1,-10).toArray(),t=>on(A1(t),2,.5,z).toArray(),[1.80,2.05,2.29,2.47][i],.20,BL,.13]);
  for(let i=0;i<18;i++){const tz=[-9.5,-6.5,-2.2][i%3],s=i%2?1:-1;const T=.05+i*.115;const dx=(R()-.35)*60,dy=14+R()*30;beams.push([t=>[s*.82,2.0,tz-1.6],t=>[s*.82+dx,2+dy,tz-140],T,.075,OR,.040]);}
  const FP=t=>[0,1,2].map(i=>{const o=[[0,0,0],[key([[-.1,-4.6],[.22,-4.1],[.95,-2.2],[1.5,-1.6],[3,-1.4]],t),.38,key([[.22,2.0],[.9,-.3],[3,0]],t)],[1.5,.55,1.1]][i];const u=t-i*.06;return[key([[-.4,2.6],[.2,1.95],[.75,-.65],[1.15,.15],[1.7,1.8],[2.4,7],[3.4,16]],u)+o[0],key([[-.4,3.4],[.3,2.35],[.8,2.42],[1.2,2.55],[1.7,3.4],[2.4,7],[3.4,9]],u)+o[1],key([[-.4,9.5],[.2,-1.2],[.7,-13.2],[1.15,-27],[1.7,-52],[2.4,-86],[3.4,-150]],u)+o[2]];});
  return{spp:46,shutter:.5,cap:200,denoise:.42,
    look:t=>{const f=sstep(CORE+.10,CORE+.56,t);return{exposure:.95+2.6*Math.pow(f,2.),bloom:.24+.3*f,halation:.07,streak:.07+.2*sstep(CORE-.3,CORE+.2,t),streakC:t>CORE-.3?[.6,.78,1]:[1,.60,.32],grain:.030,vig:.42*(1-f),contrast:1.24,sat:1.14-.3*f,bloomThr:1.2,streakThr:6};},
    draw(t,target,c){
      U.uPC.value.set(0,1.055,0);U.uPS.value.set(.72,.30,-.52).normalize();U.uSunK.value=.5;U.uCity.value=1;U.fSun.value.set(1,.90,.78).multiplyScalar(9.5);U.fSh.value.set(0,-1,0,.32);U.fShC.value.set(.16,.21,.30);
      let n=0;const gun=1+3.2*sstep(T1-.75,T1,t)*(1-sstep(T1+.03,T1+.35,t));setShip(U,n++,0,mk(0,0,0),{power:gun});const a1=A1(t);if(t<CORE+.25)setShip(U,n++,0,a1,{power:.8+.5*fbm1(t*30,3)*sstep(1.9,2.1,t)});
      if(t<T1+.62)setShip(U,n++,1,R0(t),{fac:1});setShip(U,n++,1,R1(t),{fac:1});setShip(U,n++,1,R2(t),{fac:1});setShip(U,n++,0,A2(t),{});setShip(U,n++,0,A3(t),{});
      const f=FP(t),g=FP(t+.02),pr=FP(t-.02);for(let i=0;i<3;i++){const d=[g[i][0]-f[i][0],g[i][1]-f[i][1],g[i][2]-f[i][2]];const ax=(g[i][0]-2*f[i][0]+pr[i][0])/.0004;const yaw=Math.atan2(-d[0],-d[2]),pit=Math.atan2(d[1],Math.hypot(d[0],d[2]));setShip(U,n++,2,mk(...f[i],pit,yaw,clamp(-ax*.016,-1.3,1.3)+(i?.15*(i*2-3):0)),{power:1.2});}
      if(t>T1+.1){const u=t-T1-.1;for(let k=0;k<2;k++){const o=on(R0(t),(k?6:-5)*u,(k?-2:4)*u,(k?9:-10)*(0.3+u));setShip(U,n++,3+k,mk(o.x,o.y,o.z,u*(1.1+k),k*2+u*.8,u*.7),{fac:1});}}
      U.fN.value=n;
      // fireballs double as light sources
      let ne=0;const lights=[];boom.forEach((b,i)=>{const a=(t-b[0])/b[1];if(a<=0||a>=1)return;const P=b[2](t);const grow=1-Math.exp(-a*5.2);if(ne<NE){U.eP.value[ne].set(P[0],P[1],P[2],b[3]*(.28+.85*grow));U.eA.value[ne].set(a,seeds[i],b[4],.5);ne++;}lights.push([P,b[3]*b[3]*2.6*Math.exp(-a*5.5)*sstep(0,.04,a),b[3]*.35]);});U.eN.value=ne;
      if(t>T1-.02&&t<T1+.16)lights.push([[0,.4,-30],36*(1-sstep(T1,T1+.16,t)),1]);
      const core=sstep(CORE-.55,CORE,t);const cp1=on(a1,0,0,9);const flash=sstep(CORE,CORE+.5,t);if(core>0)lights.push([cp1.toArray(),260*core*core+22000*flash*flash,2+5*flash,1]);
      lights.sort((a,b)=>b[1]-a[1]);for(let i=0;i<6;i++){const l=lights[i];if(l){U.fL.value[i].set(...l[0],l[2]);l[3]?U.fLc.value[i].set(.72,.84,1).multiplyScalar(l[1]):U.fLc.value[i].set(1,.48,.17).multiplyScalar(l[1]);}else U.fLc.value[i].set(0,0,0);}
      U.uCore.value.set(cp1.x,cp1.y,cp1.z,1.4+3.0*core+34*Math.pow(flash,1.6));U.uCoreI.value=1.2*core*core*(1+.25*fbm1(t*60,9))+16*flash;
      const rg=Math.max(0,t-CORE-.02);U.uRing.value.set(cp1.x,cp1.y,cp1.z,rg>0?6+250*rg*(1-.3*rg):0);v.set(.28,.92,.24).normalize();U.uRingN.value.set(v.x,v.y,v.z,rg>0?26*Math.exp(-rg*1.6):0);
      // camera: hull-skimming chase, up over the bow, then a slow helpless drift towards the burning ship
      const kick=(sstep(T1,T1+.03,t)*(1-sstep(T1+.05,T1+.45,t)))*.055+.05*flash+.018*sstep(1.9,2.0,t);const sh=.006+kick*.8;const nz=(f,i)=>{const a=Math.floor(t*24+.5),u=t*24+.5-a;return lerp(fbm1((a-.5)/24*f,i),fbm1((a+.5)/24*f,i),u);}; // straight streaks inside one shutter
      const cp=[key([[-.4,3.0],[.2,2.25],[.75,-.10],[1.15,.25],[1.6,1.6],[2.2,3.2],[3.4,4.6]],t),key([[-.4,4.3],[.3,2.95],[.8,2.75],[1.2,3.1],[1.6,3.9],[2.2,4.4],[3.4,4.2]],t),key([[-.4,15],[.2,3.4],[.7,-8.6],[1.15,-21],[1.6,-32],[2.2,-41],[3.4,-48]],t)];
      cam.position.set(cp[0]+sh*2*nz(21,1),cp[1]+sh*2*nz(23,2),cp[2]);
      const yaw=key([[-.4,.16],[.4,.05],[1.0,-.06],[1.6,-.15],[2.0,.06],[2.45,.18],[3.4,.21]],t),pit=key([[-.4,-.14],[.4,-.10],[1.0,-.045],[1.6,.03],[2.3,-.045],[3.4,-.085]],t);cam.quaternion.setFromEuler(e.set(pit+sh*nz(19,3),yaw+sh*nz(17,4),key([[-.4,.30],[.3,.16],[.75,-.20],[1.2,.05],[1.7,.12],[2.4,-.06],[3.4,-.10]],t)+sh*.8*nz(15,5),'YXZ'));e.order='XYZ';
      cam.fov=key([[-.4,58],[1.0,56],[1.7,46],[2.4,35],[3.4,30]],t);cam.updateMatrixWorld(true);const foc=key([[-.4,5],[1,6],[1.6,50],[3,70]],t),ap=lerp(.006,.02,sstep(1.2,1.7,t));c.lens(cam,foc,ap);
      U.uTime.value=t;p.cam(cam,target,c).render(r,target);r.autoClear=false;r.setRenderTarget(target);
      // light: beams, tracers, engines, sparks
      n=0;let m=0;const cz=cam.position;const inv=cam.matrixWorldInverse;
      let nb=0;const beam=(A,B,rad,col,I)=>{v.set(...A).applyMatrix4(inv);w.set(...B).applyMatrix4(inv);{const d=w.clone().sub(v),k=clamp(-v.dot(d)/Math.max(d.lengthSq(),1e-6),0,1);I*=sstep(1.3,2.4,v.clone().addScaledVector(d,k).length()/Math.max(1,rad*8));if(I<.01)return;}/* nothing brushes the lens */if(v.z>-.6&&w.z>-.6)return;const cut=v.z>-.6?1:w.z>-.6?2:0;if(v.z>-.6)v.lerpVectors(v,w,(v.z+.6)/(v.z-w.z));else if(w.z>-.6)w.lerpVectors(w,v,(w.z+.6)/(w.z-v.z));v.applyMatrix4(cam.matrixWorld);w.applyMatrix4(cam.matrixWorld);if(nb<90)bm.setB(nb++,v.toArray(),w.toArray(),rad,...col,I*.34,cut);};
      for(const b of beams){const u=(t-b[2])/b[3];if(u<0||u>1)continue;const A=b[0](t),B=b[1](t);const s=clamp(u*3.2-.6,0,1),q0=clamp(u*3.2,0,1);const P=(k)=>A.map((x,i)=>lerp(x,B[i],k));const heavy=b[5]>.1;beam(heavy?A:P(s*.98),P(q0),b[5]*(heavy?1:1),b[4],heavy?26*(1-u*.6):15);if(q0>=1&&m<480){gl.setP(m++,...B,heavy?2.6:1.1,...b[4].map(x=>x*7*(1-u)),1);}}
      if(t>T1&&t<T1+.42){const I=1-(t-T1)/.42;const B=on(R0(t),0,.5,-4).toArray();beam([0,0,-27],B,.24*I+.05,OR,90*I);gl.setP(m++,0,0,-27.5,5,16*I,7*I,2.2*I,1);}
      if(t>T1-.7&&t<=T1){const I=sstep(T1-.7,T1,t);gl.setP(m++,0,0,-26,1.6*I+.2,9*I,3.4*I,1*I,1);for(let k=0;k<90;k++){const s=sp[k];const a=((s[0]+t*2.4)%1);const an=s[1]*6.283+a*5;const rr=(1-a)*2.4*(.3+s[2]);pt.setP(n++,Math.cos(an)*rr,Math.sin(an)*rr,-22-s[3]*7,.02,30*a*I,12*a*I,3*a*I,1);}}
      for(let i=0;i<3;i++){const id=n;M.compose(v.set(...f[i]),q.setFromRotationMatrix(U.fI.value[n>=0?(t<CORE+.25?1:0)+(t<T1+.62?1:0)+5+i:0]),w.set(1,1,1));for(const x of[-.09,.09]){for(let k=0;k<18;k++){const a=k/18;v.set(x,0,.72+a*a*2.0).applyMatrix4(M);const b=1.7*(1-a)*(1-a)*(k%4<2?1.4:.8);pt.setP(n++,v.x,v.y,v.z,.062*(1-.5*a),6*b,2.5*b,(.55+.75*(1-a))*b,.6);}v.set(x,0,.75).applyMatrix4(M);{/* glare lives in the lens: constant size on screen, never a ball of light around the ship */const D=v.distanceTo(cam.position),k=clamp(D/14,.12,1);gl.setP(m++,v.x,v.y,v.z,.75*k,.50*lerp(.62,1,k),.18*lerp(.70,1,k),.055*lerp(.9,1,k),1);}}}
      const ships=[[mk(0,0,0),0]];if(t<T1+.62)ships.push([R0(t),1]);ships.push([R1(t),1],[R2(t),1],[A2(t),0],[A3(t),0]);if(t<CORE)ships.push([a1,0]);for(const[mm,fc]of ships)for(const[x,y]of fc?[[.95,.05],[-.95,.05],[4.75,-.2],[-4.75,-.2]]:[[1.22,.82],[-1.22,.82],[1.22,-.78],[-1.22,-.78]]){v.set(x,y,fc?13.6:20).applyMatrix4(mm);w.set(0,0,1).transformDirection(mm);const fd=.06+.94*Math.pow(Math.max(0,w.dot(e3.copy(cam.position).sub(v).normalize())),1.5);gl.setP(m++,v.x,v.y,v.z,3.6,...(fc?[.05,.11,.22]:[.22,.08,.026]).map(q=>q*fd),1);}
      boom.forEach((b,i)=>{const a=(t-b[0])/b[1];if(a<=0||a>=1)return;const P=b[2](t);const N=b[3]>5?260:140;for(let k=0;k<N&&n<5150;k++){const s=sp[(k+i*137)%1400];const th=s[0]*6.283,ph=Math.acos(2*s[1]-1);const V=b[3]*(1.2+4.2*s[2]*s[2]);const rr=V*(1-Math.exp(-a*2.6))/2.0;const d=[Math.sin(ph)*Math.cos(th),Math.cos(ph),Math.sin(ph)*Math.sin(th)];const l=.35+.65*s[3];if(a>l)continue;const T=1-a/l;const I=24*T*T;const dv=V*(.030/c.n)/b[1]*Math.exp(-a*2.6);pt.setP(n++,P[0]+d[0]*rr,P[1]+d[1]*rr,P[2]+d[2]*rr,b[3]*(.004+.005*s[4]),I,I*(.36+.3*T),I*(.07+.2*T),1,d[0]*dv,d[1]*dv,d[2]*dv);}});
      c.pin(cam);const u=pt.material.uniforms;u.uFocus.value=foc;u.uAperture.value=ap;u.uMaxCoc.value=.008;u.uPx.value=gl.material.uniforms.uPx.value=1/H;bm.commit(nb);const ub=bm.material.uniforms;ub.uFocus.value=foc;ub.uAperture.value=ap;ub.uMaxCoc.value=.008;ub.uPx.value=1/H;pt.commit(n);gl.commit(m);r.render(gls,cam);r.render(ps,cam);r.autoClear=true;
    }};
}
