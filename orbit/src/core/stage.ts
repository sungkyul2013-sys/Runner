/** The lights of the show stages, written once and used three times: for the walls the eye sees, for what the floor mirrors, and for what the lacquer of the car mirrors.
 *  uCv: middle of the floor from the camera; uCw: metres driven, seconds since the lights went on, spare, strength; uCk: which stage (0 is a real tunnel, whose numbers mean something else, see cvEnv) */
export const STAGE = /* glsl */ `
uniform vec4 uCv, uCw; uniform float uCk;
const vec3 VERM = vec3(1.,.105,.022), BONE = vec3(1.,.94,.86), COOL = vec3(.92,.97,1.);
/** honeycomb with cells one unit wide: distance to the nearest edge, middle of the cell */
vec3 hexC(vec2 u){ const vec2 s = vec2(1.,1.7320508); vec4 c = floor(vec4(u,u-vec2(.5,1.))/s.xyxy)+.5; vec4 h = vec4(u-c.xy*s, u-(c.zw+.5)*s); bool k = dot(h.xy,h.xy) < dot(h.zw,h.zw); vec2 a = abs(k?h.xy:h.zw); return vec3(.5-max(dot(a,s*.5),a.x), k?c.xy*s:(c.zw+.5)*s); }
/** a tube of light along z through L (x, y), seen from q in direction r */
float lnZ(vec3 q, vec3 r, vec2 L, float w, float ro){ vec2 d = L-q.xy; float D = length(d)+1e-3; d /= D; if (dot(d,r.xy) <= 0.) return 0.; float a = abs(d.x*r.y-d.y*r.x), s = w/D, b = s+ro*.5+.0012; a /= b; return exp(-a*a)*s/b; }
/** every tube strikes at its own moment, the middle first */
float strike(vec2 c, float d){ float t = uCw.y-d-hash12(c*7.31+.5)*.26; return t < 0. ? 0. : t < .05 ? .8 : t < .11 ? .12 : 1.; }
float band(float x, float w, float b){ return smoothstep(w+b, max(w-b,0.), abs(x))*w/(w+b*.6); }
/** the light grid under the ceiling, seen from q in direction r */
vec3 hexTop(vec3 q, vec3 r, float ro, float px){ if (r.y < .002) return vec3(0.); const float Y = 4.15, S = 1.3; float tg = (Y-q.y)/r.y; vec3 c = hexC((q.xz+r.xz*tg)/S); vec2 m = c.yz*S; if (abs(m.x) > 3.95 || abs(m.y) > 6.6) return vec3(0.); float w = .023, bb = tg*(ro*.7+px/max(r.y,.07)), d = c.x*S, k = strike(c.yz, length(m)*.05); return COOL*k*(19.*w/(w+bb)*smoothstep(w+bb,max(w-bb,0.),d)+.22*exp(-d*11.)); }
/** walls and ceiling of the workshop: dark ribs with the three slashes of the game */
vec3 hexWall(vec3 q, vec3 r, float ro, float px){
  const vec3 H = vec3(9.5,5.4,13.5); vec3 o = vec3(0.), iv = 1./(abs(r)+1e-5); float on = smoothstep(.12,.7,uCw.y), tx = (r.x > 0. ? H.x-q.x : H.x+q.x)*iv.x, tz = (r.z > 0. ? H.z-q.z : H.z+q.z)*iv.z, ty = r.y > 0. ? (H.y-q.y)*iv.y : 1e3, t = min(ty,min(tx,tz)); vec3 h = q+r*t; float b = t*(ro*.8+px);
  if (t < ty) { bool sd = tx < tz; float u = sd ? h.z*sign(r.x) : -h.x*sign(r.z), y = h.y, ph = sd ? 0. : 1.; float g = abs(fract(u/.5)-.5)*.5, rib = mix(.72, .45+.55*smoothstep(.02,.06,g), smoothstep(.2,.02,b)); vec3 w = vec3(.050,.054,.062)*(.22+.78*smoothstep(4.8,1.2,y))*rib*on; w *= mix(1., .55, smoothstep(.03+b,.0,abs(y-1.35))*smoothstep(.3,.02,b));
    float s = u-(y-2.2)*.2493-ph*1.2, p = mod(s+3.6,7.2)-3.6, id = floor((s+3.6)/7.2), in_ = smoothstep(.5-b*.5,.5+b*.5+.01,y)*smoothstep(3.9+b*.5+.01,3.9-b*.5,y), go = smoothstep(0.,.18,uCw.y-.22-abs(id)*.09-(3.9-y)*.05);
    w += in_*go*(VERM*3.6*band(p+.28,.34,b)+BONE*2.9*band(p-.40,.10,b)+BONE*2.9*band(p-.68,.032,b)); w += go*(VERM*.26*exp(-abs(p+.1)*1.05)*smoothstep(5.,3.,y)); w += BONE*4.5*band(y-.07,.012,b)*on; o = w; }
  else { float g = abs(fract(h.x/2.6)-.5)*2.6; o = vec3(.012,.013,.015)*(.6+.8*step(.12,g))*on; }
  return o+hexTop(q,r,ro,px); }
/** the whole room; its polished floor mirrors it once */
vec3 hexRoom(vec3 q, vec3 r, float ro, float px){ if (r.y > -.002) return hexWall(q,r,ro,px); const vec3 H = vec3(9.5,5.4,13.5); vec3 iv = 1./(abs(r)+1e-5); float t = q.y*iv.y; if (t > min((r.x > 0. ? H.x-q.x : H.x+q.x)*iv.x, (r.z > 0. ? H.z-q.z : H.z+q.z)*iv.z)) return hexWall(q,r,ro,px); vec3 h = q+r*t; h.y = .001; float F = .06+.94*pow(1.+r.y,4.); return vec3(.034,.036,.040)*1.2*smoothstep(.1,.7,uCw.y)*smoothstep(1.2,3.6,length(h.xz*vec2(1.,.55)))+F*hexWall(h,vec3(r.x,-r.y,r.z),ro+.05+t*.004,px); }
/** the run through the tunnel: axis at x 1.72, two rows of lamps, a frame of light every 24 m, colour washing the walls in between */
const vec3 TB = vec3(1.72,5.05,5.4);
vec3 tubeRing(float z, float b){ float n = floor(z/24.+.5), g = abs(z-n*24.), w = .16; return (mod(n,3.) > .5 ? BONE*7. : VERM*9.)*smoothstep(w+b,max(w-b,0.),g)*w/(w+b*.7); }
vec3 tubeWash(float z){ float bz = fract(z/90.)*90.; return vec3(1.,.09,.02)*smoothstep(0.,7.,bz)*smoothstep(34.,24.,bz)+vec3(.10,.36,1.)*.8*smoothstep(45.,52.,bz)*smoothstep(80.,70.,bz); }
vec3 tubeEnv(vec3 q, vec3 r, float ro){ float x = q.x-TB.x, z0 = q.z-uCw.x, H = TB.z*.93, tc = r.y > 1e-3 ? max(H-q.y,.1)/r.y : r.y < -1e-3 ? max(q.y,0.)/-r.y : 1e3, tw = abs(r.x) > 1e-3 ? max(((r.x>0.?TB.y:-TB.y)-x)/r.x,0.) : 1e3, t = min(min(tc,tw),160.), z = z0+r.z*t, b = .02+ro*t*.8, on = smoothstep(0.,.35,uCw.y), fd = smoothstep(160.,70.,t);
  vec3 ws = tubeWash(z); if (tc < tw && r.y < 0.) return (vec3(.028)+ws*.03)*on; vec3 o = tubeRing(z,b)*fd;
  if (tc < tw) { float X = abs(x+r.x*t)-.72*TB.y, g = abs(fract(z*.2)-.5)*5.; o += vec3(.05)+ws*.12+vec3(1.,.95,.87)*9.*smoothstep(.17+b,max(.17-b,0.),abs(X))*mix(smoothstep(.72+b,max(.72-b,0.),g),.29,smoothstep(.8,2.4,b))*.17/(.17+b*.55)*fd; }
  else { float h = q.y+r.y*t; o += h < TB.z*.5 ? (vec3(.20,.20,.195)+ws*.55)*mix(.45,1.,smoothstep(.1,1.6,h)) : vec3(.07)+ws*.2; } return o*on; }
/** night road, exposed for half a minute: everything that moved has become a line. x, y, half width, colour: 0 head lamps, 1 tail lamps, 2 street lights */
const vec4 TL[12] = vec4[12](vec4(5.7,.66,.05,0.),vec4(7.2,.72,.05,0.),vec4(9.2,.64,.06,0.),vec4(12.6,.8,.07,0.),vec4(-4.6,.82,.05,1.),vec4(-6.1,.86,.05,1.),vec4(-8.4,.8,.06,1.),vec4(-11.8,.95,.07,1.),vec4(-8.1,3.3,.05,1.),vec4(8.6,3.4,.04,2.),vec4(15.,9.6,.2,2.),vec4(-15.,9.6,.2,2.));
vec3 tlC(float k){ return k < .5 ? vec3(1.,.87,.68)*21. : k < 1.5 ? vec3(1.,.040,.014)*15. : vec3(1.,.56,.20)*13.; }
vec3 trailEnv(vec3 q, vec3 r, float ro){ float l = max(length(r.xy),.04), on = smoothstep(0.,.5,uCw.y); vec3 o = r.y > 0. ? mix(vec3(.115,.056,.026), vec3(.008,.009,.017), smoothstep(0.,.42,r.y)) : vec3(.010,.010,.012);
  for (int i=0;i<12;i++) { vec4 L = TL[i]; float k = lnZ(q,r,L.xy,L.z,ro); if (k < .0004) continue; float z = q.z+r.z/l*length(L.xy-q.xy); o += tlC(L.w)*k*on*(.45+.95*vnoise(vec2(z*.06+uCw.x*.045+float(i)*9.1,float(i)*3.7))); } return o; }
/** the dark table with the glowing map: two soft panels above, the map below */
float panel(vec3 q, vec3 r, float ro, float Y, float X, float hw, float hl){ if (r.y < .02) return 0.; float t = (Y-q.y)/r.y; vec2 h = q.xz+r.xz*t; float b = .02+ro*t*.9; return smoothstep(hw+b,max(hw-b,0.),abs(h.x-X))*smoothstep(hl+b*2.,max(hl-b*2.,0.),abs(h.y)); }
vec3 mapEnv(vec3 q, vec3 r, float ro){ float on = smoothstep(0.,.4,uCw.y); vec3 o = COOL*5.2*on*(panel(q,r,ro,3.7,1.55,.40,4.4)+panel(q,r,ro,3.7,-1.55,.40,4.4));
  if (r.y < 0.) { float t = min(q.y/-r.y,60.); vec2 h = q.xz+r.xz*t; float g = vnoise(h*1.4)*vnoise(h*.41+9.); o += mix(vec3(.10,.24,.40),VERM*1.1,smoothstep(.56,.8,vnoise(h*.17+3.)))*g*1.1*exp(-t*.035)*on; } else o += vec3(.010,.017,.030)*(1.-r.y); return o; }
vec3 stEnv(vec3 r, float ro, vec3 p){ vec3 q = p-uCv.xyz; ro += min(length(fwidth(r))*.55,.35); vec3 e = uCk < 1.5 ? hexRoom(q,r,ro,0.) : uCk < 2.5 ? trailEnv(q,r,ro) : uCk < 3.5 ? mapEnv(q,r,ro) : tubeEnv(q,r,ro); return min(e,vec3(6.)); }
/** light on matt things that stand there */
vec3 stAmb(vec3 n, vec3 p){ float on = smoothstep(.1,.7,uCw.y);
  if (uCk < 1.5) return (vec3(.93,.97,1.)*(n.y > 0. ? .27+.70*n.y : .27+.20*n.y)+VERM*.06*(1.-abs(n.y)))*on;
  if (uCk < 2.5) return (vec3(1.,.86,.68)*.40*saturate(.3+n.x*.75)+vec3(1.,.05,.02)*.34*saturate(.28-n.x*.75)+vec3(1.,.62,.32)*.10*saturate(n.y)+.018)*on;
  if (uCk > 3.5) { float z = p.z-uCv.z-uCw.x; return (vec3(1.,.95,.87)*(.26+.30*n.y-.14*max(n.y+.25,0.)*cos(z*1.256637))+tubeWash(z)*(.10+.22*abs(n.x))+(mod(floor(z/24.+.5),3.) > .5 ? BONE : VERM)*.55*exp(-pow((fract(z/24.+.5)-.5)*24./2.6,2.)))*on; }
  return (vec3(.93,.97,1.)*(.34+.34*n.y)+vec3(.12,.24,.38)*.30*saturate(-n.y+.2))*on; }
`;
