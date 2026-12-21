// Orbital hardware: capital ships, fighters, ring yard, wreckage. 1 unit = 10 m, bow towards -z.
import * as THREE from 'three';
import { buildBVH, packBVH } from './rt.js';
import { rng, lerp } from './util.js';
export const K={hull:0,dark:1,accent:2,window:3,engine:4,metal:5,black:6,rail:7,burnt:8};
const V=(x,y,z)=>new THREE.Vector3(x,y,z);
class Soup{constructor(){this.b={};}
  tri(k,a,b,c){(this.b[k]||(this.b[k]=[])).push(a.x,a.y,a.z,b.x,b.y,b.z,c.x,c.y,c.z);}
  quad(k,a,b,c,d){this.tri(k,a,b,c);this.tri(k,a,c,d);}
  box(k,m,sx,sy,sz,t=1){const p=[[-1,-1,-1],[1,-1,-1],[1,-1,1],[-1,-1,1],[-t,1,-t],[t,1,-t],[t,1,t],[-t,1,t]].map(q=>V(q[0]*sx/2,q[1]*sy/2,q[2]*sz/2).applyMatrix4(m));for(const f of[[0,1,2,3],[7,6,5,4],[4,5,1,0],[5,6,2,1],[6,7,3,2],[7,4,0,3]])this.quad(k,p[f[0]],p[f[1]],p[f[2]],p[f[3]]);}
  beam(k,a,b,w){const d=b.clone().sub(a),L=d.length();const q=new THREE.Quaternion().setFromUnitVectors(V(0,1,0),d.clone().normalize());this.box(k,new THREE.Matrix4().compose(a.clone().lerp(b,.5),q,V(1,1,1)),w,L,w);}
  cyl(k,a,b,r0,r1,n=20,cap=true){const d=b.clone().sub(a).normalize(),u=Math.abs(d.y)<.9?V(0,1,0):V(1,0,0),x=u.cross(d).normalize(),y=d.clone().cross(x);const P=(c,r,i)=>c.clone().addScaledVector(x,Math.cos(i/n*6.28318)*r).addScaledVector(y,Math.sin(i/n*6.28318)*r);for(let i=0;i<n;i++){this.quad(k,P(a,r0,i),P(a,r0,i+1),P(b,r1,i+1),P(b,r1,i));if(cap){this.tri(k,b,P(b,r1,i),P(b,r1,i+1));this.tri(k,a,P(a,r0,i+1),P(a,r0,i));}}}
  parts(){return Object.entries(this.b).map(([k,a])=>{const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(new Float32Array(a),3));g.computeVertexNormals();return{g,k:+k};});}}
