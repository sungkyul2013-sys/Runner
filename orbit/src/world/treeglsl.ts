import { LIT } from '../core/glsl';
/** Shader pieces shared by the planted trees and the far forest. */
export const HEMI = /* glsl */ `
vec2 hemiEnc(vec3 d){ d.y = max(d.y,0.); d /= abs(d.x)+d.y+abs(d.z); return vec2(d.x+d.z, d.x-d.z)*.5+.5; }
vec3 hemiDec(vec2 u){ u = u*2.-1.; vec2 p = vec2(u.x+u.y, u.x-u.y)*.5; return normalize(vec3(p.x, 1.-abs(p.x)-abs(p.y)+1e-4, p.y)); }
void hemiBasis(vec3 d, out vec3 r, out vec3 u){ r = d.y > .999 ? vec3(1.,0.,0.) : normalize(cross(vec3(0.,1.,0.),d)); u = cross(d,r); }
vec3 rotY(vec3 q, float a){ float c = cos(a), s = sin(a); return vec3(q.x*c+q.z*s, q.y, -q.x*s+q.z*c); }`;
export const LEAF = LIT + /* glsl */ `
vec3 leafLight(vec3 alb, vec3 n, vec3 p, vec3 v, float ao, float sh, float thru, float rough){
  vec2 m = sunMask(p); sh *= m.x*m.y; vec3 sunC = uSunE*transmittance((uCamAlt+p.y)*.001, uSunDir.y); float nl = dot(n,uSunDir);
  float front = saturate((nl+.3)/1.3), back = saturate(-nl*.8+.25)*thru*pow(saturate(dot(-v,uSunDir)*.5+.62),2.); vec3 h = normalize(v+uSunDir); float a = rough*rough, nv = max(dot(n,v),.05);
  vec3 c = alb/PI*sunC*sh*(front*mix(1.,ao,.55)) + alb*vec3(1.35,1.2,.5)/PI*sunC*sh*back*1.15 + vec3(.04)*sunC*sh*min(D_GGX(saturate(dot(n,h)),a)*V_Smith(nv,max(nl,.05),a),6.)*saturate(nl)*thru*.6;
  vec4 oc = skyOcc(p+vec3(0.,1.5,0.)); float vis = saturate(.5*oc.w+dot(oc.xyz,n)); vec3 lb = bounce(sunC, oc.w, m.y); vec3 amb = ambientCube(normalize(vec3(n.x,abs(n.y)*.7+.5,n.z)))*vis+lb*(1.-vis)*.8; vec3 am2 = ambientCube(vec3(0.,1.,0.))*vis*.28*thru; amb = mix(amb, vec3(dot(amb,vec3(.3,.55,.15))), .35);
  return c + alb*(amb*ao+am2*ao*ao+lamps(p,n)*vec3(.34,.36,.4)*(.5+.5*ao));
}`;
export const DITH = `float ign(vec2 p){ return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715)))); }
void fade(float f){ float d = ign(floor(gl_FragCoord.xy)); if (f >= 0. ? d > f : d < -f) discard; }`;
export const N6 = 6;
export const ATLAS = /* glsl */ `
uniform sampler2D uPc, uPn; uniform vec4 uTint[8]; uniform vec3 uTinB[8]; uniform float uA2; in vec2 vU; flat in vec2 vO; in vec2 vL;
vec4 pick(sampler2D t, float lod){ vec2 u = clamp(vU,.012,.988); return textureLod(t, (vO+u)/vec2(${4 * N6}.,${2 * N6}.), lod); }
float lodOf(sampler2D t){ vec2 s = vec2(textureSize(t,0))/vec2(${4 * N6}.,${2 * N6}.), a = dFdx(vU)*s, b = dFdy(vU)*s; return clamp(.5*log2(max(dot(a,a),dot(b,b)))-.35,0.,3.2); }`;
