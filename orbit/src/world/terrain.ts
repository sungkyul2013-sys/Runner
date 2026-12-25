import * as THREE from 'three';
import { TexArray } from '../core/glx';
import { U, cam, tier } from '../core/shared';
import { CURVE, LIT, PREC } from '../core/glsl';
import { loadTile, TileData } from './loader';
import { swell } from './swell';

/**
 * Streaming clipmap. Geometry levels g=0..8 have vertex spacing 4·2^g m; g>=3 are backed by data tiles (l=g-3),
 * g<3 are synthesised near the player (road cuts, micro relief). Each level is a toroidal 4x4 window of 64-cell tiles.
 */
export const HALF = 131072, G = 9, D0 = 3, NL = G - D0;
const N = 64, W = 256, SEA: [number, number, number, number] = [.02, .045, .058, 1];
/** ground made by hand on top of the data: islands, embankments. h gets the natural height, mask and paint change what the ground is made of */
export interface Patch { x0: number; z0: number; x1: number; z1: number; h(x: number, z: number, s: number, h: number): number; mask?(x: number, z: number, o: { sd: number; tree: number; veg: number }): void; paint?(c: CanvasRenderingContext2D, x0: number, z0: number, k: number): void }
export interface Carver { carve(x0: number, z0: number, s: number, n: number, h: Float32Array, /** where open cuts take the ground away */ cut?: Cut | null): void }
/** the edge of the open cuts in one tile, on a raster four times as fine as the ground: 128 at the edge, 1/32 m a step, less inside */
export interface Cut { a: Uint8Array; any: boolean }
interface Level { s: number; T: number; /** the surface that is drawn: ground, or water where it lies higher */ h: Float32Array; /** depth of the water, m; negative on land */ d: Float32Array; m: Uint8Array | null; own: Int32Array; /** 1: has to be cut again, new roads or better data are here */ old: Uint8Array; /** 1: a stand-in made from the coarser level, 2: that one has changed since */ prov: Uint8Array; ti: number; tj: number; fade: number; on: boolean; /** one bit per tile whose slopes are out of date */ dirty: number; /** tiles that are not in their final state */ rough: number }
type Tile = { h: Float32Array | null; d: TileData | null; key: string };
const tmpN = new Uint8Array((N + 2) * (N + 2) * 4);

const VERT = PREC + CURVE + /* glsl */ `
in vec4 aBlk; // cell x, cell z, level, cells per mesh step
uniform highp sampler2DArray uH; uniform sampler2D uTrans;
uniform ivec2 uCell[9]; uniform vec2 uFrac[9]; uniform float uFade[9]; uniform float uStep; uniform vec3 uCamW; uniform float uCamAlt;
uniform vec4 uSwX, uSwZ, uSwP, uSwA;
out vec3 vP; out vec3 vR; out float vM; out float vD; flat out int vG;
#ifdef CUT
out vec3 vC;
#endif
// long waves bend the surface near the eye; the longer the wave the further out
float swl(vec2 r, float d){ vec4 a = uSwA*(1.-smoothstep(vec4(520.,360.,250.,170.), vec4(1000.,700.,500.,340.), vec4(length(r)))); return dot(a, sin(r.x*uSwX+r.y*uSwZ+uSwP))*clamp(d*.5,0.,1.); }
vec2 H(int g, ivec2 c){ vec2 a = texelFetch(uH, ivec3(c & 255, g), 0).rg; if (g<5 && a.y>0.) a.x += swl(vec2(c-uCell[g])*4.*exp2(float(g))-uFrac[g], a.y); return a; }
void main(){
  int g = int(aBlk.z); int st = int(aBlk.w); ivec2 gi = ivec2(position.xz); ivec2 c = ivec2(aBlk.xy) + gi*st;
  float s = 4.*exp2(float(g)); vec2 rel = vec2(c-uCell[g])*s - uFrac[g];
  vec2 h = H(g,c); float T = 64.*s, d = max(abs(rel.x),abs(rel.y)), m = max(smoothstep(1.2,1.44,d/T), 1.-uFade[g]);
  if (g>=8) m = 0.;
  // slide onto the very triangles that the next coarser level draws (their step may differ from ours)
  if (m>0.) { int e = uStep>1.5 && g+1>=3 ? 2 : 1; vec2 u = vec2(c)/float(2*e), b0 = floor(u), f = u-b0; ivec2 b = ivec2(b0)*e; vec2 A = H(g+1,b), B = H(g+1,b+ivec2(e,0)), C = H(g+1,b+ivec2(0,e)), D = H(g+1,b+ivec2(e)); h = mix(h, f.x>f.y ? A+(B-A)*f.x+(D-B)*f.y : A+(D-C)*f.x+(C-A)*f.y, m); }
#ifdef CUT
  vC = vec3(vec2(c)/256., float(g));
#endif
  vP = vec3(rel.x, h.x-uCamAlt, rel.y); vD = h.y; vR = curve(vP, uCamAlt); vM = m; vG = g;
  gl_Position = projectionMatrix * viewMatrix * vec4(vR,1.);
}`;

