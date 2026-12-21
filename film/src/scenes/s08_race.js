// VIII. Velocity. Three single-seaters, one tunnel, damp asphalt, thirty centimetres of air between the wheels.
// Fully ray traced: every pixel of every subsample gets its own instant in time, so wheels, road and lamps blur like film.
import * as THREE from 'three';
import { RayPass, FSPass, rt, bokehPoints, rng, key, sstep, smoother, lerp, clamp, fbm1 } from '../lib/util.js';
import { RT_GLSL } from '../lib/rt.js';
import { carGLSL, carUniforms } from '../lib/rtcar.js';

// Analytic tunnel (arch r=5.6 centred y=.4): seen directly, in the wet road and in every reflection on the cars.
const NEAR=.05,FAR=600;
const TUNNEL=/*glsl*/`
  uniform float uZ0,uZd,uExit;float uZ;const float TR=5.6,TY=.4,LP=7.;
  float bxs(float x,float w,float s){return smoothstep(w+s,w-s,abs(x));}
  // world z is scrolled by uZ. returns emitted+lit radiance seen along a ray that starts inside the tunnel
  vec3 lampRow(float a,float z,float soft){ // a: angle from zenith (signed), z along
    float lz=fract(z/LP+.5)*LP-LP*.5;float on=.86+.14*step(.15,h11(floor(z/LP+.5)*3.1+step(0.,a)));
    vec3 c=vec3(1.,.89,.74)*46.*on*bxs(abs(a)-.36,.030,.004+soft*.35)*bxs(lz,1.55,.04+soft*3.);
    c+=vec3(.38,.68,1.)*17.*bxs(abs(a)-1.26,.0085,.002+soft*.25);return c/(1.+soft*3.5);}
  vec3 wall(vec3 p,vec3 n,float t){float z=p.z+uZ,a=atan(p.x,p.y-TY);float aa=abs(a);
    // light arriving from the nearest three lamp pairs
    vec3 L=vec3(0);for(int k=-1;k<=1;k++){float zc=(floor(z/LP+.5)+float(k))*LP-uZ;for(int s=0;s<2;s++){float g=s==0?.36:-.36;vec3 q=vec3(sin(g)*TR*.97,TY+cos(g)*TR*.97,zc);vec3 d=q-p;d.z=sign(d.z)*max(abs(d.z)-1.3,0.);float D=dot(d,d)+.05;L+=vec3(1.,.89,.74)*max(dot(n,d/sqrt(D))*.9+.1,0.)/D;}}
    vec2 uv=vec2(a*TR,z);float seam=smoothstep(.02,.0,abs(fract(z/3.5)-.5)*3.5-.0)+smoothstep(.015,.0,abs(fract(uv.x/1.4)-.5)*1.4);
    float d=fbm2(uv*vec2(.6,.22),5),e=fbm2(uv*vec2(5.,3.),4);vec3 al=vec3(.225,.232,.240)*(.45+.75*d)*(.75+.5*e);al*=1.-.5*clamp(seam,0.,1.);al=mix(al,al*vec3(.36,.35,.34),smoothstep(.5,.8,fbm2(vec2(uv.x*2.2,z*.12+4.),4))*.8);
    float low=smoothstep(1.13,1.17,aa);vec2 tl=fract(uv*vec2(2.2,1.1));float gr=smoothstep(.03,.06,tl.x)*smoothstep(.015,.03,tl.y);al=mix(al,vec3(.42,.43,.42)*(.55+.5*d)*mix(.35,1.,gr),low);
    vec3 c=al*L*4.6+al*vec3(.007,.0068,.007);
    float sg=floor(z/21.);float sz=fract(z/42.)*42.-20.;c+=step(1.135,aa)*step(aa,1.185)*bxs(sz,.55,.02)*vec3(.05,.62,.26);
    float rb=smoothstep(.10,.0,abs(fract(z/7.+.5)-.5)*7.-.14);c*=1.-.55*rb*step(aa,1.13);
    if(p.y<1.02){float y=p.y;float ar=.5+.5*cos((y-.12)*20.);vec3 st=vec3(.32,.33,.34)*(.35+.65*ar)*(.7+.5*d);float post=bxs(fract(z/2.)*2.-1.,.07,.01);st*=1.-.5*post;vec3 bc=mix(vec3(.60,.58,.54),vec3(.50,.045,.02),step(.5,fract(z/4.)));vec3 bl=y>.80?bc*(.7+.4*e):st;c=bl*L*4.6+bl*vec3(.007,.0068,.007);}
    return c;}
  vec3 tunnel(vec3 ro,vec3 rd,float soft,out float T){vec2 o=vec2(ro.x,ro.y-TY),d=rd.xy;float A=max(dot(d,d),1e-7),B=dot(o,d),C=dot(o,o)-TR*TR;T=(-B+sqrt(max(B*B-A*C,0.)))/A;T=min(T,900.);
    vec3 p=ro+rd*T;float a=atan(p.x,p.y-TY);vec3 n=-normalize(vec3(p.x,p.y-TY,0.));float ps=soft+T*.0010;
    vec3 c=T<230.?wall(p,n,T):vec3(.03,.02,.013);if(soft>=0.)c+=lampRow(a,p.z+uZ,ps);
    float ex=uExit; // distance to the tunnel mouth (towards -z)
    float zt=(ro.z-(-ex))/max(-rd.z,1e-5);if(rd.z<0.&&zt<T){vec3 q=ro+rd*zt;c=vec3(13.,8.2,4.9)*(1.+.8*exp(-pow((q.y-1.4)*.8,2.)));T=zt;}
    float hz=1.-exp(-min(T,300.)*.0052);c=mix(c,vec3(.0125,.0130,.0145)+vec3(7.,3.8,1.9)*exp(-ex*.012)*pow(max(-rd.z,0.),40.),hz);return c;}`;


