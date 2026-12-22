/** Shared GLSL. Everything is camera-relative: the camera sits at the origin, world offsets arrive as uniforms. */
export const PREC = /* glsl */ `
precision highp float; precision highp int; precision highp sampler2D; precision highp sampler3D; precision highp sampler2DArray; precision highp sampler2DShadow; precision highp usampler2D;
#define PI 3.14159265359
#define saturate(x) clamp(x,0.,1.)
/** distance packed into the alpha of the HDR target; clouds and blur read it back */
float encD(vec3 p){ return min(log2(1.+length(p))*.05,.97); }
`;

/** Planet constants in km */
export const ATMO_CONST = /* glsl */ `
const float Rg = 6360.0; const float Rt = 6460.0;
`;

/** Uniforms every lit material receives (see core/shared.ts) */
export const COMMON_U = /* glsl */ `
uniform vec3 uSunDir;          // towards the sun (or moon at night)
uniform vec3 uSunE;            // top-of-atmosphere illuminance of the key light
uniform vec3 uCamW;            // world camera position modulo 4096 m (x,z), true height in y
uniform float uCamAlt;         // metres above sea level
uniform float uTime;
uniform float uNight;          // 0 day .. 1 night
uniform float uWet;            // 0 dry .. 1 soaked
uniform sampler2D uTrans;      // transmittance LUT
uniform sampler2D uSkyView;    // sky-view LUT
uniform sampler2D uAmbient;    // 6x1 ambient cube
uniform sampler2D uAP;         // aerial perspective atlas 8x4 of 32x32
uniform vec4 uAPp;             // far distance (m), near offset (m), intensity, unused
uniform mat3 uViewR;           // world -> view rotation
uniform vec2 uProjT;           // tan(fov/2)*aspect, tan(fov/2)
uniform sampler2D uSunMask;    // terrain + cloud shadow around the camera
uniform vec4 uSunMaskP;        // offset xz, 1/size, layer height
uniform sampler2DShadow uShadow;
uniform mat4 uShadowM[3];
uniform vec4 uShadowS;         // cascade far distances, texel size
uniform sampler2D uEnv;        // prefiltered sky probe (octahedral, mips by roughness)
uniform sampler2D uLampT;      // night light map around the camera
uniform vec4 uLampP;           // offset xz, 1/size, ground height
uniform sampler2DArray uDet;   // ground detail: colour ratio + height, then normal, ao, roughness at +12
`;

export const CURVE = /* glsl */ `
/** flat map -> planet: p is camera-relative (m) */
vec3 curve(vec3 p, float camAlt){
  float d2 = dot(p.xz,p.xz);
  if (d2 < 4.0e8) { p.y -= d2*7.8616e-8; return p; }
  const float R = 6360000.0;
  float d = sqrt(d2), th = d/R, h = camAlt + p.y, s = sin(th*.5);
  return vec3(p.x*((R+h)*sin(th)/d), p.y - 2.0*(R+h)*s*s, p.z*((R+h)*sin(th)/d));
}
`;

export const ATMO = ATMO_CONST + /* glsl */ `
vec2 transUv(float r, float mu){
  float H = sqrt(Rt*Rt-Rg*Rg), rho = sqrt(max(0.,r*r-Rg*Rg));
  float d = max(0., -r*mu + sqrt(max(0., r*r*(mu*mu-1.)+Rt*Rt)));
  float dmin = Rt-r, dmax = rho+H;
  return vec2((d-dmin)/(dmax-dmin), rho/H);
}
vec3 transmittance(float altKm, float mu){ return textureLod(uTrans, transUv(clamp(Rg+altKm, Rg+.0005, Rt-.001), mu), 0.).rgb; }
/** sky-view LUT lookup for a world direction */
vec2 skyUv(vec3 d, float altKm, vec3 sun){
  float vh = Rg+max(altKm,.0005), beta = acos(clamp(sqrt(vh*vh-Rg*Rg)/vh,-1.,1.)), zh = PI-beta;
  float ang = acos(clamp(d.y,-1.,1.)), v;
  if (ang < zh) { float c = 1.-ang/zh; v = (1.-sqrt(max(0.,c)))*.5; } else { float c = (ang-zh)/beta; v = sqrt(max(0.,c))*.5+.5; }
  vec2 a = normalize(d.xz+vec2(1e-6,0.)), b = normalize(sun.xz+vec2(1e-6,0.));
  float u = sqrt(saturate(-dot(a,b)*.5+.5));
  return vec2((u*191.+.5)/192., (clamp(v,0.,1.)*107.+.5)/108.);
}
vec3 skyLut(vec3 d){ return textureLod(uSkyView, skyUv(d, min(uCamAlt*.001, 60.), uSunDir), 0.).rgb; }
`;

