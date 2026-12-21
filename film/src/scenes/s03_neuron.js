// III. Thought. Strands turn into dendrites; a single impulse outruns the camera into the synapse.
import * as THREE from 'three';
import { RayPass, bokehPoints, rng, key, sstep, smoother, lerp, clamp, fbm1, lookAt } from '../lib/util.js';
import { NOISE } from '../lib/glsl.js';
import { Tubes } from '../lib/branches.js';
const V=(x,y,z)=>new THREE.Vector3(x,y,z);

export default async function(ctx){
  const { renderer:r, H }=ctx;const R=rng(77);const T=new Tubes(9);const somas=[],paths=[];
  const path=z=>V(Math.sin(z*.11)*1.3,Math.cos(z*.09)*.8,-z);
  const rv=()=>V(R()*2-1,R()*2-1,R()*2-1).normalize();
  const grow=(p,d,len,rad,s,depth,id)=>{const n=5,pts=[p.clone()];let q=p.clone(),dir=d.clone();for(let i=0;i<n;i++){dir.addScaledVector(rv(),.34).normalize();q=q.clone().addScaledVector(dir,len/n);const c=path(-q.z),dx=q.x-c.x,dy=q.y-c.y,dd=Math.hypot(dx,dy);if(dd<1.15){const f=1.15/Math.max(dd,.05);q.x=c.x+dx*f;q.y=c.y+dy*f;}pts.push(q);}
    const flare=depth===0?1.9:1.25,r1=depth>=4?rad*.25:rad*.62;const o=T.add(pts,u=>lerp(rad,r1,u)*(1+(flare-1)*Math.exp(-u*7))*(1+.10*Math.sin(u*37+id)),s,id);
    if(depth===2&&R()>.5)paths.push({c:o.curve,s0:s,L:o.L,id});
    if(depth<4){const k=depth<1?2:(R()>.35?2:1);for(let i=0;i<k;i++){const nd=dir.clone().addScaledVector(rv(),.75).normalize();grow(o.end,nd,len*(.62+R()*.25),r1*.92,o.s,depth+1,id);}
      if(R()>.5){const m=o.curve.getPoint(.55);grow(m,dir.clone().addScaledVector(rv(),1.4).normalize(),len*.5,r1*.6,s+o.L*.55,depth+2,id);}}};
  for(let i=0;i<30;i++){const z=-3+i*1.35;const a=i*2.4+R()*.7,d=2.0+R()*3.1+(i%4===0?2.5:0);const c=path(z);c.x+=Math.cos(a)*d*1.25;c.y+=Math.sin(a)*d*.8;const rad=.34+R()*.22;somas.push({c,rad,ph:R()*3});
    const k=6+Math.floor(R()*3);for(let j=0;j<k;j++){const dir=rv();dir.x-=Math.cos(a)*.35;dir.y-=Math.sin(a)*.35;dir.normalize();grow(c.clone().addScaledVector(dir,rad*.55),dir,1.5+R()*1.5,rad*.34,rad*.5,0,i);}}
  // the axon the camera rides
  const ax=[];for(let z=-6;z<44;z+=2.2){const p=path(z);ax.push(p.add(V(Math.sin(z*.5)*.22,-.62+Math.cos(z*.4)*.12,0)));}
  const axon=T.add(ax,u=>.15*(1+.28*Math.pow(Math.abs(Math.sin(u*46)),6.)*-1.)+.012*Math.sin(u*300),0,99,420);
  const geo=T.build();
  const U={uTime:{value:0},uPulse:{value:0},uL:{value:V(0,0,-60)},uHot:{value:new THREE.Color(1,.50,.18)},uCold:{value:new THREE.Color(.28,.62,1)},uMix:{value:0},uAmp:{value:1}};
  const shade=/*glsl*/`
    uniform float uTime,uPulse,uMix,uAmp;uniform vec3 uL,uHot,uCold;
    vec3 fogc(vec3 rd){vec3 l=normalize(uL-cameraPosition);float m=max(dot(rd,l),0.);return mix(vec3(.030,.018,.016),vec3(.010,.022,.045),uMix)*(.7+.4*rd.y)+mix(vec3(.55,.20,.07),vec3(.05,.17,.42),uMix)*(pow(m,7.)*.36+pow(m,40.)*.7);}
    float pulse(float s,float id){float ph=h11(id*3.7+1.)*9.;if(id>98.)return exp(-pow((s-uPulse)*.95,2.))*1.6+.35*exp(-max(uPulse-s,0.)*.35)*step(s,uPulse);
      if(h11(id*7.1+2.)>.42)return 0.;float x=mod(s*1.0-uTime*7.5+ph,9.)-4.5;return exp(-x*x*(x>0.?26.:5.))*.62*uAmp;}
    vec3 tissue(vec3 P,vec3 n,vec3 V,float s,float rad,float id,float soma){
      float dist=length(P-cameraPosition);vec3 q=P*9.;vec3 b=vec3(vn3(q),vn3(q+7.),vn3(q+17.))-.5;b+=.5*(vec3(vn3(q*3.1),vn3(q*3.1+7.),vn3(q*3.1+17.))-.5);n=normalize(n+b*.75);
      float nv=max(dot(n,V),0.);float fr=pow(1.-nv,2.6);vec3 L=normalize(uL-P);float back=max(dot(-V,L)*.5+.5,0.);
      vec3 alb=mix(vec3(.50,.20,.12),vec3(.20,.26,.40),uMix*.8);alb*=.6+.7*vn3(P*2.3+id);
      vec3 rim=mix(vec3(1.,.42,.16),vec3(.36,.62,1.),uMix);
      vec3 c=alb*(.05+.10*(.5+.5*n.y));c+=alb*rim*pow(max(dot(n,L)*.5+.5,0.),3.)*1.1;
      c+=rim*fr*(.10+1.15*pow(back,4.));vec3 h=normalize(L+V);c+=rim*pow(max(dot(n,h),0.),60.)*.7;
      float p=pulse(s,id);vec3 pc=mix(vec3(1.,.42,.13),vec3(1.,.50,.20),uMix);if(id>98.)pc=mix(vec3(1.,.5,.2),vec3(.55,.75,1.),uMix);c+=pc*p*(.7+2.6*pow(nv,1.5))+vec3(1.,.86,.7)*pow(p,3.)*1.6;
      c+=soma*vec3(1.,.42,.13)*(.05+.9*exp(-6.*fract(uTime*.8+h11(id)*3.)))*pow(nv,2.)*1.0;
      float fog=1.-exp(-pow(dist*.075,1.7));return mix(c,fogc(-V),fog);}`;
  const mat=new THREE.ShaderMaterial({uniforms:U,side:THREE.DoubleSide,vertexShader:`attribute vec4 aS;varying vec3 vP,vN;varying vec4 vS;void main(){vP=position;vN=normal;vS=aS;gl_Position=projectionMatrix*viewMatrix*vec4(position,1.);}`,
    fragmentShader:`varying vec3 vP,vN;varying vec4 vS;${NOISE}${shade}void main(){vec3 V=normalize(cameraPosition-vP);vec3 n=normalize(vN);if(dot(n,V)<0.)n=-n;gl_FragColor=vec4(tissue(vP,n,V,vS.x,vS.y,floor(vS.z+.5),0.),1.);}`});
  const sc=new THREE.Scene();const tm=new THREE.Mesh(geo,mat);tm.frustumCulled=false;sc.add(tm);
  const sg=new THREE.IcosahedronGeometry(1,20);const smat=mat.clone();smat.uniforms=U;
  smat.vertexShader=`${NOISE}varying vec3 vP,vN;varying float vId;void main(){vec3 p=position;vec3 o=instanceMatrix[3].xyz;vId=float(gl_InstanceID);vec3 q=normalize(p);
    #define F(x) (1.+.55*(vn3((x)*1.35+o)-.5)+.16*(vn3((x)*4.+o)-.5))
    float f=F(q);vec3 e=normalize(cross(q,vec3(.3,.9,.1))),g=cross(q,e);float h=.03;vec3 a=q*f,b=normalize(q+e*h),c=normalize(q+g*h);b*=F(b);c*=F(c);vN=normalize(cross(b-a,c-a));if(dot(vN,q)<0.)vN=-vN;
    vec4 w=instanceMatrix*vec4(a,1.);vP=w.xyz;gl_Position=projectionMatrix*viewMatrix*w;}`;
  smat.fragmentShader=`varying vec3 vP,vN;varying float vId;${NOISE}${shade}void main(){vec3 V=normalize(cameraPosition-vP);gl_FragColor=vec4(tissue(vP,normalize(vN),V,-50.,.4,vId,1.),1.);}`;
  const sm=new THREE.InstancedMesh(sg,smat,somas.length);somas.forEach((s,i)=>sm.setMatrixAt(i,new THREE.Matrix4().compose(s.c,new THREE.Quaternion(),V(s.rad*1.15,s.rad*.95,s.rad*1.05))));sm.frustumCulled=false;sc.add(sm);
  const bg=new RayPass(`uniform vec3 uL;uniform float uMix;void main(){vec3 ro,rd;camRay(gl_FragCoord.xy,ro,rd);vec3 l=normalize(uL-ro);float m=max(dot(rd,l),0.);float f=fbm3(rd*5.+ro*.05,4);
     vec3 c=mix(vec3(.030,.018,.016),vec3(.010,.022,.045),uMix)*(.7+.4*rd.y)+mix(vec3(.55,.20,.07),vec3(.05,.17,.42),uMix)*(pow(m,7.)*.36+pow(m,40.)*.7);O=vec4(c*(.55+.9*f),1);}`,{uL:U.uL,uMix:U.uMix});
  const pt=bokehPoints(1400),ps=new THREE.Scene();ps.add(pt);const D=[...Array(620)].map(()=>{const z=R()*46-4,a=R()*6.28,d=.4+R()*5;const p=path(z);return{x:p.x+Math.cos(a)*d*1.3,y:p.y+Math.sin(a)*d*.8,z:p.z,r:.006+R()*.014,w:R()*6.28,g:R()};});
  const cam=new THREE.PerspectiveCamera(46,ctx.asp,.03,120);
  return {spp:150,shutter:.34,
    look:t=>({exposure:1.08,bloom:.34,halation:.06,streak:.16,streakC:[.4,.65,1],grain:.034,vig:.5,contrast:1.24,sat:1.22,bloomThr:.7,streakThr:2.5}),
    draw(t,target,c){
      const z=key([[-.4,-1.5],[0,0],[1.0,9.5],[2.0,25],[2.4,33.5]],t);const e=path(z),q=path(z+4.2);const k=smoother(1.1,2.1,t);
      const off=key([[-.4,.55],[1,.35],[2.0,-.12],[2.4,-.30]],t);e.y+=off;e.x+=.5*(1-k)*Math.sin(t*1.2+.4)+.02*fbm1(t*3,1);q.y+=lerp(.15,-.55,k);
      lookAt(cam,e.toArray(),q.toArray(),key([[-.4,.5],[.8,.12],[2,-.22]],t)+.01*fbm1(t*3,3));
      cam.fov=lerp(44,62,smoother(1.0,2.2,t));
      const pz=z+key([[-.4,2],[.5,4.0],[1.5,6.5],[2.0,4.2],[2.3,1.6]],t);const u=clamp((pz+6)/48.4,.001,.999);U.uPulse.value=axon.L*u;
      U.uTime.value=t;U.uMix.value=smoother(.0,1.25,t);const L=path(z+40);U.uL.value.copy(L).add(V(1.5,3,0));
      const foc=key([[-.4,4],[.6,3.2],[1.6,4.2],[2.2,2.5]],t);c.lens(cam,foc,.028);
      bg.u.uTime.value=t;bg.cam(cam,target,c).render(r,target);r.autoClear=false;r.setRenderTarget(target);r.clearDepth();r.render(sc,cam);
      let n=0;const m=U.uMix.value;for(const k of D){const g=.35+1.6*k.g*k.g;pt.setP(n++,k.x+Math.sin(t+k.w)*.08,k.y+Math.cos(t*.8+k.w)*.08,k.z,k.r,g*lerp(1,.45,m),g*lerp(.45,.75,m),g*lerp(.2,1.2,m),.8);}
      const hc=m*.85,col=[lerp(1,.35,hc),lerp(.5,.65,hc),lerp(.2,1,hc)];
      for(const p of paths){const ph=(()=>{const x=Math.sin((p.id*3.7+1)*1);return 0;})();for(let j=0;j<1;j++){const h=(x=>{x=(x*.1031)%1;x*=x+33.33;x*=x+x;return x%1;})(p.id*3.7+1)*9;let s=((t*7.5-h+4.5)%9+9)%9;const a=(s-p.s0)/p.L;const act=(x=>{x=(x*.1031)%1;x*=x+33.33;x*=x+x;return x%1;})(p.id*7.1+2);if(act<=.42&&a>0&&a<1&&n<1390){const x=p.c.getPoint(a);pt.setP(n++,x.x,x.y,x.z,.42,.55,.20,.055,1);pt.setP(n++,x.x,x.y,x.z,.05,6,3,1.2,1);}}}
      const hp=axon.curve.getPointAt(u);const hp2=axon.curve.getPointAt(Math.min(1,u+.004));const B=1+.25*fbm1(t*12,6);
      pt.setP(n++,hp.x,hp.y,hp.z,.10,20*B,17*B,15*B,1,hp2.x-hp.x,hp2.y-hp.y,hp2.z-hp.z);pt.setP(n++,hp.x,hp.y,hp.z,1.1,.8*col[0]*B,.8*col[1]*B,.8*col[2]*B,1);
      pt.material.uniforms.uPx.value=1/H;pt.commit(n);r.render(ps,cam);r.autoClear=true;
    }};
}