const FRAG = LIT + /* glsl */ `
in vec3 vP; in vec3 vR; in float vM; in float vD; flat in int vG; layout(location=0) out vec4 o;
uniform sampler2DArray uImg, uMask, uNrm, uWave; uniform vec2 uImgO[6], uNrmO[9]; uniform float uFade[9]; uniform vec2 uWind; uniform float uDetOn, uFields; uniform vec4 uSwX, uSwZ, uSwP, uSwA, uWvT; uniform vec3 uSea; uniform vec2 uCamF; uniform vec4 uRun[3];
uniform vec4 uCrater[8]; uniform vec3 uDeep;
vec3 nrm(int g){ vec2 uv = (vP.xz+uNrmO[g])/(1024.*exp2(float(g))) + .5/256.; vec3 a = texture(uNrm, vec3(uv, float(g))).xyz*2.-1.; return vec3(a.x, a.z, a.y); }
// ripples of one size: slope, slope squared, sharpness of the crests; two frames of the film blended
vec4 rip(vec2 p, float t){ float f = floor(t), k = t-f; return mix(texture(uWave, vec3(p,f)), texture(uWave, vec3(p,mod(f+1.,32.))), k); }
// Slope of the sea from waves of 67 m down to a hand's breadth. Whatever is too small for a pixel is handed over as a variance (per axis), so the water turns from single ripples into a broad glitter with distance and never into a mirror
vec2 seaSlope(vec2 w, vec2 wf, vec3 r, float dist, float D, out float var, out float cap){ // sizes and turns are chosen so that every pattern repeats after 4096 m, where the coordinates wrap
  vec4 ph = r.x*uSwX+r.z*uSwZ+uSwP, A = uSwA*cos(ph); float ex = clamp(D*.5,0.,1.), f0 = 1.-smoothstep(1200.,4200.,dist); vec2 s = vec2(dot(A,uSwX),dot(A,uSwZ))*ex*f0;
  float gust = .62+.76*vnoise(wf*.0021+uWind*uTime*.0016)*(.6+.8*vnoise(wf*.0093-uWind*uTime*.004)); var = .0011*uSea.y*uSea.y+.25*dot(uSwA*uSwA,uSwX*uSwX+uSwZ*uSwZ)*(1.-f0*f0); // capillaries, and the long waves far out
  vec3 g = vec3(.030*uSea.x, .052*uSea.x*mix(1.,gust,.5), .058*uSea.y*gust)*min(1.,.35+D);
  vec4 a = rip(w/204.8, uWvT.x), b = rip(vec2(w.x*.8+w.y*.6, w.y*.8-w.x*.6)/63.0154, uWvT.y), c = rip(vec2(w.x*.6-w.y*.8, w.y*.6+w.x*.8)/17.0667+vec2(.37,.11), uWvT.z);
  vec2 na = a.xy*2.-1., nb = b.xy*2.-1., nc = c.xy*2.-1.; nb = vec2(.8*nb.x-.6*nb.y, .6*nb.x+.8*nb.y); nc = vec2(.6*nc.x+.8*nc.y, .6*nc.y-.8*nc.x);
  s += (na*g.x+nb*g.y+nc*g.z)*3.1; vec3 l = max(vec3(2.*a.z-dot(na,na), 2.*b.z-dot(nb,nb), 2.*c.z-dot(nc,nc)), 0.); var += dot(l,g*g)*4.8;
  float g3 = .062*uSea.y*gust*min(1.,.35+D), k3 = smoothstep(150.,40.,dist); if (k3 > 0.) { vec4 d = rip(vec2(w.y*.96+w.x*.28, w.y*.28-w.x*.96)/4.31158, uWvT.w); vec2 nd = d.xy*2.-1.; nd = vec2(.28*nd.x-.96*nd.y, .96*nd.x+.28*nd.y); s += nd*g3*3.1*k3; var += max(2.*d.z-dot(nd,nd),0.)*g3*g3*4.8*k3; } var += g3*g3*(1.-k3);
  cap = smoothstep(.80,.93,b.w)*smoothstep(.52,.75,a.w)*uSea.x*uSea.x; return s;
}
// farmland seen from above: parcels in blocks, each with its own crop, earth banks between them and lanes around
vec3 parcels(vec2 w, float dist){
  vec2 c0 = w/1500.+(vec2(vnoise(w*.0013),vnoise(w*.0013+17.))-.5)*.7, C = floor(c0); float an = hash12(C+5.)*1.5-.75, co = cos(an), si = sin(an); vec2 p = vec2(co*w.x+si*w.y, co*w.y-si*w.x);
  float px = max(dist*.0011,.02), row = floor(p.y/96.); p.x += hash12(vec2(row,C.x))*60.; float bw = 168.+floor(hash12(vec2(row,C.y+9.))*3.)*42., bi = floor(p.x/bw); vec2 f = vec2(fract(p.x/bw)*bw, fract(p.y/96.)*96.); float hb = hash12(vec2(bi,row)+C*31.), pw = hb < .24 ? 21. : hb < .7 ? 30. : 42.; float pi = floor(f.x/pw), h = hash12(vec2(pi+bi*7.,row*3.)+C*13.), h2 = fract(h*57.31);
  vec3 t = h < .3 ? vec3(1.32,1.12,.86) : h < .5 ? vec3(1.02,.92,.82) : h < .66 ? vec3(.66,.94,.62) : h < .82 ? vec3(1.62,1.32,.66) : h < .95 ? vec3(.72,.66,.62) : vec3(2.5,2.62,2.9); t *= .86+.28*h2; // stubble, straw, winter barley, late rice, ploughed, plastic tunnels
  float ex = min(fract(f.x/pw),1.-fract(f.x/pw))*pw, lx = min(f.x,bw-f.x), ly = min(f.y,96.-f.y); float run = dot(vec2(f.x,f.y),h2 < .5 ? vec2(1.,0.) : vec2(0.,1.)); if (h > .3 && dist < 1500.) t *= 1.+.16*sin(run*(h > .95 ? 1.05 : 2.9))*smoothstep(1500.,300.,dist)*smoothstep(.5,.12,px); // furrows
  t = mix(t, vec3(.82,1.02,.62), (1.-smoothstep(.5,.5+px*1.4,ex))*min(1.,.8/px)*.9); float lane = (1.-smoothstep(1.7,1.7+px*1.4,min(lx,ly)))*min(1.,2.6/px); return mix(t, vec3(1.7,1.62,1.62), lane*.8);
}
#ifdef CUT
in vec3 vC; uniform highp sampler2DArray uCut;
#endif
void main(){
#ifdef CUT
  if (textureLod(uCut, vC, 0.).r < .5) discard; // the land ends at the wall of an open cut
#endif

  int g = vG, l = max(g-3,0); float dist = length(vP), m = g>=3 ? vM : 1.-uFade[3];
  vec2 uv = (vP.xz+uImgO[l])/(8192.*exp2(float(l))); vec3 alb = texture(uImg, vec3(uv,float(l))).rgb, msk = texture(uMask, vec3(uv,float(l))).rgb; float sd = (msk.r*255.-128.)*.75*exp2(float(l));
  if (m>0. && l<5) { vec2 u2 = (vP.xz+uImgO[l+1])/(8192.*exp2(float(l+1))); alb = mix(alb, texture(uImg, vec3(u2,float(l+1))).rgb, m); vec3 m2 = texture(uMask, vec3(u2,float(l+1))).rgb; sd = mix(sd,(m2.r*255.-128.)*.75*exp2(float(l+1)),m); msk = mix(msk,m2,m); }
  alb /= 1.25;
  vec3 n = nrm(g); if (vM>0. && g<8) n = mix(n, nrm(g+1), vM); n = normalize(n);
  vec3 v = -normalize(vP); vec2 w = vP.xz+uCamW.xz, wf = vP.xz+uCamF; float shadow = sunShadow(vP, n); vec3 col;
  // depth of the water here: from the surface itself where the ground is modelled, from the map further out
  float wet = g>=3 ? -sd*.16 : mix(vD, -sd*.16, m*step(1.5,float(g))), nat = step(17000.,wf.y)*(1.-step(17500.,wf.x)*step(wf.y,45000.)); float rag = (vnoise(w*.9)+vnoise(w*.23)*1.4-1.2)*mix(.05,.16,nat)*smoothstep(500.,100.,dist), pxw = max(fwidth(wet)*.75,.015), land = smoothstep(pxw,-pxw,wet+rag);
  if (land < .999) {
    float D = max(wet+rag,0.), var, cap, deep = max(-sd,0.); vec2 sl = seaSlope(w, wf, vP, dist, max(D,deep*.12), var, cap); vec3 wn = normalize(vec3(-sl.x,1.,-sl.y)); vec2 fl = normalize(v.xz+1e-4); float sg = sqrt(var);
    // seen flat across, the slopes that face away are hidden behind the others: the sea leans towards the eye
    vec3 nn = normalize(wn+vec3(fl.x,0.,fl.y)*sg*1.1*(1.-smoothstep(.05,.55,v.y))); float nv = clamp(dot(nn,v),.012,1.), F = .02+.98*pow(1.-nv, 5.*exp(-2.69*sg))/(1.+22.7*pow(sg,1.5)); vec3 r = reflect(-v,nn); r.y = abs(r.y)+.012; r = normalize(r);
    float al = max(sqrt(2.*var),.035); vec3 refl = envMap(r, clamp(sqrt(al)*.9,0.,.7)); vec2 sm = sunMask(vP); float sh = shadow*sm.x*sm.y, sy = max(uSunDir.y,0.); vec3 sunC = uSunE*transmittance(.001,uSunDir.y), h = normalize(v+uSunDir);
    float spec = min(D_GGX(saturate(dot(wn,h)),al)*V_Smith(nv,max(uSunDir.y,.03),al),700.)*max(uSunDir.y,.02); vec3 amb = ambientCube(vec3(0.,1.,0.)), day = amb+sunC*sy/PI*sh;
    // colour of the water itself: silt in the rivers, green in the bay, blue outside; the satellite shows where rivers carry mud into it
    float bay = smoothstep(.1,.35,uSea.z), oc = smoothstep(200.,5000.,deep)*mix(.35,1.,uSea.z); vec3 wc0 = mix(vec3(.034,.046,.033), mix(vec3(.013,.036,.036), uDeep, oc), bay); wc0 = mix(wc0, alb*.75, .28*(1.-oc)); vec3 ext = mix(vec3(1.25,.85,1.), vec3(.5,.17,.14), uSea.z)*1.9;
    vec3 T = exp(-ext*D*smoothstep(260.,60.,dist)-ext*D*2.*smoothstep(60.,260.,dist)), bedC = vec3(0.); if (T.g > .02) { vec4 q = texture(uDet, vec3(w*.42+sl*D*1.4, nat > .5 ? 4. : 2.)); bedC = mix(vec3(.062,.066,.045), vec3(.3,.26,.19), nat)*q.rgb*2.; }
    vec3 body = wc0*(1.-T)+bedC*T; float back = pow(saturate(dot(-v.xz, normalize(uSunDir.xz+1e-4))),3.)*saturate(dot(uSwA,sin(vP.x*uSwX+vP.z*uSwZ+uSwP))*1.8+.12)*smoothstep(400.,60.,dist)*(1.-v.y); body += vec3(.004,.034,.028)*back*bay*3.*sh; // light coming through the crests
    vec3 wc = body*day*(1.-F)+refl*F+sunC*spec*F_Schlick(vec3(.02),saturate(dot(v,h)))*sh;
    // foam: lace along the shore that comes in with the swash on open beaches, a few whitecaps in the wind
    float fn = vnoise(w*2.3+sl*2.)*.5+vnoise(w*6.1-sl*3.)*.3+vnoise(w*.7)*.35, run = fract(D*mix(1.6,.85,nat)+uTime*.075+vnoise(w*.05)*1.2), ln = smoothstep(.45,.95,run)*smoothstep(1.,.965,run)*smoothstep(1.7,.1,D)*nat*uSea.x, ed = smoothstep(.16,.0,D)*mix(.4,1.,nat);
    float foam = smoothstep(1.02,.52,fn+1.-max(ln,ed)*1.05)*smoothstep(700.,120.,dist)*.9+cap*smoothstep(.4,.8,fn)*smoothstep(2500.,300.,dist)*.75; col = mix(wc, .72*(amb+sunC*sy/PI*sh), saturate(foam));
    if (uNight > .01) col += lamps(vP,vec3(0.,1.,0.))*(body+.03);
  }
  if (land > .001) {
    float veg = msk.b, tree = msk.g, slope = 1.-n.y; Surf s; s.metal=0.; s.emit=vec3(0.); s.ao=1.; s.rough=.95; s.spec=.35; s.n=n; s.alb=alb;
    float lum = dot(alb,vec3(.3,.6,.1)); float hw = -wet, beach = nat*smoothstep(34.,12.,sd)*(1.-smoothstep(.12,.3,slope))*step(uCamAlt+vP.y,7.), bank = (1.-nat)*smoothstep(15.,8.,sd)*step(-9.,wet)*smoothstep(.055,.12,slope)*smoothstep(900.,300.,dist);
    if (dist < 1400. && uDetOn>.5) {
      float k = smoothstep(1400.,250.,dist), k2 = smoothstep(150.,30.,dist);
      // layers: 0 grass, 1 forest floor, 2 soil, 3 rock, 4 sand, 5 concrete/asphalt ground
      float rock = smoothstep(.18,.38,slope+vnoise(w*.05)*.08), grass = smoothstep(.55,.85,veg)*(1.-tree)*(1.-rock), forest = tree*(1.-rock), paved = smoothstep(.42,.12,veg)*(1.-rock)*(1.-tree), soil = saturate(1.-rock-grass-forest-paved);
      float W5[6]; rock *= 1.-bank; W5[0]=grass*(1.-bank); W5[1]=forest*(1.-bank); W5[2]=soil*(1.-beach)*(1.-bank); W5[3]=rock; W5[4]=beach; W5[5]=max(paved*(1.-beach),bank);
      vec4 dc = vec4(0.); vec3 dn = vec3(0.); float sum = 1e-4, dr = 0.;
      for (int i=0;i<6;i++) if (W5[i]>.02) {
        float sc = i==3 ? .125 : i==5 ? .25 : .5; float ly = i==5 ? 8. : float(i); vec3 q = vec3(w*sc,ly); vec4 a = texture(uDet,q), b = texture(uDet,vec3(w*sc*.125+.3,ly)); vec4 e = texture(uDet, q+vec3(0,0,12));
        float ww = W5[i]*(.35+a.a); dc += vec4(mix(b.rgb, a.rgb*b.rgb*2., .8), a.a)*ww; dn += (e.xyz*2.-1.)*ww; dr += e.w*ww; sum += ww;
      }
      dc /= sum; dn /= sum; dr /= sum; vec3 lotC = vec3(.085); float lotR = -1., bankR = -1.;
      if (paved > .05) { // every yard has its own surface, meeting at a joint
        vec2 q = mat2(.94,.34,-.34,.94)*w/vec2(13.,17.)+(vec2(vnoise(w*.021),vnoise(w*.021+9.))-.5)*1.6, id = floor(q), f = fract(q)-.5; float h1 = hash12(id+3.), h2 = hash12(id+41.), e = min(.5-abs(f.x),.5-abs(f.y))*13., px = max(fwidth(w.x),fwidth(w.y))+.004;
        float dirt = vnoise(w*.35)*.5+vnoise(w*1.7)*.3+vnoise(w*6.)*.2;
        if (h1 < .46) { lotC = mix(vec3(.062,.062,.066),vec3(.105,.104,.103),h2)*(.8+.4*dirt); lotR = .93; vec2 ps = q*vec2(4.7,1.)+.5; if (h2 > .55) { float ln = smoothstep(.055+px,.045,abs(fract(ps.x)-.5)*2.77)*step(abs(f.y),.33); lotC = mix(lotC, vec3(.5,.5,.48)*(.55+.45*dirt), ln*.85*k2); } }
        else if (h1 < .78) { vec2 j = abs(fract(w/2.9+h2)-.5)*2.9; float jt = 1.-smoothstep(.012,.02+px,1.45-max(j.x,j.y)); lotC = mix(vec3(.155,.153,.147),vec3(.215,.21,.2),h2)*(.74+.38*dirt)*mix(1.,.72,jt*k2); lotC = mix(lotC, vec3(.1,.095,.085), smoothstep(.62,.8,dirt)*.5); lotR = .85; }
        else if (h1 < .92) { vec2 b = w/vec2(.2,.1); b.x += floor(b.y)*.5; vec2 bf = min(fract(b),1.-fract(b))*vec2(.2,.1); float jt = smoothstep(.002,.006+px*.6,min(bf.x,bf.y)); vec3 c = h2<.4?vec3(.24,.17,.13):h2<.7?vec3(.2,.2,.195):vec3(.27,.24,.19); lotC = c*(.75+.4*hash12(floor(b)))*mix(1.,mix(.5,1.,jt),k2)*(.75+.35*dirt); lotR = .82; }
        else { lotC = vec3(.2,.188,.165)*(.6+.55*vnoise(w*9.))*(.8+.3*dirt); }
        lotC *= mix(.62,1.,smoothstep(.02,.1+px,e)); } vec3 base = (vec3(.064,.08,.034)*grass+vec3(.045,.05,.022)*forest+vec3(.16,.12,.08)*soil+vec3(.2,.18,.155)*rock+lotC*paved)/max(grass+forest+soil+rock+paved,.001);
      base *= mix(clamp(lum/max(dot(base,vec3(.3,.6,.1)),.01),.6,1.5), 1., saturate(paved*1.2)); base *= .8+.4*vnoise(w*.045); alb = mix(alb, base, mix(.72,.94,saturate(paved))*smoothstep(520.,90.,dist)*(1.-beach)); s.alb = mix(alb, alb*dc.rgb*2., k); // detail is stored around mid grey
      if (bank > .01) { // the slope towards the water: rows of concrete blocks, weathered, weeds in the joints, dark and green where the water reaches
        float row = max(hw,0.)/.42, al = abs(n.x) > abs(n.z) ? w.y : w.x, px = max(fwidth(row),1e-4), pa = max(fwidth(al),1e-4)/1.25; vec2 bq = vec2(al/1.25+floor(row)*.5, row), bf = min(fract(bq),1.-fract(bq)), id = floor(bq); float jt = max(smoothstep(.022+pa,.006,bf.x)*min(1.,.03/pa), smoothstep(.045+px,.012,bf.y)*min(1.,.06/px)), h1 = hash12(id+11.), gr = smoothstep(.45,.8,vnoise(w*.31)+vnoise(w*1.9)*.35)*smoothstep(.7,2.,hw)*(.25+.75*veg), st = vnoise(w*vec2(3.1,3.1))*.5+vnoise(w*11.)*.3+.2;
        vec3 bc = mix(vec3(.215,.208,.19),vec3(.30,.292,.27),h1)*(.62+.6*st); bc = mix(bc, vec3(.07,.07,.052), jt*.7); bc = mix(bc, vec3(.062,.08,.03)*(.6+.8*st), max(gr, jt*step(.4,h1)*smoothstep(.6,1.4,hw)*.6)); float wl = smoothstep(.75,.15,hw+vnoise(w*.8)*.35-.15); bc = mix(bc, vec3(.045,.052,.03)*(.6+.7*st), wl*.88); s.alb = mix(s.alb, bc, bank); s.n = normalize(mix(s.n, normalize(n+vec3(h1-.5,0.,hash12(id+3.)-.5)*.12), bank*.8)); bankR = mix(.88,.34,wl); }
      if (beach>.01) s.alb = mix(s.alb, vec3(.34,.285,.205)*dc.rgb*2., beach*k*.8);
      s.rough = mix(.95, clamp(dr,.35,1.), k); if (lotR > 0.) s.rough = mix(s.rough, lotR, paved*k); if (bankR > 0.) s.rough = mix(s.rough, bankR, bank); s.n = normalize(n + vec3(dn.x,0.,dn.y)*k*(.35+.65*k2)*.9);
      s.ao = mix(1., .55+.6*dc.a, k*.8);
    } else if (tree>.05) { // canopy breaks up the light from the air
      float cn = vnoise(w*.12)+vnoise(w*.31)*.6; s.ao = mix(1.,.72+.28*cn,tree*smoothstep(9000.,1500.,dist)); s.n = normalize(n+vec3(vnoise(w*.13+7.)-.5,0.,vnoise(w*.13+31.)-.5)*tree*.8*smoothstep(9000.,1500.,dist));
    }
    if (uWet>0.) { float pud = smoothstep(.55,.75,vnoise(w*.12)*.6+vnoise(w*.5)*.4)*(1.-veg)*uWet; s.alb *= mix(1.,.62,uWet*(1.-tree*.5)); s.rough = mix(s.rough, .5, uWet*.5); s.rough = mix(s.rough,.06,pud*step(.985,n.y)); s.n = mix(s.n, vec3(0,1,0), pud); s.spec=.5; }
    // crops only in open country, not on a lawn in town
    float crop = smoothstep(.2,.34,veg)*smoothstep(.2,.06,tree)*smoothstep(.05,.018,slope)*smoothstep(26.,70.,sd)*smoothstep(16000.,7000.,dist)*smoothstep(900.,500.,uCamAlt+vP.y); if (crop > .01) { int lc = min(l+3,5); vec3 mc = texture(uMask, vec3((vP.xz+uImgO[lc])/(8192.*exp2(float(lc))),float(lc))).rgb; crop *= smoothstep(.62,.8,mc.b)*smoothstep(.55,.3,mc.g); } if (crop>.01 && uFields>.0) { vec2 wf = vP.xz+uCamF; for (int i=0;i<3;i++) { vec2 a = wf-uRun[i].xy, b = uRun[i].zw-uRun[i].xy; float t = saturate(dot(a,b)/max(dot(b,b),1.)); crop *= smoothstep(540.,570.,length(a-b*t)); } vec2 isl = abs(wf-vec2(6500.,-500.)); crop *= step(1., max(isl.x/2700., isl.y/1700.)); if (crop>.01) s.alb *= mix(vec3(1.), parcels(wf,dist), crop*uFields); }
    float snow = smoothstep(.5,.62,lum); if (snow>0.) { s.rough = mix(s.rough,.55,snow); s.spec = .5; }
    // city glow at night when there is no geometry for it
    if (uNight>.01) { float city = smoothstep(.45,.1,msk.b)*smoothstep(1500.,6000.,dist); if (city>0.) { vec2 cc = floor(w/38.); float hh = hash12(cc); vec2 cf = fract(w/38.)-.5; s.emit += mix(vec3(1.,.62,.28),vec3(.85,.92,1.),step(.72,hash12(cc+7.)))*city*uNight*(.012+step(.55,hh)*exp(-dot(cf,cf)*26.)*.55); } }
    vec3 lc = shade(s, vP, v, shadow); col = land>.999 ? lc : mix(col, lc, land);
  }
  o = vec4(applyAP(max(col,vec3(0.)), vR), encD(vR));
}`;

