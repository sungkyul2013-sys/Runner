// XIII. Dawn. The accretion disc settles into the rings of a new world; the sun comes round its shoulder;
// and down in the dark, someone lights the first fire.
import * as THREE from 'three';
import { RayPass, key, sstep, smoother, lerp, fbm1 } from '../lib/util.js';
import { RT_GLSL } from '../lib/rt.js';
import { PLANET, planetTex } from '../lib/planet.js';
import { globe } from '../lib/space.js';
export default async function(ctx){
  const{renderer:r}=ctx;const RND=RT_GLSL.slice(RT_GLSL.indexOf('// rng + sampling'),RT_GLSL.indexOf('float g1('));
  const V=()=>new THREE.Vector3();
  const U={...await planetTex(),uPS:{value:V()},uSunC:{value:new THREE.Vector3(1,.80,.58)},uPR:{value:globe(28,60,40)},uMoon:{value:1},uAtm:{value:1},uD:{value:3.3},uSunK:{value:1},uFire:{value:0},uFireR:{value:1},uBlack:{value:1},uFireD:{value:V()},uN:{value:V()},uRg:{value:1},uM1:{value:V()},uM2:{value:V()}};
  // coastlines nobody has a map of
  const WORLD=PLANET.replace('n=uPR*n;','n=uPR*n;n=normalize(n+.62*(vec3(vn3(n*1.55+3.),vn3(n*1.55+11.),vn3(n*1.55+19.))-.5)+.10*(vec3(vn3(n*6.+3.),vn3(n*6.+11.),vn3(n*6.+19.))-.5));');
  if(WORLD===PLANET)throw Error('planet mapping changed');
  const p=new RayPass(WORLD+RND+/*glsl*/`uniform float uD,uSunK,uFire,uFireR,uBlack,uRg;uniform vec3 uFireD,uN,uM1,uM2;
    const float R0=1.34,R1=2.42;
    float n1(float x,float s){float i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(h31(vec3(i,s,1.)),h31(vec3(i+1.,s,1.)),f);}
    // optical depth across the rings: broad bands, a clean division, ringlets finer than the eye
    float tauR(float r){float x=(r-R0)/(R1-R0);if(x<=0.||x>=1.)return 0.;
      float b=.10+.55*smoothstep(.0,.10,x)*smoothstep(.34,.20,x)*.5+1.55*smoothstep(.24,.31,x)*smoothstep(.62,.56,x)+.62*smoothstep(.655,.675,x)*smoothstep(.985,.93,x);
      b*=1.-.94*smoothstep(.612,.622,x)*smoothstep(.668,.656,x);b*=1.-.85*smoothstep(.855,.859,x)*smoothstep(.870,.866,x);
      float w=n1(x*26.,1.)*.40+n1(x*83.,2.)*.32+n1(x*247.,3.)*.28;b*=mix(.42,1.65,w);b*=.72+.56*n1(x*760.,4.);
      return b*.20*smoothstep(0.,.03,x)*smoothstep(1.,.98,x);}
    // light scattered through ice: thin rings blaze towards the sun, dense ones go dark
    vec3 rings(vec3 ro,vec3 rd,out float a,out float t){a=0.;t=1e9;float dn=dot(rd,uN);if(abs(dn)<1e-5)return vec3(0);t=-dot(ro,uN)/dn;if(t<=0.)return vec3(0);vec3 q=ro+rd*t;float r=length(q),tau=tauR(r);if(tau<=0.)return vec3(0);
      float mu=max(abs(dn),.02),s0=dot(uPS,uN),mu0=max(abs(s0),.03);a=1.-exp(-tau/mu);
      float b=dot(q,uPS),d2=r*r-b*b;float d=sqrt(max(d2,0.));float sh=b>0.?1.:smoothstep(.994,1.022,d);vec3 red=mix(vec3(1.,.30,.10),vec3(1.),smoothstep(1.004,1.05,b>0.?2.:d)); // the planet's shadow, its edge reddened by the air
      float cs=dot(rd,uPS),g=.80;float ph=(1.-g*g)/pow(1.+g*g-2.*g*cs,1.5)*.36+.07;
      float L=s0*-dn>0.?mu0/(mu0+mu)*(1.-exp(-tau*(1./mu0+1./mu))):mu0/max(abs(mu0-mu),1e-3)*abs(exp(-tau/max(mu0,mu))-exp(-tau/min(mu0,mu)));
      float x=(r-R0)/(R1-R0);vec3 col=mix(vec3(1.,.80,.60),vec3(1.,.90,.78),smoothstep(.25,.6,x));col=mix(col,vec3(.80,.86,1.),.40*n1(x*31.,7.));float w=n1(x*41.,11.)*.42+n1(x*137.,12.)*.33+n1(x*420.,13.)*.25;col*=mix(vec3(.16,.13,.10),vec3(1.30),smoothstep(.22,.74,w)); // each ringlet its own ice and dust
      return col*red*uSunC*L*ph*sh*.95+col*vec3(.55,.60,.8)*.0040*a;}
    vec3 moon(vec3 rd,vec3 m,float R,inout vec3 c){float k=dot(rd,m);if(k<.99)return c;vec3 o=rd-m*k;float d=length(o)/R;if(d>1.06)return c;float cov=smoothstep(1.02,.985,d);float z=sqrt(max(1.-d*d,0.));vec3 n=normalize(o/R-m*z);
      vec3 q=n*3.1+m*9.;n=normalize(n+.34*(vec3(fbm3(q*2.,4),fbm3(q*2.+5.,4),fbm3(q*2.+9.,4))-.5));float l=max(dot(n,uPS),0.);float al=.55+.6*fbm3(q*1.4,4);return mix(c,vec3(1.,.88,.74)*(l*1.5*al+.0035*al),cov);}
    vec3 bg(vec3 rd){vec3 ro=vec3(0,0,uD),T;vec3 pl=planet(ro,rd,rnd(),0.,T);vec2 g=psph(ro,rd,1.);bool hit=g.x>0.&&g.x<1e8;
      vec3 sky=stars(rd)*.55;sky=moon(rd,uM1,.0205,sky);sky=moon(rd,uM2,.0068,sky);sky+=sunDisk(rd,uSunK);
      float a,t;vec3 Lr=rings(ro,rd,a,t)*uRg;a*=uRg;bool front=t<(hit?g.x:max(uD,1.));vec3 c;
      if(front)c=Lr+(1.-a)*(pl+T*sky);else c=pl+T*(Lr+(1.-a)*sky);
      c*=uBlack;float an=acos(clamp(dot(rd,uFireD),-1.,1.))/uFireR;c+=uFire*(vec3(1.,.46,.13)*exp(-pow(an/.0017,2.))*85.+vec3(1.,.36,.09)*exp(-pow(an/.0062,2.))*2.0+vec3(1.,.31,.07)*exp(-an/.016)*.22);return c;}
    void main(){vec3 ro,rd;camRay(gl_FragCoord.xy,ro,rd);rInit(gl_FragCoord.xy,uSeed);O=vec4(min(bg(rd),vec3(260.)),1);gl_FragDepth=1.;}`,U);
  const cam=new THREE.PerspectiveCamera(38,ctx.asp,.01,100),e=new THREE.Euler(),P=V(),R0=globe(28,60,40),Q=new THREE.Matrix4(),R3=new THREE.Matrix3(),ax=V(),d=V();
  const A=.70,Dist=t=>lerp(3.80,2.22,smoother(.35,2.9,t))-.05*(t+.4);
  // the sun is always just coming round the shoulder of the world; the ground turns with it as we fly
  const El=t=>Math.asin(1/Dist(t))+key([[-.4,-.16],[.25,-.055],[.62,-.004],[.95,.012],[1.6,.030],[2.4,.050],[3.4,.064]],t);
  ax.set(Math.cos(A),-Math.sin(A),0);
  const hearth=V().set(-.112,.112,1).normalize().applyAxisAngle(ax,-(El(2.25)-.29)); // a headland, just above the shore
  return{spp:40,shutter:.5,cap:200,denoise:0,
    look:t=>({exposure:lerp(2.6,1.15,sstep(.30,.95,t)),bloom:.26*(1-.4*sstep(2.7,3.2,t)),halation:.07,streak:.07*(1-sstep(2.3,2.9,t)),streakC:[1,.72,.46],grain:.028*(1-.35*sstep(2.9,3.3,t)),vig:.36,contrast:1.18,sat:1.16,bloomThr:1,streakThr:7}),
    draw(t,target,c){
      const D=Dist(t);U.uD.value=D;const el=El(t);U.uPS.value.set(Math.sin(el)*Math.sin(A),Math.sin(el)*Math.cos(A),-Math.cos(el)).normalize();
      R3.setFromMatrix4(Q.makeRotationAxis(ax,-(el-.29)));U.uPR.value.copy(R0).multiply(R3);P.copy(hearth).applyAxisAngle(ax,el-.29);
      const inc=.150,roll=.165;U.uN.value.set(Math.sin(roll)*Math.cos(inc),Math.cos(roll)*Math.cos(inc),Math.sin(inc)).normalize();
      U.uM1.value.set(-.335,.300,-1).normalize();U.uM2.value.set(-.17,.392,-1).normalize();
      const bl=1-sstep(2.40,3.12,t);U.uBlack.value=bl*bl;U.uSunK.value=lerp(.30,.62,sstep(.4,.95,t));U.uAtm.value=lerp(5,2.6,sstep(.3,1.0,t));U.uMoon.value=1.6;
      U.uFire.value=sstep(1.98,2.45,t)*(1-sstep(3.7,4.75,t))*(1+.22*fbm1(t*9,4)+.10*fbm1(t*23,6));U.uFireR.value=lerp(1,1.7,smoother(2.1,3.35,t));
      d.copy(P);d.z-=D;d.normalize();U.uFireD.value.copy(d);const fy=Math.atan2(d.x,1)*-1,fx=Math.atan2(d.y,1);const aim=smoother(1.9,3.5,t)*.62,up=smoother(.4,2.3,t);
      cam.position.set(0,0,0);cam.quaternion.setFromEuler(e.set(lerp(lerp(-.035,.155,up),fx,aim)+.0016*fbm1(t*1.3,3),lerp(lerp(0,-.06,up),fy,aim)+.0016*fbm1(t*1.1,5),key([[-.4,.03],[3.4,-.02]],t)));cam.fov=key([[-.4,38],[1.8,42],[3.4,37]],t);cam.updateMatrixWorld(true);c.lens(cam,60,0);
      p.u.uTime.value=t;p.cam(cam,target,c).render(r,target);
    }};
}
