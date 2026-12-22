// I. First fire. Flint in the dark, a flame, forty-thousand-year-old hands on the wall - and one ember that gets away.
import * as THREE from 'three';
import { RayPass, FSPass, rt, bokehPoints, rng, key, sstep, smoother, lerp, clamp, fbm1, lookAt } from '../lib/util.js';
import { NOISE, HAND } from '../lib/glsl.js';

export default async function(ctx){
  const { renderer:r, W, H }=ctx;
  // --- bake the cave wall: height+normal, pigment+roughness (6 m x 3 m) -------------------------------
  const BW=4096,BH=2048;const hT=rt(BW,BH,{format:THREE.RedFormat}),aT=rt(BW,BH,{generateMipmaps:true,minFilter:THREE.LinearMipmapLinearFilter}),nT=rt(BW,BH);
  for(const t of[hT,aT,nT]){t.texture.wrapS=t.texture.wrapT=THREE.MirroredRepeatWrapping;}
  new FSPass(NOISE+`
    float H(vec2 p){vec2 w=vec2(fbm2(p*1.1+3.,4),fbm2(p*1.1+31.,4))-.5;
      float h=fbm2(p*.55+w*.9,4)*.75;                       // big limestone swells
      float e=ridged(p*vec2(.9,1.5)+w*1.6,6);h+=e*.16;      // eroded ribs
      float c=abs(fbm2(p*1.6+w*2.2+50.,6)-.5);h-=.055*(1.-smoothstep(0.,.045,c)); // cracks
      h+=.03*fbm2(p*9.+w*4.,6);h+=.007*fbm2(p*46.,5);
      float pit=vn2(p*17.+w*7.);h-=.013*smoothstep(.72,.95,pit);float k=exp(-dot((p-vec2(0,.12))*vec2(1.,.8),(p-vec2(0,.12))*vec2(1.,.8))*7.);h=mix(h,.40+.05*fbm2(p*2.3,5)+.02*fbm2(p*9.+w*4.,6)+.007*fbm2(p*46.,5),k*.93);return h;}
    void main(){vec2 uv=gl_FragCoord.xy/vec2(${BW}.,${BH}.);vec2 p=(uv-.5)*vec2(6.,3.);O=vec4(H(p),0,0,1);}`).render(r,hT);
  new FSPass(`uniform sampler2D h;void main(){ivec2 i=ivec2(gl_FragCoord.xy);ivec2 m=ivec2(${BW-1},${BH-1});float s=6./${BW}.;
    float a=texelFetch(h,clamp(i+ivec2(1,0),ivec2(0),m),0).r-texelFetch(h,clamp(i-ivec2(1,0),ivec2(0),m),0).r;float b=texelFetch(h,clamp(i+ivec2(0,1),ivec2(0),m),0).r-texelFetch(h,clamp(i-ivec2(0,1),ivec2(0),m),0).r;
    float c=texelFetch(h,i,0).r;float av=0.;for(int k=0;k<12;k++){float g=float(k)*.5236;for(int q=1;q<4;q++)av+=texelFetch(h,clamp(i+ivec2(vec2(cos(g),sin(g))*float(q*q)*9.),ivec2(0),m),0).r;}av/=36.;
    O=vec4(normalize(vec3(-a/(2.*s),-b/(2.*s),1.)),clamp(1.-(av-c)*9.,.15,1.15));}`,{h:{value:hT.texture}}).render(r,nT);
  const R=rng(41);const hands=[[0,.10,.36,.05,1,1,1.15]]; // x,y,scale,rot,mirror,pigment,strength : the hero hand first
  const spots=[[-.62,.30],[.60,.33],[-.95,-.10],[.98,.02],[-.50,-.42],[.47,-.36],[-1.32,.32],[1.36,.36],[.20,.74],[-.36,.72],[-1.55,-.28],[1.60,-.22],[.80,-.42],[-.78,.72],[.95,.72],[-1.9,.1],[1.95,.1]];
  spots.forEach(([x,y],i)=>hands.push([x+(R()-.5)*.1,y+(R()-.5)*.1,.235+R()*.07,(R()-.5)*.95,R()>.5?1:-1,Math.floor(R()*4),.55+R()*.45]));
  const hs=hands.map(h=>`stamp(p,vec2(${h[0].toFixed(3)},${h[1].toFixed(3)}),${h[2].toFixed(3)},${h[3].toFixed(3)},${h[4]}.,${h[5]},${h[6].toFixed(2)},c);`).join('\n');
  new FSPass(NOISE+HAND+`uniform sampler2D h;
    vec3 pig(int i){return i==0?vec3(.30,.060,.020):i==1?vec3(.20,.036,.018):i==2?vec3(.035,.026,.024):vec3(.46,.17,.05);}
    void stamp(vec2 p,vec2 o,float s,float a,float m,int k,float st,inout vec3 c){vec2 q=(p-o)/s;float ca=cos(a),sa=sin(a);q=mat2(ca,-sa,sa,ca)*q;q.x*=m;
      if(length(q)>2.2)return;float n=fbm2(p*7.+o*9.,4);float d=handSD(q+(vec2(vn2(q*9.),vn2(q*9.+7.))-.5)*.03);
      float sp=fbm2(p*160.+o,3);float halo=exp(-max(d,0.)*(2.6+2.5*n))*smoothstep(-.012,.03,d);
      halo*=smoothstep(.12,.55,halo*1.25+sp*.75-.32);halo*=smoothstep(.2,.6,n+.22)*.9+.1;halo*=smoothstep(-1.1,-.35,q.y);
      c=mix(c,pig(k)*(.7+.6*sp),clamp(halo*st*1.2,0.,.94));}
    void main(){vec2 uv=gl_FragCoord.xy/vec2(${BW}.,${BH}.);vec2 p=(uv-.5)*vec2(6.,3.);float H=texture(h,uv).r;
      float a=fbm2(p*1.3+4.,5),b=fbm2(p*4.+20.,6),d=fbm2(p*23.,5);
      vec3 c=mix(vec3(.30,.205,.125),vec3(.52,.40,.265),smoothstep(.3,.7,a*.6+b*.4));c=mix(c,vec3(.33,.16,.075),smoothstep(.52,.78,b)*.55);
      c*=.72+.55*d;float drip=fbm2(vec2(p.x*7.,p.y*.7+3.),5);c=mix(c,vec3(.62,.54,.43),smoothstep(.56,.75,drip)*.35);c=mix(c,c*.35,smoothstep(.6,.8,fbm2(vec2(p.x*3.+9.,p.y*.5),4))*.6);
      ${hs}
      c*=mix(.55,1.05,smoothstep(.15,.6,H));O=vec4(c,mix(.62,.95,d));}`,{h:{value:hT.texture}}).render(r,aT);

  const pass=new RayPass(/*glsl*/`
    uniform sampler2D tH,tN,tA;uniform vec3 L0;uniform float fire,strike,emb;uniform vec3 E;uniform float Er;uniform vec3 fpos;uniform float haze,uMoonK;
    float ht(vec2 p){return textureLod(tH,p/vec2(6.,3.)+.5,0.).r-.42;}
    // --- flame: advected sheets in a tapering column
    uniform float uFh;
    // each tongue is a tapering column whose centre line is carried upward by the draught, so it bends but never breaks
    float tongue(vec3 q,float t,float h,float r,vec2 o,float k){float y=q.y/h;if(y<-.03||y>1.12)return -1.;float yy=clamp(y,0.,1.);
      float up=q.y*2.6-t*2.7;vec2 c=o*(1.-.35*yy)+(vec2(vn3(vec3(up,k,t*.6)),vn3(vec3(up,k+9.,t*.6)))-.5)*yy*.40+(vec2(vn3(vec3(up*2.7,k+3.,t)),vn3(vec3(up*2.7,k+5.,t)))-.5)*yy*.13;
      float R=r*(.62+1.05*yy)*pow(1.-yy,.72)*smoothstep(-.03,.10,y)*(1.-.12*yy);return (R-length(q.xz-c))/r;}
    float flame(vec3 p,float t){vec3 q=p-fpos;if(q.y<-.05||q.y>uFh*1.15)return 0.;
      float s=tongue(q,t,uFh,.105,vec2(-.01,0.),1.);s=max(s,tongue(q,t+4.,uFh*.70,.082,vec2(-.105,.03),21.));s=max(s,tongue(q,t+9.,uFh*.60,.078,vec2(.11,-.02),37.));s=max(s,tongue(q,t*1.1+2.,uFh*.42,.07,vec2(.03,.10),55.));
      if(s<-.9)return 0.;float y=q.y/uFh;vec3 w=q*vec3(9.,3.6,9.)-vec3(0,t*7.5,0);w+=(vec3(vn3(w*1.3+2.),vn3(w*1.3+17.),vn3(w*1.3+31.))-.5)*1.1;float n=vn3(w)*.52+vn3(w*2.2+5.)*.27+vn3(w*4.7+9.)*.14+vn3(w*9.6+4.)*.07;
      s+=(n-.5)*(.7+1.5*y);if(s<=0.)return 0.;float sheet=1.-abs(vn3(w*.8+vec3(0,0,t*.8))*2.-1.);float s2=1.-abs(vn3(w*vec3(2.1,1.2,2.1)+vec3(7,0,t*1.3))*2.-1.);sheet=mix(sheet,sheet*(.35+1.1*s2*s2*s2),.75);
      float body=smoothstep(0.,.42,s),edge=smoothstep(0.,.10,s)*exp(-s*3.2);return (body*(.10+.86*sheet*sheet)+edge*.55)*smoothstep(1.12,.45,y)*(.45+.55*smoothstep(.0,.16,y));}
    float shadow(vec3 p,vec3 l,float j){vec3 d=l-p;float s=1.;for(int i=0;i<11;i++){float k=(float(i)+j)/11.;k*=k;vec3 q=p+d*k*.5;float g=ht(q.xy)-q.z;s=min(s,1.-smoothstep(-.004,.012,g));}return s;}
    vec3 lit(vec3 p,vec3 n,vec3 v,vec3 alb,float ro,vec3 l,float j){vec3 d=l-p;float D=dot(d,d);d/=sqrt(D);float nl=max(dot(n,d),0.);if(nl<=0.)return vec3(0);
      vec3 h=normalize(d+v);float a=ro*ro,nh=max(dot(n,h),0.);float g=a*a/(3.14*pow(nh*nh*(a*a-1.)+1.,2.));float sh=shadow(p+n*.006,l,j);
      return (alb/3.14+vec3(.035)*g*.35)*nl*sh/(D+.03);}
    void main(){vec3 ro,rd;camRay(gl_FragCoord.xy,ro,rd);float j=dither();vec3 col=vec3(0);
      // wall
      float t0=(.42-ro.z)/rd.z;t0=max(t0,0.);float t1=(-.42-ro.z)/rd.z;float t=t0;vec3 p;float dt=(t1-t0)/26.;float pt=t0;
      for(int i=0;i<27;i++){p=ro+rd*t;if(p.z<ht(p.xy))break;pt=t;t+=dt*(i==0?j:1.);}
      for(int i=0;i<5;i++){float m=.5*(pt+t);p=ro+rd*m;if(p.z<ht(p.xy))t=m;else pt=m;}
      p=ro+rd*t;vec2 uv=p.xy/vec2(6.,3.)+.5;vec4 N=textureLod(tN,uv,0.);vec4 A=textureLod(tA,uv,clamp(log2(t*1.1),0.,4.));
      vec2 e=vec2(0);if(t<2.2){float e0=fbm2(p.xy*210.,2);e=vec2(e0-fbm2(p.xy*210.+vec2(.6,0),2),e0-fbm2(p.xy*210.+vec2(0,.6),2));}
      vec3 n=normalize(N.xyz+vec3(e*.9*smoothstep(3.,.8,t),0));vec3 v=-rd;
      vec3 fc=blackbody(2120.)*vec3(1.,.98,.92);
      vec3 w=lit(p,n,v,A.rgb,A.a,L0,j)*fire*fc*2.05;
      if(strike>.004)w+=lit(p,n,v,A.rgb,A.a,fpos+vec3(.05,.12,.25),j)*strike*vec3(1.,.74,.46)*11.;
      w+=A.rgb*N.a*(.5+.5*n.y*-1.)*fire*fc*.045;w*=mix(1.,N.a,.75);
      {vec3 m=normalize(vec3(-.86,.42,.30));w+=A.rgb*N.a*N.a*max(dot(n,m),0.)*vec3(.20,.36,.62)*.030*uMoonK*smoothstep(2.6,-2.6,p.x);}
      {vec3 d=E-p;float D=dot(d,d);w+=A.rgb*max(dot(n,d)/sqrt(D),0.)/(D+.01)*emb*fc*.012;}
      col=w;
      // light scattered in the smoky air (closed-form point-light integral)
      vec3 q=ro-L0;float b=dot(rd,q),c=dot(q,q),s=1./sqrt(max(c-b*b,1e-4));float I=s*(atan((t+b)*s)-atan(b*s));
      col+=fc*I*.0062*fire*haze*(.5+vn3(ro+rd*1.1+vec3(0,-uTime*.25,0)));
      // flame volume
      {vec2 o=ro.xz-fpos.xz,d=rd.xz;float a=dot(d,d),B=dot(o,d),C=dot(o,o)-.14;float D=B*B-a*C;
       if(D>0.&&fire>.001){D=sqrt(D);float ta=max((-B-D)/a,0.),tb=min((-B+D)/a,t);if(tb>ta){float ds=(tb-ta)/42.;vec3 em=vec3(0);float T=1.;
         for(int i=0;i<42;i++){vec3 x=ro+rd*(ta+(float(i)+j)*ds);float f=flame(x,uTime);if(f>.002){float y=x.y-fpos.y;float K=mix(1480.,2320.,pow(min(f,1.),.55))-y*260.;em+=T*blackbody(K)*vec3(1.,.90,.66)*pow(f,1.7)*ds*74.;T*=1.-min(f*ds*2.6,.5);}}
         col=col*T+em*min(fire,1.4);}}}
      // hero ember, up close: cracked glowing charcoal
      {vec3 o=ro-E;float b2=dot(o,rd),c2=dot(o,o);float dd=c2-b2*b2;vec3 pd=normalize(o-rd*b2);float R=Er*(.66+.55*vn3(pd*1.9+vec3(0,0,uTime*.5))+.10*vn3(pd*9.));
       if(dd<R*R*1.0){float h=-b2-sqrt(R*R-dd);if(h>0.){vec3 s=(o+rd*h)/R;vec3 m=s*2.6+vec3(uTime*.35,0,0);float f=fbm3(m,5);float cr=1.-smoothstep(.0,.10,abs(fbm3(m*1.3+7.,5)-.5));float fr=1.-max(dot(-rd,s),0.);
          float K=1250.+smoothstep(.35,.7,f)*650.+cr*650.;vec3 em=blackbody(K)*vec3(1.,.62,.30)*(.05+.85*smoothstep(.42,.70,f)+3.2*cr*smoothstep(.3,.6,f+.12))*(1.+fr*fr*2.6);em*=.55+.8*fbm3(m*9.,3);col=mix(col,em*1.5*emb,smoothstep(1.,.9,dd/(R*R)));}}
       float gl=R/max(sqrt(dd),R*.9);col+=vec3(1.,.30,.06)*emb*(pow(gl,2.4)*.42*step(R*R,dd)+pow(gl,1.15)*.022)*step(0.,-b2);}
      O=vec4(col,1);}`,
    {tH:{value:hT.texture},tN:{value:nT.texture},tA:{value:aT.texture},L0:{value:new THREE.Vector3()},fire:{value:0},strike:{value:0},emb:{value:0},E:{value:new THREE.Vector3()},Er:{value:.004},fpos:{value:new THREE.Vector3(-.02,-.90,.72)},haze:{value:1},uMoonK:{value:1},uFh:{value:.8}});

  const pts=bokehPoints(900);const ps=new THREE.Scene();ps.add(pts);
  const P=[];{const q=rng(7);
    for(let k=0;k<2;k++)for(let i=0;i<190;i++){const a=q()*6.283,f=i%4===0?1.75:1,b=q();P.push({k:0,t0:[.42,.92][k]+q()*.035,life:(.22+q()*q()*.85)/f,v:[Math.cos(a)*(.25+q()*2.2)*f,(.5+q()*2.7)*f,Math.sin(a)*(.3+q()*1.3)*f],r:.0007+b*b*b*.0016,g:.35+1.9*Math.pow(q(),3),s:q()});}
    for(let i=0;i<420;i++){P.push({k:1,t0:.95+q()*2.8,life:.9+q()*1.6,x:(q()-.5)*.34,z:(q()-.5)*.3,vy:.55+q()*.95,a:q()*6.28,w:1.5+q()*3,amp:.05+q()*.16,r:.0007+Math.pow(q(),4)*.0021,g:.35+1.8*Math.pow(q(),3),s:q()});}}
  const FP=[-.02,-.90,.72];
  const spark=(p,t)=>{const d=t-p.t0;if(d<0||d>p.life)return null;const u=d/p.life;
    if(p.k===0){const drag=(1-Math.exp(-d*3.2))/3.2;return[FP[0]+p.v[0]*drag,FP[1]+.16+p.v[1]*drag-2.6*d*d*.5,FP[2]+p.v[2]*drag,(1-u)*(1-u)*34,2600-900*u,p.r];}
    const sw=p.amp*(0.4+d);return[FP[0]+p.x+Math.sin(p.a+d*p.w)*sw+d*.05,FP[1]+.28+p.vy*d,FP[2]+p.z+Math.cos(p.a*1.7+d*p.w*.8)*sw,Math.sin(Math.PI*Math.min(1,u*1.05+.02))*(7+5*Math.sin(p.s*50+t*30)),1900-500*u,p.r];};
  const bb=T=>{const x=T/100;return[1,Math.pow(clamp(.39008*Math.log(x)-.63184),2)*.8,x<=19?0:Math.pow(clamp(.54321*Math.log(x-10)-1.19625),2)*.6];};
  const cam=new THREE.PerspectiveCamera(36,ctx.asp,.002,50);
  const ember=t=>{const e=smoother(1.55,2.85,t);const y=lerp(-.72,.115,e),sw=(1-e);return[lerp(-.02,0,e)+Math.sin(t*5.2)*.13*sw+Math.sin(t*2.1)*.012*(1-smoother(2.6,3.1,t)),y+Math.sin(t*3.3)*.008*(1-smoother(2.7,3.1,t)),lerp(.78,.60,e)];};
  const state=t=>{
    const st=Math.exp(-Math.max(0,t-.42)*13)*(t>.42?1:0)*.8+Math.exp(-Math.max(0,t-.92)*10)*(t>.92?1:0)*1.3;
    const catchF=smoother(.98,1.75,t);const fl=1+.22*fbm1(t*9,2)+.12*fbm1(t*21,5);
    return{st,fire:catchF*fl*(1+.35*Math.exp(-Math.pow((t-1.35)/.22,2)))};};
  let S;const dirV=new THREE.Vector3();
  return {spp:44,shutter:.42,
    look:t=>({exposure:1.0,bloom:.26,halation:.10,streak:.03,grain:.045,vig:.55,contrast:1.36,sat:1.12,streakC:[1,.6,.3],bloomThr:.9,fade:1}),
    begin(t){S=state(t);},
    draw(t,target,c){
      const s=state(t),e=ember(t);const u=pass.u;u.uTime.value=t;u.fire.value=s.fire;u.uFh.value=key([[.95,.10],[1.25,.42],[1.6,.92],[1.9,.80],[2.4,.90],[3.5,.84]],t);u.uMoonK.value=sstep(.0,1.2,t);u.strike.value=s.st;
      const fj=()=>(c.rnd()-.5);
      const alt=c.i&1;u.L0.value.set(FP[0]+(alt?-.05:0)+.10*fbm1(t*7,11)+fj()*.10,FP[1]+(alt?.58:.34)+.09*fbm1(t*8,13)+fj()*.12,FP[2]-.16+fj()*.10);
      const eg=smoother(1.5,1.9,t);u.emb.value=eg*(1+.12*fbm1(t*14,23));u.E.value.set(...e);u.Er.value=.0042;
      // camera: hold - drift in - then lock on to the ember and fall into it
      const z=smoother(1.9,3.36,t);const d0=key([[0,2.35],[1.0,2.25],[2.0,1.92],[3.6,1.7]],t);
      const dist=Math.exp(lerp(Math.log(d0),Math.log(.0112),Math.pow(z,1.35)));
      const k=smoother(1.75,2.75,t);const tx=lerp(.02,e[0],k),ty=lerp(key([[0,-.46],[1.1,-.42],[1.75,-.30],[2.4,-.04],[3,.1]],t),e[1],k),tz=lerp(0,e[2],smoother(1.9,2.6,t));
      const sh=.006*(1-z);const px=tx+lerp(.16,.0,smoother(1.4,2.6,t))*Math.cos(t*.35)+sh*fbm1(t*1.6,31),py=ty-.05*(1-z)+sh*fbm1(t*1.7,37);
      lookAt(cam,[px,py,tz+dist],[tx,ty,tz],.004*fbm1(t*.9,3)+.05*z);
      const foc=lerp(dist-.0+(tz?0:0),dist,1);const fw=lerp(dist+tz-.05,dist,smoother(1.7,2.3,t));
      const ap=lerp(.0060,.00035,Math.pow(z,.4));c.lens(cam,Math.max(fw,.008),ap);
      pass.cam(cam,target,c).render(r,target);
      let n=0;const f=pts.material.uniforms;f.uFocus.value=fw;f.uAperture.value=ap;f.uMaxCoc.value=.06;f.uPx.value=1/H;c.pin(cam);
      // a spark is a hot thread: it burns brightest at its head and thins out behind, so weight the open shutter towards its end
      const uu=(c.i+.5)/c.n,late=(uu-.5)*.42/24,wt=Math.pow(uu,1.6)*2.6,wr=.45+.55*uu;
      const CP=cam.position,CD=cam.getWorldDirection(dirV);
      for(const p of P){const ts=t+late*(p.k?.55:1.0),dt=(p.k?.0272:.0350)/c.n;const a=spark(p,ts);if(!a)continue;const b=spark(p,ts+dt)||a;const col=bb(a[4]);const zz=(a[0]-CP.x)*CD.x+(a[1]-CP.y)*CD.y+(a[2]-CP.z)*CD.z;if(zz<.004)continue;
        const big=Math.hypot(a[5],ap*Math.abs(zz-fw)/fw)/zz,near=1-sstep(.0036,.0070,big);if(near<=0)continue; // nothing brushes the lens
        const g=Math.max(a[3],0)*p.g*wt*2.6*near;pts.setP(n++,a[0],a[1],a[2],a[5]*wr,g*col[0],g*col[1],g*col[2],1,b[0]-a[0],b[1]-a[1],b[2]-a[2]);}
      pts.commit(n);r.autoClear=false;r.setRenderTarget(target);r.render(ps,cam);r.autoClear=true;
    }};
}
