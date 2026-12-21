// V. Machine. A skimming flight, a hair above the silicon.
import * as THREE from 'three';
import { RayPass, FSPass, bokehPoints, rng, key, smoother, lerp, clamp, fbm1, lookAt, rt } from '../lib/util.js';

export default async function(ctx){
  const { renderer:r, H }=ctx;const R=rng(99);const N=4096;
  // --- floorplan drawn as height / material / signal maps (die is 8 x 8 units)
  const cv=()=>{const c=document.createElement('canvas');c.width=c.height=N;const g=c.getContext('2d',{willReadFrequently:false});return[c,g];};
  const [cA,A]=cv();   // R height, G metal, B tint id
  const [cB,B]=cv();   // R signal phase, G signal mask, B micro texture id
  A.fillStyle='rgb(40,20,40)';A.fillRect(0,0,N,N);B.fillStyle='rgb(0,0,40)';B.fillRect(0,0,N,N);
  const px=v=>v/8*N;const rect=(g,x,y,w,h,c)=>{g.fillStyle=c;g.fillRect(px(x),px(y),px(w),px(h));};
  const blocks=[];const split=(x,y,w,h,d)=>{if(d<=0||(w*h<.35&&R()<.35)||Math.min(w,h)<.22){blocks.push([x,y,w,h]);return;}const k=.32+R()*.36;if(w>h){split(x,y,w*k,h,d-1);split(x+w*k,y,w*(1-k),h,d-1);}else{split(x,y,w,h*k,d-1);split(x,y+h*k,w,h*(1-k),d-1);}};
  split(0,0,8,8,8);
  for(const [x,y,w,h] of blocks){const m=.045,X=x+m,Y=y+m,W=w-2*m,Hh=h-2*m;if(W<.05||Hh<.05)continue;const type=R(),ht=Math.round(58+R()*90),id=Math.round(R()*255);
    rect(A,X,Y,W,Hh,`rgb(${ht},40,${id})`);
    if(type<.42){ // memory arrays
      const c=.052+R()*.03,rr=c*.72;for(let a=X+.03;a<X+W-c;a+=c)for(let b=Y+.03;b<Y+Hh-c;b+=c*1.6){rect(A,a,b,rr,c*1.25,`rgb(${ht+34+R()*14|0},${120+R()*40|0},${id})`);}rect(B,X,Y,W,Hh,'rgb(0,0,120)');}
    else if(type<.72){ // logic: random standard cells
      for(let k=0;k<W*Hh*900;k++){const a=X+R()*W,b=Y+R()*Hh,ww=.012+R()*R()*.09,hh=.012+R()*.03;rect(A,a,b,Math.min(ww,X+W-a),Math.min(hh,Y+Hh-b),`rgb(${ht+R()*52|0},${R()>.6?210:70},${id+R()*30|0})`);}rect(B,X,Y,W,Hh,'rgb(0,0,200)');}
    else { // capped macro with rim
      rect(A,X+.02,Y+.02,W-.04,Hh-.04,`rgb(${Math.min(250,ht+70)},235,${id})`);rect(A,X+.05,Y+.05,W-.1,Hh-.1,`rgb(${Math.min(250,ht+56)},90,${id})`);
      for(let a=X+.08;a<X+W-.1;a+=.05)rect(A,a,Y+.07,.018,Hh-.14,`rgb(${Math.min(255,ht+78)},240,${id})`);}
  }
  // routed buses: gold traces with chamfered corners, carrying pulses
  const route=(pts,w,ph,sig,clear)=>{const go=(g,s,lw)=>{g.strokeStyle=s;g.lineWidth=px(lw);g.lineJoin='bevel';g.lineCap='butt';g.beginPath();pts.forEach((p,i)=>i?g.lineTo(px(p[0]),px(p[1])):g.moveTo(px(p[0]),px(p[1])));g.stroke();};
    if(clear){go(A,'rgb(24,20,40)',w*3.0);go(B,'rgb(0,0,40)',w*3.0);return;}go(A,'rgb(150,255,128)',w);if(sig){let L=0;for(let i=1;i<pts.length;i++){const [a,b]=[pts[i-1],pts[i]],l=Math.hypot(b[0]-a[0],b[1]-a[1]),n=Math.max(1,Math.ceil(l/.03));for(let k=0;k<n;k++){const u=k/n,v=(k+1.4)/n;const q=(ph+(L+l*u)*24)%256;B.strokeStyle=`rgb(${q|0},255,40)`;B.lineWidth=px(w*1.75);B.beginPath();B.moveTo(px(lerp(a[0],b[0],u)),px(lerp(a[1],b[1],u)));B.lineTo(px(lerp(a[0],b[0],v)),px(lerp(a[1],b[1],v)));B.stroke();}L+=l;}}};
  for(let b=0;b<8;b++){const n=6+(R()*9|0),w=.013,g=.030;const x0=2.6+R()*2.8,bend=[1.5+R()*2,4+R()*2.5],dx=[(R()-.5)*1.6,(R()-.5)*1.6];bend[1]=Math.max(bend[1],bend[0]+Math.abs(dx[0])+.55);const bus=[];
    for(let k=0;k<n;k++){const o=(k-n/2)*g;let x=x0+o;const pts=[[x,0]];for(let q=0;q<2;q++){const y=bend[q]+o*(dx[q]>0?-1:1)*.41;pts.push([x,y]);x+=dx[q];pts.push([x,y+Math.abs(dx[q])]);}pts.push([x,8]);bus.push([pts,w,R()*256,R()>.62]);}for(const q of bus)route(...q,true);for(const q of bus)route(...q,false);}
  for(let k=0;k<900;k++){const x=R()*8,y=R()*8,q=.012+R()*.016;A.fillStyle='rgb(190,255,128)';A.beginPath();A.arc(px(x),px(y),px(q),0,7);A.fill();}
  const tx=c=>{const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.NoColorSpace;t.wrapS=t.wrapT=THREE.RepeatWrapping;t.minFilter=THREE.LinearFilter;t.generateMipmaps=false;return t;};
  const tA=tx(cA),tB=tx(cB);
  // soften edges a touch -> bevels that catch light
  const hh=rt(N,N,{format:THREE.RGBAFormat,wrapS:THREE.RepeatWrapping,wrapT:THREE.RepeatWrapping});
  new FSPass(`uniform sampler2D a;void main(){ivec2 i=ivec2(gl_FragCoord.xy);float h=0.,W=0.;for(int x=-2;x<=2;x++)for(int y=-2;y<=2;y++){float w=exp(-float(x*x+y*y)*.45);h+=w*texelFetch(a,(i+ivec2(x,y)+${N})%${N},0).r;W+=w;}
     float wide=0.;for(int k=0;k<20;k++){float g=float(k)*2.4,q=4.+float(k)*1.7;wide+=texelFetch(a,(i+ivec2(vec2(cos(g),sin(g))*q)+${N})%${N},0).r;}wide/=20.;vec4 c=texelFetch(a,i,0);O=vec4(h/W,c.g,c.b,clamp(1.-(wide-h/W)*3.2,.08,1.));}`,{a:{value:tA}}).render(r,hh);
  const pass=new RayPass(/*glsl*/`
    uniform sampler2D tH,tS;uniform vec3 uGlow;uniform float uLift;
    const float HS=.20;
    vec2 U(vec2 p){return vec2(p.x,-p.y)/8.;}
    float ht(vec2 p){return textureLod(tH,U(p),0.).r*HS;}
    float bx(vec3 r,vec3 d,vec3 t,vec2 s){float k=dot(r,d);if(k<=0.)return 0.;vec3 q=r/k-d;vec3 b=cross(d,t);vec2 e=abs(vec2(dot(q,t),dot(q,b)))/s;return smoothstep(1.15,.75,max(e.x,e.y));}
    vec3 env(vec3 r){vec3 c=mix(vec3(.010,.011,.016),vec3(.030,.036,.055),r.y);
      c+=vec3(6.,3.3,1.6)*bx(r,normalize(vec3(-.55,.42,-1.)),normalize(vec3(1,0,-.5)),vec2(.75,.10));
      c+=vec3(1.2,2.6,5.4)*bx(r,normalize(vec3(.9,.55,-.5)),vec3(0,0,1),vec2(.5,.16));
      c+=vec3(1.5,1.2,1.0)*bx(r,normalize(vec3(.0,1.,-.35)),vec3(1,0,0),vec2(1.0,.12));
      c+=vec3(3.4,1.35,.45)*exp(-420.*pow(r.y-.07,2.))*smoothstep(.55,1.,-r.z);return c;}
    void main(){vec3 ro,rd;lensRay(gl_FragCoord.xy,ro,rd);float j=dither();vec3 col=vec3(0);
      float t0=max((HS-ro.y)/rd.y,0.),t1=-ro.y/rd.y;bool sky=rd.y>-.0005||t0>26.;
      vec3 hz=vec3(1.,.38,.12)*(.03+.42*pow(max(-rd.z,0.),14.))*exp(-abs(rd.y)*22.)+vec3(.05,.085,.15)*exp(-abs(rd.y)*5.)*.5+vec3(.003,.004,.008);
      if(!sky){t1=min(t1,t0+6.);float t=t0,pt=t0;vec3 p=ro+rd*t;float n=78.;float dt=(t1-t0)/n;bool hit=false;for(int i=0;i<80;i++){p=ro+rd*t;if(p.y<ht(p.xz)){hit=true;break;}pt=t;t+=dt*(i==0?j:1.);}
        for(int i=0;i<6;i++){float m=.5*(t+pt);p=ro+rd*m;if(p.y<ht(p.xz))t=m;else pt=m;}p=ro+rd*t;
        float e=8./${N}.*(1.+t*.5);vec4 M=textureLod(tH,U(p.xz),0.);vec4 S=textureLod(tS,U(p.xz),0.);
        vec3 n3=normalize(vec3(ht(p.xz-vec2(e,0))-ht(p.xz+vec2(e,0)),2.*e,ht(p.xz-vec2(0,e))-ht(p.xz+vec2(0,e))));
        float mic=vn2(p.xz*vec2(900.,60.))*.5+vn2(p.xz*vec2(70.,1100.))*.5;n3=normalize(n3+vec3((vn2(p.xz*420.)-.5)*.035,0,(vn2(p.xz*420.+9.)-.5)*.035+(mic-.5)*.02));
        vec3 v=-rd;float nv=max(dot(n3,v),0.);float gold=smoothstep(.55,.85,M.g);
        vec3 film=.5+.5*cos(6.2831*(vec3(0.,.33,.62)+(M.b*1.7+nv*1.15+M.r*.8)));vec3 F0=mix(mix(vec3(.05,.07,.10),film*vec3(.30,.34,.42),.75),vec3(1.,.63,.27),gold);
        vec3 F=F0+(1.-F0)*pow(1.-nv,5.)*.7;vec3 rf=reflect(rd,n3);float rg=mix(.16,.09,gold);rf=normalize(rf+(h33(vec3(gl_FragCoord.xy,uSeed))-.5)*rg);float up=smoothstep(-.12,.10,rf.y);
        // horizon self-occlusion of the reflection
        float occ=1.;for(int i=1;i<5;i++){vec3 q=p+rf*float(i)*.035;occ=min(occ,1.-smoothstep(0.,.02,ht(q.xz)-q.y));}
        col=F*env(rf)*up*mix(.18,1.,occ)*M.a+mix(vec3(.010,.014,.022),vec3(.03,.018,.008),gold)*M.a;
        // signals running in the traces
        float ph=fract(S.r*(255./256.)*3.-uTime*2.1);float pu=smoothstep(.5,1.,S.g)*gold*(exp(-ph*15.)+.010);vec3 sc=mix(vec3(1.,.42,.12),vec3(.45,.75,1.2),step(.82,h21(floor(p.xz*1.2))));
        col+=sc*pu*7.;{vec2 q=p.xz*1.;float l=0.;for(int k=0;k<6;k++){float a=float(k)*1.047+j*6.28;vec2 o=q+vec2(cos(a),sin(a))*(.02+.03*fract(j*7.+float(k)*.37));vec4 s2=textureLod(tS,U(o),0.);l+=s2.g*(exp(-fract(s2.r*(255./256.)*3.-uTime*2.1)*9.)+.02);}col+=vec3(1.,.45,.15)*l*.16*(.3+F0);}
        float fog=1.-exp(-pow(t*.21,1.8));col=mix(col,hz,fog);
      } else col=hz;
      O=vec4(col,1);}`,{tH:{value:hh.texture},tS:{value:tB},uGlow:{value:new THREE.Color(1,.5,.2)},uLift:{value:0}});
  const pt=bokehPoints(420),ps=new THREE.Scene();ps.add(pt);const D=[...Array(400)].map(()=>[(R()-.5)*5,.22+R()*R()*.9,-R()*16,R()*6.28,R()]);
  const cam=new THREE.PerspectiveCamera(48,ctx.asp,.005,60);
  return {spp:60,shutter:.30,denoise:.55,
    look:t=>({exposure:1.12,bloom:.32,halation:.07,streak:.20,streakC:[1,.62,.32],grain:.032,vig:.5,contrast:1.24,sat:1.12,bloomThr:.8,streakThr:2.4}),
    draw(t,target,c){
      const z=key([[-.25,.35],[.0,.0],[.6,-.62],[1.1,-1.35],[1.33,-2.0],[1.65,-3.6]],t);const y=key([[-.25,1.5],[.05,1.02],[.5,.74],[1.0,.56],[1.33,.47],[1.65,.36]],t);
      const x=.25*Math.sin(t*2.2+.3)+3.9;lookAt(cam,[x,y,z],[x+.10*Math.cos(t*2.2),key([[-.25,.0],[.3,.06],[1.0,.10],[1.6,.16]],t),z-key([[-.25,.75],[.4,.92],[1.0,1.15],[1.6,1.35]],t)],key([[-.25,-.32],[.4,-.12],[1.0,.10],[1.6,.16]],t));
      c.lens(cam,1,0);const u=pass.u;u.uTime.value=t;const f=key([[-.25,1.55],[.05,1.28],[.5,1.08],[1.0,1.02],[1.5,1.1]],t);u.uLens.value.set(f,.0044,c.i*.618034);pass.cam(cam,target,c).render(r,target);
      let n=0;for(const k of D){const zz=((k[2]-z)%9-9)%9+z;const g=.15+1.5*k[4]*k[4]*k[4];pt.setP(n++,3.9+k[0],k[1],zz,.0016+.002*k[4],g*3,g*1.5,g*.6,1);}
      const m=pt.material.uniforms;m.uPx.value=1/H;m.uFocus.value=f;m.uAperture.value=.0044;m.uMaxCoc.value=.05;pt.commit(n);r.autoClear=false;r.setRenderTarget(target);r.render(ps,cam);r.autoClear=true;
    }};
}
