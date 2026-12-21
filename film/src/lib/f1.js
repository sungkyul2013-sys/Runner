// A ground-effect Formula car modelled from scratch. Metres, ground at y=0, nose towards -z, axles at z=-1.80/+1.80.
import * as THREE from 'three';
import { loft, flip, mirror, cr, ring, foil, plate, strut, smoothOutline, lerp } from './geo.js';
import { sstep, clamp } from './util.js';
export const M={paint:0,carbon:1,rubber:2,metal:3,visor:4,matte:5,light:6,cover:7,glow:8,helmet:9,mirror:10,lip:11,led:12,brake:13};
const mat=(p,e=[0,0,0],s=[1,1,1])=>new THREE.Matrix4().compose(new THREE.Vector3(...p),new THREE.Quaternion().setFromEuler(new THREE.Euler(...e)),new THREE.Vector3(...s));
export function buildF1Body(){
  const P=[];const add=(k,g,m)=>P.push({k,g,m});const both=(k,g)=>{add(k,g);add(k,mirror(g));};
  const seg=(K,a,b,n,f)=>{const r=[];for(let i=0;i<=n;i++)r.push(f(cr(K,lerp(a,b,i/n))));return r;};
  // --- survival cell + nose -------------------------------------------------
  const TUB=[[-2.90,.030,.232,.196,2],[-2.885,.062,.246,.182,2.1],[-2.84,.090,.262,.170,2.3],[-2.70,.112,.296,.172,2.5],[-2.45,.132,.352,.190,2.7],[-2.15,.150,.424,.214,2.8],[-1.8,.172,.508,.236,2.9],[-1.4,.204,.574,.236,3],[-1.0,.246,.618,.214,3.1],[-.62,.288,.646,.180,3.1],[-.3,.318,.660,.150,3.1],[.05,.332,.668,.125,3],[.45,.325,.670,.115,2.8],[.8,.27,.62,.11,2.6]];
  const hole=(z)=>{const u=(z+.20)/.47;return u*u<1?.236*Math.pow(1-Math.pow(Math.abs(u),2.6),1/2.2):0;};
  add(M.paint,flip(loft(seg(TUB,-2.90,.8,190,k=>ring(168,0,k[1],k[2],k[3],k[4],k[0],p=>{const w=hole(p[2]);if(p[1]>k[3]+(k[2]-k[3])*.55){const d=w-Math.abs(p[0]);const lip=.016*Math.exp(-Math.pow(d/.030,2))*(w>.02?1:0);p[1]+=lip;if(d>0)p[1]-=.36*sstep(0,.020,d);}
    const keel=sstep(-1.7,-2.1,p[2])*0;return p;})),true,true)));
  // cockpit surround (headrest foam), steering wheel, gloves
  {const pts=[[.205,.672,-.34],[.226,.690,-.08],[.215,.735,.10],[.150,.785,.205],[0,.80,.235]];const c=[...pts,...pts.slice(0,-1).reverse().map(p=>[-p[0],p[1],p[2]])].map(p=>new THREE.Vector3(...p));add(M.matte,new THREE.TubeGeometry(new THREE.CatmullRomCurve3(c),120,.040,18));}
  add(M.matte,new THREE.BoxGeometry(.44,.34,.5),mat([0,.36,-.18]));
  add(M.carbon,new THREE.CapsuleGeometry(.040,.17,8,16),mat([0,.612,-.445],[0,0,Math.PI/2],[1,1,.45]));add(M.led,new THREE.BoxGeometry(.09,.045,.004),mat([0,.625,-.425],[-.35,0,0]));
  for(const s of[-1,1]){add(M.helmet,new THREE.CapsuleGeometry(.034,.07,8,14),mat([s*.125,.612,-.415],[.5,0,s*.25]));add(M.matte,new THREE.CapsuleGeometry(.042,.20,8,14),mat([s*.165,.575,-.27],[1.15,0,s*.12]));}
  // helmet
  {const S=[];const n=64,m=40;for(let i=0;i<=m;i++){const r=[];const v=i/m*Math.PI;for(let j=0;j<n;j++){const a=j/n*2*Math.PI;let x=Math.sin(v)*Math.cos(a),y=Math.cos(v),z=Math.sin(v)*Math.sin(a);const chin=y<0?1:0;const zz=z*(z<0?.150+.018*Math.exp(-Math.pow((y+.35)/.3,2)):.158);r.push([x*(.122-.016*chin*y*y),.735+y*(y>0?.132:.135),.030+zz]);}S.push(r);}add(M.helmet,flip(loft(S)));
   const V=[];for(let i=0;i<=14;i++){const y=lerp(-.12,.34,i/14);const r=[];for(let j=0;j<=40;j++){const a=lerp(-1.32,1.32,j/40);const rr=Math.sqrt(Math.max(0,1-y*y));const x=rr*Math.sin(a),z=-rr*Math.cos(a);r.push([x*.1255,.735+y*(y>0?.132:.135),.030+z*(z<0?.1545+.018*Math.exp(-Math.pow((y+.35)/.3,2)):.160)]);}V.push(r);}add(M.visor,loft(V,false));add(M.visor,flip(loft(V,false)));
   add(M.helmet,plate(smoothOutline([[.12,.80],[.20,.79],[.235,.765],[.17,.77]]),0,.12));}
  // halo
  {const a=[[.292,.672,.33],[.300,.760,.16],[.290,.838,-.04],[.238,.880,-.24],[.130,.893,-.405],[0,.896,-.455]];const c=[...a,...a.slice(0,-1).reverse().map(p=>[-p[0],p[1],p[2]])].map(p=>new THREE.Vector3(...p));const t=new THREE.TubeGeometry(new THREE.CatmullRomCurve3(c),150,.0255,18);add(M.carbon,t);
   const rows=[];for(let i=0;i<=16;i++){const u=i/16;const p=[0,lerp(.893,.640,u),-.445-.255*u-.03*Math.sin(u*3.14)];const r=[];const ch=.036+.03*u*u,th=.013+.012*u*u;for(let k=0;k<20;k++){const q=k/20*2*Math.PI;r.push([Math.sin(q)*th,p[1]+Math.cos(q)*ch*.55,p[2]+Math.cos(q)*ch*.8]);}rows.push(r);}add(M.carbon,loft(rows));add(M.carbon,flip(loft(rows)));
   // winglet on the halo
   const w=[];for(let i=0;i<=30;i++){const x=lerp(-.13,.13,i/30);const zc=-.47+2.6*x*x;w.push(foil(x,[zc,.925],[zc+.05,.936],{th:.10,camber:.06}));}add(M.carbon,loft(w,true,true,true));}
  // --- roll hoop, airbox, engine cover --------------------------------------
  const COV=[[.235,.108,.962,.752,2.5],[.255,.122,.972,.742,2.5],[.36,.142,.974,.690,2.4],[.55,.172,.956,.56,2.3],[.85,.212,.886,.32,2.25],[1.2,.216,.782,.20,2.2],[1.55,.182,.668,.18,2.2],[1.9,.134,.562,.20,2.2],[2.25,.088,.480,.25,2.2],[2.50,.056,.430,.30,2.2]];
  const covF=k=>ring(112,0,k[1],k[2],k[3],k[4],k[0],p=>{const y=(p[1]-k[3])/(k[2]-k[3]);p[0]*=1+.10*Math.exp(-Math.pow((y-.25)/.2,2))*sstep(.4,.9,k[0]);if(k[0]<.55)p[0]*=lerp(1-.42*sstep(.35,1,y),1,sstep(.235,.55,k[0]));return p;});
  add(M.paint,flip(loft(seg(COV,.235,2.50,150,covF))));
  {const a=covF(cr(COV,.235));const inn=(s,z)=>a.map(p=>[p[0]*s,.857+(p[1]-.857)*s,z]);add(M.carbon,loft([a,inn(.93,.228),inn(.86,.245)]));add(M.matte,loft([inn(.86,.245),inn(.74,.50)],true,false,true));add(M.carbon,new THREE.BoxGeometry(.012,.17,.16),mat([0,.85,.34]));}
  add(M.paint,plate(smoothOutline([[.95,.84],[1.25,.80],[1.62,.785],[2.02,.782],[2.14,.70],[2.10,.55],[1.8,.55],[1.3,.70]],8),0,.007));
  // T-camera, antennae, pitot
  add(M.led,new THREE.BoxGeometry(.012,.012,.03),mat([0,1.028,.36]));add(M.carbon,new THREE.CapsuleGeometry(.021,.165,8,18),mat([0,1.026,.40],[0,0,Math.PI/2],[1,1,2.0]));add(M.carbon,strut([0,.955,.40],[0,1.02,.40],.07,.02));
  add(M.metal,new THREE.CylinderGeometry(.0022,.003,.16,6),mat([0,.69,-1.12+.0]));add(M.metal,new THREE.CylinderGeometry(.0035,.0035,.10,8),mat([0,.60,-1.52],[1.35,0,0]));add(M.metal,new THREE.CylinderGeometry(.0035,.004,.075,8),mat([0,.565,-1.47]));
  // --- sidepods --------------------------------------------------------------
  const POD=[[-.46,.60,.566,.360,.02],[-.44,.622,.578,.345,.03],[-.36,.660,.588,.310,.05],[-.15,.705,.590,.235,.10],[.15,.735,.574,.165,.155],[.5,.735,.520,.120,.165],[.85,.680,.430,.098,.135],[1.2,.560,.328,.092,.08],[1.5,.430,.250,.092,.04],[1.8,.320,.195,.092,.01]];
  const podF=k=>{const xi=.10,cx=(xi+k[1])/2;return ring(120,cx,(k[1]-xi)/2,k[2],k[3],3.1,k[0],p=>{const y=clamp((p[1]-k[3])/(k[2]-k[3]),0,1);const o=clamp((p[0]-xi)/(k[1]-xi),0,1);p[0]-=k[4]*Math.pow(1-y,1.25)*o;const g=Math.exp(-Math.pow((o-.45)/.24,2))*y*y;p[1]-=.055*g*sstep(.05,.6,k[0])*(1-sstep(1.2,1.75,k[0]));return p;});};
  both(M.paint,flip(loft(seg(POD,-.46,1.8,130,podF))));
  {const a=podF(cr(POD,-.46));const cx=a.reduce((s,p)=>s+p[0],0)/a.length,cy=a.reduce((s,p)=>s+p[1],0)/a.length;const inn=(s,z)=>a.map(p=>[cx+(p[0]-cx)*lerp(1,s,.6),cy+(p[1]-cy)*s,z]);both(M.lip,loft([a,inn(.95,-.468),inn(.84,-.45)]));both(M.matte,loft([inn(.84,-.45),inn(.6,-.1)],true,false,true));
   for(let i=1;i<3;i++)both(M.carbon,new THREE.BoxGeometry(.006,.14,.09).translate(.28+i*.105,.46,-.40).toNonIndexed());}
  // cooling gills cut as raised louvres
  for(let i=0;i<9;i++){const z=.34+i*.062,k=cr(POD,z);const x=.36,y=k[2]-.030*sstep(.05,.6,z);const g=new THREE.BoxGeometry(.17,.004,.040).toNonIndexed();g.applyMatrix4(mat([x+.02,y+.006,z],[-.38,0,-.10]));both(M.matte,g);const g2=new THREE.BoxGeometry(.172,.003,.044).toNonIndexed();g2.applyMatrix4(mat([x+.02,y+.0125,z-.004],[-.30,0,-.10]));both(M.paint,g2);}
  // mirrors
  for(const s of[1]){const rows=[];for(let i=0;i<=20;i++){const u=i/20;const z=-.60+.115*u;const w=lerp(.030,.092,Math.pow(Math.sin(Math.min(1,u*1.25)*1.57),.7)),h=lerp(.008,.032,Math.pow(Math.sin(Math.min(1,u*1.25)*1.57),.7));rows.push(ring(40,.565,w,.722+h,.722-h,2.8,z));}both(M.paint,flip(loft(rows,true,true)));both(M.mirror,flip(loft([ring(40,.565,.086,.722+.027,.722-.027,2.8,-.488),ring(40,.565,.02,.722+.005,.722-.005,2.8,-.4879)],true,false,true)));
    both(M.carbon,strut([.50,.70,-.53],[.30,.63,-.55],.05,.010));both(M.carbon,strut([.60,.695,-.53],[.63,.585,-.40],.045,.009));}
  // --- floor, fences, plank, diffuser ----------------------------------------
  const FL=[[-1.22,.36,.205],[-1.10,.52,.165],[-.9,.64,.110],[-.6,.715,.072],[0,.755,.060],[.9,.755,.060],[1.22,.72,.062],[1.40,.54,.064],[1.7,.50,.072],[1.95,.50,.120],[2.2,.505,.200],[2.42,.51,.290]];
  add(M.carbon,flip(loft(seg(FL,-1.22,2.42,120,k=>{const r=[];const n=40;for(let j=0;j<=n;j++){const x=lerp(k[1],-k[1],j/n);const e=sstep(.88,1,Math.abs(x)/k[1]);r.push([x,k[2]+.012+.018*e*sstep(-.6,-.3,k[0])*(1-sstep(1.1,1.4,k[0])),k[0]]);}for(let j=0;j<=n;j++){const x=lerp(-k[1],k[1],j/n);const t=sstep(.34,.42,Math.abs(x))*(1-sstep(.62,.70,Math.abs(x)));r.push([x,k[2]-.008+.0*t,k[0]]);}return r;}),true,true,true)));
  for(let i=0;i<4;i++){const x0=.24+i*.105;both(M.carbon,plate(smoothOutline([[-1.24+i*.03,.215-i*.006],[-1.02,.145],[-.60,.080],[-.60,.045],[-.95,.052],[-1.20+i*.03,.10]],6),x0,.006,z=>(.03+.04*i)*Math.pow(clamp((z+1.24)/.6,0,1),1.4)));}
  {const w=[];for(let i=0;i<=40;i++){const z=lerp(-.45,1.05,i/40);const x=.775+.012*Math.sin(i/40*3.14);const r=[];for(let k=0;k<14;k++){const a=k/14*2*Math.PI;r.push([x+Math.cos(a)*.034,.098+Math.sin(a)*.0035+Math.cos(a)*.010,z]);}w.push(r);}both(M.carbon,flip(loft(w,true,true,true)));for(let i=0;i<7;i++)both(M.carbon,new THREE.BoxGeometry(.004,.04,.05).translate(.755,.082,-.35+i*.21).toNonIndexed());}
  add(M.matte,new THREE.BoxGeometry(.30,.022,3.0),mat([0,.040,.35]));for(const z of[-.95,.45,1.5])add(M.metal,new THREE.BoxGeometry(.12,.004,.16),mat([0,.028,z]));
  for(const x of[.15,.30])both(M.carbon,plate([[1.72,.045],[2.40,.17],[2.41,.29],[1.75,.075]],x,.006));both(M.carbon,plate(smoothOutline([[1.62,.045],[2.10,.05],[2.46,.10],[2.47,.30],[2.1,.19],[1.7,.09]],6),.507,.008));
  // --- front wing -------------------------------------------------------------
  const EL=[[[-3.02,.082],[-2.80,.098],.075,.10],[[-2.845,.122],[-2.665,.168],.085,.11],[[-2.700,.184],[-2.545,.246],.085,.12],[[-2.575,.262],[-2.435,.338],.085,.12]];
  EL.forEach(([A,B,th,cam],e)=>{const span=(a,b,n)=>{const w=[];for(let i=0;i<=n;i++){const x=lerp(a,b,i/n),u=Math.abs(x)/.965;const dip=-.026*Math.exp(-Math.pow((u-.42)/.22,2))*(1+e*.25);const out=.030*Math.pow(clamp((u-.72)/.28,0,1),2);const wash=lerp(1,.50,Math.pow(clamp((u-.45)/.55,0,1),1.5));const sweep=.10*u*u;const cy=A[1];
      const y0=.082+(A[1]-.082)*lerp(1,.60,Math.pow(clamp((u-.45)/.55,0,1),1.5));w.push(foil(x,[A[0]+sweep,y0+dip+out],[B[0]+sweep,y0+(B[1]-A[1])*wash+dip+out],{th,camber:cam,m:30,blunt:.010}));}return loft(w,true,true,true);};
    const k=e===0?M.carbon:e===3?M.paint:e===1?M.carbon:M.paint;if(e===0)add(k,flip(span(-.965,.965,110)));else both(k,flip(span(.135,.965,64)));});
  for(let i=0;i<3;i++)both(M.carbon,plate(smoothOutline([[-2.98,.078],[-2.72,.12],[-2.46,.30],[-2.50,.24],[-2.72,.09],[-2.9,.068]],5),.36+i*.22,.004));
  both(M.paint,plate(smoothOutline([[-2.99,.052],[-2.955,.150],[-2.80,.215],[-2.55,.290],[-2.315,.315],[-2.300,.245],[-2.33,.10],[-2.345,.050],[-2.65,.042]],7),.972,.008,(z,y)=>.040*Math.pow(clamp((z+2.99)/.68,0,1),2)-.030*clamp((y-.05)/.27,0,1)));
  {const w=[];for(let i=0;i<=14;i++){const x=lerp(.99,1.045,i/14);w.push(foil(x,[-2.70+.05*(i/14),.145],[-2.42,.205],{th:.05,camber:.08,m:18}));}both(M.carbon,flip(loft(w,true,true,true)));}
  // --- rear wing --------------------------------------------------------------
  const RW=(A,B,th,cam,kk)=>{const w=[];for(let i=0;i<=80;i++){const x=lerp(-.505,.505,i/80),u=Math.abs(x)/.505;const d=-.022*(1-u*u);const up=0;w.push(foil(x,[A[0],A[1]+d],[B[0],B[1]+d*.7],{th,camber:cam,m:34,blunt:.010}));}add(kk,flip(loft(w,true,true,true)));};
  RW([2.255,.792],[2.520,.862],.085,.115,M.carbon);RW([2.512,.884],[2.655,.968],.075,.10,M.paint);
  both(M.paint,plate(smoothOutline([[2.20,.80],[2.235,.945],[2.32,.985],[2.62,.990],[2.700,.965],[2.715,.80],[2.690,.62],[2.60,.50],[2.545,.30],[2.40,.28],[2.36,.45],[2.33,.58],[2.24,.68]],7),.508,.009,(z,y)=>-.085*Math.pow(clamp((.72-y)/.44,0,1),1.6)));
  const BW=(A,B)=>{const w=[];for(let i=0;i<=50;i++){const x=lerp(-.43,.43,i/50),u=Math.abs(x)/.43;w.push(foil(x,[A[0],A[1]+.05*u*u],[B[0],B[1]+.05*u*u],{th:.08,camber:.10,m:24}));}add(M.carbon,flip(loft(w,true,true,true)));};BW([2.32,.365],[2.47,.415]);BW([2.45,.430],[2.56,.500]);
  both(M.carbon,plate(smoothOutline([[2.10,.42],[2.18,.62],[2.24,.80],[2.34,.905],[2.44,.90],[2.42,.865],[2.33,.86],[2.30,.70],[2.34,.45],[2.3,.36]],6),.052,.010));
  add(M.carbon,new THREE.CapsuleGeometry(.018,.20,8,14),mat([0,.905,2.42],[1.35,0,0],[1,1,1.2]));add(M.metal,new THREE.CylinderGeometry(.006,.006,.10,8),mat([0,.94,2.55],[1.1,0,0]));
  // crash structure + rain light + exhaust
  {const C=[[2.2,.085,.42,.24,2.6],[2.5,.066,.385,.265,2.6],[2.74,.050,.362,.285,2.8],[2.775,.044,.355,.292,2.8]];add(M.carbon,flip(loft(seg(C,2.2,2.775,20,k=>ring(40,0,k[1],k[2],k[3],k[4],k[0])),true,false,true)));}
  for(let r=0;r<4;r++)for(let c=0;c<5;c++)add(M.light,new THREE.SphereGeometry(.0072,10,8),mat([(c-2)*.0155,.300+r*.0155,2.777]));
  both(M.light,new THREE.BoxGeometry(.0055,.26,.006).translate(.507,.79,2.712).toNonIndexed());
  add(M.metal,flip(loft([ring(40,0,.062,.522,.398,2,2.30),ring(40,0,.060,.525,.405,2,2.53),ring(40,0,.056,.521,.409,2,2.531),ring(40,0,.055,.520,.410,2,2.40)])));add(M.glow,new THREE.CircleGeometry(.056,32),mat([0,.465,2.41]));
  // --- suspension, uprights, drums, winglets ----------------------------------
  const S=(a,b,c=.052,t=.014)=>both(M.carbon,strut(a,b,c,t));
  S([.165,.485,-2.02],[.655,.515,-1.80]);S([.185,.520,-1.50],[.655,.515,-1.79]);S([.155,.285,-2.10],[.665,.225,-1.81]);S([.185,.270,-1.42],[.665,.225,-1.79]);S([.170,.505,-1.74],[.64,.250,-1.79],.040,.020);S([.160,.430,-2.04],[.655,.440,-1.93],.045,.013);
  S([.150,.470,1.38],[.56,.510,1.80]);S([.105,.420,2.12],[.56,.510,1.81]);S([.24,.200,1.25],[.57,.220,1.79]);S([.09,.270,2.18],[.57,.220,1.82]);S([.14,.250,1.55],[.55,.480,1.78],.04,.02);S([.09,.36,1.80],[.60,.36,1.80],.055,.055);S([.10,.40,2.16],[.56,.34,1.98],.04,.012);
  for(const[z,x,w]of[[-1.80,.655,.075],[1.80,.565,.085]]){const rows=[];for(let i=0;i<=8;i++){const u=i/8;rows.push(ring(48,0,1,1,-1,2,0).map(p=>{const r=.195+.008*Math.sin(u*3.14);return[x-w+u*w*2,.36+p[1]*r,z+p[0]*r];}));}both(M.carbon,loft(rows,true,true,true));both(M.carbon,flip(loft(rows,true,true,true)));
    const duct=[];for(let i=0;i<=10;i++){const u=i/10;duct.push(ring(30,x-w*.9,.032,.36+.115,.36-.115,3.4,z-.245+u*.16));}both(M.carbon,flip(loft(duct)));both(M.matte,loft([duct[0].map(p=>[x-w*.9+(p[0]-x+w*.9)*.9,.36+(p[1]-.36)*.95,z-.244]),duct[0].map(p=>[x-w*.9+(p[0]-x+w*.9)*.6,.36+(p[1]-.36)*.8,z-.18])],true,false,true));}
  {const w=[];for(let i=0;i<=24;i++){const a=lerp(2.05,1.05,i/24);const r=.402;const y=.36+Math.sin(a)*r,z=-1.80-Math.cos(a)*r;w.push([.0,.35,.7,1].map(u=>[.655+.10*u,y+.006*Math.sin(u*3),z]).concat([1,.7,.35,0].map(u=>[.655+.10*u,y-.007+.006*Math.sin(u*3),z])));}both(M.paint,loft(w,true,true,true));both(M.paint,flip(loft(w,true,true,true)));both(M.carbon,strut([.66,.55,-1.78],[.665,.765,-1.80],.10,.008));}
  return P;}
