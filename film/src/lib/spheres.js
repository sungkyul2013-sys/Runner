// Ray-cast sphere impostors with baked neighbourhood occlusion: thousands of perfectly round atoms for the price of quads.
import * as THREE from 'three';
export function bakeSpheres(list,{cell=.35,reach=.5}={}){ // list: [x,y,z,r,...] objects {p:[..],r}
  const G=new Map(),K=(a,b,c)=>a*73856093^b*19349663^c*83492791;
  list.forEach((s,i)=>{const k=K(...s.p.map(v=>Math.floor(v/cell)));(G.get(k)||G.set(k,[]).get(k)).push(i);});
  const R=Math.ceil(reach/cell);
  for(let i=0;i<list.length;i++){const s=list[i],c=s.p.map(v=>Math.floor(v/cell));let nx=0,ny=0,nz=0,o=0;
    for(let a=-R;a<=R;a++)for(let b=-R;b<=R;b++)for(let d=-R;d<=R;d++){const l=G.get(K(c[0]+a,c[1]+b,c[2]+d));if(!l)continue;
      for(const j of l){if(j===i)continue;const q=list[j],x=q.p[0]-s.p[0],y=q.p[1]-s.p[1],z=q.p[2]-s.p[2],D=Math.hypot(x,y,z);if(D>reach||D<1e-4)continue;
        const w=(q.r*q.r)/(D*D+q.r*q.r)*(1-D/reach);o+=w;nx-=x/D*w;ny-=y/D*w;nz-=z/D*w;}}
    const L=Math.hypot(nx,ny,nz)||1;s.n=[nx/L,ny/L,nz/L];s.ao=Math.exp(-o*.42);s.bend=Math.min(1,L/(o+1e-3)*1.3);}
}
export function sphereMesh(list,frag,uniforms={}){
  const n=list.length,g=new THREE.InstancedBufferGeometry();
  g.setAttribute('position',new THREE.BufferAttribute(new Float32Array([-1,-1,0,1,-1,0,1,1,0,-1,1,0]),3));g.setIndex([0,1,2,0,2,3]);
  const A=new Float32Array(n*4),B=new Float32Array(n*4),C=new Float32Array(n*4);
  list.forEach((s,i)=>{A.set([...s.p,s.r],i*4);B.set([...(s.n||[0,1,0]),s.ao??1],i*4);C.set([...(s.c||[1,1,1]),s.k??0],i*4);});
  g.setAttribute('iA',new THREE.InstancedBufferAttribute(A,4));g.setAttribute('iB',new THREE.InstancedBufferAttribute(B,4));g.setAttribute('iC',new THREE.InstancedBufferAttribute(C,4));g.instanceCount=n;
  const m=new THREE.ShaderMaterial({glslVersion:THREE.GLSL3,uniforms,
    vertexShader:`in vec4 iA,iB,iC;out vec3 vP;flat out vec4 vS,vB,vC;flat out vec3 vO;
      void main(){vec4 c=modelViewMatrix*vec4(iA.xyz,1.);float s=length(modelMatrix[0].xyz);float r=iA.w*s;vS=vec4(c.xyz,r);vB=vec4(normalize(mat3(modelMatrix)*iB.xyz),iB.w);vC=iC;vO=iA.xyz;
        vec3 z=normalize(-c.xyz);vec3 x=normalize(cross(vec3(0,1,0),z));vec3 y=cross(z,x);float d=length(c.xyz);float k=r*d/sqrt(max(d*d-r*r,r*r*.05));
        if(-c.z<r*1.05){gl_Position=vec4(2,2,2,1);return;}
        vec3 p=c.xyz+(x*position.x+y*position.y)*k*1.02;vP=p;gl_Position=projectionMatrix*vec4(p,1.);}`,
    fragmentShader:`precision highp float;in vec3 vP;flat in vec4 vS,vB,vC;flat in vec3 vO;layout(location=0) out vec4 O;uniform mat4 projectionMatrix;uniform mat4 uCamW;
      ${frag}
      void main(){vec3 ro=vec3(0);vec3 d=normalize(vP);float b=dot(d,vS.xyz),c=dot(vS.xyz,vS.xyz)-vS.w*vS.w;float D=b*b-c;if(D<0.)discard;float t=b-sqrt(D);vec3 p=d*t;vec3 n=(p-vS.xyz)/vS.w;
        vec4 q=projectionMatrix*vec4(p,1.);gl_FragDepth=clamp(q.z/q.w*.5+.5,0.,1.);
        O=vec4(shade((uCamW*vec4(p,1.)).xyz,mat3(uCamW)*n,-(mat3(uCamW)*d),vB,vC,vO,t),1.);}`});
  m.uniforms.uCamW={value:new THREE.Matrix4()};
  const mesh=new THREE.Mesh(g,m);mesh.frustumCulled=false;mesh.onBeforeRender=(r,s,cam)=>{m.uniforms.uCamW.value.copy(cam.matrixWorld);m.uniformsNeedUpdate=true;};return mesh;
}
