// The android's body, sculpted as a signed-distance anatomy and then cut into shells: rib cage, pectorals, trapezius, deltoids, skull.
// White armour = anatomy minus seams; graphite under-body = anatomy shrunk by the shell thickness. Meshed with projected surface nets.
import * as THREE from 'three';
const {max,min,abs,sqrt,hypot}=Math;
const ell=(x,y,z,c,r)=>{const a=(x-c[0])/r[0],b=(y-c[1])/r[1],d=(z-c[2])/r[2];const k0=sqrt(a*a+b*b+d*d),e=a/r[0],f=b/r[1],g=d/r[2],k1=sqrt(e*e+f*f+g*g);return k1<1e-6?-min(r[0],r[1],r[2]):k0*(k0-1)/k1;};
const cap=(x,y,z,a,b,ra,rb)=>{const dx=b[0]-a[0],dy=b[1]-a[1],dz=b[2]-a[2],px=x-a[0],py=y-a[1],pz=z-a[2];const h=min(1,max(0,(px*dx+py*dy+pz*dz)/(dx*dx+dy*dy+dz*dz)));return hypot(px-dx*h,py-dy*h,pz-dz*h)-(ra+(rb-ra)*h);};
const smin=(a,b,k)=>{const h=max(k-abs(a-b),0)/k;return min(a,b)-h*h*k*.25;},smax=(a,b,k)=>-smin(-a,-b,k);
export function netMesh(f,lo,hi,h){ // naive surface nets on a sparse grid, vertices pulled onto the surface, analytic normals
  const n=[0,1,2].map(i=>Math.ceil((hi[i]-lo[i])/h)+1),B=8,vid=new Map(),P=[],I=[],val=new Map();const K=(i,j,k)=>i+n[0]*(j+n[1]*k);const at=(i,j,k)=>{const q=K(i,j,k);let v=val.get(q);if(v===undefined){v=f(lo[0]+i*h,lo[1]+j*h,lo[2]+k*h);val.set(q,v);}return v;};
  const cells=[];const R=B*h*.87*1.35;for(let k=0;k<n[2]-1;k+=B)for(let j=0;j<n[1]-1;j+=B)for(let i=0;i<n[0]-1;i+=B){if(abs(f(lo[0]+(i+B/2)*h,lo[1]+(j+B/2)*h,lo[2]+(k+B/2)*h))>R)continue;for(let c=k;c<min(k+B,n[2]-1);c++)for(let b=j;b<min(j+B,n[1]-1);b++)for(let a=i;a<min(i+B,n[0]-1);a++)cells.push(a,b,c);}
  const E=[[0,1],[2,3],[4,5],[6,7],[0,2],[1,3],[4,6],[5,7],[0,4],[1,5],[2,6],[3,7]];const e=h*.35;const gr=(x,y,z)=>{const a=f(x+e,y,z)-f(x-e,y,z),b=f(x,y+e,z)-f(x,y-e,z),c=f(x,y,z+e)-f(x,y,z-e),l=hypot(a,b,c)||1;return[a/l,b/l,c/l,l/(2*e)];};const N=[];
  for(let q=0;q<cells.length;q+=3){const i=cells[q],j=cells[q+1],k=cells[q+2];const v=[];let s=0;for(let c=0;c<8;c++){const d=at(i+(c&1),j+(c>>1&1),k+(c>>2&1));v.push(d);if(d<0)s++;}if(s===0||s===8)continue;let x=0,y=0,z=0,m=0;for(const[a,b]of E){if((v[a]<0)===(v[b]<0))continue;const t=v[a]/(v[a]-v[b]);x+=(a&1)+((b&1)-(a&1))*t;y+=(a>>1&1)+((b>>1&1)-(a>>1&1))*t;z+=(a>>2&1)+((b>>2&1)-(a>>2&1))*t;m++;}
    x=lo[0]+(i+x/m)*h;y=lo[1]+(j+y/m)*h;z=lo[2]+(k+z/m)*h;for(let r=0;r<2;r++){const d=f(x,y,z),g=gr(x,y,z);const w=max(-h*.6,min(h*.6,d/max(g[3],.4)));x-=g[0]*w;y-=g[1]*w;z-=g[2]*w;}const g=gr(x,y,z);vid.set(K(i,j,k),P.length/3);P.push(x,y,z);N.push(g[0],g[1],g[2]);}
  const quad=(a,b,c,d,fl)=>{if(a===undefined||b===undefined||c===undefined||d===undefined)return;fl?I.push(a,c,b,a,d,c):I.push(a,b,c,a,c,d);};
  for(let q=0;q<cells.length;q+=3){const i=cells[q],j=cells[q+1],k=cells[q+2];const a=at(i,j,k)<0;if(j&&k&&(at(i+1,j,k)<0)!==a)quad(vid.get(K(i,j-1,k-1)),vid.get(K(i,j,k-1)),vid.get(K(i,j,k)),vid.get(K(i,j-1,k)),!a);if(i&&k&&(at(i,j+1,k)<0)!==a)quad(vid.get(K(i-1,j,k-1)),vid.get(K(i-1,j,k)),vid.get(K(i,j,k)),vid.get(K(i,j,k-1)),!a);if(i&&j&&(at(i,j,k+1)<0)!==a)quad(vid.get(K(i-1,j-1,k)),vid.get(K(i,j-1,k)),vid.get(K(i,j,k)),vid.get(K(i-1,j,k)),!a);}
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(new Float32Array(P),3));g.setAttribute('normal',new THREE.BufferAttribute(new Float32Array(N),3));g.setIndex(I);return g;}
export function torso(SL,EL,SR,ER){ // torso frame: origin at the base of the neck, y up, -z forward. shoulders and elbows given
  const arms=[[SL,EL,-1],[SR,ER,1]].map(([S,E,s])=>{const d=[E[0]-S[0],E[1]-S[1],E[2]-S[2]],L=hypot(...d);return{S,E,s,d:d.map(v=>v/L),L};});
  const arm=(x,y,z,A)=>{const{S,E,s,d,L}=A;let q=ell(x,y,z,[S[0]+s*.02,S[1]-.10,S[2]],[.50,.64,.52]);const at=u=>[S[0]+d[0]*u,S[1]+d[1]*u,S[2]+d[2]*u];q=smin(q,cap(x,y,z,at(.3),at(L*.86),.335,.265),.22);const m=at(L*.50);q=smin(q,ell(x,y,z,[m[0],m[1],m[2]-.10],[.325,.70,.335]),.25);return q;};
  const core=(X,y,z)=>{let d=ell(X,y,z,[0,-1.52,.12],[1.27,1.66,.88]);d=smin(d,ell(X,y,z,[.62,-1.10,-.42],[.76,.62,.35]),.22);d=smin(d,ell(X,y,z,[1.02,-1.75,.24],[.55,1.10,.58]),.30);d=smin(d,cap(X,y,z,[.26,.20,.24],[1.50,-.52,.12],.30,.33),.38);d=smin(d,cap(X,y,z,[.9,-.66,.06],[1.68,-.74,.04],.44,.40),.30);
    d=smin(d,ell(X,y,z,[0,-3.15,.05],[.92,1.35,.62]),.50);return smin(d,ell(X,y,z,[0,-5.1,.05],[1.16,1.15,.76]),.55);};
  const body=(x,y,z)=>{const X=abs(x);let d=core(X,y,z);const A=arms[x<0?0:1];return smin(d,arm(x,y,z,A),.16);};
  const cut=(x,y,z)=>{const X=abs(x),A=arms[x<0?0:1];const ad=arm(x,y,z,A),cd=core(X,y,z),k=max(0,min(1,(-1.25-y)*3)),f0=(X-1.46)*.955+(y+.75)*.296;const f=f0*(1-k)+(cd-ad)*k*.5;let c=abs(f)-(.028-.02*k);
    if(f<0){c=min(c,max(X-.040,z+.05));c=min(c,max(abs(z-.18+.10*X)-.020,-1));c=min(c,hypot(X*.96,(y-.20)*1.15,z-.10)-.66);c=min(c,y+2.52-.20*X*X-.25*max(0,z));c=min(c,max(abs(y+1.80-.34*(X-.55)*(X-.55)+.10*X)-.017,z+.30));c=min(c,max(abs(y+.50+.12*X)-.017,z+.05,.34-X));}
    else{const s=(x-A.S[0])*A.d[0]+(y-A.S[1])*A.d[1]+(z-A.S[2])*A.d[2];c=min(c,abs(s-.74)-.032,A.L-.62-s,max(abs(z-A.S[2]-.02)-.017,.80-s));}
    return c;};
  const shell=(x,y,z)=>{const b=body(x,y,z);if(b>.12)return b;return smax(b,-cut(x,y,z),.024);};
  const under=(x,y,z)=>{const b=body(x,y,z)+.050;const w=max(0,min(1,(-2.40-y)*4))*max(0,1-max(0,abs(x)-1.4)*4);return b+w*(.022*Math.cos(y*30)+.012);};
  return{body,shell,under};}
