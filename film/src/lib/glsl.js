// Shared GLSL building blocks.
export const NOISE = /* glsl */`
float h11(float p){p=fract(p*.1031);p*=p+33.33;p*=p+p;return fract(p);}
float h21(vec2 p){vec3 p3=fract(vec3(p.xyx)*.1031);p3+=dot(p3,p3.yzx+33.33);return fract((p3.x+p3.y)*p3.z);}
float h31(vec3 p3){p3=fract(p3*.1031);p3+=dot(p3,p3.zyx+31.32);return fract((p3.x+p3.y)*p3.z);}
vec2 h22(vec2 p){vec3 p3=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));p3+=dot(p3,p3.yzx+33.33);return fract((p3.xx+p3.yz)*p3.zy);}
vec3 h33(vec3 p3){p3=fract(p3*vec3(.1031,.1030,.0973));p3+=dot(p3,p3.yxz+33.33);return fract((p3.xxy+p3.yxx)*p3.zyx);}
float vn2(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
 return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y);}
float vn3(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
 return mix(mix(mix(h31(i),h31(i+vec3(1,0,0)),f.x),mix(h31(i+vec3(0,1,0)),h31(i+vec3(1,1,0)),f.x),f.y),
            mix(mix(h31(i+vec3(0,0,1)),h31(i+vec3(1,0,1)),f.x),mix(h31(i+vec3(0,1,1)),h31(i+vec3(1,1,1)),f.x),f.y),f.z);}
const mat2 R2=mat2(.8,.6,-.6,.8);
const mat3 R3=mat3(0.,.8,.6,-.8,.36,-.48,-.6,-.48,.64);
float fbm2(vec2 p,int o){float a=.5,s=0.;for(int i=0;i<o;i++){s+=a*vn2(p);p=R2*p*2.03+17.1;a*=.5;}return s;}
float fbm3(vec3 p,int o){float a=.5,s=0.;for(int i=0;i<o;i++){s+=a*vn3(p);p=R3*p*2.02+3.7;a*=.5;}return s;}
float ridged(vec2 p,int o){float a=.5,s=0.;for(int i=0;i<o;i++){float n=1.-abs(vn2(p)*2.-1.);s+=a*n*n;p=R2*p*2.07+9.2;a*=.5;}return s;}
`;
export const COLOR = /* glsl */`
// Black-body emission tint, T in Kelvin, normalised to luminance-ish 1 at peak channel.
vec3 blackbody(float T){T=clamp(T,800.,14000.)/100.;vec3 c;
 c.r=T<=66.?1.:clamp(1.2929*pow(T-60.,-.1332),0.,1.);
 c.g=T<=66.?clamp(.39008*log(T)-.63184,0.,1.):clamp(1.1299*pow(T-60.,-.0755),0.,1.);
 c.b=T>=66.?1.:(T<=19.?0.:clamp(.54321*log(T-10.)-1.19625,0.,1.));
 return c*c;}
`;
export const CAMERA_RAY = /* glsl */`
uniform mat4 uPInv; uniform mat4 uCam; uniform vec2 uRes; uniform float uSeed; uniform float uTime;
void camRay(vec2 fc,out vec3 ro,out vec3 rd){
 vec4 v=uPInv*vec4(fc/uRes*2.-1.,1.,1.);v.xyz/=v.w;
 ro=uCam[3].xyz;rd=normalize(mat3(uCam)*v.xyz);}
// per-pixel, per-subsample random (interleaved gradient + golden ratio)
float ign(vec2 p){return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715))));}
uniform vec3 uLens; // focus distance, aperture radius, subsample phase 0..1
void lensRay(vec2 fc,out vec3 ro,out vec3 rd){camRay(fc,ro,rd);if(uLens.y<=0.)return;
 vec3 f=-uCam[2].xyz;float k=uLens.x/dot(rd,f);vec3 P=ro+rd*k;float a=6.2831853*fract(ign(gl_FragCoord.xy)+uLens.z*1.0),r=sqrt(fract(ign(gl_FragCoord.yx+57.3)+uSeed*.7548777));
 a+=uSeed*2.39996;ro+=(uCam[0].xyz*cos(a)+uCam[1].xyz*sin(a))*r*uLens.y;rd=normalize(P-ro);}
float dither(){return fract(ign(gl_FragCoord.xy)+uSeed*.61803398875);}
`;
export const FSVERT = /* glsl */`void main(){gl_Position=vec4(position.xy,0.,1.);}`;
// 2D signed distance to an open human hand (palm centred at origin, middle finger up, length ~1.3)
export const HAND = /* glsl */`
float cap2(vec2 p,vec2 a,vec2 b,float r1,float r2){vec2 q=p-a,d=b-a;float h=clamp(dot(q,d)/dot(d,d),0.,1.);return length(q-d*h)-mix(r1,r2,h);}
float smn(float a,float b,float k){float h=max(k-abs(a-b),0.)/k;return min(a,b)-h*h*k*.25;}
float finger(vec2 p,vec2 a,vec2 m,vec2 b,float r1,float r2){return smn(cap2(p,a,m,r1,r1*.93),cap2(p,m,b,r1*.95,r2),.02);}
float handSD(vec2 p){
 float d=cap2(p,vec2(-.115,-.16),vec2(-.13,.13),.135,.095);
 d=smn(d,cap2(p,vec2(.06,-.2),vec2(.13,.09),.15,.085),.09);
 d=smn(d,cap2(p,vec2(-.02,-.1),vec2(-.01,.14),.2,.1),.08);
 d=smn(d,finger(p,vec2(-.18,-.14),vec2(-.35,.02),vec2(-.43,.17),.082,.055),.11);
 d=smn(d,finger(p,vec2(-.155,.15),vec2(-.2,.38),vec2(-.225,.56),.066,.050),.035);
 d=smn(d,finger(p,vec2(-.035,.18),vec2(-.04,.44),vec2(-.035,.65),.068,.052),.035);
 d=smn(d,finger(p,vec2(.08,.16),vec2(.115,.39),vec2(.14,.58),.064,.049),.035);
 d=smn(d,finger(p,vec2(.18,.08),vec2(.245,.26),vec2(.285,.41),.056,.042),.035);
 d=smn(d,cap2(p,vec2(-.01,-.25),vec2(.02,-.95),.165,.17),.12);
 return d;}
`;