// recursive panelling of a (possibly warped) quad: plates, machinery, conduits, vents
function greeble(S,R,q,o={}){const{max=1.5,min=.28,tall=.34,k=K.hull,dens=1,plate=0}=o;const[a,b,c,d]=q;const n=b.clone().sub(a).cross(d.clone().sub(a)).add(c.clone().sub(b).cross(d.clone().sub(c)).multiplyScalar(.0)).normalize();
  const P=(u,v,h=0)=>a.clone().lerp(b,u).lerp(d.clone().lerp(c,u),v).addScaledVector(n,h);const LU=a.distanceTo(b)*.5+d.distanceTo(c)*.5,LV=a.distanceTo(d)*.5+b.distanceTo(c)*.5;S.quad(k===K.hull?K.dark:k,a,b,c,d);
  const block=(u0,v0,u1,v1,h,kk,ch=.0)=>{const cu=ch/LU,cv=ch/LV;const p=[P(u0,v0),P(u1,v0),P(u1,v1),P(u0,v1)],t=[P(u0+cu,v0+cv,h),P(u1-cu,v0+cv,h),P(u1-cu,v1-cv,h),P(u0+cu,v1-cv,h)];S.quad(kk,...t);for(let i=0;i<4;i++){const j=(i+1)%4;S.quad(kk,p[i],p[j],t[j],t[i]);}};
  const rec=(u0,v0,u1,v1,l)=>{const w=(u1-u0)*LU,h=(v1-v0)*LV,m=Math.max(w,h);if(m>max*(.7+.6*R())||(Math.min(w,h)>min*2.2&&R()<.42&&l<7)){const f=.32+.36*R();if(w>h){const x=lerp(u0,u1,f);rec(u0,v0,x,v1,l+1);rec(x,v0,u1,v1,l+1);}else{const y=lerp(v0,v1,f);rec(u0,v0,u1,y,l+1);rec(u0,y,u1,v1,l+1);}return;}
    const g=.018/LU,gv=.018/LV,r=R()*(plate?.66:1);const U0=u0+g,U1=u1-g,V0=v0+gv,V1=v1-gv,s=Math.min(w,h);const kk=R()<.13?K.dark:k;
    if(r<.60){const hh=(.025+.07*R()*R())*(plate?.55:1);block(U0,V0,U1,V1,hh,kk,.018);if(R()<(plate?.10:.42)*dens&&s>.35){const x=lerp(U0,U1,.2+.3*R()),y=lerp(V0,V1,.2+.3*R());block(x,y,x+(U1-U0)*(.15+.3*R()),y+(V1-V0)*(.15+.3*R()),hh+.03+.10*R(),R()<.5?K.dark:kk,.012);}}
    else if(r<.76){const hh=tall*(.35+.65*R())*Math.min(1,s/.6);block(U0,V0,U1,V1,hh,kk,.05*Math.min(1,s));if(R()<.6)block(lerp(U0,U1,.25),lerp(V0,V1,.25),lerp(U0,U1,.7),lerp(V0,V1,.75),hh+.06,K.dark,.02);}
    else if(r<.90){const nn=2+Math.floor(R()*4*dens);for(let i=0;i<nn;i++){const x=lerp(U0,U1,R()*.75),y=lerp(V0,V1,R()*.75);block(x,y,x+(U1-U0)*(.08+.2*R()),y+(V1-V0)*(.08+.2*R()),.05+tall*.7*R(),R()<.35?K.metal:K.dark,.01);}}
    else{const nn=2+Math.floor(R()*4);const alongU=w>h;for(let i=0;i<nn;i++){const f=(i+.3)/nn,f2=(i+.68)/nn;alongU?block(U0,lerp(V0,V1,f),U1,lerp(V0,V1,f2),.05+.05*R(),K.metal,.012):block(lerp(U0,U1,f),V0,lerp(U0,U1,f2),V1,.05+.05*R(),K.metal,.012);}}};
  rec(0,0,1,1,0);}
const oct=(hw,ht,hb,c,z,x=0,y=0)=>[[hw-c,ht],[hw,ht-c],[hw,-hb+c],[hw-c,-hb],[-hw+c,-hb],[-hw,-hb+c],[-hw,ht-c],[-hw+c,ht]].map(p=>V(p[0]+x,p[1]+y,z));
function hull(S,R,st,o={}){const s=st.map(a=>oct(a[1],a[2],a[3],a[4],a[0],a[5]||0,a[6]||0));for(let i=0;i<s.length-1;i++)for(let j=0;j<8;j++){const a=s[i][j],b=s[i][(j+1)%8],c=s[i+1][(j+1)%8],d=s[i+1][j];const kk=o.stripe&&o.stripe(i,j)?K.accent:K.hull;greeble(S,R,[b,a,d,c],{...o,k:kk});}
  for(const[e,r]of[[s[0],false],[s[s.length-1],true]]){const c=e.reduce((m,p)=>m.add(p),V(0,0,0)).multiplyScalar(1/8);for(let j=0;j<8;j++)r?S.tri(K.dark,c,e[j],e[(j+1)%8]):S.tri(K.dark,c,e[(j+1)%8],e[j]);}}