export default async function(ctx){
  const { renderer:r, H, W }=ctx;const R=rng(8);
  const U={...carUniforms(),uZ0:{value:0},uZd:{value:0},uExit:{value:300},uSpk:{value:new THREE.Vector4()},uFl:{value:new THREE.Vector4()},uFoc:{value:new THREE.Vector2(5,0)}};
  const pass=new RayPass(TUNNEL+RT_GLSL+carGLSL()+/*glsl*/`
    uniform vec4 uSpk,uFl; // spark glow, exhaust flame: xyz + strength
    vec3 irr(vec3 p,vec3 n){float z=p.z+uZ;vec3 L=vec3(0);for(int k=-1;k<=1;k++){float zc=(floor(z/LP+.5)+float(k))*LP-uZ;for(int s=0;s<2;s++){float g=s==0?.36:-.36;vec3 d=vec3(sin(g)*TR*.97,TY+cos(g)*TR*.97,zc)-p;d.z=sign(d.z)*max(abs(d.z)-1.3,0.);float D=dot(d,d)+.05;L+=vec3(1.,.89,.74)*max(dot(n,d/sqrt(D))*.85+.15,0.)/D;}}
      return L*4.6+vec3(.030,.028,.030)+vec3(13.,8.2,4.9)*.30*max(-n.z*.7+.3,0.)/(1.+pow(max(uExit+p.z,0.)*.11,2.));}
    vec3 pl(vec3 p,vec3 n){vec3 c=vec3(0);vec3 d=uSpk.xyz-p;float D=dot(d,d)+.03;c+=vec3(1.,.42,.10)*uSpk.w*max(dot(n,d/sqrt(D))*.8+.2,0.)/D;d=uFl.xyz-p;D=dot(d,d)+.03;c+=vec3(1.,.40,.12)*uFl.w*max(dot(n,d/sqrt(D)),0.)/D;
      for(int i=0;i<${3};i++){vec3 q=(cI[i]*vec4(0.,.32,2.86,1.)).xyz-p;D=dot(q,q)+.02;c+=vec3(1.,.03,.012)*cP[i].z*.42*max(dot(n,q/sqrt(D)),0.)/D*smoothstep(-.2,.3,-q.z);}return c;}
    struct Fl{vec3 al,n;float wet;};
    Fl road(vec3 p,float tf){Fl f;vec2 q=vec2(p.x,p.z+uZ);float pud=smoothstep(.33,.56,fbm2(q*vec2(.50,.10)+3.,4));float ag=vn2(q*90.),ag2=vn2(q*34.+7.),pa=vn2(q*vec2(1.7,.15));
      float groove=exp(-pow((abs(p.x-.2)-1.1)/.55,2.));f.al=vec3(.030,.0305,.0315)*(.55+.55*ag+.35*ag2)*(.75+.5*pa)*(1.-.38*groove);
      float ln=bxs(abs(p.x)-4.35,.06,.008);f.al=mix(f.al,vec3(.42,.40,.36)*(.7+.4*ag2),clamp(ln,0.,1.)*.85);if(abs(p.x)>4.46&&abs(p.x)<5.05)f.al=mix(vec3(.52,.50,.47),vec3(.42,.030,.014),step(.5,fract(q.y/3.)))*(.6+.5*ag2);
      f.wet=mix(.10,1.,pud)*mix(1.,.75,groove);float k=exp(-tf*.06);f.n=normalize(vec3((ag-.5)*.30*k+(ag2-.5)*.16,1.,(vn2(q*90.+31.)-.5)*.30*k+(vn2(q*34.+17.)-.5)*.16)*mix(vec3(1.),vec3(.045,1.,.045),pud));return f;}
    vec3 lampNEE(vec3 p,vec3 n,float dt,bool shadow){ // one random point on one of the six nearest lamps
      float z=p.z+uZ;int k=int(rnd()*3.)-1;float g=(rnd()<.5?.36:-.36)+(rnd()-.5)*.060;float zc=(floor(z/LP+.5)+float(k))*LP-uZ+(rnd()-.5)*3.1;vec3 q=vec3(sin(g)*TR*.985,TY+cos(g)*TR*.985,zc);vec3 d=q-p;float D=dot(d,d);d/=sqrt(D);float c=dot(n,d);if(c<=0.)return vec3(0);
      float cl=max(dot(d,normalize(vec3(sin(g),cos(g),0.))),0.);if(shadow&&occCars(p,d,sqrt(D)-.05,dt)<.5)return vec3(0);return vec3(1.,.89,.74)*46.*c*cl*(3.1*.060*TR)*6./D*.3183;}
    vec3 lite(CHit h,vec3 ro,vec3 rd,float dt){Surf s=carSurf(h,ro,rd,dt);float ao=.35+.65*smoothstep(0.,.55,s.p.y);vec3 F0=mix(vec3(.04),s.base,s.metal);float f=schlick(max(-dot(s.n,rd),0.));float T;vec3 rf=reflect(rd,s.n);if(rf.y<0.)rf.y=-rf.y*.6;vec3 e=min(tunnel(s.p,rf,s.coat>0.?.01:.08,T),vec3(20.));
      return s.emi+s.base*(1.-s.metal)*(irr(s.p,s.n)*ao+pl(s.p,s.n))+e*mix(F0,vec3(1.),f*.8)*ao*(s.coat>0.?1.:.5);}
    vec3 roadLite(vec3 p,vec3 rd,float dt){Fl f=road(p,12.);float o=1.;vec3 c=vec3(0);vec3 up=vec3(0,1,0);o=.25+.75*occCars(p+up*.002,normalize(vec3((rnd()-.5)*.9,1.,(rnd()-.5)*1.6)),4.5,dt);c=f.al*(irr(p,up)*o+pl(p,up));float T;vec3 r=reflect(rd,normalize(f.n+vec3(rnd()-.5,0.,rnd()-.5)*.05));r.y=abs(r.y);return c+min(tunnel(p,r,.02,T),vec3(14.))*(.03+.97*schlick(max(-rd.y,0.)))*f.wet*o;}
    vec3 trace2(vec3 ro,vec3 rd,float soft,float cap,float dt){CHit h;h.t=1e4;float T;bool hc=traceCars(ro,rd,dt,false,h);if(hc&&(rd.y>=0.||h.t<-ro.y/rd.y))return min(lite(h,ro,rd,dt),vec3(cap));vec3 w=tunnel(ro,rd,soft,T);float tf=rd.y<-1e-4?-ro.y/rd.y:1e9;if(tf<T)return min(roadLite(ro+rd*tf,rd,dt),vec3(cap));return min(w,vec3(cap));}
    void main(){vec3 ro,rd;camRay(gl_FragCoord.xy,ro,rd);rInit(gl_FragCoord.xy,uSeed);float dt=rnd()-.5;uZ=uZ0+uZd*dt;
      CHit h;h.t=1e4;bool hc=traceCars(ro,rd,dt,false,h);float T;float tf=rd.y<0.?-ro.y/rd.y:1e9;vec3 c;float tt;
      if(hc&&h.t<tf){tt=h.t;Surf s=carSurf(h,ro,rd,dt);vec3 V=-rd;float nv=max(dot(s.n,V),1e-3);vec3 o=s.p+s.g*2e-4;
        vec3 F0=mix(vec3(.04),s.base,s.metal);float sch=schlick(nv);float Fc=s.coat*(.04+.96*sch);vec3 Fs=F0+(1.-F0)*sch*(1.-s.rough*.75);float Fm=max(Fs.r,max(Fs.g,Fs.b));
        c=s.emi;vec3 kd=s.base*(1.-s.metal)*(1.-Fc)*(1.-Fm*.5);
        if(max(kd.r,max(kd.g,kd.b))>.001){c+=kd*lampNEE(o,s.n,dt,true)*3.1416*.75;c+=kd*pl(o,s.n);vec3 d=cosDir(s.n);if(dot(d,s.g)>0.)c+=kd*trace2(o,d,-1.,5.,dt);}
        // clear coat / base specular
        float ps=(1.-Fc)*Fm,pp=Fc/(Fc+ps);pp=s.coat>0.?clamp(pp,.35,.95):0.;
        if(rnd()<pp){float al=s.crough*s.crough+.0004;vec3 H=ggxH(s.n,V,al);vec3 d=reflect(rd,H);if(dot(d,s.g)>0.)c+=(s.coat*(.04+.96*schlick(max(dot(V,H),0.))))/pp*trace2(o,d,.004+s.crough*.1,34.,dt);}
        else{float al=s.rough*s.rough;vec3 H=ggxH(s.n,V,al);vec3 d=reflect(rd,H);if(dot(d,s.g)>0.)c+=(1.-Fc)*(F0+(1.-F0)*schlick(max(dot(V,H),0.))*(1.-s.rough*.75))*g1(max(dot(s.n,d),0.),al)/(1.-pp)*trace2(o,d,.02+s.rough*.15,s.rough>.3?16.:60.,dt);}
      }else{vec3 w=tunnel(ro,rd,0.,T);if(tf<T){tt=tf;vec3 p=ro+rd*tf;Fl f=road(p,tf);vec3 up=vec3(0,1,0),o=p+up*.0006;
          vec3 dl=cosDir(up);float sky=occCars(o,dl,3.,dt);c=f.al*(lampNEE(o,normalize(mix(up,f.n,.6)),dt,true)*3.1416*.75+irr(p,up)*.35*sky+pl(o,normalize(mix(up,f.n,.5))));
          vec3 n=normalize(f.n+vec3(rnd()+rnd()-1.,0.,rnd()+rnd()-1.)*mix(.075,.006,f.wet)*vec3(.6,1.,1.3));vec3 d=reflect(rd,n);d.y=abs(d.y)+1e-4;float F=.022+.978*schlick(max(dot(-rd,n),0.));c+=trace2(o,d,.012,mix(9.,46.,f.wet*f.wet),dt)*F*mix(.42,1.,f.wet);}
        else{tt=T;c=w;}}
      if(tt<T||hc){float hz=1.-exp(-tt*.0052);c=mix(c,vec3(.0125,.0130,.0145)+vec3(9.,5.4,3.0)*exp(-uExit*.012)*pow(max(-rd.z,0.),40.),hz);}
      vec3 vp=(inverse(uCam)*vec4(ro+rd*tt,1.)).xyz;O=vec4(min(c,vec3(120.)),-vp.z);}`,U);
  const SC=.8,low=rt(Math.round(W*SC),Math.round(H*SC));const up=new FSPass(`uniform sampler2D t;uniform vec2 res;void main(){vec2 u=gl_FragCoord.xy/res;vec4 c=textureLod(t,u,0.);vec3 vp=vec3(0,0,-texelFetch(t,ivec2(u*vec2(textureSize(t,0))),0).a);O=vec4(c.rgb,1);gl_FragDepth=clamp(.5+.5*(${(FAR+NEAR).toFixed(4)}*vp.z+2.*${(FAR*NEAR).toFixed(4)})/(${(FAR-NEAR).toFixed(4)}*vp.z),0.,.99999);}`,{t:{value:low.texture},res:{value:new THREE.Vector2(W,H)}});
  const pt=bokehPoints(5200,{soft:1}),ps=new THREE.Scene();ps.add(pt);const mist=[...Array(900)].map(()=>[R(),R(),R(),R(),R()]);const sp=[...Array(1500)].map(()=>[R(),R(),R(),R(),R(),R(),R()]);
  const cam=new THREE.PerspectiveCamera(50,ctx.asp,NEAR,FAR);const V=84;
  // [x, z, yaw follows] - hero holds the inside, the silver car dives down the gap, the green one hunts behind
  const track=t=>[[key([[-.3,-1.05],[.7,-.92],[1.2,-1.02],[2.1,-.95],[3,-.9]],t),key([[-.3,-1.6],[.8,-.3],[1.5,0],[2.67,-.3],[3,-.6]],t)],
    [key([[-.3,2.05],[.5,1.90],[1.15,1.30],[1.45,1.42],[2.1,1.55],[3,1.7]],t),key([[-.3,2.4],[.5,1.7],[1.1,.5],[1.8,-.35],[2.67,-1.5],[3,-1.9]],t)],
    [key([[-.3,.7],[1.2,.3],[2,.1],[3,-.3]],t),key([[-.3,13],[1.3,10.5],[2.1,8.8],[3,7.6]],t)]];
  const skid=t=>Math.max(0,.35+.9*fbm1(t*5.3,7))*(sstep(-.4,.0,t))+1.2*Math.exp(-Math.pow((t-.18)/.16,2))+1.0*Math.exp(-Math.pow((t-1.62)/.18,2));
  const flame=t=>[.52,.60,.70,.80].reduce((a,q,i)=>a+Math.exp(-Math.pow((t-q)/.016,2))*(1-.15*i),0);
  return {spp:44,shutter:.27,cap:90,denoise:.40,
    look:t=>({exposure:1.10+1.6*Math.pow(sstep(2.2,2.75,t),2),bloom:.15,halation:.07,streak:.10,streakC:[1,.62,.36],grain:.030,vig:.42,contrast:1.36,sat:1.20,bloomThr:.9,streakThr:3.4}),
    draw(t,target,c){
      const sh=.27/24/c.n;U.uZ0.value=-t*V+7000;U.uZd.value=-V*sh;U.uExit.value=key([[-.3,300],[1.2,185],[1.9,96],[2.3,48],[2.67,17],[2.95,4]],t);
      const P=track(t),P2=track(t+.03);const M=new THREE.Matrix4(),q=new THREE.Quaternion(),e=new THREE.Euler(),one=new THREE.Vector3(1,1,1);
      for(let i=0;i<3;i++){const yaw=-(P2[i][0]-P[i][0])/.03*.055;const hv=.004*fbm1(t*19,i*7+20)+.0025*fbm1(t*41,i+3);M.compose(new THREE.Vector3(P[i][0],hv-.012,P[i][1]),q.setFromEuler(e.set(.0022*fbm1(t*17,i+5)-.004*(i===0?flame(t):0),yaw,.0035*fbm1(t*13,i*3+1))),one);U.cI.value[i].copy(M);U.cM.value[i].copy(M).invert();U.cP.value[i].set(t*V/.36+i,V/.36*sh,i===0?.0:0,0);U.cP.value[i].z=((t*5+i*.37)%1)<.5?1:.08;}
      const X=P[0][0],Z=P[0][1],sk=skid(t),fl=flame(t);U.uSpk.value.set(X,.10,Z+2.3,.55*Math.min(sk,1.6));U.uFl.value.set(X,.47,Z+2.75,1.5*fl);
      // over the rear wing's wake -> through the gap, wheel to wheel -> ahead of the noses, looking back as daylight arrives
      const cp=[key([[-.3,.55],[.35,.62],[.85,.24],[1.2,.17],[1.5,.10],[1.9,-.10],[2.67,.30],[3,.4]],t),key([[-.3,.62],[.35,.40],[.85,.46],[1.2,.52],[1.5,.42],[1.9,.30],[2.67,.52],[3,.7]],t),key([[-.3,6.6],[.35,4.7],[.85,2.1],[1.2,-.7],[1.5,-3.1],[1.9,-4.9],[2.67,-5.9],[3,-6.2]],t)];
      const yaw=key([[-.3,.10],[.35,.17],[.85,.10],[1.15,.55],[1.45,1.75],[1.75,2.62],[2.1,2.98],[2.67,3.10],[3,3.12]],t),pit=key([[-.3,-.030],[.35,.01],[.85,-.015],[1.3,-.03],[1.9,.005],[2.67,-.012]],t);
      const s=.008;cam.position.set(cp[0]+s*fbm1(t*13,1),Math.max(.16,cp[1]+s*fbm1(t*17,2)),cp[2]);cam.quaternion.setFromEuler(e.set(pit+.0035*fbm1(t*15,3),yaw+.003*fbm1(t*12,6),key([[-.3,.02],[.8,-.03],[1.35,.09],[1.9,.02],[2.67,-.015]],t)+.003*fbm1(t*14,4),'YXZ'));e.order='XYZ';
      cam.fov=key([[-.3,44],[.6,50],[1.2,60],[1.7,50],[2.67,36]],t);cam.updateMatrixWorld(true);const foc=key([[-.3,5.0],[.35,3.3],[.85,2.3],[1.2,1.5],[1.5,2.2],[1.9,3.4],[2.67,4.2]],t);c.lens(cam,foc,.011);
      pass.u.uTime.value=t;pass.cam(cam,low,c).render(r,low);up.render(r,target);r.autoClear=false;r.setRenderTarget(target);
      let n=0;const add=(...a)=>{if(n<5190)pt.setP(n++,...a);};
      for(let i=0;i<3;i++){const[x,z]=P[i];for(let k=0;k<300;k++){const m=mist[(k+i*300)%900];const a=((m[0]+t*(1.9+m[1]*1.4))%1);const w=k%2?1:-1;const rear=k%5<4;const px=x+w*(rear?.80:.86)+(m[4]-.5)*.34*(1+a*3),pz=z+(rear?2.05:-1.35)+a*(rear?8:3.2),py=.08+a*(rear?.95:.35)*(.35+m[3]);const f=(1-a)*(1-a)*sstep(0,.05,a)*.034*(rear?1:.55);const rd=Math.exp(-a*6)*U.cP.value[i].z*.8;const dc=Math.hypot(px-cam.position.x,py-cam.position.y,pz-cam.position.z);const nf=sstep(.9,2.6,dc);if(nf<=0)continue;add(px,py,pz,.07+a*.62,f*nf*(.52+rd*.35),f*nf*.47,f*nf*.36,1,0,0,.30);}}
      // titanium skids: a comet tail of sparks, thrown back and up, bouncing off the asphalt
      for(let k=0;k<sp.length;k++){const g=sp[k];const life=.10+.42*g[1]*g[1];const cyc=.55;const ph=((t/cyc+g[0])%1)*cyc;const born=t-ph;const I=skid(born)*sstep(-.45,-.35,born);if(ph>life||g[2]>I*.75)continue;const vx=(g[3]-.5)*5.0,vy=.3+g[4]*g[4]*5.2,vz=14+g[5]*44;let b=ph;const[hx,hz]=track(born)[0];let y=.03+vy*b-4.9*b*b;let vyy=vy-9.8*b;const tb=vy/4.9;if(y<.01){const q=b-tb;y=Math.abs(.45*vy*q-4.9*q*q)+.01;vyy=.45*vy-9.8*q;}
        const drag=1-.55*b/life;const x=hx+(g[6]-.5)*.30+vx*b,z=hz+1.9+vz*b*(1-.25*b/life);const T=1-b/life;const e=70*T*T*(.4+g[4]);add(x,y,z,.0022+.0016*g[6],e,e*(.34+.34*T),e*(.06+.25*T*T),1,vx*.010,vyy*.010,vz*drag*.0105);}
      if(fl>.06)for(let k=0;k<60;k++){const m=mist[k];const a=m[0];add(X+(m[1]-.5)*.10*(1+a*2),.465+(m[2]-.5)*.09*(1+a*2),Z+2.6+a*.62,.014+.050*a*(1-a)*3,2.2*fl*(1-a)**2,.62*fl*(1-a)**2,(.08+.8*Math.exp(-a*9))*fl*(1-a)**2,.5,0,0,.09);}
      const u=pt.material.uniforms;u.uPx.value=1/H;u.uFocus.value=foc;u.uAperture.value=.012;u.uMaxCoc.value=.03;pt.commit(n);r.render(ps,cam);r.autoClear=true;
    }};
}