/** Aerial perspective from the atlas. p camera-relative metres (already curved) */
export const AP = /* glsl */ `
vec4 aerial(vec3 p){
  vec3 v = uViewR*p; float dist = max(length(p)-uAPp.y, 0.);
  float w = sqrt(saturate(dist/uAPp.x))*32.; float fade = 1.;
  if (w < .5) { fade = w*2.; w = .5; }
  w -= .5; float s0 = floor(w), f = w-s0; float s1 = min(s0+1.,31.); s0 = min(s0,31.);
  vec2 q = clamp(v.xy/(max(-v.z,1e-3)*uProjT)*.5+.5, 0., 1.);
  vec2 c = (q*31.+.5)/vec2(256.,128.);
  vec4 a = textureLod(uAP, c+vec2(mod(s0,8.)*.125, floor(s0*.125)*.25), 0.);
  vec4 b = textureLod(uAP, c+vec2(mod(s1,8.)*.125, floor(s1*.125)*.25), 0.);
  vec4 r = mix(a,b,f); r.rgb *= fade; r.a = mix(1., r.a, fade); return r;
}
vec3 applyAP(vec3 c, vec3 p){ vec4 a = aerial(p); return c*a.a + a.rgb; }
`;

export const SHADOW = /* glsl */ `
float shTap(vec3 q){ return textureLod(uShadow, q, 0.); }
float shPCF(vec3 q, float t){
  float s = shTap(q);
  s += shTap(q+vec3(-.94,-.4,0.)*t)+shTap(q+vec3(.95,-.77,0.)*t)+shTap(q+vec3(-.1,.93,0.)*t)+shTap(q+vec3(.35,-.3,0.)*t*1.9)+shTap(q+vec3(-.8,.9,0.)*t*1.4);
  return s/6.;
}
/** cascaded sun shadow, p camera-relative metres */
float sunShadow(vec3 p, vec3 n){
  float d = length(p);
  if (d > uShadowS.z) return 1.;
  int c = d < uShadowS.x ? 0 : d < uShadowS.y ? 1 : 2;
  float bias = c==0 ? .02 : c==1 ? .09 : .4;
  vec4 q = uShadowM[c]*vec4(p+n*bias*(1.6-saturate(dot(n,uSunDir))),1.);
  float s = shPCF(q.xyz, uShadowS.w*(c==0?1.35:1.));
  return mix(s, 1., smoothstep(uShadowS.z*.82, uShadowS.z, d));
}
/** mountains and clouds between here and the sun: x terrain, y clouds. The map stores the shadow ceiling height and the cloud shadow at sea level */
vec2 sunMask(vec3 p){
  float alt = uCamAlt+p.y; vec2 uv = (p.xz+uSunMaskP.xy)*uSunMaskP.z+.5, e = abs(uv-.5); float S = textureLod(uSunMask, uv, 0.).x;
  vec2 uc = uv-uSunDir.xz*(alt/max(uSunDir.y,.09))*uSunMaskP.z; float c = mix(textureLod(uSunMask, uc, 0.).y, 1., smoothstep(1400.,3200.,alt));
  vec2 m = vec2(smoothstep(S-14., S+22., alt+6.), c); return mix(m, vec2(1.,.9), smoothstep(.44,.5,max(e.x,e.y)));
}
`;

