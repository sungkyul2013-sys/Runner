// Ray tracing kit: SAH BVH built in JS, packed in two float textures, traversed in GLSL.
import * as THREE from 'three';
const oct=(x,y,z)=>{const s=Math.abs(x)+Math.abs(y)+Math.abs(z)||1;let a=x/s,b=y/s;if(z<0){const t=(1-Math.abs(b))*(a>=0?1:-1);b=(1-Math.abs(a))*(b>=0?1:-1);a=t;}return Math.round((a*.5+.5)*4095)*4096+Math.round((b*.5+.5)*4095);};
export function buildBVH(parts){ // parts: {g, m?, k:material id}
  let N=0;const gs=parts.map(p=>{let g=p.g;if(!g.attributes.normal)g.computeVertexNormals();if(g.index)g=g.toNonIndexed();N+=g.attributes.position.count/3;return{g,m:p.m,k:p.k};});
  const V=new Float32Array(N*9),O=new Float64Array(N*3),K=new Float32Array(N);const v=new THREE.Vector3(),nm=new THREE.Matrix3();let t=0;
  for(const{g,m,k}of gs){const p=g.attributes.position,q=g.attributes.normal;let fl=false;if(m){nm.getNormalMatrix(m);fl=m.determinant()<0;}for(let i=0;i<p.count;i+=3,t++){for(let j=0;j<3;j++){v.fromBufferAttribute(p,i+j);if(m)v.applyMatrix4(m);V[t*9+j*3]=v.x;V[t*9+j*3+1]=v.y;V[t*9+j*3+2]=v.z;v.fromBufferAttribute(q,i+j);if(m)v.applyMatrix3(nm).normalize();O[t*3+j]=oct(v.x,v.y,v.z);}K[t]=k;}}
  const lo=new Float32Array(N*3),hi=new Float32Array(N*3),ce=new Float32Array(N*3);let bad=0;
  for(let i=0;i<N;i++)for(let c=0;c<3;c++){const a=V[i*9+c],b=V[i*9+3+c],d=V[i*9+6+c];lo[i*3+c]=Math.min(a,b,d);hi[i*3+c]=Math.max(a,b,d);ce[i*3+c]=(lo[i*3+c]+hi[i*3+c])/2;}
  const id=new Uint32Array(N);for(let i=0;i<N;i++)id[i]=i;const nodes=[];const B=14;
  const bounds=(s,e)=>{const b=[1e9,1e9,1e9,-1e9,-1e9,-1e9];for(let i=s;i<e;i++){const q=id[i]*3;for(let c=0;c<3;c++){if(lo[q+c]<b[c])b[c]=lo[q+c];if(hi[q+c]>b[3+c])b[3+c]=hi[q+c];}}return b;};
  const area=b=>{const x=b[3]-b[0],y=b[4]-b[1],z=b[5]-b[2];return x<0?0:x*y+y*z+z*x;};
  const split=(s,e,bb)=>{const n=e-s;if(n<=3)return-1;const cb=[1e9,1e9,1e9,-1e9,-1e9,-1e9];for(let i=s;i<e;i++){const q=id[i]*3;for(let c=0;c<3;c++){if(ce[q+c]<cb[c])cb[c]=ce[q+c];if(ce[q+c]>cb[3+c])cb[3+c]=ce[q+c];}}
    let best=n<=7?n*area(bb):1e30,ba=-1,bs=0;for(let c=0;c<3;c++){const w=cb[3+c]-cb[c];if(w<1e-9)continue;const cnt=new Int32Array(B),bx=[...Array(B)].map(()=>[1e9,1e9,1e9,-1e9,-1e9,-1e9]);const sc=B/w;for(let i=s;i<e;i++){const q=id[i]*3;const b=Math.min(B-1,(ce[q+c]-cb[c])*sc|0);cnt[b]++;const X=bx[b];for(let d=0;d<3;d++){if(lo[q+d]<X[d])X[d]=lo[q+d];if(hi[q+d]>X[3+d])X[3+d]=hi[q+d];}}
      const La=[],Lc=[];let a=[1e9,1e9,1e9,-1e9,-1e9,-1e9],k=0;const mg=(a,b)=>{for(let d=0;d<3;d++){a[d]=Math.min(a[d],b[d]);a[3+d]=Math.max(a[3+d],b[3+d]);}};for(let i=0;i<B-1;i++){mg(a,bx[i]);k+=cnt[i];La.push(area(a));Lc.push(k);}a=[1e9,1e9,1e9,-1e9,-1e9,-1e9];k=0;for(let i=B-1;i>0;i--){mg(a,bx[i]);k+=cnt[i];if(!k||!Lc[i-1])continue;const cost=La[i-1]*Lc[i-1]+area(a)*k+.7*area(bb);if(cost<best){best=cost;ba=c;bs=cb[c]+i/sc;}}}
    if(ba<0)return n>7?((s+e)>>1):-1;let i=s,j=e-1;while(i<=j){if(ce[id[i]*3+ba]<bs)i++;else{const t=id[i];id[i]=id[j];id[j]=t;j--;}}return i===s||i===e?(s+e)>>1:i;};
  const rec=(s,e,bb)=>{const m=split(s,e,bb);if(m<0)return-(s*8+(e-s));const n=nodes.length;nodes.push(null);const a=bounds(s,m),b=bounds(m,e);const l=rec(s,m,a),r=rec(m,e,b);nodes[n]=[a,b,l,r];return n;};
  const bb=bounds(0,N);let root=rec(0,N,bb);if(root<0){nodes.push([bb,bb,root,root]);root=0;}
  const T=new Float32Array(N*16);for(let i=0;i<N;i++){const q=id[i];for(let j=0;j<3;j++){for(let c=0;c<3;c++)T[i*16+j*4+c]=V[q*9+j*3+c];T[i*16+j*4+3]=O[q*3+j];}T[i*16+12]=K[q];}
  return{N,T,nodes,bb};}