const M=(p,r=[0,0,0])=>new THREE.Matrix4().compose(V(...p),new THREE.Quaternion().setFromEuler(new THREE.Euler(...r)),V(1,1,1));
function turret(S,p,up,s,dir=-1){const u=V(...up),b=V(...p);S.cyl(K.dark,b,b.clone().addScaledVector(u,.16*s),.52*s,.46*s,18);const q=new THREE.Quaternion().setFromUnitVectors(V(0,1,0),u);const m=new THREE.Matrix4().compose(b.clone().addScaledVector(u,.34*s),q,V(1,1,1));S.box(K.hull,m,.66*s,.36*s,.86*s,.72);for(const x of[-.15,.15]){const a=V(x*s,.36*s,dir*.3*s).applyQuaternion(q).add(b),e=V(x*s,.50*s,dir*1.75*s).applyQuaternion(q).add(b);S.cyl(K.metal,a,e,.055*s,.042*s,10);S.cyl(K.dark,e.clone().lerp(a,.12),e,.065*s,.065*s,10);}}
function bell(S,x,y,z,r,k=K.engine){const pr=[[.62,0],[.70,.25],[.88,.8],[1,1.35],[.97,1.35],[.84,.8],[.60,.2]];for(let i=0;i<pr.length-1;i++)S.cyl(i<3?K.metal:K.dark,V(x,y,z+pr[i][1]*r),V(x,y,z+pr[i+1][1]*r),pr[i][0]*r,pr[i+1][0]*r,30,false);S.cyl(k,V(x,y,z+.24*r),V(x,y,z+.26*r),.6*r,.6*r,30);for(let j=0;j<10;j++){const a=j/10*6.283;S.beam(K.metal,V(x+Math.cos(a)*.76*r,y+Math.sin(a)*.76*r,z-.05*r),V(x+Math.cos(a)*1.0*r,y+Math.sin(a)*1.0*r,z+1.3*r),.05*r);}}
export function cruiser(seed=5){const S=new Soup(),R=rng(seed);
  hull(S,R,[[-15,1.05,.72,.80,.35],[-12,1.75,1.10,1.20,.5],[-4,2.25,1.45,1.55,.6],[4.5,2.45,1.70,1.70,.65],[6.5,2.05,1.35,1.35,.55]],{stripe:(i,j)=>i===1&&(j===0||j===6)});
  hull(S,R,[[6.5,1.45,1.0,1.0,.4],[9.5,1.45,1.0,1.0,.4]],{tall:.5,dens:2});
  hull(S,R,[[9.5,2.35,1.55,1.55,.6],[11,2.95,2.0,1.95,.8],[17.5,2.75,1.8,1.8,.8],[18.6,2.3,1.45,1.45,.6]],{stripe:(i,j)=>i===1&&(j===0||j===6)});
  for(const s of[-1,1]){hull(S,R,[[-27,.16,.22,.26,.06,s*.72],[-24,.30,.40,.46,.12,s*.72],[-15,.42,.62,.70,.16,s*.70]],{max:1.1,tall:.14});S.box(K.rail,M([s*.42,-.02,-20.5]),.03,.16,12.4);
    hull(S,R,[[-1.5,.5,.62,.72,.25,s*2.75,-.1],[0,.78,.80,.85,.3,s*2.95,-.1],[5.6,.78,.80,.85,.3,s*2.95,-.1],[6.6,.45,.5,.55,.2,s*2.85,-.1]],{max:.9});for(let i=0;i<4;i++){S.box(K.window,M([s*3.80,-.12,.75+i*1.25]),.03,.42,.86);S.box(K.black,M([s*3.79,-.12,.75+i*1.25]),.02,.56,1.0);}
    for(const[z,y]of[[-9.5,1.30],[-6.5,1.42],[-2.2,1.55]])turret(S,[s*.82,y,z],[0,1,0],.95);for(const z of[-8,-4.4])turret(S,[s*.8,-1.42,z],[0,-1,0],.85);turret(S,[s*2.2,2.02,13],[s*.35,.94,0],.9,1);
    for(const y of[-.78,.82])bell(S,s*1.22,y,18.5,.80);}
  bell(S,0,0,18.6,.52);S.cyl(K.dark,V(0,0,-15.2),V(0,0,-14.4),.46,.62,24);S.cyl(K.rail,V(0,0,-15.25),V(0,0,-15.21),.30,.30,24);
  // command tower
  hull(S,R,[[2.2,.85,2.6,-1.2,.2],[2.8,.95,3.0,-1.2,.25],[5.4,.95,3.0,-1.2,.25],[6.1,.7,2.5,-1.2,.2]],{max:.7,tall:.12});hull(S,R,[[2.55,.55,3.75,-2.9,.12],[3.2,1.35,4.0,-2.9,.2],[4.3,1.35,4.0,-2.9,.2],[4.9,.6,3.7,-2.9,.12]],{max:.6,tall:.08});S.box(K.window,M([0,3.55,2.72],[-.12,0,0]),1.5,.10,.06);
  for(const[x,z,h]of[[0,3.9,2.4],[.6,4.2,1.3],[-.65,4.0,1.7],[.3,5.6,1.5]])S.beam(K.metal,V(x,3.9,z),V(x*1.05,3.9+h,z+.1),.045);S.cyl(K.dark,V(0,5.0,3.85),V(0,5.06,3.85),.42,.42,20);for(let i=0;i<14;i++){const z=lerp(-13,16,R()),s=R()<.5?-1:1;S.beam(K.metal,V(s*lerp(.2,1.2,R()),1.2,z),V(s*1.0,1.42+R()*.42,z+.2*R()),.026);}
  return S.parts();}
