// VII. Civilisation at the last light: every window somebody's fire. A slow breath over the roofs, then we fall into it.
import * as THREE from 'three';
import { RayPass, bokehPoints, rng, key, sstep, smoother, lerp, clamp, fbm1, lookAt } from '../lib/util.js';
import { NOISE } from '../lib/glsl.js';
import { loft } from '../lib/geo.js';
import { CITY, layout } from '../lib/city.js';

const FACADE=/*glsl*/`varying vec3 vP,vN,vL;flat varying vec4 vI;flat varying vec3 vS;uniform float uTime;${NOISE}${CITY}
  // the room behind the glass: ceiling lights, back wall, furniture, people-sized silhouettes, blinds at whatever height somebody left them
  vec3 inside(vec2 g,vec2 ci,vec3 rd,Fc f,float id,out float blind){float n=rmN(id,f),rm=floor(ci.x/n);vec4 L=room(vec2(rm,ci.y),id,f);float h=h21(vec2(rm,ci.y)*1.9+id),h2=h21(ci*2.7+id);
    float dep=(f.resid>.5?.42:.70)+.4*h;vec3 ro=vec3((ci.x-rm*n+g.x)*f.cell.x,g.y*f.cell.y,0.),sz=vec3(n*f.cell.x,f.cell.y*.965,dep);
    vec3 iv=1./(rd+vec3(1e-6));vec3 tt=max(-ro*iv,(sz-ro)*iv);float t=min(tt.x,min(tt.y,tt.z));vec3 p=ro+rd*t;vec3 c;float y=p.y/sz.y;
    vec3 wc=mix(vec3(.62,.56,.48),h<.3?vec3(.30,.36,.40):h<.5?vec3(.55,.30,.20):vec3(.72,.70,.66),.6);
    if(f.resid>.5){vec3 lp=vec3(sz.x*(.25+.5*h2),sz.y*(.45+.42*step(.5,h)),dep*.6);vec3 dl=lp-p;float fall=.012/(dot(dl,dl)+.008);c=wc*(.16+1.25*fall);if(tt.y<=min(tt.x,tt.z))c*=rd.y>0.?1.15:.32;float lt=max(dot(lp-ro,rd),0.);c+=smoothstep(.040,.022,length(ro+rd*lt-lp))*step(lt,t)*2.8;}
    else{c=wc*(.42+.40*y);if(tt.y<=min(tt.x,tt.z)){if(rd.y>0.){vec2 q=vec2(fract(p.x/.16+.2),fract(p.z/.24+.1));c=vec3(.42)+vec3(3.6)*step(.24,q.x)*step(q.x,.76)*step(.32,q.y)*step(q.y,.68);}else c=vec3(.16,.14,.12);}c*=1.-.35*p.z/dep;}
    if(tt.z<=min(tt.x,tt.y)){vec2 a=vec2(p.x*9.+h*7.,y);float art=step(.22,fract(a.x))*step(fract(a.x),.62)*step(.45,y)*step(y,.72)*step(.6,h21(vec2(floor(a.x),ci.y+id)));c=mix(c,vec3(.25,.18,.14)*(.4+h2),art*.8);}
    {float tz=(dep*.45-ro.z)*iv.z;vec3 q=ro+rd*tz;if(tz<t&&tz>0.){float b=floor(q.x*13.);float hh=.20+.26*h21(vec2(b,ci.y+id*3.))*step(.35,h21(vec2(b*1.3,ci.y+id)));float per=smoothstep(.022,.016,length(vec2(q.x-sz.x*(.2+.6*h2),(q.y-.155)*.8)))+step(abs(q.x-sz.x*(.2+.6*h2)),.024)*step(q.y,.135)*step(.0,q.y);if(q.y/sz.y<hh||per*step(.72,h21(ci+id*9.))>.5)c*=.16;}}
    float bh=h21(ci*3.3+id*2.);blind=0.;float low=bh<.42?0.:bh>.93?1.:(bh-.42)*1.25;float yy=(g.y-f.B.y)/(f.B.w-f.B.y);vec3 o=L.rgb*L.a;if(yy>1.-low){blind=1.;float sl=.80+.20*step(.45,fract(g.y*f.cell.y*80.));c=vec3(.40,.37,.33)*sl*(.75+.5*(yy-1.+low));}
    if(f.resid>.5){float cu=min(g.x-f.B.x,f.B.z-g.x)/(f.B.z-f.B.x);if(cu<.10+.12*h){blind=1.;c=vec3(.34,.29,.24)*(.6+.5*sin(g.x*f.cell.x*420.));}}
    return c*o*1.55;}
  void main(){vec3 V=vP-cameraPosition;float dist=length(V);V/=dist;vec3 n=normalize(vN);float id=vI.x,st=floor(vI.y+.5);vec2 xi=rnd2();vec3 col,alb,Nw=n;float ao=1.,refl=0.,glass=0.,vis=1.;vec3 emi=vec3(0),tint=vec3(1);float ex=0.;
    float base=vI.w<.1?1.:0.,top=vI.z-vP.y;vec3 tx=abs(n.x)>.5?vec3(0,0,1):vec3(1,0,0);float W=abs(n.x)>.5?vS.z:vS.x;float dirt=fbm2(vec2(dot(vL,tx)*5.+id,vP.y*.55),5);
    if(abs(n.y)>.5){ // roof: parapet, membrane, ponding water
      if(n.y<0.){alb=vec3(.10,.095,.09);}
      else{vec2 e=vS.xz*.5-abs(vL.xz);float th=st>7.5?0.:.045;alb=vec3(.30,.285,.26)*(.7+.5*dirt);
        if(st<7.5&&min(e.x,e.y)>th){vec3 D=V/-V.y;vec2 q=vL.xz+D.xz*.13;vec2 b=vS.xz*.5-th;if(abs(q.x)>b.x||abs(q.y)>b.y){vec2 k=(sign(D.xz)*b-vL.xz)/(D.xz+1e-6);float s=min(k.x,k.y);Nw=k.x<k.y?vec3(-sign(D.x),0,0):vec3(0,0,-sign(D.z));alb*=.75;ao=1.-.6*s/.13;}
          else{vec2 w=q+id;float g=fbm2(w*2.2,4),pd=smoothstep(.56,.66,g);alb=mix(vec3(.105,.10,.098),vec3(.16,.155,.15),step(.5,h11(id)))*(.65+.6*fbm2(w*9.,3));alb*=1.-.35*smoothstep(.03,.0,abs(fract(w.x*1.1)-.5)*.9);ao=mix(.45,1.,smoothstep(0.,.22,min(b.x-abs(q.x),b.y-abs(q.y))));refl=pd*.10;alb*=1.-.55*pd;}}
        if(st>8.5)alb=vec3(.19,.195,.20)*(.7+.5*h11(id));}}
    else if(st>7.5){alb=st>8.5?mix(vec3(.17,.175,.18),vec3(.30,.29,.27),h11(id))*(.75+.4*dirt):vec3(.46,.42,.36)*(.7+.5*dirt);if(st>8.5&&W>.2){float lv=fract(vP.y*22.);alb*=mix(1.,.35+.65*lv,step(.3,h11(id+3.))*step(.04,W*.5-abs(dot(vL,tx))));}ao=st<8.5?.8:mix(.5,1.,smoothstep(0.,.25,vL.y+vS.y*.5));}
    else{Fc f=facade(st,id,W);bool shop=base>.5&&vP.y<.54;if(shop)f=facade(5.,id,W);float u=dot(vL,tx)+W*.5;vec2 cs=f.cell;vec3 rd=vec3(dot(V,tx),V.y,-dot(V,n));vec3 Nl=vec3(0,0,-1);alb=f.wall;
      vec2 q=vec2((u-f.mg)/cs.x,vP.y/cs.y);float nx=floor((W-2.*f.mg)/cs.x+.5);vec2 ci=floor(q),fr=q-ci;bool solid=ci.x<0.||ci.x>=nx||(!shop&&base>.5&&vP.y<.72)||(st!=1.&&top<.13);
      vec2 dq=rd.xy/(max(rd.z,1e-3)*cs);float D=0.;int m=0;
      #define IN(p,r) (p.x>r.x&&p.x<r.z&&p.y>r.y&&p.y<r.w)
      if(!solid&&IN(fr,f.A)){vec2 p=fr+dq*f.dA;vec2 lm=mix(f.A.xy,f.A.zw,step(0.,dq)),k=(lm-fr)/(dq+1e-6);float s=min(k.x,k.y);
        if(s<f.dA){Nl=k.x<k.y?vec3(-sign(dq.x),0,0):vec3(0,-sign(dq.y),0);D=s;m=1;fr+=dq*s;alb=f.wall;ao=1.-.55*s/max(f.dA,.03);}
        else{D=f.dA;vec2 c0=floor(p);if(f.A.x>-1.)c0.x=0.;if(f.A.y>-1.)c0.y=0.;ci+=c0;fr=p-c0;vec2 ed=min(fr-f.A.xy,f.A.zw-fr)*cs;float eo=smoothstep(0.,f.dA*1.3+.004,min(ed.x,ed.y));ao=mix(.42,1.,eo);
          if(IN(fr,f.B)){vec2 r=fr+dq*(f.dB-f.dA);lm=mix(f.B.xy,f.B.zw,step(0.,dq));k=(lm-fr)/(dq+1e-6);s=min(k.x,k.y);
            if(s<f.dB-f.dA){Nl=k.x<k.y?vec3(-sign(dq.x),0,0):vec3(0,-sign(dq.y),0);D+=s;m=1;fr+=dq*s;alb=st==1.?f.frame:f.wall*.8;ao*=1.-.5*s/(f.dB-f.dA);}
            else{D=f.dB;fr=r;vec2 g=(fr-f.B.xy)/(f.B.zw-f.B.xy);vec2 sz=(f.B.zw-f.B.xy)*cs;vec2 e=min(g,1.-g)*sz;vec2 mu=abs(fract(g*f.mul+.5)-.5)/f.mul*sz;if(f.mul.x<1.5)mu.x=1.;if(f.mul.y<1.5)mu.y=1.;
              if(min(min(e.x,e.y),min(mu.x,mu.y)+.0015)<.0060){m=2;alb=f.frame;ao*=.8;}else m=3;}}
          else {m=1;alb=f.span;if(st==1.){refl=f.refl*.8;}if(st==0.&&fr.y<f.B.y){alb*=1.25;Nl=normalize(vec3(0,.35,-1));}}}}
      if(st>3.5&&st<4.5&&!shop&&!solid&&m!=0){vec2 z=q-floor(q);float ry=z.y*cs.y;float kind=h11(id*8.8);if(ry<.135&&ry>.024){if(ry>.126||(kind<.5&&fract(u*62.)<.24)){m=0;D=0.;Nl=vec3(0,0,-1);alb=vec3(.06);ao=1.;glass=0.;}else if(kind>=.5)tint=vec3(.62,.72,.70);}}
      if(m==0||m==1){alb*=(.72+.50*dirt)*(1.-.28*smoothstep(.62,.30,fbm2(vec2(u*26.,vP.y*.8)+id,3)));if(st==0.&&f.wall.r>f.wall.g*1.35){vec2 b=vec2(u/.022,vP.y/.0075);b.x+=.5*mod(floor(b.y),2.);alb*=.78+.42*h21(floor(b)+id);}else if(st!=1.)alb*=.93+.12*h21(floor(vec2(u/.12+.5*mod(floor(vP.y/.06),2.),vP.y/.06))+id);}
      if(!shop&&base>.5&&vP.y<.72&&vP.y>=.54){float sx=floor(u/1.05);float sh=h21(vec2(sx,id));float g=fract(u/1.05);float s_=step(.5,h21(vec2(sx,id+4.)));float txt=step(.42,vn2(vec2(u*34.+id,1.)))*smoothstep(.585,.592,vP.y)*smoothstep(.655,.648,vP.y)*step(.24,g)*step(g,.76);emi+=shopc(sh)*txt*s_*3.2;emi+=shopc(sh)*.05*s_;}
      Nw=normalize(tx*Nl.x+vec3(0,1,0)*Nl.y-n*Nl.z);ex=D;
      // sun through the same recesses
      if(D>0.&&dot(n,SUN)>0.){vec3 sl=vec3(dot(SUN,tx),SUN.y,dot(SUN,n));vec2 s=fr+sl.xy/(sl.z*cs)*D;vis=(m==3||IN(s,f.A))?1.:0.;}
      if(m==3){glass=1.;refl=f.refl;vec2 pane=ci+floor((fr-f.B.xy)/(f.B.zw-f.B.xy)*f.mul)*.31;float amp=st==1.||st==3.?.013:.022;vec2 wb=vec2(vn2(vec2(u*7.,vP.y*7.)+id)-.5,vn2(vec2(u*7.,vP.y*7.)+id+31.)-.5);Nw=normalize(n+tx*((h21(pane+id)-.5)*amp+wb.x*amp*.8)+vec3(0,1,0)*((h21(pane*1.3+id+5.)-.5)*amp+wb.y*amp*.8));
        if(shop){float sx=floor(u/cs.x),sh=h21(vec2(sx,id)),onn=step(.16,h21(vec2(sx,id+9.)));vec3 ro=vec3(fr.x*cs.x,fr.y*cs.y,0.),sz=vec3(cs.x,.44,.9),iv=1./(rd+vec3(1e-6)),tt=max(-ro*iv,(sz-ro)*iv);float t=min(tt.x,min(tt.y,tt.z));vec3 p=ro+rd*t;float shelf=.35+.9*h21(floor(vec2(p.x*22.+p.z*16.,p.y*17.)+sx));vec3 wc=vec3(.55,.48,.40)*shelf;if(tt.y<=min(tt.x,tt.z))wc=rd.y>0.?vec3(.5)+3.5*step(.7,fract(p.x*5.))*step(.4,fract(p.z*4.)):vec3(.30,.26,.22);
          float tz=(.16-ro.z)*iv.z;vec3 q3=ro+rd*tz;float pk=floor(q3.x*7.);float px=(fract(q3.x*7.)-.5)/7.+.02*(h21(vec2(pk,sx))-.5);float man=max(step(length(vec2(px,(q3.y-.160)*.9)),.0125),step(abs(px),.021)*step(q3.y,.145));if(man*step(.70,h21(vec2(pk,sx+id)))>.5&&tz<t)wc*=.10;emi+=shopc(sh)*wc*onn*(.6+.9*h21(vec2(sx,id+3.)))*1.25;}
        else{float bl;emi+=inside(fr,ci,rd,f,id,bl)*tint;alb=vec3(.20,.18,.16)*bl;}}
      else if(st==4.&&D>.1){vec4 L=room(ci,id,f);emi+=alb*L.rgb*L.a*.30*(1.-abs(fr.x-.5));}
      float cr=step(.70,h11(id*4.4))*step(15.,vI.z);vec3 cc=mix(vec3(1.,.62,.28),vec3(.80,.90,1.),step(.62,h11(id*6.1)));emi+=cc*cr*alb*exp(-top*.55)*(glass>.5?0.:1.6);
    }
    // ---- light. one ray per sample: bounce for matter, mirror for glass
    vec3 P=vP+n*.004;float cv=max(dot(-V,Nw),0.),F=refl+(1.-refl)*pow(1.-cv,5.)*(glass>.5||refl>0.?1.:0.);
    vec3 irr=ambE(Nw,vP.y)*.0;if(F<.012||(glass<.5&&xi.x>.5&&F<.5)||glass<.5&&refl<=0.){vec3 d=cosd(Nw,vec2(fract(xi.x*2.),xi.y));if(dot(d,n)<.02){d-=2.*dot(d,n)*n;irr+=rad(P,normalize(d))*.55;}else irr+=rad(P,d);col=alb*irr*ao*(F>.012?2.:1.);if(F>=.012)col*=1.;}
    else{vec3 d=reflect(V,Nw);if(dot(d,n)<.01)d-=2.*dot(d,n)*n;d=normalize(d+(vec3(xi,fract(xi.x+xi.y))-.5)*.006);vec3 L=rad(P,d);col=L*F*(glass>.5?1.:2.)+(glass>.5?alb*ambE(n,vP.y)*1.4:vec3(0));}
    float nl=dot(Nw,SUN);if(nl>0.&&vis>.5&&glass<.5){Hit H;vec3 d=normalize(SUN+(vec3(xi,fract(xi.x*3.7+xi.y))-.5)*.030);if(!cityHit(P,d,150.,H))col+=alb*vec3(1.,.40,.125)*3.1*nl*mix(ao,1.,.5);}
    // street lamps rake the lower floors
    if(vP.y<3.&&abs(vP.x)<3.6){float lz=(fract(vP.z/2.4+.5)-.5)*2.4;vec3 l=vec3(sign(vP.x)*1.72-vP.x,.97-vP.y,-lz);float d2=dot(l,l);col+=alb*vec3(1.,.56,.25)*max(dot(Nw,l)/sqrt(d2),0.)/(d2+.15)*.85*ao;}
    col+=emi*(1.-F*.8);float a=fogA(dist,vP.y);gl_FragColor=vec4(mix(col,haze(V,vP.y),a),1.);}`;

