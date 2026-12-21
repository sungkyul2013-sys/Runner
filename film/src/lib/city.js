// A dusk metropolis with real construction: every facade is solved as nested recesses (pier > spandrel > reveal > glass > room),
// and every pixel sends one ray through the block grid: glass sees the towers across the street, stone gathers their light.
import * as THREE from 'three';
import { rng } from './util.js';
export const SKY=/*glsl*/`
  const vec3 SUN=vec3(-.5190,.0560,-.8529);
  vec3 skyc(vec3 d){float y=max(d.y,0.);float az=max(dot(normalize(d.xz+1e-5),normalize(SUN.xz)),0.);
    vec3 c=mix(vec3(.150,.235,.390),vec3(.020,.050,.130),smoothstep(0.,.62,y));c=mix(c,vec3(.42,.30,.30),exp(-y*7.)*.55);
    c+=vec3(1.,.40,.11)*exp(-y*7.5)*(.05+1.25*pow(az,6.));c+=vec3(.60,.20,.13)*exp(-y*3.)*.36*pow(az,2.);c+=vec3(1.,.55,.22)*2.2*pow(max(dot(d,SUN),0.),180.);return c;}
  vec3 haze(vec3 d,float y){vec3 h=normalize(vec3(d.x,max(d.y,0.)*.6+.045,d.z));return skyc(h)*vec3(.60,.64,.74)+vec3(.20,.092,.036)*exp(-max(y,0.)*.20);}
  float fogA(float t,float y){return 1.-exp(-pow(t*.0060,1.3)*mix(.88,.52,smoothstep(0.,36.,y)));}`;
