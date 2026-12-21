// XIII. Dawn. The ring becomes the rim of a new world; a hand has thawed a window; down in the dark someone lights the first fire.
import * as THREE from 'three';
import { RayPass, bokehPoints, rng, key, sstep, smoother, lerp, fbm1 } from '../lib/util.js';
import { RT_GLSL } from '../lib/rt.js';
import { PLANET, planetTex } from '../lib/planet.js';
import { HAND } from '../lib/glsl.js';
import { globe } from '../lib/space.js';
export default async function(ctx){
  const{renderer:r,H}=ctx;const R=rng(133);const RND=RT_GLSL.slice(RT_GLSL.indexOf('// rng + sampling'),RT_GLSL.indexOf('float g1('));
  const U={...await planetTex(),uPS:{value:new THREE.Vector3()},uSunC:{value:new THREE.Vector3(1,.80,.58)},uPR:{value:globe(-24,134,40)},uMoon:{value:.5},uAtm:{value:1},uD:{value:3.3},uGl:{value:1},uFr:{value:0},uSunK:{value:1},uFire:{value:0},uBlack:{value:1},uSharp:{value:0},uFireD:{value:new THREE.Vector3()}};
  const p=new RayPass(PLANET+RND+HAND+/*glsl*/`uniform float uD,uGl,uFr,uSunK,uFire,uBlack,uSharp;uniform vec3 uFireD; // planet distance, glass distance, frost amount
    const float HS=.215;
    vec3 bg(vec3 rd){vec3 T;vec3 c=planet(vec3(0,0,uD),rd,rnd(),0.,T);c+=T*(stars(rd)*.45+sunDisk(rd,uSunK));c*=uBlack;float a=acos(clamp(dot(rd,uFireD),-1.,1.));c+=uFire*(vec3(1.,.42,.11)*exp(-pow(a/.0022,2.))*70.+vec3(1.,.36,.09)*exp(-pow(a/.0085,2.))*1.6+vec3(1.,.32,.07)*exp(-a/.020)*.16);return c;}
    vec2 vor(vec2 p,out vec2 id){vec2 i=floor(p),f=fract(p);float d=9.,e=9.;for(int y=-1;y<2;y++)for(int x=-1;x<2;x++){vec2 g=vec2(x,y);vec2 o=vec2(h31(vec3(i+g,1.)),h31(vec3(i+g,2.)));float D=length(g+o-f);if(D<d){e=d;d=D;id=i+g;}else e=min(e,D);}return vec2(d,e);}
    // breath on cold glass: a film of micro-droplets, coarser where it has had time to gather, with runs where it grew too heavy
    float film(vec2 u){vec2 id;vec2 a=vor(u*1050.,id);float r1=.24+.34*h31(vec3(id,3.));float d1=smoothstep(r1,r1*.35,sqrt(a.x));vec2 b=vor(u*2300.+7.,id);float d2=smoothstep(.55,.1,sqrt(b.x));return clamp(d1*.62+d2*.38,0.,1.);}
    float patch_(vec2 u){return clamp(.5+(fbm2(u*7.+2.,5)-.5)*.85+(fbm2(vec2(u.x*26.,u.y*5.)+9.,4)-.5)*.60,0.,1.);}
    // a run of water: nearly straight, thinning out where it dries at the top, broken into short lengths, no tidy end
    float run(vec2 u,float x,float y0,float y1,float w,float k){float cx=x+(vn2(vec2(u.y*17.,k*7.))-.5)*.0075+(vn2(vec2(u.y*70.,k*3.))-.5)*.0016;float v=clamp((y0-u.y)/(y0-y1),0.,1.);float ww=w*mix(.35,1.15,sqrt(v))*(.7+.6*vn2(vec2(u.y*120.,k)));float l=smoothstep(ww,ww*.35,abs(u.x-cx));
      l*=smoothstep(0.,.12,v)*smoothstep(1.,.985,v);return l*mix(1.,smoothstep(.30,.48,vn2(vec2(u.y*64.,k+3.))),.75*(1.-v));}
    void main(){vec3 ro,rd;camRay(gl_FragCoord.xy,ro,rd);rInit(gl_FragCoord.xy,uSeed);float tg=uGl/max(-rd.z,1e-3);vec2 u=(ro+rd*tg).xy;vec3 c;
      if(uFr<=.001){c=bg(rd);}
      else{vec2 h=u/HS;h+=(vec2(fbm2(h*4.,3),fbm2(h*4.+4.,3))-.5)*.030;float sd=max(handSD(h),-(h.y+.335+.05*sin(h.x*9.)))*HS;float fl=film(u),pa=patch_(u);float edge=length(u*vec2(.62,1.));
        float wob=(fbm2(u*150.,3)-.5)*.0052;float melt=smoothstep(-.0030,.0042,sd+wob);float runs=0.;
        for(int i=0;i<3;i++){float f=float(i);runs=max(runs,run(u,(f-1.)*.031+.004+.006*f*f*.5,-.045,-.155-.045*f,.0020+.0003*f,f));}
        const vec4 RN[7]=vec4[7](vec4(-.243,.24,-.24,.0017),vec4(-.171,.24,-.02,.0021),vec4(-.236,.10,-.24,.0011),vec4(.158,.24,-.24,.0019),vec4(.214,.24,-.09,.0014),vec4(.301,.20,-.24,.0021),vec4(-.334,.20,-.24,.0016));
        for(int i=0;i<7;i++){vec4 q=RN[i];runs=max(runs,run(u,q.x,q.y,q.z,q.w,float(i)+4.)*.96);}
        melt*=1.-runs;melt=max(melt,.085*smoothstep(.35,.8,fbm2(u*vec2(60.,38.),4))*(1.-runs)); // a trace of skin left on the glass
        float th=melt*(.62+.38*smoothstep(.05,.26,edge+(pa-.5)*.10))*uFr;float dens=th*(.55+.45*pa)*(.86+.20*fl);
        // beads of water: along the outline, a few in the palm, larger ones strewn through the fog
        vec2 id;vec2 v1=vor(u*300.,id);float rr=.15+.27*h31(vec3(id,4.));float near=smoothstep(.013,.001,abs(sd+.0025))*.42+.025*smoothstep(0.,-.02,sd)+.030;float keep=step(1.-near,h31(vec3(id,8.)));vec2 o2=vec2(h31(vec3(id,1.)),h31(vec3(id,2.)));vec2 dv=(u*300.-id-o2)/rr;float dl=dot(dv,dv);bool bead=dl<1.&&keep>.5&&uSharp>.02;
        vec2 gr=vec2(film(u+vec2(.00028,0.))-fl,film(u+vec2(0.,.00028))-fl);vec3 d=rd;float ang=acos(clamp(dot(rd,uPS),-1.,1.));
        vec3 glow=vec3(1.,.55,.23)*(4.6*exp(-ang*8.5)+1.9*exp(-ang*3.3))+vec3(.90,.42,.24)*.20*exp(-ang*1.1);vec3 cold=vec3(.012,.024,.044);
        float rough=dens*.13;float a=6.2831853*rnd(),q=sqrt(-log(max(1.-rnd(),1e-4)))*rough;d=normalize(rd+vec3(vec2(cos(a),sin(a))*q+gr*dens*.10,0.));vec3 b=min(bg(d),vec3(mix(400.,10.,smoothstep(0.,.12,dens))));
        vec3 sc=(glow*uSunK+cold)*(.42+.55*pa+.34*(fl-.4)*uSharp)*uBlack;c=mix(b,b*.42+sc,clamp(dens*1.22,0.,.94));
        // droplets facing the sun catch it
        c+=uSunC*pow(clamp(fl,0.,1.),4.)*pow(h31(vec3(floor(u*1050.),5.)),9.)*2.2*dens*exp(-ang*4.2)*uSunK*uBlack*uSharp;
        if(bead){float z=sqrt(1.-dl);vec3 dd=normalize(rd+vec3(-dv*.62*(1.2-z),0.));float rim=smoothstep(1.,.55,dl);vec3 bc=bg(dd)*.92*rim+(glow*uSunK*uBlack)*(.10+.32*max(-dot(dv,normalize(uPS.xy)),0.))+vec3(1.,.86,.66)*pow(max(dot(normalize(vec3(dv,z)),normalize(vec3(uPS.xy*1.7,.55))),0.),60.)*3.*uBlack*exp(-ang*1.4);c=mix(c,bc,uSharp*smoothstep(1.,.85,dl));}
        // the rim of gathered water where the hand pushed it aside
        c+=uSunC*smoothstep(.0032,.0,abs(sd+wob-.0012))*(1.-runs)*.55*exp(-ang*3.2)*uSunK*uBlack*uFr;
        // porthole: gasket, bevelled frame
        float R0=.232,rad=length(vec2(max(abs(u.x)-.255,0.),u.y));float f=smoothstep(R0-.0015,R0+.0015,rad);if(f>0.){float k=(rad-R0)/.030;vec2 nn=normalize(vec2(sign(u.x)*max(abs(u.x)-.255,0.),u.y)+1e-5);float lit=max(dot(nn,-normalize(uPS.xy)),0.);vec3 fc=vec3(.012)+uSunC*(.55*pow(lit,2.)*smoothstep(.0,.25,k)*smoothstep(1.,.3,k)+.05*lit)*uSunK;c=mix(c,fc*uBlack*.6,f);}
      }
      O=vec4(min(c,vec3(260.)),1);gl_FragDepth=1.;}`,U);
  const cam=new THREE.PerspectiveCamera(38,ctx.asp,.01,100),e=new THREE.Euler();const pt=bokehPoints(260,{soft:1}),ps=new THREE.Scene();ps.add(pt);const mote=[...Array(200)].map(()=>[R()-.5,R()-.5,R(),R(),R()]);
  return{spp:44,shutter:.5,cap:200,denoise:.42,
    look:t=>({exposure:lerp(3.2,1.12,sstep(.15,.75,t)),bloom:.26*(1-.4*sstep(2.7,3.2,t)),halation:.07,streak:.16*(1-sstep(2.3,2.9,t)),streakC:[1,.72,.46],grain:.028*(1-.35*sstep(2.9,3.3,t)),vig:.40,contrast:1.20,sat:1.22,bloomThr:1,streakThr:7}),
    draw(t,target,c){
      U.uD.value=lerp(3.85,3.60,(t+.4)/3.7);const A=.66,el=key([[-.4,.05],[.1,.16],[.45,.248],[.8,.283],[1.6,.318],[2.6,.345],[3.4,.355]],t);U.uPS.value.set(Math.sin(el)*Math.sin(A),Math.sin(el)*Math.cos(A),-Math.cos(el)).normalize();
      const pull=smoother(.75,2.2,t);U.uGl.value=lerp(.045,.60,pull)+.05*sstep(2.0,3.4,t);U.uFr.value=sstep(.72,1.25,t);const bl=1-sstep(2.42,3.10,t);U.uBlack.value=bl*bl;U.uSunK.value=lerp(.35,1.0,sstep(.2,.9,t))*.62;
      U.uAtm.value=lerp(7,2.2,sstep(.3,1.0,t));U.uFire.value=sstep(1.98,2.45,t)*(1+.22*fbm1(t*9,4)+.10*fbm1(t*23,6))*(1-.0*t);U.uFireD.value.set(-.012,-.040,-1).normalize();
      cam.position.set(.004*fbm1(t*1.1,1),.004*fbm1(t*1.0,2),0);cam.quaternion.setFromEuler(e.set(key([[-.4,0],[1.2,.012],[3.4,-.012]],t)+.002*fbm1(t*1.3,3),key([[-.4,0],[1.3,.02],[3.4,.0]],t),key([[-.4,.05],[3.4,-.01]],t)));cam.fov=key([[-.4,38],[1.4,41],[3.4,36]],t);cam.updateMatrixWorld(true);
      const pf=sstep(1.05,1.55,t)*(1-sstep(2.25,2.75,t));U.uSharp.value=pf;const foc=1/lerp(1/60,1/U.uGl.value,sstep(1.05,1.55,t)*(1-sstep(2.25,2.75,t)*.86));c.lens(cam,foc,.0034);
      p.u.uTime.value=t;p.cam(cam,target,c).render(r,target);r.autoClear=false;r.setRenderTarget(target);
      let n=0;const vis=sstep(1.2,1.9,t)*bl*bl;if(vis>.01)for(const m of mote){const z=-.12-m[2]*.42;if(z<-U.uGl.value+.02)continue;const s=-z;const x=(m[0]*1.9+.02*Math.sin(t*.6+m[3]*6))*s,y=(m[1]*.85+.02*t*(m[4]-.3))*s;const g=Math.exp(-Math.hypot(x/s-.20,y/s-.27)*3.2);const b=vis*g*(.4+m[3])*2.2;pt.setP(n++,x,y,z,.00035+.0004*m[4],b,b*.74,b*.48,1);}
      const u=pt.material.uniforms;u.uPx.value=1/H;u.uFocus.value=foc;u.uAperture.value=.0034;u.uMaxCoc.value=.03;pt.commit(n);r.render(ps,cam);r.autoClear=true;
    }};
}
