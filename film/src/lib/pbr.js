// Offline-quality helpers for rasterised PBR: baked ray-traced vertex AO, specular occlusion, studio light rigs.
import * as THREE from 'three';
import { MeshBVH } from 'three-mesh-bvh';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { rng } from './util.js';

// parts: [{g:BufferGeometry, m:Matrix4?, k:key}] -> {key:geometry with aAO attribute}, occluded by everything together
export async function bakeParts(name,parts,{rays=40,dist=.5,eps=.002,seed=3,gamma=1}={}){
  const by={},all=[];
  for(const p of parts){let g=p.g.index?p.g:p.g;g=g.clone();for(const n of Object.keys(g.attributes))if(!['position','normal','uv'].includes(n))g.deleteAttribute(n);
    if(!g.attributes.uv)g.setAttribute('uv',new THREE.BufferAttribute(new Float32Array(g.attributes.position.count*2),2));if(!g.index){const n=g.attributes.position.count;g.setIndex([...Array(n).keys()]);}
    if(p.m)g.applyMatrix4(p.m);(by[p.k]||(by[p.k]=[])).push(g);all.push(g);}
  const occ=mergeGeometries(all,false);await cachedAO(name,occ,{rays,dist,eps,seed,gamma});
  const out={};let o=0;const ao=occ.attributes.aAO.array;const off=new Map();for(const g of all){off.set(g,o);o+=g.attributes.position.count;}
  for(const k in by){for(const g of by[k]){const s=off.get(g);g.setAttribute('aAO',new THREE.BufferAttribute(ao.slice(s,s+g.attributes.position.count),1));}out[k]=mergeGeometries(by[k],false);}
  return out;
}
export async function cachedAO(name,geo,o){ // ray-traced AO is expensive: keep it on disk, keyed by content
  let h=2166136261;const P=geo.attributes.position.array;for(let i=0;i<P.length;i+=7){h^=Math.round(P[i]*8192);h=Math.imul(h,16777619);}
  const url=`/cache/${name}_${(h>>>0).toString(16)}_${P.length}_${o.rays}_${Math.round(o.dist*1e4)}.bin`;
  try{const r=await fetch(url);if(r.ok){const b=new Uint8Array(await r.arrayBuffer());if(b.length===P.length/3){geo.setAttribute('aAO',new THREE.BufferAttribute(Float32Array.from(b,v=>v/255),1));return geo;}}}catch(e){}
  bakeOn(geo,geo,o);await fetch(url,{method:'POST',body:Uint8Array.from(geo.attributes.aAO.array,v=>Math.round(Math.min(1,Math.max(0,v))*255))});return geo;}
