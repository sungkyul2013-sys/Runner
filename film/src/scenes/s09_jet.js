// IX. Flight. Out of the tunnel's light, over a burning sea of cloud, straight up until the sky runs out.
import * as THREE from 'three';
import { RayPass, FSPass, bokehPoints, rng, key, sstep, smoother, lerp, clamp, fbm1, lookAt, rt } from '../lib/util.js';
import { noise3D } from '../lib/noise3d.js';
import { RT_GLSL } from '../lib/rt.js';
import { jetGLSL, jetUniforms } from '../lib/rtjet.js';

export const SKY9=/*glsl*/`
  uniform vec3 uSun;uniform float uAlt;
  vec3 sky(vec3 d){float y=d.y,m=max(dot(d,uSun),0.);float h=exp(-max(y,0.)*mix(4.2,9.,uAlt));
    vec3 z=mix(vec3(.050,.115,.275),vec3(.004,.007,.018),uAlt);vec3 c=mix(z,vec3(.62,.36,.24)*mix(1.,.6,uAlt),h*.72);
    c+=vec3(1.,.44,.14)*pow(m,5.)*h*.95;c+=vec3(1.,.62,.32)*(pow(m,40.)*.9+pow(m,400.)*3.);c+=vec3(1.,.86,.66)*smoothstep(.99955,.99975,m)*140.;return c;}`;