export function packBVH(list){ // several meshes -> one texture pair
  let nn=0,nt=0;const roots=[];for(const b of list){roots.push(nn);b.o=nt;b.on=nn;nn+=b.nodes.length;nt+=b.N;}
  const W=2048,hN=Math.ceil(nn*4/W),hT=Math.ceil(nt*4/W);const A=new Float32Array(W*hN*4),T=new Float32Array(W*hT*4);
  for(const b of list){T.set(b.T,b.o*16);const ref=r=>r>=0?r+b.on:-((((-r)>>3)+b.o)*8+((-r)&7));b.nodes.forEach((n,i)=>{const q=(b.on+i)*16;for(let c=0;c<3;c++){A[q+c]=n[0][c];A[q+4+c]=n[0][3+c];A[q+8+c]=n[1][c];A[q+12+c]=n[1][3+c];}A[q+3]=ref(n[2]);A[q+7]=ref(n[3]);});}
  const tx=(d,h)=>{const t=new THREE.DataTexture(d,W,h,THREE.RGBAFormat,THREE.FloatType);t.minFilter=t.magFilter=THREE.NearestFilter;t.needsUpdate=true;return t;};
  return{uniforms:{bN:{value:tx(A,hN)},bT:{value:tx(T,hT)}},roots,boxes:list.map(b=>b.bb),tris:nt};}
