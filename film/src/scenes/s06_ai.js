// VI. Artificial intelligence. The ember is handed on - to a hand we made - and unfolds into a mind.
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { RayPass, bokehPoints, rng, key, sstep, smoother, lerp, clamp, fbm1, lookAt } from '../lib/util.js';
import { bakeRig, useAO, studioEnv, M4 } from '../lib/pbr.js';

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
  // ---- wrist + forearm
  add('h','dark',new THREE.CylinderGeometry(.235,.25,.22,64),[0,-.02,.53],[Math.PI/2,0,0],[1.18,1,.62]);
  for(let k=0;k<5;k++)add('h',k%2?'steel':'dark',new THREE.TorusGeometry(.262,.017,14,90),[0,-.02,.47+k*.042],[0,0,0],[1.18,.64,1]);
  add('h','white',new THREE.CylinderGeometry(.30,.36,1.3,72,1),[0,-.05,1.38],[Math.PI/2,0,0],[1.12,1,.74]);
  for(let k=0;k<9;k++){const a=-.9+k*.225;const x=Math.sin(a)*.27,y=.02+Math.cos(a)*.155;add('h',k%3?'rubber':'copper',new THREE.TubeGeometry(new THREE.CatmullRomCurve3([[x*.9,y*.65,.38],[x*1.02,y*1.0+.02,.52],[x*1.1,y*1.2,.68],[x*1.12,y*1.22,.9]].map(p=>new THREE.Vector3(...p))),40,.0125,10),[0,0,0]);}
  for(const s of[-1,1]){add('h','steel',new THREE.CylinderGeometry(.018,.018,.42,20),[s*.30,-.05,.56],[Math.PI/2,0,0]);add('h','dark',new THREE.CylinderGeometry(.030,.030,.20,20),[s*.30,-.05,.70],[Math.PI/2,0,0]);}
  // ---- pose
  const mat4=THREE.Matrix4,X=new THREE.Vector3(1,0,0);
  const pose=(c,sp=0)=>{const o={h:new mat4()};F.forEach((f,i)=>{const cc=c[i];let M=M4(f.b).multiply(new mat4().makeRotationY(f.y*(1+sp)));f.L.forEach((L,j)=>{M=M.clone().multiply(new mat4().makeRotationAxis(X,cc[j]));o[f.n+j]=M;M=M.clone().multiply(M4([0,0,-L]));});});
    let M=M4(TH.b).multiply(new mat4().makeRotationY(1.02)).multiply(new mat4().makeRotationX(.42)).multiply(new mat4().makeRotationZ(-.55));TH.L.forEach((L,j)=>{M=M.clone().multiply(new mat4().makeRotationAxis(X,c[4][j]));o['t'+j]=M;M=M.clone().multiply(M4([0,0,-L]));});return o;};
  const curl=(g,t)=>[0,1,2,3].map(i=>{const w=.03*fbm1(t*1.4,i*5+1),q=clamp(g*1.25-i*.07);return[lerp(.18,.62+i*.05,q)+w,lerp(.22,.74+i*.04,q)+w,lerp(.15,.52,q)+w*.6];}).concat([[lerp(.05,.34,g)+.02*fbm1(t*1.2,40),lerp(.12,.62,g),lerp(.10,.55,g)]]);
  const rig=await bakeRig('hand',P,pose(curl(.6,0)),{rays:32,dist:.34,eps:.0015});
  const env=studioEnv(r,[{dir:[-1,.45,-.8],size:[7,22],c:[5,8.5,15],soft:.45},{dir:[-.5,.35,1],size:[9,20],c:[7,12,22],soft:.45},{dir:[1,.3,.3],size:[6,20],c:[14,6.5,2.6],soft:.45},{dir:[1,.3,-.9],size:[5,24],c:[10,5,2.2],soft:.45},{dir:[.1,1,-.25],size:[22,5],c:[2.6,2.7,3.0],soft:.5},{dir:[0,-.5,1],size:[18,6],c:[.30,.28,.30],soft:.5},{dir:[-.4,.1,1],size:[2,18],c:[1.5,1.6,1.9],soft:.5}],{amb:[.010,.010,.013],top:[.02,.022,.03]});
  const mk=(o,a)=>useAO(new THREE.MeshPhysicalMaterial({envMap:env,...o}),a);
  const seam=`{float g_=0.;}`;
  const mats={white:mk({color:new THREE.Color(.64,.62,.59),roughness:.34,metalness:0,clearcoat:.7,clearcoatRoughness:.12},{bounce:[.02,.012,.008],bump:.035,bumpScale:160}),dark:mk({color:new THREE.Color(.018,.019,.022),roughness:.36,metalness:.65},{bump:.05,bumpScale:120}),
    steel:mk({color:new THREE.Color(.62,.63,.66),roughness:.2,metalness:1},{bump:.02,bumpScale:90}),copper:mk({color:new THREE.Color(.95,.46,.24),roughness:.24,metalness:1},{bounce:[.05,.02,.01]}),rubber:mk({color:new THREE.Color(.022,.022,.024),roughness:.62,metalness:0,sheen:.2},{bump:.16,bumpScale:260}),
    led:new THREE.MeshBasicMaterial({color:new THREE.Color(0,0,0)})};
  const sc=new THREE.Scene(),frames={};for(const g of rig){const m=new THREE.Mesh(g.geo,mats[g.k]);m.matrixAutoUpdate=false;m.frustumCulled=false;m.castShadow=m.receiveShadow=g.k!=='led';sc.add(m);(frames[g.f]||(frames[g.f]=[])).push(m);}
  const C=[.0,.70,-.34];
  const sp=new THREE.SpotLight(0xffffff,1,6,1.35,.6,2);sp.castShadow=true;sp.shadow.mapSize.set(1024,1024);sp.shadow.camera.near=.05;sp.shadow.bias=-.0015;sp.shadow.normalBias=.012;sc.add(sp,sp.target);
  const pl=new THREE.PointLight(0xffffff,1,5,2);sc.add(pl);
  // ---- the mind: layered nodes, nearest-neighbour synapses, travelling activations
  const N=1150,nodes=[];for(let i=0;i<N;i++){const y=1-2*(i+.5)/N,ph=i*2.39996,s=Math.sqrt(1-y*y);const L=[.42,.70,1][i%3]*(1+.05*(R()-.5));nodes.push({p:[Math.cos(ph)*s*L,y*L,Math.sin(ph)*s*L],a:R(),l:i%3});}
  const edges=[];nodes.forEach((n,i)=>{const d=nodes.map((m,j)=>[j,Math.hypot(n.p[0]-m.p[0],n.p[1]-m.p[1],n.p[2]-m.p[2])]).filter(x=>x[0]>i&&x[1]<.5).sort((a,b)=>a[1]-b[1]);for(const [j] of d.slice(0,3))edges.push([i,j,R()]);if(R()<.16&&d.length>9)edges.push([i,d[7+(R()*Math.min(40,d.length-8)|0)][0],R()]);});
  const pt=bokehPoints(9000),ps=new THREE.Scene();ps.add(pt);
  const hall=[];for(let s=-1;s<=1;s+=2)for(let i=0;i<26;i++)for(let j=0;j<11;j++){if(R()<.35)continue;hall.push([s*(2.6+R()*.2),-1.4+j*.42,1.6+i*.85,R(),R()]);}
  const bg=new RayPass(`uniform vec3 C;uniform float g;void main(){vec3 ro,rd;camRay(gl_FragCoord.xy,ro,rd);float f=fbm3(rd*2.6+vec3(uTime*.12,0,0),5);vec3 c=vec3(.006,.009,.016)*(.4+1.4*f)+vec3(.012,.026,.055)*pow(max(-rd.x*.6-rd.z*.6+.1,0.),3.)*(.3+1.2*f);
     vec3 o=ro-C;float b=dot(o,rd);float d=sqrt(max(dot(o,o)-b*b,0.));c+=vec3(1.,.40,.13)*g*(.012/(d*d+.12))*(.5+.9*f);O=vec4(c,1);}`,{C:{value:new THREE.Vector3(...C)},g:{value:0}});
  const cam=new THREE.PerspectiveCamera(34,ctx.asp,.02,60);const tmp=new THREE.Vector3();
  return {spp:48,shutter:.42,
    look:t=>({exposure:1.06,bloom:.32,halation:.07,streak:.18,streakC:[1,.6,.32],grain:.032,vig:.5,contrast:1.22,sat:1.1,bloomThr:.8,streakThr:2.6}),
    draw(t,target,c){
      const g=smoother(.55,2.25,t);const fr=pose(curl(smoother(-.1,1.75,t),t),.35*(1-g));const lift=.018*Math.sin(t*1.4);
      for(const f in frames)for(const m of frames[f]){m.matrix.copy(fr[f]);m.matrixWorldNeedsUpdate=true;}
      const e=[lerp(.02,C[0],g),lerp(key([[-.3,1.25],[.2,.62],[.55,.45],[.8,.44]],Math.min(t,.8)),C[1],g)+lift,lerp(-.10,C[2],g)];
      const S=lerp(.018,.44,Math.pow(g,1.25))*(1+.02*Math.sin(t*6));const I=lerp(.55,2.6,g)*(1+.10*fbm1(t*10,3))*sstep(-.4,.1,t);
      const jx=()=>(c.rnd()-.5)*S*.9;sp.position.set(e[0]+jx(),e[1]+jx()*.6,e[2]+jx());sp.target.position.set(0,-.4,-.1);sp.color.setRGB(1,.50,.20);sp.intensity=I*2.3;pl.position.set(e[0],e[1],e[2]);pl.color.setRGB(1,.50,.20);pl.intensity=I*.55;
      const led=.25+1.6*sstep(.5,1.3,t);mats.led.color.setRGB(1.6*led,.62*led,.20*led);
      const a=key([[-.3,-1.28],[.6,-1.12],[1.5,-.86],[2.67,-.46],[3,-.38]],t),d=key([[-.3,1.25],[.6,1.65],[1.6,2.25],[2.3,2.05],[2.67,1.30],[3,.8]],t),el=key([[-.3,.06],[.7,.13],[1.6,.20],[2.67,.12],[3,.08]],t);
      const tg=[lerp(-.05,e[0],.6),lerp(key([[-.3,.42],[.6,.36],[1.6,.42],[2.4,.60]],t),e[1],smoother(1.9,2.7,t)),lerp(-.30,e[2],.6)];
      lookAt(cam,[tg[0]+Math.sin(a)*Math.cos(el)*d,tg[1]+Math.sin(el)*d,tg[2]-Math.cos(a)*Math.cos(el)*d],tg,key([[-.3,.14],[1,.0],[2.67,-.06]],t)+.004*fbm1(t*2,8));
      const camD=Math.hypot(cam.position.x-e[0],cam.position.y-e[1],cam.position.z-e[2]);const foc=lerp(camD,Math.max(.25,camD-S*.8),g);const ap=.020;c.lens(cam,foc,ap);
      bg.u.uTime.value=t;bg.u.C.value.set(...e);bg.u.g.value=I;bg.cam(cam,target,c).render(r,target);r.autoClear=false;r.setRenderTarget(target);r.clearDepth();r.render(sc,cam);
      let n=0;const rot=t*.55,cr=Math.cos(rot),sr=Math.sin(rot),ct=Math.cos(.35),st=Math.sin(.35);const W=nodes.map(q=>{const grow=smoother(q.l*.16,q.l*.16+.62,g);const x=q.p[0]*cr-q.p[2]*sr,z=q.p[0]*sr+q.p[2]*cr,y=q.p[1];return[e[0]+x*S*grow,e[1]+(y*ct-z*st)*S*grow,e[2]+(y*st+z*ct)*S*grow];});
      const act=(p,k)=>{const d=p[0]*.7+p[1]*1.1-p[2]*.5;return Math.pow(.5+.5*Math.sin(d*5.5-t*7+k*1.2),8);};
      const ed=sstep(.05,.5,g);if(ed>0)for(const [i,j,k] of edges){const A=W[i],B=W[j];const v=(act(nodes[i].p,k)*1.5+.10)*ed;const cc=k>.82?[.35,.6,1.1]:[1,.46,.17];pt.setP(n++,A[0],A[1],A[2],.0015,cc[0]*v*6.,cc[1]*v*6.,cc[2]*v*6.,1,B[0]-A[0],B[1]-A[1],B[2]-A[2]);}
      nodes.forEach((q,i)=>{const v=(.35+5.5*act(q.p,q.a))*sstep(0,.35,g);if(v>0.01)pt.setP(n++,W[i][0],W[i][1],W[i][2],.0030+.0026*q.a,v,v*.56,v*.26,1);});
      const co=lerp(7,3.2,g);pt.setP(n++,...e,lerp(.016,.055,g),co*2.6,co*1.35,co*.5,1);pt.setP(n++,...e,lerp(.10,.42,g),lerp(.7,.55,g),lerp(.24,.20,g),lerp(.06,.05,g),1);
      for(const q of hall){const b=Math.pow(.5+.5*Math.sin(t*(4+q[3]*14)+q[4]*40),2);const w=q[3]>.72;pt.setP(n++,q[0],q[1],q[2],.016,(w?2.6:.45)*b+.05,(w?1.05:1.0)*b+.05,(w?.32:2.4)*b+.08,.9);}
      const u=pt.material.uniforms;u.uPx.value=1/H;u.uFocus.value=foc;u.uAperture.value=.05;u.uMaxCoc.value=.05;pt.commit(n);r.render(ps,cam);r.autoClear=true;
    }};
}
