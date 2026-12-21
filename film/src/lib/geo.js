// Small surface-modelling kit: lofts, cambered airfoils, blades, plates.
import * as THREE from 'three';
import { lerp } from './util.js';
export function loft(rows,closed=true,capA=false,capB=false){
  const m=rows[0].length,P=[],I=[];rows.forEach(r=>r.forEach(p=>P.push(p[0],p[1],p[2])));
  for(let i=0;i<rows.length-1;i++)for(let j=0;j<(closed?m:m-1);j++){const a=i*m+j,b=i*m+(j+1)%m,c=a+m,d=b+m;I.push(a,c,b,b,c,d);}
  const cap=(row,rev)=>{const o=P.length/3;let x=0,y=0,z=0;row.forEach(p=>{P.push(...p);x+=p[0];y+=p[1];z+=p[2];});P.push(x/m,y/m,z/m);for(let j=0;j<m;j++)rev?I.push(o+m,o+j,o+(j+1)%m):I.push(o+m,o+(j+1)%m,o+j);};
  if(capA)cap(rows[0],false);if(capB)cap(rows[rows.length-1],true);
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(new Float32Array(P),3));g.setIndex(I);g.computeVertexNormals();return g;}
export const flip=g=>{const a=g.index.array;for(let i=0;i<a.length;i+=3){const t=a[i];a[i]=a[i+1];a[i+1]=t;}g.computeVertexNormals();return g;};
export const mirror=g=>{const q=g.clone();const p=q.attributes.position.array;for(let i=0;i<p.length;i+=3)p[i]*=-1;if(!q.index){q.computeVertexNormals();const n=q.attributes.position.count;const a=q.attributes.position.array;for(let i=0;i<n;i+=3)for(let c=0;c<3;c++){const t=a[i*3+c];a[i*3+c]=a[i*3+3+c];a[i*3+3+c]=t;}q.computeVertexNormals();return q;}return flip(q);};
// Catmull-Rom over rows [u, ...values]
export const cr=(K,t)=>{let i=0;while(i<K.length-2&&t>K[i+1][0])i++;const d=K[i+1][0]-K[i][0];const u=Math.min(1,Math.max(0,(t-K[i][0])/d));const o=[t];for(let c=1;c<K[0].length;c++){const p1=K[i][c],p2=K[i+1][c];const a=K[Math.max(0,i-1)],b=K[Math.min(K.length-1,i+2)];const m1=i>0?(p2-a[c])/(K[i+1][0]-a[0])*d:(p2-p1),m2=i<K.length-2?(b[c]-p1)/(b[0]-K[i][0])*d:(p2-p1);const u2=u*u,u3=u2*u;o.push((2*u3-3*u2+1)*p1+(u3-2*u2+u)*m1+(-2*u3+3*u2)*p2+(u3-u2)*m2);}return o;};
// closed superellipse ring
export const ring=(n,cx,hw,yt,yb,e,z,f)=>{const r=[],cy=(yt+yb)/2,hh=(yt-yb)/2;for(let j=0;j<n;j++){const a=j/n*2*Math.PI,c=Math.cos(a),s=Math.sin(a);let p=[cx+Math.sign(c)*Math.pow(Math.abs(c),2/e)*hw,cy+Math.sign(s)*Math.pow(Math.abs(s),2/e)*hh,z];r.push(f?f(p,a):p);}return r;};
// airfoil section between leading edge A and trailing edge B in the (z,y) plane, with camber and thickness
export function foil(x,A,B,{th=.1,camber=.08,m=26,blunt=.012}={}){
  const dz=B[0]-A[0],dy=B[1]-A[1],c=Math.hypot(dz,dy),tz=dz/c,ty=dy/c;const r=[];
  for(let k=0;k<m;k++){const a=k/m*2*Math.PI,u=.5-.5*Math.cos(a),s=a<Math.PI?1:-1;const t=th*5*(.2969*Math.sqrt(u)-.126*u-.3516*u*u+.2843*u*u*u-.1036*u*u*u*u)+blunt*u;const cam=-camber*4*u*(1-u);const v=(cam+s*t*.5*2*.5)*c;r.push([x,A[1]+ty*u*c+tz*v,A[0]+tz*u*c-ty*v]);}
  return r;}
// flat plate from an outline [[z,y],...] with thickness and optional sideways bend
export function plate(outline,x,th,bend=()=>0){
  const s=new THREE.Shape(outline.map(p=>new THREE.Vector2(p[0],p[1])));const g=new THREE.ExtrudeGeometry(s,{depth:th,bevelEnabled:true,bevelSize:th*.35,bevelThickness:th*.35,bevelSegments:2,curveSegments:8,steps:1});
  let q=g;const p=q.attributes.position;for(let i=0;i<p.count;i++){const z=p.getX(i),y=p.getY(i),d=p.getZ(i);p.setXYZ(i,x+d-th/2+bend(z,y),y,z);}
  const a=p.array;for(let i=0;i<p.count;i+=3)for(let c=0;c<3;c++){const t=a[i*3+c];a[i*3+c]=a[i*3+3+c];a[i*3+3+c]=t;}
  q.deleteAttribute('uv');q.computeVertexNormals();return q;}
// streamlined strut
export function strut(a,b,chord,th,n=2,m=16){const A=new THREE.Vector3(...a),B=new THREE.Vector3(...b),d=B.clone().sub(A).normalize();const fz=new THREE.Vector3(0,0,1).addScaledVector(d,-d.z).normalize(),fy=new THREE.Vector3().crossVectors(d,fz).normalize();const rows=[];for(let i=0;i<=n;i++){const p=A.clone().lerp(B,i/n);const r=[];for(let k=0;k<m;k++){const q=k/m*2*Math.PI,u=Math.cos(q),v=Math.sin(q)*(.75+.35*-u)*.9;r.push(p.clone().addScaledVector(fz,u*chord/2).addScaledVector(fy,v*th/2).toArray());}rows.push(r);}return loft(rows,true,true,true);}
export function smoothOutline(pts,n=6){const c=new THREE.CatmullRomCurve3(pts.map(p=>new THREE.Vector3(p[0],p[1],0)),true,'catmullrom',.4);return c.getPoints(pts.length*n).slice(0,-1).map(p=>[p.x,p.y]);}
export { lerp };
