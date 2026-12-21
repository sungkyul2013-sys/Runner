// Planet with single-scattering atmosphere (Chapman optical depth), cloud shell, ocean glint, city lights. Planet radius = 1.
import { loadTex } from './util.js';
export async function planetTex(){const [d,n,c]=await Promise.all([loadTex('/assets/earth_day_4096.jpg',{srgb:true,repeat:true}),loadTex('/assets/earth_night_4096.jpg',{srgb:true,repeat:true}),loadTex('/assets/earth_bump_roughness_clouds_4096.jpg',{repeat:true})]);return{pD:{value:d},pN:{value:n},pC:{value:c}};}
export const PLANET=/*glsl*/`
  uniform sampler2D pD,pN,pC;uniform vec3 uPS,uSunC;uniform mat3 uPR;uniform float uMoon,uAtm; // sun direction, texture rotation
  const float PH=.0022,PM=.00048,PT=.0190; // scale heights (stretched x1.7 for the lens), atmosphere top
  const vec3 PBR=vec3(.0058,.0135,.0331)*6371.*.60,PBO=vec3(.0021,.0056,.00025)*6371.*.60*.55;const float PBM=.0044*6371.*.60;
  float chap(float X,float h,float c){float k=sqrt(X+h);if(c>=0.)return k/(k*c+1.)*exp(-h);float x0=sqrt(max(1.-c*c,0.))*(X+h),c0=sqrt(x0);return 2.*c0*exp(min(X-x0,60.))-k/(1.-k*c)*exp(-h);}
  vec3 sunT(vec3 p){float r=length(p),c=dot(p,uPS)/r;float dR=chap(1./PH,(r-1.)/PH,c)*PH,dM=chap(1./PM,(r-1.)/PM,c)*PM;return exp(-min((PBR+PBO)*dR+PBM*1.1*dM,vec3(80.)));}
  vec2 psph(vec3 o,vec3 d,float R){float b=dot(o,d),c=dot(o,o)-R*R,h=b*b-c;if(h<0.)return vec2(1e9,-1e9);h=sqrt(h);return vec2(-b-h,-b+h);}
  vec2 puv(vec3 n){n=uPR*n;return vec2(atan(n.z,-n.x)/6.2831853+.5,acos(clamp(n.y,-1.,1.))/3.14159265);}
  vec4 ptx(sampler2D t,vec2 uv,float l){return textureLod(t,vec2(uv.x,1.-uv.y),l);}
  float pcl(vec3 n,float lod){vec2 u=puv(n);float c=ptx(pC,u,lod).b;vec3 q=n*42.;float d=vn3(q*2.+fbm3(q,3)*1.6)*.5+vn3(q*7.3)*.3+vn3(q*19.)*.2;c=smoothstep(.10,.85,c+(d-.52)*.55*smoothstep(.02,.35,c));return c;}
  // returns radiance; T = transmittance for things behind (stars, sun)
  vec3 planet(vec3 ro,vec3 rd,float jit,float cityK,out vec3 T){T=vec3(1);vec3 L=vec3(0);vec2 a=psph(ro,rd,1.+PT);if(a.y<0.)return L;float t0=max(a.x,0.),t1=a.y;vec2 g=psph(ro,rd,1.);bool hit=g.x>0.&&g.x<1e8;if(hit)t1=g.x;
    const vec3 SI=vec3(1.,.965,.92)*20.;vec3 od=vec3(0);float m=dot(rd,uPS);float pr=.0597*(1.+m*m),gk=.80,pm=.1194*(1.-gk*gk)*(1.+m*m)/((2.+gk*gk)*pow(1.+gk*gk-2.*gk*m,1.5));
    const int N=18;float tp=t0;for(int i=0;i<N;i++){float u=(float(i)+jit)/float(N);float mid=clamp(-dot(ro,rd),t0,t1);float t=hit?mix(t0,t1,1.-pow(1.-u,2.2)):(u<.5?mix(t0,mid,1.-pow(1.-u*2.,2.)):mix(mid,t1,pow(u*2.-1.,2.)));float dt=max(t-tp,0.);tp=t;vec3 p=ro+rd*t;float h=length(p)-1.;float dR=exp(-h/PH),dM=exp(-h/PM);vec3 e=((PBR+PBO)*dR+PBM*1.1*dM)*dt;vec3 tr=exp(-(od+e*.5));od+=e;vec3 s=sunT(p);L+=tr*s*(PBR*dR*pr+PBM*dM*pm)*dt*SI;L+=tr*PBR*dR*dt*SI*.0085*smoothstep(-.12,.15,dot(p,uPS));}
    L*=uAtm;T=exp(-od);
    if(hit){vec3 n=normalize(ro+rd*g.x);vec2 uv=puv(n);float mu=dot(n,uPS);float lod=clamp(log2(g.x*2.6),0.,3.);vec3 day=pow(ptx(pD,uv,lod).rgb,vec3(1.15))*.80;vec4 b=ptx(pC,uv,lod);float sea=smoothstep(.62,.35,b.g);vec3 s=sunT(n*1.0005);
      float dt=vn3(n*160.)*.5+vn3(n*420.)*.5;day*=.8+.4*dt;float cl=pcl(n,lod);float sh=pcl(normalize(n+uPS*.006),lod);
      vec3 c=day*SI*s*max(mu,0.)*.3183*(1.-.65*sh);vec3 H=normalize(uPS-rd);float nh=max(dot(n,H),0.);c+=sea*s*SI*max(mu,0.)*(pow(nh,220.)*3.2+pow(nh,30.)*.18)*(1.-sh);
      vec3 cl3=vec3(.86)*SI*s*(max(mu,0.)*.3183*(.75+.5*(cl-sh))+.012*smoothstep(-.10,.2,mu));c=mix(c,cl3,cl);
      float nl=max(max(ptx(pN,uv,0.).r,ptx(pN,uv,2.).r*1.15)-.030,0.);vec3 g1_=n*1500.,g2_=n*560.;float d1=0.,d2=0.;{vec3 i=floor(g1_);float h=h31(i);d1=step(1.-clamp(nl*2.2,0.,.75),h)*exp(-dot(fract(g1_)-.5,fract(g1_)-.5)*9.)*(.5+h31(i+3.)*1.8);i=floor(g2_);h=h31(i+9.);d2=step(1.-clamp(nl*.9,0.,.5),h)*exp(-dot(fract(g2_)-.5,fract(g2_)-.5)*14.)*3.;}
      c+=mix(vec3(1.,.50,.20),vec3(1.,.72,.44),h31(floor(g2_)+2.))*(d1*2.6+d2*2.2+nl*nl*1.4)*cityK*smoothstep(.10,-.10,mu)*(1.-.75*cl);
      c+=(day*vec3(.55,.75,1.1)*.030+vec3(.0042,.0055,.0085)*cl*(.6+.8*(cl-sh)))*uMoon*smoothstep(.05,-.12,mu);
      L+=T*c;T=vec3(0);}
    return L;}
  vec3 stars(vec3 d){vec3 c=vec3(0);for(int k=0;k<2;k++){float S=k==0?190.:420.;vec3 q=d*S;vec3 i=floor(q);vec3 r=h33(i);vec3 p=(i+.25+.5*r)/S;float z=length(normalize(p)-d)*S;float m=h31(i+7.);m=k==0?smoothstep(.9955,1.,m)*3.6:smoothstep(.988,1.,m)*.95;m*=m;c+=m*mix(vec3(1.,.76,.55),vec3(.68,.82,1.),r.y)*exp(-z*z*(k==0?150.:38.))*1.5;}
    float b=exp(-pow(dot(d,normalize(vec3(.35,.72,.6))),2.)*14.);float n=fbm3(d*4.,5);c+=vec3(.030,.026,.034)*b*smoothstep(.32,.8,n)*(1.-.75*smoothstep(.45,.7,fbm3(d*9.+4.,4)));return c;}
  vec3 sunDisk(vec3 d,float k){float m=dot(d,uPS);return vec3(1.,.96,.90)*smoothstep(.999965,.999985,m)*900.*k+mix(vec3(1.),uSunC,.5)*pow(max(m,0.),6000.)*16.*k+uSunC*(pow(max(m,0.),420.)*1.2+pow(max(m,0.),42.)*.07)*k;}
`;
