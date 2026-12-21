// Procedural twin-engine fighter (nose towards -z, ~19 units long). Lofted fuselage, real airfoil sections, petal nozzles.
import * as THREE from 'three';
import { M4 } from './pbr.js';
import { plate, smoothOutline, strut, foil } from './geo.js';
import { lerp } from './util.js';
function loft(rows,closed=true){ // rows: array of arrays of [x,y,z]
  const m=rows[0].length,P=[],I=[];rows.forEach(r=>r.forEach(p=>P.push(...p)));
  for(let i=0;i<rows.length-1;i++)for(let j=0;j<(closed?m:m-1);j++){const a=i*m+j,b=i*m+(j+1)%m,c=a+m,d=b+m;I.push(a,c,b,b,c,d);}
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(new Float32Array(P),3));g.setIndex(I);g.computeVertexNormals();return g;}
const flip=g=>{const a=g.index.array;for(let i=0;i<a.length;i+=3){const t=a[i];a[i]=a[i+1];a[i+1]=t;}g.computeVertexNormals();return g;};
const cr=(K,t)=>{let i=0;while(i<K.length-2&&t>K[i+1][0])i++;const u=(t-K[i][0])/(K[i+1][0]-K[i][0]);return K[0].map((_,c)=>{const p0=K[Math.max(0,i-1)][c],p1=K[i][c],p2=K[i+1][c],p3=K[Math.min(K.length-1,i+2)][c];return .5*((2*p1)+(-p0+p2)*u+(2*p0-5*p1+4*p2-p3)*u*u+(-p0+3*p1-3*p2+p3)*u*u*u);});};
function wing(rootA,tipA,{n=18,m=22,th=[.26,.05],dih=0}={}){ // A:{x,y,le,te}
  const rows=[];for(let i=0;i<=n;i++){const u=i/n,e=i===n?1:u;const x=lerp(rootA.x,tipA.x,e),y=lerp(rootA.y,tipA.y,e),le=lerp(rootA.le,tipA.le,e),te=lerp(rootA.te,tipA.te,e),t=lerp(th[0],th[1],e)*(i===n?.25:1);const r=[];
    for(let k=0;k<m;k++){const a=k/m*2*Math.PI;const c=.5+.5*Math.cos(a);const y0=Math.sin(a)*t*.5*Math.pow(Math.sin(Math.PI*Math.pow(1-c,.75))*.9+.06*Math.abs(Math.sin(a)),.85);r.push([x,y+y0,lerp(le,te,c)]);}rows.push(r);}
  const g=loft(rows);return g;}