export function raider(seed=11){const S=new Soup(),R=rng(seed);
  hull(S,R,[[-16,.35,.20,.22,.08],[-11,1.5,.62,.66,.3],[-2,2.6,1.05,1.0,.5],[6,2.9,1.25,1.1,.55],[11,2.1,1.0,.95,.4],[12.5,1.6,.8,.8,.3]],{max:1.3});
  for(const s of[-1,1]){const W=[[-22,.10,.12,.14,.04,s*5.2,-.2],[-14,.45,.30,.34,.12,s*5.4,-.2],[0,.85,.52,.56,.2,s*5.3,-.2],[8,.75,.45,.5,.2,s*4.9,-.2],[10,.4,.3,.3,.1,s*4.7,-.2]];hull(S,R,W,{max:1.0});
    greeble(S,R,s>0?[V(2.4,.45,-3),V(4.7,.12,-1),V(4.7,.12,7),V(2.5,.62,7)].reverse():[V(-2.4,.45,-3),V(-4.7,.12,-1),V(-4.7,.12,7),V(-2.5,.62,7)],{max:1.1,tall:.18});greeble(S,R,s>0?[V(2.4,-.45,-3),V(4.7,-.5,-1),V(4.7,-.5,7),V(2.5,-.6,7)]:[V(-2.4,-.45,-3),V(-4.7,-.5,-1),V(-4.7,-.5,7),V(-2.5,-.6,7)].reverse(),{max:1.1,tall:.18});
    S.box(K.rail,M([s*5.25,-.1,-18.5]),.05,.05,6.5);bell(S,s*.95,.05,12.4,.72);bell(S,s*4.75,-.2,9.9,.38);turret(S,[s*1.2,1.02,-4],[0,1,0],.95);turret(S,[s*1.4,1.18,2],[0,1,0],.95);turret(S,[s*5.3,.35,-2],[0,1,0],.7);}
  hull(S,R,[[2,.5,2.1,-1.0,.15],[3,.8,2.4,-1.0,.2],[6,.6,2.1,-1.0,.15]],{max:.6,tall:.1});S.box(K.window,M([0,2.0,2.1]),.8,.06,.06);return S.parts();}
export function fighter(){const S=new Soup();const st=[[-1.0,.012,.010,.012,.004],[-.72,.06,.045,.05,.02],[-.3,.12,.085,.08,.035],[.25,.15,.10,.09,.04],[.62,.11,.08,.08,.03]];const s=st.map(a=>oct(a[1],a[2],a[3],a[4],a[0]));for(let i=0;i<4;i++)for(let j=0;j<8;j++)S.quad(j<1||j>6?K.hull:K.dark,s[i][j],s[i][(j+1)%8],s[i+1][(j+1)%8],s[i+1][j]);
  for(const x of[-1,1]){for(const y of[-1,1]){const a=[V(x*.12,y*.05,-.10),V(x*.62,y*.24,.36),V(x*.62,y*.24,.52),V(x*.12,y*.05,.52)];const n=V(-y*.30*x,.95,0).multiplyScalar(.012);const p=a.map(q=>q.clone().add(n)),m=a.map(q=>q.clone().sub(n));S.quad(K.hull,...p);S.quad(K.hull,...m.reverse());S.quad(K.accent,p[1],p[2],m[1],m[2]);S.cyl(K.metal,V(x*.62,y*.24,-.25),V(x*.62,y*.24,.55),.016,.022,8);}S.cyl(K.metal,V(x*.09,.0,.55),V(x*.09,.0,.76),.06,.075,14,false);S.cyl(K.engine,V(x*.09,0,.60),V(x*.09,0,.61),.058,.058,14);}
  S.box(K.window,M([0,.075,-.42],[.10,0,0]),.055,.03,.20,.5);return S.parts();}
