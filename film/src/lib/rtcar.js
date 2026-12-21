// Formula cars for the ray tracer: instances with spinning wheels, layered materials, liveries.
import * as THREE from 'three';
import { buildBVH, packBVH } from './rt.js';
import { buildF1Body, buildF1Wheel } from './f1.js';
export const NCAR=3;
let kit=null;
export function carKit(){ if(kit)return kit;const t0=performance.now();
  const list=[buildBVH(buildF1Body()),buildBVH(buildF1Wheel(.305,true)),buildBVH(buildF1Wheel(.405,false))];kit=packBVH(list);console.log('f1 bvh',kit.tris,Math.round(performance.now()-t0)+'ms');
  kit.uniforms.uDec={value:decals()};return kit;}
function decals(){const W=4096,H=1360,c=document.createElement('canvas');c.width=W;c.height=H;const g=c.getContext('2d');g.fillStyle='#000';g.fillRect(0,0,W,H);
  // two strips (right side, left side), each covers z -3..3 and y 0..1
  for(const s of[0,1]){const X=z=>(s?(z+3):(3-z))/6*W,Y=y=>(s*.5+(1-y)*.5)*H,S=m=>m/6*W;const txt=(str,z,y,h,o={})=>{g.save();g.translate(X(z),Y(y));if(o.rot)g.rotate(s?-o.rot:o.rot);g.font=`${o.w||'italic 900'} ${S(h)}px "Liberation Sans","DejaVu Sans",Arial,sans-serif`;g.textAlign='center';g.textBaseline='middle';g.fillStyle=o.c||'#f00';if('letterSpacing'in g)g.letterSpacing=(o.ls||0)+'px';g.scale(o.sx||1.12,1);g.fillText(str,0,0);g.restore();};
    txt('IGNIS',.36,.40,.215,{ls:6});txt('27',1.20,.70,.15,{ls:-2,rot:.10});txt('PROMETHEUS',-1.42,.475,.075,{ls:3,rot:-.08});txt('ember',-2.62,.205,.085,{w:'italic 700'});txt('IGNIS',2.47,.89,.105,{ls:3});txt('HELIOS',2.46,.765,.050,{ls:3,w:'700'});txt('aether',-.36,.60,.036,{w:'italic 700'});txt('LUMEN',1.62,.60,.055,{w:'700'});txt('AXIOM',-.75,.30,.05,{w:'700',ls:3});
  }
  const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.NoColorSpace;t.generateMipmaps=true;t.minFilter=THREE.LinearMipmapLinearFilter;t.anisotropy=8;return t;}
