// IV. Matter. Inside the synapse there is only probability; pull back and it hangs in a golden cryostat.
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { RayPass, bokehPoints, rng, key, sstep, smoother, lerp, clamp, fbm1, lookAt } from '../lib/util.js';
import { bakeParts, useAO, studioEnv, M4 } from '../lib/pbr.js';

export default async function(ctx){
  const { renderer:r, H }=ctx;const R=rng(12);const parts=[];
  const cyl=(k,rt,rb,h,p,seg=24,rot=[0,0,0])=>parts.push({g:new THREE.CylinderGeometry(rt,rb,h,seg),m:M4(p,rot),k});
  const lathe=(k,pts,seg=128,y=0)=>parts.push({g:new THREE.LatheGeometry(pts.slice().reverse().map(p=>new THREE.Vector2(p[0],p[1])),seg),m:M4([0,y,0]),k});
  const tube=(k,pts,rad,seg=40,rs=8)=>parts.push({g:new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts.map(p=>new THREE.Vector3(...p)),false,'centripetal'),seg,rad,rs,false),k});
  const levels=[[2.35,.74],[1.78,.68],[1.22,.58],[.76,.47],[.36,.36],[.04,.27]];
  levels.forEach(([y,rad],i)=>{const h=.026,b=.006,ri=.05;
    lathe('gold',[[ri,h/2],[rad-.03,h/2],[rad-.026,h/2+.004],[rad-b,h/2+.004],[rad,h/2-b],[rad,-h/2+b],[rad-b,-h/2],[ri,-h/2]],160,y);
    const nb=Math.round(rad*46);for(let k=0;k<nb;k++){const a=k/nb*6.28318;cyl('steel',.0062,.0062,.012,[Math.cos(a)*(rad-.016),y+h/2+.009,Math.sin(a)*(rad-.016)],6);cyl('steel',.0062,.0062,.012,[Math.cos(a)*(rad-.016),y-h/2-.005,Math.sin(a)*(rad-.016)],6);}
    for(let k=0;k<8;k++){const a=(k+.5)/8*6.28318+i*.2,q=rad*.60;lathe;parts.push({g:new THREE.TorusGeometry(.034,.007,10,28),m:M4([Math.cos(a)*q,y+h/2,Math.sin(a)*q],[Math.PI/2,0,0]),k:'gold'});cyl('dark',.031,.031,.03,[Math.cos(a)*q,y,Math.sin(a)*q],20);}
    if(i<levels.length-1){const [y2,r2]=levels[i+1],rr=r2-.045;const nr=i<2?6:4;
      for(let k=0;k<nr;k++){const a=k/nr*6.28318+i*.5;const p=[Math.cos(a)*rr,(y+y2)/2,Math.sin(a)*rr];cyl(k%2?'steel':'gold',.0115,.0115,y-y2,p,16);for(const e of[y-.03,y2+.03])cyl('gold',.021,.021,.03,[p[0],e,p[2]],18);}
      // coax looms: thin lines with a stress-relief S-bend, in arcs
      const groups=5+(i%2);for(let g=0;g<groups;g++){const a0=g/groups*6.28318+i*.7;const n=9;for(let k=0;k<n;k++){const a=a0+(k-n/2)*.050/r2*.5,q=r2*.74;const x=Math.cos(a),z=Math.sin(a),d=.05+.012*(k%2);const m=(y+y2)/2,s=k%2?1:-1;
        tube(g%3===0?'copper':'coax',[[x*q,y,z*q],[x*q,m+.10,z*q],[x*(q+d),m+.045,z*(q+d)],[x*(q+d),m-.02,z*(q+d)],[x*q,m-.07,z*q],[x*q,y2,z*q]],.0048,30,7);
        cyl('gold',.0098,.0098,.045,[x*q,y2+.06,z*q],10);cyl('gold',.0075,.0075,.020,[x*q,y-.032,z*q],6);}}
      // attenuator / amplifier cans
      for(let k=0;k<4;k++){const a=k/4*6.28318+.9+i*.35,q=r2*.36,h2=(y-y2)*(.32+R()*.22),w=.036+R()*.026;const c=['gold','copper','steel'][Math.floor(R()*3)];lathe;parts.push({g:new RoundedBoxGeometry(w*2,h2,w*2,3,.006),m:M4([Math.cos(a)*q,y2+h2/2+.015,Math.sin(a)*q],[0,-a,0]),k:c});}}
    });
  // helical heat exchanger around the still, mixing chamber
  {const p=[];for(let k=0;k<=260;k++){const u=k/260,a=u*6.28318*9;p.push([Math.cos(a)*.155,1.30+u*.38,Math.sin(a)*.155]);}tube('steel',p,.0105,900,9);
   const q=[];for(let k=0;k<=220;k++){const u=k/220,a=u*6.28318*7;q.push([Math.cos(a)*.10,.82+u*.30,Math.sin(a)*.10]);}tube('copper',q,.0095,700,9);}
  lathe('gold',[[0,.17],[.085,.165],[.115,.14],[.122,.11],[.122,-.05],[.112,-.07],[0,-.075]],96,.24-.02);
  // qubit stage: bracket, package, chip
  cyl('gold',.020,.020,.20,[-.105,-.07,0],20);cyl('gold',.020,.020,.20,[.105,-.07,0],20);
  parts.push({g:new RoundedBoxGeometry(.30,.024,.13,4,.006),m:M4([0,-.175,0]),k:'gold'});parts.push({g:new RoundedBoxGeometry(.24,.30,.018,4,.006),m:M4([0,-.33,0]),k:'copper'});
  for(const s of[-1,1])for(let k=0;k<9;k++){const x=(k-4)*.024;cyl('gold',.0068,.0068,.026,[x,-.235,s*.018],6,[Math.PI/2,0,0]);tube('coax',[[x,-.235,s*.034],[x*1.05,-.20,s*.075],[x*1.3,-.10,s*.12],[x*1.7,.03,s*.17]],.0038,24,6);}
  parts.push({g:new RoundedBoxGeometry(.17,.17,.012,3,.004),m:M4([0,-.355,.014]),k:'gold'});
  const G=await bakeParts('quantum',parts,{rays:36,dist:.42,eps:.0015});
  const env=studioEnv(r,[
    {dir:[1,.35,.5],size:[7,30],c:[26,17,9.5],soft:.4},{dir:[-1,.2,.35],size:[4,32],c:[7,11,20],soft:.4},{dir:[-.3,.15,-1],size:[16,3],c:[20,11,5],soft:.45},
    {dir:[.2,1,.1],size:[12,12],c:[8,6.2,4.6],soft:.4},{dir:[.5,-.8,.6],size:[14,2.4],c:[9,4.2,1.7],soft:.4},{dir:[.35,.1,1],size:[1.3,24],c:[30,24,18],soft:.4},{dir:[.1,-1,.25],size:[26,20],c:[2.1,1.15,.5],soft:.5},{dir:[-.8,-.7,.5],size:[10,9],c:[4.5,2.3,.9],soft:.5}],{amb:[.05,.03,.018],top:[.05,.045,.05]});
  const mk=(c,ro,o={})=>useAO(new THREE.MeshPhysicalMaterial({color:new THREE.Color(...c),metalness:o.m??1,roughness:ro,envMap:env,envMapIntensity:1}),{bounce:o.b||[.10,.05,.018],bump:o.bump??.05,bumpScale:o.bs??60});
  const mats={gold:mk([1.0,.66,.28],.17,{bump:.035,bs:90}),copper:mk([.95,.46,.28],.22),steel:mk([.72,.73,.75],.2,{b:[.05,.03,.02]}),coax:mk([.80,.72,.60],.26,{bump:0}),dark:mk([.02,.02,.02],.5,{m:.3})};
  const sc=new THREE.Scene();for(const k in G){const m=new THREE.Mesh(G[k],mats[k]);m.frustumCulled=false;sc.add(m);}
  const qp=new THREE.PointLight(0x8fc4ff,0,2.2,2);qp.position.set(0,-.36,.16);sc.add(qp);
  // the die with resonators
  const die=new THREE.Mesh(new THREE.PlaneGeometry(.12,.12),new THREE.ShaderMaterial({uniforms:{t:{value:0},g:{value:1}},vertexShader:'varying vec2 u;varying vec3 p;void main(){u=uv;p=(modelMatrix*vec4(position,1.)).xyz;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader:`varying vec2 u;varying vec3 p;uniform float t,g;void main(){vec2 q=(u-.5)*7.;vec2 c=fract(q)-.5,i=floor(q);float d=length(c);float ring=smoothstep(.03,.0,abs(d-.22));float cr=smoothstep(.02,.0,min(abs(c.x),abs(c.y)))*step(.22,d);
     float m=smoothstep(.03,0.,abs(sin(q.x*22.)*.06+fract(q.y*2.)-.5))*.25;float ph=.5+.5*sin(t*9.+i.x*2.1+i.y*3.7);vec3 v=normalize(cameraPosition-p);vec3 ir=.5+.5*cos(6.283*(vec3(0.,.33,.67)+dot(v,vec3(.4,.6,1.))*1.7));
     vec3 col=vec3(.012,.018,.03)+ir*.04+(ring*(.5+2.5*ph)+cr*.5+m*.3)*vec3(.35,.7,1.3)*g+exp(-d*d*28.)*ph*vec3(.5,.9,1.6)*g*1.6;gl_FragColor=vec4(col,1.);}`}));die.position.set(0,-.355,.0215);sc.add(die);
  // the wave function: superposed hydrogen-like orbitals, rendered as a probability cloud
  const psi=new RayPass(/*glsl*/`
    uniform vec3 C;uniform float S,amp,mx;
    vec2 wave(vec3 p,float t){float r=length(p)+1e-4;vec3 n=p/r;float c=n.y,ph=atan(n.z,n.x);
      float R32=r*r*exp(-r/1.5),R43=r*r*r*exp(-r/1.75)*.33,R31=r*(4.-r*.9)*exp(-r/1.6)*.55,R21=r*exp(-r*.8);
      vec2 a=R32*(3.*c*c-1.)*vec2(cos(t*1.0),sin(t*1.0));
      vec2 b=R43*(1.-c*c)*c*vec2(cos(2.*ph-t*2.3),sin(2.*ph-t*2.3))*4.6;
      vec2 d=R31*c*vec2(cos(-t*1.7),sin(-t*1.7))*1.4;vec2 e=R43*pow(1.-c*c,1.5)*vec2(cos(3.*ph+t*2.9),sin(3.*ph+t*2.9))*1.8;
      return mix(a*.9+d*.55,b+e*.75+a*.3,mx);}
    void main(){vec3 ro,rd;camRay(gl_FragCoord.xy,ro,rd);vec3 o=(ro-C)/S;float b=dot(o,rd),c=dot(o,o)-120.;float D=b*b-c;vec3 col=vec3(0);
      if(D>0.&&amp>.002){D=sqrt(D);float ta=max(-b-D,0.),tb=-b+D;const int N=46;float ds=(tb-ta)/float(N);float j=dither();
        for(int i=0;i<N;i++){float t=ta+(float(i)+j)*ds;vec3 p=o+rd*t;vec2 w=wave(p,uTime*2.2);float P=dot(w,w);float ph=atan(w.y,w.x);
          P=P/(1.+P*.9);float fr=.5+.5*cos(ph*2.+length(p)*4.2-uTime*8.);float g=P*(.35+1.3*fr*fr);
          float gr=h31(floor(p*17.)+floor(uTime*24.));g*=.55+2.2*step(.90,gr)*smoothstep(.0,.25,P)+.25*gr;
          vec3 cc=mix(vec3(.16,.42,1.),vec3(1.,.42,.13),.5+.5*cos(ph));col+=cc*g*ds;}
        col*=amp;float d2=dot(o+rd*max(-b,0.),o+rd*max(-b,0.));col+=vec3(1.,.8,.6)*amp*.9*exp(-d2*9.);}
      O=vec4(col,1.);}`,{C:{value:new THREE.Vector3(0,-.355,.05)},S:{value:.02},amp:{value:1},mx:{value:0}},{blending:THREE.AdditiveBlending,transparent:true});
  // the laboratory around the machine: instrument racks, gantry, ceiling panels, polished floor; thrown out of focus by the lens
  const haze=new RayPass(/*glsl*/`uniform float uL;
    vec3 rack(vec2 p,float s){float id=floor(p.x/.62);vec2 q=vec2(fract(p.x/.62)*.62-.31,p.y);float a=h21(vec2(id,s));vec3 c=vec3(.012,.014,.018);if(p.y>2.1)return vec3(.010,.011,.013)*(1.+2.*step(.93,fract(p.x*1.3)))+vec3(.55,.75,1.)*.10*smoothstep(.10,.0,abs(p.y-2.25));
      float in_=step(abs(q.x),.265)*step(.08,q.y)*step(q.y,2.02);float u=floor(q.y/.115),h=h21(vec2(u,id+s*7.));vec2 r=vec2(q.x,fract(q.y/.115)*.115);c+=in_*vec3(.030,.034,.040)*(.4+h)*step(.008,r.y);
      if(in_>.5){if(h>.80){float tr=smoothstep(.012,.0,abs(r.y-.058-.026*sin(r.x*(40.+90.*a)+uTime*6.+h*30.)))*step(abs(r.x+.08),.13);c+=(h>.92?vec3(1.,.50,.16):vec3(.30,.85,1.))*(tr*1.3+.16*step(abs(r.x+.08),.14));}
        float k=floor(r.x/.022);float b=h21(vec2(k+u*31.,id+s));float d=length(vec2(r.x-(k+.5)*.022,r.y-.03));c+=mix(mix(vec3(.15,.9,.6),vec3(.3,.6,1.),step(.5,b)),vec3(1.,.42,.10),step(.72,b))*1.5*step(.74,b)*exp(-d*d*9000.)*(.35+.65*step(.4,fract(uTime*(1.+4.*b)+b*17.)))*step(h,.8);}
      c+=vec3(.55,.75,1.)*.55*smoothstep(.012,.004,abs(abs(q.x)-.300))*step(.60,a)*step(q.y,2.05);return c;}
    vec3 lab(vec3 ro,vec3 rd,out float T,out bool fl){vec3 lo=vec3(-3.7,-1.25,-4.4),hi=vec3(3.7,2.6,4.4);vec3 iv=1./(rd+1e-6),t=max((lo-ro)*iv,(hi-ro)*iv);T=min(t.x,min(t.y,t.z));vec3 p=ro+rd*T;fl=false;vec3 c;
      if(T==t.x)c=rack(vec2(p.z,p.y+1.25),sign(rd.x)+2.);else if(T==t.z)c=rack(vec2(p.x+.3,p.y+1.25),sign(rd.z)+5.);
      else if(rd.y>0.){vec2 q=abs(vec2(abs(p.x)-1.75,(fract(p.z/1.9)-.5)*1.9));c=vec3(.006)+vec3(.62,.80,1.)*1.9*step(q.x,.13)*step(q.y,.78);c+=vec3(.03)*step(abs(abs(p.x)-.9),.03);}
      else{fl=true;c=vec3(.010,.011,.013)*(.7+.6*fbm2(p.xz*2.,3));c+=vec3(.55,.72,1.)*.020*exp(-dot(p.xz,p.xz)*.12);}
      return mix(c,vec3(.040,.046,.056),1.-exp(-T*.085));}
    void main(){vec3 ro,rd;lensRay(gl_FragCoord.xy,ro,rd);float f=fbm3(rd*3.+vec3(uTime*.1),4);vec3 c=vec3(.020,.012,.007)*(.4+1.2*f)*(1.1-rd.y*.6)+vec3(.05,.022,.008)*pow(max(dot(rd,normalize(vec3(.4,.5,-1.))),0.),6.)*(.5+f);
      if(uL>0.){float T;bool fl;vec3 l=lab(ro,rd,T,fl);if(fl){vec3 p=ro+rd*T,r=normalize(vec3(rd.x,-rd.y,rd.z)+(vec3(h21(gl_FragCoord.xy+uSeed),0.,h21(gl_FragCoord.yx+uSeed*3.))-vec3(.5,0.,.5))*.05);float T2;bool f2;l+=lab(p,r,T2,f2)*(.05+.95*pow(1.-max(-rd.y,0.),5.))*.9;}
        l+=vec3(1.,.46,.16)*.030*exp(-length(cross(rd,vec3(0,.6,.05)-ro))*1.3);l*=.55+.75*exp(-pow(rd.y*1.9+.25,2.));c=mix(c,l*1.25,uL);}O=vec4(c,1);}`,{uL:{value:0}});
  const pt=bokehPoints(260),ps=new THREE.Scene();ps.add(pt);const D=[...Array(240)].map(()=>[(R()-.5)*3.2,R()*3.2-.9,(R()-.5)*3.2,R()*6.28,R()]);
  const cam=new THREE.PerspectiveCamera(40,ctx.asp,.004,40);
  return {spp:104,shutter:.36,denoise:.32,
    look:t=>({exposure:1.05,bloom:.30,halation:.07,streak:.22,streakC:[1,.72,.42],grain:.032,vig:.5,contrast:1.24,sat:1.08,bloomThr:.8,streakThr:2.2}),
    draw(t,target,c){
      const u=clamp((t+.3)/2.5);const d=Math.exp(key([[-.3,Math.log(.105)],[.55,Math.log(.16)],[1.15,Math.log(.95)],[1.75,Math.log(1.95)],[2.3,Math.log(2.2)]],t));
      const a=key([[-.3,-.35],[.5,.05],[1.3,.62],[2.3,1.15]],t),el=key([[-.3,.12],[.6,-.02],[1.3,-.46],[1.8,-.30],[2.3,-.16]],t);
      const ty=key([[-.3,-.355],[.6,-.350],[1.2,-.02],[1.75,.62],[2.3,.86]],t);
      const pos=[Math.sin(a)*Math.cos(el)*d,ty+Math.sin(el)*d*.75,.05+Math.cos(a)*Math.cos(el)*d];
      lookAt(cam,pos,[0,ty,.05*(1-u)],key([[-.3,.35],[.6,.12],[1.4,-.10],[2.3,-.04]],t)+.004*fbm1(t*3,4));cam.fov=key([[-.3,42],[1,44],[2.3,38]],t);
      const PF=Math.max(.03,d*lerp(1,.86,sstep(.8,1.6,t))),PA=lerp(.0012,.012,sstep(.5,1.5,t));c.lens(cam,PF,PA);
      haze.u.uTime.value=t;haze.u.uL.value=sstep(.45,1.15,t);haze.u.uLens.value.set(Math.max(.03,d*lerp(1,.86,sstep(.8,1.6,t))),lerp(0,.030,sstep(.5,1.4,t)),0);haze.cam(cam,target,c).render(r,target);r.autoClear=false;r.setRenderTarget(target);r.clearDepth();
      qp.intensity=.9*(1+.2*fbm1(t*20,2));die.material.uniforms.t.value=t;die.material.uniforms.g.value=lerp(.10,1.0,sstep(.35,1.0,t));
      const vis=sstep(.15,.75,t);env;for(const k in mats)mats[k].envMapIntensity=vis*1.05;
      r.render(sc,cam);
      psi.u.uTime.value=t+.4;psi.u.amp.value=key([[-.3,.42],[.4,.22],[.9,.30],[2.3,.9]],t);psi.u.mx.value=smoother(-.1,.75,t);psi.u.S.value=key([[-.3,.0052],[.5,.0060],[1.2,.0050],[2.3,.0052]],t);psi.cam(cam,target,c).render(r,target);
      let n=0;for(const k of D){const g=(.2+1.3*k[4]*k[4])*vis;pt.setP(n++,k[0]+Math.sin(t*.5+k[3])*.03,k[1]+t*.02,k[2],.0022+k[4]*.003,g,g*.72,g*.42,1);}
      c.pin(cam);{const u=pt.material.uniforms;u.uPx.value=1/H;u.uFocus.value=PF;u.uAperture.value=PA;u.uMaxCoc.value=.05;}pt.commit(n);r.render(ps,cam);r.autoClear=true;
    }};
}