export function ringYard(R0=60,seed=3){const S=new Soup(),R=rng(seed);const N=60;const at=(a,r,y)=>V(Math.cos(a)*r,y,Math.sin(a)*r);
  for(let i=0;i<N;i++){const a0=i/N*6.28318,a1=(i+1)/N*6.28318;const done=!((i>9&&i<17)||(i>38&&i<43));
    for(const[r,y]of[[R0-2.2,-1.5],[R0+2.2,-1.5],[R0-2.2,1.5],[R0+2.2,1.5]]){S.beam(K.metal,at(a0,r,y),at(a1,r,y),.16);}
    for(const y of[-1.5,1.5]){S.beam(K.metal,at(a0,R0-2.2,y),at(a1,R0+2.2,y),.09);S.beam(K.metal,at(a0,R0-2.2,y),at(a0,R0+2.2,y),.12);}for(const r of[R0-2.2,R0+2.2]){S.beam(K.metal,at(a0,r,-1.5),at(a1,r,1.5),.09);S.beam(K.metal,at(a0,r,-1.5),at(a0,r,1.5),.12);}
    if(done){const h=1.75,w=2.45;const o=.0;const q=[[at(a0,R0+w,-h),at(a0,R0+w,h),at(a1,R0+w,h),at(a1,R0+w,-h)],[at(a0,R0-w,h),at(a0,R0-w,-h),at(a1,R0-w,-h),at(a1,R0-w,h)],[at(a0,R0+w,h),at(a0,R0-w,h),at(a1,R0-w,h),at(a1,R0+w,h)],[at(a0,R0-w,-h),at(a0,R0+w,-h),at(a1,R0+w,-h),at(a1,R0-w,-h)]];q.forEach((f,j)=>greeble(S,R,f,{max:4.2,min:1.05,tall:.15,plate:1,k:i%6===0&&j<2?K.accent:K.hull}));
      if(i%2)S.box(K.window,new THREE.Matrix4().compose(at((a0+a1)/2,R0-w-.05,0),new THREE.Quaternion().setFromAxisAngle(V(0,1,0),-(a0+a1)/2),V(1,1,1)),.12,.5,3.6);}
    else if(R()<.8){const a=lerp(a0,a1,.5);S.beam(K.metal,at(a,R0,1.5),at(a,R0+lerp(-6,6,R()),lerp(4,8,R())),.14);}}
  for(let i=0;i<6;i++){const a=i/6*6.28318+.2;const A=at(a,5,0),B=at(a,R0-2.3,0);const t=V(-Math.sin(a),0,Math.cos(a));for(const[u,v]of[[-.7,-.7],[.7,-.7],[.7,.7],[-.7,.7]]){const o=t.clone().multiplyScalar(u).add(V(0,v,0));S.beam(K.metal,A.clone().add(o),B.clone().add(o),.12);}for(let k=0;k<22;k++){const p=A.clone().lerp(B,k/22),q=A.clone().lerp(B,(k+1)/22);for(const v of[-.7,.7])S.beam(K.metal,p.clone().addScaledVector(t,-.7).add(V(0,v,0)),q.clone().addScaledVector(t,.7).add(V(0,v,0)),.07);for(const u of[-.7,.7])S.beam(K.metal,p.clone().addScaledVector(t,u).add(V(0,-.7,0)),q.clone().addScaledVector(t,u).add(V(0,.7,0)),.07);}S.cyl(K.hull,A,B,.32,.32,12);}
  hull(S,R,[[-9,.8,.8,.8,.3],[-8,2.6,2.6,2.6,1],[-3,3.2,3.2,3.2,1.2],[3,5.2,5.2,5.2,2.0],[5,5.2,5.2,5.2,2.0],[8,2.4,2.4,2.4,1],[14,.9,.9,.9,.3]].map(a=>a),{max:3.0,min:.8,tall:.24,plate:1});return S.parts().map(p=>p);}
export function wreck(seed,L=6){const S=new Soup(),R=rng(seed);const hw=1+R()*1.6,ht=.3+R()*.9;const n=5;const st=[];for(let i=0;i<=n;i++){const u=i/n;st.push([lerp(-L/2,L/2,u),hw*(.6+.5*R()),ht*(.6+.6*R()),ht*(.6+.6*R()),.15+.2*R()]);}hull(S,R,st,{max:1.0,tall:.4,dens:2});
  for(let i=0;i<46;i++){const e=R()<.5?-1:1;const a=V((R()-.5)*hw*1.8,(R()-.5)*ht*1.8,e*L/2);S.beam(R()<.5?K.metal:K.burnt,a,a.clone().add(V((R()-.5)*1.2,(R()-.5)*1.2,e*R()*2.2)),.03+.07*R());}
  for(const p of S.parts());for(const k in S.b){const a=S.b[k];for(let i=0;i<a.length;i+=3){const z=a[i+2],t=Math.max(0,Math.abs(z)/(L/2)-.62)/.38;if(t>0){const j=(q)=>{const s=Math.sin(a[i]*12.9*q+a[i+1]*78.2+a[i+2]*37.7*q)*43758.5;return s-Math.floor(s)-.5;};a[i]+=j(1)*t*.10;a[i+1]+=j(2)*t*.10;a[i+2]+=j(3)*t*.16;}}}return S.parts();}
