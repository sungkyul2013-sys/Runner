// Shared pass for everything above the atmosphere: fleet (ray traced) over planet and stars, volumetric fireballs, shock rings.
import * as THREE from 'three';
import { RayPass } from './util.js';
import { RT_GLSL } from './rt.js';
import { PLANET, planetTex } from './planet.js';
import { fleetKit, fleetUniforms, fleetGLSL } from './fleet.js';
import { noise3D } from './noise3d.js';
export const NE=10;
// orientation of the globe: which place lies under the camera and which compass heading the lens (-z) faces
export function globe(lat,lon,head){const d=Math.PI/180;lat*=d;lon*=d;head*=d;const N=new THREE.Vector3(-Math.cos(lat)*Math.cos(lon),Math.sin(lat),Math.cos(lat)*Math.sin(lon)),E=new THREE.Vector3(Math.sin(lon),0,Math.cos(lon)),No=new THREE.Vector3().crossVectors(N,E).normalize();const L=E.multiplyScalar(Math.cos(head)).addScaledVector(No,Math.sin(head)).normalize();const X=new THREE.Vector3().crossVectors(L,N);return new THREE.Matrix3().set(X.x,N.x,-L.x,X.y,N.y,-L.y,X.z,N.z,-L.z);}
export async function spacePass(names,n,{near=.05,far=2e4}={}){const kit=fleetKit(names);
  const U={...fleetUniforms(kit,n),...await planetTex(),uPS:{value:new THREE.Vector3(0,.1,-1).normalize()},uPR:{value:new THREE.Matrix3()},uPC:{value:new THREE.Vector3(0,1.1,0)},uCity:{value:1},uMoon:{value:1},uAtm:{value:1},uSunC:{value:new THREE.Vector3(1,.93,.84)},uSunK:{value:1},uV:{value:await noise3D()},
    eP:{value:[...Array(NE)].map(()=>new THREE.Vector4())},eA:{value:[...Array(NE)].map(()=>new THREE.Vector4(-1,0,0,0))},eN:{value:0},uRing:{value:new THREE.Vector4()},uRingN:{value:new THREE.Vector4(0,1,0,0)},uCore:{value:new THREE.Vector4()},uCoreI:{value:0}};
  const pass=new RayPass(PLANET+RT_GLSL+fleetGLSL(kit,n)+/*glsl*/`
    uniform vec3 uPC;uniform float uCity,uSunK,uCoreI;uniform highp sampler3D uV;uniform vec4 eP[${NE}],eA[${NE}];uniform int eN;uniform vec4 uRing,uRingN,uCore; // eA: age 0..1, seed, heat, soot
    vec3 bbr(float t){t=max(t,0.);return vec3(1.,.36,.07)*t*t+vec3(.9,.75,.42)*pow(t,5.)*.9+vec3(.3,.5,.9)*pow(t,11.)*.35;}
    void fire(vec3 ro,vec3 rd,float tm,inout vec3 c,vec3 S){for(int e=0;e<${NE};e++){if(e>=eN)break;float age=eA[e].x;if(age<0.||age>=1.)continue;vec3 o=ro-eP[e].xyz;float R=eP[e].w;float b=dot(o,rd),q=dot(o,o)-R*R,D=b*b-q;if(D<0.)continue;D=sqrt(D);float t0=max(-b-D,0.),t1=min(-b+D,tm);if(t1<=t0)continue;
        // turbulent fireball: lobed front, cooling skin over a hot interior that hollows out, soot lit by the sun
        const int N=34;float dt=(t1-t0)/float(N),T=1.;vec3 L=vec3(0);float j=rnd(),sd=eA[e].y,ht0=eA[e].z*exp(-age*2.7)*1.68,fade=smoothstep(.92,.25,age);for(int i=0;i<N;i++){vec3 p=(o+rd*(t0+(float(i)+j)*dt))/R;float r=length(p);vec3 dn=p/(r+1e-4);
          vec4 lb=textureLod(uV,dn*.115+sd,0.);float Rd=.34+.66*smoothstep(.28,.72,lb.r*.7+lb.g*.3);float rr=r/Rd;if(rr>1.45)continue;
          vec3 fl=dn*age*.14;vec4 m=textureLod(uV,p*.62+sd*1.7-fl,0.),m2=textureLod(uV,p*1.55+sd*3.1-fl*1.6,0.);vec4 m3=textureLod(uV,p*3.7+sd*5.3-fl*2.4,0.);float w=m.r*.22+m.g*.28+m2.g*.21+m2.b*.13+m3.g*.16,bi=abs(m.g*.44+m2.g*.36+m3.b*.20-.5)*2.;
          float d=(1.-rr)*1.05+(w-.5)*2.5*(.55+.5*rr);d=smoothstep(.0,.55,d)*mix(1.,smoothstep(.0,.8,rr+.15),min(age*1.7,1.));if(d<=.004)continue;
          float crev=1.-smoothstep(.0,.34,bi);float ht=ht0*(1.28-rr*.62)*(.26+1.20*crev*crev+.75*(w-.42));ht=max(ht,0.);
          float a=1.-exp(-d*dt/R*mix(8.,17.,eA[e].w)*fade);float sh=textureLod(uV,(p+S*.13)*.62+sd*1.7-fl,0.).g-m.g;float lt=clamp(.35+.65*dot(dn,S)*rr-sh*3.2,.03,1.4);vec3 sm=vec3(.074,.062,.055)*(vec3(.05,.06,.08)+fSun*.085*lt)*smoothstep(.0,.35,age+.12);
          L+=T*a*(bbr(ht)*mix(5.,15.,smoothstep(.55,1.1,ht))+sm*(1.-smoothstep(.2,.8,ht)*.7));T*=1.-a;if(T<.015)break;}
        c=c*T+L;}}
    void main(){vec3 ro,rd;camRay(gl_FragCoord.xy,ro,rd);rInit(gl_FragCoord.xy,uSeed);float dt=rnd()-.5;FHit h;h.t=1e5;vec3 c,S=uPS;float tm=${far.toFixed(1)}*.98;
      if(traceFleet(ro,rd,dt,false,h)){vec3 q;c=fleetShade(h,ro,rd,dt,S,q);tm=h.t;}else{vec3 T;c=planet(uPC,rd,rnd(),uCity,T);c+=T*(stars(rd)+sunDisk(rd,uSunK));}
      fire(ro,rd,tm,c,S);
      if(uRing.w>0.){float dn=dot(rd,uRingN.xyz);float t=dot(uRing.xyz-ro,uRingN.xyz)/(abs(dn)<1e-4?1e-4:dn);if(t>0.&&t<tm){vec3 p=ro+rd*t-uRing.xyz;float r=length(p)/uRing.w;vec3 a=normalize(p);float n=textureLod(uV,a*.6+r*.12,0.).g*.6+textureLod(uV,a*1.9+r*.2,0.).b*.4;float w=exp(-pow((r-.97-n*.05)/.022,2.))*1.6+smoothstep(.35,.98,r)*step(r,1.)*.09*n*n*2.;c+=mix(vec3(1.,.50,.22),vec3(.65,.82,1.),smoothstep(.8,1.,r))*w*uRingN.w/max(abs(dn),.16);}}
      if(uCoreI>0.){vec3 o=ro-uCore.xyz;float b=-dot(o,rd);vec3 q=o+rd*max(b,0.);float d=length(q)/uCore.w;float vis=(tm>b-uCore.w)?1.:0.;c+=vec3(.82,.90,1.)*uCoreI*(exp(-d*d*3.)*30.*vis+.55/(1.+d*d*5.)*vis+.10/(1.+d*d*.35));}
      float z=dot(rd,-uCam[2].xyz)*tm;const float N=${near.toFixed(4)},F=${far.toFixed(1)};gl_FragDepth=clamp(.5+.5*((F+N)*z-2.*F*N)/((F-N)*z),0.,.999999);O=vec4(min(c,vec3(400.)),1);}`,U,{});
  pass.near=near;pass.far=far;return pass;}
