// X. Orbit. The same three sparks, one sky higher: a ring-yard over the sleeping lights of East Asia, and the sun comes up.
import * as THREE from 'three';
import { bokehPoints, rng, key, sstep, smoother, lerp, fbm1 } from '../lib/util.js';
import { spacePass, globe } from '../lib/space.js';
import { setShip } from '../lib/fleet.js';
export default async function(ctx){
  const{renderer:r,W,H}=ctx;const R=rng(44);const p=await spacePass(['cruiser','fighter','ringYard'],9);const U=p.u;U.uPR.value.copy(globe(35.5,121,14));
  const cam=new THREE.PerspectiveCamera(42,ctx.asp,p.near,p.far),e=new THREE.Euler(),q=new THREE.Quaternion(),M=new THREE.Matrix4(),v=new THREE.Vector3();
  const pt=bokehPoints(1600,{soft:2,pull:1.2}),ps=new THREE.Scene();ps.add(pt);const pl=bokehPoints(900),pls=new THREE.Scene();pls.add(pl);
  const rnd=[...Array(420)].map(()=>[R(),R(),R(),R()]);const mk=(x,y,z,rx=0,ry=0,rz=0,s=1)=>new THREE.Matrix4().compose(new THREE.Vector3(x,y,z),new THREE.Quaternion().setFromEuler(new THREE.Euler(rx,ry,rz)),new THREE.Vector3(s,s,s));
  const ring=t=>mk(6,-15,-98,.10,.12+t*.035,-.07);
  const F=t=>[0,1,2].map(i=>{const o=[[0,0,0],[-1.5,-.42,1.5],[1.7,-.30,2.2]][i];const z=key([[-.4,8.6],[.25,-2.6],[.8,-20],[1.35,-58],[2.4,-160]],t);return[key([[-.4,.0],[.6,-.5],[1.3,-3.2],[2.4,-9]],t)+o[0]*(1+.7*sstep(.5,1.8,t)),key([[-.4,.1],[.5,-.25],[1.2,-1.6],[2.4,2]],t)+o[1],z+o[2],key([[-.4,.0],[.45,.22],[1.0,.75],[1.6,.2],[2.4,0]],t-i*.05)];});
  return{spp:54,shutter:.5,cap:160,denoise:.40,
    look:t=>({exposure:lerp(1.35,1.05,sstep(.9,1.4,t)),bloom:.22,halation:.05,streak:.055,streakC:[1,.70,.44],grain:.028,vig:.40,contrast:1.22,sat:1.12,bloomThr:1.1,streakThr:6}),
    draw(t,target,c){
      const sh=.5/24/c.n;const adv=t=>key([[-.4,14],[.4,0],[1.1,-26],[1.8,-44],[2.4,-54]],t);
      const cp=[key([[-.4,1.5],[.5,.6],[1.2,-3.0],[2.4,-4.5]],t),key([[-.4,.7],[.5,.5],[1.2,-3.6],[1.7,-4.0],[2.4,1]],t),adv(t)];
      U.uPC.value.set(0,1.105,0);const el=key([[-.4,-.505],[.4,-.450],[.8,-.415],[1.4,-.375],[2.4,-.325]],t);U.uPS.value.set(-.16,Math.sin(el)/Math.cos(el),-1).normalize();const day=sstep(.45,1.15,t);U.uSunK.value=.9+.5*day;
      U.fSun.value.set(1.,.66+.16*day,.38+.30*day).multiplyScalar(2.5+7.5*sstep(.35,1.05,t));U.fSh.value.set(0,-1,0,.42);U.fShC.value.set(.10,.16,.29).multiplyScalar(1+1.8*day);U.uCity.value=2.6;
      let n=0;setShip(U,n++,2,ring(t),{power:1});const ff=F(t),ff2=F(t+.02);
      for(let i=0;i<3;i++){const f=ff[i],g=ff2[i];const yaw=Math.atan2(-(g[0]-f[0]),-(g[2]-f[2])),pit=Math.atan2(g[1]-f[1],Math.hypot(g[0]-f[0],g[2]-f[2]));M.compose(v.set(f[0]+cp[0]*0,f[1],f[2]+0),q.setFromEuler(e.set(pit,yaw,f[3],'YXZ')),new THREE.Vector3(1,1,1));setShip(U,n++,1,M,{power:1.2});}e.order='XYZ';
      const S=[[-19,-7,-74,.02,.10,0],[24,-3,-118,-.02,-.06,.02],[-34,3,-176,0,.05,0],[7,8,-232,0,0,0]];for(const s of S)setShip(U,n++,0,mk(s[0],s[1],s[2]-(t+.4)*5,s[3],s[4],s[5]),{power:.75+.25*day});U.fN.value=n;
      // construction lamps on the ring spill warm light
      [[0,-14.5,-38],[-44,-15,-64],[52,-13,-60],[6,-9,-98]].forEach((a,i)=>{U.fL.value[i].set(...a,2);U.fLc.value[i].set(1,.62,.34).multiplyScalar(130);});U.fL.value[4].set(-70,55,10,12);U.fLc.value[4].set(.50,.66,1).multiplyScalar(4200);U.fL.value[5].set(60,30,-20,8);U.fLc.value[5].set(1,.66,.40).multiplyScalar(1500);U.uSunC.value.set(1,.70,.40);U.uMoon.value=5.5;
      U.eN.value=0;U.uRing.value.w=0;U.uCoreI.value=0;
      const s=.012;cam.position.set(cp[0]+s*fbm1(t*9,1),cp[1]+s*fbm1(t*8,2),cp[2]);cam.quaternion.setFromEuler(e.set(key([[-.4,-.10],[.5,-.24],[1.1,-.29],[1.7,-.28],[2.4,-.22]],t)+.002*fbm1(t*9,3),key([[-.4,.04],[.8,-.02],[1.5,.05],[2.4,.02]],t),key([[-.4,.28],[.6,.12],[1.4,-.09],[2.4,-.02]],t),'YXZ'));e.order='XYZ';cam.fov=key([[-.4,44],[1,46],[2.4,38]],t);cam.updateMatrixWorld(true);c.lens(cam,8,.004);
      U.uTime.value=t;p.cam(cam,target,c).render(r,target);r.autoClear=false;r.setRenderTarget(target);
      const pk=sstep(.35,.65,t);n=0;for(let i=0;i<3;i++){M.copy(U.fI.value[1+i]);for(const x of[-.09,.09]){for(let k=0;k<44;k++){const a=k/44;v.set(x,0,.72+a*.95).applyMatrix4(M);const b=.34*(1-a)*(1-a)*(.8+.6*Math.pow(.5+.5*Math.cos(a*26),2));pt.setP(n++,v.x,v.y,v.z,.060*(1-.55*a),6*b,2.5*b,(lerp(.8,.55,pk)+lerp(1.2,.75,pk)*(1-a))*b,.55);}v.set(x,0,.75).applyMatrix4(M);pt.setP(n++,v.x,v.y,v.z,.30,.30,.12,.045,1);}}
      for(let i=0;i<4;i++){M.copy(U.fI.value[4+i]);for(const[x,y]of[[1.22,.82],[-1.22,.82],[1.22,-.78],[-1.22,-.78]]){for(let k=0;k<12;k++){const a=k/12;v.set(x,y,19.6+a*7).applyMatrix4(M);const b=(1-a)*(1-a);pt.setP(n++,v.x,v.y,v.z,.62*(1-.4*a),2.4*b,1.05*b,.42*b,.5);}v.set(x,y,20).applyMatrix4(M);pt.setP(n++,v.x,v.y,v.z,2.0,.14,.062,.026,1);}}
      // navigation strobes and welding sparks on the unfinished arc
      M.copy(U.fI.value[0]);for(let k=0;k<60;k++){const a=k/60*6.28318;v.set(Math.cos(a)*62.8,2.05,Math.sin(a)*62.8).applyMatrix4(M);const on=((t*1.5+k*.05)%1)<.12?1:.12;const red=k%3===0;pt.setP(n++,v.x,v.y,v.z,.10,(red?9:6)*on,(red?.8:4.6)*on,(red?.4:3.2)*on,1);}
      for(let k=0;k<300;k++){const w=rnd[k];const a=(10+(k%7))/60*6.28318+.05;const ph=(t*3.1+w[0])%1;v.set(Math.cos(a)*(60+(k%2?2.2:-2.2)),1.5,Math.sin(a)*(60+(k%2?2.2:-2.2)));v.x+=(w[1]-.5)*4*ph;v.y+=(w[2]-.3)*4*ph;v.z+=(w[3]-.5)*4*ph;v.applyMatrix4(M);const b=(1-ph)*(1-ph)*14;pt.setP(n++,v.x,v.y,v.z,.03,b,b*.72,b*.45,1);}
      pt.material.uniforms.uPx.value=1/H;pt.commit(n);r.render(ps,cam);r.autoClear=true;
    }};
}
