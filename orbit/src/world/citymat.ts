import * as THREE from 'three';
import { U, tier } from '../core/shared';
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
uniform sampler2DArray uFa, uFn; uniform vec3 uFw[28]; uniform float uKr; // photographic skins (rgb, glass), relief (nx, ny, roughness, height), mean wall colour
const vec3 TNT[12] = vec3[12](vec3(1.,.98,.94), vec3(.93,.9,.84), vec3(.8,.78,.76), vec3(1.08,1.07,1.05), vec3(.72,.62,.5), vec3(.5,.5,.53), vec3(.95,.84,.7), vec3(.62,.67,.72), vec3(1.1,1.08,1.02), vec3(.42,.36,.33), vec3(.85,.8,.68), vec3(1.05,1.,.92));
const vec2 FD[28] = vec2[28](vec2(2.7,2.95), vec2(2.7,2.95), vec2(3.,3.1), vec2(2.7,2.95), vec2(2.9,3.), vec2(3.,3.), vec2(3.,3.), vec2(3.1,3.), vec2(3.6,2.9), vec2(3.2,3.65), vec2(3.,3.6), vec2(3.,3.5), vec2(3.6,3.8), vec2(3.2,3.4), vec2(3.,4.), vec2(2.4,4.), vec2(3.,4.), vec2(3.2,4.2), vec2(3.,3.), vec2(3.,3.), vec2(5.,5.), vec2(4.2,3.7), vec2(4.,3.6), vec2(4.,3.6), vec2(4.,3.6), vec2(4.,3.6), vec2(4.,4.), vec2(3.2,3.5));
/** what a wall is made of: upper skin; street level skin (or -1) and its height in g */
float kind(float st, float sd, bool lng, float len, float H, out vec2 g, out vec3 tint, out float lit){
  float a = fract(sd*.618034), b = fract(sd*.324718), c = fract(sd*.7548777); g = vec2(-1.,0.); tint = mix(vec3(1.), TNT[int(b*11.99)], .5); lit = .42; float shop = uKr > .5 ? 25. : 22.+floor(fract(b*7.3)*2.999);
  if (st < .5) return a<.4?0.:a<.72?1.:a<.86?3.:2.;
  if (st < 1.5) return a<.45?2.:a<.7?3.:1.;
  if (st < 2.5) { tint = mix(vec3(1.),tint,.6); if (a<.3) g = vec2(shop,3.4); return c<.72?4.:c<.86?1.:2.; }
  if (st < 3.5) { if (a<.3 && len>9.) g = vec2(b<.65?shop:26.,3.7); return lng ? (c<.34?5.:c<.68?6.:7.) : (c<.6?19.:18.); }
  if (st < 4.5) { tint = mix(vec3(1.05,1.04,1.02),tint,.3); return lng ? 8. : 18.; }
  if (st < 5.5) { g = vec2(shop,3.7); lit = .6; if (!lng && a<.4) return c<.5?18.:19.; return uKr > .5 && a<.7 ? 27. : a<.4?13.:a<.55?11.:a<.72?9.:a<.88?10.:12.; }
  if (st < 6.5) { g = vec2(b<.4?shop:26.,4.); lit = .34; return a<.28?9.:a<.52?10.:a<.76?11.:12.; }
  if (st < 7.5) { g = vec2(26.,5.); tint = mix(vec3(1.),tint,.5); lit = .36; return a<.4?14.:a<.65?15.:a<.85?16.:12.; }
  if (st < 8.5) { g = vec2(26.,6.); tint = vec3(1.); lit = .38; return a<.38?17.:a<.64?14.:a<.84?15.:16.; }
  if (st < 9.5) { lit = .1; return 20.; }
  if (st < 10.5) { lit = .12; return 21.; }
  lit = 0.; return a<.5?20.:1.;
}
vec3 room(vec2 f, vec2 sz, vec3 rd, vec2 id, float seed, float lit, vec3 lc, vec3 day){
  float h1 = hash12(id+seed), h2 = hash12(id*1.7+seed+9.), D = mix(3.2,6.5,h1); vec3 p = vec3(f*sz,0.), b = vec3(sz,D); rd.z = max(rd.z,.02);
  vec3 t3 = (vec3(rd.x>0.?b.x:0., rd.y>0.?b.y:0., b.z)-p)/(abs(rd)+1e-4)*sign(rd+1e-6); float t = min(abs(t3.x),min(abs(t3.y),t3.z)); vec3 q = p+rd*t; vec3 wall = mix(vec3(.62,.58,.5), vec3(.4,.44,.5), h2), c;
  if (t >= abs(t3.y)-1e-4) c = rd.y>0. ? vec3(.7) : mix(vec3(.24,.15,.08), vec3(.2,.2,.21), step(.5,h1)); else if (t >= t3.z-1e-4) { c = wall; float sh = step(q.y,sz.y*.62)*step(.2,fract(q.x*.7+h1)); c = mix(c, vec3(.16,.12,.09)*(.6+hash12(floor(vec2(q.x*5.,q.y*3.))+id)), sh*step(.35,h2)); } else c = wall*.8;
  float tz = D*(.3+.35*h2), zt = tz/rd.z; vec3 qf = p+rd*zt; if (zt<t && qf.y < .75+h1*.5 && fract(qf.x*.55+h2)>.35) { c = mix(vec3(.12,.1,.09), wall*.5, step(.6,h1)); q = qf; }
  vec3 lp = vec3(sz.x*.5, sz.y-.15, D*.45); float ld = distance(q,lp); vec3 e = c*lc*lit*(1.5/(1.+ld*ld*.35)); if (rd.y>0. && t >= abs(t3.y)-1e-4) e += lc*lit*smoothstep(.55,.35,max(abs(q.x-lp.x)*.8,abs(q.z-lp.z)))*2.2;
  return e + c*day*exp(-q.z*.55);
}
float gGlass = 0.; vec2 wOff; float wSeed, wPerm, wLay;
/** cell (bay, floor) to texture: every four bays pick one of the four photographed floors, so towers never repeat */
vec3 cellUV(vec2 q){ float f = floor(q.y), r = wPerm > .5 ? floor(hash12(vec2(floor((q.x+wOff.x)*.25)*7.31+wSeed, f*3.17+wSeed*.7))*4.) : mod(f+wOff.y,4.); return vec3((q.x+wOff.x)*.25, 1.-(clamp(fract(q.y),.002,.998)+r)*.25, wLay); }
float relief(vec2 q, float l){ return (textureLod(uFn,cellUV(q),l).w*2.-1.)*1.4; }
void wallSurf(inout Surf s, vec3 N, vec2 uvm, float len, float H, float st, float sd, bool lng, vec3 p, vec3 v, float dist){
  vec2 g; vec3 tint; float litp; float lay = kind(st, sd, lng, len, H, g, tint, litp); if (H < g.y*1.6) g = vec2(-1.,0.); vec2 k = FD[int(lay)]; bool flat_ = st > .6 && st < 8.6; float pa = flat_ ? min(H*.06,1.05) : 0.;
  float nb = max(1.,floor(len/k.x+.5)), nf = max(1.,floor((H-g.y-pa)/k.y+.5)); bool gr = g.x >= 0. && uvm.y < g.y; vec2 q = vec2(uvm.x/len*nb, (uvm.y-g.y)/(H-g.y-pa)*nf), sz = vec2(len/nb,(H-g.y-pa)/nf);
  wOff = floor(vec2(hash12(vec2(sd,3.)),hash12(vec2(sd,17.)))*4.); wSeed = mod(sd,911.); wPerm = nf > 4. ? 1. : 0.; wLay = lay;
  if (gr) { nb = max(1.,floor(len/4.+.5)); q = vec2(uvm.x/len*nb, clamp(uvm.y/g.y,.004,.996)); wOff.y = floor(hash12(vec2(sd,31.))*4.); wPerm = 0.; wLay = g.x; sz = vec2(len/nb,g.y); litp = .9; tint = vec3(1.); }
  if (uvm.y < 0.) { s.alb = vec3(.2); return; }
  vec3 T = normalize(cross(vec3(0.,1.,0.),N)); float streak = vnoise(uvm*vec2(.9,.05)+sd)*vnoise(uvm*vec2(3.1,.11)+sd*1.7), blotch = vnoise(uvm*vec2(.13,.09)+sd*.31);
  if (uvm.y > H-pa) { // parapet with a coping
    vec3 w = uFw[int(lay)]*tint; vec4 d = texture(uDet,vec3(uvm*.4,8.)); float cap = smoothstep(H-.16,H-.14,uvm.y); s.alb = mix(w*mix(vec3(1.),d.rgb*2.,.6)*(1.-.5*streak*smoothstep(H-pa,H,uvm.y)), vec3(.4,.395,.38), cap); s.rough = .85; s.spec = .4; s.ao = 1.; return; }
  vec2 dx = dFdx(q)*vec2(.25,-.25), dy = dFdy(q)*vec2(.25,-.25); float dz = 0., R = max(length(dx),length(dy)), lod = log2(max(R*float(textureSize(uFn,0).x),1e-4)); vec3 rd = vec3(dot(-v,T), -v.y, max(dot(v,N),.05)); lod = clamp(lod-.5,0.,6.);
#if POM
  if (dist < 80.) { // look past frames, balcony slabs and railings into their recesses
    float dm = lay > 4.5 && lay < 7.5 && !gr ? 1.25 : .42, hs = .16, fade = smoothstep(80.,50.,dist), st_ = (dm+hs)/float(POM); vec2 sl = clamp(rd.xy/rd.z,-2.6,2.6)/sz*fade, lo = vec2(.01), hi = vec2(nb,gr?1.:nf)-.01; float z = -hs, z0 = z, e0 = 0.; vec2 qq = q; bool hit = false;
    for (int i=0;i<=POM;i++) { qq = clamp(q+sl*z,lo,hi); float e = z+relief(qq,lod); if (e >= 0.) { if (i>0) { float w = e/(e-e0+1e-5); z = mix(z,z0,w); qq = clamp(q+sl*z,lo,hi); } hit = true; break; } e0 = e; z0 = z; z += st_; }
    if (hit) { dz = z; q = qq; } }
#endif
  vec3 cuv = cellUV(q); vec4 a = textureGrad(uFa, cuv, dx, dy), n4 = textureGrad(uFn, cuv, dx, dy); float glass = dist > 400. ? a.a : smoothstep(.35,.65,a.a), h0 = (n4.w*2.-1.)*1.4; gGlass = glass;
  vec3 nn = vec3(n4.xy*2.-1., 0.)*(1.-glass); nn.z = sqrt(max(.05,1.-dot(nn.xy,nn.xy))); s.n = normalize(T*nn.x+vec3(0.,1.,0.)*nn.y+N*nn.z);
  vec3 al = a.rgb; if (dist < 22.) { float dk = smoothstep(22.,6.,dist)*(1.-glass); vec4 d = texture(uDet,vec3(uvm*.83,8.)); al *= mix(vec3(1.),d.rgb*2.,.55*dk); }
  s.alb = al*mix(tint*(1.-.34*streak*smoothstep(0.,.5,uvm.y/H))*(.9+.2*blotch)*(1.-.18*smoothstep(1.,0.,uvm.y)), vec3(1.), glass); s.rough = mix(n4.z,.05,glass); s.spec = mix(.45, st > 6.5 ? 1.7 : st > 4.5 ? 1.1 : .8, glass); s.ao = mix(1.,.62,saturate(-h0/1.2)*smoothstep(200.,90.,dist));
  vec2 id = floor(q)+floor(vec2(hash12(vec2(sd,5.)),hash12(vec2(sd,7.)))*97.); float seed = wSeed*.37;
  // recessed parts catch a real shadow from the parts in front
  float selfS = 1.; vec3 L = vec3(dot(uSunDir,T), uSunDir.y, dot(uSunDir,N)); if (dist < 260. && L.z > .02) { vec2 m = L.xy/L.z/sz; float l2 = max(lod,1.); for (int i=0;i<4;i++) { float t = i==0?.07:i==1?.22:i==2?.55:1.1; selfS = min(selfS, 1.-smoothstep(.02,.1,relief(q+m*t,l2)-h0-t)); } selfS = mix(1.,selfS,smoothstep(260.,170.,dist)); }
  if (uNight>.01) s.emit += s.alb*vec3(1.,.76,.5)*uNight*smoothstep(240.,520.,dist)*(.075*exp(-uvm.y/16.)+.012);
  s.metal = selfS; // borrowed below
  if (glass > .02 && !gr) {
    float r = hash12(id*1.31+seed); if (st > 5.5) { float run = 2.+floor(hash12(vec2(id.y,seed))*5.); r = mix(hash12(vec2(floor(id.x/run),id.y*1.7)+seed), r, .22); } float on = step(1.-litp*uNight, r), u = hash12(id+seed*3.); vec3 lc = st > 5.5 ? mix(vec3(1.,.9,.74), vec3(.9,.96,1.), step(.6,hash12(vec2(floor(id.y*.34),seed)))) : u < .55 ? vec3(1.,.7,.4) : u < .8 ? vec3(1.,.86,.66) : vec3(.84,.93,1.); lc *= mix(.45,1.,hash12(id+11.));
    vec3 day = ambientCube(N)*.42, fab = al*mix(vec3(1.),mix(vec3(.8),TNT[int(hash12(id+77.)*11.9)],.6),st < 4.5 ? .8 : .2), in_ = fab*(day+lc*on*uNight*.34); float open_ = smoothstep(.13,.035,dot(al,vec3(.3,.6,.1)));
#if ROOMS
    if (dist < 240. && open_ > .02) in_ = mix(in_, room(fract(q), sz, normalize(rd), id, seed, on*uNight, lc*.5, day), open_*smoothstep(240.,160.,dist)); else
#endif
    in_ += lc*on*uNight*.12*open_;
    vec2 pn = floor(fract(q)*2.); s.n = normalize(s.n+(T*(hash12(id+pn*7.)-.5)+vec3(0.,1.,0.)*(hash12(id+3.+pn)-.5))*(st > 6.5 ? .012 : .022)); s.emit += in_*glass*(1.-.6*p5(1.-max(dot(N,v),0.))); s.alb *= 1.-glass;
  }
  if (wLay > 26.5 && !gr && uNight > .01) s.emit += textureGrad(uFa, vec3(cuv.xy,39.), dx, dy).rgb*uNight*(1.-glass)*.9;
  if (gr && uNight > .01) { float sg = hash12(floor(q)+seed); vec3 e = textureGrad(uFa, vec3(cuv.xy,wLay+12.), dx, dy).rgb; s.emit += e*uNight*mix(.35,1.,step(.22,sg))*1.5; }
}
void roofSurf(inout Surf s, vec3 N, vec3 uvm, float st, float sd, bool pitched, float dist, vec2 hs){
  float a = fract(sd*.618034), b = fract(sd*.324718), k = fract(sd*.7548777); vec3 t = vec3(1.); vec4 c, n4; float bump = .9;
  if (pitched) { float lay = st < .5 ? (a<.62?31.:a<.86?32.:33.) : 33.; vec3 uv = vec3(uvm.xy*vec2(.27,-.27)+vec2(a,b), lay); c = texture(uFa,uv); n4 = texture(uFn,uv); t = lay < 31.5 ? (k<.6?vec3(1.):k<.78?vec3(1.5,1.,.72):k<.9?vec3(.8,.95,1.25):vec3(1.7,.85,.55)) : lay < 32.5 ? (k<.5?vec3(1.):k<.75?vec3(1.25,.95,.75):vec3(.85,1.05,.9)) : (k<.3?vec3(1.):k<.5?vec3(.6,.75,1.05):k<.7?vec3(.62,.86,.7):k<.85?vec3(1.05,.6,.45):vec3(.45)); }
  else {
    vec2 L = hs*2.; float mn = min(L.x,L.y), mx = max(L.x,L.y); 
    if (mn > 4. && mn < 40.) { // a whole photographed roof, repeated along long blocks
      bool al = L.x > L.y; float n = max(1.,floor(mx/mn+.35)); vec2 e = (uvm.xy+hs)/L; float w = al ? e.x*n : e.y*n, ci = min(floor(w),n-1.); w -= ci; vec2 f = al ? vec2(w,e.y) : vec2(e.x,w); float h1 = hash12(vec2(ci+sd,2.)), h2 = hash12(vec2(ci*3.+sd,9.)); vec2 dx = dFdx(uvm.xy)/L*(al?vec2(n,1.):vec2(1.,n)), dy = dFdy(uvm.xy)/L*(al?vec2(n,1.):vec2(1.,n));
      if (h1<.5) { f.x = 1.-f.x; dx.x = -dx.x; dy.x = -dy.x; } if (fract(h1*7.)<.5) { f.y = 1.-f.y; dx.y = -dx.y; dy.y = -dy.y; } vec3 uv = vec3((clamp(f,.004,.996)+vec2(step(.5,h2),step(.5,fract(h2*2.))))*.5, mn > 17. ? 30. : a < .5 ? 28. : 29.); c = textureGrad(uFa,uv,dx*.5,dy*.5); n4 = textureGrad(uFn,uv,dx*.5,dy*.5); t = mix(vec3(1.),TNT[int(a*11.99)],.3); }
    else { vec4 d = texture(uDet,vec3(uvm.xy*.11,8.)), d2 = texture(uDet,vec3(uvm.xy*.017+a,8.)); vec3 base = b<.3 ? vec3(.12,.22,.16) : b<.75 ? vec3(.3,.3,.29) : vec3(.45,.45,.43); vec2 sm = abs(fract(uvm.xy*vec2(.9,.09))-.5); c = vec4(base*mix(vec3(1.),d.rgb*2.,.6)*mix(vec3(1.),d2.rgb*2.,.8)*(1.-.18*smoothstep(.47,.5,max(sm.x,sm.y))*smoothstep(160.,60.,dist)),0.); n4 = vec4(.5,.5,.9,.5); }
  }
  s.alb = c.rgb*t*(.86+.28*vnoise(uvm.xy*.21+sd)); vec3 T = normalize(cross(vec3(0.,1.,0.),abs(N.y)>.999?vec3(0.,0.,1.):N)), B = cross(N,T); vec2 nn = n4.xy*2.-1.; s.n = normalize(N+(T*nn.x+B*nn.y)*bump*smoothstep(400.,150.,dist)); s.rough = n4.z; s.ao = 1.;
}
`;
export const BFRAG = LIT + FACADE + /* glsl */ `
in vec3 vP; in vec3 vR; in vec3 vUV; flat in vec4 vI; flat in vec3 vN; flat in vec2 vK; layout(location=0) out vec4 o;
void main(){
  float dist = length(vP); vec3 v = -vP/dist, N = vN; bool ff = dot(N,v) > 0.; Surf s; s.alb=vec3(.4); s.emit=vec3(0.); s.metal=0.; s.spec=.5; s.ao=1.; s.rough=.9; s.n = ff ? N : -N; float self = 1.;
  if (vK.x < .5) { if (ff) { wallSurf(s, N, vUV.xy, vI.x, vI.y, vI.z, vI.w, vK.y>.5, vP, v, dist); self = s.metal; s.metal = 0.; } else { s.alb = vec3(.36,.35,.33); s.ao = .7; } }
  else if (vK.x < 2.5) { bool pt = vK.x>1.5; roofSurf(s, N, vUV, vI.z, vI.w, pt, dist, vI.x>900. ? vec2(500.) : vec2(vI.x, vK.y)); }
  else { s.alb = vec3(.3,.27,.23); s.ao = .5; }
  if (uWet>0. && s.n.y>.7) { s.alb *= 1.-.35*uWet; s.rough = mix(s.rough,.25,uWet*.7); }
  gN = N; if (gGlass > .3 && dist < 700. && uTier > .5) { vec2 m = sunMask(vP); gRefl = cityHit(vP+N*1.6, reflect(-v,s.n), uSunE*transmittance((uCamAlt+vP.y)*.001,uSunDir.y), m.y); gRefl.a *= gGlass*smoothstep(700.,420.,dist); }
  float sh = sunShadow(vP, N)*self; o = vec4(applyAP(shade(s, vP, v, sh), vR), encD(vR));
}`;
const HFRAG = `precision highp float; in vec3 vP; uniform float uBase; out vec4 o; void main(){ o = vec4(vP.y-uBase, -9999., 0., 1.); }`;
const DFRAG = `precision mediump float; out vec4 o; void main(){ o = vec4(1.); }`;
// ------------------------------------------------------------------ roads
export const ROADV = PREC + CURVE + /* glsl */ `
in vec4 aA; in vec4 aB; uniform float uCamAlt; out vec3 vP; out vec3 vR; out vec4 vA; flat out vec4 vB;
void main(){
  vP = modelMatrix[3].xyz+position; vR = curve(vP,uCamAlt); vA = vec4(aA.xy/64., aA.zw/16.); vB = aB; float d = length(vP);
  vec4 c = projectionMatrix*viewMatrix*vec4(vR,1.); float k = .0006+aB.z*.00022+.005*smoothstep(120.,1500.,d); vec4 q = projectionMatrix*viewMatrix*vec4(vR*(1.-k),1.); c.z = q.z/q.w*c.w; gl_Position = c;
}`;
export const ROADF = LIT + /* glsl */ `
in vec3 vP; in vec3 vR; in vec4 vA; flat in vec4 vB; layout(location=0) out vec4 o;
const float LT[7] = float[7](4.,4.,4.,2.,2.,2.,1.); const float LO[7] = float[7](2.,2.,2.,2.,1.,1.,1.); const float LW[7] = float[7](3.5,3.4,3.3,3.25,3.1,2.7,4.4);
float ln(float x, float c, float w, float f){ return saturate((w*.5+f*.5-abs(x-c))/f)*min(1.,w/f*1.2); }
float t_(float x){ return x; }
float half_t(int c, bool one, bool link){ float nl = one ? LO[c] : LT[c], lw = LW[c]; if (link && c <= 4) { nl = one ? 1. : 2.; lw = 3.5; } return nl*lw*.5+1.2; }
float arrow(vec2 p){ float s = max(abs(p.x)-.09, abs(p.y-1.)-1.6); float h = max(abs(p.x)*1.9+(p.y-4.2), -(p.y-2.5)); return min(s,h); }
void main(){
  float dist = length(vP); vec3 v = -vP/dist; vec2 w = vP.xz+uCamW.xz; float kind = vB.x; int code = int(vB.y+.5), c = code & 7; bool link = (code&8)!=0, one = (code&16)!=0, kr = (code&32)!=0, deck = (code&64)!=0;
  vec3 N = normalize(cross(dFdy(vP),dFdx(vP))); if (N.y < 0. && kind < 201.) N = -N; if (dist > 700. && kind < 201.) N = vec3(0.,1.,0.); if (dot(N,v)<0. && kind>200.5) N = -N;
  Surf s; s.metal = 0.; s.emit = vec3(0.); s.spec = .5; s.ao = 1.; s.n = N; float near = smoothstep(260.,40.,dist);
  if (kind < 200.) {
    float ft = fwidth(vA.x)+.004, t = vA.x, d0 = vA.z, d1 = vA.w, along = d0; float lay = c<=1 ? 11. : 6.; vec4 a = texture(uDet,vec3(w*.42,lay)), b = texture(uDet,vec3(w*.021+.3,6.)), n4 = texture(uDet,vec3(w*.42,lay+12.)); a.rgb = mix(vec3(dot(a.rgb,vec3(.33))),a.rgb,.35); b.rgb = mix(vec3(dot(b.rgb,vec3(.33))),b.rgb,.4);
    float base = c<=1 ? .058 : c<=4 ? .066 : .088; base *= .86+.28*vnoise(w*.03)+.1*vnoise(w*.27); vec3 al = vec3(base*.965,base*1.0,base*1.055)*mix(vec3(1.),a.rgb*2.,.75*near+.1)*mix(vec3(1.),b.rgb*2.,.8); float pn = vnoise(w*.11+31.); al *= mix(1., .72, smoothstep(.62,.66,pn)*step(2.5,float(c)));   // repair patches
    float nl = one ? LO[c] : LT[c], lw = LW[c]; if (link && c <= 4) { nl = one ? 1. : 2.; lw = c<=1 ? 3.6 : c==2 ? 3.4 : c==3 ? 3.3 : 3.2; } float half_ = nl*lw*.5, m = 0.; vec3 pc = vec3(.62,.62,.6); float open_ = step(0.,d0)*step(0.,d1), dn = min(d0,d1);
    if (kind >= 0. && vA.y > 0. && !(d0 < -8.5 && d1 < -8.5)) {
      float lx = (t+half_)/lw, wt = abs(fract(lx)-.5); al *= mix(1.,.86,smoothstep(.12,.2,wt)*smoothstep(.38,.3,wt)*near); // wheel tracks
      if (c <= 4 && !link) {
        float e = ln(abs(t), half_, .15, ft)*step(.2,dn); m = max(m,e*(c==4?.75:1.));
        float per = c<=1 ? 20. : 10., fs = fwidth(along)+.01, dash = saturate((per*.4-abs(fract(along/per)*per-per*.5)*1.)/fs+.5); if (dn < 28. && c>1) dash = 1.; if (dist>900.) dash = .5;
        if (!one) { float cl = ln(t,0.,.15,ft); if (c<=3) { float yy = kr ? max(ln(t,-.16,.12,ft),ln(t,.16,.12,ft)) : cl; if (yy*open_ > m) { m = yy*open_; pc = kr ? vec3(.62,.36,.03) : c<=2 ? vec3(.62,.6,.56) : vec3(.62,.38,.04); } } else m = max(m,cl*dash*open_); }
        if (nl > (one?1.5:2.5)) { float k = one ? floor(lx+.5) : floor(abs(t)/lw+.5); float tt = one ? t+half_-k*lw : abs(t)-k*lw; if (k > .5 && k < (one?nl:nl*.5)-.5) m = max(m, ln(tt,0.,.13,ft)*dash*open_); }
      } else if (link) { m = max(m, ln(abs(t),half_,.15,ft)*open_); if (!one && c <= 4) m = max(m, ln(t,0.,.13,ft)*open_); } else if (c==5 && !kr) m = max(m, ln(abs(t),half_-.1,.12,ft)*.7*step(1.,dn));
      int z = int(kind+.5), z0 = z&7, z1 = (z>>3)&7; float fd = fwidth(along)+.01, side = kr?1.:-1.;
      for (int q=0;q<2;q++) { int zf = q==0?z0:z1; float d = q==0?d0:d1, sd = q==0?-side:side; if ((zf&1)!=0) { float cw = saturate((1.5+fd*.5-abs(d-2.3))/fd)*step(abs(t),half_+.1); m = max(m, cw*saturate((.23-abs(fract(t/.92)-.5))*.92/ft+.5)); }
        if ((zf&4)!=0 || ((zf&1)!=0 && c>=3)) { bool in_ = one ? q==1 : t*sd > .1; if (in_) { m = max(m, ln(d,(zf&1)!=0?5.6:2.,.45,fd)*step(abs(t),half_)); if (c<=3 && nl>2.5 && dist<220.) { float dl = d-9., lc = (floor(t/lw)+.5)*lw; vec2 ap = vec2((t-lc), 4.4-dl); m = max(m, saturate(-arrow(ap)/ft+.5)); } } } }
    }
    float wear = .62+.38*smoothstep(.25,.6,vnoise(w*1.7)*.6+vnoise(w*7.)*.4); m *= mix(1.,wear,near); s.alb = mix(al, pc, saturate(m)); s.rough = mix(mix(.92,clamp(n4.w*.9+.1,.5,1.),near), .62, saturate(m)*.7); vec2 nn = (n4.xy*2.-1.)*near*.8*(1.-saturate(m)*.6); s.n = normalize(N+vec3(nn.x,0.,nn.y)); s.ao = mix(1.,.6+.5*a.a,near*.5); s.spec = .45;
  } else if (kind < 200.5) {
    float lay = kr ? 10. : 7.; vec4 a = texture(uDet,vec3(w*(kr?.5:.42),lay)), n4 = texture(uDet,vec3(w*(kr?.5:.42),lay+12.)); vec3 base = kr ? vec3(.27,.23,.2) : vec3(.33,.315,.295); s.alb = base*mix(vec3(1.),a.rgb*2.,.85)*(.85+.3*vnoise(w*.13)); float kb = smoothstep(.17,.15,vA.x); if (vA.y>0.) s.alb = mix(s.alb, vec3(.42,.41,.39), kb);
    float tl = ln(vA.x, vA.y*.55, .3, fwidth(vA.x)+.004)*step(1.5,vA.y); if (tl>0. && dist<240.) { vec2 g = abs(fract(vec2(vA.x-vA.y*.55,vA.z)*10.)-.5); s.alb = mix(s.alb, vec3(.62,.4,.03)*(.8+.3*step(.3,max(g.x,g.y))), tl*.95); }
    vec2 nn = (n4.xy*2.-1.)*near; s.n = normalize(N+vec3(nn.x,0.,nn.y)); s.rough = .85; s.ao = mix(1.,.65+.45*a.a,near);
  } else if (kind > 202.5 && kind < 203.5) { // the verge: grit and earth that break up into the ground beside it
    float t = vA.x, nz_ = vnoise(w*2.3)*.5+vnoise(w*7.1)*.32+vnoise(w*19.)*.18; if (dist < 160. && t > .52+nz_*.62) discard; if (dist >= 160. && t > .86) discard;
    vec4 a = texture(uDet,vec3(w*.5,2.)), n4 = texture(uDet,vec3(w*.5,14.)); float soilK = smoothstep(.1,.75,t+nz_*.5-.25); vec3 grit = (vA.y > .5 ? vec3(.2,.19,.175) : vec3(.115,.112,.108))*(.7+.6*vnoise(w*23.)), earth = vec3(.135,.108,.078)*(.8+.4*vnoise(w*.4));
    s.alb = mix(grit, earth, soilK)*mix(vec3(1.), a.rgb*2., .8*near+.1); s.rough = .94; vec2 nn = (n4.xy*2.-1.)*near; s.n = normalize(N+vec3(nn.x,0.,nn.y)); s.ao = mix(1.,.6+.5*a.a,near); s.spec = .35;
  } else if (kind > 203.5) { // concrete that holds the land back, and the lining of tunnels
    vec4 a = texture(uDet,vec3(vec2(vA.z,kind<205.5?vA.x:vA.y)*.3,8.)), n4 = texture(uDet,vec3(vec2(vA.z,kind<205.5?vA.x:vA.y)*.3,20.)); vec2 q = (n4.xy*2.-1.)*near*.5; float fz = fwidth(vA.z)+.01; s.rough = .86; vec3 con = vec3(.37,.365,.35)*mix(vec3(1.),a.rgb*2.,.8);
    if (kind < 204.5) { float h = vA.x, H = vA.y, dn_ = H-h, jt = saturate((abs(fract(vA.z/4.)-.5)*4.-.022)/fz+.5), lf = saturate((abs(fract(h/1.5+.5)-.5)*1.5-.012)/(fwidth(h)+.006)+.5), run_ = vnoise(vec2(vA.z*2.3,3.))*vnoise(vec2(vA.z*.37,h*.35+7.)), hole = near*smoothstep(.035,.02,length(vec2(abs(fract(vA.z/2.)-.5)*2.-.45, abs(fract(h/1.5)-.5)*1.5-.35)));
      s.alb = con*(1.-.62*run_*exp(-max(dn_,0.)*.45))*mix(.62,1.,smoothstep(0.,.9,h+vnoise(vec2(vA.z*1.3,1.))*.6))*mix(mix(1.,.5,smoothstep(.8,.05,fz)),1.,jt)*mix(1.,.8+.2*lf,near)*(1.-.6*hole); if (dn_ < 0.) s.alb = con*1.12*(.8+.3*vnoise(vec2(vA.z*1.1,h*4.))); }
    else if (kind < 205.5) s.alb = con*.82*(.7+.4*vnoise(vec2(vA.z*.7,vA.x*5.)))*mix(.7,1.,saturate((abs(fract(vA.z*.5)-.5)*2.-.012)/fz+.5));
    else if (kind < 207.5 && kind > 206.5) { float r = vA.x, h = vA.y, up_ = vA.w, run_ = vnoise(vec2(vA.z*2.1,3.))*vnoise(vec2(vA.z*.4,5.)); s.alb = con*(1.-.5*run_*exp(-max(up_,0.)*.4)); float gx = abs(fract(vA.z/1.2)-.5)*1.2, gy = abs(fract(h/.6)-.5)*.6; s.alb *= mix(1.,.72+.28*saturate((min(gx,gy)-.008)/(fwidth(h)+.01)+.5),near);
      if (r < .52) { s.alb = vec3(.5,.49,.46)*(.85+.25*vnoise(vec2(vA.z*3.,h*3.))); if (h < 2.3 && r > .06) { float w_ = fwidth(h+r)*1.2+.01, st = saturate((abs(fract((h+r)*.95)-.5)-.25)/w_+.5); s.alb = mix(vec3(.02), vec3(.62,.42,.02), st)*(.75+.35*vnoise(vec2(vA.z*5.,h*5.))); s.rough = .5; } } if (up_ < .12) s.alb = con*1.1; }
#ifdef TUNNEL
    else if (kind < 206.5) { s.alb = vec3(.36,.355,.34)*mix(vec3(1.),a.rgb*2.,.4)*(.84+.12*vnoise(vec2(vA.z*.9,vA.x*1.3))+.1*vnoise(vec2(vA.z*.12,vA.x*.4)))*mix(1.,.6,saturate((.03-abs(fract(vA.z/10.)-.5)*10.)/fz+.5)); }
    else { float h = vA.x; vec2 g = vec2(abs(fract(vA.z/1.2)-.5)*1.2, abs(fract((h-.18)/.6)-.5)*.6); float jn = saturate((min(.6-g.x,.3-g.y)-.004)/(fwidth(h)+.004)+.5); s.alb = mix(vec3(.35),vec3(.66,.67,.64)*(.94+.1*hash12(floor(vec2(vA.z/1.2,(h-.18)/.6)))),mix(1.,jn,near)); s.rough = .3; if (h < .78) { s.alb = vec3(.13,.14,.15); } else if (h < .9) s.alb = vec3(.04,.16,.3); s.alb *= mix(.55,1.,smoothstep(.2,1.9,h+vnoise(vec2(vA.z*.6,2.))*1.1)); }
#endif
    if (kind < 205.5 || kind > 206.5) s.n = normalize(N+cross(N,vec3(0.,1.,0.))*q.x+vec3(0.,q.y,0.));
  } else { // kerbs, barriers and the steel underneath elevated roads
    vec4 a = texture(uDet,vec3(vec2(vA.z,vA.x)*.3,8.)), n4 = texture(uDet,vec3(vec2(vA.z,vA.x)*.3,20.)); bool low = kind > 201.5 && vA.x > 2.7 && vA.x < 10.1; float g = vB.w*.0039; vec3 paint = g<.3?vec3(.36,.39,.37):g<.55?vec3(.42,.4,.33):g<.8?vec3(.25,.33,.37):vec3(.4,.38,.36);
    if (low) { float rib = abs(fract(vA.z/2.6)-.5)*2.6, cross_ = abs(fract(vA.z/7.8)-.5)*7.8, gir = abs(fract((vA.x-5.)/1.)-.5), fz = fwidth(vA.z)+.01, fx = fwidth(vA.x)+.01, far_ = smoothstep(.9,.2,fz); float d = saturate((rib-.03)/fz+.5), web = smoothstep(.3-fx,.3+fx,gir), dirt = vnoise(vec2(vA.z*.7,vA.x*1.7))*.5+vnoise(vec2(vA.z*3.1,vA.x*6.))*.3; s.alb = paint*mix(1.,.55+.45*d,far_)*mix(.42,1.,web)*(.72+.45*dirt); s.alb = mix(s.alb, vec3(.16,.075,.035), smoothstep(.62,.8,dirt+.25*(1.-d)*far_)*.6); s.alb *= mix(1.,.6,saturate((.14-cross_)/fz+.5)*far_); s.rough = .6; s.ao = mix(.55,1.,web); }
    else { float v2 = vnoise(vec2(vA.z*1.9,2.))*vnoise(vec2(vA.z*.4,5.)), jt = saturate((abs(fract(vA.z/10.)-.5)*10.-.02)/(fwidth(vA.z)+.01)+.5); s.alb = (kind<201.5?vec3(.33,.32,.3):vec3(.36,.355,.34))*mix(vec3(1.),a.rgb*2.,.8)*(1.-.55*v2)*mix(.45,1.,mix(1.,jt,smoothstep(.8,.1,fwidth(vA.z)))); s.rough = .88; vec2 q = (n4.xy*2.-1.)*near*.5; s.n = normalize(N+cross(N,vec3(0.,1.,0.))*q.x+vec3(0.,q.y,0.)); }
  }
  if (uNight>.01 && kind<200.5 && c<=4) { float far_ = smoothstep(190.,420.,dist); if (far_>0.) { float sp = c<=1?42.:33., q = (fract(vA.z/sp)-.5)*sp; s.emit += s.alb*vec3(1.,.8,.55)*uNight*far_*(kind<200.?.62:.4)*mix(.45,exp(-q*q*.006)*1.1,smoothstep(1500.,500.,dist)); } }
  if (uWet>0. && N.y>.6) { float pud = smoothstep(.5,.72,vnoise(w*.21)*.6+vnoise(w*.83)*.4)*uWet; s.alb *= mix(1.,.55,uWet); s.rough = mix(s.rough,.32,uWet*.8); s.rough = mix(s.rough,.04,pud); s.n = normalize(mix(s.n,N,max(pud,uWet*.5))); }
#ifdef TUNNEL
  { // two rows of lamps under the vault, and daylight that comes in through the mouth
    bool rd = kind < 200., wl = kind > 207.5, vt = kind > 205.5 && !wl; float al = vA.z, day = rd ? (vA.y-1.)*.125 : exp(-vA.w/13.), c1 = wl ? vA.x : vt ? vA.x : t_(vA.x); vec3 Tn = dFdx(vP)*dFdy(c1)-dFdy(vP)*dFdx(c1); if (dFdx(al)*dFdy(c1)-dFdy(al)*dFdx(c1) < 0.) Tn = -Tn; Tn = normalize(Tn+1e-7); vec3 R = vec3(-Tn.z,0.,Tn.x);
    if (wl || vt) { vec3 n1 = normalize(R*vA.y-vec3(0.,sqrt(max(0.,1.-vA.y*vA.y)),0.)); if (dot(n1,v) > -.2) s.n = n1; }
    float wv = .5-.5*cos(al*1.256637); vec3 Lc = vec3(1.,.95,.87)*.8, E = Lc*(rd ? .8+.3*wv : wl ? .62+.5*wv*smoothstep(.4,2.6,vA.x) : vt ? .42 : .7); E += day*mix(vec3(2.1,2.25,2.5), vec3(.05,.05,.06), uNight)*(rd ? 1. : .75);
    vec3 col = s.alb*E*s.ao+s.emit, r = reflect(-v,s.n);
    if (vt) { float x = abs(abs(vA.x)-7.2), z_ = abs(fract(al*.2)-.5)*5., wx = fwidth(vA.x)+.02, wz = fwidth(al)+.02, k = saturate((.24-x)/wx+.5)*saturate((.72-z_)/wz+.5), hs = saturate((.4-x)/wx+.5)*saturate((.86-z_)/wz+.5); col = mix(col, vec3(.05), hs*(1.-k)); col = mix(col, vec3(1.,.95,.87)*9., k); }
    if (rd) r = reflect(-v,normalize(mix(N,s.n,.16))); if (rd && r.y > .01) { float w_ = 5./r.y, x = abs(vA.x+dot(r,R)*w_)-half_t(c, one, link)*.8, z_ = abs(fract((al+dot(r,Tn)*w_)*.2)-.5)*5., b = .4+w_*.06; float k = smoothstep(b,b*.2,abs(x))*mix(.3, smoothstep(.7+b,.7-min(b,.6),z_), exp(-w_*.03)); col += vec3(1.,.95,.87)*k*1.7*(.75+.5*vnoise(w*2.3))*(.03+.75*p5(1.-max(dot(N,v),0.)))*saturate(1.2-w_*.012); }
    if (wl) { float z_ = abs(fract(vA.z/50.)-.5)*50., gx = abs(z_-.0), gy = abs(vA.x-2.15); if (gx < .55 && gy < .16) col = mix(vec3(.0,.42,.12)*1.6, vec3(1.3), step(abs(gx-.26),.07)*step(gy,.09)); float f_ = .04+.6*p5(1.-max(dot(s.n,v),0.)); col += vec3(1.,.95,.87)*f_*.7; }
    o = vec4(applyAP(col, vR), encD(vR)); return;
  }
#endif
  o = vec4(applyAP(shade(s, vP, v, sunShadow(vP,N)), vR), encD(vR));
}`;
const mk = (v: string, f: string, u: Record<string, THREE.IUniform>, side: THREE.Side = THREE.DoubleSide) => new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: v, fragmentShader: f, uniforms: u, side });
export function cityMats() {
  const u: Record<string, THREE.IUniform> = { ...U, uFw: { value: new Float32Array(84).fill(.4) }, uKr: { value: 0 }, uBase: { value: 0 }, uTallP: { value: new THREE.Vector4(0, 16000, 0, 0) } }, hm = (v: string) => { const m = mk(v, HFRAG, u); m.blending = THREE.CustomBlending; m.blendEquation = THREE.MaxEquation; m.blendSrc = m.blendDst = THREE.OneFactor; m.depthTest = m.depthWrite = false; return m; }, vh = VH + '#define GROW2 modelMatrix[1][0]\n';
  const DF = `#define POM ${{ low: 0, mid: 7, high: 12, ultra: 16 }[tier.name]}\n#define ROOMS ${tier.name === 'low' ? 0 : 1}\n`;
  return { u, box: mk(vh + BOXV + VMAIN, DF + BFRAG, u), boxD: mk(vh + BOXV + DMAIN, DFRAG, u), boxH: hm(vh + BOXV + DMAIN), polH: hm(vh + POLV + DMAIN), pol: mk(vh + POLV + VMAIN, DF + BFRAG, u), polD: mk(vh + POLV + DMAIN, DFRAG, u), road: mk(ROADV, ROADF, u), tube: mk(ROADV, '#define TUNNEL\n' + ROADF, u), roadD: mk(PREC + 'void main(){ gl_Position = projectionMatrix*viewMatrix*vec4(modelMatrix[3].xyz+position,1.); }', DFRAG, u) };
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
