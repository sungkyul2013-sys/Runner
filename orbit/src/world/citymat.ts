import * as THREE from 'three';
import { U } from '../core/shared';
import { CURVE, LIT, PREC } from '../core/glsl';
/** shared vertex helpers: chunk origin in modelMatrix[3], visible fraction and growth hidden in the unused row */
const VH = PREC + CURVE + /* glsl */ `
uniform float uCamAlt; uniform vec4 uTallP; // tall mode: inner radius, fade
out vec3 vP; out vec3 vR; out vec3 vUV; flat out vec4 vI; flat out vec3 vN; flat out vec2 vK;
#define ORG modelMatrix[3].xyz
#define FRAC modelMatrix[0][3]
#define GROW modelMatrix[1][3]
#define XZS modelMatrix[2][3]
`;
export const BOXV = /* glsl */ `
in vec4 i0; in vec4 i1; in vec4 aK;
void bld(out vec3 p, out vec3 n){
  float style = mod(i1.w,16.), seed = floor(i1.w/16.), s1 = fract(seed*.618034), s2 = fract(seed*.7548777), s3 = fract(seed*.5698403);
  float ang = i1.z/65535.*3.14159265, c = cos(ang), s = sin(ang); vec2 hx = i1.xy/64.; float h = i0.w/16., y = i0.z/8.-64.; float part = aK.x;
  float rank = float(gl_InstanceID)*GROW2; h *= smoothstep(FRAC, FRAC*.9-.02, rank)*GROW; float top = h;
  float pitched = (style<.5||style>10.5) ? 1. : (style>8.5&&style<9.5&&hx.y<34.) ? 1. : 0.;
  float pitch = style<.5 ? mix(.38,.56,s1) : style>10.5 ? .22 : .13, rise = pitched*pitch*hx.y, eave = max(h-rise*.6, h*.55); if (pitched<.5) eave = h;
  float hip = style<.5 && s2<.5 ? 1. : 0., inset = hip*min(hx.y, hx.x*.97), over = pitched*(style<.5 ? .5 : .25), par = pitched>.5 ? 0. : min(.7, h*.12);
  float skirt = XZS > .1 ? 40. : 4.; vec3 q; vec3 nl; vec2 uv; vec2 g = position.xz;
  if (part < .5) { q = vec3(g.x*hx.x, position.y>.5 ? eave : -skirt, g.y*hx.y); nl = aK.y<.5 ? vec3(aK.z,0.,0.) : vec3(0.,0.,aK.z); float hl = aK.y<.5 ? hx.y : hx.x; uv = vec2(aK.w*hl+hl, q.y); vI = vec4(hl*2., h, style, seed); vK = vec2(0., aK.y); }
  else if (part < 1.5) { float rd = step(position.y,1.5); q = vec3(g.x*mix(hx.x-inset+over*(1.-hip), hx.x+over, rd), mix(eave+rise, eave-over*pitch, rd)-par, aK.z*(hx.y+over)*rd); nl = normalize(vec3(0.,hx.y+1e-3,aK.z*rise)); uv = pitched>.5 ? vec2(q.x, length(vec2((1.-rd)*(hx.y+over), (1.-rd)*rise))) : q.xz; vI = vec4(hx.x, h, style, seed); vK = vec2(1.+pitched, hx.y); }
  else if (part < 2.5) { float ap = step(1.5,position.y); q = vec3(aK.z*(ap>.5 ? hx.x-inset : hx.x+over*hip), ap>.5 ? eave+rise-par : eave-over*pitch*hip-par, g.y*(hx.y+over*hip)*(1.-ap)); nl = hip>.5 ? normalize(vec3(aK.z*rise,inset+1e-3,0.)) : vec3(aK.z,0.,0.); uv = hip>.5 ? vec2(q.z, ap*length(vec2(inset,rise))) : vec2(aK.z*-q.z+hx.y, q.y); vI = vec4(hx.y*2., h, style, seed); vK = vec2(hip>.5?2.:0., 0.); if (pitched<.5) q.xz = vec2(0.); }
  else { q = vec3(g.x*(hx.x+over), eave-over*pitch-.03, g.y*(hx.y+over))*vec3(pitched,1.,pitched); nl = vec3(0.,-1.,0.); uv = q.xz; vI = vec4(hx.x,h,style,seed); vK = vec2(3.,0.); }
  vUV = vec3(uv, q.y); n = vec3(nl.x*c-nl.z*s, nl.y, nl.x*s+nl.z*c); vec2 xz = i0.xy*(XZS>.1 ? .125 : .015625); p = ORG + vec3(xz.x+q.x*c-q.z*s, y+q.y, xz.y+q.x*s+q.z*c);
  if (XZS > .1) { float d = length(ORG.xz+xz); float k = smoothstep(uTallP.x-120., uTallP.x+60., d)*smoothstep(uTallP.y, uTallP.y*.92, d); if (k < .02) p = vec3(0.,-9e5,0.); else p.y = ORG.y + y + q.y*k; }
}
`;
export const POLV = /* glsl */ `
in vec4 i0; in vec4 i1;
void bld(out vec3 p, out vec3 n){
  float style = mod(i1.w,16.), seed = floor(i1.w/16.), h = mod(i0.w,32768.)/16., y = i0.z/8.-64.; bool bot = i0.w > 32767.; p = ORG + vec3(i0.x/48.-128., y, i0.y/48.-128.); bool roof = i1.z > 65500.; float an = i1.z/65000.*6.2831853;
  n = roof ? vec3(0.,1.,0.) : vec3(cos(an),0.,sin(an)); vUV = roof ? vec3((i1.xy-8192.)/16., 0.) : vec3(i1.x/32., bot ? -4. : h, 0.); if (roof) p.y -= min(.7,h*.12); else if (bot) p.y -= 4.;
  vI = vec4(roof ? 1e3 : i1.y/32., h, style, seed); vK = vec2(roof?1.:0., i1.y/32.>15.?1.:0.); p.y = mix(ORG.y-20., p.y, GROW);
}
`;
const VMAIN = /* glsl */ `void main(){ vec3 n; bld(vP, n); vN = n; vR = curve(vP, uCamAlt); gl_Position = projectionMatrix*viewMatrix*vec4(vR,1.); }`;
const DMAIN = /* glsl */ `void main(){ vec3 n; bld(vP, n); vN = n; vR = vP; gl_Position = projectionMatrix*viewMatrix*vec4(vP,1.); }`;
export const FACADE = /* glsl */ `
uniform sampler2DArray uFa, uFn;
const vec3 TNT[12] = vec3[12](vec3(1.,.98,.94), vec3(.93,.9,.84), vec3(.8,.78,.76), vec3(1.08,1.07,1.05), vec3(.72,.62,.5), vec3(.5,.5,.53), vec3(.95,.84,.7), vec3(.62,.67,.72), vec3(1.1,1.08,1.02), vec3(.42,.36,.33), vec3(.85,.8,.68), vec3(1.05,1.,.92));
/** what a wall is made of. returns layer, bay width, floor height; ground floor layer (or -1) and height in g */
vec3 kind(float st, float sd, bool lng, float len, float H, out vec2 g, out vec3 tint, out float lit){
  float a = fract(sd*.618034), b = fract(sd*.324718), c = fract(sd*.7548777); g = vec2(-1.,0.); tint = TNT[int(b*11.99)]; lit = .42;
  if (st < .5) return vec3(a<.55?0.:1., 2.7, 2.95);
  if (st < 1.5) return vec3(a<.4?2.:1., 3., 3.1);
  if (st < 2.5) { tint = mix(vec3(1.), tint, .35); if (a<.25) g = vec2(b<.5?12.:13., 3.3); return vec3(c<.75?3.:2., 2.9, 3.); }
  if (st < 3.5) { if (a<.3 && len>9.) g = vec2(b<.4?12.:14., 3.6); return lng ? vec3(c<.5?4.:5., 3., 3.) : vec3(17.,3.,3.); }
  if (st < 4.5) { tint = mix(vec3(1.08,1.07,1.04), tint, .3); return lng ? vec3(6.,3.6,2.9) : vec3(17.,4.,2.9); }
  if (st < 5.5) { g = vec2(b<.5?12.:13., 3.7); lit = .6; if (!lng && a<.5) return vec3(17.,3.,3.4); return vec3(a<.3?7.:a<.62?8.:a<.82?2.:1., 3.1, 3.5); }
  if (st < 6.5) { g = vec2(b<.35?12.:14., 4.); lit = .3; return vec3(a<.5?7.:8., 3.2, 3.65); }
  if (st < 7.5) { g = vec2(14.,5.); tint = mix(vec3(1.),tint,.25); lit = .34; return vec3(a<.6?9.:a<.85?10.:8., a<.6?3.:2.4, 4.); }
  if (st < 8.5) { g = vec2(14.,6.); tint = vec3(1.); lit = .36; return vec3(a<.4?11.:a<.75?9.:10., 3.1, 4.1); }
  if (st < 9.5) { lit = .1; tint = mix(vec3(1.),tint*1.1,.7); return vec3(15.,5.,5.); }
  if (st < 10.5) { lit = .12; tint = mix(vec3(1.),tint,.5); return vec3(16.,4.2,3.7); }
  lit = 0.; return vec3(a<.5?15.:1., 4., 3.);
}
vec3 room(vec2 f, vec2 sz, vec3 rd, vec2 id, float seed, float lit, vec3 lc, float day){
  float h1 = hash12(id+seed), h2 = hash12(id*1.7+seed+9.), D = mix(3.2,6.5,h1); vec3 p = vec3(f*sz,0.), b = vec3(sz,D); rd.z = max(rd.z,.02);
  vec3 t3 = (vec3(rd.x>0.?b.x:0., rd.y>0.?b.y:0., b.z)-p)/(abs(rd)+1e-4)*sign(rd+1e-6); float t = min(abs(t3.x),min(abs(t3.y),t3.z)); vec3 q = p+rd*t; vec3 wall = mix(vec3(.62,.58,.5), vec3(.4,.44,.5), h2), c;
  if (t >= abs(t3.y)-1e-4) c = rd.y>0. ? vec3(.7) : mix(vec3(.24,.15,.08), vec3(.2,.2,.21), step(.5,h1)); else if (t >= t3.z-1e-4) { c = wall; float sh = step(q.y,sz.y*.62)*step(.2,fract(q.x*.7+h1)); c = mix(c, vec3(.16,.12,.09)*(.6+hash12(floor(vec2(q.x*5.,q.y*3.))+id)), sh*step(.35,h2)); } else c = wall*.8;
  float tz = D*(.3+.35*h2), zt = tz/rd.z; vec3 qf = p+rd*zt; if (zt<t && qf.y < .75+h1*.5 && fract(qf.x*.55+h2)>.35) { c = mix(vec3(.12,.1,.09), wall*.5, step(.6,h1)); q = qf; }
  vec3 lp = vec3(sz.x*.5, sz.y-.15, D*.45); float ld = distance(q,lp); vec3 e = c*lc*lit*(1.5/(1.+ld*ld*.35)); if (rd.y>0. && t >= abs(t3.y)-1e-4) e += lc*lit*smoothstep(.55,.35,max(abs(q.x-lp.x)*.8,abs(q.z-lp.z)))*2.2;
  return e + c*day*exp(-q.z*.55);
}
/** full wall surface; fills s, returns nothing hidden */
void wallSurf(inout Surf s, vec3 N, vec2 uvm, float len, float H, float st, float sd, bool lng, vec3 p, vec3 v, float dist){
  vec2 g; vec3 tint; float litp; vec3 k = kind(st, sd, lng, len, H, g, tint, litp); if (H < g.y*1.6) { g.x = -1.; g.y = 0.; }
  float nb = max(1.,floor(len/k.y+.5)), nf = max(1.,floor((H-g.y)/k.z+.5)); bool gr = g.x >= 0. && uvm.y < g.y; float layer = gr ? g.x : k.x; vec2 q = vec2(uvm.x/len*nb, (uvm.y-g.y)/(H-g.y)*nf), sz = vec2(len/nb,(H-g.y)/nf); vec2 off = floor(vec2(hash12(vec2(sd,3.)),hash12(vec2(sd,17.)))*4.);
  if (gr) { nb = max(1.,floor(len/4.+.5)); q = vec2(uvm.x/len*nb, clamp(uvm.y/g.y,.004,.996)); off.y = floor(hash12(vec2(sd,31.))*4.); sz = vec2(len/nb,g.y); litp = .85; tint = vec3(1.); }
  if (uvm.y < 0.) { s.alb = vec3(.25); return; }
  vec2 uv = vec2(q.x+off.x, -(q.y+off.y))*.25, dx = dFdx(q)*.25, dy = dFdy(q)*.25; dx.y = -dx.y; dy.y = -dy.y; vec4 a = textureGrad(uFa, vec3(uv,layer), dx, dy), n4 = textureGrad(uFn, vec3(uv,layer), dx, dy); float glass = smoothstep(.35,.65,a.a); if (dist>500.) glass = a.a;
  vec3 T = normalize(cross(vec3(0.,1.,0.),N)); vec3 nn = vec3(n4.xy*2.-1., 0.)*(1.-glass); nn.z = sqrt(max(.05,1.-dot(nn.xy,nn.xy))); s.n = normalize(T*nn.x+vec3(0.,1.,0.)*nn.y+N*nn.z);
  float vv = vnoise(uvm*vec2(.35,.12)+sd)*.16; s.alb = a.rgb*mix(tint*(1.-vv-.22*smoothstep(1.2,0.,uvm.y)), vec3(1.), glass); s.rough = mix(.86,.05,glass); s.spec = mix(.45,.6,glass); s.ao = n4.z*mix(.5,1.,smoothstep(-2.,16.,uvm.y));
  vec2 id = floor(q)+off; float seed = sd*.37;
  // recessed parts catch a real shadow from the parts in front
  float selfS = 1.; vec3 L = vec3(dot(uSunDir,T), uSunDir.y, dot(uSunDir,N)); if (dist < 260. && L.z > .02) { float h0 = n4.w*2.-1.; vec2 m = L.xy/L.z/sz*.25; for (int i=0;i<3;i++) { float d = i==0?.18:i==1?.45:.95; float hh = textureGrad(uFn, vec3(uv+vec2(m.x,-m.y)*d,layer), dx, dy).w*2.-1.; selfS = min(selfS, 1.-smoothstep(.02,.12,(hh-h0)*1.4-d)); } selfS = mix(1.,selfS,smoothstep(260.,170.,dist)); }
  s.metal = selfS; // borrowed below
  if (glass > .02) {
    float r = hash12(id*1.31+seed), on = step(1.-litp*uNight, r); vec3 lc = mix(vec3(1.,.72,.42), vec3(.82,.92,1.), step(.62,hash12(id+seed*3.))) ; float res = st<4.5?1.:0.; lc *= .55; if (gr) lc *= 1.6;
    vec3 day = ambientCube(N)*.5*(1.-uNight); vec3 in_;
    if (dist < 230.) { vec3 rd = vec3(dot(-v,T), -v.y, dot(-v,-N)); in_ = room(fract(q), sz, normalize(rd), id, seed, on, lc, 1.)*vec3(1.); in_ = in_*mix(day,vec3(1.),on*uNight); float cw = hash12(id+seed+5.)*.62*res, fx = fract(q.x); if (min(fx,1.-fx) < cw*.5) { float fold = .75+.25*sin(fx*sz.x*38.); vec3 cc = mix(vec3(.72,.68,.6),TNT[int(hash12(id+77.)*11.9)],.5)*fold; in_ = cc*(day*.8+lc*on*uNight*.32); } }
    else in_ = vec3(.18)*day + lc*on*uNight*.4;
    float pane = (hash12(id+floor(fract(q)*2.)*7.)-.5); s.n = normalize(s.n+(T*pane+vec3(0.,1.,0.)*(hash12(id+3.)-.5))*(st>6.5?.014:.03)); s.emit += in_*glass*(1.-.35*p5(1.-max(dot(N,v),0.))); s.alb = mix(s.alb, s.alb*.35, glass);
  }
  if (gr && uNight > .01 && q.y > .73 && q.y < .95) s.emit += a.rgb*uNight*.85*step(.25,hash12(id+seed));
}
void roofSurf(inout Surf s, vec3 N, vec3 uvm, float st, float sd, bool pitched, float dist, float edge){
  float a = fract(sd*.618034), b = fract(sd*.324718); float layer = pitched ? (st<.5 && a<.8 ? 20. : 21.) : (b<.3?19.:18.); vec2 uv = pitched ? uvm.xy*vec2(.25,-.25) : (uvm.xy+vec2(floor(a*16.),floor(b*16.)))/16.; vec4 c = texture(uFa,vec3(uv,layer)), n4 = texture(uFn,vec3(uv,layer));
  vec3 t = vec3(1.); if (pitched) { float k = fract(sd*.7548777); t = st<.5 ? (k<.5?vec3(1.):k<.68?vec3(1.7,1.1,.75):k<.8?vec3(.7,.95,1.35):k<.9?vec3(2.2,1.,.6):vec3(1.5,1.45,1.4)) : TNT[int(k*11.99)]*1.15; } else t = mix(vec3(1.),TNT[int(a*11.99)],.45);
  s.alb = c.rgb*t; vec3 T = normalize(cross(vec3(0.,1.,0.),abs(N.y)>.999?vec3(0.,0.,1.):N)); vec3 B = cross(N,T); vec2 nn = n4.xy*2.-1.; s.n = normalize(N+(T*nn.x+B*nn.y)*.9); s.rough = pitched?.72:.92; s.ao = n4.z; if (!pitched) s.ao *= mix(.55,1.,smoothstep(0.,1.6,edge));
}
`;
export const BFRAG = LIT + FACADE + /* glsl */ `
in vec3 vP; in vec3 vR; in vec3 vUV; flat in vec4 vI; flat in vec3 vN; flat in vec2 vK; layout(location=0) out vec4 o;
void main(){
  float dist = length(vP); vec3 v = -vP/dist, N = vN; bool ff = dot(N,v) > 0.; Surf s; s.alb=vec3(.4); s.emit=vec3(0.); s.metal=0.; s.spec=.5; s.ao=1.; s.rough=.9; s.n = ff ? N : -N; float self = 1.;
  if (vK.x < .5) { if (ff) { wallSurf(s, N, vUV.xy, vI.x, vI.y, vI.z, vI.w, vK.y>.5, vP, v, dist); self = s.metal; s.metal = 0.; } else { s.alb = vec3(.36,.35,.33); s.ao = .7; } }
  else if (vK.x < 2.5) { bool pt = vK.x>1.5; float ed = pt ? 9. : vI.x>900. ? 9. : min(vI.x-abs(vUV.x), vK.y-abs(vUV.y)); roofSurf(s, N, vUV, vI.z, vI.w, pt, dist, ed); }
  else { s.alb = vec3(.3,.27,.23); s.ao = .5; }
  if (uWet>0. && s.n.y>.7) { s.alb *= 1.-.35*uWet; s.rough = mix(s.rough,.25,uWet*.7); }
  float sh = sunShadow(vP, N)*self; o = vec4(applyAP(shade(s, vP, v, sh), vR), encD(vR));
}`;
const DFRAG = `precision mediump float; out vec4 o; void main(){ o = vec4(1.); }`;
// ------------------------------------------------------------------ roads
const ROADV = PREC + CURVE + /* glsl */ `
in vec4 aA; in vec4 aB; uniform float uCamAlt; out vec3 vP; out vec3 vR; out vec4 vA; flat out vec4 vB;
void main(){
  vP = modelMatrix[3].xyz+position; vR = curve(vP,uCamAlt); vA = vec4(aA.xy/64., aA.zw/16.); vB = aB; float d = length(vP);
  vec4 c = projectionMatrix*viewMatrix*vec4(vR,1.); float k = .0006+aB.z*.00022+.005*smoothstep(120.,1500.,d); vec4 q = projectionMatrix*viewMatrix*vec4(vR*(1.-k),1.); c.z = q.z/q.w*c.w; gl_Position = c;
}`;
const ROADF = LIT + /* glsl */ `
in vec3 vP; in vec3 vR; in vec4 vA; flat in vec4 vB; layout(location=0) out vec4 o;
const float LT[7] = float[7](4.,4.,4.,2.,2.,2.,1.); const float LO[7] = float[7](2.,2.,2.,2.,1.,1.,1.); const float LW[7] = float[7](3.5,3.4,3.3,3.25,3.1,2.7,4.4);
float ln(float x, float c, float w, float f){ return saturate((w*.5+f*.5-abs(x-c))/f)*min(1.,w/f*1.2); }
float arrow(vec2 p){ float s = max(abs(p.x)-.09, abs(p.y-1.)-1.6); float h = max(abs(p.x)*1.9+(p.y-4.2), -(p.y-2.5)); return min(s,h); }
void main(){
  float dist = length(vP); vec3 v = -vP/dist; vec2 w = vP.xz+uCamW.xz; float kind = vB.x; int code = int(vB.y+.5), c = code & 7; bool link = (code&8)!=0, one = (code&16)!=0, kr = (code&32)!=0, deck = (code&64)!=0;
  vec3 N = normalize(cross(dFdy(vP),dFdx(vP))); if (N.y < 0. && kind < 201.) N = -N; if (dist > 700. && kind < 201.) N = vec3(0.,1.,0.); if (dot(N,v)<0. && kind>200.5) N = -N;
  Surf s; s.metal = 0.; s.emit = vec3(0.); s.spec = .5; s.ao = 1.; s.n = N; float near = smoothstep(260.,40.,dist);
  if (kind < 200.) {
    float ft = fwidth(vA.x)+.004, t = vA.x, d0 = vA.z, d1 = vA.w, along = d0; float lay = c<=1 ? 11. : 6.; vec4 a = texture(uDet,vec3(w*.42,lay)), b = texture(uDet,vec3(w*.021+.3,6.)), n4 = texture(uDet,vec3(w*.42,lay+12.));
    float base = c<=1 ? .058 : c<=4 ? .066 : .088; base *= .86+.28*vnoise(w*.03)+.1*vnoise(w*.27); vec3 al = vec3(base,base*1.0,base*1.03)*mix(vec3(1.),a.rgb*2.,.75*near+.1)*mix(vec3(1.),b.rgb*2.,.8); float pn = vnoise(w*.11+31.); al *= mix(1., .72, smoothstep(.62,.66,pn)*step(2.5,float(c)));   // repair patches
    float nl = one ? LO[c] : LT[c], lw = LW[c], half_ = nl*lw*.5; float m = 0.; vec3 pc = vec3(.62,.62,.6); float open_ = step(0.,d0)*step(0.,d1), dn = min(d0,d1);
    if (kind >= 0. && vA.y > 0. && !(d0 < -8.5 && d1 < -8.5)) {
      float lx = (t+half_)/lw, wt = abs(fract(lx)-.5); al *= mix(1.,.86,smoothstep(.12,.2,wt)*smoothstep(.38,.3,wt)*near); // wheel tracks
      if (c <= 4 && !link) {
        float e = ln(abs(t), half_, .15, ft)*step(.2,dn); m = max(m,e*(c==4?.75:1.));
        float per = c<=1 ? 20. : 10., fs = fwidth(along)+.01, dash = saturate((per*.4-abs(fract(along/per)*per-per*.5)*1.)/fs+.5); if (dn < 28. && c>1) dash = 1.; if (dist>900.) dash = .5;
        if (!one) { float cl = ln(t,0.,.15,ft); if (c<=3) { float yy = kr ? max(ln(t,-.16,.12,ft),ln(t,.16,.12,ft)) : cl; if (yy*open_ > m) { m = yy*open_; pc = kr ? vec3(.62,.36,.03) : c<=2 ? vec3(.62,.6,.56) : vec3(.62,.38,.04); } } else m = max(m,cl*dash*open_); }
        if (nl > (one?1.5:2.5)) { float k = one ? floor(lx+.5) : floor(abs(t)/lw+.5); float tt = one ? t+half_-k*lw : abs(t)-k*lw; if (k > .5 && k < (one?nl:nl*.5)-.5) m = max(m, ln(tt,0.,.13,ft)*dash*open_); }
      } else if (link) m = max(m, ln(abs(t),half_,.15,ft)*open_); else if (c==5 && !kr) m = max(m, ln(abs(t),half_-.1,.12,ft)*.7*step(1.,dn));
      int z = int(kind+.5), z0 = z&7, z1 = (z>>3)&7; float fd = fwidth(along)+.01, side = kr?1.:-1.;
      for (int q=0;q<2;q++) { int zf = q==0?z0:z1; float d = q==0?d0:d1, sd = q==0?-side:side; if ((zf&1)!=0) { float cw = saturate((1.5+fd*.5-abs(d-2.3))/fd)*step(abs(t),half_+.1); m = max(m, cw*saturate((.23-abs(fract(t/.92)-.5))*.92/ft+.5)); }
        if ((zf&4)!=0 || ((zf&1)!=0 && c>=3)) { bool in_ = one ? q==1 : t*sd > .1; if (in_) { m = max(m, ln(d,(zf&1)!=0?5.6:2.,.45,fd)*step(abs(t),half_)); if (c<=3 && nl>2.5 && dist<220.) { float dl = d-9., lc = (floor(t/lw)+.5)*lw; vec2 ap = vec2((t-lc), 4.4-dl); m = max(m, saturate(-arrow(ap)/ft+.5)); } } } }
    }
    float wear = .62+.38*smoothstep(.25,.6,vnoise(w*1.7)*.6+vnoise(w*7.)*.4); m *= mix(1.,wear,near); s.alb = mix(al, pc, saturate(m)); s.rough = mix(mix(.92,clamp(n4.w*.9+.1,.5,1.),near), .62, saturate(m)*.7); vec2 nn = (n4.xy*2.-1.)*near*.8*(1.-saturate(m)*.6); s.n = normalize(N+vec3(nn.x,0.,nn.y)); s.ao = mix(1.,.6+.5*a.a,near*.5); s.spec = .45;
  } else if (kind < 200.5) {
    float lay = kr ? 10. : 7.; vec4 a = texture(uDet,vec3(w*(kr?.5:.42),lay)), n4 = texture(uDet,vec3(w*(kr?.5:.42),lay+12.)); vec3 base = kr ? vec3(.27,.23,.2) : vec3(.33,.315,.295); s.alb = base*mix(vec3(1.),a.rgb*2.,.85)*(.85+.3*vnoise(w*.13)); float kb = smoothstep(.17,.15,vA.x); if (vA.y>0.) s.alb = mix(s.alb, vec3(.42,.41,.39), kb);
    float tl = ln(vA.x, vA.y*.55, .3, fwidth(vA.x)+.004)*step(1.5,vA.y); if (tl>0. && dist<240.) { vec2 g = abs(fract(vec2(vA.x-vA.y*.55,vA.z)*10.)-.5); s.alb = mix(s.alb, vec3(.62,.4,.03)*(.8+.3*step(.3,max(g.x,g.y))), tl*.95); }
    vec2 nn = (n4.xy*2.-1.)*near; s.n = normalize(N+vec3(nn.x,0.,nn.y)); s.rough = .85; s.ao = mix(1.,.65+.45*a.a,near);
  } else { vec4 a = texture(uDet,vec3(vec2(vA.z,vA.x)*.3,8.)); s.alb = (kind<201.5?vec3(.36,.35,.33):vec3(.4,.395,.38))*mix(vec3(1.),a.rgb*2.,.8)*(.72+.4*vnoise(vec2(vA.z*.25,vA.x*2.))); s.rough = .88; s.n = N; }
  if (uWet>0. && N.y>.6) { float pud = smoothstep(.5,.72,vnoise(w*.21)*.6+vnoise(w*.83)*.4)*uWet; s.alb *= mix(1.,.55,uWet); s.rough = mix(s.rough,.32,uWet*.8); s.rough = mix(s.rough,.04,pud); s.n = normalize(mix(s.n,N,max(pud,uWet*.5))); }
  o = vec4(applyAP(shade(s, vP, v, sunShadow(vP,N)), vR), encD(vR));
}`;
const mk = (v: string, f: string, u: Record<string, THREE.IUniform>, side: THREE.Side = THREE.DoubleSide) => new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: v, fragmentShader: f, uniforms: u, side });
export function cityMats() {
  const u = { ...U, uTallP: { value: new THREE.Vector4(0, 16000, 0, 0) } }, vh = VH + '#define GROW2 modelMatrix[1][0]\n';
  return { u, box: mk(vh + BOXV + VMAIN, BFRAG, u), boxD: mk(vh + BOXV + DMAIN, DFRAG, u), pol: mk(vh + POLV + VMAIN, BFRAG, u), polD: mk(vh + POLV + DMAIN, DFRAG, u), road: mk(ROADV, ROADF, u), roadD: mk(PREC + 'void main(){ gl_Position = projectionMatrix*viewMatrix*vec4(modelMatrix[3].xyz+position,1.); }', DFRAG, u) };
}
/** unit building: walls, two roof slopes, two ends, soffit */
export function boxGeo(): { p: Float32Array; k: Float32Array; i: number[] } {
  const p: number[] = [], k: number[] = [], ix: number[] = []; const v = (x: number, y: number, z: number, a: number, b: number, c: number, d: number) => { p.push(x, y, z); k.push(a, b, c, d); return p.length / 3 - 1; };
  const quad = (a: number, b: number, c: number, d: number) => ix.push(a, b, c, a, c, d);
  // walls: u grows to the right seen from outside
  for (const s of [1, -1]) { const a = v(-s, 0, s, 0, 1, s, -1), b = v(s, 0, s, 0, 1, s, 1), c = v(s, 1, s, 0, 1, s, 1), d = v(-s, 1, s, 0, 1, s, -1); quad(a, b, c, d); const e = v(s, 0, s, 0, 0, s, -1), f = v(s, 0, -s, 0, 0, s, 1), g = v(s, 1, -s, 0, 0, s, 1), h = v(s, 1, s, 0, 0, s, -1); quad(e, f, g, h); }
  for (const s of [1, -1]) { const a = v(-s, 1, s, 1, 0, s, 0), b = v(s, 1, s, 1, 0, s, 0), c = v(s, 2, 0, 1, 0, s, 0), d = v(-s, 2, 0, 1, 0, s, 0); quad(a, b, c, d); }
  for (const s of [1, -1]) { const a = v(s, 1, s, 2, 0, s, 0), b = v(s, 1, -s, 2, 0, s, 0), c = v(s, 2, 0, 2, 0, s, 0); ix.push(a, b, c); }
  { const a = v(-1, 0, -1, 3, 0, 0, 0), b = v(1, 0, -1, 3, 0, 0, 0), c = v(1, 0, 1, 3, 0, 0, 0), d = v(-1, 0, 1, 3, 0, 0, 0); quad(a, b, c, d); }
  return { p: new Float32Array(p), k: new Float32Array(k), i: ix };
}