const mirror=g=>{const q=g.clone();const p=q.attributes.position.array;for(let i=0;i<p.length;i+=3)p[i]*=-1;return flip(q);};
export function jetParts(){
  const parts=[];const add=(k,g,m)=>parts.push({k,g,m});
  // z, halfwidth, top, bottom, centre y, exponent
  const F=[[-9.6,.02,.02,.02,-.18,2],[-9.0,.20,.15,.14,-.15,1.9],[-8,.44,.33,.28,-.10,1.75],[-6.8,.66,.52,.40,-.04,1.6],[-5.5,.86,.66,.50,0,1.5],[-4.2,1.10,.80,.60,.02,1.5],[-3,1.42,.88,.72,.03,1.65],[-1.5,1.74,.92,.82,.03,1.9],[.5,1.98,.90,.84,.03,2],[2.5,2.08,.84,.80,.03,2.05],[4.5,2.02,.74,.74,.03,2.1],[6.2,1.86,.62,.66,.03,2.2],[7.6,1.66,.50,.56,.02,2.4],[8.3,1.50,.40,.46,.02,2.5]];
  const rows=[];for(let i=0;i<=110;i++){const k=cr(F,-9.6+17.9*i/110);const r=[];for(let j=0;j<72;j++){const a=j/72*2*Math.PI,c=Math.cos(a),s=Math.sin(a);const e=2/Math.max(1.2,k[5]);let x=Math.sign(c)*Math.pow(Math.abs(c),e)*k[1],y=Math.sign(s)*Math.pow(Math.abs(s),e)*(s>0?k[2]:k[3])+k[4];
      const spine=Math.exp(-Math.pow(x/.42,2))*(s>0?1:0)*.16*Math.max(0,Math.min(1,(k[0]+4)/2))*Math.max(0,Math.min(1,(8-k[0])/3));y+=spine;
      const groove=Math.exp(-Math.pow(x/.32,2))*(s<0?1:0)*.22*Math.max(0,Math.min(1,(k[0]-1)/3));y+=groove;r.push([x,y,k[0]]);}rows.push(r);}
  add('skin',flip(loft(rows)));
  // canopy
  {const C=[[-7.5,.05,.0,.40],[-7.1,.30,.22,.42],[-6.3,.50,.48,.47],[-5.4,.56,.58,.52],[-4.6,.50,.46,.60],[-3.9,.34,.26,.70],[-3.4,.12,.06,.80]];const q=[];for(let i=0;i<=40;i++){const k=cr(C,-7.5+4.1*i/40);const r=[];for(let j=0;j<=28;j++){const a=j/28*Math.PI;r.push([Math.cos(a)*k[1],k[3]-.10+Math.sin(a)*k[2],k[0]]);}q.push(r);}add('glass',flip(loft(q,false)));
   for(const z of[-6.95,-4.35]){const k=cr(C,z);const p=[];for(let j=0;j<=20;j++){const a=j/20*Math.PI;p.push(new THREE.Vector3(Math.cos(a)*(k[1]+.008),k[3]-.10+Math.sin(a)*(k[2]+.008),z));}add('skin',new THREE.TubeGeometry(new THREE.CatmullRomCurve3(p),30,.030,6));}}
  // intakes
  for(const s of[-1,1]){const R=(z,o)=>{const x=s*1.42,w=.44+o,h=.52+o;return [[x-w*s*.8,-.50-h*.55,z+.35],[x+w*s,-.42-h*.35,z+.15],[x+w*s*1.1,.10+h*.35,z-.1],[x-w*s*.7,.12+h*.45,z+.1]].map(p=>[p[0],p[1]+.05,p[2]]);};
    const a=R(-3.35,.03),b=R(-3.35,-.045),c=R(-1.4,-.05),d=R(-1.3,.04);let g=loft([d,a,b,c]);if(s<0)g=flip(g);g=g.toNonIndexed();g.computeVertexNormals();add('skin',g);const back=new THREE.BoxGeometry(.8,.8,.05);add('black',back,M4([s*1.42,-.12,-1.9]));}
  // wings, strakes, stabilators, fins
  const both=(k,g)=>{add(k,g);add(k,mirror(g));};
  both('skin',flip(wing({x:1.55,y:.06,le:-2.3,te:5.2},{x:6.7,y:-.04,le:3.35,te:4.55},{th:[.34,.05]})));
  both('skin',flip(wing({x:.62,y:.02,le:-6.4,te:-1.0},{x:1.72,y:.05,le:-2.35,te:1.0},{n:8,th:[.10,.10]})));
  both('skin',flip(wing({x:1.55,y:-.02,le:5.9,te:8.9},{x:4.55,y:-.06,le:8.35,te:9.65},{th:[.16,.03]})));
  both('skin',flip(wing({x:1.35,y:.42,le:3.9,te:7.5},{x:2.62,y:3.05,le:6.55,te:8.05},{th:[.17,.035]})));
  // nozzles
  for(const s of[-1,1]){const x=s*.80;const prof=[[.66,7.7],[.70,8.2],[.67,8.75],[.58,9.35],[.545,9.36],[.60,8.8],[.60,8.0],[.42,7.75]];add('hot',new THREE.LatheGeometry(prof.map(p=>new THREE.Vector2(p[0],p[1])),72),M4([x,.02,0],[Math.PI/2,0,0]));
    for(let k=0;k<18;k++){const a=k/18*6.28318;add('hot',new THREE.BoxGeometry(.145,.028,.88),new THREE.Matrix4().multiplyMatrices(M4([x+Math.cos(a)*.635,.02+Math.sin(a)*.635,8.86]),new THREE.Matrix4().makeRotationFromEuler(new THREE.Euler(0,0,a-Math.PI/2))).multiply(new THREE.Matrix4().makeRotationX(.115)));}
    add('black',new THREE.CircleGeometry(.6,48),M4([x,.02,8.05]));}
  // pylons + missiles + probes
  for(const s of[-1,1]){const x=s*6.74;add('skin',new THREE.CapsuleGeometry(.062,2.5,6,18),M4([x,-.05,3.6],[Math.PI/2,0,0]));for(let k=0;k<4;k++){const a=k*Math.PI/2+.78;add('skin',new THREE.BoxGeometry(.30,.012,.26),M4([x+Math.cos(a)*.13,-.05+Math.sin(a)*.13,4.7],[0,0,a]));add('skin',new THREE.BoxGeometry(.22,.012,.18),M4([x+Math.cos(a)*.11,-.05+Math.sin(a)*.11,2.6],[0,0,a]));}}
  for(const s of[-1,1]){for(const[x,z,l]of[[3.1,1.35,3.2],[4.75,2.25,2.7]]){add('skin',new THREE.BoxGeometry(.09,.34,1.5),M4([s*x,-.20,z+.6]));add('skin',new THREE.CapsuleGeometry(.09,l,8,20),M4([s*x,-.47,z+.4],[Math.PI/2,0,0]));add('glass',new THREE.SphereGeometry(.086,18,12),M4([s*x,-.47,z+.4-l/2-.03]));for(let k=0;k<4;k++){const a=k*Math.PI/2+.785;add('skin',new THREE.BoxGeometry(.34,.012,.30),M4([s*x+Math.cos(a)*.18,-.47+Math.sin(a)*.18,z+.4+l/2-.1],[0,0,a]));add('skin',new THREE.BoxGeometry(.28,.012,.22),M4([s*x+Math.cos(a)*.15,-.47+Math.sin(a)*.15,z+.1],[0,0,a]));}}
    add('skin',new THREE.CapsuleGeometry(.10,1.7,8,18),M4([s*3.9,.02,4.55],[Math.PI/2,0,0],[1,.7,1]));add('skin',new THREE.CapsuleGeometry(.16,1.9,8,18),M4([s*1.62,.36,7.1],[Math.PI/2,0,0],[1,.9,1]));}
  for(const[z,y,h]of[[-3.0,.93,.22],[1.6,1.05,.18]])add('skin',plate(smoothOutline([[z,y-.05],[z+.10,y+h],[z+.26,y+h],[z+.34,y-.05]],5),0,.02));add('skin',plate(smoothOutline([[-2.0,-.80],[-1.9,-1.02],[-1.72,-1.02],[-1.6,-.80]],5),0,.02));
  add('hot',new THREE.CylinderGeometry(.012,.02,.8,8),M4([0,-.18,-9.9],[Math.PI/2,0,0]));
  return parts;
}