export const RT_GLSL=/*glsl*/`
  uniform highp sampler2D bN,bT;
  #define NF(i) texelFetch(bN,ivec2((i)&2047,(i)>>11),0)
  #define TF(i) texelFetch(bT,ivec2((i)&2047,(i)>>11),0)
  bool boxHit(vec3 o,vec3 iv,vec3 a,vec3 b,float tm){vec3 p=(a-o)*iv,q=(b-o)*iv;vec3 n=min(p,q),f=max(p,q);float N=max(max(n.x,n.y),n.z),F=min(min(f.x,f.y),f.z);return F>=max(N,0.)&&N<tm;}
  // closest hit (any=false) or first hit (any=true)
  bool bvh(int root,vec3 o,vec3 d,bool any,inout float tm,inout int tri,inout vec2 bc){
    d=mix(d,vec3(1e-7),lessThan(abs(d),vec3(1e-7)));vec3 iv=1./d;int st[28];int sp=0,n=root;bool h=false;
    for(int it=0;it<600;it++){
      if(n>=0){int q=n*4;vec4 a=NF(q),b=NF(q+1);vec3 c=NF(q+2).xyz,e=NF(q+3).xyz;
        vec3 u=(a.xyz-o)*iv,v=(b.xyz-o)*iv,w=(c-o)*iv,x=(e-o)*iv;vec3 mn=min(u,v),mx=max(u,v),wn=min(w,x),wx=max(w,x);
        float n0=max(max(mn.x,mn.y),max(mn.z,0.)),f0=min(min(mx.x,mx.y),min(mx.z,tm)),n1=max(max(wn.x,wn.y),max(wn.z,0.)),f1=min(min(wx.x,wx.y),min(wx.z,tm));
        bool h0=f0>=n0,h1=f1>=n1;int r0=int(a.w),r1=int(b.w);
        if(h0&&h1){if(n1<n0){st[sp]=r0;n=r1;}else{st[sp]=r1;n=r0;}sp++;continue;}
        if(h0){n=r0;continue;}if(h1){n=r1;continue;}
      }else{int k=-n,cn=k&7,f=k>>3;for(int j=0;j<cn;j++){int q=(f+j)*4;vec3 v0=TF(q).xyz,e1=TF(q+1).xyz-v0,e2=TF(q+2).xyz-v0;vec3 P=cross(d,e2);float D=dot(e1,P);if(abs(D)<1e-14)continue;D=1./D;vec3 S=o-v0;float a=dot(S,P)*D;if(a<0.||a>1.)continue;vec3 Q=cross(S,e1);float b=dot(d,Q)*D;if(b<0.||a+b>1.)continue;float t=dot(e2,Q)*D;if(t>1e-5&&t<tm){tm=t;tri=f+j;bc=vec2(a,b);h=true;if(any)return true;}}}
      if(sp==0)break;n=st[--sp];}
    return h;}
  vec3 unoct(float f){float a=floor(f/4096.),b=f-a*4096.;vec2 e=vec2(a,b)/4095.*2.-1.;vec3 v=vec3(e,1.-abs(e.x)-abs(e.y));if(v.z<0.)v.xy=(1.-abs(v.yx))*vec2(v.x>=0.?1.:-1.,v.y>=0.?1.:-1.);return normalize(v);}
  // interpolated + geometric normal, material id
  int triInfo(int tri,vec2 bc,out vec3 N,out vec3 G){int q=tri*4;vec4 a=TF(q),b=TF(q+1),c=TF(q+2);G=normalize(cross(b.xyz-a.xyz,c.xyz-a.xyz));vec3 na=unoct(a.w),nb=unoct(b.w),nc=unoct(c.w);N=normalize(na*(1.-bc.x-bc.y)+nb*bc.x+nc*bc.y);if(dot(N,G)<0.)G=-G;return int(TF(q+3).x);}
  // rng + sampling
  // every pixel walks a Kronecker sequence across the sub-frames (first 16 dimensions), so reflections and shadows converge like 1/n
  const uint KA[16]=uint[16](1779033703u,3144134277u,1013904243u,2773480763u,1359893119u,2600822925u,528734635u,1541459225u,3418070365u,1654270251u,2438529371u,355462361u,1731405415u,2394180231u,3675008525u,1203062813u);
  uint rS,rD,rN;void rInit(vec2 p,float s){rN=uint(s+.5);rD=0u;rS=(uint(p.x)+uint(p.y)*4099u)*747796405u+2891336453u;}
  float rnd(){rS=rS*747796405u+2891336453u;uint k=rS;if(rD>=16u)k+=rN*2654435769u;uint w=((k>>((k>>28u)+4u))^k)*277803737u;w=(w>>22u)^w;if(rD<16u)w+=rN*KA[rD];rD++;return float(w>>8)*5.9604644775390625e-8;}
  void basis(vec3 n,out vec3 t,out vec3 b){float s=n.z>=0.?1.:-1.;float a=-1./(s+n.z),c=n.x*n.y*a;t=vec3(1.+s*n.x*n.x*a,s*c,-s*n.x);b=vec3(c,s+n.y*n.y*a,-n.y);}
  vec3 cosDir(vec3 n){float a=6.2831853*rnd(),r=rnd();vec3 t,b;basis(n,t,b);float s=sqrt(r);return normalize(t*cos(a)*s+b*sin(a)*s+n*sqrt(1.-r));}
  vec3 ggxH(vec3 n,vec3 v,float al){vec3 T,B;basis(n,T,B);vec3 V=normalize(vec3(dot(v,T)*al,dot(v,B)*al,max(dot(v,n),1e-3)));float l=V.x*V.x+V.y*V.y;vec3 t1=l>0.?vec3(-V.y,V.x,0.)/sqrt(l):vec3(1,0,0),t2=cross(V,t1);float r=sqrt(rnd()),p=6.2831853*rnd();float a=r*cos(p),b=r*sin(p);float s=.5*(1.+V.z);b=(1.-s)*sqrt(1.-a*a)+s*b;vec3 h=t1*a+t2*b+V*sqrt(max(0.,1.-a*a-b*b));h=normalize(vec3(h.x*al,h.y*al,max(h.z,1e-4)));return T*h.x+B*h.y+n*h.z;}
  float g1(float c,float al){float a=al*al;return 2.*c/(c+sqrt(a+(1.-a)*c*c));}
  float schlick(float c){float m=clamp(1.-c,0.,1.);return m*m*m*m*m;}
`;
