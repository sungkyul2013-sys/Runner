// HDR finishing chain: transitions -> bloom / halation / anamorphic flare -> lens -> film grade.
import * as THREE from 'three';
import { FSPass, rt } from './util.js';
import { NOISE } from './glsl.js';

const T={value:null};
export class Post{
  constructor(W,H){
    this.W=W;this.H=H;this.levels=7;
    this.down=[];this.up=[];let w=W,h=H;
    for(let i=0;i<this.levels;i++){w=Math.max(2,w>>1);h=Math.max(2,h>>1);this.down.push(rt(w,h));this.up.push(rt(w,h));}
    this.stA=rt(W>>2,H>>1);this.stB=rt(W>>2,H>>1);
    this.mixRT=rt(W,H,{type:THREE.FloatType});
    this.mix=new FSPass(NOISE+/*glsl*/`
      uniform sampler2D tA,tB;uniform float p;uniform vec2 c;uniform vec4 zoom;uniform float blurA,blurB,soft,mode,flash,cool;uniform vec3 flashC;uniform float asp;
      vec3 zb(sampler2D t,vec2 uv,vec2 c,float s,float b,float j){vec3 a=vec3(0);float W=0.;
        for(int i=0;i<18;i++){float k=(float(i)+j)/18.;float q=1./(s*(1.+b*k));vec2 u=c+(uv-c)*q;u=abs(u);u=1.-abs(1.-u);float w=1.-.6*k;a+=min(textureLod(t,u,0.).rgb,vec3(60.))*w;W+=w;}return a/W;}
      void main(){vec2 uv=gl_FragCoord.xy/vec2(textureSize(tA,0));float j=h21(gl_FragCoord.xy);
        vec3 A=zb(tA,uv,c,mix(zoom.x,zoom.y,p),blurA*p,j);
        vec3 B=zb(tB,uv,c,mix(zoom.z,zoom.w,p),blurB*(1.-p),j);
        vec2 d=(uv-c)*vec2(asp,1.);float r=length(d);float m;
        if(mode<.5) m=smoothstep(0.,1.,p);                                             // dissolve
        else if(mode<1.5){float e=p*(1.6+soft)-soft; m=1.-smoothstep(e,e+soft,r+(fbm2(d*5.,3)-.45)*soft*.5);} // opens from the centre
        else {float l=dot(A,vec3(.3,.6,.1));float k=l/(1.+l);m=smoothstep(0.,.45,p*1.45-(1.-k)*(mode<2.5?1.:0.)-(mode<2.5?0.:k)); } // 2: bright parts turn first, 3: dark parts first
        if(cool>0.)A*=exp(-vec3(1.25,2.15,3.8)*cool*smoothstep(.45,1.,p));                // a dying flash: blue leaves first, then green, embers last
        vec3 o=mix(A,B,clamp(m,0.,1.));float f=4.*p*(1.-p);o+=flashC*flash*f*f*exp(-r*r*2.2);
        O=vec4(o,1.);}`,{tA:{value:null},tB:{value:null},p:{value:0},c:{value:new THREE.Vector2(.5,.5)},zoom:{value:new THREE.Vector4(1,1,1,1)},blurA:{value:0},blurB:{value:0},soft:{value:.4},mode:{value:0},cool:{value:0},flash:{value:0},flashC:{value:new THREE.Color(1,1,1)},asp:{value:W/H}});
    this.dn=new FSPass(/*glsl*/`uniform sampler2D t;uniform vec2 px;uniform float first;uniform float thr;
      vec3 s(vec2 u){vec3 c=min(textureLod(t,u,0.).rgb,vec3(400.));if(first>.5){float l=max(c.r,max(c.g,c.b));c*=max(l-thr,0.)/max(l,1e-4);}return max(c,vec3(0));}
      void main(){vec2 u=gl_FragCoord.xy*px*2.;vec3 a=s(u)*.25;
        a+=(s(u+px*vec2(-1,-1))+s(u+px*vec2(1,-1))+s(u+px*vec2(-1,1))+s(u+px*vec2(1,1)))*.125;
        a+=(s(u+px*vec2(-2,0))+s(u+px*vec2(2,0))+s(u+px*vec2(0,2))+s(u+px*vec2(0,-2)))*.0625;O=vec4(a,1);}`,{t:{value:null},px:{value:new THREE.Vector2()},first:{value:0},thr:{value:.0}});
    this.upP=new FSPass(/*glsl*/`uniform sampler2D t,base;uniform vec2 px,res;uniform float r;
      void main(){vec2 u=gl_FragCoord.xy/res;vec3 a=textureLod(t,u,0.).rgb*4.;
       a+=(textureLod(t,u+px*vec2(1,0),0.).rgb+textureLod(t,u-px*vec2(1,0),0.).rgb+textureLod(t,u+px*vec2(0,1),0.).rgb+textureLod(t,u-px*vec2(0,1),0.).rgb)*2.;
       a+=textureLod(t,u+px,0.).rgb+textureLod(t,u-px,0.).rgb+textureLod(t,u+px*vec2(1,-1),0.).rgb+textureLod(t,u+px*vec2(-1,1),0.).rgb;
       O=vec4(textureLod(base,u,0.).rgb*(1.-r)+a/16.*r,1);}`,{t:{value:null},base:{value:null},px:{value:new THREE.Vector2()},res:{value:new THREE.Vector2()},r:{value:.6}});
    this.st=new FSPass(/*glsl*/`uniform sampler2D t;uniform vec2 res;uniform float step,thr;
      void main(){vec2 u=gl_FragCoord.xy/res;vec3 a=vec3(0);float W=0.;for(int i=-12;i<=12;i++){float w=exp(-abs(float(i))*.22);vec3 c=textureLod(t,u+vec2(float(i)*step/res.x,0),0.).rgb;
        if(thr>0.){float l=max(c.r,max(c.g,c.b));c*=smoothstep(thr,thr*2.5,l);c*=min(1.,14./max(l,1e-3));}a+=c*w;W+=w;}O=vec4(a/W,1);}`,{t:{value:null},res:{value:new THREE.Vector2()},step:{value:1},thr:{value:0}});
    this.fin=new FSPass(NOISE+/*glsl*/`
      uniform sampler2D t,bl,blw,st;uniform vec2 res;uniform float exposure,bloom,halation,streak,ca,vig,grain,frame,fade,contrast,sat,dist;uniform vec3 streakC,lift,gain,tint;uniform float bars;
      vec3 agx(vec3 v){ // AgX (Sobotka) sigmoid, punchy look
        const mat3 M=mat3(.842479062253094,.0423282422610123,.0423756549057051,.0784335999999992,.878468636469772,.0784336,.0792237451477643,.0791661274605434,.879142973793104);
        const mat3 Mi=mat3(1.19687900512017,-.0528968517574562,-.0529716355144438,-.0980208811401368,1.15190312990417,-.0980434501171241,-.0990297440797205,-.0989611768448433,1.15107367264116);
        v=M*max(v,vec3(1e-10));v=clamp(log2(v),-12.47393,4.026069);v=(v+12.47393)/16.5;
        vec3 x2=v*v,x4=x2*x2;v=15.5*x4*x2-40.14*x4*v+31.96*x4-6.868*x2*v+.4298*x2+.1191*v-.00232;
        float l=dot(v,vec3(.2126,.7152,.0722));v=pow(max(v,vec3(0)),vec3(contrast));v=l>=0.?mix(vec3(dot(v,vec3(.2126,.7152,.0722))),v,sat):v;
        v=Mi*v;return clamp(v,0.,1.);} // display-referred ~2.2
      void main(){vec2 uv=gl_FragCoord.xy/res;vec2 d=uv-.5;float r2=dot(d*vec2(1.,.6),d*vec2(1.,.6));
        vec2 u=.5+d*(1.+dist*(r2-.12));vec3 c;vec2 k=d*r2*ca;
        c.r=textureLod(t,u+k,0.).r;c.g=textureLod(t,u,0.).g;c.b=textureLod(t,u-k,0.).b;
        vec3 b=textureLod(bl,u,0.).rgb,w=textureLod(blw,u,0.).rgb;
        c=c*(1.-bloom*.55)+b*bloom*.55+w*bloom*.18;
        c+=vec3(1.,.28,.08)*max(b-c*.5,vec3(0)).r*halation;
        c+=textureLod(st,u,0.).rgb*streakC*streak;
        c*=exposure*tint;c*=mix(1.,smoothstep(.62,.05,r2),vig);
        c=agx(c);c=c*gain+lift*(1.-c);
        vec2 g=gl_FragCoord.xy;float n=(h21(g+frame*vec2(17.13,41.7))+h21(g*1.37+frame*vec2(71.3,11.9))-1.);float nl=(vn2(g*.55+frame*37.)-.5)*1.1;
        float lum=dot(c,vec3(.3,.6,.1));c+=(n*.55+nl*.6)*grain*(.35+.9*sqrt(max(lum,0.))*(1.-lum*.8));
        c*=fade;c+=(h21(g+.5+frame)-.5)/255.;O=vec4(c,1);}`,{t:{value:null},bl:{value:null},blw:{value:null},st:{value:null},res:{value:new THREE.Vector2(W,H)},exposure:{value:1},bloom:{value:.2},halation:{value:.05},streak:{value:.1},ca:{value:.01},vig:{value:.35},grain:{value:.035},frame:{value:0},fade:{value:1},contrast:{value:1.15},sat:{value:1.12},dist:{value:.06},streakC:{value:new THREE.Color(.35,.6,1)},lift:{value:new THREE.Color(0,0,0)},gain:{value:new THREE.Color(1,1,1)},tint:{value:new THREE.Color(1,1,1)},bars:{value:0}});
  }
  transition(r,A,B,p,o={}){const u=this.mix.u;u.tA.value=A;u.tB.value=B;u.p.value=p;u.c.value.set(...(o.c||[.5,.5]));u.zoom.value.set(...(o.zoom||[1,1,1,1]));
    u.blurA.value=o.blurA||0;u.blurB.value=o.blurB||0;u.soft.value=o.soft??.4;u.mode.value=o.mode||0;u.cool.value=o.cool||0;u.flash.value=o.flash||0;u.flashC.value.setRGB(...(o.flashC||[1,.9,.8]));
    this.mix.render(r,this.mixRT);return this.mixRT.texture;}
  finish(r,tex,look,frame,out=null){
    const D=this.dn.u;let src=tex;
    for(let i=0;i<this.levels;i++){D.t.value=src;D.first.value=i===0?1:0;D.thr.value=look.bloomThr??.6;D.px.value.set(.5/this.down[i].width,.5/this.down[i].height);this.dn.render(r,this.down[i]);src=this.down[i].texture;}
    const U=this.upP.u;let up=this.down[this.levels-1].texture,uw=this.down[this.levels-1];
    for(let i=this.levels-2;i>=0;i--){U.t.value=up;U.base.value=this.down[i].texture;U.px.value.set(1/uw.width,1/uw.height);U.res.value.set(this.up[i].width,this.up[i].height);U.r.value=.68;this.upP.render(r,this.up[i]);up=this.up[i].texture;uw=this.up[i];}
    const S=this.st.u;S.res.value.set(this.stA.width,this.stA.height);S.t.value=this.down[0].texture;S.thr.value=look.streakThr??3;S.step.value=1.;this.st.render(r,this.stA);
    S.thr.value=0;S.t.value=this.stA.texture;S.step.value=4;this.st.render(r,this.stB);S.t.value=this.stB.texture;S.step.value=11;this.st.render(r,this.stA);
    const F=this.fin.u;F.t.value=tex;F.bl.value=this.up[0].texture;F.blw.value=this.up[3].texture;F.st.value=this.stA.texture;F.frame.value=frame%997;
    for(const k of['exposure','bloom','halation','streak','ca','vig','grain','fade','contrast','sat','dist'])if(look[k]!==undefined)F[k].value=look[k];
    for(const k of['streakC','lift','gain','tint'])if(look[k])F[k].value.setRGB(...look[k]);
    this.fin.render(r,out);
  }
}
export const LOOK={exposure:1,bloom:.22,halation:.05,streak:.12,ca:.012,vig:.4,grain:.032,fade:1,contrast:1.16,sat:1.14,dist:.05,streakC:[.35,.6,1],lift:[0,0,0],gain:[1,1,1],tint:[1,1,1],bloomThr:.7,streakThr:3};
export function mixLook(a,b,p){const o={};for(const k in LOOK){const x=a[k]??LOOK[k],y=b[k]??LOOK[k];o[k]=Array.isArray(x)?x.map((v,i)=>v+(y[i]-v)*p):x+(y-x)*p;}return o;}