export const carUniforms=()=>({...carKit().uniforms,cM:{value:[...Array(NCAR)].map(()=>new THREE.Matrix4())},cI:{value:[...Array(NCAR)].map(()=>new THREE.Matrix4())},cV:{value:[...Array(NCAR)].map(()=>new THREE.Vector3())},cP:{value:[...Array(NCAR)].map(()=>new THREE.Vector4(0,0,1,0))}});
export function carGLSL(){const k=carKit(),f=v=>v.map(x=>x.toFixed(4)).join(',');const b=k.boxes;return /*glsl*/`
  uniform mat4 cM[${NCAR}],cI[${NCAR}];uniform vec3 cV[${NCAR}];uniform vec4 cP[${NCAR}];uniform sampler2D uDec; // cP: wheel angle, angular travel over shutter, rain light, brake glow
  const int RB=${k.roots[0]},RF=${k.roots[1]},RR=${k.roots[2]};
  const vec3 BA=vec3(${f(b[0].slice(0,3))}),BB=vec3(${f(b[0].slice(3))}),FA=vec3(${f(b[1].slice(0,3))}),FB=vec3(${f(b[1].slice(3))}),RA=vec3(${f(b[2].slice(0,3))}),RBx=vec3(${f(b[2].slice(3))});
  struct CHit{float t;int tri;vec2 bc;int car;int part;};
  vec3 wc(int w){return vec3((w&1)==0?1.:-1.,.36,w<2?-1.80:1.80)*vec3(w<2?.8475:.7975,1.,1.);}
  void toWheel(int c,int w,float dt,inout vec3 o,inout vec3 d){o-=wc(w);float s=(w&1)==0?1.:-1.;o.x*=s;d.x*=s;float a=cP[c].x+cP[c].y*dt,k=cos(a),q=sin(a);mat2 R=mat2(k,q,-q,k);o.yz=R*o.yz;d.yz=R*d.yz;}
  bool traceCars(vec3 ro,vec3 rd,float dt,bool any,inout CHit h){bool r=false;
    for(int c=0;c<${NCAR};c++){vec3 o=(cM[c]*vec4(ro-cV[c]*dt,1.)).xyz,d=mat3(cM[c])*rd;vec3 iv=1./mix(d,vec3(1e-7),lessThan(abs(d),vec3(1e-7)));if(!boxHit(o,iv,min(BA,vec3(-1.02,0.,-3.1)),max(BB,vec3(1.02,.5,2.8)),h.t))continue;
      if(boxHit(o,iv,BA,BB,h.t)&&bvh(RB,o,d,any,h.t,h.tri,h.bc)){h.car=c;h.part=0;r=true;if(any)return true;}
      for(int w=0;w<4;w++){vec3 q=wc(w);vec3 m=w<2?vec3(.17,.37,.37):vec3(.22,.37,.37);if(!boxHit(o,iv,q-m,q+m,h.t))continue;vec3 oo=o,dd=d;toWheel(c,w,dt,oo,dd);if(bvh(w<2?RF:RR,oo,dd,any,h.t,h.tri,h.bc)){h.car=c;h.part=w+1;r=true;if(any)return true;}}}
    return r;}
  float occCars(vec3 p,vec3 d,float tm,float dt){CHit h;h.t=tm;return traceCars(p,d,dt,true,h)?0.:1.;}
  struct Surf{vec3 p,n,g,base,emi;float rough,metal,coat,crough;int k;};
  float h1c(vec2 p){p=fract(p*vec2(123.34,345.45));p+=dot(p,p+34.345);return fract(p.x*p.y);}
  float vnc(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h1c(i),h1c(i+vec2(1,0)),f.x),mix(h1c(i+vec2(0,1)),h1c(i+vec2(1,1)),f.x),f.y);}
  Surf carSurf(CHit h,vec3 ro,vec3 rd,float dt){Surf s;vec3 N,G;int k=triInfo(h.tri,h.bc,N,G);s.k=k;s.p=ro+rd*h.t;vec3 l=(cM[h.car]*vec4(s.p-cV[h.car]*dt,1.)).xyz;vec3 q=l;
    if(h.part>0){int w=h.part-1;vec3 dd=vec3(0);q=l;toWheel(h.car,w,dt,q,dd);float a=cP[h.car].x+cP[h.car].y*dt,c=cos(a),z=sin(a);mat2 R=mat2(c,-z,z,c);N.yz=R*N.yz;G.yz=R*G.yz;if((w&1)==1){N.x=-N.x;G.x=-G.x;}}
    vec3 LN=N;N=normalize(mat3(cI[h.car])*N);G=normalize(mat3(cI[h.car])*G);if(dot(G,rd)>0.){G=-G;N=-N;}if(dot(N,rd)>-.01)N=normalize(N-rd*(dot(N,rd)+.02));
    s.n=N;s.g=G;s.emi=vec3(0);s.coat=0.;s.crough=.02;s.metal=0.;s.rough=.5;s.base=vec3(.03);
    vec3 A=h.car==0?vec3(.86,.115,.012):h.car==1?vec3(.62,.64,.66):vec3(.006,.050,.048),B=vec3(.012,.012,.013),C=h.car==0?vec3(.80,.78,.74):h.car==1?vec3(.02,.045,.18):vec3(.62,.50,.24);
    if(k==0){ // painted panels: colour split by a rising sweep line, pinstripe, decals
      float z=q.z,y=q.y,ax=abs(q.x);float line=.300+.115*sin(z*1.05+.55)+.20*smoothstep(.55,2.3,z);if(z<-1.2)line=mix(.33,.22,smoothstep(-1.2,-2.7,z));float e=y-line;
      vec3 col=mix(B,A,smoothstep(-.0015,.0015,e));col=mix(col,C,smoothstep(.0085,.0065,abs(e+.013)));
      if(z>1.02&&ax<.35){float dg=z*.86+y*.5;float st=smoothstep(.0,.004,abs(fract(dg*3.4)-.5)-.33+.10*(z-1.2));col=mix(col,B,st*step(1.45,dg+.0)*step(0.,e));}
      if(z<-2.62&&ax<.125)col=C;
      if(z<-2.40&&(ax>.30))col=mix(A,B,smoothstep(.30,.302,abs(ax-.62)));
      if(z>2.18&&ax>.45)col=mix(col,A,step(.70,y));
      if(abs(LN.x)>.30||ax>.9){bool rs=LN.x>0.;float side=rs?0.:.5;vec2 uv=vec2((rs?3.-z:z+3.)/6.,1.-(side+(1.-y)*.5));vec4 d=textureLod(uDec,uv,0.);col=mix(col,C*(e<0.||h.car==1?1.:1.)*vec3(1.),d.r);}
      // shut lines
      float sl=min(min(abs(z+1.02+.05*y),abs(z-.62-.1*y)),abs(z+2.22));if(ax<.75&&z>-2.4)col*=mix(.12,1.,smoothstep(.0012,.0028,sl));
      float dirt=vnc(q.zy*vec2(9.,31.))*.5+vnc(q.zy*vec2(41.,93.))*.5;float low=smoothstep(.55,.05,y);col=mix(col,vec3(.055,.048,.040),(.06+.42*low)*smoothstep(.42,.85,dirt));
      s.base=col;s.metal=.42*step(.05,max(col.r,max(col.g,col.b)));s.rough=.30;s.coat=1.;s.crough=mix(.018,.15,low*smoothstep(.35,.8,dirt));}
    else if(k==1){vec2 u=(abs(LN.y)>.6?q.xz:q.zy)*260.;float w=step(.5,fract((floor(u.x)+floor(u.y))*.25));float th=w>.5?fract(u.x):fract(u.y);s.base=mix(vec3(.010),vec3(.026),w*.6+.4*th);s.rough=.34;s.metal=.2;s.coat=.85;s.crough=.07+.10*vnc(q.xz*17.);}
    else if(k==2){float r=length(q.yz),a=atan(q.y,q.z);float tr=smoothstep(.345,.356,r);float gr=vnc(vec2(q.x*160.,a*70.));float marb=vnc(vec2(q.x*38.,a*26.));s.base=mix(vec3(.0125),vec3(.020,.019,.0185),tr*(.4+.8*gr));s.rough=mix(.52,.70+.2*gr,tr);s.base*=.8+.5*marb;
      float seg=step(.23,abs(abs(mod(a+.55,3.14159265)-1.5707963)-.62));float band=smoothstep(.2605,.2625,r)*smoothstep(.2865,.2845,r)*step(0.,q.x)*(abs(mod(a,3.14159265)-1.5707963)<1.02?1.:0.);vec3 bc=h.car==0?vec3(.70,.030,.018):h.car==1?vec3(.75,.50,.03):vec3(.66);s.base=mix(s.base,bc,band*.92);
      float lt=step(0.,q.x)*smoothstep(.296,.298,r)*smoothstep(.324,.322,r)*step(.35,fract(a*11.))*step(.30,vnc(vec2(a*34.,r*90.)))*step(abs(mod(a,3.14159265)-1.5707963),.55);s.base=mix(s.base,vec3(.55),lt*.75);
      s.base=mix(s.base,vec3(.05,.046,.042),.25*(1.-tr)*smoothstep(.5,.9,marb));s.n=normalize(N+(vec3(gr,marb,vnc(q.xz*120.))-.5)*.10*tr);}
    else if(k==3){s.base=vec3(.56,.55,.53);s.metal=1.;s.rough=.24;}
    else if(k==4){s.base=vec3(.55,.24,.05)*.6;s.metal=1.;s.rough=.05;s.coat=1.;s.crough=.01;}
    else if(k==5){s.base=vec3(.0065);s.rough=.75;}
    else if(k==6){s.base=vec3(.25,.01,.01);s.emi=vec3(1.,.028,.010)*(30.*cP[h.car].z+.6);s.rough=.2;s.coat=1.;}
    else if(k==7){float r=length(q.yz);s.base=mix(vec3(.018),A*.9,smoothstep(.205,.207,r)*smoothstep(.215,.213,r));s.rough=.32;s.coat=.8;s.crough=.08;}
    else if(k==8){s.base=vec3(.02);s.emi=vec3(1.,.20,.03)*2.6;}
    else if(k==9){float st=step(.004,abs(q.y-.735-.30*(q.z-.03)));s.base=mix(vec3(.82),A,smoothstep(.0,.002,q.y-.775));s.base=mix(B,s.base,st);if(q.z<-.38)s.base=B;s.rough=.35;s.coat=1.;}
    else if(k==10){s.base=vec3(.85);s.metal=1.;s.rough=.03;}
    else if(k==11){s.base=A;s.rough=.4;s.coat=1.;}
    else if(k==12){s.base=vec3(.02);s.emi=q.y>1.?(h.car==0?vec3(.02,.02,.02):vec3(.9,.8,.05)*1.5):vec3(.2,.55,1.)*1.6;s.rough=.2;}
    return s;}
`;}
