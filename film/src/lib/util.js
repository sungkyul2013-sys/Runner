import * as THREE from 'three';
import { FSVERT, CAMERA_RAY, NOISE, COLOR } from './glsl.js';

export const clamp=(x,a=0,b=1)=>Math.min(b,Math.max(a,x));
export const lerp=(a,b,t)=>a+(b-a)*t;
export const sstep=(a,b,x)=>{const t=clamp((x-a)/(b-a));return t*t*(3-2*t);};
export const smoother=(a,b,x)=>{const t=clamp((x-a)/(b-a));return t*t*t*(t*(6*t-15)+10);};
export const easeIn=(t,p=2)=>Math.pow(clamp(t),p);
export const easeOut=(t,p=2)=>1-Math.pow(1-clamp(t),p);
export function rng(seed){let a=seed>>>0;return()=>{a=(a+0x6D2B79F5)|0;let t=Math.imul(a^(a>>>15),1|a);t=(t+Math.imul(t^(t>>>7),61|t))^t;return((t^(t>>>14))>>>0)/4294967296;};}
export const halton=(i,b)=>{let f=1,r=0;while(i>0){f/=b;r+=f*(i%b);i=Math.floor(i/b);}return r;};

// Smooth 1D value noise for camera shake / flicker.
export function noise1(x,seed=0){const h=n=>{const s=Math.sin((n+seed*57.3)*127.1)*43758.5453;return s-Math.floor(s);};
  const i=Math.floor(x),f=x-i,u=f*f*f*(f*(6*f-15)+10);return lerp(h(i),h(i+1),u)*2-1;}
export const fbm1=(x,seed=0)=>noise1(x,seed)*.55+noise1(x*2.1,seed+3)*.28+noise1(x*4.3,seed+7)*.17;

// Catmull-Rom through keyed values: keys=[[t,v|[..]],...]
export function key(keys,t){
  const isA=Array.isArray(keys[0][1]);const get=(i,c)=>{i=clamp(i,0,keys.length-1);return isA?keys[i][1][c]:keys[i][1];};
  let i=0;while(i<keys.length-2&&t>keys[i+1][0])i++;
  const t0=keys[i][0],t1=keys[i+1][0],h=t1-t0,u=clamp((t-t0)/h);
  const n=isA?keys[0][1].length:1,out=[];
  for(let c=0;c<n;c++){
    const p1=get(i,c),p2=get(i+1,c);
    const m1=i>0?(p2-get(i-1,c))/(t1-keys[i-1][0])*h:(p2-p1);
    const m2=i+2<keys.length?(get(i+2,c)-p1)/(keys[i+2][0]-t0)*h:(p2-p1);
    const u2=u*u,u3=u2*u;
    out.push((2*u3-3*u2+1)*p1+(u3-2*u2+u)*m1+(-2*u3+3*u2)*p2+(u3-u2)*m2);
  }
  return isA?out:out[0];
}

export function lookAt(cam,pos,target,roll=0){
  cam.position.set(...pos);cam.up.set(0,1,0);cam.lookAt(...target);cam.rotateZ(roll);cam.updateMatrixWorld(true);}

const tri=new THREE.BufferGeometry();tri.setAttribute('position',new THREE.BufferAttribute(new Float32Array([-1,-1,0,3,-1,0,-1,3,0]),3));
tri.boundingSphere=new THREE.Sphere(new THREE.Vector3(),Infinity);
const fsCam=new THREE.OrthographicCamera(-1,1,1,-1,0,1);

// Fullscreen fragment pass.
export class FSPass{
  constructor(frag,uniforms={},opt={}){
    this.mat=new THREE.ShaderMaterial({glslVersion:THREE.GLSL3,vertexShader:FSVERT,fragmentShader:'precision highp float;precision highp int;layout(location=0) out vec4 O;\n'+frag,
      uniforms,.../* passes that output depth must really store it, or everything behind them shows through */(frag.includes('gl_FragDepth')?{depthTest:true,depthFunc:THREE.AlwaysDepth,depthWrite:true}:{depthTest:false,depthWrite:false}),...opt});
    this.u=this.mat.uniforms;this.mesh=new THREE.Mesh(tri,this.mat);this.mesh.frustumCulled=false;
    this.scene=new THREE.Scene();this.scene.add(this.mesh);
  }
  render(r,target){r.setRenderTarget(target);r.render(this.scene,fsCam);}
}
// Ray-traced / ray-marched fullscreen scene pass driven by a THREE camera.
export class RayPass extends FSPass{
  constructor(frag,uniforms={},opt={}){
    super(CAMERA_RAY+NOISE+COLOR+frag,{uPInv:{value:new THREE.Matrix4()},uCam:{value:new THREE.Matrix4()},uRes:{value:new THREE.Vector2()},uSeed:{value:0},uTime:{value:0},uLens:{value:new THREE.Vector3()},...uniforms},opt);
  }
  cam(c,target,ctx){this.u.uPInv.value.copy(c.projectionMatrixInverse);this.u.uCam.value.copy(c.matrixWorld);this.u.uRes.value.set(target.width,target.height);this.u.uSeed.value=ctx.seed;return this;}
}
export function rt(w,h,opt={}){return new THREE.WebGLRenderTarget(w,h,{type:THREE.HalfFloatType,format:THREE.RGBAFormat,minFilter:THREE.LinearFilter,magFilter:THREE.LinearFilter,depthBuffer:false,...opt});}

