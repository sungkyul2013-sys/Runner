// VI. Artificial intelligence. The ember is handed on - to a hand we made - and unfolds into a mind.
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { RayPass, bokehPoints, rng, key, sstep, smoother, lerp, clamp, fbm1, lookAt } from '../lib/util.js';
import { bakeRig, useAO, studioEnv, M4 } from '../lib/pbr.js';
import { buildAndroid, HEAD } from '../lib/android.js';
import { HALL } from '../lib/hall.js';
import { mind } from '../lib/mind.js';

export default async function(ctx){
  const { renderer:r, H }=ctx;const R=rng(21);const P=[];
  const add=(f,k,g,p=[0,0,0],ro=[0,0,0],s=1)=>P.push({f,k,g,m:M4(p,ro,s)});
  const HX=[0,0,Math.PI/2]; // cylinder along x
  const shell=(w,h,l,rad=.03)=>new RoundedBoxGeometry(w,h,l,5,rad);
  // ---- finger builder: chain along -z, bending about +x
  const F=[{n:'i',b:[-.335,.02,-.47],y:.10,L:[.43,.30,.25],w:.155},{n:'m',b:[-.112,.035,-.51],y:.03,L:[.48,.34,.26],w:.160},{n:'r',b:[.112,.03,-.49],y:-.04,L:[.44,.32,.25],w:.155},{n:'p',b:[.325,.005,-.43],y:-.13,L:[.35,.25,.22],w:.138}];
  const TH={n:'t',b:[-.40,-.02,.12],L:[.36,.31,.27],w:.170};
  for(const f of [...F,TH]){f.L.forEach((L,j)=>{const id=f.n+j,w=f.w*(1-.07*j),h=w*.98;
      // joint barrel
      add(id,'dark',new THREE.CylinderGeometry(h*.46,h*.46,w*.74,40),[0,0,0],HX);
      for(const s of[-1,1]){add(id,'steel',new THREE.CylinderGeometry(h*.40,h*.44,.014,40),[s*w*.40,0,0],[0,0,s*-Math.PI/2]);add(id,'dark',new THREE.CylinderGeometry(h*.27,h*.27,.018,32),[s*w*.405,0,0],HX);add(id,'steel',new THREE.CylinderGeometry(h*.12,h*.12,.024,6),[s*w*.408,0,0],HX);
        add(id,'led',new THREE.TorusGeometry(h*.335,.0042,8,48),[s*w*.418,0,0],[0,Math.PI/2,0]);}
      // skeleton + shells
      add(id,'dark',shell(w*.56,h*.50,L-.02,.02),[0,0,-L/2]);
      const l=L-h*(j<2?1.02:.62),z=-(h*.52+l/2);
      if(j<2){add(id,'white',shell(w*.90,h*.40,l,.028),[0,-h*.27,z]);add(id,'white',shell(w*.80,h*.24,l*.86,.022),[0,h*.31,z]);
        add(id,'rubber',shell(w*.66,h*.10,l*.70,.012),[0,h*.43,z]);
        for(const s of[-1,1]){add(id,'copper',new THREE.CylinderGeometry(.0075,.0075,L*.96,12),[s*w*.37,h*.045,-L/2],[Math.PI/2,0,0]);add(id,'steel',new THREE.CylinderGeometry(.0055,.0055,L*.96,10),[s*w*.40,-h*.03,-L/2],[Math.PI/2,0,0]);
          for(const q of[-.36,.36])add(id,'steel',new THREE.CylinderGeometry(.011,.011,.010,6),[s*w*.30,-h*.472,z+l*q],[0,0,0]);}
      } else { // fingertip: ceramic back, soft pad
        add(id,'white',shell(w*.92,h*.44,l,.040),[0,-h*.24,z]);const pad=new THREE.SphereGeometry(1,40,28);add(id,'rubber',pad,[0,h*.10,z-l*.02],[0,0,0],[w*.42,h*.36,l*.50]);
        for(let k=0;k<6;k++)add(id,'dark',new THREE.TorusGeometry(1,.02,6,40,Math.PI),[0,h*.10,z-l*.02+(k-2.5)*l*.12],[0,0,0],[w*.425,h*.366,.05]);}
    });}
  // ---- palm
  add('h','dark',shell(.80,.15,.88,.05),[0,-.01,0]);add('h','white',shell(.86,.12,.70,.05),[0,-.10,.05]);
  add('h','white',shell(.30,.09,.62,.035),[.255,.095,.06],[0,.06,-.05]);add('h','white',shell(.36,.075,.26,.03),[-.12,.085,-.24],[.05,.04,0]);add('h','white',shell(.30,.09,.36,.04),[-.215,.095,.17],[0,-.28,.10]);
  add('h','rubber',shell(.17,.02,.20,.009),[.01,.082,.02]);
  for(const f of F){add('h','dark',shell(f.w*.98,.15,.17,.03),[f.b[0],f.b[1]-.012,f.b[2]+.085]);add('h','white',shell(f.w*.92,.05,.15,.018),[f.b[0],f.b[1]-.085,f.b[2]+.09]);}
  for(let k=0;k<5;k++)add('h','copper',new THREE.TorusGeometry(.05+k*.011,.0032,8,60),[.01,.095,.02],[Math.PI/2,0,0]);
  add('h','led',new THREE.TorusGeometry(.115,.0045,8,80),[.01,.094,.02],[Math.PI/2,0,0]);
  for(const q of[[.36,.11,-.18],[.36,.11,.28],[.15,.13,.30],[-.27,.105,-.32],[.03,.105,-.33],[-.33,.12,.30]])add('h','steel',new THREE.CylinderGeometry(.014,.014,.05,6),q);
  // ---- wrist to face: the body this hand belongs to
  const DROID=buildAndroid((k,g,m)=>P.push({f:'h',k,g,m}),new THREE.Vector3(0,.95,-.36));
  // ---- pose
  const mat4=THREE.Matrix4,X=new THREE.Vector3(1,0,0);
  const pose=(c,sp=0)=>{const o={h:new mat4()};F.forEach((f,i)=>{const cc=c[i];let M=M4(f.b).multiply(new mat4().makeRotationY(f.y*(1+sp)));f.L.forEach((L,j)=>{M=M.clone().multiply(new mat4().makeRotationAxis(X,cc[j]));o[f.n+j]=M;M=M.clone().multiply(M4([0,0,-L]));});});
    let M=M4(TH.b).multiply(new mat4().makeRotationY(1.02)).multiply(new mat4().makeRotationX(.42)).multiply(new mat4().makeRotationZ(-.55));TH.L.forEach((L,j)=>{M=M.clone().multiply(new mat4().makeRotationAxis(X,c[4][j]));o['t'+j]=M;M=M.clone().multiply(M4([0,0,-L]));});return o;};
  const curl=(g,t)=>[0,1,2,3].map(i=>{const w=.03*fbm1(t*1.4,i*5+1),q=clamp(g*1.25-i*.07);return[lerp(.18,.62+i*.05,q)+w,lerp(.22,.74+i*.04,q)+w,lerp(.15,.52,q)+w*.6];}).concat([[lerp(.05,.34,g)+.02*fbm1(t*1.2,40),lerp(.12,.62,g),lerp(.10,.55,g)]]);
  const rig=await bakeRig('android',P,pose(curl(.6,0)),{rays:18,dist:.42,eps:.0015});
  const env=studioEnv(r,[{dir:[-1,.45,-.8],size:[7,22],c:[5,8.5,15],soft:.45},{dir:[-.5,.35,1],size:[9,20],c:[7,12,22],soft:.45},{dir:[1,.3,.3],size:[6,20],c:[14,6.5,2.6],soft:.45},{dir:[1,.3,-.9],size:[5,24],c:[10,5,2.2],soft:.45},{dir:[.1,1,-.25],size:[22,5],c:[2.6,2.7,3.0],soft:.5},{dir:[0,-.5,1],size:[18,6],c:[.30,.28,.30],soft:.5},{dir:[-.4,.1,1],size:[2,18],c:[1.5,1.6,1.9],soft:.5}],{amb:[.010,.010,.013],top:[.02,.022,.03]});
  const mk=(o,a)=>useAO(new THREE.MeshPhysicalMaterial({envMap:env,...o}),a);
  const OU={uOrb:{value:new THREE.Vector4(0,1,0,1)},uOrbC:{value:new THREE.Vector3()},uHI:{value:DROID.HM.clone().invert()},uEye:{value:0}};
  const mats={white:mk({color:new THREE.Color(.64,.62,.59),roughness:.34,metalness:0,clearcoat:.7,clearcoatRoughness:.12},{bounce:[.02,.012,.008],bump:.035,bumpScale:160}),dark:mk({color:new THREE.Color(.018,.019,.022),roughness:.36,metalness:.65},{bump:.05,bumpScale:120}),
    steel:mk({color:new THREE.Color(.62,.63,.66),roughness:.2,metalness:1},{bump:.02,bumpScale:90}),copper:mk({color:new THREE.Color(.95,.46,.24),roughness:.24,metalness:1},{bounce:[.05,.02,.01]}),rubber:mk({color:new THREE.Color(.022,.022,.024),roughness:.62,metalness:0,sheen:.2},{bump:.16,bumpScale:260}),
    glass:mk({color:new THREE.Color(.004,.004,.005),roughness:.045,metalness:0,clearcoat:1,clearcoatRoughness:.02},{uniforms:OU,extraDecl:'uniform vec4 uOrb;uniform vec3 uOrbC;uniform mat4 uHI;uniform float uEye;',extra:`{vec3 Nw=inverseTransformDirection(normal,viewMatrix),Vw=normalize(vWP-cameraPosition),Nf=normalize(mix(Nw,normalize(uOrb.xyz-vWP+vec3(-.6,-.2,-1.2)),.42)),R=reflect(Vw,Nf),oc=vWP-uOrb.xyz;float b=dot(oc,R),d=sqrt(max(dot(oc,oc)-b*b,0.))/uOrb.w,F=.05+.95*pow(1.-max(dot(-Vw,Nw),0.),5.);vec3 q=(oc-R*b)/uOrb.w;
      float w=n_3(q*3.1+vec3(uOrbC.g*3.,0,0)),fl=pow(1.-abs(2.*n_3(q*5.5+w*2.4)-1.),9.);reflectedLight.directSpecular+=step(b,0.)*uOrbC*F*(1.6*exp(-d*d*70.)+smoothstep(1.7,.2,d)*(.22+3.4*fl*exp(-d*1.1))+.10*exp(-d*.8));
      vec3 h=(uHI*vec4(vOP,1.)).xyz;vec2 eq=vec2(max(abs(abs(h.x)-.225)-.016,0.),(h.y-.01)/max(uEye,.04));float ed=length(eq);float en=smoothstep(0.,.35,uEye);totalEmissiveRadiance+=vec3(1.,.80,.58)*en*(3.0*exp(-pow(ed*21.,4.))+.26*exp(-ed*13.));}`}),
    led:new THREE.MeshBasicMaterial({color:new THREE.Color(0,0,0)})};
  const sc=new THREE.Scene(),frames={};for(const g of rig){const m=new THREE.Mesh(g.geo,mats[g.k]);m.matrixAutoUpdate=false;m.frustumCulled=false;m.castShadow=m.receiveShadow=g.k!=='led';sc.add(m);(frames[g.f]||(frames[g.f]=[])).push(m);}
  const C=[.0,.95,-.36];
  const sp=new THREE.SpotLight(0xffffff,1,6,1.35,.6,2);sp.castShadow=true;sp.shadow.mapSize.set(1024,1024);sp.shadow.camera.near=.05;sp.shadow.bias=-.0015;sp.shadow.normalBias=.012;sc.add(sp,sp.target);
  const pl=new THREE.PointLight(0xffffff,1,5,2);sc.add(pl);
  const key2=new THREE.SpotLight(0xffffff,1,30,.52,.9,2);key2.castShadow=true;key2.shadow.mapSize.set(1024,1024);key2.shadow.camera.near=.9;key2.shadow.bias=-.002;key2.shadow.normalBias=.02;sc.add(key2,key2.target);
  const back=new THREE.DirectionalLight(0xffffff,1);sc.add(back,back.target);
  const MIND=await mind(ctx);
  const bg=new RayPass(HALL+`uniform vec3 C;uniform float g;void main(){vec3 ro,rd;lensRay(gl_FragCoord.xy,ro,rd);vec3 c=hall(ro,rd);
     vec3 o=ro-C;float b=dot(o,rd);float d=sqrt(max(dot(o,o)-b*b,0.));c+=vec3(1.,.40,.13)*g*(.0055/(d*d+.10));O=vec4(c,1);}`,{C:{value:new THREE.Vector3(...C)},g:{value:0},uWake:{value:-100},uLit:{value:1}});
  const cam=new THREE.PerspectiveCamera(38,ctx.asp,.02,60);const tmp=new THREE.Vector3();
  return {spp:48,shutter:.36,denoise:.4,
    look:t=>({exposure:1.06,bloom:.32,halation:.07,streak:.18,streakC:[1,.6,.32],grain:.032,vig:.5,contrast:1.22,sat:1.1,bloomThr:.8,streakThr:2.6}),
    draw(t,target,c){
      const g=smoother(.55,2.25,t);const fr=pose(curl(smoother(-.1,1.75,t)*.80,t),.35*(1-g)+.25*g);const lift=.018*Math.sin(t*1.4);
      for(const f in frames)for(const m of frames[f]){m.matrix.copy(fr[f]);m.matrixWorldNeedsUpdate=true;}
      const e=[lerp(.02,C[0],g),lerp(key([[-.3,1.25],[.2,.62],[.55,.45],[.8,.44]],Math.min(t,.8)),C[1],g)+lift,lerp(-.10,C[2],g)];
      const G2=smoother(.50,2.30,t);const S=lerp(.18,.86,smoother(.50,2.05,t));OU.uEye.value=sstep(1.05,1.32,t)*(1-.95*Math.exp(-Math.pow((t-1.62)/.035,2)));const I=lerp(.55,2.6,g)*(1+.10*fbm1(t*10,3))*sstep(-.4,.1,t);
      const jx=()=>(c.rnd()-.5)*lerp(.02,.42,g);sp.position.set(e[0]+jx(),e[1]+jx()*.6,e[2]+jx());sp.target.position.set(0,-.4,-.1);sp.color.setRGB(1,.50,.20);sp.intensity=I*2.3;pl.position.set(e[0],e[1],e[2]);pl.color.setRGB(1,.50,.20);pl.intensity=I*.55;
      key2.position.set(e[0],e[1]+.05,e[2]);key2.target.position.copy(HEAD.c).add(tmp.set(.15,-.75,.3));key2.color.setRGB(1,.52,.22);key2.intensity=I*13.*sstep(.2,1.2,t);back.position.set(18,9,24);back.target.position.set(0,0,0);back.color.setRGB(.60,.80,1);back.intensity=1.5;
      OU.uOrb.value.set(e[0],e[1],e[2],S);OU.uOrbC.value.set(1,.50,.20).multiplyScalar(I);OU.uOrbC.value.y=.5*I;
      const led=.25+1.6*sstep(.5,1.3,t);mats.led.color.setRGB(1.6*led,.62*led,.20*led);
      const a=key([[-.3,-1.30],[.5,-1.16],[1.2,-.90],[1.8,-.74],[2.4,-.60],[2.67,-.55],[3,-.52]],t),d=key([[-.3,1.25],[.5,1.72],[1.2,2.75],[1.8,3.45],[2.25,3.05],[2.67,1.45],[3,.8]],t),el=key([[-.3,.08],[.6,.10],[1.3,.06],[1.9,.0],[2.67,.02],[3,.04]],t);
      const tg=[lerp(-.05,e[0],.6),lerp(key([[-.3,.42],[.5,.40],[1.2,.95],[1.8,1.34],[2.3,1.12],[2.67,.72]],t),e[1],smoother(2.1,2.7,t)),lerp(-.30,e[2],.6)];
      const ps_=[tg[0]+Math.sin(a)*Math.cos(el)*d,lerp(tg[1],.66,.72)+Math.sin(el)*d,tg[2]-Math.cos(a)*Math.cos(el)*d];cam.fov=key([[-.3,34],[.6,35],[1.6,42],[2.3,41],[2.67,38]],t);
      lookAt(cam,ps_,[tg[0]+.10*sstep(.6,1.6,t)*(1-sstep(2.2,2.7,t)),tg[1],tg[2]+.42*sstep(.6,1.6,t)*(1-sstep(2.2,2.7,t))],key([[-.3,.12],[1,.0],[2.67,-.04]],t)+.004*fbm1(t*2,8));
      const camD=Math.hypot(cam.position.x-e[0],cam.position.y-e[1],cam.position.z-e[2]);const foc=lerp(camD,Math.max(.25,camD-S*.35),g);const ap=.020;c.lens(cam,foc,ap);
      bg.u.uTime.value=t;bg.u.C.value.set(...e);bg.u.g.value=I;bg.u.uWake.value=lerp(-60,640,Math.pow(sstep(.75,2.5,t),1.5));bg.u.uLit.value=.95;bg.u.uLens.value.set(foc,.028,0);bg.cam(cam,target,c).render(r,target);r.autoClear=false;r.setRenderTarget(target);r.clearDepth();r.render(sc,cam);
      MIND.draw(r,cam,target,c,{t,o:e,S:S*1.0,g:G2,I:lerp(.55,1,g),H,foc,ap:.034});r.autoClear=true;
    }};
}
