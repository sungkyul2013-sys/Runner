// XII. Silence. What is left of us drifts in front of the oldest circle there is.
import * as THREE from 'three';
import { RayPass, bokehPoints, rng, key, sstep, lerp, fbm1 } from '../lib/util.js';
import { RT_GLSL } from '../lib/rt.js';
import { fleetKit, fleetUniforms, fleetGLSL, setShip } from '../lib/fleet.js';
import { noise3D } from '../lib/noise3d.js';
import { PLANET } from '../lib/planet.js';
export default async function(ctx){
  const{renderer:r,W,H}=ctx;const R=rng(120);const kit=fleetKit(['wreck0','wreck1','stern','bow','raiderTorn','fighter']);const NI=15;
  const U={...fleetUniforms(kit,NI),uV:{value:await noise3D()},uBC:{value:new THREE.Vector3()},uBR:{value:new THREE.Matrix3()},uPS:{value:new THREE.Vector3(0,0,-1)},uSunC:{value:new THREE.Vector3(1,1,1)}};
  const starsOnly=PLANET.slice(PLANET.indexOf('vec3 stars('),PLANET.indexOf('vec3 sunDisk('));
  const p=new RayPass(RT_GLSL+fleetGLSL(kit,NI)+starsOnly+/*glsl*/`uniform highp sampler3D uV;uniform vec3 uBC,uPS;uniform mat3 uBR; // camera position and orientation in hole space (rs = 1)
    vec3 ramp(float t){return vec3(1.,.34,.07)*t+vec3(.9,.72,.44)*t*t*t*.7+vec3(.4,.55,.8)*pow(t,8.)*.12;}
    vec4 disk(vec3 q,vec3 v,float rr){float a=atan(q.z,q.x)/6.2831853,om=.55/pow(rr,1.5);float ph=a-uTime*om*.45;float n=textureLod(uV,vec3(ph*3.,rr*.115,.2),0.).a*.55+textureLod(uV,vec3(ph*5.+rr*.05,rr*.36,.6),0.).g*.45;float f=textureLod(uV,vec3(ph*9.+rr*.1,rr*1.05,.4),0.).b;
      float e=smoothstep(2.7,3.5,rr)*smoothstep(12.5,5.5,rr);float d=e*smoothstep(.20,.95,n*1.05+f*.35+.18*smoothstep(7.,3.,rr));vec3 dir=normalize(vec3(-q.z,0.,q.x));float b=sqrt(.5/rr);float g=sqrt(max(1.-1.5/rr,.02))/(1.+b*dot(dir,normalize(v))*1.05);float t=pow(3.1/rr,.9)*g;return vec4(ramp(t*1.12)*pow(g,2.2)*(.10+2.3*f*n*n)*d*4.6,clamp(d*1.15,0.,.93));}
    vec3 hole(vec3 ro,vec3 rd){vec3 p=ro,v=rd,c=vec3(0);float T=1.;vec3 L=cross(p,v);float h2=dot(L,L);float adv=max(length(p)-24.,0.);p+=v*adv;
      for(int i=0;i<190;i++){float r2=dot(p,p),r=sqrt(r2);if(r<1.01)return c;if(r>26.&&dot(p,v)>0.)break;float dt=clamp((r-.95)*.085,.012,.9)*min(1.,.35+abs(p.y)*1.4+max(r-13.,0.));v+=-1.5*h2*p/(r2*r2*r)*dt;vec3 q=p+v*dt;
        if(p.y*q.y<0.){float k=p.y/(p.y-q.y);vec3 m=mix(p,q,k);float rr=length(m.xz);if(rr>2.6&&rr<12.6){vec4 d=disk(m,v,rr);c+=T*d.rgb;T*=1.-d.a;if(T<.02)return c;}}
        float rr=length(q.xz);if(rr>2.6&&rr<12.&&abs(q.y)<.5){c+=T*ramp(pow(3./rr,.9)*.9)*exp(-pow(q.y/(.05+.018*rr),2.))*dt*.10*smoothstep(12.,5.,rr)*smoothstep(2.6,3.4,rr);}
        p=q;}
      return c+T*stars(normalize(v))*.8;}
    void main(){vec3 ro,rd;camRay(gl_FragCoord.xy,ro,rd);rInit(gl_FragCoord.xy,uSeed);FHit h;h.t=1e5;vec3 c;if(traceFleet(ro,rd,0.,false,h)){vec3 q;c=fleetShade(h,ro,rd,0.,uPS,q);}else c=hole(uBC,uBR*rd);O=vec4(min(c,vec3(90.)),1);gl_FragDepth=traceD(h,rd);}`.replace('void main(){','float traceD(FHit h,vec3 rd){float z=dot(rd,-uCam[2].xyz)*min(h.t,1.9e3);return clamp(.5+.5*((2000.+.05)*z-2.*2000.*.05)/((2000.-.05)*z),0.,.999999);}\n    void main(){'),U);
  const cam=new THREE.PerspectiveCamera(40,ctx.asp,.05,2000),e=new THREE.Euler(),v=new THREE.Vector3();const pt=bokehPoints(900,{soft:1}),ps=new THREE.Scene();ps.add(pt);
  // mesh, x, y, z, rx, ry, rz, spin
  const chunk=[[2,-13.5,-4.6,-46,.25,-1.05,.42,.020],[3,11.5,5.0,-58,-.35,.75,-.55,-.024],[4,24,-12,-96,.5,2.2,.3,.02],[5,2.6,-1.75,-11.5,.7,.6,1.1,.10],[0,-4.2,3.3,-38,.4,1.2,.3,.09],[1,6.0,-4.6,-34,1.2,.3,.8,-.11],[1,-9,7.4,-66,.2,2.0,1.5,.07],[0,16,-2.4,-72,2.0,.5,.3,-.05],[1,-24,3,-92,1.1,.2,.7,.05],[0,3,9.5,-84,.3,.9,2.1,.06],[1,-2.2,-6.6,-50,.8,1.7,.2,.08],[2,46,15,-190,.3,.6,-.4,.01],[3,-52,17,-210,.2,-2.4,.5,.012]];
  const dust=[...Array(420)].map(()=>[(R()-.5),(R()-.5),R(),R(),R()]);
  return{spp:36,shutter:.5,cap:90,denoise:.42,
    look:t=>({exposure:.92*sstep(-.25,.5,t)+.0+9*Math.pow(1-sstep(-.2,.62,t),2.2),bloom:.24,halation:.06,streak:.05,streakC:[1,.60,.32],grain:.030,vig:.45,contrast:1.24,sat:1.08,bloomThr:.9,streakThr:5}),
    draw(t,target,c){
      const d=lerp(13.2,8.9,sstep(-.6,2.6,t)*.35+.65*(t+.4)/2.9),inc=lerp(.085,.150,(t+.4)/2.9);U.uBC.value.set(0,Math.sin(inc)*d,Math.cos(inc)*d);const roll=lerp(.30,.16,(t+.4)/2.9);
      // aim straight at the hole
      const M=new THREE.Matrix4().makeRotationX(-inc).multiply(new THREE.Matrix4().makeRotationZ(roll));U.uBR.value.setFromMatrix4(M);
      U.fSun.value.set(1,.52,.20).multiplyScalar(6.5);U.uPS.value.set(.16,.10,-1).normalize();U.fSh.value.set(0,0,-1,.90);U.fShC.value.set(.75,.36,.13);
      let n=0;for(const q of chunk){const tt=t+.5;setShip(U,n,q[0],new THREE.Matrix4().compose(new THREE.Vector3(q[1]*(1+.014*tt),q[2]*(1+.014*tt),q[3]+tt*.75),new THREE.Quaternion().setFromEuler(new THREE.Euler(q[4]+q[7]*tt,q[5]+q[7]*.7*tt,q[6]+q[7]*.5*tt)),new THREE.Vector3(1,1,1).multiplyScalar(q[0]<2?.36:q[0]===5?.8:1)),{power:0,fac:q[0]===4?1:0});n++;}U.fN.value=n;U.fL.value[0].set(0,0,-60,8);U.fLc.value[0].set(1,.5,.2).multiplyScalar(700);for(let i=1;i<6;i++)U.fLc.value[i].set(0,0,0);
      cam.position.set(.02*fbm1(t*.7,1),.02*fbm1(t*.6,2),0);cam.quaternion.setFromEuler(e.set(.004*fbm1(t*.8,3),.004*fbm1(t*.7,4),0));cam.fov=lerp(41,38,(t+.4)/2.9);cam.updateMatrixWorld(true);c.lens(cam,34,.05);
      p.u.uTime.value=t*2.2;p.cam(cam,target,c).render(r,target);r.autoClear=false;r.setRenderTarget(target);
      n=0;for(const q of dust){const z=-3-q[2]*60+(t+.5)*1.2;if(z>-1)continue;const s=-z;pt.setP(n++,q[0]*s*1.8,q[1]*s*.85,z,.012+.03*q[3]*q[3],1.2*q[4],.62*q[4],.30*q[4],.55);}
      // the ember, still lit
      const f=.9+.18*fbm1(t*7,5);v.set(-.55+.10*t,-.34+.05*t,-7.5);pt.setP(n++,v.x,v.y,v.z,.018,60*f,22*f,5*f,1);pt.setP(n++,v.x,v.y,v.z,.16,.9*f,.30*f,.07*f,1);
      const u=pt.material.uniforms;u.uPx.value=1/H;u.uFocus.value=34;u.uAperture.value=.05;u.uMaxCoc.value=.03;pt.commit(n);r.render(ps,cam);r.autoClear=true;
    }};
}
