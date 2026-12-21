import * as THREE from 'three';
import { FSPass, halton, rng, lerp } from './lib/util.js';
import { Post, LOOK, mixLook } from './lib/post.js';
import { Denoise } from './lib/denoise.js';
import { SHOTS, TOTAL, FPS, at } from './timeline.js';

const Q=new URLSearchParams(location.search);
const W=+(Q.get('w')||1920), H=Math.round(W/1920*804/2)*2;
const renderer=new THREE.WebGLRenderer({antialias:false,preserveDrawingBuffer:true,powerPreference:'high-performance'});
renderer.setPixelRatio(1);renderer.setSize(W,H,false);renderer.autoClear=true;renderer.toneMapping=THREE.NoToneMapping;
renderer.outputColorSpace=THREE.LinearSRGBColorSpace;renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFShadowMap;renderer.setClearColor(0x000000,1);
document.body.append(renderer.domElement);
const gl=renderer.getContext();
const post=new Post(W,H);
const sampleRT=new THREE.WebGLRenderTarget(W,H,{type:THREE.HalfFloatType,depthBuffer:true,minFilter:THREE.LinearFilter,magFilter:THREE.LinearFilter});
const mk=()=>new THREE.WebGLRenderTarget(W,H,{type:THREE.FloatType,depthBuffer:false,minFilter:THREE.LinearFilter,magFilter:THREE.LinearFilter});
const acc=[mk(),mk()];
const add=new FSPass(`uniform sampler2D t;uniform float k,cap;void main(){vec3 c=texelFetch(t,ivec2(gl_FragCoord.xy),0).rgb;c=max(c,vec3(0));if(any(isnan(c))||any(isinf(c)))c=vec3(0);float m=max(c.r,max(c.g,c.b));c*=min(1.,cap/max(m,1e-4));O=vec4(c*k,1);}`,
  {t:{value:null},k:{value:1},cap:{value:300}},{blending:THREE.CustomBlending,blendEquation:THREE.AddEquation,blendSrc:THREE.OneFactor,blendDst:THREE.OneFactor,transparent:true});

let dn=null;const NODN=Q.has('raw');
const ctx={renderer,W,H,asp:W/H,THREE,q:+(Q.get('q')||1),seed:0,jx:0,jy:0,lx:0,ly:0,i:0,n:1,frame:0,
  // sub-pixel jitter + thin lens (focal plane kept fixed by shearing the frustum)
  lens(cam,focus=10,ap=0){
    cam.aspect=W/H;cam.updateProjectionMatrix();const e=cam.projectionMatrix.elements;
    e[8]+=this.jx*2/W;e[9]+=this.jy*2/H;this._p=cam.position.clone();this._m=cam.projectionMatrix.clone();
    if(ap>0){const lx=this.lx*ap,ly=this.ly*ap;e[8]-=lx*e[0]/focus;e[9]-=ly*e[5]/focus;cam.translateX(lx);cam.translateY(ly);}
    cam.updateMatrixWorld(true);cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert();},
  // back to the pinhole: particles carry their own analytic defocus, so lens samples never show up as separate copies
  pin(cam){cam.position.copy(this._p);cam.projectionMatrix.copy(this._m);cam.updateMatrixWorld(true);cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert();}
};
const loaded={};
async function get(id){if(!loaded[id]){const m=await import(`./scenes/${id}.js`);loaded[id]=await m.default(ctx);}return loaded[id];}
function sync(){const b=new Uint8Array(4);gl.readPixels(0,0,1,1,gl.RGBA,gl.UNSIGNED_BYTE,b);}

async function shoot(shot,frame,target,sppK){
  const s=await get(shot.id);const n=Math.max(1,Math.round((s.spp||16)*sppK));const sh=s.shutter??.5;
  const t0=(frame-shot.start)/FPS;
  const D=s.denoise&&!NODN?(dn||(dn=new Denoise(W,H))):null;for(const q of D?D.half:[target]){renderer.setRenderTarget(q);renderer.setClearColor(0,0);renderer.clear();}renderer.setClearColor(0,1);
  ctx.frame=frame;ctx.n=n;ctx.target=sampleRT;
  if(s.begin)s.begin(t0,ctx);
  const R=rng(frame*7919+13);const lensPh=R()*6.283,o1=R(),o2=R(),o3=R();
  const order=[...Array(n).keys()];for(let i=n-1;i>0;i--){const j=Math.floor(R()*(i+1));[order[i],order[j]]=[order[j],order[i]];}
  for(let i=0;i<n;i++){
    ctx.i=i;ctx.seed=frame%64*n+i;ctx.rnd=R;
    ctx.jx=((halton(i+1,2)+o1)%1-.5)*1.25;ctx.jy=((halton(i+1,3)+o2)%1-.5)*1.25;
    const k=order[i];const rr=Math.sqrt((k+.5)/n),th=k*2.39996323+lensPh;ctx.lx=Math.cos(th)*rr;ctx.ly=Math.sin(th)*rr;
    const t=t0+((i+o3)/n-.5)*sh/FPS;
    renderer.autoClear=true;s.draw(t,sampleRT,ctx);
    renderer.autoClear=false;add.u.t.value=sampleRT.texture;add.u.k.value=D?1/(i%2?n>>1:(n+1)>>1):1/n;add.u.cap.value=s.cap||300;add.render(renderer,D?D.half[i%2]:target);renderer.autoClear=true;
    if(i%4===3)sync();
  }
  if(D)D.run(renderer,target,s.denoise);
  return {...LOOK,...(s.look?s.look(t0):{})};
}
async function render(frame,{spp=1,only=null}={}){
  const c=only?{a:(SHOTS.find(s=>s.id===only)||{id:only,start:0,end:999})}:at(frame);let look,tex;
  const la=await shoot(c.a,frame,acc[0],spp);look=la;tex=acc[0].texture;
  if(c.b){const lb=await shoot(c.b,frame,acc[1],spp);look=mixLook(la,lb,c.p);tex=post.transition(renderer,acc[0].texture,acc[1].texture,c.p,c.tr);}
  post.finish(renderer,tex,look,frame,null);sync();
}
window.film={ready:true,W,H,TOTAL,SHOTS,render,ctx,renderer,
  async shot(id,sec){const s=SHOTS.find(s=>s.id===id)||{start:0};return s.start+Math.round(sec*FPS);},
  async save(frame,opt,name){const t=performance.now();await render(frame,opt);
    const b=await new Promise(r=>renderer.domElement.toBlob(r,'image/png'));await fetch('/out/'+name,{method:'POST',body:b});return Math.round(performance.now()-t);}};
if(Q.has('play')){let f=+(Q.get('f')||0);const go=async()=>{await render(f,{spp:+(Q.get('spp')||.25)});f=(f+1)%TOTAL;requestAnimationFrame(go);};go();}