export const LIGHT = /* glsl */ `
vec3 ambientCube(vec3 n){
  vec3 n2 = n*n; ivec3 s = ivec3(n.x<0.?1:0, n.y<0.?3:2, n.z<0.?5:4);
  return texelFetch(uAmbient, ivec2(s.x,0),0).rgb*n2.x + texelFetch(uAmbient, ivec2(s.y,0),0).rgb*n2.y + texelFetch(uAmbient, ivec2(s.z,0),0).rgb*n2.z;
}
vec2 octEnc(vec3 n){ n /= abs(n.x)+abs(n.y)+abs(n.z); vec2 o = n.y>=0. ? n.xz : (1.-abs(n.zx))*vec2(n.x>=0.?1.:-1., n.z>=0.?1.:-1.); return o*.5+.5; }
vec3 envMap(vec3 r, float rough){ return textureLod(uEnv, octEnc(r)*(126./128.)+1./128., rough*5.).rgb; }
float D_GGX(float nh, float a){ float a2=a*a, d=nh*nh*(a2-1.)+1.; return a2/(PI*d*d+1e-7); }
float V_Smith(float nv, float nl, float a){ float a2=a*a; return .5/(nl*sqrt(nv*nv*(1.-a2)+a2)+nv*sqrt(nl*nl*(1.-a2)+a2)+1e-5); }
float p5(float x){ x=saturate(x); float y=x*x; return y*y*x; }
vec3 F_Schlick(vec3 f0, float vh){ return f0+(1.-f0)*p5(1.-vh); }
vec3 envBRDF(vec3 f0, float rough, float nv){
  vec4 r = rough*vec4(-1.,-.0275,-.572,.022)+vec4(1.,.0425,1.04,-.04); float a = min(r.x*r.x, exp2(-9.28*nv))*r.x+r.y;
  vec2 ab = vec2(-1.04,1.04)*a+r.zw; return f0*ab.x+ab.y*saturate(50.*f0.g);
}
/** street lights, headlights, floodlights. y is metres above sea level */
vec3 lamps(vec3 p, vec3 n){
  if (uNight < .02) return vec3(0.);
  vec2 uv = (p.xz+uLampP.xy)*uLampP.z+.5, e = abs(uv-.5); float h = p.y+uCamAlt-uLampP.w; float k = smoothstep(17.,5.,h)*smoothstep(-30.,-6.,h)*smoothstep(.5,.44,max(e.x,e.y));
  return textureLod(uLampT, uv, 0.).rgb*k*(.42+.58*n.y)*uNight;
}
struct Surf { vec3 alb; vec3 n; float rough; float metal; float ao; vec3 emit; float spec; };
/** full opaque shading: sun + sky. v towards the camera, p camera-relative */
vec3 shade(Surf s, vec3 p, vec3 v, float shadow){
  float nl = dot(s.n,uSunDir), nv = max(dot(s.n,v),1e-3); vec3 h = normalize(v+uSunDir);
  vec2 m = sunMask(p); float sh = shadow*m.x*m.y;
  vec3 sunC = uSunE*transmittance((uCamAlt+p.y)*.001, uSunDir.y);
  vec3 f0 = mix(vec3(.08*s.spec), s.alb, s.metal), diff = s.alb*(1.-s.metal);
  float a = max(s.rough*s.rough,.002), vh = saturate(dot(v,h));
  vec3 F = F_Schlick(f0,vh);
  vec3 col = vec3(0.);
  if (nl > 0. && sh > 0.) col += (diff*(1.-F)/PI + F*min(D_GGX(saturate(dot(s.n,h)),a)*V_Smith(nv,nl,a), 60.))*nl*sunC*sh;
  vec3 amb = ambientCube(s.n), r = reflect(-v,s.n);
  amb = mix(amb, vec3(dot(amb,vec3(.3,.55,.15)))*vec3(1.03,1.,.95), .38) + sunC*max(uSunDir.y,0.)*m.y*.026*(1.-.35*s.n.y); // light bounced off streets and walls
  float ro = saturate(pow(nv+s.ao, exp2(-16.*s.rough-1.))-1.+s.ao);
  vec3 envc = envMap(r, s.rough)*mix(1., .35+.65*m.y, .5);
  vec3 lm = lamps(p, s.n);
  col += (diff*(amb+lm)*s.ao + (envc+lm*.18*s.rough)*envBRDF(f0,s.rough,nv)*ro);
  return col + s.emit;
}
`;

export const NOISE = /* glsl */ `
float hash12(vec2 p){ vec3 p3 = fract(vec3(p.xyx)*.1031); p3 += dot(p3,p3.yzx+33.33); return fract((p3.x+p3.y)*p3.z); }
vec2 hash22(vec2 p){ vec3 p3 = fract(vec3(p.xyx)*vec3(.1031,.1030,.0973)); p3 += dot(p3,p3.yzx+33.33); return fract((p3.xx+p3.yz)*p3.zy); }
float hash13(vec3 p3){ p3 = fract(p3*.1031); p3 += dot(p3,p3.zyx+31.32); return fract((p3.x+p3.y)*p3.z); }
float vnoise(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); return mix(mix(hash12(i),hash12(i+vec2(1,0)),f.x),mix(hash12(i+vec2(0,1)),hash12(i+vec2(1,1)),f.x),f.y); }
`;

/** everything a lit fragment shader needs */
export const LIT = PREC + COMMON_U + ATMO + AP + SHADOW + LIGHT + NOISE;
