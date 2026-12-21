// Dual-buffer non-local means (after Rousselle et al. 2012): weights measured on one half of the samples filter the other half.
import * as THREE from 'three';
import { FSPass } from './util.js';
const ENC='vec3 enc(vec3 c){return log2(1.+max(c,vec3(0))*6.);}vec3 dec(vec3 c){return (exp2(c)-1.)/6.;}';
export class Denoise{
  constructor(W,H){const mk=(n=1,t=THREE.HalfFloatType)=>{const r=new THREE.WebGLRenderTarget(W,H,{count:n,type:t,depthBuffer:false,minFilter:THREE.LinearFilter,magFilter:THREE.LinearFilter});return r;};
    this.half=[mk(1,THREE.FloatType),mk(1,THREE.FloatType)];this.e=[mk(),mk()];this.v=mk();this.v2=mk();this.d=mk();this.d2=mk();this.s=[mk(1,THREE.FloatType),mk(1,THREE.FloatType)];
    const px='uniform vec2 px;';const P={value:new THREE.Vector2(1/W,1/H)};
    this.pe=new FSPass(ENC+'uniform sampler2D t;void main(){O=vec4(enc(texelFetch(t,ivec2(gl_FragCoord.xy),0).rgb),1);}',{t:{value:null}});
    // variance of each half, smoothed, with fireflies bounded by neighbourhood
    this.pv=new FSPass('uniform sampler2D a,b;void main(){ivec2 p=ivec2(gl_FragCoord.xy);vec3 s=vec3(0);float w=0.;ivec2 m=textureSize(a,0)-1;for(int y=-2;y<=2;y++)for(int x=-2;x<=2;x++){ivec2 q=clamp(p+ivec2(x,y),ivec2(0),m);vec3 d=texelFetch(a,q,0).rgb-texelFetch(b,q,0).rgb;float k=1./(1.+float(x*x+y*y)*.35);s+=d*d*.5*k;w+=k;}O=vec4(s/w,1);}',{a:{value:null},b:{value:null}});
    this.pd=new FSPass('uniform sampler2D a,b,v;uniform vec2 o;uniform float k;void main(){ivec2 p=ivec2(gl_FragCoord.xy),m=textureSize(a,0)-1,q=clamp(p+ivec2(o),ivec2(0),m);vec3 vp=texelFetch(v,p,0).rgb,vq=texelFetch(v,q,0).rgb;vec3 n=vp+min(vp,vq),r=1./(2e-5+k*k*(vp+vq));vec3 A=texelFetch(a,p,0).rgb-texelFetch(a,q,0).rgb,B=texelFetch(b,p,0).rgb-texelFetch(b,q,0).rgb;O=vec4(dot((A*A-n)*r,vec3(.333)),dot((B*B-n)*r,vec3(.333)),0,1);}',{a:{value:null},b:{value:null},v:{value:null},o:{value:new THREE.Vector2()},k:{value:.6}});
    this.pb=new FSPass(px+'uniform sampler2D t;uniform vec2 d;void main(){vec2 u=gl_FragCoord.xy*px;vec2 s=textureLod(t,u,0.).rg*1.;s+=textureLod(t,u+d*px*1.5,0.).rg*2.;s+=textureLod(t,u-d*px*1.5,0.).rg*2.;O=vec4(s*.2,0,1);}',{t:{value:null},d:{value:new THREE.Vector2(1,0)},px:P});
    const add={blending:THREE.CustomBlending,blendEquation:THREE.AddEquation,blendSrc:THREE.OneFactor,blendDst:THREE.OneFactor,transparent:true};
    this.pa=new FSPass('uniform sampler2D t,w;uniform vec2 o;uniform int c;void main(){ivec2 p=ivec2(gl_FragCoord.xy),m=textureSize(t,0)-1,q=clamp(p+ivec2(o),ivec2(0),m);vec2 d=texelFetch(w,p,0).rg;float k=exp(-max(c==0?d.g:d.r,0.));k*=exp(-dot(o,o)*.028);O=vec4(texelFetch(t,q,0).rgb*k,k);}',{t:{value:null},w:{value:null},o:{value:new THREE.Vector2()},c:{value:0}},add);
    this.po=new FSPass(ENC+'uniform sampler2D a,b,v;uniform float mixK;void main(){ivec2 p=ivec2(gl_FragCoord.xy);vec4 x=texelFetch(a,p,0),y=texelFetch(b,p,0);O=vec4(dec(.5*(x.rgb/x.a+y.rgb/y.a)),1);}',{a:{value:null},b:{value:null},mixK:{value:1}});}
  run(r,out,k=.6,R=4){const T=x=>x.texture;for(let i=0;i<2;i++){this.pe.u.t.value=T(this.half[i]);this.pe.render(r,this.e[i]);r.setRenderTarget(this.s[i]);r.setClearColor(0,0);r.clear();}
    r.setClearColor(0,1);this.pv.u.a.value=T(this.e[0]);this.pv.u.b.value=T(this.e[1]);this.pv.render(r,this.v);
    const D=this.pd.u,A=this.pa.u,B=this.pb.u;D.a.value=T(this.e[0]);D.b.value=T(this.e[1]);D.v.value=T(this.v);D.k.value=k;const ac=r.autoClear;
    for(let y=-R;y<=R;y++)for(let x=-R;x<=R;x++){if(x*x+y*y>R*R+1)continue;D.o.value.set(x,y);r.autoClear=true;this.pd.render(r,this.d);B.t.value=T(this.d);B.d.value.set(1,0);this.pb.render(r,this.d2);B.t.value=T(this.d2);B.d.value.set(0,1);this.pb.render(r,this.d);
      r.autoClear=false;A.w.value=T(this.d);A.o.value.set(x,y);for(let i=0;i<2;i++){A.c.value=i;A.t.value=T(this.e[i]);this.pa.render(r,this.s[i]);}}
    r.autoClear=true;this.po.u.a.value=T(this.s[0]);this.po.u.b.value=T(this.s[1]);this.po.render(r,out);r.autoClear=ac;}
}