export class Terrain {
  lv: Level[] = []; hTex: TexArray; nTex: TexArray; iTex: TexArray; mTex: TexArray; mesh: THREE.Mesh; mat: THREE.ShaderMaterial; geo: THREE.InstancedBufferGeometry; /** the pieces with an open cut in them are drawn with a shader that can leave parts out */ private cTex: TexArray; private geoC: THREE.InstancedBufferGeometry; private blkC = new Float32Array(160 * 4); private aBlkC: THREE.InstancedBufferAttribute; private meshC: THREE.Mesh; private cutB = [new Uint8Array(256), new Uint8Array(256)]; private cu: Cut = { a: new Uint8Array(N * N * 16), any: false }; private cutD = [0, 0];
  private blk = new Float32Array(1024 * 4); private aBlk: THREE.InstancedBufferAttribute; /** tiles that have arrived but are not in the picture yet; null marks open sea */ private store = new Map<string, TileData | null>(); private asked = new Map<string, number>();
  private idx = { near: new Set<string>(), mid: new Set<string>() }; carver: Carver | null = null; gmin = 0; frustum = new THREE.Frustum(); private box = new THREE.Box3();
  u: Record<string, THREE.IUniform>; ready = 0; private rows = new Uint8Array(N * N * 4);
  constructor(private r: THREE.WebGLRenderer, idx: { near: number[][]; mid: number[][] }) {
    const gl = r.getContext() as WebGL2RenderingContext;
    idx.near.forEach(([a, b]) => this.idx.near.add(a + '_' + b)); idx.mid.forEach(([a, b]) => this.idx.mid.add(a + '_' + b));
    this.hTex = new TexArray(r, W, W, G, gl.RG32F, gl.RG, gl.FLOAT, 1, false); this.nTex = new TexArray(r, W, W, G, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE); this.cTex = new TexArray(r, W * 4, W * 4, 2, gl.R8, gl.RED, gl.UNSIGNED_BYTE); for (const l of [0, 1]) this.cTex.fill(l, [1, 1, 1, 1]);
    this.iTex = new TexArray(r, 1024, 1024, NL, gl.SRGB8_ALPHA8, gl.RGBA, gl.UNSIGNED_BYTE, 6, true, 8); this.mTex = new TexArray(r, 512, 512, NL, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE);
    for (let l = 0; l < NL; l++) { this.iTex.fill(l, SEA); this.mTex.fill(l, [0, 0, .3, 1]); }
    for (let g = 0; g < G; g++) { this.lv.push({ s: 4 * 2 ** g, T: 256 * 2 ** g, h: new Float32Array(W * W), d: new Float32Array(W * W), m: g >= D0 ? new Uint8Array(512 * 512 * 4) : null, own: new Int32Array(32).fill(-1e9), old: new Uint8Array(16), prov: new Uint8Array(16), ti: 1e9, tj: 1e9, fade: 0, on: g >= D0, dirty: 0, rough: 16 }); this.hTex.put(0, 0, g, W, W, new Float32Array(W * W * 2)); this.nTex.fill(g, [.5, .5, 1, 1]); }
    this.geo = new THREE.InstancedBufferGeometry(); this.aBlk = new THREE.InstancedBufferAttribute(this.blk, 4); this.aBlk.setUsage(THREE.DynamicDrawUsage); this.geo.setAttribute('aBlk', this.aBlk); this.grid(); this.geoC = new THREE.InstancedBufferGeometry(); this.aBlkC = new THREE.InstancedBufferAttribute(this.blkC, 4); this.aBlkC.setUsage(THREE.DynamicDrawUsage); this.geoC.setAttribute('aBlk', this.aBlkC); this.geoC.setAttribute('position', this.geo.getAttribute('position')); this.geoC.setIndex(this.geo.getIndex());
    this.u = { ...U, uH: { value: this.hTex.tex }, uNrm: { value: this.nTex.tex }, uCut: { value: this.cTex.tex }, uImg: { value: this.iTex.tex }, uMask: { value: this.mTex.tex }, uWave: { value: null }, ...swell.u, uDetOn: { value: 0 }, uFields: { value: 1 }, uCamF: { value: new THREE.Vector2() }, uRun: { value: [0, 1, 2].map(() => new THREE.Vector4(1e6, 1e6, 1e6, 1e6)) }, uDeep: { value: new THREE.Vector3(.004, .017, .026) },
      uCell: { value: new Int32Array(18) }, uFrac: { value: new Float32Array(18) }, uFade: { value: new Float32Array(9) }, uStep: { value: tier.terrainHalf ? 2 : 1 }, uImgO: { value: new Float32Array(12) }, uNrmO: { value: new Float32Array(18) }, uCrater: { value: Array.from({ length: 8 }, () => new THREE.Vector4(0, 0, 0, 0)) } };
    this.mat = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: VERT, fragmentShader: FRAG, uniforms: this.u, side: THREE.FrontSide });
    this.mesh = new THREE.Mesh(this.geo, this.mat); this.mesh.frustumCulled = false; this.mesh.matrixAutoUpdate = false; this.meshC = new THREE.Mesh(this.geoC, new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, defines: { CUT: 1 }, vertexShader: VERT, fragmentShader: FRAG, uniforms: this.u, side: THREE.FrontSide })); this.meshC.frustumCulled = false; this.meshC.matrixAutoUpdate = false; this.meshC.visible = false; this.mesh.add(this.meshC);
  }
  private grid() {
    const st = tier.terrainHalf ? 2 : 1, n = 32 / st, p: number[] = [], ix: number[] = [];
    for (let z = 0; z <= n; z++) for (let x = 0; x <= n; x++) p.push(x, 0, z);
    for (let z = 0; z < n; z++) for (let x = 0; x < n; x++) { const a = z * (n + 1) + x, b = a + 1, c = a + n + 1, d = c + 1; ix.push(a, d, b, a, c, d); }
    this.geo.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); this.geo.setIndex(ix);
  }
  // ---------------- streaming
  private need(l: number, i: number, j: number, prio: () => number): TileData | null | undefined {
    const n = 128 >> l; if (i < 0 || j < 0 || i >= n || j >= n) return null;
    const k = l + '_' + i + '_' + j; const t = this.store.get(k); if (t !== undefined) { if (t) this.fresh.set(k, performance.now()); return t; }
    let f = 'w.json'; if (l === 2) { const id = (i >> 2) + '_' + (j >> 2); if (!this.idx.mid.has(id)) return null; f = `m_${id}.json`; } else if (l < 2) { const sh = 2 - l, id = (i >> sh) + '_' + (j >> sh); if (!this.idx.near.has(id)) return null; f = `n_${id}.json`; }
    if (!this.asked.has(k)) { this.asked.set(k, performance.now()); loadTile(f, k, prio).then((t) => { this.store.set(k, t); this.asked.delete(k); if (t) this.fresh.set(k, performance.now()); }).catch((e) => { console.warn('tile', f, k, String(e)); setTimeout(() => this.asked.delete(k), 4000); }); }
    return undefined;
  }
  private fresh = new Map<string, number>(); private free(k: string) { const d = this.store.get(k); if (!d) return; if ('close' in d.bmp) d.bmp.close(); this.store.delete(k); this.fresh.delete(k); }
  /** tiles nobody has asked for lately */
  private evict() { const now = performance.now(); for (const [k, t] of this.fresh) if (now - t > 6000) this.free(k); }
  patches: Patch[] = []; private cv: HTMLCanvasElement | null = null;
  private patch(g: number, i: number, j: number, h: Float32Array | null, d: TileData | null): { h: Float32Array; d: TileData } | null {
    const L = this.lv[g], x0 = -HALF + i * L.T, z0 = -HALF + j * L.T, P = this.patches.filter((p) => p.x1 > x0 && p.x0 < x0 + L.T && p.z1 > z0 && p.z0 < z0 + L.T); if (!P.length) return null; const H = h ? h.slice() : new Float32Array(N * N), m = d ? d.m.slice() : seaMask.slice(), q = .75 * 2 ** (g - D0), o = { sd: 0, tree: 0, veg: 0 };
    for (const p of P) { for (let y = 0, k = 0; y < N; y++) for (let x = 0; x < N; x++, k++) H[k] = p.h(x0 + x * L.s, z0 + y * L.s, L.s, H[k]); if (p.mask) for (let y = 0, k = 0; y < 128; y++) for (let x = 0; x < 128; x++, k += 4) { o.sd = (m[k] - 128) * q; o.tree = m[k + 1] / 255; o.veg = m[k + 2] / 255; p.mask(x0 + (x + .5) * L.T / 128, z0 + (y + .5) * L.T / 128, o); m[k] = Math.max(0, Math.min(255, o.sd / q + 128)); m[k + 1] = o.tree * 255; m[k + 2] = o.veg * 255; } }
    const cv = this.cv ??= Object.assign(document.createElement('canvas'), { width: 256, height: 256 }), c = cv.getContext('2d')!; if (d) c.drawImage(d.bmp as CanvasImageSource, 0, 0, 256, 256); else { c.fillStyle = `rgb(${seaImg[0]},${seaImg[1]},${seaImg[2]})`; c.fillRect(0, 0, 256, 256); } for (const p of P) p.paint?.(c, x0, z0, 256 / L.T); return { h: H, d: { ...(d || {}), m, bmp: cv } as unknown as TileData };
  }
  private rg = new Float32Array(N * N * 2); private dw = new Float32Array(N * N);
  /** heights and water depths of one tile into the level and onto the graphics card */
  private store2(g: number, i: number, j: number, h: Float32Array | null, w: Float32Array) { const L = this.lv[g], sx = (i & 3) * N, sz = (j & 3) * N, q = this.rg; for (let y = 0, k = 0; y < N; y++) { const o = (sz + y) * W + sx; if (h) L.h.set(h.subarray(k, k + N), o); else L.h.fill(0, o, o + N); L.d.set(w.subarray(k, k + N), o); for (let x = 0; x < N; x++, k++) { q[k * 2] = h ? h[k] : 0; q[k * 2 + 1] = w[k]; } } this.hTex.put(sx, sz, g, N, N, q); L.dirty |= 1 << ((j & 3) * 4 + (i & 3)); }
  /** the open cuts of one tile: which quarters hold any, and the distances for the shader */
  private cutOut(g: number, i: number, j: number, c: Uint8Array | null) {
    if (g > 1) return; const M = N * 4, t = (j & 3) * 4 + (i & 3), F = this.cutB[g], q = N / 16, bx = (i & 3) * q, bz = (j & 3) * q, had = this.cutD[g] >> t & 1; if (!c && !had) return; let any = false; for (let z = 0; z < q; z++) for (let x = 0; x < q; x++) { let on = 0; if (c) for (let v = Math.max(0, z * 64 - 1); v <= Math.min(M - 1, z * 64 + 64) && !on; v++) for (let u = Math.max(0, x * 64 - 1), e = Math.min(M - 1, x * 64 + 64); u <= e; u++) if (c[v * M + u] < 129) { on = 1; break; } F[(bz + z) * 16 + bx + x] = on; if (on) any = true; } if (any || had) this.cTex.put((i & 3) * M, (j & 3) * M, g, M, M, any ? c! : this.cu.a.fill(255)); this.cutD[g] = this.cutD[g] & ~(1 << t) | (any ? 1 << t : 0);
  }
  private place(g: number, i: number, j: number, h: Float32Array | null, d: TileData | null, w?: Float32Array) {
    if (g >= D0 && this.patches.length) { const q = this.patch(g, i, j, h, d); if (q) { h = q.h; d = q.d; } }
    const L = this.lv[g]; if (!w) { w = this.dw; const m = d?.m, q = -.75 * .16 * 2 ** (g - D0); for (let y = 0, k = 0; y < N; y++) for (let x = 0; x < N; x++, k++) w[k] = m ? Math.max(-9, Math.min(9, (m[(y * 256 + x * 2) * 4] - 128) * q)) : 9; } this.store2(g, i, j, h, w);
    if (g >= D0) {
      const l = g - D0, mx = (i & 3) * 128, mz = (j & 3) * 128, M = L.m!;
      const m = d?.m ?? null; for (let y = 0; y < 128; y++) { const o = ((mz + y) * 512 + mx) * 4; if (m) M.set(m.subarray(y * 512, y * 512 + 512), o); else for (let x = 0; x < 128; x++) { M[o + x * 4] = 0; M[o + x * 4 + 1] = 0; M[o + x * 4 + 2] = 76; M[o + x * 4 + 3] = 255; } }
      this.mTex.put(mx, mz, l, 128, 128, m ?? seaMask); const ix = (i & 3) * 256, iz = (j & 3) * 256;
      if (d) this.iTex.putImage(ix, iz, l, d.bmp as TexImageSource, 256, 256); else this.iTex.put(ix, iz, l, 256, 256, seaImg); this.iTex.mips(ix, iz, l, 256, 6);
    }
    L.own[((j & 3) * 4 + (i & 3)) * 2] = i; L.own[((j & 3) * 4 + (i & 3)) * 2 + 1] = j; L.old[(j & 3) * 4 + (i & 3)] = 0; L.prov[(j & 3) * 4 + (i & 3)] = 0;
    if (g >= D0) { // whatever finer level had to make do with less looks again
      const x0 = i * L.T - HALF, z0 = j * L.T - HALF; if (g === D0) this.touch(x0 - 70, z0 - 70, x0 + L.T + 70, z0 + L.T + 70);
      for (let q = D0; q < g; q++) { const F = this.lv[q]; for (let k = 0; k < 16; k++) { if (!F.prov[k] || F.own[k * 2] < -1e8) continue; const a = F.own[k * 2] * F.T - HALF, b = F.own[k * 2 + 1] * F.T - HALF; if (a < x0 + L.T && a + F.T > x0 && b < z0 + L.T && b + F.T > z0) F.prov[k] = 2; } }
    }
  }
  private th = new Float32Array(N * N); private tm = new Uint8Array(128 * 128 * 4);
  /** stands in for a tile that is still on its way: the next coarser level, drawn finer. Nothing under the wheels is ever missing, it only becomes sharper */
  private fill(g: number, i: number, j: number) {
    const L = this.lv[g], P = this.lv[g + 1], q = P.h, p = P.d, h = this.th, w = this.dw, k = (j & 3) * 4 + (i & 3);
    for (let y = 0, n = 0; y < N; y++) { const v = j * N + y, v0 = v >> 1, oy = v & 1, a = (v0 & 255) * W, b = ((v0 + oy) & 255) * W; for (let x = 0; x < N; x++, n++) { const u = i * N + x, u0 = u >> 1, ox = u & 1, e = a + (u0 & 255), f = b + ((u0 + ox) & 255); h[n] = ox | oy ? (q[e] + q[f]) / 2 : q[e]; w[n] = ox | oy ? (p[e] + p[f]) / 2 : p[e]; } }
    this.store2(g, i, j, h, w); this.cutOut(g, i, j, null);
    if (g >= D0) {
      const l = g - D0, S = P.m!, M = L.m!, m = this.tm, mx = (i & 3) * 128, mz = (j & 3) * 128;
      for (let y = 0, n = 0; y < 128; y++) { const v = (j * 128 + y + .5) / 2 - .5, v0 = Math.floor(v), t = v - v0, a = (v0 & 511) * 512, b = ((v0 + 1) & 511) * 512; for (let x = 0; x < 128; x++, n += 4) { const u = (i * 128 + x + .5) / 2 - .5, u0 = Math.floor(u), f = u - u0, c = u0 & 511, d = (u0 + 1) & 511, w0 = (1 - f) * (1 - t), w1 = f * (1 - t), w2 = (1 - f) * t, w3 = f * t, p0 = (a + c) * 4, p1 = (a + d) * 4, p2 = (b + c) * 4, p3 = (b + d) * 4; const sd = S[p0] * w0 + S[p1] * w1 + S[p2] * w2 + S[p3] * w3; m[n] = Math.max(0, Math.min(255, (sd - 128) * 2 + 128)); m[n + 1] = S[p0 + 1] * w0 + S[p1 + 1] * w1 + S[p2 + 1] * w2 + S[p3 + 1] * w3; m[n + 2] = S[p0 + 2] * w0 + S[p1 + 2] * w1 + S[p2 + 2] * w2 + S[p3 + 2] * w3; m[n + 3] = 255; } M.set(m.subarray(y * 512, y * 512 + 512), ((mz + y) * 512 + mx) * 4); }
      this.mTex.put(mx, mz, l, 128, 128, m); const ix = (i & 3) * 256, iz = (j & 3) * 256; this.iTex.blit(l + 1, (i & 7) * 128, (j & 7) * 128, 128, l, ix, iz, 256); this.iTex.mips(ix, iz, l, 256, 6);
    }
    L.own[k * 2] = i; L.own[k * 2 + 1] = j; L.prov[k] = 1; L.old[k] = g < D0 ? 1 : 0;
  }
  /** slopes of one tile and a rim of one point around it */
  private normals(g: number, k: number) {
    const L = this.lv[g], h = L.h, s = L.s, X = (k & 3) * N - 1, Z = (k >> 2) * N - 1, cut = (o: number): [number, number][] => (o < 0 ? [[255, 1], [0, N + 1]] : o + N + 2 > W ? [[o, W - o], [0, o + N + 2 - W]] : [[o, N + 2]]);
    for (const [z0, nz] of cut(Z)) for (const [x0, nx] of cut(X)) {
      const out = new Uint8Array(nx * nz * 4); let n = 0;
      for (let y = 0; y < nz; y++) { const z = z0 + y, zm = ((z - 1) & 255) * W, zp = ((z + 1) & 255) * W, zc = z * W; for (let q = 0; q < nx; q++, n += 4) { const x = x0 + q, dx = (h[zc + ((x + 1) & 255)] - h[zc + ((x - 1) & 255)]) / (2 * s), dz = (h[zp + x] - h[zm + x]) / (2 * s), t = 1 / Math.sqrt(1 + dx * dx + dz * dz); out[n] = (-dx * t * .5 + .5) * 255 + .5; out[n + 1] = (-dz * t * .5 + .5) * 255 + .5; out[n + 2] = (t * .5 + .5) * 255 + .5; out[n + 3] = 255; } }
      this.nTex.put(x0, z0, g, nx, nz, out);
    }
  }
  /** synthesised tile: smooth interpolation of the 32 m data + micro relief + roads */
  private synth(g: number, i: number, j: number): Float32Array {
    const L = this.lv[g], s = L.s, x0 = -HALF + i * L.T, z0 = -HALF + j * L.T, D = this.lv[D0], out = new Float32Array(N * N), w = this.sw;
    for (let y = 0, k = 0; y < N; y++) for (let x = 0; x < N; x++, k++) out[k] = this.cubic(D, x0 + x * s, z0 + y * s);
    const wet = this.shore(x0, z0, s, L.T, out); this.cu.any = false; this.carver?.carve(x0, z0, s, N, out, g < 2 ? this.cu : null); if (!wet) { w.fill(-9); return out; }
    // water lies level; an embankment that was cut in stands out of it, low land behind the bank stays dry
    for (let k = 0; k < N * N; k++) { const l = this.lw[k]; if (l < -1e8) { w[k] = -9; continue; } let d = l - out[k]; const sd = this.ls[k]; if (sd > 2) d = Math.min(d, -.05 - sd * .02); w[k] = Math.max(-9, Math.min(9, d)); if (d > 0) out[k] = l; } return out;
  }
  private sw = new Float32Array(N * N); private lw = new Float32Array(N * N); private ls = new Float32Array(N * N); private lev = new Float32Array(48 * 48);
  /** Water in a tile of the fine levels: how high it stands (lw), how far the shore is (ls), the bed below it, and the bank: a stone slope along built-up shores and rivers, a flat beach along the open coast. False where the tile is dry.
   *  The data has a height every 32 m, so without this the water would climb up its own banks. */
  private shore(x0: number, z0: number, s: number, T: number, out: Float32Array): boolean {
    const D = this.lv[D0], M = D.m!, a0 = Math.floor((x0 + HALF) / 16) - 3, b0 = Math.floor((z0 + HALF) / 16) - 3, mn = Math.ceil(T / 16) + 7; let lo = 255; for (let y = 0; y < mn; y++) { const o = ((b0 + y) & 511) * 512; for (let x = 0; x < mn; x++) { const v = M[(o + ((a0 + x) & 511)) * 4]; if (v < lo) lo = v; } } if (lo > 133) return false;
    const P = 4, n = T / 32 + 2 * P + 1, i0 = Math.round((x0 + HALF) / 32) - P, j0 = Math.round((z0 + HALF) / 32) - P, lev = this.lev, md = (u: number, v: number) => M[((v & 511) * 512 + (u & 511)) * 4], sd32 = (a: number, b: number) => ((md(a * 2, b * 2) + md(a * 2 - 1, b * 2) + md(a * 2, b * 2 - 1) + md(a * 2 - 1, b * 2 - 1)) / 4 - 128) * .75;
    for (const lim of [-14, -4]) { let any = 0; for (let j = 0, k = 0; j < n; j++) for (let i = 0; i < n; i++, k++) { const w = sd32(i0 + i, j0 + j) < lim; lev[k] = w ? D.h[((j0 + j) & 255) * W + ((i0 + i) & 255)] : -1e9; if (w) any++; } if (any) break; }
    for (let q = 0; q <= P; q++) { const c = lev.slice(0, n * n); for (let j = 0, k = 0; j < n; j++) for (let i = 0; i < n; i++, k++) { if (c[k] > -1e8) continue; let t = 0, m = 0; for (let b = Math.max(0, j - 1); b <= Math.min(n - 1, j + 1); b++) for (let a = Math.max(0, i - 1); a <= Math.min(n - 1, i + 1); a++) { const v = c[b * n + a]; if (v > -1e8) { t += v; m++; } } if (m) lev[k] = t / m; } }
    for (let y = 0, k = 0; y < N; y++) for (let x = 0; x < N; x++, k++) {
      const X = x0 + x * s, Z = z0 + y * s, u = (X + HALF) / 16 - .5, v = (Z + HALF) / 16 - .5, iu = Math.floor(u), iv = Math.floor(v), f = u - iu, t = v - iv, A = md(iu, iv), B = md(iu + 1, iv), C = md(iu, iv + 1), E = md(iu + 1, iv + 1), sd = ((A + (B - A) * f) * (1 - t) + (C + (E - C) * f) * t - 128) * .75; this.ls[k] = sd; if (sd > 44) { this.lw[k] = -1e9; continue; }
      const p = (X + HALF) / 32 - i0, q = (Z + HALF) / 32 - j0, ip = Math.min(n - 2, Math.floor(p)), iq = Math.min(n - 2, Math.floor(q)), fp = p - ip, fq = q - iq; let w = 0, wt = 0; for (let c = 0; c < 4; c++) { const l = lev[(iq + (c >> 1)) * n + ip + (c & 1)], h = (c & 1 ? fp : 1 - fp) * (c >> 1 ? fq : 1 - fq); if (l > -1e8) { w += l * h; wt += h; } } const hl = out[k];
      if (wt < .02) { /* a brook too narrow to have a level of its own runs where the land lets it */ this.lw[k] = sd < 0 ? hl : -1e9; if (sd < 0) out[k] = hl - bed(-sd); continue; } w /= wt; this.lw[k] = w; if (sd <= 0) { out[k] = w - bed(-sd); continue; }
      const gx = ((B - A) * (1 - t) + (E - C) * t) * .75 / 16, gz = ((C - A) * (1 - f) + (E - B) * f) * .75 / 16, gl = Math.hypot(gx, gz), hin = gl > .35 ? this.cubic(D, X + gx / gl * (44 - sd), Z + gz / gl * (44 - sd)) : hl, veg = md2(M, iu + (f > .5 ? 1 : 0), iv + (t > .5 ? 1 : 0)) / 255, nat = coast(X, Z), wd = 5 + 6 * veg, st = sst(0, wd, sd);
      const quay = w + Math.max(.45, Math.min(4.6, Math.min(hin, hl + 4) - w)), top = Math.max(hl, nat > .5 ? w - .1 + sd * .07 : quay), full = w - .3 + (top - w + .3) * (nat > .5 ? sst(0, 16, sd) * .4 + .6 * Math.min(1, sd / 16) : st); out[k] = full + (hl - full) * sst(18, 44, sd);
    }
    return true;
  }
  private cubic(L: Level, x: number, z: number) {
    const u = (x + HALF) / L.s, v = (z + HALF) / L.s, i = Math.floor(u), j = Math.floor(v), f = u - i, t = v - j, h = L.h; let r = 0;
    const a0 = f * (-.5 + f * (1 - .5 * f)), a1 = 1 + f * f * (-2.5 + 1.5 * f), a2 = f * (.5 + f * (2 - 1.5 * f)), a3 = f * f * (-.5 + .5 * f), b0 = t * (-.5 + t * (1 - .5 * t)), b1 = 1 + t * t * (-2.5 + 1.5 * t), b2 = t * (.5 + t * (2 - 1.5 * t)), b3 = t * t * (-.5 + .5 * t);
    for (let q = 0; q < 4; q++) { const o = ((j - 1 + q) & 255) * W, w = q === 0 ? b0 : q === 1 ? b1 : q === 2 ? b2 : b3; r += w * (a0 * h[o + ((i - 1) & 255)] + a1 * h[o + (i & 255)] + a2 * h[o + ((i + 1) & 255)] + a3 * h[o + ((i + 2) & 255)]); }
    return r;
  }
  /** new roads arrived in a rectangle: cut the ground there again, piece by piece, while the old pieces stay in the picture */
  touch(x0: number, z0: number, x1: number, z1: number) { for (let g = 0; g < D0; g++) { const L = this.lv[g]; for (let k = 0; k < 16; k++) { const a = L.own[k * 2] * L.T - HALF, b = L.own[k * 2 + 1] * L.T - HALF; if (L.own[k * 2] > -1e8 && a < x1 && a + L.T > x0 && b < z1 && b + L.T > z0) L.old[k] = 1; } } }
  // ---------------- queries
  /** water depth at the point height() was last asked for, m; negative on land */ dep = -9;
  /** height of ground or water from the finest loaded level */
  height(x: number, z: number): number {
    for (let g = 0; g < G; g++) { const L = this.lv[g]; if (L.fade < .99 && g < G - 1) continue; const u = (x + HALF) / L.s, v = (z + HALF) / L.s, i = Math.floor(u), j = Math.floor(v), ti = Math.floor(i / N), tj = Math.floor(j / N), k = ((tj & 3) * 4 + (ti & 3)) * 2;
      if (L.own[k] !== ti || L.own[k + 1] !== tj) continue; const ii = Math.floor((i + 1) / N), jj = Math.floor((j + 1) / N), k2 = ((jj & 3) * 4 + (ii & 3)) * 2; if (L.own[k2] !== ii || L.own[k2 + 1] !== jj) continue;
      const f = u - i, t = v - j, h = L.h, a = h[(j & 255) * W + (i & 255)], b = h[(j & 255) * W + ((i + 1) & 255)], c = h[((j + 1) & 255) * W + (i & 255)], d = h[((j + 1) & 255) * W + ((i + 1) & 255)];
      const p = L.d, a1 = p[(j & 255) * W + (i & 255)], b1 = p[(j & 255) * W + ((i + 1) & 255)], c1 = p[((j + 1) & 255) * W + (i & 255)], d1 = p[((j + 1) & 255) * W + ((i + 1) & 255)]; this.dep = f > t ? a1 + (b1 - a1) * f + (d1 - b1) * t : a1 + (d1 - c1) * f + (c1 - a1) * t;
      return f > t ? a + (b - a) * f + (d - b) * t : a + (d - c) * f + (c - a) * t; }
    this.dep = -9; return 0;
  }
  /** the ground under the water as well */
  bed(x: number, z: number) { const y = this.height(x, z); return y - Math.max(0, this.dep); }
  /** natural ground from the data levels only */
  raw(x: number, z: number): number {
    for (let g = D0; g < G; g++) { const L = this.lv[g], u = (x + HALF) / L.s, v = (z + HALF) / L.s, i = Math.floor(u), j = Math.floor(v); let ok = true; for (const [a, b] of [[i - 1, j - 1], [i + 2, j - 1], [i - 1, j + 2], [i + 2, j + 2]]) { const ti = Math.floor(a / N), tj = Math.floor(b / N), k = ((tj & 3) * 4 + (ti & 3)) * 2; if (L.own[k] !== ti || L.own[k + 1] !== tj) { ok = false; break; } } if (ok) return this.cubic(L, x, z); }
    return 0;
  }
  /** 67x67 heights every 32 m from (x0-512, z0-512) and 64x64 vegetation every 16 m from (x0, z0) */
  block(x0: number, z0: number): { h: Float32Array; veg: Uint8Array } {
    const n = 67, h = new Float32Array(n * n), veg = new Uint8Array(4096), L = this.lv[D0], fine = this.has(x0 - 512, z0 - 512, x0 + 1632, z0 + 1632); const i0 = Math.round((x0 - 512 + HALF) / 32), j0 = Math.round((z0 - 512 + HALF) / 32);
    for (let j = 0, k = 0; j < n; j++) for (let i = 0; i < n; i++, k++) h[k] = fine ? L.h[((j0 + j) & 255) * W + ((i0 + i) & 255)] : this.raw(x0 - 512 + i * 32, z0 - 512 + j * 32);
    if (fine) { const a = Math.round((x0 + HALF) / 16), b = Math.round((z0 + HALF) / 16), M = L.m!; for (let j = 0, k = 0; j < 64; j++) for (let i = 0; i < 64; i++, k++) veg[k] = M[(((b + j) & 511) * 512 + ((a + i) & 511)) * 4 + 2]; } else { const o = { sd: 0, tree: 0, veg: 0 }; for (let j = 0, k = 0; j < 64; j++) for (let i = 0; i < 64; i++, k++) veg[k] = this.mask(x0 + i * 16 + 8, z0 + j * 16 + 8, o).veg * 255; }
    return { h, veg };
  }
  /** 64x64 tree cover every 16 m from (x0, z0), or null while the data is still on its way */
  /** tree cover on a 16 m grid for a 1 km square; 1 = nothing may grow there */
  trees(x0: number, z0: number): Uint8Array | null {
    const L = this.lv[D0]; if (!this.has(x0, z0, x0 + 1023, z0 + 1023)) return null; const a = Math.round((x0 + HALF) / 16), b = Math.round((z0 + HALF) / 16), M = L.m!, o = new Uint8Array(4096); for (let j = 0, k = 0; j < 64; j++) for (let i = 0; i < 64; i++, k++) { const q = (((b + j) & 511) * 512 + ((a + i) & 511)) * 4; o[k] = M[q] < 136 ? 1 : M[q + 1]; } return o;
  }
  /** the finest level that reaches this far has its own data there, not a stand-in */
  fit(x0: number, z0: number, x1: number, z1: number) { for (let g = D0; g < G; g++) { const L = this.lv[g], ci = Math.floor((cam.x + HALF) / L.T + .5), cj = Math.floor((cam.z + HALF) / L.T + .5); if (Math.floor((x0 + HALF) / L.T) < ci - 2 || Math.floor((x1 + HALF) / L.T) > ci + 1 || Math.floor((z0 + HALF) / L.T) < cj - 2 || Math.floor((z1 + HALF) / L.T) > cj + 1) continue; return this.has(x0, z0, x1, z1, g); } return true; }
  /** real data (of level 3, if not said otherwise) present for a rectangle */
  has(x0: number, z0: number, x1: number, z1: number, g = D0) { const L = this.lv[g]; for (let tj = Math.floor((z0 + HALF) / L.T); tj <= Math.floor((z1 + HALF) / L.T); tj++) for (let ti = Math.floor((x0 + HALF) / L.T); ti <= Math.floor((x1 + HALF) / L.T); ti++) { const k = ((tj & 3) * 4 + (ti & 3)) * 2; if (L.own[k] !== ti || L.own[k + 1] !== tj || L.prov[k >> 1]) return false; } return true; }
  bedNormal(x: number, z: number, out: THREE.Vector3, e = 3) { return out.set(this.bed(x - e, z) - this.bed(x + e, z), 2 * e, this.bed(x, z - e) - this.bed(x, z + e)).normalize(); }
  normal(x: number, z: number, out: THREE.Vector3, e = 3) { return out.set(this.height(x - e, z) - this.height(x + e, z), 2 * e, this.height(x, z - e) - this.height(x, z + e)).normalize(); }
  /** mask at a point: r water distance (m, positive land), g trees 0..1, b vegetation 0..1 */
  mask(x: number, z: number, out: { sd: number; tree: number; veg: number }) {
    for (let l = 0; l < NL; l++) { const L = this.lv[l + D0], ti = Math.floor((x + HALF) / L.T), tj = Math.floor((z + HALF) / L.T), k = ((tj & 3) * 4 + (ti & 3)) * 2; if (L.own[k] !== ti || L.own[k + 1] !== tj) continue;
      const u = (x + HALF) / L.T * 128 - .5, v = (z + HALF) / L.T * 128 - .5, i = Math.floor(u), j = Math.floor(v), f = u - i, t = v - j, M = L.m!, q = (a: number, b: number, c: number) => M[((b & 511) * 512 + (a & 511)) * 4 + c], bl = (c: number) => (q(i, j, c) * (1 - f) + q(i + 1, j, c) * f) * (1 - t) + (q(i, j + 1, c) * (1 - f) + q(i + 1, j + 1, c) * f) * t;
      out.sd = (bl(0) - 128) * .75 * 2 ** l; out.tree = bl(1) / 255; out.veg = bl(2) / 255; return out; }
    out.sd = -500; out.tree = 0; out.veg = .3; return out;
  }
  // ---------------- per frame
  instant = false; private vx = 0; private vz = 0; private px = 0; private pz = 0; private eT = 2;
  /** runways (x0, z0, x1, z1): no crops beside them */ runs: number[][] = []; private rT = 0;
  /** what water lies around the eye: river, bay or ocean, and how far its shore is */
  private look() { let n = 0, lo = 1e9, open = 0, near = 1e9; const L = this.lv[D0 + 3], M = L.m!; for (const r of [0, 70, 180, 420, 900, 1800]) for (let a = 0; a < (r ? 8 : 1); a++) { const x = cam.x + Math.sin(a * .7854) * r, z = cam.z + Math.cos(a * .7854) * r, y = this.height(x, z); if (this.dep < .1) continue; n++; if (r < near + 300) lo = Math.min(lo, y); near = Math.min(near, r); const u = Math.floor((x + HALF) / 128), v = Math.floor((z + HALF) / 128); open = Math.max(open, (128 - M[((v & 511) * 512 + (u & 511)) * 4]) * 6); } return n ? { kind: lo > .3 ? 0 : cam.z > 40000 || Math.abs(cam.x) > 90000 || cam.z < -60000 ? 2 : 1, open } : null; }
  update(dt: number, camera: THREE.PerspectiveCamera, speed: number) {
    if (this.instant) swell.snap(); swell.update(Math.min(dt, .1), cam.x, cam.z, () => this.look());
    this.u.uCamF.value.set(cam.x, cam.z); if ((this.rT -= dt) <= 0 && this.runs.length) { this.rT = 1; const D = (r: number[]) => { const u = r[2] - r[0], v = r[3] - r[1], t = Math.max(0, Math.min(1, ((cam.x - r[0]) * u + (cam.z - r[1]) * v) / (u * u + v * v))); return Math.hypot(r[0] + u * t - cam.x, r[1] + v * t - cam.z); }; [...this.runs].sort((p, q) => D(p) - D(q)).slice(0, 3).forEach((r, i) => this.u.uRun.value[i].set(r[0], r[1], r[2], r[3])); }
    const agl = cam.y - this.height(cam.x, cam.z); this.gmin = agl > 5000 ? 4 : agl > 1500 || speed > 420 ? 3 : agl > 500 || speed > 200 ? 2 : agl > 180 ? 1 : 0; const t0 = performance.now(), late = () => !this.instant && performance.now() - t0 > 3.5; let budget = this.instant ? 999 : 4, waiting = 0; if (this.instant) dt = 9;
    { const q = Math.min(1, dt * 1.5), vx = (cam.x - this.px) / Math.max(dt, .004), vz = (cam.z - this.pz) / Math.max(dt, .004); if (Math.hypot(vx, vz) < 900 && !this.instant) { this.vx += (vx - this.vx) * q; this.vz += (vz - this.vz) * q; } else this.vx = this.vz = 0; this.px = cam.x; this.pz = cam.z; }
    for (let g = G - 1; g >= D0; g--) { // data: the real tile if it is here, else the coarser level in its place
      const L = this.lv[g], ci = Math.floor((cam.x + HALF) / L.T + .5), cj = Math.floor((cam.z + HALF) / L.T + .5), order: [number, number, number][] = []; let ok = true; L.rough = 0;
      for (let j = cj - 2; j < cj + 2; j++) for (let i = ci - 2; i < ci + 2; i++) { const k = (j & 3) * 4 + (i & 3); if (L.own[k * 2] !== i || L.own[k * 2 + 1] !== j || L.prov[k]) { const cx = (i + .5) * L.T - HALF - cam.x, cz = (j + .5) * L.T - HALF - cam.z; order.push([Math.max(Math.abs(cx), Math.abs(cz)) / L.T, i, j]); } }
      order.sort((a, b) => a[0] - b[0]);
      for (const [, i, j] of order) {
        const k = (j & 3) * 4 + (i & 3), t = this.need(g - D0, i, j, () => (g > D0 + 2 ? -9 : (g - D0) * .6) + Math.hypot((i + .5) * L.T - HALF - cam.x, (j + .5) * L.T - HALF - cam.z) / L.T);
        if (t !== undefined && budget > 0 && !(late() && budget < 4)) { budget -= t ? 1 : .2; this.place(g, i, j, t ? t.h : null, t); if (t) this.free((g - D0) + '_' + i + '_' + j); continue; }
        waiting++; L.rough++; if (g === G - 1 || !this.lv[g + 1].fade) { ok = false; continue; } if (L.own[k * 2] !== i || L.own[k * 2 + 1] !== j || L.prov[k] === 2) this.fill(g, i, j);
      }
      if (g < D0 + 3) { const A = 11, m = L.T * .6, ax = Math.max(-m, Math.min(m, this.vx * A)), az = Math.max(-m, Math.min(m, this.vz * A)), pi = Math.floor((cam.x + ax + HALF) / L.T + .5), pj = Math.floor((cam.z + az + HALF) / L.T + .5); if (pi !== ci || pj !== cj) for (let j = pj - 2; j < pj + 2; j++) for (let i = pi - 2; i < pi + 2; i++) if (i < ci - 2 || i > ci + 1 || j < cj - 2 || j > cj + 1) this.need(g - D0, i, j, () => 1 + (g - D0) * .6 + Math.hypot((i + .5) * L.T - HALF - cam.x, (j + .5) * L.T - HALF - cam.z) / L.T); } // what will be wanted in a moment
      if (ok) L.fade = Math.min(1, L.fade + dt * 1.6); if (g === G - 1 && ok) L.fade = 1;
    }
    const cuts: [number, number, number, number][] = [];
    for (let g = D0 - 1; g >= 0; g--) { // made here: smooth ground, cut for the roads
      const L = this.lv[g], ci = Math.floor((cam.x + HALF) / L.T + .5), cj = Math.floor((cam.z + HALF) / L.T + .5); L.rough = 0; if (g < this.gmin) { L.fade = Math.max(0, L.fade - dt * 2); if (L.fade <= 0) continue; } if (!this.carver || this.lv[D0].fade < .01) { L.fade = 0; L.rough = 16; continue; } let ok = true;
      for (let j = cj - 2; j < cj + 2; j++) for (let i = ci - 2; i < ci + 2; i++) { const k = (j & 3) * 4 + (i & 3); if (L.own[k * 2] !== i || L.own[k * 2 + 1] !== j) this.fill(g, i, j); if (!L.old[k]) continue; L.rough++; const x = i * L.T - HALF - cam.x, z = j * L.T - HALF - cam.z, d = Math.max(0, x, -x - L.T, z, -z - L.T); if (d < L.T) ok = false; cuts.push([d / L.T + d * 1e-4, g, i, j]); }
      if (g >= this.gmin) L.fade = Math.min(1, L.fade + (ok || L.fade > 0 ? dt * 1.6 : 0));
    }
    cuts.sort((a, b) => a[0] - b[0]); let done = 0; for (const [, g, i, j] of cuts) { if (done && late()) break; this.place(g, i, j, this.synth(g, i, j), null, this.sw); this.cutOut(g, i, j, this.cu.any ? this.cu.a : null); this.lv[g].rough--; if (++done >= 6 && !this.instant) break; }
    for (let g = 0; g < G; g++) { const L = this.lv[g]; if (L.dirty) { for (let k = 0; k < 16; k++) if (L.dirty >> k & 1) this.normals(g, k); L.dirty = 0; } }
    this.ready = waiting; if ((this.eT -= dt) < 0) { this.eT = 2; this.evict(); } this.blocks(camera); const uC = this.u.uCell.value as Int32Array, uF = this.u.uFrac.value as Float32Array, fd = this.u.uFade.value as Float32Array, io = this.u.uImgO.value as Float32Array, no = this.u.uNrmO.value as Float32Array;
    for (let g = 0; g < G; g++) { const s = this.lv[g].s, a = (cam.x + HALF) / s, b = (cam.z + HALF) / s; uC[g * 2] = Math.floor(a); uC[g * 2 + 1] = Math.floor(b); uF[g * 2] = (a - Math.floor(a)) * s; uF[g * 2 + 1] = (b - Math.floor(b)) * s; fd[g] = this.lv[g].fade; const w = s * W; no[g * 2] = (cam.x + HALF) % w; no[g * 2 + 1] = (cam.z + HALF) % w; if (g >= D0) { io[(g - D0) * 2] = no[g * 2]; io[(g - D0) * 2 + 1] = no[g * 2 + 1]; } }
  }
  private blocks(camera: THREE.PerspectiveCamera) {
    let n = 0, nc = 0; const oc = this.blkC, M = new THREE.Matrix4().multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse); this.frustum.setFromProjectionMatrix(M); const box = this.box, out = this.blk;
    const drop = (d: number) => d * d * 7.86e-8;
    const emit = (g: number, cx: number, cz: number) => { // 32-cell block, cell coords
      const s = this.lv[g].s, x0 = cx * s - HALF - cam.x, z0 = cz * s - HALF - cam.z, w = 32 * s; const nx = Math.max(0, x0, -(x0 + w)), nz = Math.max(0, z0, -(z0 + w)), fd = Math.hypot(Math.max(Math.abs(x0), Math.abs(x0 + w)), Math.max(Math.abs(z0), Math.abs(z0 + w))); let lo = 1e9, hi = -1e9; const L = this.lv[g].h, st = g > 5 ? 2 : 4;
      for (let z = 0; z <= 32; z += st) for (let x = 0; x <= 32; x += st) { const h = L[((cz + z) & 255) * W + ((cx + x) & 255)]; if (h < lo) lo = h; if (h > hi) hi = h; }
      const e = Math.min(60, s * .6) + 4; box.min.set(x0, lo - e - cam.y - drop(fd), z0); box.max.set(x0 + w, hi + e - cam.y - drop(Math.hypot(nx, nz)), z0 + w); if (!this.frustum.intersectsBox(box) || n >= 1000) return;
      // the lightest setting draws every second point, but never where roads are cut into the ground
      if (g < 2) { const F = this.cutB[g], a = (cx >> 4) & 15, b = (cz >> 4) & 15; if (F[b * 16 + a] | F[b * 16 + a + 1] | F[(b + 1) * 16 + a] | F[(b + 1) * 16 + a + 1]) { const k = tier.terrainHalf ? 4 : 1; for (let q = 0; q < k; q++) { if (k > 1 && !F[(b + (q >> 1)) * 16 + a + (q & 1)]) { out[n * 4] = cx + (q & 1) * 16; out[n * 4 + 1] = cz + (q >> 1) * 16; out[n * 4 + 2] = g; out[n * 4 + 3] = 1; n++; } else if (nc < 160) { oc[nc * 4] = cx + (q & 1) * 16; oc[nc * 4 + 1] = cz + (q >> 1) * 16; oc[nc * 4 + 2] = g; oc[nc * 4 + 3] = 1; nc++; } } return; } }
      if (!tier.terrainHalf) { out[n * 4] = cx; out[n * 4 + 1] = cz; out[n * 4 + 2] = g; out[n * 4 + 3] = 1; n++; } else if (g >= 3) { out[n * 4] = cx; out[n * 4 + 1] = cz; out[n * 4 + 2] = g; out[n * 4 + 3] = 2; n++; } else for (let q = 0; q < 4; q++) { out[n * 4] = cx + (q & 1) * 16; out[n * 4 + 1] = cz + (q >> 1) * 16; out[n * 4 + 2] = g; out[n * 4 + 3] = 1; n++; } };
    const visit = (g: number, i: number, j: number) => { // tile of 64 cells at level g -> four 32-cell quadrants
      for (let q = 0; q < 4; q++) { const a = i * 2 + (q & 1), b = j * 2 + (q >> 1); if (g > 0 && this.lv[g - 1].fade > 0) { const T = this.lv[g - 1].T, x0 = a * T - HALF - cam.x, z0 = b * T - HALF - cam.z, d = Math.max(Math.max(0, x0, -(x0 + T)), Math.max(0, z0, -(z0 + T))); if (d < 1.45 * T) { visit(g - 1, a, b); continue; } } emit(g, a * 32, b * 32); } };
    for (let j = 0; j < 4; j++) for (let i = 0; i < 4; i++) visit(G - 1, i, j);
    this.geo.instanceCount = n; this.aBlk.needsUpdate = true; this.aBlk.clearUpdateRanges(); this.aBlk.addUpdateRange(0, n * 4); this.meshC.visible = nc > 0; if (nc) { this.geoC.instanceCount = nc; this.aBlkC.needsUpdate = true; this.aBlkC.clearUpdateRanges(); this.aBlkC.addUpdateRange(0, nc * 4); }
  }
  /** everything within reach has its own data and its roads cut in */
  get loaded() { return this.lv.every((l, g) => g < this.gmin && g < D0 || (l.fade > .98 && l.rough <= 0)); }
}
const seaImg = (() => { const a = new Uint8Array(256 * 256 * 4); for (let i = 0; i < a.length; i += 4) { a[i] = 39; a[i + 1] = 59; a[i + 2] = 67; a[i + 3] = 255; } return a; })();
const seaMask = (() => { const a = new Uint8Array(128 * 128 * 4); for (let i = 0; i < a.length; i += 4) { a[i + 2] = 76; a[i + 3] = 255; } return a; })();
void tmpN;
const sst = (a: number, b: number, x: number) => { const t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); }, md2 = (M: Uint8Array, u: number, v: number) => M[((v & 511) * 512 + (u & 511)) * 4 + 2];
/** how deep the water is so far from its shore: one in six at first, then levelling out */
const bed = (d: number) => 5.2 * (1 - Math.exp(-d * .16 / 5.2)) + .06;
/** 1 where the shore is an open coast with beaches, 0 along the built-up bay and the rivers. The shader has the same line */
export const coast = (x: number, z: number) => (x > 17500 && z < 45000 ? 0 : z > 17000 ? 1 : 0);
