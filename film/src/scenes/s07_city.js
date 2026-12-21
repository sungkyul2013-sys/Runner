// VII. Civilisation, seen from above: every window somebody's fire. Then we fall into it.
import * as THREE from 'three';
import { RayPass, bokehPoints, rng, key, sstep, smoother, lerp, clamp, fbm1, lookAt } from '../lib/util.js';
import { NOISE } from '../lib/glsl.js';

const SKY=/*glsl*/`
  const vec3 SUN=normalize(vec3(-.62,-.03,-1.));
  vec3 skyc(vec3 d){float y=max(d.y,0.);vec3 c=mix(vec3(.050,.095,.185),vec3(.008,.020,.058),smoothstep(0.,.55,y));float s=max(dot(normalize(vec3(d.x,0.,d.z)),normalize(vec3(SUN.x,0,SUN.z))),0.);
    c+=vec3(1.,.36,.09)*exp(-y*8.5)*(.03+.95*pow(s,5.));c+=vec3(.42,.16,.13)*exp(-y*3.6)*.30*pow(s,2.);return c;}
  vec3 haze(vec3 d,float y){vec3 h=normalize(vec3(d.x,max(d.y,0.)*.5+.03,d.z));return skyc(h)*vec3(.50,.58,.74)+vec3(.17,.072,.024)*exp(-max(y,0.)*.16)*.8;}`;
