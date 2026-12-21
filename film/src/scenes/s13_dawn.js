// XIII. Dawn. The ring becomes the rim of a new world; a hand has thawed a window; down in the dark someone lights the first fire.
import * as THREE from 'three';
import { RayPass, bokehPoints, rng, key, sstep, smoother, lerp, fbm1 } from '../lib/util.js';
import { RT_GLSL } from '../lib/rt.js';
import { PLANET, planetTex } from '../lib/planet.js';
import { HAND } from '../lib/glsl.js';
import { globe } from '../lib/space.js';
export default async function(ctx){
  const{renderer:r,H}=ctx;const R=rng(133);const RND=RT_GLSL.slice(RT_GLSL.indexOf('// rng + sampling'),RT_GLSL.indexOf('float g1('));
  const U={...await planetTex(),uPS:{value:new THREE.Vector3()},uSunC:{value:new THREE.Vector3(1,.80,.58)},uPR:{value:globe(-24,134,40)},uMoon:{value:.5},uAtm:{value:1},uD:{value:3.3},uGl:{value:1},uFr:{value:0},uSunK:{value:1},uFire:{value:0},uBlack:{value:1},uFireD:{value:new THREE.Vector3()}};
  const p=new RayPass(PLANET+RND+HAND+/*glsl*/`uniform float uD,uGl,uFr,uSunK,uFire,uBlack;uniform vec3 uFireD; // planet distance, glass distance, frost amount
    const float HS=.215;
    vec3 bg(vec3 rd){vec3 T;vec3 c=planet(vec3(0,0,uD),rd,rnd(),0.,T);c+=T*(stars(rd)*.45+sunDisk(rd,uSunK));c*=uBlack;float a=acos(clamp(dot(rd,uFireD),-1.,1.));c+=uFire*(vec3(1.,.42,.11)*exp(-pow(a/.0022,2.))*70.+vec3(1.,.36,.09)*exp(-pow(a/.0085,2.))*1.6+vec3(1.,.32,.07)*exp(-a/.020)*.16);return c;}
    vec2 vor(vec2 p,out vec2 id){vec2 i=floor(p),f=fract(p);float d=9.,e=9.;for(int y=-1;y<2;y++)for(int x=-1;x<2;x++){vec2 g=vec2(x,y);vec2 o=vec2(h31(vec3(i+g,1.)),h31(vec3(i+g,2.)));float D=length(g+o-f);if(D<d){e=d;d=D;id=i+g;}else e=min(e,D);}return vec2(d,e);}
    // window frost: feathered needle crystals, each patch growing in its own direction, two generations
    float need(vec2 u,float S,vec2 f,out float eg){vec2 id;vec2 v=vor(u*S+(vec2(vn2(u*S*2.),vn2(u*S*2.+7.))-.5)*.9,id);float a=h31(vec3(id,3.))*3.14159;float c=cos(a),s=sin(a);vec2 q=mat2(c,-s,s,c)*u;float bar=.6+.4*vn2(vec2(q.y*f.y*.22,id.x));float n=vn2(q*f)*.6+vn2(q*f*2.1+3.)*.4;eg=smoothstep(.16,.0,v.y-v.x);return smoothstep(.34,.86,n)*(.55+.45*bar)+.10*vn2(u*900.);}
    float fern(vec2 u){float e1,e2;float a=need(u,17.,vec2(46.,620.),e1),b=need(u+3.,58.,vec2(130.,1250.),e2);float big=fbm2(u*11.+2.,4);return clamp((a*.55+b*.45)*(.45+1.1*big)+.16*e1*a+.10*e2,0.,1.4);}
    void main(){vec3 ro,rd;camRay(gl_FragCoord.xy,ro,rd);rInit(gl_FragCoord.xy,uSeed);float tg=uGl/max(-rd.z,1e-3);vec2 u=(ro+rd*tg).xy;vec3 c;
      if(uFr<=.001){c=bg(rd);}
      else{vec2 h=u/HS;h+=(vec2(fbm2(h*5.,3),fbm2(h*5.+4.,3))-.5)*.05;float sd=max(handSD(h),-(h.y+.335+.05*sin(h.x*9.)))*HS;float fr=fern(u);float edge=length(u*vec2(.62,1.));
        float melt=smoothstep(-.0035,.0045,sd+(fr-.45)*.006);float runs=0.;for(int i=0;i<3;i++){float x=(float(i)-1.)*.034+.006;float w=.0022+.0010*sin(u.y*90.+float(i)*2.);runs=max(runs,smoothstep(w,w*.4,abs(u.x-x-.0035*sin(u.y*42.+float(i))))*smoothstep(-.02,-.06,u.y)*smoothstep(-.115-.022*float(i),-.105-.022*float(i),u.y));}melt*=1.-runs;
        float th=melt*(.50+.50*smoothstep(.05,.26,edge+(fr-.5)*.06))*uFr;float dens=th*(.45+.75*fr);
        // beads of melt water along the outline and inside the palm
        vec2 id;vec2 v1=vor(u*330.,id);float rr=.16+.26*h31(vec3(id,4.));float keep=step(.70,h31(vec3(id,7.)));float near=smoothstep(.016,.002,abs(sd+.003))+.22*smoothstep(0.,-.02,sd);keep*=step(1.-near*.9,h31(vec3(id,8.)));vec2 o2=vec2(h31(vec3(id,1.)),h31(vec3(id,2.)));vec2 dv=(u*330.-id-o2)/rr;float dl=dot(dv,dv);bool bead=dl<1.&&keep>.5&&uFr>.3;
        vec2 gr=vec2(fern(u+vec2(.0007,0.))-fr,fern(u+vec2(0.,.0007))-fr)*3.2;vec3 d=rd;float ang=acos(clamp(dot(rd,uPS),-1.,1.));
        if(bead){float z=sqrt(1.-dl);d=normalize(rd+vec3(-dv*.62*(1.2-z),0.));c=bg(d)*.92+vec3(1.,.86,.66)*pow(max(dot(normalize(vec3(dv,z)),normalize(vec3(uPS.xy*1.7,.55))),0.),60.)*4.*uBlack;}
        else{float rough=dens*.16;float a=6.2831853*rnd(),q=sqrt(-log(max(1.-rnd(),1e-4)))*rough;d=normalize(rd+vec3(vec2(cos(a),sin(a))*q+gr*dens*.55,0.));vec3 b=min(bg(d),vec3(mix(400.,14.,smoothstep(0.,.15,dens))));
          vec3 sc=vec3(1.,.56,.23)*(5.5*exp(-ang*7.5)+2.3*exp(-ang*3.0)+.16*exp(-ang*.9))*(.16+1.5*fr*fr)*uSunK*uBlack+vec3(.010,.021,.040)*(.25+1.3*fr)*uBlack;float gl=pow(h31(vec3(floor(u*2600.),3.)),70.)*8.*exp(-ang*3.5)*uBlack;
          c=mix(b,b*.45+sc+uSunC*gl*uSunK,clamp(dens*1.25,0.,.93));c+=uSunC*smoothstep(.004,.0,abs(sd+(fr-.45)*.006-.002))*.9*exp(-ang*3.4)*uSunK*uBlack*uFr*(.4+fr);}
        // porthole: gasket, bevelled frame
        float R0=.232,rad=length(vec2(max(abs(u.x)-.255,0.),u.y));float f=smoothstep(R0-.0015,R0+.0015,rad);if(f>0.){float k=(rad-R0)/.030;vec2 nn=normalize(vec2(sign(u.x)*max(abs(u.x)-.255,0.),u.y)+1e-5);float lit=max(dot(nn,-normalize(uPS.xy)),0.);vec3 fc=vec3(.012)+uSunC*(.55*pow(lit,2.)*smoothstep(.0,.25,k)*smoothstep(1.,.3,k)+.05*lit)*uSunK;c=mix(c,fc*uBlack*.6,f);}
      }
      O=vec4(min(c,vec3(260.)),1);gl_FragDepth=1.;}`,U);
  const cam=new THREE.PerspectiveCamera(38,ctx.asp,.01,100),e=new THREE.Euler();const pt=bokehPoints(260,{soft:1}),ps=new THREE.Scene();ps.add(pt);const mote=[...Array(200)].map(()=>[R()-.5,R()-.5,R(),R(),R()]);
  return{spp:24,shutter:.5,cap:200,denoise:.55,
    look:t=>({exposure:lerp(3.2,1.12,sstep(.15,.75,t)),bloom:.26*(1-.4*sstep(2.7,3.2,t)),halation:.07,streak:.16*(1-sstep(2.3,2.9,t)),streakC:[1,.72,.46],grain:.028*(1-.35*sstep(2.9,3.3,t)),vig:.40,contrast:1.20,sat:1.22,bloomThr:1,streakThr:7}),
    draw(t,target,c){
      U.uD.value=lerp(3.85,3.60,(t+.4)/3.7);const A=.66,el=key([[-.4,.05],[.1,.16],[.45,.248],[.8,.283],[1.6,.318],[2.6,.345],[3.4,.355]],t);U.uPS.value.set(Math.sin(el)*Math.sin(A),Math.sin(el)*Math.cos(A),-Math.cos(el)).normalize();
      const pull=smoother(.75,2.2,t);U.uGl.value=lerp(.045,.60,pull)+.05*sstep(2.0,3.4,t);U.uFr.value=sstep(.72,1.25,t);const bl=1-sstep(2.42,3.10,t);U.uBlack.value=bl*bl;U.uSunK.value=lerp(.35,1.0,sstep(.2,.9,t))*.62;
      U.uAtm.value=lerp(7,2.2,sstep(.3,1.0,t));U.uFire.value=sstep(1.98,2.45,t)*(1+.22*fbm1(t*9,4)+.10*fbm1(t*23,6))*(1-.0*t);U.uFireD.value.set(-.012,-.040,-1).normalize();
      cam.position.set(.004*fbm1(t*1.1,1),.004*fbm1(t*1.0,2),0);cam.quaternion.setFromEuler(e.set(key([[-.4,0],[1.2,.012],[3.4,-.012]],t)+.002*fbm1(t*1.3,3),key([[-.4,0],[1.3,.02],[3.4,.0]],t),key([[-.4,.05],[3.4,-.01]],t)));cam.fov=key([[-.4,38],[1.4,41],[3.4,36]],t);cam.updateMatrixWorld(true);
      const foc=1/lerp(1/60,1/U.uGl.value,sstep(1.05,1.55,t)*(1-sstep(2.25,2.75,t)*.86));c.lens(cam,foc,.0034);
      p.u.uTime.value=t;p.cam(cam,target,c).render(r,target);r.autoClear=false;r.setRenderTarget(target);
      let n=0;const vis=sstep(1.2,1.9,t)*bl*bl;if(vis>.01)for(const m of mote){const z=-.12-m[2]*.42;if(z<-U.uGl.value+.02)continue;const s=-z;const x=(m[0]*1.9+.02*Math.sin(t*.6+m[3]*6))*s,y=(m[1]*.85+.02*t*(m[4]-.3))*s;const g=Math.exp(-Math.hypot(x/s-.20,y/s-.27)*3.2);const b=vis*g*(.4+m[3])*2.2;pt.setP(n++,x,y,z,.00035+.0004*m[4],b,b*.74,b*.48,1);}
      const u=pt.material.uniforms;u.uPx.value=1/H;u.uFocus.value=foc;u.uAperture.value=.0034;u.uMaxCoc.value=.03;pt.commit(n);r.render(ps,cam);r.autoClear=true;
    }};
}
