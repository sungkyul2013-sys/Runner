import * as THREE from 'three';
import { RayPass, lookAt } from '../lib/util.js';
import { RT_GLSL } from '../lib/rt.js';
import { PLANET, planetTex } from '../lib/planet.js';
import { fleetKit, fleetUniforms, fleetGLSL, setShip } from '../lib/fleet.js';
export default async function(ctx){const{renderer:r}=ctx;const kit=fleetKit(['cruiser','raider','fighter','ringYard','wreck0']);const U={...fleetUniforms(kit,8),...await planetTex(),uPS:{value:new THREE.Vector3(-.75,.16,-.62).normalize()},uPR:{value:new THREE.Matrix3()},uPC:{value:new THREE.Vector3(0,1.16,0)}};
  const p=new RayPass(PLANET+RT_GLSL+fleetGLSL(kit,8)+`uniform vec3 uPC;void main(){vec3 ro,rd;camRay(gl_FragCoord.xy,ro,rd);rInit(gl_FragCoord.xy,uSeed);FHit h;h.t=1e5;vec3 c;if(traceFleet(ro,rd,0.,false,h)){vec3 q;c=fleetShade(h,ro,rd,0.,uPS,q);}else{vec3 T;c=planet(uPC,rd,rnd(),1.,T);c+=T*(stars(rd)+sunDisk(rd,1.));}O=vec4(min(c,vec3(200.)),1);gl_FragDepth=1.;}`,U);
  U.fSun.value.set(9,8.6,8);U.fSh.value.set(0,-1,0,.5);U.fShC.value.set(.10,.14,.22);
  const cam=new THREE.PerspectiveCamera(35,ctx.asp,.05,1e5);const V=[[[-16,6,-34],[0,0,-4],0],[[13,5,-22],[0,0,0],1],[[20,8,38],[0,0,6],0],[[60,22,110],[0,0,0],3],[[-1.4,.7,-1.8],[0,0,0],2],[[8,4,9],[0,0,0],4],[[6,5,-3],[0,1.5,4],0],[[-9,-4,30],[0,0,8],1]];
  return{spp:20,shutter:0,denoise:.6,look:()=>({exposure:1.1,bloom:.15,halation:.03,streak:.05,grain:.01,vig:.2}),draw(t,target,c){const v=V[Math.round(t*24)%8];lookAt(cam,v[0],v[1],0);setShip(U,0,v[2],new THREE.Matrix4(),{fac:v[2]===1?1:0});U.fN.value=1;c.lens(cam,20,0);p.cam(cam,target,c).render(r,target);}};}