// Radial soft sprite particles with analytic circle-of-confusion and streak-free HDR energy conservation.
export function bokehPoints(n,{additive=true,soft=.5,pull=0,chain=0}={}){ // chain: segments laid end to end meet without beads; pull: test depth this many radii closer, so a glow is hidden by other things but not cut by its own source
  const g=new THREE.InstancedBufferGeometry();
  g.setAttribute('position',new THREE.BufferAttribute(new Float32Array([-1,-1,0,1,-1,0,1,1,0,-1,1,0]),3));g.setIndex([0,1,2,0,2,3]);
  const p=new THREE.InstancedBufferAttribute(new Float32Array(n*4),4),c=new THREE.InstancedBufferAttribute(new Float32Array(n*4),4);
  const v=new THREE.InstancedBufferAttribute(new Float32Array(n*3),3);
  p.setUsage(THREE.DynamicDrawUsage);c.setUsage(THREE.DynamicDrawUsage);v.setUsage(THREE.DynamicDrawUsage);
  g.setAttribute('iP',p);g.setAttribute('iC',c);g.setAttribute('iV',v);g.instanceCount=n;
  const m=new THREE.ShaderMaterial({transparent:true,depthWrite:false,blending:additive?THREE.AdditiveBlending:THREE.NormalBlending,
    uniforms:{uFocus:{value:10},uAperture:{value:0},uPx:{value:1/800},uSoft:{value:soft},uMaxCoc:{value:.2},uPull:{value:pull},uChain:{value:chain}},
    vertexShader:/*glsl*/`attribute vec4 iP;attribute vec4 iC;attribute vec3 iV;varying vec2 vU;varying vec4 vC;varying float vL,vB;
     uniform float uFocus,uAperture,uPx,uMaxCoc,uPull,uChain;
     void main(){vec4 a=modelViewMatrix*vec4(iP.xyz,1.);float z=max(-a.z,1e-3);
      float coc=min(uAperture*abs(z-uFocus)/z/uFocus*z,uMaxCoc*z); // world radius at depth z
      float r0=iP.w;float mn=uPx*z/projectionMatrix[1][1]*1.2;float r=sqrt(r0*r0+coc*coc+mn*mn);
      vec4 b=modelViewMatrix*vec4(iP.xyz+iV,1.);vec2 d=(b.xy/max(-b.z,1e-3)-a.xy/z)*z;float L=length(d);vec2 dir=L>1e-5?d/L:vec2(1,0);
      vec2 o=dir*(position.x*(r+L*.5))+vec2(-dir.y,dir.x)*position.y*r;
      a.xy+=d*.5+o;vU=position.xy*vec2((r+L*.5)/r,1.);float cr=.94*r;vL=max(L-uChain*cr,0.)*.5/r;vB=clamp(coc/r,0.,1.);
      float area=(r0*r0)/(r*r)*(1./(1.+L*.64/r));if(uChain>0.)area*=(L+cr)/max(L,cr);vC=vec4(iC.rgb,iC.a*area);gl_Position=projectionMatrix*a;if(uPull>0.){float zp=max(z-uPull*r0,z*.02);gl_Position.z=(projectionMatrix[2][2]*-zp+projectionMatrix[3][2])/zp*gl_Position.w;}}`,
    fragmentShader:/*glsl*/`varying vec2 vU;varying vec4 vC;varying float vL,vB;uniform float uSoft;
     void main(){vec2 q=vec2(max(abs(vU.x)-vL,0.),vU.y);float d=length(q);
      float gauss=uSoft>1.5?max(exp(-d*d*5.5)-.0041,0.)*1.9*pow(1.-min(d,1.),.6):exp(-d*d*3.5)*1.6*smoothstep(1.,.75,d);float disc=smoothstep(1.,.9,d)*(.8+.35*d*d);
      float a=mix(gauss,disc,vB);gl_FragColor=vec4(vC.rgb,vC.a*a);}`});
  const mesh=new THREE.Mesh(g,m);mesh.frustumCulled=false;mesh.renderOrder=50;
  mesh.setP=(i,x,y,z,r,R,G,B,A=1,vx=0,vy=0,vz=0)=>{p.setXYZW(i,x,y,z,r);c.setXYZW(i,R,G,B,A);v.setXYZ(i,vx,vy,vz);};
  mesh.commit=(k=n)=>{g.instanceCount=k;p.needsUpdate=c.needsUpdate=v.needsUpdate=true;};
  return mesh;
}
// Energy beams: one continuous ribbon per beam (no overlapping segments, so no beads), white-hot core in a soft halo.
export function beamRibbons(n,K=28){
  const g=new THREE.InstancedBufferGeometry(),P=[],I=[];for(let i=0;i<=K;i++)P.push(i/K,-1,0,i/K,1,0);for(let i=0;i<K;i++){const a=i*2;I.push(a,a+1,a+2,a+1,a+3,a+2);}
  g.setAttribute('position',new THREE.BufferAttribute(new Float32Array(P),3));g.setIndex(I);
  const at=k=>{const b=new THREE.InstancedBufferAttribute(new Float32Array(n*4),4);b.setUsage(THREE.DynamicDrawUsage);g.setAttribute(k,b);return b;};const A=at('iA'),B=at('iB'),C=at('iC');
  const m=new THREE.ShaderMaterial({transparent:true,depthWrite:false,side:THREE.DoubleSide,blending:THREE.AdditiveBlending,uniforms:{uFocus:{value:10},uAperture:{value:0},uPx:{value:1/800},uMaxCoc:{value:.2}},
    vertexShader:/*glsl*/`attribute vec4 iA,iB,iC;varying float vS,vY,vR,vG,vI,vF;varying vec4 vC;uniform float uFocus,uAperture,uPx,uMaxCoc;
     void main(){vec3 a=(modelViewMatrix*vec4(iA.xyz,1.)).xyz,b=(modelViewMatrix*vec4(iB.xyz,1.)).xyz;float za=-a.z,zb=-b.z,u=position.x;
      float s=abs(zb-za)<.01*za?u:(1./mix(1./za,1./zb,u)-za)/(zb-za);vec3 p=mix(a,b,s);float z=max(-p.z,1e-3);
      float coc=min(uAperture*abs(z-uFocus)/uFocus,uMaxCoc*z),mn=uPx*z/projectionMatrix[1][1]*1.2;float r=sqrt(iA.w*iA.w+coc*coc+mn*mn),R=r+iA.w*6.;
      vec3 sd=normalize(cross(b-a,p)+vec3(1e-7));p+=sd*position.y*R;vS=s;vY=position.y*R;vR=r;vG=iA.w*6.;vC=vec4(iC.rgb,iA.w/r);vI=iC.a;vF=iB.w;gl_Position=projectionMatrix*vec4(p,1.);}`,
    fragmentShader:/*glsl*/`varying float vS,vY,vR,vG,vI,vF;varying vec4 vC;
     void main(){float d=abs(vY)/vR,e=clamp(abs(vY)/(vR+vG),0.,1.);float core=exp(-d*d*2.6)*vC.a;float halo=pow(1.-e,3.2)*.050;
      float ends=(abs(vF-1.)<.1?1.:smoothstep(0.,.05,vS))*(abs(vF-2.)<.1?1.:smoothstep(1.,.95,vS));vec3 hot=vC.rgb+vec3(.55,.48,.44)*vI*exp(-d*d*4.);gl_FragColor=vec4((hot*core+vC.rgb*halo)*ends,1.);}`});
  const o=new THREE.Mesh(g,m);o.frustumCulled=false;o.renderOrder=49;
  o.setB=(i,a,b,r,R,G,Bl,I,cut=0)=>{A.setXYZW(i,...a,r);B.setXYZW(i,...b,cut);C.setXYZW(i,R*I,G*I,Bl*I,I);};o.commit=k=>{g.instanceCount=k;A.needsUpdate=B.needsUpdate=C.needsUpdate=true;};return o;}
export async function loadTex(url,{srgb=false,repeat=false}={}){
  const t=await new THREE.TextureLoader().loadAsync(url);t.colorSpace=srgb?THREE.SRGBColorSpace:THREE.NoColorSpace;
  if(repeat)t.wrapS=t.wrapT=THREE.RepeatWrapping;t.anisotropy=4;return t;}