export const CITY=SKY+/*glsl*/`
  uniform highp sampler2D tBox,tCell,tIdx;
  const float CS=3.;const vec2 CO=vec2(-87.,-210.);const ivec2 CN=ivec2(58,98);
  struct Hit{float t,id,st,y0;vec3 n,c,h;};
  bool cityHit(vec3 ro,vec3 rd,float tm,out Hit H){H.t=tm;bool hit=false;vec3 sg=vec3(rd.x<0.?-1.:1.,rd.y<0.?-1.:1.,rd.z<0.?-1.:1.);vec3 iv=sg/max(abs(rd),vec3(1e-6));
    vec2 p=(ro.xz-CO)/CS,fp=floor(p);ivec2 c=ivec2(fp);vec2 inv=abs(iv.xz)*CS;vec2 nt=mix(p-fp,1.-(p-fp),step(0.,sg.xz))*inv;float te=0.;
    for(int i=0;i<64;i++){if(c.x<0||c.y<0||c.x>=CN.x||c.y>=CN.y)break;float tn=min(nt.x,nt.y);float ya=ro.y+rd.y*te,yb=ro.y+rd.y*min(tn,tm);if(rd.y>0.&&ya>84.)break;
      vec4 ce=texelFetch(tCell,c,0);
      if(min(ya,yb)<ce.z){int s=int(ce.x),n=int(ce.y);for(int k=0;k<n;k++){int b=int(texelFetch(tIdx,ivec2((s+k)&511,(s+k)>>9),0).r);vec4 A=texelFetch(tBox,ivec2((b&255)*2,b>>8),0),B=texelFetch(tBox,ivec2((b&255)*2+1,b>>8),0);
        vec3 o=ro-A.xyz,a=(-sg*B.xyz-o)*iv,e=(sg*B.xyz-o)*iv;float t0=max(a.x,max(a.y,a.z)),t1=min(e.x,min(e.y,e.z));
        if(t0<t1&&t0>1e-3&&t0<H.t){H.t=t0;H.n=-sg*(a.x==t0?vec3(1,0,0):a.y==t0?vec3(0,1,0):vec3(0,0,1));H.id=A.w;H.st=B.w;H.c=A.xyz;H.h=B.xyz;hit=true;}}}
      if(H.t<=tn&&hit)break;if(tn>tm)break;te=tn;if(nt.x<nt.y){nt.x+=inv.x;c.x+=int(sg.x);}else{nt.y+=inv.y;c.y+=int(sg.z);}}
    return hit;}
  // ---- facade grammar. A: outer opening, B: window opening inside it (cell units), depths in world units
  struct Fc{vec2 cell;vec4 A,B;float dA,dB,mg,refl,resid;vec2 mul;vec3 wall,span,frame;};
  Fc facade(float st,float id,float W){float a=h11(id*.37+.13),b=h11(id*.71+.57),c=h11(id*1.31+.31);Fc f;f.resid=0.;f.refl=.05;f.mul=vec2(1.);f.mg=.10;float fw=.34;
    vec3 stone=b<.30?vec3(.44,.38,.30):b<.52?vec3(.30,.145,.095):b<.68?vec3(.20,.115,.085):b<.86?vec3(.36,.34,.31):vec3(.52,.49,.43);f.wall=stone*(.8+.4*c);f.span=f.wall*.86;f.frame=c<.5?vec3(.045,.042,.040):vec3(.30,.29,.27);
    if(st<.5){fw=mix(.27,.38,a);f.A=vec4(.19,.17,.81,.885);f.dA=.011;f.B=vec4(.235,.215,.765,.845);f.dB=.040;f.mul=vec2(c<.4?2.:1.,2.);f.resid=a<.6?1.:0.;f.span=f.wall*1.12;}
    else if(st<1.5){fw=mix(.15,.24,a);f.A=vec4(.045,.018,.955,.982);f.dA=.012;f.B=vec4(.06,.235,.94,.965);f.dB=.015;f.mg=0.;f.refl=mix(.16,.34,b);f.wall=mix(vec3(.05,.052,.056),vec3(.26,.25,.24),step(.6,c));f.span=mix(vec3(.035,.042,.050),vec3(.10,.105,.11),b);f.frame=f.wall;}
    else if(st<2.5){fw=mix(.19,.27,a);f.A=vec4(.20,-9.,.80,9.);f.dA=.062;f.B=vec4(.235,.31,.765,.965);f.dB=.078;f.mg=.05;f.refl=.10;if(c>.55){f.wall=vec3(.060,.052,.046);f.span=vec3(.040,.036,.034);}else f.span=f.wall*.55;}
    else if(st<3.5){fw=mix(.42,.56,a);f.A=vec4(-9.,.365,9.,.955);f.dA=.040;f.B=vec4(.015,.385,.985,.94);f.dB=.046;f.mul=vec2(3.,1.);f.mg=.0;f.refl=.13;f.wall=mix(vec3(.40,.385,.36),vec3(.24,.235,.23),b);f.span=f.wall;}
    else if(st<4.5){fw=mix(.62,.80,a);f.A=vec4(.045,.075,.955,1.001);f.dA=.150;f.B=vec4(.12,.075,.88,.83);f.dB=.160;f.mul=vec2(3.,1.);f.mg=.14;f.resid=1.;f.wall=mix(vec3(.42,.40,.37),vec3(.20,.19,.185),step(.6,b));f.span=f.wall*.8;}
    else{fw=mix(.85,1.25,a);f.A=vec4(.055,.0,.945,.92);f.dA=.050;f.B=vec4(.07,.07,.93,.70);f.dB=.060;f.mul=vec2(3.,1.);f.mg=.05;f.refl=.06;f.wall*=.7;f.span=vec3(.05);}
    float w=W-2.*f.mg;fw=w/max(1.,floor(w/fw+.5));f.cell=vec2(fw,st>4.5?.54:.36);return f;}
  vec3 bulb(float h){return h<.34?vec3(1.,.54,.21):h<.66?vec3(1.,.64,.33):h<.86?vec3(1.,.78,.55):h<.97?vec3(.86,.93,1.):vec3(.55,.70,1.);}
  // light of one room (level, colour) — the same function answers camera, reflection and bounce rays
  vec4 room(vec2 rm,float id,Fc f){float h=h21(rm+id*13.7),h2=h21(rm*1.7+id*3.1),k=h21(vec2(rm.y,id*2.3));vec3 c;float on;
    if(f.resid>.5){on=step(h,.40+.12*sin(id));c=bulb(h2*.90);}
    else{float occ=mix(.10,.62,pow(h11(id*1.7),1.3));float zone=smoothstep(.32,.72,vn2(rm*vec2(.35,.22)+id));on=max(step(h,occ*zone*1.3),step(.88,k)*step(h,.93));c=mix(bulb(.30+.62*h11(id*5.+floor(rm.y/4.))),bulb(h2),.25);}
    return vec4(c,on*exp2(-2.1+2.7*h21(rm*2.3+id*7.)+(f.resid>.5?-.35:0.)));}
  float rmN(float id,Fc f){return f.resid>.5?1.:f.cell.x>.4?1.:2.+floor(h11(id*4.1)*3.);}
  vec3 ambE(vec3 n,float y){return vec3(.055,.082,.135)*(.30+.70*smoothstep(0.,22.,y))*(.7+.3*n.y)+vec3(1.,.50,.21)*(.11*exp(-y*.75)+.018);}
  vec3 shopc(float h){return h<.60?vec3(1.,.64,.32):h<.80?vec3(1.,.82,.62):h<.92?vec3(.62,.80,1.):vec3(1.,.30,.16);}
  // cheap appearance of a facade seen by a secondary ray
  vec3 shade2(vec3 p,Hit H,vec3 rd){vec3 n=H.n;vec3 irr=ambE(n,p.y);float sl=max(dot(n,SUN),0.)*smoothstep(9.,20.,p.y);if(H.st>7.5||abs(n.y)>.5)return vec3(.16,.15,.14)*(irr+vec3(1.,.42,.14)*sl*2.2);
    vec3 tx=abs(n.x)>.5?vec3(0,0,1):vec3(1,0,0);float W=2.*abs(dot(H.h,tx)),u=dot(p-H.c,tx)+W*.5;if(H.c.y-H.h.y<.1&&p.y<.54){float s=floor(u/1.05);return shopc(h21(vec2(s,H.id)))*(.25+.9*h21(vec2(s,H.id+9.)))*step(.2,p.y+.12)*.8;}
    Fc f=facade(H.st,H.id,W);vec2 q=vec2((u-f.mg)/f.cell.x,p.y/f.cell.y),ci=floor(q),fr=q-ci;vec2 in_=step(max(f.B.xy,f.A.xy),fr)*step(fr,min(f.B.zw,f.A.zw));float w=in_.x*in_.y*step(f.mg,u)*step(u,W-f.mg);
    vec4 r=room(vec2(floor(ci.x/rmN(H.id,f)),ci.y),H.id,f);vec3 rr=reflect(rd,n);vec3 e=skyc(rr)*smoothstep(-.05,.30,rr.y+p.y*.006);
    return mix(mix(f.wall,f.span,.4)*(irr+vec3(1.,.42,.14)*sl*2.2),r.rgb*r.a*.95+e*(f.refl+.06),w);}
  vec3 gnd2(vec3 p){float ax=abs(p.x);float av=smoothstep(3.2,2.6,ax);float lz=abs(fract(p.z/2.4)-.5)*2.4;lz=1.2-lz;return mix(vec3(.030,.020,.014),vec3(.17,.090,.040)*(.6+1.1*exp(-lz*lz*1.8)*exp(-pow(ax-1.72,2.)*1.4)),av)+vec3(.010,.012,.016);}
  vec3 rad(vec3 ro,vec3 rd){float tg=rd.y<-1e-4?-ro.y/rd.y:1e5;Hit H;vec3 c;float t;if(cityHit(ro,rd,min(tg,150.),H)){t=H.t;c=shade2(ro+rd*t,H,rd);}else if(tg<149.){t=tg;c=gnd2(ro+rd*t);}else return skyc(vec3(rd.x,abs(rd.y),rd.z));return mix(c,haze(rd,ro.y+rd.y*t),fogA(t,ro.y+rd.y*t));}
  float ign_(vec2 p){return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715))));}
  uniform float uSd;vec2 rnd2(){return vec2(fract(ign_(gl_FragCoord.xy)+uSd*.7548777),fract(ign_(gl_FragCoord.yx+57.3)+uSd*.5698403));}
  vec3 cosd(vec3 n,vec2 r){float a=6.2831853*r.x,z=r.y*2.-1.;return normalize(n*1.0005+vec3(sqrt(1.-z*z)*vec2(cos(a),sin(a)),z));}`;
