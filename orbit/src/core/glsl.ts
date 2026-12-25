import { STAGE } from './stage';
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
uniform mat4 uShadowM[4]; uniform vec2 uShadowH;
uniform vec4 uShadowS;         // cascade far distances, texel size
uniform sampler2D uEnv;        // prefiltered sky probe (octahedral, mips by roughness)
uniform sampler2D uLampT;      // night light map around the camera
uniform vec4 uLampP;           // offset xz, 1/size, ground height
uniform sampler2D uOccH, uOccA, uOccB; // city: roof and ground height, directional sky visibility (new, old)
uniform vec4 uOccP, uOccQ; uniform float uOccF, uOccN, uTier;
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
vec3 transmittance(float altKm, float mu){ float dip = sqrt(max(altKm,0.)*2./Rg); return textureLod(uTrans, transUv(clamp(Rg+altKm, Rg+.0005, Rt-.001), mu), 0.).rgb*smoothstep(-dip-.017,-dip+.004,mu); }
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
  if (d > uShadowS.z) return 1.; float tilt = 1.7-saturate(dot(n,uSunDir));
  if (uShadowH.x > .5) { vec4 q = uShadowM[3]*vec4(p+n*(uShadowH.y*1.3+.006)*tilt,1.); vec2 e = abs(q.xy-.75); if (max(e.x,e.y) < .246 && q.z > 0. && q.z < 1.) return shPCF(q.xyz, uShadowS.w*1.7); }
  int c = d < uShadowS.x ? 0 : d < uShadowS.y ? 1 : 2;
  float bias = uShadowS.w*(c==0 ? 105. : c==1 ? 420. : 1700.);
  vec4 q = uShadowM[c]*vec4(p+n*bias*tilt,1.);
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
vec3 lamps(vec3 p, vec3 n){ // light pools below the street lamps, plus what the lit street throws back on the walls above
  if (uNight < .02) return vec3(0.);
  vec2 uv = (p.xz+uLampP.xy)*uLampP.z+.5, e = abs(uv-.5); float h = p.y+uCamAlt-uLampP.w, in_ = smoothstep(.5,.42,max(e.x,e.y)); vec3 all = textureLod(uLampT, vec2(.5), 9.).rgb;
  vec4 t0 = textureLod(uLampT, uv, 0.); vec3 d = t0.rgb*smoothstep(17.,5.,h)*smoothstep(-30.,-6.,h)*in_*(.42+.58*n.y), g = mix(all, textureLod(uLampT, uv, 4.6).rgb, in_);
#ifndef MACHINE
  d += vec3(1.,.028,.014)*t0.a*in_*smoothstep(7.,2.,h)*smoothstep(-9.,-4.,h)*max(n.y,0.);
#endif
  return (d + g*(.3*exp(-max(h,0.)/34.)+.034)*(.8-.35*n.y) + all*.026*(.6+.4*n.y))*uNight;
}
vec4 occTap(sampler2D t, vec4 P, vec3 p, float w){
  vec2 uv = (p.xz+P.xy)*P.z+.5, e = abs(uv-.5); float k = smoothstep(.49,.43,max(e.x,e.y)); if (k <= 0.) return vec4(0.,.5,0.,1.);
  uv = clamp(uv, .5/uOccN, 1.-.5/uOccN); float a = floor(w), b = min(a+1.,7.); vec2 q = vec2(.25,.5);
  vec4 o = mix(textureLod(t,(uv+vec2(mod(a,4.),floor(a*.25)))*q,0.), textureLod(t,(uv+vec2(mod(b,4.),floor(b*.25)))*q,0.), w-a); o.xyz = o.xyz*2.-1.; return mix(vec4(0.,.5,0.,1.), o, k);
}
/** xyz: mean open direction, w: open share of the sky */
vec4 skyOcc(vec3 p){
  float g = textureLod(uOccH, (p.xz+uOccP.xy)*uOccP.z+.5, 0.).g+uOccP.w, w = clamp(log2(max(p.y+uCamAlt-g-.6,0.)/1.2+1.)/.97, 0., 7.); vec4 o = occTap(uOccA, uOccP, p, w); if (uOccF < 1.) o = mix(occTap(uOccB, uOccQ, p, w), o, uOccF); return o;
}
struct Surf { vec3 alb; vec3 n; float rough; float metal; float ao; vec3 emit; float spec; };
vec4 gRefl = vec4(0.); vec3 gN = vec3(0.,1.,0.);
vec3 bounce(vec3 sunC, float V, float cl){ return mix(vec3(.25,.235,.21), vec3(.11,.11,.085), smoothstep(.72,1.,V))*(sunC*max(uSunDir.y,0.)*cl*mix(.10,.8,V*V)/PI+ambientCube(vec3(0.,1.,0.))*V); }
/** the block across the street as seen in a pane: walks the city height map along r */
vec4 cityHit(vec3 p, vec3 r, vec3 sunC, float cl){
  float t = 3., b = uOccP.w; vec3 q; vec2 uv; float h, k = 0.; float tp = 0.;
  for (int i=0;i<11;i++) { q = p+r*t; uv = (q.xz+uOccP.xy)*uOccP.z+.5; if (max(abs(uv.x-.5),abs(uv.y-.5)) > .5) break; h = textureLod(uOccH,uv,0.).r+b-uCamAlt; if (q.y < h) { k = 1.; break; } tp = t; t = t*1.42+2.; }
  if (k < .5) return vec4(0.); for (int i=0;i<3;i++) { float m = (tp+t)*.5; q = p+r*m; uv = (q.xz+uOccP.xy)*uOccP.z+.5; h = textureLod(uOccH,uv,0.).r+b-uCamAlt; if (q.y < h) t = m; else tp = m; } q = p+r*t;
  vec2 id = floor((q.xz+uCamW.xz)/18.); float s = fract(sin(dot(id,vec2(12.9898,78.233)))*43758.5453); vec3 al = mix(vec3(.2,.19,.18), vec3(.46,.43,.38), s); vec3 n = -normalize(vec3(r.x,0.,r.z)+1e-5); float y = q.y+uCamAlt; vec2 f = vec2(fract((abs(r.x)>abs(r.z)?q.z+uCamW.z:q.x+uCamW.x)/3.2), fract(y/3.4)); vec2 fw = vec2(t*.0025+.02); float win = smoothstep(.2-fw.x,.2+fw.x,f.x)*smoothstep(.86+fw.x,.86-fw.x,f.x)*smoothstep(.28-fw.y,.28+fw.y,f.y)*smoothstep(.8+fw.y,.8-fw.y,f.y)*smoothstep(160.,60.,t); al *= mix(1.,.38,win);
  vec3 c = al*(sunC*max(dot(n,uSunDir),0.)*cl*.62/PI+ambientCube(n)*.62)+win*vec3(1.,.74,.45)*.22*uNight*step(.55,fract(s*7.+floor(y/3.4)*.37+floor(f.x+s*9.)*.61)); return vec4(c, 1.);
}
#ifdef MACHINE
/** The player's machine inside a tunnel. uCv: direction of the road, way of the eye off its middle line, height of the road; uCw: where along it the eye is, half width, height of the vault, how dark it is outside the lamps' reach */
float hash12(vec2 p); float vnoise(vec2 p);
` + STAGE + /* glsl */ `
float gCv = 0.;
vec3 cvAmb(vec3 n, vec3 p){ if (uCk > .5) return stAmb(n,p); float al = dot(p.xz,uCv.xy)+uCw.x; return vec3(1.,.95,.87)*(.5+.26*n.y-.16*max(n.y+.25,0.)*cos(al*1.256637)); }
vec3 cvEnv(vec3 r, float ro, vec3 p){
  if (uCk > .5) return stEnv(r,ro,p);
  vec2 R = vec2(-uCv.y,uCv.x); float la = dot(p.xz,R)+uCv.z, lr = dot(r.xz,R), al = dot(p.xz,uCv.xy)+uCw.x, ar = dot(r.xz,uCv.xy), y = p.y-uCv.w, W = uCw.y, H = uCw.z*.93;
  float tc = r.y > 1e-3 ? max(H-y,.1)/r.y : r.y < -1e-3 ? max(y,0.)/-r.y : 1e3, tw = abs(lr) > 1e-3 ? max(((lr>0.?W:-W)-la)/lr,0.) : 1e3, t = min(min(tc,tw),80.);
  if (tc < tw) { if (r.y < 0.) return vec3(.055); float x = abs(la+lr*t)-.72*W, z = abs(fract((al+ar*t)*.2)-.5)*5., b = .03+ro*ro*t*.8+t*.004; float k = smoothstep(.17+b,max(.17-b,0.),abs(x))*mix(smoothstep(.72+b,max(.72-b,0.),z), .29, smoothstep(.8,2.4,b))*.17/(.17+b*.55); return vec3(.13)+vec3(1.,.95,.87)*9.*k*smoothstep(80.,45.,t); }
  float h = y+r.y*t; return h < uCw.z*.5 ? vec3(.40,.40,.385)*mix(.5,1.,smoothstep(.1,1.6,h)) : vec3(.15); }
