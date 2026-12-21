import * as THREE from 'three';
import { RayPass, lookAt, key } from '../lib/util.js';
import { RT_GLSL } from '../lib/rt.js';
import { carGLSL, carUniforms } from '../lib/rtcar.js';
export default async function(ctx){
  const {renderer:r}=ctx;const U=carUniforms();
  const p=new RayPass(RT_GLSL+carGLSL()+/*glsl*/`
   vec3 env(vec3 d){vec3 c=mix(vec3(.05),vec3(.10,.11,.13),d.y*.5+.5);if(d.y>.02){vec2 q=d.xz/d.y;c+=vec3(1.,.97,.92)*5.*smoothstep(1.02,1.,abs(q.x)/.55)*smoothstep(1.02,1.,abs(q.y)/2.2);c+=vec3(1.,.6,.3)*4.*smoothstep(1.05,1.,abs(q.x-3.4)/.5)*smoothstep(1.05,1.,abs(q.y)/5.);c+=vec3(.4,.6,1.)*3.*smoothstep(1.05,1.,abs(q.x+3.6)/.4)*smoothstep(1.05,1.,abs(q.y)/5.);}return c;}
   vec3 floorC(vec3 p){return vec3(.10)*(.6+.4*vn2(p.xz*3.));}
   void main(){vec3 ro,rd;camRay(gl_FragCoord.xy,ro,rd);rInit(gl_FragCoord.xy,uSeed);vec3 T=vec3(1),L=vec3(0);
    for(int b=0;b<4;b++){CHit h;h.t=1e4;bool hc=traceCars(ro,rd,0.,false,h);float tf=rd.y<0.?-ro.y/rd.y:1e9;
      if(!hc&&tf>40.){L+=T*(rd.y<0.?vec3(.06):env(rd));break;}
      if(tf<h.t){vec3 q=ro+rd*tf;float F=.04+.96*schlick(-rd.y);if(rnd()<.5){T*=F*2.;ro=q+vec3(0,1e-3,0);rd=normalize(reflect(rd,vec3(0,1,0))+(vec3(rnd(),rnd(),rnd())-.5)*.05);}else{T*=floorC(q)*(1.-F)*2.;ro=q+vec3(0,1e-3,0);rd=cosDir(vec3(0,1,0));}continue;}
      Surf s=carSurf(h,ro,rd,0.);L+=T*s.emi;vec3 V=-rd;
      float Fc=s.coat*(.04+.96*schlick(max(dot(s.n,V),0.)));vec3 F0=mix(vec3(.04),s.base,s.metal);vec3 Fs=F0+(1.-F0)*schlick(max(dot(s.n,V),0.))*(1.-s.rough*.7);float pc=Fc,ps=(1.-Fc)*clamp(max(Fs.r,max(Fs.g,Fs.b)),.05,1.);if(s.metal>.9)ps=1.-Fc;float u=rnd();ro=s.p+s.g*1e-4;
      if(u<pc){vec3 H=ggxH(s.n,V,s.crough*s.crough+.0005);rd=reflect(rd,H);}
      else if(u<pc+ps){float al=s.rough*s.rough;vec3 H=ggxH(s.n,V,al);rd=reflect(rd,H);T*=(1.-Fc)*Fs*g1(max(dot(s.n,rd),0.),al)/ps;}
      else{T*=(1.-Fc)*s.base*(1.-s.metal)/(1.-pc-ps);rd=cosDir(s.n);}
      if(dot(rd,s.g)<=0.){break;}
    }
    O=vec4(min(L,vec3(12.)),1);gl_FragDepth=1.;}`,U);
  U.cM.value[1].makeTranslation(60,0,0);U.cM.value[2].makeTranslation(-60,0,0);
  const cam=new THREE.PerspectiveCamera(26,ctx.asp,.05,100);
  const V=[[[-5,1.5,-6.5],[0,.42,-.3]],[[7.5,1.0,.2],[0,.45,0]],[[4.5,1.7,6.0],[0,.45,.6]],[[0.4,6.5,-.1],[0,0,0]],[[-2.2,.7,-4.2],[-.2,.35,-2.2]],[[2.0,1.5,-1.9],[0,.65,0]],[[-1.8,.7,4.6],[0,.5,2.2]],[[3.2,.55,-2.5],[.6,.36,-1.6]]];
  return {spp:32,shutter:0,look:()=>({exposure:1.1,bloom:.1,halation:.02,streak:0,grain:.005,vig:.1}),
    draw(t,target,c){const v=V[Math.round(t*24)%V.length];lookAt(cam,v[0],v[1],0);c.lens(cam,5,0);p.cam(cam,target,c).render(r,target);}};
}