export function layout(){const R=rng(2024),boxes=[],beacons=[],tanks=[];const box=(x,z,w,d,y0,y1,id,st,tr=1)=>boxes.push([x,(y0+y1)/2,z,w/2,(y1-y0)/2,d/2,id,st,tr]);
  const roof=(x,z,w,d,h,tall)=>{const n=2+Math.floor(R()*3);box(x+(R()-.5)*w*.2,z+(R()-.5)*d*.2,w*(.28+R()*.16),d*(.28+R()*.16),h-.1,h+.35+R()*.35,R()*999,9);for(let k=0;k<n;k++)box(x+(R()-.5)*w*.66,z+(R()-.5)*d*.66,.14+R()*.30,.14+R()*.30,h-.1,h+.06+R()*.14,R()*999,9,0);
    if(!tall&&R()<.55&&w>1.6)tanks.push([x+(R()<.5?-1:1)*w*.28,h-.1,z+(R()<.5?-1:1)*d*.28,.15+R()*.05]);};
  const tower=(x,z,w,d,h)=>{const id=R()*1000,k=R();let st;if(h<11)st=k<.52?0:k<.68?4:k<.85?3:1;else st=k<.36?1:k<.62?2:k<.76?3:k<.90?0:4;
    const trim=(ww,dd,y,o=.05,t=.10)=>box(x,z,ww+o*2,dd+o*2,y-t,y,id,8,0);
    if(st===0||(st===2&&R()<.55)){let ww=w,dd=d,y=0;const n=h<9?1:h<18?2:3+Math.floor(R()*2);const q=[...Array(n)].map((_,i)=>i===n-1?1:.42+.40*i/n+R()*.10);for(let i=0;i<n;i++){const y1=Math.round(h*q[i]/.36)*.36;box(x,z,ww,dd,Math.max(0,y-.2),y1,id,st);trim(ww,dd,y1,.045,.09);if(R()<.7)trim(ww,dd,y1-.36,.022,.05);y=y1;if(i<n-1){ww*=.78+R()*.10;dd*=.78+R()*.10;}}trim(w,d,.72,.035,.07);roof(x,z,ww,dd,y,h>16);if(h>20&&R()<.6){const a=h*(.10+R()*.12);box(x,z,.26,.26,y,y+a*.45,id,9);box(x,z,.08,.08,y+a*.45,y+a,id,9,0);beacons.push([x,y+a,z,R()*6.28]);}return;}
    if(k*7%1<.30&&h>14){const H2=Math.round(h*(.62+R()*.2)/.36)*.36;box(x-w*.20,z,w*.58,d*.94,0,h,id,st);box(x+w*.26,z+d*.04,w*.44,d*.74,0,H2,id+3,st);roof(x-w*.2,z,w*.58,d*.94,h,true);roof(x+w*.26,z+d*.04,w*.44,d*.74,H2,true);}
    else if(h>13){box(x,z,w,d,0,1.44+.36*Math.floor(R()*5),id,st===1?3:st);box(x+(R()-.5)*.25,z,w*.84,d*.84,1.2,h,id,st);roof(x,z,w*.84,d*.84,h,true);}
    else{box(x,z,w,d,0,h,id,st);if(st!==1)trim(w,d,h,.02,.06);roof(x,z,w,d,h,false);}
    if(h>17){const a=h*(.05+R()*.12);box(x-w*.1,z,.05,.05,h,h+a,id,9,0);beacons.push([x-w*.1,h+a,z,R()*6.28]);}};
  const BX=7.2,BZ=9.6;for(let i=-11;i<=11;i++)for(let j=-20;j<8;j++){if(i===0)continue;const cx=(i-Math.sign(i)*.5)*BX+Math.sign(i)*1.9,cz=j*BZ;const dc=Math.hypot(cx*.9,(cz+72)*.55),core=Math.exp(-Math.pow(dc/34,2));
    const nx=R()<.45?1:2,nz=R()<.30?1:R()<.7?2:3;const w=(BX-2.0)/nx,d=(BZ-2.1)/nz;for(let a=0;a<nx;a++)for(let b=0;b<nz;b++){let h=2.9+R()*4.6+core*(8+R()*24)+(R()<.12?R()*16*core+6:0);if(Math.abs(i)===1&&cz<-18)h=Math.max(h,6+R()*20);if(cz>-14&&Math.abs(cx)<16)h=Math.min(h,8+R()*8);h=Math.round(h/.36)*.36;
      tower(cx+(a-(nx-1)/2)*w,cz+(b-(nz-1)/2)*d,w*(nx>1?.975:.95+R()*.05),d*(nz>1?.985:.95+R()*.05),h);}}
  tower(-13.5,-96,6.2,6.2,59.76);tower(13.5,-124,6.2,6.6,72);tower(-28,-138,6.4,6,54);tower(20.7,-76,5,5.6,45);
  // block grid for the rays
  const nx=58,nz=98,cells=[...Array(nx*nz)].map(()=>[]),tb=boxes.filter(b=>b[8]);tb.forEach((b,i)=>{const x0=Math.floor((b[0]-b[3]+87)/3),x1=Math.floor((b[0]+b[3]+87)/3),z0=Math.floor((b[2]-b[5]+210)/3),z1=Math.floor((b[2]+b[5]+210)/3);for(let z=Math.max(0,z0);z<=Math.min(nz-1,z1);z++)for(let x=Math.max(0,x0);x<=Math.min(nx-1,x1);x++)cells[z*nx+x].push(i);});
  const T=(w,h)=>{const a=new Float32Array(w*h*4);const t=new THREE.DataTexture(a,w,h,THREE.RGBAFormat,THREE.FloatType);t.minFilter=t.magFilter=THREE.NearestFilter;t.needsUpdate=true;return t;};
  const tBox=T(512,Math.ceil(tb.length/256));tb.forEach((b,i)=>{const o=(Math.floor(i/256)*512+(i%256)*2)*4;tBox.image.data.set([b[0],b[1],b[2],b[6],b[3],b[4],b[5],b[7]],o);});
  const N=cells.reduce((s,c)=>s+c.length,0),tCell=T(nx,nz),tIdx=T(512,Math.ceil(N/512));let k=0;cells.forEach((c,i)=>{tCell.image.data.set([k,c.length,c.reduce((m,j)=>Math.max(m,tb[j][1]+tb[j][4]),0),0],i*4);for(const j of c)tIdx.image.data[4*k++]=j;});
  console.log('city boxes',boxes.length,'traced',tb.length,'refs',N);return{boxes,beacons,tanks,U:{tBox:{value:tBox},tCell:{value:tCell},tIdx:{value:tIdx},uSd:{value:0},uTime:{value:0}},R};}