// a ship torn in two: keep one side of a ragged cut, then hang bent frames and conduits out of the wound
function torn(parts,side,z0,seed){const R=rng(seed),out=[],S=new Soup();for(const{g,k}of parts){const a=g.attributes.position.array,o=[];for(let i=0;i<a.length;i+=9){const x=(a[i]+a[i+3]+a[i+6])/3,y=(a[i+1]+a[i+4]+a[i+7])/3,z=(a[i+2]+a[i+5]+a[i+8])/3;const cut=z0+1.1*Math.sin(x*1.7+seed)+.8*Math.sin(y*2.9+x*3.1)+.5*Math.sin(x*7+y*5);if(k!==K.window&&(z-cut)*side>0)for(let j=0;j<9;j++)o.push(a[i+j]);}if(o.length){const q=new THREE.BufferGeometry();q.setAttribute('position',new THREE.BufferAttribute(new Float32Array(o),3));q.computeVertexNormals();out.push({g:q,k:k===K.engine||k===K.rail?K.black:k});}}
  for(let i=0;i<150;i++){const a=R()*6.283,rr=Math.sqrt(R());let p=V(Math.cos(a)*rr*2.1,Math.sin(a)*rr*1.35,z0+side*1.2);const d=V((R()-.5)*.8,(R()-.5)*.8,-side*(1+R()));const n=2+Math.floor(R()*3);for(let j=0;j<n;j++){const q=p.clone().addScaledVector(d,.35+.55*R());S.beam(R()<.7?K.metal:K.burnt,p,q,.02+.05*R());p=q;d.add(V((R()-.5)*1.3,(R()-.5)*1.3,(R()-.5)*.6));}}
  for(let i=0;i<9;i++){const y=lerp(-1.3,1.3,i/8);S.box(K.burnt,M([(R()-.5)*.6,y,z0-side*(R()*.9-.2)],[0,(R()-.5)*.2,(R()-.5)*.05]),3.6*(.6+.4*R()),.05,2.0);}for(let i=0;i<6;i++)S.box(K.burnt,M([lerp(-1.8,1.8,i/5),(R()-.5)*.4,z0-side*(R()*.8-.2)]),.05,2.6*(.6+.4*R()),1.8);
  return out.concat(S.parts());}
