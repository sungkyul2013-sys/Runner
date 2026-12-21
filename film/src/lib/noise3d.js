// Tileable 3D noise volume: R = perlin-worley, G/B/A = worley fbm at rising frequency. Shared by clouds and explosions.
import * as THREE from 'three';
let tex=null;
export async function noise3D(N=80){
  if(tex)return tex;const url=`/cache/noise3d_${N}.bin`;let d=null;
  try{const r=await fetch(url);if(r.ok){const b=new Uint8Array(await r.arrayBuffer());if(b.length===N*N*N*4)d=b;}}catch(e){}
  if(!d){d=new Uint8Array(N*N*N*4);
    const h=(x,y,z,s)=>{let n=Math.imul(x,374761393)^Math.imul(y,668265263)^Math.imul(z,2147483647)^Math.imul(s,1274126177);n=Math.imul(n^(n>>>13),1274126177);n^=n>>>16;return (n>>>0)/4294967296;};
    const worley=(f,s)=>{const P=new Float32Array(f*f*f*3);for(let z=0,i=0;z<f;z++)for(let y=0;y<f;y++)for(let x=0;x<f;x++,i+=3){P[i]=h(x,y,z,s);P[i+1]=h(x,y,z,s+1);P[i+2]=h(x,y,z,s+2);}
      return(u,v,w)=>{const X=u*f,Y=v*f,Z=w*f,a=Math.floor(X),b=Math.floor(Y),c=Math.floor(Z);let m=9;for(let k=-1;k<2;k++)for(let j=-1;j<2;j++)for(let i=-1;i<2;i++){const q=(((c+k+f)%f)*f*f+((b+j+f)%f)*f+((a+i+f)%f))*3;const dx=a+i+P[q]-X,dy=b+j+P[q+1]-Y,dz=c+k+P[q+2]-Z;const D=dx*dx+dy*dy+dz*dz;if(D<m)m=D;}return 1-Math.min(1,Math.sqrt(m));};};
    const value=(f,s)=>(u,v,w)=>{const X=u*f,Y=v*f,Z=w*f,a=Math.floor(X),b=Math.floor(Y),c=Math.floor(Z);const q=t=>t*t*t*(t*(6*t-15)+10);const x=q(X-a),y=q(Y-b),z=q(Z-c);const g=(i,j,k)=>h((a+i)%f,(b+j)%f,(c+k)%f,s);const L=(p,r,t)=>p+(r-p)*t;
      return L(L(L(g(0,0,0),g(1,0,0),x),L(g(0,1,0),g(1,1,0),x),y),L(L(g(0,0,1),g(1,0,1),x),L(g(0,1,1),g(1,1,1),x),y),z);};
    const V=[4,8,16,32].map((f,i)=>value(f,i*7+1)),W=[4,8,16,32].map((f,i)=>worley(f,i*11+3));
    for(let z=0,i=0;z<N;z++)for(let y=0;y<N;y++)for(let x=0;x<N;x++,i+=4){const u=x/N,v=y/N,w=z/N;const p=V[0](u,v,w)*.52+V[1](u,v,w)*.26+V[2](u,v,w)*.14+V[3](u,v,w)*.08;const a=W[0](u,v,w),b=W[1](u,v,w),c=W[2](u,v,w),e=W[3](u,v,w);
      const wf=a*.625+b*.25+c*.125;const pw=Math.min(1,Math.max(0,(p-(1-wf)*.62)/(1-(1-wf)*.62)*1.15));d[i]=pw*255;d[i+1]=wf*255;d[i+2]=(b*.625+c*.25+e*.125)*255;d[i+3]=p*255;}
    await fetch(url,{method:'POST',body:d});}
  tex=new THREE.Data3DTexture(d,N,N,N);tex.format=THREE.RGBAFormat;tex.type=THREE.UnsignedByteType;tex.minFilter=tex.magFilter=THREE.LinearFilter;tex.wrapS=tex.wrapT=tex.wrapR=THREE.RepeatWrapping;tex.unpackAlignment=1;tex.needsUpdate=true;return tex;}
