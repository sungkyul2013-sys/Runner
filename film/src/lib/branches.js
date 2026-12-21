// Tapering organic tube trees merged into one buffer. attrs: position, normal, aS (arc length from soma), aR (radius), aId
import * as THREE from 'three';
export class Tubes{
  constructor(seg=8){this.seg=seg;this.P=[];this.N=[];this.S=[];this.I=[];}
  // pts: array of THREE.Vector3, rad: fn(u)->radius, s0: start arc length
  add(pts,rad,s0=0,id=0,samples=0){
    const c=new THREE.CatmullRomCurve3(pts,false,'centripetal');const L=c.getLength();const n=samples||Math.max(6,Math.min(90,Math.round(L*7)));
    const q=[];for(let i=0;i<=n;i++)q.push(c.getPoint(i/n));let up=new THREE.Vector3(.3,1,.2).normalize();const T=new THREE.Vector3(),B=new THREE.Vector3(),M=new THREE.Vector3();
    const base=this.P.length/3,seg=this.seg;let s=s0;
    for(let i=0;i<=n;i++){T.subVectors(q[Math.min(n,i+1)],q[Math.max(0,i-1)]).normalize();B.crossVectors(T,up).normalize();up=M.crossVectors(B,T).normalize().clone();if(i)s+=q[i].distanceTo(q[i-1]);
      const r=rad(i/n);for(let k=0;k<seg;k++){const a=k/seg*6.28318,x=Math.cos(a),y=Math.sin(a);const nx=B.x*x+up.x*y,ny=B.y*x+up.y*y,nz=B.z*x+up.z*y;this.P.push(q[i].x+nx*r,q[i].y+ny*r,q[i].z+nz*r);this.N.push(nx,ny,nz);this.S.push(s,r,id,0);}}
    for(let i=0;i<n;i++)for(let k=0;k<seg;k++){const a=base+i*seg+k,b=base+i*seg+(k+1)%seg;this.I.push(a,b,a+seg,b,b+seg,a+seg);}
    return {L,s,end:q[n],curve:c};
  }
  build(){const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(new Float32Array(this.P),3));g.setAttribute('normal',new THREE.BufferAttribute(new Float32Array(this.N),3));g.setAttribute('aS',new THREE.BufferAttribute(new Float32Array(this.S),4));g.setIndex(this.I);return g;}
}