export default async function(ctx){
  const { renderer:r, H }=ctx;const {boxes,beacons,tanks,U,R}=layout();
  const g=new THREE.InstancedBufferGeometry();const b0=new THREE.BoxGeometry(1,1,1);g.index=b0.index;g.setAttribute('position',b0.attributes.position);g.setAttribute('normal',b0.attributes.normal);
  const nB=boxes.length,A=new Float32Array(nB*4),B=new Float32Array(nB*4);const iA=new THREE.InstancedBufferAttribute(A,4),iB=new THREE.InstancedBufferAttribute(B,4);g.setAttribute('iA',iA);g.setAttribute('iB',iB);
  const VS=`attribute vec4 iA,iB;varying vec3 vP,vN,vL;flat varying vec4 vI;flat varying vec3 vS;void main(){vN=normal;vS=iB.xyz;vec3 p=position*iB.xyz;vL=p;vP=p+iA.xyz;vI=vec4(iA.w,iB.w,iA.y+iB.y*.5,iA.y-iB.y*.5);gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.);}`;
  const pre=new THREE.ShaderMaterial({vertexShader:VS,fragmentShader:'varying vec3 vP,vN,vL;flat varying vec4 vI;flat varying vec3 vS;void main(){gl_FragColor=vec4(0);}',colorWrite:false}),mat=new THREE.ShaderMaterial({uniforms:U,vertexShader:VS,fragmentShader:FACADE,depthFunc:THREE.LessEqualDepth,depthWrite:false});
  const bs=new THREE.Scene(),bm=new THREE.Mesh(g,mat);bm.frustumCulled=false;bs.add(bm);const order=boxes.map((b,i)=>[0,i]);
  // ---- things standing around: water tanks, cars, trees
  const LIT=(pre,surf)=>`varying vec3 vP,vN,vO;varying vec3 vC;uniform float uTime;${NOISE}${CITY}${pre}void main(){vec3 V=vP-cameraPosition;float dist=length(V);V/=dist;vec3 n=normalize(vN);if(dot(n,V)>0.)n=-n;vec2 xi=rnd2();vec3 alb=vC,emi=vec3(0);float F=0.;${surf}vec3 P=vP+n*.01,col;
    if(F>0.&&xi.x<.5){float f=F+(1.-F)*pow(1.-max(dot(-V,n),0.),5.);vec3 d=reflect(V,n);d.y=abs(d.y)+.01;col=2.*f*rad(P,normalize(d));}else col=alb*rad(P,cosd(n,vec2(fract(xi.x*2.),xi.y)))*(F>0.?2.:1.);
    if(vP.y<3.&&abs(vP.x)<3.6){for(int s=-1;s<2;s+=2){float lz=(fract(vP.z/2.4+.5)-.5)*2.4;vec3 l=vec3(float(s)*1.60-vP.x,.96-vP.y,-lz);float d2=dot(l,l);col+=alb*vec3(1.,.56,.25)*max(dot(n,l)/sqrt(d2),0.)/(d2+.10)*.9;if(F>0.)col+=vec3(1.,.56,.25)*pow(max(dot(reflect(V,n),l)/sqrt(d2),0.),60.)*1.2/(d2+.2);}}
    col+=emi;gl_FragColor=vec4(mix(col,haze(V,vP.y),fogA(dist,vP.y)),1.);}`;
  const IV=`varying vec3 vP,vN,vO,vC;void main(){vO=position;vec4 w=instanceMatrix*vec4(position,1.);vP=w.xyz;vN=mat3(instanceMatrix)*normal;vC=instanceColor;gl_Position=projectionMatrix*viewMatrix*w;}`;
  const im=(geo,n,surf,pre='')=>{const m=new THREE.InstancedMesh(geo,new THREE.ShaderMaterial({uniforms:U,vertexShader:'#ifndef USE_INSTANCING_COLOR\nattribute vec3 instanceColor;\n#endif\n'+IV,fragmentShader:LIT(pre,surf),side:THREE.DoubleSide}),n);m.frustumCulled=false;m.setColorAt(0,new THREE.Color(1,1,1));return m;};
  const os=new THREE.Scene(),M=new THREE.Matrix4(),Q=new THREE.Quaternion(),e=new THREE.Euler(),v=new THREE.Vector3(),w3=new THREE.Vector3(),cc=new THREE.Color();
  const rev=new THREE.LatheGeometry([[0,.30],[.55,.42],[.62,.42],[.62,.98],[.98,1.0],[1.0,1.03],[1.0,2.45],[1.10,2.46],[.02,3.25],[0,3.25]].map(p=>new THREE.Vector2(p[0],p[1])),28);
  const tk=im(rev,tanks.length,'float a=atan(vO.x,vO.z);alb*=.7+.45*h11(floor(a*9.)+floor(vP.x*3.)*7.);if(vO.y<.95&&vO.y>.4)alb*=.25;alb*=1.-.6*smoothstep(.05,.02,abs(fract(vO.y*2.4)-.5));');tanks.forEach((t,i)=>{tk.setMatrixAt(i,M.compose(v.set(t[0],t[1],t[2]),Q.identity(),w3.set(t[3],t[3],t[3])));tk.setColorAt(i,cc.setRGB(.20,.135,.090));});os.add(tk);
  const prof=[[-.245,.050,.076,.060],[-.238,.085,.082,.040],[-.215,.094,.092,.032],[-.15,.098,.098,.030],[-.115,.098,.104,.030],[-.055,.098,.150,.030],[.0,.098,.158,.030],[.06,.098,.156,.030],[.13,.098,.124,.030],[.165,.097,.108,.030],[.215,.092,.104,.034],[.238,.082,.094,.044],[.245,.050,.080,.060]];
  const cg=loft(prof.map(([z,w,t,b])=>[...Array(20)].map((_,k)=>{const a=k/20*6.2832,c=Math.cos(a),s=Math.sin(a);let y=(t+b)/2+Math.sign(s)*Math.pow(Math.abs(s),.55)*(t-b)/2,x=Math.sign(c)*Math.pow(Math.abs(c),.45)*w;if(y>.098)x*=1-(y-.098)*4.6;return[x,y,z];})),true,true,true);
  const cars=[];for(let k=0;k<330;k++){const dir=R()<.5?1:-1;cars.push({x:dir*(.30+Math.floor(R()*3)*.42),z:-R()*170+14,v:-dir*(1.6+R()*1.6),d:dir,ax:0,p:0});}for(let z=8;z>-160;z-=.62)for(const s of[-1,1])if(R()<.72&&Math.abs(((z/9.6+.5)%1+1)%1-.5)<.40)cars.push({x:s*1.52,z,v:0,d:s,ax:0,p:1});
  for(let i=-7;i<=7;i++){if(i===0)continue;const x0=i*7.2+Math.sign(i)*1.9;for(let k=0;k<26;k++){const dir=R()<.5?1:-1;cars.push({x:x0+dir*.34,z:-R()*170+10,v:-dir*(1.4+R()*1.6),d:dir,ax:0,p:0});}}
  for(let j=-17;j<3;j++)for(let k=0;k<20;k++){const dir=R()<.5?1:-1;cars.push({x:(R()-.5)*110,z:j*9.6+4.8+dir*.32,v:dir*(1.4+R()*1.6),d:dir,ax:1,p:0});}
  const cm=im(cg,cars.length,'F=.05;float gl=step(.103,vO.y)*step(vO.y,.150)*step(abs(vO.z+.0),.135);alb=mix(alb,vec3(.012),gl);if(vO.y<.045)alb=vec3(.01);if(vO.y<.062&&abs(abs(vO.z)-.15)<.034&&abs(vO.x)>.08){alb=vec3(.008);F=0.;}');os.add(cm);
  const CP=[[.02,.02,.022],[.30,.30,.31],[.55,.55,.54],[.08,.085,.10],[.55,.33,.03],[.22,.02,.02],[.03,.05,.11],[.12,.12,.12]];cars.forEach((c,i)=>{const q=CP[Math.floor(Math.pow(R(),1.1)*CP.length)];c.van=R()<.12;cm.setColorAt(i,cc.setRGB(...(c.van?[.45,.45,.44]:q)));});
  // tree: trunk, limbs, a few hundred leaves
  const tp=[],ti=[];{const T=rng(8);const leaf=(p,s)=>{const o=tp.length/3,a=new THREE.Vector3(T()-.5,T()-.5,T()-.5).normalize(),b=new THREE.Vector3(T()-.5,T()-.5,T()-.5).cross(a).normalize();for(const[i,j]of[[-1,0],[0,-.55],[1,0],[0,.55]])tp.push(p.x+(a.x*i+b.x*j)*s,p.y+(a.y*i+b.y*j)*s,p.z+(a.z*i+b.z*j)*s);ti.push(o,o+1,o+2,o,o+2,o+3);};
    const stick=(a,b,r)=>{const g=new THREE.CylinderGeometry(r*.6,r,a.distanceTo(b),5,1);g.applyMatrix4(new THREE.Matrix4().compose(a.clone().lerp(b,.5),new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0,1,0),b.clone().sub(a).normalize()),new THREE.Vector3(1,1,1)));const o=tp.length/3;tp.push(...g.attributes.position.array);ti.push(...[...g.index.array].map(x=>x+o));};
    const c0=new THREE.Vector3(0,.30,0);stick(new THREE.Vector3(0,0,0),c0,.016);const cl=[...Array(9)].map(()=>new THREE.Vector3((T()-.5)*.44,.46+T()*.34,(T()-.5)*.44));for(const c of cl){stick(c0,c,.008);for(let k=0;k<70;k++){const d=new THREE.Vector3(T()-.5,(T()-.5)*.8,T()-.5).normalize().multiplyScalar(.15*Math.pow(T(),.4));leaf(c.clone().add(d),.014+T()*.010);}}}
  const tg=new THREE.BufferGeometry();tg.setAttribute('position',new THREE.BufferAttribute(new Float32Array(tp),3));tg.setIndex(ti);tg.computeVertexNormals();const TR=[];for(let z=9;z>-165;z-=1.2)for(const s of[-1,1])if(R()<.62&&Math.abs(((z/9.6+.5)%1+1)%1-.5)<.38)TR.push([s*2.14,z]);
  const tm=im(tg,TR.length,'if(vO.y<.32)alb=vec3(.05,.04,.03);else alb*=.6+.8*h11(floor(vO.x*60.)+floor(vO.z*60.)*7.);');TR.forEach((t,i)=>{const s=.9+R()*.5;tm.setMatrixAt(i,M.compose(v.set(t[0],0,t[1]),Q.setFromEuler(e.set(0,R()*6.28,0)),w3.set(s,s,s)));tm.setColorAt(i,cc.setRGB(.10+.05*R(),.105,.035));});os.add(tm);
  // ---- sky and street
  const gnd=new RayPass(CITY+/*glsl*/`
    void main(){vec3 ro,rd;camRay(gl_FragCoord.xy,ro,rd);vec3 c;gl_FragDepth=1.;
      if(rd.y<-1e-4){float t=-ro.y/rd.y;vec3 p=ro+rd*t;vec2 q=p.xz;vec2 xi=rnd2();float ax=abs(q.x);
        float fx=abs(fract((ax-1.9)/7.2+.5)-.5)*7.2;float av=step(ax,1.9),sx=step(fx,.92)*step(1.9,ax);float zc=4.8-abs(fract(q.y/9.6)-.5)*9.6;float sz=step(zc,.96),rdm=max(av,max(sx,sz));
        float g=fbm2(q*.55+3.,5),wet=mix(.35,1.,smoothstep(.36,.60,g));vec3 as=vec3(.036,.036,.038)*(.65+.55*fbm2(q*11.,4)+.25*vn2(q*160.));as*=1.-.35*smoothstep(.55,.62,fbm2(q*vec2(1.6,.35)+9.,3));
        vec2 sl=fract(q*vec2(1.7,1.7));vec3 side=vec3(.17,.16,.148)*(.72+.35*h21(floor(q*1.7)))*(.75+.4*fbm2(q*6.,3));side*=1.-.45*(1.-smoothstep(.0,.025,min(min(sl.x,1.-sl.x),min(sl.y,1.-sl.y))));float cb=1.-smoothstep(.0,.03,abs(ax-1.9));side=mix(side,vec3(.26,.25,.24),cb*(1.-sz));vec3 al=mix(side,as,rdm);
        float wear=.45+.55*smoothstep(.30,.55,fbm2(q*7.,4));float ns=1.-step(zc,1.10);float ln=av*ns*(step(abs(ax-.045),.012)+step(abs(abs(ax-.72)),.010)*step(.45,fract(q.y*.9))+step(abs(ax-1.14),.010)*step(.45,fract(q.y*.9)));vec3 lc=mix(vec3(.62,.60,.56),vec3(.60,.38,.05),step(ax,.09));
        float cw=av*step(abs(zc-1.24),.15)*step(.45,fract(q.x*4.6)),sb=av*step(abs(zc-1.50),.025);al=mix(al,lc,clamp(ln+cw+sb,0.,1.)*.80*wear);
        // direct: lamps, headlamps; bounce and mirror by ray
        vec3 E=vec3(0);for(int s=-1;s<2;s+=2){for(int k=-1;k<2;k++){float zz=(floor(q.y/2.4+.5)+float(k))*2.4;vec3 l=vec3(float(s)*1.60-q.x,.96,zz-q.y);float d2=dot(l,l);E+=vec3(1.,.56,.25)*.96/pow(d2,1.5)*.62*step(ax,4.);}}if(ax>3.)E+=vec3(1.,.56,.25)*.16*exp(-fx*.8);
        vec3 nn=normalize(vec3((vn2(q*30.)-.5)*.035+(vn2(q*7.)-.5)*.012,1.,(vn2(q*30.+7.)-.5)*.035+(vn2(q*7.+4.)-.5)*.012));vec3 v=reflect(rd,nn);v=normalize(v+(vec3(xi.x,xi.y*.6+.2,fract(xi.x*7.+xi.y))-.5)*mix(.16,.022,wet));v.y=abs(v.y)+.002;float fr=.022+.978*pow(1.-max(v.y,0.),5.);
        vec3 P=p+vec3(0,.004,0);if(xi.x<.36){c=al*rad(P,cosd(vec3(0,1,0),vec2(xi.x/.36,xi.y)))/.36;}else c=rad(P,v)*fr*mix(.55,1.35,wet)/.64;c+=al*mix(1.,.62,wet)*E;
        c=mix(c,haze(rd,0.),fogA(t,0.));
      } else {c=skyc(rd);vec2 q=rd.xz/(rd.y+.10);vec2 w=vec2(fbm2(q*.7+uTime*.02,4),fbm2(q*.7+9.,4));float f=fbm2(q*vec2(.85,1.5)+w*1.7+vec2(3.,uTime*.03),7),d=smoothstep(.44,.74,f)*smoothstep(.0,.05,rd.y+.02);float s=max(dot(normalize(rd.xz),normalize(SUN.xz)),0.);float th=smoothstep(.55,.85,f);
        vec3 cl=mix(vec3(1.,.42,.17)*(.10+1.15*pow(s,4.))*exp(-rd.y*3.2)+vec3(.62,.24,.17)*.40*pow(s,1.5)*exp(-rd.y*1.7),vec3(.075,.095,.145),th*.75);c=mix(c,cl+vec3(.030,.036,.055),d*.85);c=mix(haze(rd,40.*rd.y),c,smoothstep(-.02,.10,rd.y));}
      O=vec4(c,1);}`,{tBox:U.tBox,tCell:U.tCell,tIdx:U.tIdx,uSd:U.uSd});
  const lamps=[];for(let z=9.6;z>-170;z-=2.4)for(const s of[-1,1])lamps.push([s*1.60,.95,z,1]);for(let i=-7;i<=7;i++){if(!i)continue;for(let z=8;z>-170;z-=4.8)lamps.push([i*7.2+Math.sign(i)*1.9+.75,.85,z,.6]);}
  const post=new THREE.InstancedMesh(new THREE.CylinderGeometry(.010,.016,.96,6).translate(0,.48,0),cm.material.clone(),lamps.length);post.material.uniforms=U;post.frustumCulled=false;lamps.forEach((l,i)=>{post.setMatrixAt(i,M.makeTranslation(l[0]+Math.sign(l[0])*.18*(l[3]>.9?1:0),0,l[2]));post.setColorAt(i,cc.setRGB(.05,.05,.05));});os.add(post);
  const pt=bokehPoints(cars.length*3+lamps.length*2+beacons.length+200),ps=new THREE.Scene();ps.add(pt);
  const cam=new THREE.PerspectiveCamera(50,ctx.asp,.05,400);const HP=Math.PI/2;
  return {spp:44,shutter:.32,denoise:.35,
    look:t=>({exposure:1.12,bloom:.26,halation:.07,streak:.12,streakC:[.95,.72,.5],grain:.030,vig:.42,contrast:1.25,sat:1.12,bloomThr:.85,streakThr:3}),
    draw(t,target,c){
      // a held breath over the roofs, the tip, the fall, the avenue
      const z=key([[-.35,17],[.0,14.6],[.6,10.2],[1.0,5.0],[1.35,-4.5],[1.7,-18],[2.0,-33],[2.35,-52]],t),y=key([[-.35,21.6],[0,20.6],[.6,18.2],[1.0,14.0],[1.35,7.6],[1.7,2.35],[2.0,.86],[2.35,.55]],t),x=key([[-.35,-5.4],[0,-4.6],[.6,-2.6],[1.0,-.9],[1.4,.15],[2.0,.05],[2.35,0]],t);
      const la=key([[-.35,60],[0,58],[.7,46],[1.15,27],[1.6,22],[2.3,20]],t),ly=key([[-.35,17.2],[0,15.8],[.6,11.0],[1.0,5.2],[1.35,2.1],[1.7,1.5],[2.3,.95]],t);
      lookAt(cam,[x+.012*fbm1(t*4,1),y+.012*fbm1(t*4,2),z],[lerp(x*.35+.4,0,sstep(.4,1.2,t)),ly,z-la],key([[-.35,-.06],[.5,-.035],[1.05,.13],[1.55,.05],[2.0,-.03],[2.35,0]],t)+.003*fbm1(t*4,3));cam.fov=key([[-.35,37],[.7,41],[1.4,54],[2.2,70]],t);
      c.lens(cam,30,0);U.uTime.value=t;U.uSd.value=c.seed;gnd.u.uTime.value=t;r.autoClear=false;r.setRenderTarget(target);
      // front-to-back order, depth first, so each pixel is shaded once
      if(c.i===0){const p=cam.position;order.forEach(o=>{const b=boxes[o[1]];o[0]=Math.hypot(Math.max(0,Math.abs(b[0]-p.x)-b[3]),Math.max(0,Math.abs(b[1]-p.y)-b[4]),Math.max(0,Math.abs(b[2]-p.z)-b[5]));});order.sort((a,b)=>a[0]-b[0]);let k=0;for(const[,i]of order){const b=boxes[i];if(b[2]-b[5]>p.z+3)continue;A.set([b[0],b[1],b[2],b[6]],k*4);B.set([b[3]*2,b[4]*2,b[5]*2,b[7]],k*4);k++;}iA.needsUpdate=iB.needsUpdate=true;g.instanceCount=k;}
      cars.forEach((k,i)=>{const p=(k.ax?k.x:k.z)+k.v*t,s=k.van?1.25:1;M.compose(v.set(k.ax?p:k.x,0,k.ax?k.z:p),Q.setFromEuler(e.set(0,k.ax?(k.v>0?-HP:HP):(k.d>0?0:Math.PI),0)),w3.set(s,k.van?1.5:1,s));cm.setMatrixAt(i,M);});cm.instanceMatrix.needsUpdate=true;
      gnd.cam(cam,target,c).render(r,target);r.clearDepth();bm.material=pre;r.render(bs,cam);r.render(os,cam);bm.material=mat;r.render(bs,cam);
      let n=0;const f=(px,py,pz,rr,a,b,q,vx=0,vy=0,vz=0)=>{const d=Math.hypot(px-cam.position.x,py-cam.position.y,pz-cam.position.z);const k=Math.exp(-Math.pow(d*.0068,1.3));pt.setP(n++,px,py,pz,rr,a*k,b*k,q*k,1,vx,vy,vz);};
      for(const k of cars){if(k.p)continue;const p=((k.ax?k.x:k.z)+k.v*t);const px=k.ax?p:k.x,pz=k.ax?k.z:p;const dir=Math.sign(k.v),tow=k.ax?(cam.position.x-px)*dir>0:(cam.position.z-pz)*dir>0;const o=.07,q=.25*(tow?dir:-dir);
        for(const s of[-1,1]){const xx=k.ax?px+q:px+s*o,zz=k.ax?pz+s*o:pz+q;if(tow)f(xx,.066,zz,.013,20,17.5,13);else f(xx,.080,zz,.012,9,.55,.12);}
        const y0=-.02;if(tow)f(px,y0,pz+(k.ax?0:q),.055,1.1,.92,.65,0,-.22,0);else f(px,y0,pz+(k.ax?0:q),.055,.55,.035,.01,0,-.22,0);}
      for(const l of lamps)f(l[0],l[1],l[2],.022,20*l[3],11.2*l[3],5.0*l[3]);
      for(const b of beacons)f(b[0],b[1]+.03,b[2],.05,5*(Math.sin(t*4+b[3])>.2?1:.10),.30,.12);
      pt.material.uniforms.uPx.value=1/H;pt.commit(n);r.render(ps,cam);r.autoClear=true;
    }};
}
