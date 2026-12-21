// Clay-and-studio turntable for the android.
import * as THREE from 'three';
import { bakeRig, useAO, studioEnv } from '../lib/pbr.js';
import { buildAndroid } from '../lib/android.js';
export default async function(ctx){const r=ctx.renderer,P=[];console.time('body');const B=buildAndroid((k,g,m)=>P.push({f:'h',k,g,m}),new THREE.Vector3(0,.95,-.36));console.timeEnd('body');console.log('tris',P.reduce((s,p)=>s+(p.g.index?p.g.index.count:p.g.attributes.position.count)/3,0)|0);
  const rig=await bakeRig('dev_android',P,{h:new THREE.Matrix4()},{rays:14,dist:.42,eps:.002});const sc=new THREE.Scene();sc.background=new THREE.Color(.05,.055,.065);
  sc.environment=studioEnv(r,[{dir:[-.6,.7,-.6],size:[1.2,.9],c:[7,6.6,6]},{dir:[1,.3,-.1],size:[.3,1.6],c:[4,5,7]},{dir:[0,.4,1],size:[1.6,.4],c:[6,7,9]}],{amb:[.10,.10,.11]});
  const mk=o=>useAO(new THREE.MeshPhysicalMaterial(o),{bounce:[.04,.04,.045]});const M={white:mk({color:0xd9d6d0,roughness:.30,clearcoat:.5,clearcoatRoughness:.15}),dark:mk({color:0x16171a,roughness:.5,metalness:.4}),steel:mk({color:0xb8b9bc,roughness:.24,metalness:1}),copper:mk({color:0xc26a3a,roughness:.3,metalness:1}),rubber:mk({color:0x0c0c0d,roughness:.7}),glass:mk({color:0x030303,roughness:.05,clearcoat:1}),led:new THREE.MeshBasicMaterial({color:new THREE.Color(2,1.2,.6)})};
  for(const q of rig)sc.add(new THREE.Mesh(q.geo,M[q.k]));const cam=new THREE.PerspectiveCamera(30,ctx.asp,.05,80);
  const V=[[[.4,1.9,-7.5],[1.9,1.1,3]],[[-6.4,2.2,-3.5],[2.0,1.2,3.2]],[[8.5,2.6,-4],[2.2,1.2,3.2]],[[1.0,2.7,-1.6],[2.05,2.6,3]]];
  return{spp:10,shutter:0,look:()=>({exposure:.9,bloom:.05,halation:0,streak:0,streakC:[1,1,1],grain:0,vig:.1,contrast:1.1,sat:1,bloomThr:2,streakThr:9}),draw(t,target,c){const v=V[Math.round(t*10)%4];cam.position.set(...v[0]);cam.lookAt(...v[1]);cam.updateMatrixWorld(true);c.lens(cam,7,0);r.setRenderTarget(target);r.render(sc,cam);}};}