export function bakeOn(geo,occ,{rays=40,dist=.5,eps=.002,seed=3,gamma=1}={}){
  const bvh=new MeshBVH(occ.attributes.position.count?occ:geo,{maxLeafTris:6});const P=geo.attributes.position,N=geo.attributes.normal,n=P.count,A=new Float32Array(n);
  const R=rng(seed),ray=new THREE.Ray(),t=new THREE.Vector3(),b=new THREE.Vector3(),nn=new THREE.Vector3();
  const D=[];for(let i=0;i<rays;i++){const u=(i+.5)/rays,ph=i*2.39996323,r=Math.sqrt(u);D.push([r*Math.cos(ph),r*Math.sin(ph),Math.sqrt(1-u)]);}
  const memo=new Map();
  for(let i=0;i<n;i++){nn.fromBufferAttribute(N,i).normalize();const kk=`${P.getX(i).toFixed(4)},${P.getY(i).toFixed(4)},${P.getZ(i).toFixed(4)},${nn.x.toFixed(1)},${nn.y.toFixed(1)},${nn.z.toFixed(1)}`;const mv=memo.get(kk);if(mv!==undefined){A[i]=mv;continue;}
    t.set(Math.abs(nn.x)>.9?0:1,Math.abs(nn.x)>.9?1:0,0).cross(nn).normalize();b.crossVectors(nn,t);const a=R()*6.283,ca=Math.cos(a),sa=Math.sin(a);let o=0;
    for(const d of D){const x=d[0]*ca-d[1]*sa,y=d[0]*sa+d[1]*ca;ray.direction.set(t.x*x+b.x*y+nn.x*d[2],t.y*x+b.y*y+nn.y*d[2],t.z*x+b.z*y+nn.z*d[2]);
      ray.origin.set(P.getX(i)+nn.x*eps,P.getY(i)+nn.y*eps,P.getZ(i)+nn.z*eps);const h=bvh.raycastFirst(ray,THREE.DoubleSide,0,dist);if(h)o+=1-h.distance/dist*.6;}
    A[i]=Math.pow(1-o/rays,gamma);memo.set(kk,A[i]);}
  geo.setAttribute('aAO',new THREE.BufferAttribute(A,1));return geo;
}
// use baked AO inside any MeshStandard/Physical material. bounce: tint of light returned by occluded directions
export function useAO(m,{bounce=[0,0,0],bump=0,bumpScale=1,extra='',extraDecl='',vert='',uniforms={}}={}){
  m.onBeforeCompile=s=>{Object.assign(s.uniforms,uniforms);
    s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\nattribute float aAO;varying float vAO;varying vec3 vWP,vOP;').replace('#include <project_vertex>',`#include <project_vertex>\nvAO=aAO;vOP=position;vec4 wp_=vec4(transformed,1.);\n#ifdef USE_INSTANCING\nwp_=instanceMatrix*wp_;\n#endif\nvWP=(modelMatrix*wp_).xyz;${vert}`);
    s.fragmentShader=s.fragmentShader.replace('#include <common>',`#include <common>\nvarying float vAO;varying vec3 vWP,vOP;
      float h_3(vec3 p){p=fract(p*.1031);p+=dot(p,p.zyx+31.32);return fract((p.x+p.y)*p.z);}
      float n_3(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(mix(h_3(i),h_3(i+vec3(1,0,0)),f.x),mix(h_3(i+vec3(0,1,0)),h_3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h_3(i+vec3(0,0,1)),h_3(i+vec3(1,0,1)),f.x),mix(h_3(i+vec3(0,1,1)),h_3(i+vec3(1,1,1)),f.x),f.y),f.z);}
      ${extraDecl}`)
      .replace('#include <normal_fragment_maps>',`#include <normal_fragment_maps>\n${bump?`{vec3 q=vOP*${(+bumpScale).toFixed(3)};normal=normalize(normal+(vec3(n_3(q),n_3(q+7.),n_3(q+13.))-.5+.5*(vec3(n_3(q*2.7),n_3(q*2.7+7.),n_3(q*2.7+13.))-.5))*${(+bump).toFixed(4)});}`:''}`)
      .replace('#include <aomap_fragment>',`float ao_=vAO;reflectedLight.indirectDiffuse*=ao_;float nv_=saturate(dot(geometryNormal,geometryViewDir));float so_=saturate(pow(nv_+ao_,exp2(-16.*material.roughness-1.))-1.+ao_);so_=mix(so_,ao_,.35);
        reflectedLight.indirectSpecular=reflectedLight.indirectSpecular*so_+(1.-ao_)*vec3(${bounce.map(v=>v.toFixed(3)).join(',')})*material.specularColor;reflectedLight.directDiffuse*=mix(ao_,1.,.4);reflectedLight.directSpecular*=mix(ao_,1.,.35);
        #ifdef USE_CLEARCOAT\nclearcoatSpecularIndirect*=mix(ao_,1.,.25);\n#endif\n${extra}`);};
  m.customProgramCacheKey=()=>JSON.stringify([bounce,bump,bumpScale,extra,extraDecl,vert]);return m;
}
// Studio rig: list of soft boxes {dir:[x,y,z],size:[w,h],c:[r,g,b],d:distance} + ambient gradient -> PMREM env map
export function studioEnv(renderer,boxes,{amb=[.01,.01,.012],top=null,size=512}={}){
  const s=new THREE.Scene();s.background=null;
  const sky=new THREE.Mesh(new THREE.SphereGeometry(60,32,24),new THREE.ShaderMaterial({side:THREE.BackSide,uniforms:{a:{value:new THREE.Vector3(...amb)},b:{value:new THREE.Vector3(...(top||amb))}},vertexShader:'varying vec3 p;void main(){p=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:'varying vec3 p;uniform vec3 a,b;void main(){float y=normalize(p).y;gl_FragColor=vec4(mix(a,b,smoothstep(-.6,1.,y)),1.);}'}));s.add(sky);
  for(const b of boxes){const m=new THREE.Mesh(new THREE.PlaneGeometry(b.size[0],b.size[1]),new THREE.ShaderMaterial({side:THREE.DoubleSide,transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,uniforms:{c:{value:new THREE.Vector3(...b.c)},s:{value:b.soft??.15}},vertexShader:'varying vec2 u;void main(){u=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
      fragmentShader:'varying vec2 u;uniform vec3 c;uniform float s;void main(){vec2 d=min(u,1.-u);float k=smoothstep(0.,s,d.x)*smoothstep(0.,s,d.y);gl_FragColor=vec4(c*k,1.);}'}));
    const v=new THREE.Vector3(...b.dir).normalize().multiplyScalar(b.d||20);m.position.copy(v);m.lookAt(0,0,0);if(b.roll)m.rotateZ(b.roll);s.add(m);}
  const pm=new THREE.PMREMGenerator(renderer);const t=pm.fromScene(s,0,.1,100,{size});return t.texture;
}
export const M4=(p=[0,0,0],r=[0,0,0],s=[1,1,1])=>new THREE.Matrix4().compose(new THREE.Vector3(...p),new THREE.Quaternion().setFromEuler(new THREE.Euler(...r)),new THREE.Vector3(...(Array.isArray(s)?s:[s,s,s])));

// Articulated version: parts carry a joint frame id f; AO is baked in one representative pose, geometry stays joint-local.
export async function bakeRig(name,parts,pose,o){ // parts:{g,m,k,f}; pose: f -> Matrix4 ; returns [{f,k,geo}]
  const L=[],Wd=[];for(const p of parts){const g=p.g.clone();for(const n of Object.keys(g.attributes))if(!['position','normal','uv'].includes(n))g.deleteAttribute(n);
    if(!g.attributes.uv)g.setAttribute('uv',new THREE.BufferAttribute(new Float32Array(g.attributes.position.count*2),2));if(!g.index)g.setIndex([...Array(g.attributes.position.count).keys()]);
    if(p.m)g.applyMatrix4(p.m);L.push(g);Wd.push(g.clone().applyMatrix4(pose[p.f]));}
  const w=mergeGeometries(Wd,false);await cachedAO(name,w,{rays:40,dist:.5,eps:.002,seed:3,gamma:1,...o});const ao=w.attributes.aAO.array;let off=0;const by={};
  parts.forEach((p,i)=>{const n=L[i].attributes.position.count;L[i].setAttribute('aAO',new THREE.BufferAttribute(ao.slice(off,off+n),1));off+=n;const k=p.f+'|'+p.k;(by[k]||(by[k]=[])).push(L[i]);});
  return Object.entries(by).map(([k,g])=>({f:k.split('|')[0],k:k.split('|')[1],geo:mergeGeometries(g,false)}));}