#endif
/** full opaque shading: sun + sky. v towards the camera, p camera-relative */
vec3 shade(Surf s, vec3 p, vec3 v, float shadow){
  float nl = dot(s.n,uSunDir), nv = max(dot(s.n,v),1e-3); vec3 h = normalize(v+uSunDir);
  vec2 m = sunMask(p); float sh = shadow*m.x*m.y;
#ifdef MACHINE
  sh *= 1.-gCv;
#endif

  vec3 sunC = uSunE*transmittance((uCamAlt+p.y)*.001, uSunDir.y);
  vec3 f0 = mix(vec3(.08*s.spec), s.alb, s.metal), diff = s.alb*(1.-s.metal);
  float a = max(s.rough*s.rough,.002), vh = saturate(dot(v,h));
  vec3 F = F_Schlick(f0,vh);
  vec3 col = vec3(0.);
  if (nl > 0. && sh > 0.) col += (diff*(1.-F)/PI + F*min(D_GGX(saturate(dot(s.n,h)),a)*V_Smith(nv,nl,a), 60.))*nl*sunC*sh;
  vec4 oc = skyOcc(p+gN*1.4); float vis = saturate(.5*oc.w+dot(oc.xyz,s.n)); vec3 r = reflect(-v,s.n), lb = bounce(sunC, oc.w, m.y);
  vec3 amb = ambientCube(normalize(vec3(s.n.x,abs(s.n.y)+.6,s.n.z))); amb = mix(amb, vec3(dot(amb,vec3(.3,.55,.15)))*vec3(1.05,1.,.93), .62)*vis + lb*(1.-vis);
  float ro = saturate(pow(nv+s.ao, exp2(-16.*s.rough-1.))-1.+s.ao);
  vec3 envc = mix(lb, envMap(r, s.rough)*mix(1., .35+.65*m.y, .5), smoothstep(.1,.48,.5*oc.w+dot(oc.xyz,r))); envc = mix(envc, gRefl.rgb, gRefl.a);
#ifdef MACHINE
  if (gCv > 0.) { amb = mix(amb, cvAmb(s.n,p), gCv); envc = mix(envc, cvEnv(r,s.rough,p), gCv); }
#endif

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
