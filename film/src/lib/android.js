// The rest of the machine: bent wrist, forearm, elbow, upper arm, shoulders, neck and a black-glass face. 1 unit = 10 cm, hand space.
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { loft, flip, cr } from './geo.js';
import { netMesh, torso, skull, hit } from './body.js';
const V=(x,y,z)=>new THREE.Vector3(x,y,z),UP=V(0,1,0);
const sg=(v,e)=>Math.sign(v)*Math.pow(Math.abs(v),e);
// wrist: a constant-curvature bend in the yz plane, so the forearm drops away behind the raised palm
export const WR={z0:.44,z1:1.02,a:.66};
export function bend(s){const L=WR.z1-WR.z0,k=WR.a/L;if(s<=WR.z0)return new THREE.Matrix4().makeTranslation(0,0,s);const u=Math.min(s-WR.z0,L),a=k*u;let y=-(1-Math.cos(a))/k,z=WR.z0+Math.sin(a)/k;const r=s-WR.z0-u;y-=Math.sin(a)*r;z+=Math.cos(a)*r;return new THREE.Matrix4().makeRotationX(a).setPosition(0,y,z);}
export const at=(s,x=0,y=0)=>V(x,y,0).applyMatrix4(bend(s));
const basis=(o,y,z)=>{y=y.clone().normalize();const x=V().crossVectors(y,z).normalize();const zz=V().crossVectors(x,y).normalize();return new THREE.Matrix4().makeBasis(x,y,zz).setPosition(o);};
export const HEAD={c:V(2.05,2.72,3.02)};
export function buildAndroid(add0,orb){
  const add=(k,g,m)=>add0(k,g,m||new THREE.Matrix4());const tube=(pts,r,n=48,m=10)=>new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts),n,r,m);
  const tor=(R,r,m=80,q=12)=>new THREE.TorusGeometry(R,r,q,m);const cyl=(a,b,h,n=56)=>new THREE.CylinderGeometry(a,b,h,n);const RX=new THREE.Matrix4().makeRotationX(Math.PI/2),RZ=new THREE.Matrix4().makeRotationZ(Math.PI/2);
  // sleeve: superellipse skin over an axis, with a wall thickness and rolled ends -> reads as a moulded shell
  const sleeve=(M,rows,e=2.5,n=88,a0=0,a1=2*Math.PI)=>{const full=a1-a0>6.28;const ringAt=(s,w,h,cx,cy)=>{const r=[];for(let j=0;j<(full?n:n+1);j++){const a=a0+(a1-a0)*j/n;r.push(V(cx+sg(Math.cos(a),2/e)*w,cy+sg(Math.sin(a),2/e)*h,0).applyMatrix4(M(s)).toArray());}return r;};
    const R=[];const N=30,K=rows,S0=K[0][0],S1=K[K.length-1][0];const g=(s,d)=>{const q=cr(K,s);return ringAt(s,q[1]-d,q[2]-d,q[3]||0,q[4]||0);};R.push(g(S0+.02,.05),g(S0,.035),g(S0,.012));for(let i=0;i<=N;i++)R.push(g(S0+.012+(S1-S0-.024)*i/N,0));R.push(g(S1,.012),g(S1,.035),g(S1-.02,.05));let G=loft(R,full);
    // orient outward: compare a mid-skin normal with the direction away from the axis
    const m=R[0].length;let q=0;for(let i=6;i<N-2;i+=5)for(let j=2;j<m-2;j+=7){const v=i*m+j,p=G.attributes.position,nn=G.attributes.normal;const s=S0+.012+(S1-S0-.024)*(i-3)/N,c=V(0,0,0).applyMatrix4(M(s));q+=(p.getX(v)-c.x)*nn.getX(v)+(p.getY(v)-c.y)*nn.getY(v)+(p.getZ(v)-c.z)*nn.getZ(v);}return q<0?flip(G):G;};
  // ---- wrist gaiter, tendons, forearm
  for(let k=0;k<13;k++){const s=.43+k*.050;add(k%2?'steel':'dark',tor(.262-.002*k,.0265),bend(s).multiply(new THREE.Matrix4().makeScale(1.14,.66,1)));}
  add('dark',loft([...Array(16)].map((_,i)=>[...Array(48)].map((_,j)=>{const a=j/48*6.28318;return V(Math.cos(a)*.285,Math.sin(a)*.165,0).applyMatrix4(bend(.38+i*.052)).toArray();})),true));
  for(let k=0;k<11;k++){const a=-1.15+k*.23,x=Math.sin(a)*.300,y=Math.cos(a)*.185;add(k%3?'rubber':'copper',tube([.30,.44,.60,.76,.92,1.08,1.26].map((s,i)=>at(s,x*[.86,1.0,1.1,1.12,1.1,1.04,.9][i],y*[.70,1.0,1.14,1.16,1.12,1.0,.8][i])),.0125));}
  for(const s of[-1,1]){const A=at(.42,s*.315,-.06),B=at(1.30,s*.30,-.06),d=B.clone().sub(A),L=d.length();const m=basis(A.clone().addScaledVector(d,.5),d,V(1,0,0));add('steel',cyl(.017,.017,L*.98,18),m);add('dark',cyl(.031,.031,L*.46,22),basis(A.clone().addScaledVector(d,.74),d,V(1,0,0)));add('steel',cyl(.036,.036,.02,22),basis(A.clone().addScaledVector(d,.50),d,V(1,0,0)));}
  const fs=[[1.10,.335,.235],[1.5,.375,.290],[2.1,.440,.360],[2.7,.430,.365],[3.05,.365,.315]];
  add('dark',sleeve(bend,[[1.04,.29,.20],[1.6,.33,.25],[2.4,.39,.32],[3.22,.33,.29]],2.3,64));
  add('white',sleeve(bend,fs,2.5,70,-2.86,-.28));add('white',sleeve(bend,fs.map(r=>[r[0]===1.10?1.22:r[0],r[1]*.985,r[2]*.985]),2.5,70,.02,3.12)); // under and upper shells with a real parting line
  for(const s of[-1,1]){add('dark',tube([1.2,1.7,2.3,2.9].map(q=>{const c=cr(fs,q);return at(q,s*c[1]*.965,-.005);}),.020));add('led',tube([1.55,1.9,2.25].map(q=>{const c=cr(fs,q);return at(q,s*c[1]*.990,-.002);}),.0060));}
  for(const q of[1.34,2.9])for(const s of[-1,1]){const c=cr(fs,q);add('steel',cyl(.020,.020,.03,6),bend(q).multiply(new THREE.Matrix4().makeTranslation(s*c[1]*.62,c[2]*.90,0)));}
  for(let k=0;k<7;k++)add('dark',new RoundedBoxGeometry(.030,.02,.20,2,.006),bend(1.78+.0).multiply(new THREE.Matrix4().makeTranslation(-.12+k*.04,.326,0)));
  // ---- joints and limbs
  const joint=(c,ax,r,w)=>{const m=basis(c,ax,V(0,0,1).applyAxisAngle(ax,.1));add('dark',cyl(r,r,w,64),m);for(const s of[-1,1]){const at_=(o,g,k)=>add(k,g,m.clone().multiply(new THREE.Matrix4().makeTranslation(0,s*(w/2+o),0)));at_(.012,cyl(r*.86,r*.94,.035,64),'steel');at_(.020,cyl(r*.60,r*.60,.045,48),'dark');at_(.024,cyl(r*.24,r*.24,.05,6),'steel');at_(.030,tor(r*.73,.010,72,8).rotateX(Math.PI/2),'led');for(let k=0;k<8;k++){const a=k/8*6.283;at_(.024,cyl(.018,.018,.03,6).translate(Math.cos(a)*r*.47,0,Math.sin(a)*r*.47),'steel');}}};
  const E=at(3.42),SH=V(.56,E.y+2.62,E.z+.96);joint(E,V(1,0,0),.36,.62);
  // ---- torso, shoulders, upper arms: one sculpted anatomy
  const NB=V(2.40,SH.y+.60,SH.z+.12);const TM=new THREE.Matrix4().makeRotationFromEuler(new THREE.Euler(.16,-.10,.035)).setPosition(NB),TI=TM.clone().invert();const loc=v=>v.clone().applyMatrix4(TI).toArray();
  const sL=loc(SH),sR=[-sL[0],sL[1]-.02,sL[2]-.05],eR=[sR[0]+.34,sR[1]-2.72,sR[2]+.10];const T=torso(sL,loc(E),sR,eR);const lo=[-3.1,-5.2,-1.5],hi=[3.1,.75,1.5];
  add('white',netMesh(T.shell,lo,hi,.024),TM);add('dark',netMesh(T.under,lo,hi,.040),TM);joint(V(...eR).applyMatrix4(TM),V(1,0,0),.31,.54);
  const surf=(f,x,y,o=0)=>{const p=hit(f,[x,y,-2.6],[0,0,1],6);p[2]-=o;return V(...p);};
  add('led',tube([-.62,-1.0,-1.4,-1.8,-2.2].map(y=>surf(T.under,0,y,.006)),.0085,60,8),TM);
  {const c=surf(T.body,0,-1.02);const m=TM.clone().multiply(new THREE.Matrix4().setPosition(c.x,c.y,c.z-.004));add('dark',cyl(.105,.105,.09,48).rotateX(Math.PI/2),m);add('steel',tor(.108,.013,64,10),m.clone().multiply(new THREE.Matrix4().makeTranslation(0,0,-.040)));add('led',tor(.066,.0085,56,8),m.clone().multiply(new THREE.Matrix4().makeTranslation(0,0,-.046)));}
  for(const s of[-1,1])for(const[x,y]of[[.30,-.36],[1.22,-1.02],[.98,-2.02],[.26,-2.34]]){const p=surf(T.body,s*x,y);add('steel',cyl(.017,.017,.02,6).rotateX(Math.PI/2),TM.clone().multiply(new THREE.Matrix4().setPosition(p.x,p.y,p.z+.004)));}
  add('steel',tor(.56,.030,90,12),TM.clone().multiply(new THREE.Matrix4().makeRotationX(Math.PI/2-.16).setPosition(0,.155,.06)));add('rubber',tor(.47,.060,90,12),TM.clone().multiply(new THREE.Matrix4().makeRotationX(Math.PI/2-.16).setPosition(0,.15,.06)));
  // ---- head
  const SK=skull();const look=orb.clone().sub(HEAD.c).normalize();look.y*=.80;look.normalize();const hz=look.clone().negate(),hx=V().crossVectors(V(.05,1,.0),hz).normalize(),hy=V().crossVectors(hz,hx);const HM=new THREE.Matrix4().makeBasis(hx,hy,hz).setPosition(HEAD.c);const hl=[-1,-1.3,-1.2],hh=[1,1.4,1.4];
  add('white',netMesh(SK.shell,hl,hh,.0165),HM);add('glass',netMesh(SK.glass,hl,hh,.020),HM);add('dark',netMesh(SK.under,hl,hh,.034),HM);
  for(const s of[-1,1]){const p=hit(SK.head,[s*2,-.08,.22],[-s,0,0]);const m=HM.clone().multiply(new THREE.Matrix4().makeTranslation(p[0],p[1],p[2])).multiply(RZ);add('dark',cyl(.175,.195,.06,64),m);add('steel',tor(.155,.010,72,10).rotateX(Math.PI/2),m.clone().multiply(new THREE.Matrix4().makeTranslation(0,-s*.036,0)));add('white',cyl(.120,.130,.075,56),m);add('led',tor(.139,.0050,72,8).rotateX(Math.PI/2),m.clone().multiply(new THREE.Matrix4().makeTranslation(0,-s*.040,0)));}
  // ---- neck: ribbed column, two struts, a braid of cables
  const n0=V(0,-.72,.26).applyMatrix4(HM),n1=V(0,.02,.02).applyMatrix4(TM);const nc=new THREE.CatmullRomCurve3([n0,n0.clone().lerp(n1,.5).add(V(0,.02,.10)),n1]);
  add('dark',new THREE.TubeGeometry(nc,40,.30,40));for(let k=0;k<11;k++){const u=.04+k*.092,p=nc.getPoint(u),d=nc.getTangent(u);add(k%2?'steel':'rubber',tor(.318,.030,72,10),basis(p,d,V(0,0,1)).multiply(RX));}
  for(const s of[-1,1])for(let j=0;j<3;j++){const a=V(s*(.36-.05*j),-.70+.05*j,-.06+.26*j).applyMatrix4(HM),b=V(s*(.42-.05*j),.10,-.24+.30*j).applyMatrix4(TM);add(j===0?'steel':j===1?'copper':'rubber',tube([a,a.clone().lerp(b,.5).add(V(s*.03,0,.02)),b],j?.030:.040,40,12));}
  return{E,SH,NB,HM};
}