// wheel centred on its hub, axle along x, outer face towards +x
export function buildF1Wheel(width,front){
  const P=[];const h=width/2;const R=.360,r0=.232;const add=(k,g,m)=>P.push({k,g,m});
  const T=[[-h*.80,r0-.004],[-h*.90,r0+.012],[-h*.985,r0+.040],[-h*1.01,.292],[-h*.99,.322],[-h*.935,.342],[-h*.85,.3535],[-h*.70,.3585],[-h*.4,.3600],[0,.3606],[h*.4,.3600],[h*.70,.3585],[h*.85,.3535],[h*.935,.342],[h*.99,.322],[h*1.01,.292],[h*.985,r0+.040],[h*.90,r0+.012],[h*.80,r0-.004]];
  const sm=new THREE.CatmullRomCurve3(T.map(p=>new THREE.Vector3(p[0],p[1],0)),false,'centripetal').getPoints(96);
  const lathe=(pts,n=128)=>loft(pts.map(p=>{const r=[];for(let j=0;j<n;j++){const a=j/n*2*Math.PI;r.push([p[0],Math.cos(a)*p[1],Math.sin(a)*p[1]]);}return r;}));
  const dbl=(k,g)=>{add(k,g);};
  dbl(M.rubber,flip(lathe(sm.map(p=>[p.x,p.y]),160)));
  // rim lip, wheel cover with shallow blades, nut
  dbl(M.metal,flip(lathe([[h*.80,r0-.003],[h*.845,r0-.001],[h*.850,r0-.007],[h*.80,r0-.014],[h*.70,r0-.018]])));dbl(M.metal,flip(lathe([[-h*.98,r0-.012],[-h*.86,r0-.002],[-h*.80,r0-.003]])));dbl(M.metal,lathe([[-h*.98,r0-.013],[-h*.4,r0-.020],[h*.6,r0-.030]]));
  const rows=[];for(let i=0;i<=30;i++){const u=i/30;const rr=lerp(r0-.012,.030,u);const x=h*(.80-.10*sstep(0,.12,u)-.22*Math.sin(u*2.4)*.55);const r=[];for(let j=0;j<240;j++){const a=j/240*2*Math.PI;const sw=a*12+u*3.2;const b=Math.max(0,Math.cos(sw));const bl=.0085*Math.pow(b,6)*sstep(.10,.2,u)*(1-sstep(.72,.85,u));r.push([x+bl,Math.cos(a)*rr,Math.sin(a)*rr]);}rows.push(r);}
  dbl(M.cover,flip(loft(rows)));const xc=h*(.70-.22*Math.sin(2.4)*.55);dbl(M.metal,flip(lathe([[xc-.004,.034],[xc+.018,.033],[xc+.022,.028],[xc+.022,.017],[xc+.008,.015],[xc+.006,.001]],6*8)));
  return P;}