export function skull(){
  const head=(x,y,z)=>{const X=abs(x);let d=ell(X,y,z,[0,.36,.18],[.775,.80,.95]);d=smin(d,ell(X,y,z,[0,-.20,-.26],[.625,.90,.62]),.30);d=smin(d,ell(X,y,z,[0,-.80,-.42],[.33,.30,.36]),.30);d=smin(d,cap(X,y,z,[.46,-.42,.10],[.24,-.86,-.36],.17,.13),.22);return d;};
  const vis=(x,y)=>{const a=abs(x)/(.545-.085*max(0,-y-.05)),b=(y+.10)/(y>-.10?.70:.80);return(Math.pow(Math.pow(a,2.5)+Math.pow(abs(b),2.5),.4)-1)*.52;};
  const V=(x,y,z)=>max(vis(x,y),z+.12);
  const cut=(x,y,z)=>{let c=V(x,y,z)-.016;c=min(c,abs((z-.20)*.94-(y-.1)*.34)-.0085);c=min(c,max(abs(x)-.0075,-(z-.26)));c=min(c,y+.98+.55*max(0,z+.1));return c;};
  return{head,shell:(x,y,z)=>{const b=head(x,y,z);return b>.08?b:smax(b,-cut(x,y,z),.020);},glass:(x,y,z)=>{const b=head(x,y,z)+.006;return b>.08?b:smax(b,V(x,y,z)+.008,.026);},under:(x,y,z)=>head(x,y,z)+.045};}