export default async function(ctx){
  const { renderer:r, H }=ctx;const R=rng(2024);
  const boxes=[];const beacons=[],lamps=[];
  const box=(x,z,w,d,y0,y1,id,st)=>boxes.push([x,(y0+y1)/2,z,w,y1-y0,d,id,st]);
  const tower=(x,z,w,d,h)=>{const id=R()*1000,st=Math.floor(R()*4);let y=0;const kind=R();
    if(h<9){box(x,z,w,d,0,h,id,st);}
    else if(kind<.45){const n=2+Math.floor(R()*3);let ww=w,dd=d;box(x,z,w,d,0,1.6,id,3);y=1.6;for(let i=0;i<n;i++){const hh=(h-1.6)*(i===n-1?1:.45+R()*.2)*(i===n-1?1-(y-1.6)/(h-1.6):1/n*1.4);const y1=i===n-1?h:Math.min(h,y+hh);box(x,z,ww,dd,y,y1,id,st);y=y1;ww*=.80+R()*.1;dd*=.80+R()*.1;}}
    else if(kind<.75){box(x,z,w,d,0,2.2,id,3);box(x+(R()-.5)*.3,z,w*.82,d*.82,2.2,h,id,st);}
    else {box(x-w*.2,z,w*.55,d*.9,0,h,id,st);box(x+w*.28,z+d*.05,w*.40,d*.7,0,h*(.72+R()*.15),id+3,st);}
    for(let k=0;k<3;k++)box(x+(R()-.5)*w*.5,z+(R()-.5)*d*.5,w*.12+R()*w*.16,d*.12+R()*d*.16,h,h+.25+R()*.55,id,9);
    if(h>16){const a=h*(.08+R()*.12);box(x,z,.10,.10,h,h+a,id,9);beacons.push([x,h+a,z,R()*6.28]);}else if(R()<.25)beacons.push([x+w*.4,h+.1,z+d*.4,R()*6.28]);};
  const BX=7.2,BZ=9.6;
  for(let i=-11;i<=11;i++)for(let j=-20;j<8;j++){if(i===0)continue;const cx=(i-Math.sign(i)*.5)*BX+Math.sign(i)*1.9,cz=j*BZ;const dc=Math.hypot(cx*.9,(cz+85)*.55);const core=Math.exp(-Math.pow(dc/34,2));
    const nx=R()<.5?1:2,nz=R()<.35?1:2;const w=(BX-2.0)/nx,d=(BZ-2.1)/nz;for(let a=0;a<nx;a++)for(let b=0;b<nz;b++){let h=3.2+R()*5+core*(10+R()*26)+(R()<.10?R()*16*core+6:0);if(Math.abs(i)===1)h=Math.max(h,9+R()*22);
      tower(cx+(a-(nx-1)/2)*w,cz+(b-(nz-1)/2)*d,w*(.86+R()*.1),d*(.86+R()*.1),h);}}
  tower(-11.5,-118,6.5,6.5,64);tower(13.5,-150,7,7,78);tower(-24,-160,8,6,58);
  const g=new THREE.InstancedBufferGeometry();const bg0=new THREE.BoxGeometry(1,1,1);g.index=bg0.index;g.setAttribute('position',bg0.attributes.position);g.setAttribute('normal',bg0.attributes.normal);
  const A=new Float32Array(boxes.length*4),B=new Float32Array(boxes.length*4);boxes.forEach((b,i)=>{A.set([b[0],b[1],b[2],b[6]],i*4);B.set([b[3],b[4],b[5],b[7]],i*4);});g.setAttribute('iA',new THREE.InstancedBufferAttribute(A,4));g.setAttribute('iB',new THREE.InstancedBufferAttribute(B,4));g.instanceCount=boxes.length;
  const U={uTime:{value:0}};
  const mat=new THREE.ShaderMaterial({uniforms:U,vertexShader:`attribute vec4 iA,iB;varying vec3 vP,vN,vL;flat varying vec4 vI;flat varying vec3 vS;void main(){vN=normal;vS=iB.xyz;vec3 p=position*iB.xyz;vL=p;vP=p+iA.xyz;vI=vec4(iA.w,iB.w,iA.y+iB.y*.5,iA.y-iB.y*.5);gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.);}`,
    fragmentShader:`varying vec3 vP,vN,vL;flat varying vec4 vI;flat varying vec3 vS;uniform float uTime;${NOISE}${SKY}
    vec3 lampc(float h){return h<.55?vec3(1.,.60,.28):h<.82?vec3(1.,.78,.52):h<.95?vec3(.72,.86,1.):vec3(1.,.38,.16);}
    void main(){vec3 V=vP-cameraPosition;float dist=length(V);V/=dist;vec3 n=normalize(vN);float id=vI.x,st=floor(vI.y+.5);vec3 col;
      float street=exp(-vP.y*.55);vec3 stl=vec3(1.,.55,.24);
      if(abs(n.y)>.5||st>8.5){float g=fbm2(vP.xz*3.,3);vec3 a=vec3(.030,.030,.034)*(.6+g);col=a*(skyc(vec3(0,1,0))*2.5+skyc(normalize(vec3(-.6,.12,-1)))*max(dot(n,vec3(-.5,.3,-.8)),0.)*2.);
        float e=min(vS.x*.5-abs(vL.x),vS.z*.5-abs(vL.z));if(n.y>.5&&st<8.5)col+=smoothstep(.05,.02,e)*a*.6;}
      else{
        vec3 tx=abs(n.x)>.5?vec3(0,0,1):vec3(1,0,0);float u=dot(vL,tx),W=abs(n.x)>.5?vS.z:vS.x;float fw=mix(.26,.42,h11(id+.3)),fh=.36;if(st==1.){fw=.62;fh=.36;}if(st==2.){fw=.21;}
        float nx=max(1.,floor(W/fw+.5));fw=W/nx;vec2 q=vec2((u+W*.5)/fw,(vP.y)/fh);vec2 ci=floor(q),f=fract(q);
        vec2 aa=vec2(fwidth(q.x),fwidth(q.y));vec2 lo=st==1.?vec2(.05,.16):st==2.?vec2(.24,.14):vec2(.14,.22);vec2 hi=st==1.?vec2(.95,.93):st==2.?vec2(.78,.86):vec2(.86,.86);
        vec2 w2=smoothstep(lo-aa,lo+aa,f)*(1.-smoothstep(hi-aa,hi+aa,f));float win=w2.x*w2.y;float far=clamp(max(aa.x,aa.y)*2.2-.25,0.,1.);win=mix(win,(hi.x-lo.x)*(hi.y-lo.y),far);
        float fseed=h21(vec2(ci.y,id));float occ=mix(.05,.42,pow(h11(id*1.7),1.5));float zone=vn2(vec2(ci.x*.16,ci.y*.28)+id);float h=h21(ci+id*13.7);float pz=clamp(occ*smoothstep(.30,.75,zone)*1.5+step(.93,fseed)*.75,0.,1.);float on=mix(step(h,pz),pz*.8,far);
        float hc=h21(ci*1.7+id*3.1);vec3 lc=mix(lampc(h21(vec2(floor(ci.y/3.),id*5.))),lampc(hc),.45);
        // interior mapping: a lit ceiling, back wall and a few silhouettes behind the glass
        vec3 rd=vec3(dot(V,tx),V.y,-dot(V,n));vec3 ro=vec3(f.x*fw,f.y*fh,0.);float dep=.55+.5*hc;vec3 inv=1./(rd+1e-5);vec3 tt=max((vec3(0,0,-1)-ro)*inv,(vec3(fw,fh,dep)-ro)*inv);float tm=min(tt.x,min(tt.y,tt.z));vec3 ip=ro+rd*tm;
        float ceilL=step(tt.y,tt.x)*step(tt.y,tt.z)*step(0.,rd.y);float li=ceilL>.5?1.6+3.0*smoothstep(.10,.03,abs(fract(ip.z*4.)-.5)*.25):mix(.95,.35,ip.z/dep)*(.55+.45*ip.y/fh);
        float furn=step(ip.y,fh*(.25+.35*h21(floor(vec2(ip.x*14.,id)))))*.75;li*=1.-furn;li*=.5+hc;float curtain=step(.75,h21(ci+7.7))*step(f.x,.3+.4*hc);li=mix(li,.45,curtain);li=mix(li,.95,far);
        vec3 room=lc*li*on*1.35+lc*.003;
        vec3 rfl=reflect(V,n);float fr=.05+.95*pow(1.-max(dot(-V,n),0.),5.);vec3 env=skyc(rfl)*(rfl.y>0.?1.:.25);{float g=vn2(vec2(dot(rfl,tx)*9.+id,rfl.y*16.));env=mix(env,vec3(.018,.018,.024)+vec3(1.,.6,.3)*pow(g,6.)*.35,smoothstep(.35,.0,rfl.y)*.7);}
        vec3 fac=mix(vec3(.060,.056,.054),vec3(.022,.026,.036),h11(id*2.3))*(.75+.5*fbm2(vec2(u*2.,vP.y*1.2)+id,4));if(st==1.)fac*=.45;
        vec3 irr=skyc(normalize(n+vec3(0,.5,0)))*1.4+skyc(SUN)*max(dot(n,normalize(vec3(SUN.x,.05,SUN.z))),0.)*.7+stl*street*1.5+vec3(.05,.03,.02);
        col=fac*irr;col=mix(col,room+env*(fr*1.7+.10)+vec3(.002,.003,.006),win);
        if(st==2.){float fin=smoothstep(.10,.02,abs(f.x-.02));col+=fin*vec3(1.,.72,.42)*.10*h11(id*9.);}
        // storefronts
        if(vP.y<1.0&&vI.w<.1){float sx=floor(u/.9),sh=h21(vec2(sx,id));vec3 sc=sh<.55?vec3(1.,.70,.40):sh<.75?vec3(.35,.75,1.):sh<.9?vec3(1.,.25,.22):vec3(.95,.95,.9);float fx=fract(u/.9);col=mix(col,sc*(.35+.75*sh)*step(.22,h21(vec2(sx,id+9.)))*(.4+.8*vn2(vec2(u*14.,vP.y*9.))),smoothstep(.06,.10,fx)*smoothstep(.96,.92,fx)*smoothstep(.06,.12,vP.y)*smoothstep(.62,.56,vP.y));
          col+=sc*1.9*smoothstep(.70,.72,vP.y)*smoothstep(.86,.84,vP.y)*step(.68,h21(vec2(sx,id+4.)))*step(.35,vn2(vec2(u*22.,2.)));}
        // crown lighting on the tall ones
        float top=vI.z-vP.y;float cr=step(.62,h11(id*4.4))*step(14.,vI.z);vec3 cc=mix(vec3(1.,.62,.28),vec3(.42,.70,1.),step(.7,h11(id*6.1)));col+=cc*cr*(exp(-top*.9)*.16*(1.-win*.6)+smoothstep(.07,.03,abs(top-.10))*1.5);
      }
      float fog=1.-exp(-pow(dist*.0054,1.35)*mix(1.35,.75,smoothstep(0.,40.,vP.y)));col=mix(col,haze(V,vP.y),fog);gl_FragColor=vec4(col,1.);}`});
  const sc=new THREE.Scene();const bm=new THREE.Mesh(g,mat);bm.frustumCulled=false;sc.add(bm);
  const sky=new RayPass(SKY+/*glsl*/`
    float road(float x,float per,float off,out float lx){float a=abs(x);lx=a;return 0.;}
    void main(){vec3 ro,rd;camRay(gl_FragCoord.xy,ro,rd);vec3 c;
      if(rd.y<0.){float t=-ro.y/rd.y;vec3 p=ro+rd*t;vec2 q=p.xz;
        float ax=abs(q.x);float cell=(ax-1.9)/7.2;float fx=abs(fract(cell+.5)-.5)*7.2; // distance to street centre lines
        float av=smoothstep(1.95,1.85,ax);float sx=smoothstep(.95,.88,fx)*step(1.9,ax);float zc=abs(fract(q.y/9.6)-.5)*9.6;zc=4.8-zc;float sz=smoothstep(1.0,.93,zc);float rdm=max(av,max(sx,sz));
        float wet=smoothstep(.42,.62,fbm2(q*.9,5));vec3 as=vec3(.020,.020,.022)*(.7+.6*fbm2(q*14.,3));vec3 side=vec3(.050,.046,.042)*(.8+.4*step(.5,fract(q.x*3.))*step(.5,fract(q.y*3.)));vec3 al=mix(side,as,rdm);
        float ln=av*(smoothstep(.025,.012,abs(ax-.04))+smoothstep(.02,.01,abs(abs(ax-.95)-.0))*step(.5,fract(q.y*1.1))+smoothstep(.02,.01,abs(ax-1.75)))*(1.-sz);float cw=av*smoothstep(.02,.0,abs(zc-1.25)-.18)*step(.5,fract(q.x*3.2));al=mix(al,vec3(.42,.38,.30),clamp(ln+cw,0.,1.)*.75);
        // pools of light under the lamps, reflections of the lit canyon in the wet
        float lz=fract(q.y/2.4+.5)*2.4-1.2;float d1=length(vec2(ax-1.75,lz));vec3 il=vec3(1.,.55,.24)*(1.5/(1.+d1*d1*2.2)*step(ax,3.2)+.16);
        c=al*(il*1.7+skyc(vec3(0,1,0))*2.);vec3 v=reflect(rd,normalize(vec3((vn2(q*22.)-.5)*.05,1.,(vn2(q*22.+7.)-.5)*.05)));float fr=.03+.97*pow(1.-max(v.y,0.),5.);
        float bh=smoothstep(.95,.2,v.y);vec3 en=mix(skyc(v),vec3(1.,.62,.32)*pow(vn2(vec2(q.x*.7+v.x*22.,v.y*18.+q.y*.05)),3.)*.9+vec3(.03,.025,.03),bh);c+=en*fr*mix(.25,1.6,wet)*rdm;
        c+=vec3(1.,.5,.2)*exp(-abs(ax-1.75)*5.)*.03*rdm;
        float fog=1.-exp(-pow(t*.0054,1.35)*1.35);c=mix(c,haze(rd,0.),fog);gl_FragDepth=1.;
      } else {c=skyc(rd);float f=fbm2(rd.xz/(rd.y+.16)*1.3+vec2(3.,uTime*.02),6);c=mix(c,c*.45+vec3(.75,.27,.10)*exp(-rd.y*5.)*.42*pow(max(dot(rd,SUN),0.),1.5),smoothstep(.45,.75,f)*.8);c+=vec3(.8,.9,1.)*step(.9985,h21(floor(rd.xz/(rd.y+.2)*260.)))*.25*smoothstep(.15,.5,rd.y);gl_FragDepth=1.;}
      O=vec4(c,1);}`);
  // traffic and street lamps
  const cars=[];for(let k=0;k<620;k++){const dir=R()<.5?1:-1;cars.push({x:dir*(.35+Math.floor(R()*3)*.48),z:-R()*200+10,v:-dir*(5+R()*5),d:dir,ax:0});}
  for(let i=-9;i<=9;i++){if(i===0)continue;const x0=(i)*7.2+Math.sign(i)*1.9;for(let k=0;k<24;k++){const dir=R()<.5?1:-1;cars.push({x:x0+dir*.38,z:-R()*200+10,v:-dir*(3+R()*4),d:dir,ax:0});}}
  for(let j=-20;j<3;j++)for(let k=0;k<22;k++){const dir=R()<.5?1:-1;cars.push({x:(R()-.5)*150,z:j*9.6+4.8+dir*.38,v:dir*(3+R()*4),d:dir,ax:1});}
  for(let z=10;z>-190;z-=2.4)for(const s of[-1,1]){lamps.push([s*1.72,.95,z,1]);}
  for(let i=-8;i<=8;i++){if(!i)continue;for(let z=8;z>-190;z-=4.8)lamps.push([i*7.2+Math.sign(i)*1.9+.75,.85,z,.6]);}
  const pt=bokehPoints(cars.length*3+lamps.length*2+beacons.length+600),ps=new THREE.Scene();ps.add(pt);
  const drones=[...Array(46)].map(()=>({p:[(R()-.5)*30,9+R()*26,-20-R()*130],v:[(R()-.5)*3,0,(R()-.5)*16],s:R()}));
  const cam=new THREE.PerspectiveCamera(50,ctx.asp,.05,400);
  return {spp:32,shutter:.36,
    look:t=>({exposure:1.22,bloom:.30,halation:.07,streak:.16,streakC:[.75,.72,.8],grain:.034,vig:.45,contrast:1.2,sat:1.14,bloomThr:.75,streakThr:2.6}),
    draw(t,target,c){
      const z=key([[-.35,16],[.0,10],[.5,-2],[1.0,-22],[1.5,-50],[2.0,-82],[2.35,-106]],t),y=key([[-.35,33],[0,30],[.5,22.5],[1.0,11.2],[1.5,3.6],[2.0,1.0],[2.35,.62]],t),x=key([[-.35,-3.2],[0,-2.6],[.5,-1.1],[1.0,.35],[1.5,.25],[2.0,-.2],[2.35,0]],t);
      const la=key([[-.35,70],[0,64],[.6,40],[1.2,26],[2.3,18]],t),ly=key([[-.35,22],[0,17],[.6,6],[1.2,1.8],[1.6,1.4],[2.3,.85]],t);
      lookAt(cam,[x+.03*fbm1(t*5,1),y+.03*fbm1(t*5,2),z],[lerp(x*.2,0,.6),ly,z-la],key([[-.35,-.05],[.4,-.16],[.95,.16],[1.5,.05],[2.0,-.03],[2.35,0]],t)+.006*fbm1(t*4,3));cam.fov=key([[-.35,40],[.8,50],[2.2,70]],t);
      c.lens(cam,30,0);U.uTime.value=t;sky.u.uTime.value=t;sky.cam(cam,target,c).render(r,target);r.autoClear=false;r.setRenderTarget(target);r.clearDepth();r.render(sc,cam);
      let n=0;const f=(px,py,pz,rr,a,b,cc,vx=0,vy=0,vz=0)=>{const d=Math.hypot(px-cam.position.x,py-cam.position.y,pz-cam.position.z);const k=Math.exp(-Math.pow(d*.0068,1.3));pt.setP(n++,px,py,pz,rr,a*k,b*k,cc*k,1,vx,vy,vz);};
      for(const k of cars){const p=((k.ax?k.x:k.z)+k.v*t);const px=k.ax?p:k.x,pz=k.ax?k.z:p;const tow=k.ax?(k.v>0?-1:1)*(cam.position.x-px)*-1>0:(cam.position.z-pz)*k.v>0;const o=.07;
        for(const s of[-1,1]){const xx=k.ax?px:px+s*o,zz=k.ax?pz+s*o:pz;if(tow)f(xx,.075,zz,.026,9,7.8,5.6);else f(xx,.085,zz,.022,5.5,.42,.10);}
        if(tow)f(px,-.02,pz,.10,.9,.75,.5,0,-.25,0);else f(px,-.02,pz,.10,.7,.05,.012,0,-.25,0);}
      for(const l of lamps){f(l[0],l[1],l[2],.034,9*l[3],5.0*l[3],2.1*l[3]);if(l[3]>.9)f(l[0]*.98,-.25,l[2],.09,.8,.42,.17,0,-.5,0);}
      for(const b of beacons)f(b[0],b[1],b[2],.07,4*(Math.sin(t*4+b[3])>.2?1:.12),.25,.1);
      for(const d of drones){const q=[d.p[0]+d.v[0]*t,d.p[1],d.p[2]+d.v[2]*t];f(...q,.05,d.s>.5?5:1,d.s>.5?3.5:2.5,d.s>.5?2:6);}
      pt.material.uniforms.uPx.value=1/H;pt.commit(n);r.render(ps,cam);r.autoClear=true;
    }};
}