const cache={};
export function fleetKit(names){const key=names.join();if(cache[key])return cache[key];const t0=performance.now();const mk={cruiser,raider,fighter,ringYard,wreck0:()=>wreck(21,7),wreck1:()=>wreck(22,4.5),wreck2:()=>wreck(23,10),stern:()=>torn(cruiser(5),1,.5,3),bow:()=>torn(cruiser(5),-1,-3.2,8),raiderTorn:()=>torn(raider(11),1,-1,12)};const k=packBVH(names.map(n=>buildBVH(mk[n]())));k.names=names;console.log('fleet',k.tris,Math.round(performance.now()-t0)+'ms');return cache[key]=k;}
export function fleetUniforms(kit,n){return{...kit.uniforms,fM:{value:[...Array(n)].map(()=>new THREE.Matrix4())},fI:{value:[...Array(n)].map(()=>new THREE.Matrix4())},fV:{value:[...Array(n)].map(()=>new THREE.Vector3())},fA:{value:[...Array(n)].map(()=>new THREE.Vector4(0,0,1,0))},fN:{value:0},fL:{value:[...Array(6)].map(()=>new THREE.Vector4(0,0,0,0))},fLc:{value:[...Array(6)].map(()=>new THREE.Vector3(1,.5,.2))},fSun:{value:new THREE.Vector3(1,1,1)},fSh:{value:new THREE.Vector4(0,-1,0,0)},fShC:{value:new THREE.Vector3(.1,.15,.25)}};}
// set instance i: mesh index, matrix, travel over stratum, faction 0/1, engine power
export function setShip(U,i,mesh,m,{vel=null,fac=0,power=1}={}){U.fI.value[i].copy(m);U.fM.value[i].copy(m).invert();const s=new THREE.Vector3().setFromMatrixColumn(m,0).length();U.fA.value[i].set(mesh,fac,power,s);vel?U.fV.value[i].copy(vel):U.fV.value[i].set(0,0,0);}
export function fleetGLSL(kit,n){const f=v=>v.map(x=>x.toFixed(4)).join(',');const m=kit.names.length;return /*glsl*/`
  uniform mat4 fM[${n}],fI[${n}];uniform vec3 fV[${n}];uniform vec4 fA[${n}];uniform int fN;uniform vec4 fL[6];uniform vec3 fLc[6];uniform vec3 fSun,fShC;uniform vec4 fSh; // fA: mesh, faction, engine power, scale
  const vec3 FA_[${m}]=vec3[${m}](${kit.boxes.map(b=>`vec3(${f(b.slice(0,3))})`).join(',')});const vec3 FB_[${m}]=vec3[${m}](${kit.boxes.map(b=>`vec3(${f(b.slice(3))})`).join(',')});const int FR_[${m}]=int[${m}](${kit.roots.join(',')});
  struct FHit{float t;int tri;vec2 bc;int i;};
  bool traceFleet(vec3 ro,vec3 rd,float dt,bool any,inout FHit h){bool r=false;for(int i=0;i<${n};i++){if(i>=fN)break;int m=int(fA[i].x);float s=fA[i].w;vec3 o=(fM[i]*vec4(ro-fV[i]*dt,1.)).xyz,d=mat3(fM[i])*rd*s;vec3 iv=1./mix(d,vec3(1e-7),lessThan(abs(d),vec3(1e-7)));float tm=h.t/s;if(!boxHit(o,iv,FA_[m],FB_[m],tm))continue;if(bvh(FR_[m],o,d,any,tm,h.tri,h.bc)){h.t=tm*s;h.i=i;r=true;if(any)return true;}}return r;}
  float occFleet(vec3 p,vec3 d,float tm,float dt){FHit h;h.t=tm;return traceFleet(p,d,dt,true,h)?0.:1.;}
  struct FS{vec3 p,n,g,base,emi;float rough,metal;};
  FS fleetSurf(FHit h,vec3 ro,vec3 rd,float dt){FS s;vec3 N,G;int k=triInfo(h.tri,h.bc,N,G);s.p=ro+rd*h.t;vec3 q=(fM[h.i]*vec4(s.p-fV[h.i]*dt,1.)).xyz;float fac=fA[h.i].y;float px=h.t/fA[h.i].w*.0008;
    vec3 a=abs(G);vec2 uv=a.y>max(a.x,a.z)*.8?q.xz:a.x>a.z?q.zy:q.xy;s.emi=vec3(0);s.metal=.25;s.rough=.48;bool yard=dot(q.xz,q.xz)>900.;if(yard)uv=vec2(atan(q.z,q.x)*60.,a.y>.6?length(q.xz):q.y)*vec2(.20,.34);
    vec2 c=uv*vec2(2.3,3.1);c.x+=h31(vec3(floor(c.y),1.,float(k)))*.6;vec2 e=abs(fract(c)-.5);float ln=max(smoothstep(.5-.02-px*3.,.5,e.x),smoothstep(.5-.03-px*4.,.5,e.y))*clamp(.02/px,0.,1.);float pan=h31(vec3(floor(c),3.));float gr=fbm3(q*1.7,4),st=vn3(vec3(q.x*7.,q.y*1.2,q.z*7.));
    vec3 hull=fac<.5?vec3(.50,.485,.46):vec3(.085,.092,.105);if(k==1)hull*=fac<.5?.42:.6;if(k==2)hull=fac<.5?vec3(.62,.15,.030):vec3(.16,.02,.02);
    s.base=hull*(yard?.90+.12*pan:.78+.30*pan)*(.62+.62*gr)*(1.-.5*ln)*(1.-.30*smoothstep(.55,.9,st));s.rough=.40+.22*gr;
    if(k<=2){float sd=1.-smoothstep(.45,.6,a.z);if(a.y<.55&&sd>.5){vec2 w=q.zy*vec2(7.,8.5);vec2 id=floor(w),f=fract(w);float cl=smoothstep(.54,.62,vn3(vec3(id*vec2(.16,.33),float(h.i)*3.+sign(q.x))));float on=step(.42,h31(vec3(id,5.)))*cl*step(.5,h31(vec3(id.y,2.,3.)));float in_=smoothstep(.22,.26,f.x)*smoothstep(.74,.70,f.x)*smoothstep(.36,.42,f.y)*smoothstep(.70,.64,f.y);s.emi+=(fac<.5?vec3(1.,.66,.34):vec3(.55,.80,1.))*on*mix(in_,.10,clamp(px*9.,0.,1.))*4.5*(.4+h31(vec3(id,9.)));}}
    if(k==3)s.emi=(fac<.5?vec3(1.,.70,.40):vec3(.5,.75,1.))*4.*(.7+.5*vn3(q*9.));
    if(k==4)s.emi=(fac<.5?vec3(1.,.50,.20):vec3(.30,.62,1.))*36.*fA[h.i].z;
    if(k==5){s.base=vec3(.36,.35,.34)*(.7+.5*gr);s.metal=.9;s.rough=.34;}
    if(k==6)s.base=vec3(.008);
    if(k==7)s.emi=(fac<.5?vec3(1.,.36,.08):vec3(.35,.6,1.))*(1.2+10.*max(fA[h.i].z-1.,0.));
    if(k==8){s.base=vec3(.02);s.emi=vec3(1.,.25,.05)*.5*smoothstep(.55,.9,gr);}
    N=normalize(mat3(fI[h.i])*N);G=normalize(mat3(fI[h.i])*G);if(dot(G,rd)>0.){G=-G;N=-N;}N=normalize(N+(vec3(pan,h31(vec3(floor(c),5.)),h31(vec3(floor(c),6.)))-.5)*.05);if(dot(N,rd)>-.01)N=normalize(N-rd*(dot(N,rd)+.02));s.n=N;s.g=G;return s;}
  // planet shine: fSh.xyz = direction towards planet, w = cosine of its angular radius
  vec3 fEnv(vec3 d){float m=dot(d,fSh.xyz);return fShC*smoothstep(fSh.w-.08,fSh.w+.12,m)+vec3(.0016,.0018,.0026);}
  vec3 fLite(FHit h,vec3 o,vec3 d,float dt,vec3 S){FS s=fleetSurf(h,o,d,dt);vec3 c=s.emi+s.base*(fSun*max(dot(s.n,S),0.)*.35+fEnv(s.n)*.8);for(int i=0;i<6;i++)if(fLc[i].x>0.){vec3 l=fL[i].xyz-s.p;float D=dot(l,l)+fL[i].w*fL[i].w;c+=s.base*fLc[i]*max(dot(s.n,l/sqrt(D)),0.)/D*.3183;}return c;}
  vec3 fTr(vec3 o,vec3 d,float cap,float dt,vec3 S){FHit h;h.t=1e5;return traceFleet(o,d,dt,false,h)?min(fLite(h,o,d,dt,S),vec3(cap)):fEnv(d);}
  vec3 fleetShade(FHit h,vec3 ro,vec3 rd,float dt,vec3 S,out vec3 pos){FS s=fleetSurf(h,ro,rd,dt);pos=s.p;vec3 V=-rd,o=s.p+s.g*(2e-4+h.t*2e-6);float nv=max(dot(s.n,V),1e-3);vec3 F0=mix(vec3(.04),s.base,s.metal);float al=max(s.rough*s.rough,.01),a2=al*al;vec3 kd=s.base*(1.-s.metal);vec3 c=s.emi;
    #define FBR(l,E) {float nl=dot(s.n,l);if(nl>0.&&dot(s.g,l)>0.){vec3 H=normalize(l+V);float nh=max(dot(s.n,H),0.);float D=a2/(3.14159*pow(nh*nh*(a2-1.)+1.,2.));vec3 F=F0+(1.-F0)*schlick(max(dot(V,H),0.));c+=(E)*nl*(kd*.3183+F*min(D,40.)*.25/max(mix(nl*nv,.5*(nl+nv),al),.03));}}
    vec3 l=normalize(S+(vec3(rnd(),rnd(),rnd())-.5)*.010);if(dot(s.n,l)>0.&&occFleet(o,l,1e5,dt)>.5)FBR(l,fSun)
    int j=int(rnd()*6.);if(fLc[j].x>0.){vec3 q=fL[j].xyz+(vec3(rnd(),rnd(),rnd())-.5)*fL[j].w-o;float d2=dot(q,q)+fL[j].w*fL[j].w*.3;q=normalize(q);if(dot(s.n,q)>0.&&occFleet(o,q,sqrt(d2),dt)>.5){vec3 E_=fLc[j]*6./d2;FBR(q,E_)}}
    vec3 d=cosDir(s.n);if(dot(d,s.g)>0.)c+=kd*fTr(o,d,3.,dt,S);
    vec3 H=ggxH(s.n,V,al);d=reflect(rd,H);if(dot(d,s.g)>0.)c+=(F0+(1.-F0)*schlick(max(dot(V,H),0.))*(1.-s.rough*.7))*g1(max(dot(s.n,d),0.),al)*fTr(o,d,6.,dt,S);return c;}
`;}