export const hit=(f,o,d,t=4)=>{let s=0;for(let i=0;i<90&&s<t;i++){const q=f(o[0]+d[0]*s,o[1]+d[1]*s,o[2]+d[2]*s);if(q<1e-3)break;s+=q*.7;}return[o[0]+d[0]*s,o[1]+d[1]*s,o[2]+d[2]*s];};
// ---- hand: one calm sculpted palm with two natural creases and a single ring, and finger shells in the same language. y+ is the palm side.
const sup=(a,b,n)=>Math.pow(Math.pow(abs(a),n)+Math.pow(abs(b),n),1/n);
export function palm(F,TH){
  const body=(x,y,z)=>{let d=ell(x,y,z,[0,-.030,-.02],[.415,.118,.54]);const bx=hypot(max(abs(x)-.315,0),max(abs(y+.022)-.030,0),max(abs(z+.05)-.345,0))-.078;d=smin(d,bx,.10);
    d=smin(d,ell(x,y,z,[-.245,.030,.13],[.175,.108,.265]),.10);d=smin(d,ell(x,y,z,[.262,.024,.10],[.135,.090,.31]),.10);for(const f of F)d=smin(d,ell(x,y,z,[f.b[0],.026+f.b[1]*.4,-.345],[.088,.072,.105]),.06);
    d=smin(d,ell(x,y,z,[0,-.015,.40],[.275,.150,.24]),.14);d=smax(d,-ell(x,y,z,[.015,.215,-.05],[.20,.155,.27]),.10);
    for(const f of F)d=smax(d,-(max(hypot(y-f.b[1],z-f.b[2])-f.w*.545,abs(x-f.b[0])-f.w*.58)),.022);return smax(d,-(hypot(x-TH.b[0]+.03,y-TH.b[1]-.01,z-TH.b[2])-.122),.03);};
  const cut=(x,y,z)=>{let c=abs(y+.050+.10*x*x)-.0058;const th=(sup((x+.33)/.275,(z-.20)/.375,2.2)-1)*.27;if(y>-.03){c=min(c,abs(th)-.0055);c=min(c,max(abs(z+.262-.55*(x-.05)*(x-.05)+.05*x)-.0055,-th));c=min(c,abs(hypot(x-.03,z+.03)-.098)-.0075);}return min(c,abs(z-.405)-.006);};
  return{shell:(x,y,z)=>{const b=body(x,y,z);return b>.05?b:smax(b,-cut(x,y,z),.011);},under:(x,y,z)=>body(x,y,z)+.016};}
export function phalanx(w,L,tip){const h=w*.98,a=w*.49,b=h*.475,z0=-h*.30,z1=tip?-(L*1.02):-(L-h*.30);
  const body=(x,y,z)=>{const u=(z-z0)/(z1-z0),k=1-.05*u-.07*Math.sin(min(1,max(0,u))*3.14);let c;if(tip){const e=max(0,(u-.42)/.58);c=(Math.pow(Math.pow(abs(x)/a,2.5)+Math.pow(abs(y)/b,2.5)+Math.pow(e,2.5),.4)-1)*b;}else c=(sup(x/(a*k),y/(b*k),2.7)-1)*b;let d=smax(c,max(z-z0,tip?-1:z1-z),.03);d=smax(d,-(hypot(y,z)-h*.525),.022);return tip?d:smax(d,-(hypot(y,z+L)-h*.525),.022);};
  const zc=(z0+z1)*.5-(tip?.012:0),l=abs(z1-z0)*.5-h*(tip?.16:.30);const pad=(x,y,z)=>max((sup(x/(w*.335),(z-zc)/l,3.2)-1)*w*.30,-(y-h*.05));
  return{shell:(x,y,z)=>{const d=body(x,y,z);return d>.05?d:smax(d,-(pad(x,y,z)-.006),.010);},pad:(x,y,z)=>{const d=body(x,y,z)+.0035;return d>.05?d:smax(d,pad(x,y,z)+.004,.016);},under:(x,y,z)=>body(x,y,z)+.013};}