const NEAR=.02,FAR=3000.;
export default async function(ctx){
  const { renderer:r, W, H }=ctx;const R=rng(31);const vol=await noise3D();
  const SUN=new THREE.Vector3(-.50,.085,-1).normalize();
  const U={uSun:{value:SUN},uAlt:{value:0},uV:{value:vol},uOff:{value:new THREE.Vector3()}};
  const cw=Math.round(W*.5),ch=Math.round(H*.5);const cRT=rt(cw,ch);
  const clouds=new RayPass(SKY9+/*glsl*/`
    uniform highp sampler3D uV;uniform vec3 uOff;
    const float B0=-16.,B1=30.;uniform vec3 uOffV,uAx;uniform vec4 uJet;
    // signed field: >0 inside cloud, <0 roughly proportional to distance from it
    float dens(vec3 p,bool hi){vec3 q=p+uOff;float y=(p.y-B0)/(B1-B0);
      vec4 lo=textureLod(uV,vec3(q.x*.0023,.31,q.z*.0023)+.17,0.),l2=textureLod(uV,vec3(q.x*.0067,.73,q.z*.0067),0.);
      float h=lo.a*.62+lo.g*.38;float tow=smoothstep(.40,.66,h);float top=mix(.19,.95,tow*tow*(3.-2.*tow))+(l2.g-.5)*.30*(.35+tow);
      vec4 a=textureLod(uV,vec3(q.x,q.y*1.12,q.z)*.0131,0.);float shape=a.g*.60+a.r*.40;
      float d=min((top-y)*3.4,1.3)-(1.-shape)*1.25+.36;{vec3 w=p-uJet.xyz;float k=length((w-uAx*dot(w,uAx))*vec3(1.,1.35,1.))*(.72+.62*a.g);d-=uJet.w*2.6*smoothstep(34.,8.,k);}if(d<=0.||y<0.||y>1.)return min(d,-.02);
      if(hi){vec4 e=textureLod(uV,q*.043+vec3(0,uTime*.006,0),0.);d-=(1.-(e.g*.55+e.b*.45))*.50*(1.-min(d*1.1,1.));if(d>0.){vec4 e2=textureLod(uV,q.zxy*.137,0.);d-=(1.-e2.b)*.24*(1.-min(d*1.8,1.));}}
      return d<=0.?-.02:min(d*3.4,1.6);}
    float hg(float c,float g){float k=1.+g*g-2.*g*c;return (1.-g*g)/(k*sqrt(k))*.0796;}
    void main(){vec3 ro,rd;camRay(gl_FragCoord.xy,ro,rd);float j=dither();vec3 bg=sky(rd);vec3 col=vec3(0);float T=1.;
      float ta=(B1-ro.y)/rd.y,tb=(B0-ro.y)/rd.y;float t0=max(min(ta,tb),0.),t1=max(ta,tb);if(ro.y>B0&&ro.y<B1)t0=0.;if(t1>0.&&uAlt<.98){t1=min(t1,1500.);
        float c=dot(rd,uSun);float ph=mix(hg(c,.80),hg(c,-.16),.36)+hg(c,.95)*.22;float t=t0,dt=0.;ro+=vec3(uOffV.x,0.,uOffV.z)*(j-.5);
        for(int i=0;i<96;i++){dt=.55+t*.020;if(t>t1||T<.015)break;vec3 p=ro+rd*(t+dt*j);float d=dens(p,true);
          if(d>.0){float od=0.;float ls=.9;vec3 q=p;for(int k=0;k<6;k++){q+=uSun*ls*(.6+.8*j);od+=max(dens(q,k<2),0.)*ls;ls*=1.85;}
            float s=.30;float e1=exp(-od*s),e2=exp(-od*s*.25)*.42,e3=exp(-od*s*.055)*.15;float pw=1.-exp(-d*2.6);
            float hy=clamp((p.y-B0)/(B1-B0)*1.5,0.,1.);vec3 sun=mix(vec3(1.,.40,.13),vec3(1.,.56,.27),hy)*46.*(e1*ph+e2*mix(.0796,ph,.45)+e3*.08)*mix(1.,pw*1.5,.6);
            vec3 amb=mix(vec3(.020,.022,.045),vec3(.085,.120,.225),hy)*(.35+.65*exp(-d*1.6));vec3 L=sun+amb;float ap=1.-exp(-t*.0019);L=mix(L,bg*.80+vec3(.02,.012,.012),ap*ap);
            float a=1.-exp(-d*dt*.34);col+=T*a*L;T*=1.-a;}
          else dt=max(dt,-d*7.);
          t+=dt;}
        if(rd.y<0.&&T>.02){float ap=exp(-max(tb,0.)*.004);col+=T*mix(bg*.9,vec3(.05,.045,.07),ap);T=0.;}}
      col+=T*bg;O=vec4(min(col,vec3(200.)),1);}`,{...U,uOffV:{value:new THREE.Vector3()},uAx:{value:new THREE.Vector3(0,0,-1)},uJet:{value:new THREE.Vector4()}});
  const up=new FSPass(`uniform sampler2D t;void main(){vec2 s=vec2(textureSize(t,0));vec2 u=gl_FragCoord.xy/(s*${(1/.5).toFixed(3)});O=vec4(textureLod(t,u,0.).rgb,1);gl_FragDepth=1.;}`,{t:{value:cRT.texture}});
  const JU=jetUniforms(3);JU.jS.value=.1;
  const jp=new RayPass(SKY9+RT_GLSL+jetGLSL(3)+/*glsl*/`
    vec3 env(vec3 d,float sunK){vec3 c=min(sky(d),vec3(sunK));vec3 h=normalize(vec3(d.x,1e-4,d.z));float az=max(dot(h,normalize(vec3(uSun.x,0.,uSun.z))),0.);float n=fbm3(d/(abs(d.y)+.12)*1.3+uTime*.6,4);
      vec3 g=mix(vec3(.15,.125,.16),vec3(1.7,.80,.34),pow(az,2.5))*(.45+1.1*n)*(1.-.8*uAlt);return mix(c,g,smoothstep(.03,-.09,d.y+(n-.5)*.12));}
    const vec3 SC=vec3(1.,.55,.26)*9.5;
    vec3 lite(JHit h,vec3 ro,vec3 rd,float dt){Surf s=jetSurf(h,ro,rd,dt);float nl=max(dot(s.n,uSun),0.);vec3 F0=mix(vec3(.04),s.base,s.metal);return s.emi+s.base*(SC*nl*.6+env(normalize(s.n+vec3(0,.01,0)),2.)*1.2)+env(reflect(rd,s.n),3.)*F0*.7;}
    vec3 tr(vec3 o,vec3 d,float k,float dt){JHit h;h.t=1e3;return traceJets(o,d,dt,false,h)?min(lite(h,o,d,dt),vec3(k)):env(d,k);}
    void main(){vec3 ro,rd;camRay(gl_FragCoord.xy,ro,rd);rInit(gl_FragCoord.xy,uSeed);float dt=rnd()-.5;JHit h;h.t=1e3;if(!traceJets(ro,rd,dt,false,h))discard;Surf s=jetSurf(h,ro,rd,dt);vec3 V=-rd,o=s.p+s.g*3e-5;float nv=max(dot(s.n,V),1e-3);
      vec3 F0=mix(vec3(.04),s.base,s.metal);float sch=schlick(nv);float Fc=s.coat*(.04+.96*sch);vec3 Fs=F0+(1.-F0)*sch*(1.-s.rough*.75);vec3 kd=s.base*(1.-s.metal)*(1.-Fc);vec3 c=s.emi;
      vec3 l=normalize(uSun+(vec3(rnd(),rnd(),rnd())-.5)*.012);float nl=dot(s.n,l);if(nl>0.&&dot(s.g,l)>0.&&occJets(o,l,dt)>.5){vec3 H=normalize(l+V);float nh=max(dot(s.n,H),0.),vh=max(dot(V,H),0.);float al=max(s.rough*s.rough,.004),a2=al*al,D=a2/(3.14159*pow(nh*nh*(a2-1.)+1.,2.));vec3 F=F0+(1.-F0)*schlick(vh);float G=.25/max(mix(nl*nv,.5*(nl+nv),al),.02)*nl*nv/max(nl*nv,1e-3);
        c+=SC*nl*(kd+F*D*G*(1.-Fc));if(s.coat>0.){float ac=max(s.crough*s.crough,.002),b2=ac*ac,Dc=b2/(3.14159*pow(nh*nh*(b2-1.)+1.,2.));c+=SC*nl*min(Dc,400.)*s.coat*(.04+.96*schlick(vh))*.25/max(vh*vh,.1);}}
      {vec3 d=cosDir(s.n);if(dot(d,s.g)>0.)c+=kd*tr(o,d,3.,dt);}
      float Fm=max(Fs.r,max(Fs.g,Fs.b)),pp=s.coat>0.?clamp(Fc/(Fc+(1.-Fc)*Fm),.3,.9):0.;
      if(rnd()<pp){vec3 H=ggxH(s.n,V,s.crough*s.crough+.0004);vec3 d=reflect(rd,H);if(dot(d,s.g)>0.)c+=s.coat*(.04+.96*schlick(max(dot(V,H),0.)))/pp*tr(o,d,6.,dt);}
      else{float al=s.rough*s.rough;vec3 H=ggxH(s.n,V,al);vec3 d=reflect(rd,H);if(dot(d,s.g)>0.)c+=(1.-Fc)*(F0+(1.-F0)*schlick(max(dot(V,H),0.))*(1.-s.rough*.75))*g1(max(dot(s.n,d),0.),al)/(1.-pp)*tr(o,d,5.,dt);}
      float z=dot(s.p-uCam[3].xyz,-uCam[2].xyz);const float N=${NEAR.toFixed(4)},F=${FAR.toFixed(1)};gl_FragDepth=clamp(.5+.5*((F+N)*z-2.*F*N)/((F-N)*z),0.,1.);O=vec4(min(c,vec3(60.)),1);}`,{...U,...JU},{depthTest:true,depthWrite:true});
  const jets=[0,1,2].map(()=>{const g=new THREE.Group();g.scale.setScalar(.1);return g;});const sc=new THREE.Scene();const burn={value:1};
  // afterburner plumes: analytic volumetric cones with shock diamonds, depth-tested against the airframe
  const flameG=new THREE.CylinderGeometry(1,1,1,24,1);const fl=[];
  const fm=()=>new THREE.ShaderMaterial({transparent:true,depthWrite:false,side:THREE.BackSide,blending:THREE.AdditiveBlending,uniforms:{uTime:{value:0},uI:{value:1},uM:{value:new THREE.Matrix4()}},
    vertexShader:'varying vec3 w;void main(){vec4 p=modelMatrix*vec4(position,1.);w=p.xyz;gl_Position=projectionMatrix*viewMatrix*p;}',
    fragmentShader:`varying vec3 w;uniform float uTime,uI;uniform mat4 uM;float h(vec3 p){p=fract(p*.1031);p+=dot(p,p.zyx+31.32);return fract((p.x+p.y)*p.z);}float n(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(mix(h(i),h(i+vec3(1,0,0)),f.x),mix(h(i+vec3(0,1,0)),h(i+vec3(1,1,0)),f.x),f.y),mix(mix(h(i+vec3(0,0,1)),h(i+vec3(1,0,1)),f.x),mix(h(i+vec3(0,1,1)),h(i+vec3(1,1,1)),f.x),f.y),f.z);}
      void main(){vec3 ro=(uM*vec4(cameraPosition,1.)).xyz,e=(uM*vec4(w,1.)).xyz;vec3 rd=e-ro;float L=length(rd);rd/=L; // local: axis +z from nozzle, unit = nozzle radius
        float a=dot(rd.xy,rd.xy),b=dot(ro.xy,rd.xy),c=dot(ro.xy,ro.xy)-1.7;float D=b*b-a*c;if(D<0.)discard;D=sqrt(D);float t0=max((-b-D)/a,0.),t1=min((-b+D)/a,L);float z0=(0.-ro.z)/rd.z,z1=(15.-ro.z)/rd.z;t0=max(t0,min(z0,z1));t1=min(t1,max(z0,z1));if(t1<=t0)discard;
        vec3 s=vec3(0);float dt=(t1-t0)/22.;float jt=h(vec3(gl_FragCoord.xy,uTime*60.));for(int i=0;i<22;i++){vec3 p=ro+rd*(t0+(float(i)+jt)*dt);float z=p.z,r=length(p.xy);float R=mix(.95,.42,smoothstep(0.,11.,z))*(1.+.05*(n(vec3(p.xy*3.,z*1.5-uTime*60.))-.5));
          float cell=z/1.75;float dia=pow(.5+.5*cos(6.2832*cell),2.)*exp(-z*.40);float Rd=.62*abs(sin(3.14159*cell))+.10;
          float core=exp(-pow(r/(R*.62),2.)*1.8)*exp(-z*.24)*(.8+.5*n(vec3(p.xy*2.2,z*.9-uTime*46.)));float shell=exp(-pow((r-R)/.16,2.))*exp(-z*.26);
          s+=vec3(1.,.36,.10)*core*2.6+vec3(.42,.38,1.)*shell*.20+vec3(1.,.74,.46)*exp(-pow(r/(Rd*.55+.10),2.))*dia*3.6;s+=vec3(1.,.70,.42)*exp(-z*1.8)*exp(-r*r*1.6)*3.;}
        gl_FragColor=vec4(s*dt*uI,1.);}`});
  jets.forEach(j=>{for(const s of[-1,1]){const m=new THREE.Mesh(flameG,fm());m.frustumCulled=false;m.userData={j,s};sc.add(m);fl.push(m);}});
  const pt=bokehPoints(2600,{soft:1,additive:false}),ps=new THREE.Scene();ps.add(pt);const vp=[...Array(900)].map(()=>[R(),R(),R(),R(),R()]);
  const pa=bokehPoints(400,{soft:2}),pas=new THREE.Scene();pas.add(pa);
  const Q9=new URLSearchParams(location.search);const SX=+(Q9.get('sx')||120),SZ=+(Q9.get('sz')||0);const cam=new THREE.PerspectiveCamera(40,ctx.asp,NEAR,FAR);const q=new THREE.Vector3(),qe=new THREE.Euler();
  // everything flies in a frame that moves with the hero; clouds are scrolled by uOff
  const path=t=>{const pitch=key([[-.3,.02],[.9,.05],[1.5,.42],[2.1,1.02],[2.67,1.28],[3,1.35]],t);return{pitch,roll:key([[-.3,.55],[.4,.18],[.95,-.95],[1.5,-.35],[2.1,.12],[3,.55]],t),yaw:key([[-.3,.10],[.8,.0],[1.5,-.08],[3,-.05]],t)};};
  const travel=[];{let x=0,y=0,z=0;for(let i=0;i<=360;i++){const t=-.5+i/100;const p=path(t);travel.push([x,y,z]);const v=.46*(1+.5*sstep(1.2,2.4,t));y+=Math.sin(p.pitch)*v*(1+1.6*sstep(1.5,2.6,t));z-=Math.cos(p.pitch)*v;x+=-.10*Math.sin(p.roll)*v*.6;}}
  const tr=t=>{const f=clamp((t+.5)*100,0,359.9),i=Math.floor(f),u=f-i;return travel[i].map((v,c)=>lerp(v,travel[i+1][c],u));};
  return {spp:36,shutter:.32,cap:80,denoise:.45,
    look:t=>({exposure:lerp(.80,.92,sstep(1.8,2.6,t)),bloom:.26,halation:.07,streak:.14,streakC:[1,.62,.36],grain:.030,vig:.42,contrast:1.20,sat:1.16,bloomThr:1.0,streakThr:4}),
    draw(t,target,c){
      const p=path(t),T=tr(t);U.uAlt.value=smoother(1.55,2.85,t);U.uOff.value.set(T[0]+SX,0,T[2]+SZ);const alt=5.5+T[1];
      jets.forEach((j,i)=>{const o=[[0,0,0],[key([[-.3,-3.4],[.5,-1.9],[1.2,-2.3],[2.6,-1.5]],t),key([[-.3,.7],[.6,-.35],[1.4,-.1],[2.6,-.5]],t),key([[-.3,2.2],[.5,.7],[1.4,1.3],[2.6,1.5]],t)],[key([[-.3,2.9],[1.2,2.8],[2.6,1.7]],t),key([[-.3,-.35],[1.2,.45],[2.6,-.3]],t),key([[-.3,2.4],[1.2,2.2],[2.6,2.2]],t)]][i];
        o[0]*=-1;const lag=i*.055;const P=path(t-lag);const wob=.012*fbm1(t*4,i*3+1);const rot=new THREE.Quaternion().setFromEuler(qe.set(P.pitch+wob,P.yaw,P.roll+(i?[0,.18,-.12][i]:0)+wob,'YXZ'));
        const base=new THREE.Quaternion().setFromEuler(qe.set(p.pitch,0,0));q.set(...o).applyQuaternion(base);j.position.set(q.x+.015*fbm1(t*3,i+9),alt+q.y+.02*fbm1(t*2.6,i+5),q.z);j.quaternion.copy(rot);j.updateMatrixWorld(true);});
      // camera: skims in under the wing, crosses behind the burners, then hangs on as they go vertical
      const A=key([[-.3,-2.45],[.35,-1.72],[.95,-.72],[1.5,-.12],[2.1,.30],[2.67,.10],[3,0]],t),E=key([[-.3,.10],[.4,-.10],[.95,.24],[1.5,.20],[2.1,.06],[2.67,-.02],[3,-.04]],t),D=key([[-.3,1.9],[.35,2.35],[.95,2.9],[1.5,3.1],[2.1,3.9],[2.67,6.4],[3,9.5]],t);
      const bk=new THREE.Vector3(Math.sin(A)*Math.cos(E),Math.sin(E),Math.cos(A)*Math.cos(E)).multiplyScalar(D);const tilt=smoother(1.1,2.3,t);bk.applyAxisAngle(new THREE.Vector3(1,0,0),p.pitch*tilt*.45);
      const sh=.012;const cp=[bk.x+sh*fbm1(t*9,1),alt+bk.y+sh*fbm1(t*9.5,2),bk.z];const lead=sstep(1.7,2.7,t);const tg=[lerp(-.25,0,tilt),alt+.02-lead*.35,lerp(-.4,0,tilt)];
      cam.position.set(...cp);cam.up.set(0,1,0);cam.lookAt(...tg);cam.rotateZ(key([[-.3,.18],[.5,-.05],[1.2,-.22],[2.1,.08],[2.8,.2]],t)+.006*fbm1(t*8,3));cam.fov=key([[-.3,46],[.9,42],[1.6,46],[2.67,50]],t);cam.updateMatrixWorld(true);
      c.lens(cam,Math.max(.6,D-.35),.006);
      const cu=clouds.u;cu.uJet.value.set(0,alt,0,sstep(.02,.30,t));cu.uAx.value.set(0,Math.sin(p.pitch*.8),-Math.cos(p.pitch*.8));cu.uTime.value=t;const Tp=tr(t+.5*.32/24/c.n),Tm=tr(t-.5*.32/24/c.n);cu.uOffV.value.set(Tp[0]-Tm[0],0,Tp[2]-Tm[2]);clouds.cam(cam,cRT,c).render(r,cRT);up.render(r,target);r.autoClear=false;r.setRenderTarget(target);r.clearDepth();jets.forEach((j,i)=>{JU.jI.value[i].copy(j.matrixWorld).scale(new THREE.Vector3(10,10,10));JU.jM.value[i].copy(j.matrixWorld).invert();});jp.u.uTime.value=t;jp.cam(cam,target,c).render(r,target);
      const B=key([[-.3,.9],[.6,.7],[1.2,1.0],[1.6,1.5],[2.8,1.6]],t);JU.jB.value=B;
      for(const m of fl){const j=m.userData.j;const s=.062;const L=new THREE.Matrix4().multiplyMatrices(j.matrixWorld,new THREE.Matrix4().makeTranslation(m.userData.s*.80,.02,8.9)).multiply(new THREE.Matrix4().makeScale(.56,.56,.56));m.material.uniforms.uM.value.copy(L).invert();m.matrixAutoUpdate=false;m.matrix.copy(L).multiply(new THREE.Matrix4().makeTranslation(0,0,7.5)).multiply(new THREE.Matrix4().makeRotationX(Math.PI/2)).multiply(new THREE.Matrix4().makeScale(1.4,15,1.4));m.matrixWorldNeedsUpdate=true;m.material.uniforms.uTime.value=t;m.material.uniforms.uI.value=.62*B;}
      r.render(sc,cam);
      // wing vapour while pulling g, torn cloud streaming past the lens
      let n=0;const g=sstep(.95,1.35,t)*(1-sstep(2.1,2.6,t))+.35*sstep(.5,.8,t)*(1-sstep(1.0,1.2,t));
      if(g>.01)jets.forEach((j,ji)=>{for(let k=0;k<260;k++){const v=vp[(k+ji*260)%900];const s=v[0]>.5?1:-1,u=v[1],age=(v[2]+t*(2.2+v[3]))%1;q.set(s*(1.7+4.9*u),.18+.10*v[4]+age*.25,(-1.6+5.0*u)+age*4.6).applyMatrix4(j.matrixWorld);const a=g*.055*(1-age)*sstep(0,.15,age)*(1-.5*u);pt.setP(n++,q.x,q.y,q.z,(.45+age*.9)*.1,1.25,.86,.62,a);}});
      const fw=new THREE.Vector3(0,Math.sin(p.pitch),-Math.cos(p.pitch));const wisp=(1-sstep(1.7,2.4,t))*.8;
      for(let k=0;k<120;k++){const v=vp[k+500];const s=((v[0]+t*(1.5+v[1]*.5))%1)*26-20;const o=1.1+v[2]*4;const an=v[3]*6.283;q.set(Math.cos(an)*o*1.5,alt+Math.sin(an)*o*.8,0).addScaledVector(fw,-s);q.y+=0;pt.setP(n++,q.x,q.y,q.z,.35+v[4]*.6,.95,.62,.46,wisp*.028*sstep(26,14,Math.abs(s)),-fw.x*1.6,-fw.y*1.6,-fw.z*1.6);}
      pt.material.uniforms.uPx.value=1/H;pt.commit(n);r.render(ps,cam);
      n=0;jets.forEach(j=>{for(const s of[-1,1]){q.set(s*.8,.02,9.6).applyMatrix4(j.matrixWorld);pa.setP(n++,q.x,q.y,q.z,.22,.8*B,.34*B,.12*B,1);pa.setP(n++,q.x,q.y,q.z,.8,.10*B,.034*B,.011*B,1);}q.set(-6.75,0,4.2).applyMatrix4(j.matrixWorld);pa.setP(n++,q.x,q.y,q.z,.006,14,.6,.3,1);q.set(6.75,0,4.2).applyMatrix4(j.matrixWorld);pa.setP(n++,q.x,q.y,q.z,.006,.6,12,3,1);});
      if(U.uAlt.value>.05)for(let k=0;k<340;k++){const v=vp[k];const d=new THREE.Vector3(v[0]-.5,v[1]-.35,v[2]-.5).normalize().multiplyScalar(900);const b=U.uAlt.value*(.4+3*Math.pow(v[3],5));pa.setP(n++,cam.position.x+d.x,cam.position.y+d.y,cam.position.z+d.z,.5,b,b*.95,b*(.8+.4*v[4]),1);if(n>396)break;}
      pa.material.uniforms.uPx.value=1/H;pa.commit(n);r.render(pas,cam);r.autoClear=true;
    }};
}
