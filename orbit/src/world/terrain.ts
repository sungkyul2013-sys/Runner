import * as THREE from 'three';
import { TexArray } from '../core/glx';
import { U, cam, tier } from '../core/shared';
import { CURVE, LIT, PREC } from '../core/glsl';
import { loadTiles, TileData } from './loader';

/**
 * Streaming clipmap. Geometry levels g=0..8 have vertex spacing 4·2^g m; g>=3 are backed by data tiles (l=g-3),
 * g<3 are synthesised near the player (road cuts, micro relief). Each level is a toroidal 4x4 window of 64-cell tiles.
 */
export const HALF = 131072, G = 9, D0 = 3, NL = G - D0;
const N = 64, W = 256, SEA: [number, number, number, number] = [.02, .045, .058, 1];
/** ground made by hand on top of the data: islands, embankments. h gets the natural height, mask and paint change what the ground is made of */
export interface Patch { x0: number; z0: number; x1: number; z1: number; h(x: number, z: number, s: number, h: number): number; mask?(x: number, z: number, o: { sd: number; tree: number; veg: number }): void; paint?(c: CanvasRenderingContext2D, x0: number, z0: number, k: number): void }
export interface Carver { carve(x0: number, z0: number, s: number, n: number, h: Float32Array): void; ready(x0: number, z0: number, x1: number, z1: number): boolean }
interface Level { s: number; T: number; h: Float32Array; m: Uint8Array | null; own: Int32Array; /** pieces cut before their roads had arrived */ old: Uint8Array; ti: number; tj: number; fade: number; on: boolean; dirty: boolean }
type Tile = { h: Float32Array | null; d: TileData | null; key: string };
const tmpN = new Uint8Array((N + 2) * (N + 2) * 4);

const VERT = PREC + CURVE + /* glsl */ `
in vec4 aBlk; // cell x, cell z, level, cells per mesh step
uniform highp sampler2DArray uH; uniform sampler2D uTrans;
uniform ivec2 uCell[9]; uniform vec2 uFrac[9]; uniform float uFade[9]; uniform float uStep; uniform vec3 uCamW; uniform float uCamAlt;
out vec3 vP; out vec3 vR; out float vM; flat out int vG;
float H(int g, ivec2 c){ return texelFetch(uH, ivec3(c & 255, g), 0).r; }
void main(){
  int g = int(aBlk.z); int st = int(aBlk.w); ivec2 gi = ivec2(position.xz); ivec2 c = ivec2(aBlk.xy) + gi*st;
  float s = 4.*exp2(float(g)); vec2 rel = vec2(c-uCell[g])*s - uFrac[g];
  float h = H(g,c), T = 64.*s, d = max(abs(rel.x),abs(rel.y)), m = max(smoothstep(1.2,1.44,d/T), 1.-uFade[g]);
  if (g>=8) m = 0.;
  // slide onto the very triangles that the next coarser level draws (their step may differ from ours)
  if (m>0.) { int e = uStep>1.5 && g+1>=3 ? 2 : 1; vec2 u = vec2(c)/float(2*e), b0 = floor(u), f = u-b0; ivec2 b = ivec2(b0)*e; float A = H(g+1,b), B = H(g+1,b+ivec2(e,0)), C = H(g+1,b+ivec2(0,e)), D = H(g+1,b+ivec2(e)); h = mix(h, f.x>f.y ? A+(B-A)*f.x+(D-B)*f.y : A+(D-C)*f.x+(C-A)*f.y, m); }
  vP = vec3(rel.x, h-uCamAlt, rel.y); vR = curve(vP, uCamAlt); vM = m; vG = g;
  gl_Position = projectionMatrix * viewMatrix * vec4(vR,1.);
}`;

const FRAG = LIT + /* glsl */ `
in vec3 vP; in vec3 vR; in float vM; flat in int vG; layout(location=0) out vec4 o;
uniform sampler2DArray uImg, uMask, uNrm, uWave; uniform vec2 uImgO[6], uNrmO[9]; uniform float uFade[9]; uniform vec2 uWind; uniform float uWaveT, uDetOn, uFields; uniform vec2 uCamF; uniform vec4 uRun[3];
uniform vec4 uCrater[8]; uniform vec3 uDeep;
vec3 nrm(int g){ vec2 uv = (vP.xz+uNrmO[g])/(1024.*exp2(float(g))) + .5/256.; vec3 a = texture(uNrm, vec3(uv, float(g))).xyz*2.-1.; return vec3(a.x, a.z, a.y); }
vec3 waves(vec2 p, float dist, out float var){
  // baked ocean spectrum, 32 frames, three scales
  float f = fract(uWaveT)*32., f0 = floor(f), k = f-f0; float f1 = mod(f0+1.,32.);
  vec2 a = p/64., b = vec2(p.x*.8+p.y*.6, p.y*.8-p.x*.6)/19.2+vec2(.37,.11), c = vec2(p.x*.6-p.y*.8, p.y*.6+p.x*.8)/301.;
  vec4 s1 = mix(texture(uWave,vec3(a,f0)), texture(uWave,vec3(a,f1)), k), s2 = mix(texture(uWave,vec3(b,f0)), texture(uWave,vec3(b,f1)), k), s3 = mix(texture(uWave,vec3(c,f0)), texture(uWave,vec3(c,f1)), k);
  vec2 sl = (s1.xy*2.-1.)*.55 + (s2.xy*2.-1.)*.42 + (s3.xy*2.-1.)*.35; float fd = smoothstep(4500.,150.,dist);
  var = mix(.035, .004, fd) + .02*smoothstep(60.,900.,dist); return normalize(vec3(-sl.x*mix(.22,1.,fd)*.42, 1., -sl.y*mix(.22,1.,fd)*.42));
}
// farmland seen from above: parcels in blocks, each with its own crop, earth banks between them and lanes around
vec3 parcels(vec2 w, float dist){
  vec2 c0 = w/1500.+(vec2(vnoise(w*.0013),vnoise(w*.0013+17.))-.5)*.7, C = floor(c0); float an = hash12(C+5.)*1.5-.75, co = cos(an), si = sin(an); vec2 p = vec2(co*w.x+si*w.y, co*w.y-si*w.x);
  float px = max(dist*.0011,.02), row = floor(p.y/96.); p.x += hash12(vec2(row,C.x))*60.; float bw = 168.+floor(hash12(vec2(row,C.y+9.))*3.)*42., bi = floor(p.x/bw); vec2 f = vec2(fract(p.x/bw)*bw, fract(p.y/96.)*96.); float hb = hash12(vec2(bi,row)+C*31.), pw = hb < .24 ? 21. : hb < .7 ? 30. : 42.; float pi = floor(f.x/pw), h = hash12(vec2(pi+bi*7.,row*3.)+C*13.), h2 = fract(h*57.31);
  vec3 t = h < .3 ? vec3(1.32,1.12,.86) : h < .5 ? vec3(1.02,.92,.82) : h < .66 ? vec3(.66,.94,.62) : h < .82 ? vec3(1.62,1.32,.66) : h < .95 ? vec3(.72,.66,.62) : vec3(2.5,2.62,2.9); t *= .86+.28*h2; // stubble, straw, winter barley, late rice, ploughed, plastic tunnels
  float ex = min(fract(f.x/pw),1.-fract(f.x/pw))*pw, lx = min(f.x,bw-f.x), ly = min(f.y,96.-f.y); float run = dot(vec2(f.x,f.y),h2 < .5 ? vec2(1.,0.) : vec2(0.,1.)); if (h > .3 && dist < 1500.) t *= 1.+.16*sin(run*(h > .95 ? 1.05 : 2.9))*smoothstep(1500.,300.,dist)*smoothstep(.5,.12,px); // furrows
  t = mix(t, vec3(.82,1.02,.62), (1.-smoothstep(.5,.5+px*1.4,ex))*min(1.,.8/px)*.9); float lane = (1.-smoothstep(1.7,1.7+px*1.4,min(lx,ly)))*min(1.,2.6/px); return mix(t, vec3(1.7,1.62,1.62), lane*.8);
}
void main(){
  int g = vG, l = max(g-3,0); float dist = length(vP), m = g>=3 ? vM : 1.-uFade[3];
  vec2 uv = (vP.xz+uImgO[l])/(8192.*exp2(float(l))); vec3 alb = texture(uImg, vec3(uv,float(l))).rgb, msk = texture(uMask, vec3(uv,float(l))).rgb; float sd = (msk.r*255.-128.)*.75*exp2(float(l));
  if (m>0. && l<5) { vec2 u2 = (vP.xz+uImgO[l+1])/(8192.*exp2(float(l+1))); alb = mix(alb, texture(uImg, vec3(u2,float(l+1))).rgb, m); vec3 m2 = texture(uMask, vec3(u2,float(l+1))).rgb; sd = mix(sd,(m2.r*255.-128.)*.75*exp2(float(l+1)),m); msk = mix(msk,m2,m); }
  alb /= 1.25;
  vec3 n = nrm(g); if (vM>0. && g<8) n = mix(n, nrm(g+1), vM); n = normalize(n);
  vec3 v = -normalize(vP); vec2 w = vP.xz+uCamW.xz; float shadow = sunShadow(vP, n); vec3 col;
  float shoreN = (vnoise(w*.07)+vnoise(w*.31)*.5-.75)*5.; float land = smoothstep(-1.2, 1.2, sd+shoreN*smoothstep(3000.,300.,dist));
  if (land < .999) {
    float var; vec3 wn = waves(w, dist, var); float depth = max(-sd,0.);
    vec3 body = mix(alb*1.15, uDeep, smoothstep(30.,700.,depth)*.8); body = mix(alb*1.6+vec3(.01,.02,.018), body, smoothstep(0.,26.,depth));
    float nv = clamp(dot(wn,v),.02,1.); vec3 r = reflect(-v,wn); r.y = abs(r.y)*.98+.02; float F = .02+.98*p5(1.-nv)*(1.-.45*smoothstep(300.,6000.,dist));
    float rough = sqrt(var)*1.35; vec3 refl = envMap(normalize(r), clamp(rough,0.,.6)); vec2 sm = sunMask(vP); float sh = shadow*sm.x*sm.y;
    vec3 sunC = uSunE*transmittance(.001,uSunDir.y); vec3 h = normalize(v+uSunDir); float a = clamp(var*2.4+.004,.004,.3);
    float spec = min(D_GGX(saturate(dot(wn,h)), sqrt(a))*V_Smith(nv,max(uSunDir.y,.02),sqrt(a)), 900.)*max(uSunDir.y,.02);
    vec3 wc = body*(ambientCube(vec3(0,1,0))+sunC*max(uSunDir.y,0.)/PI*sh)*(1.-F) + refl*F + sunC*spec*F_Schlick(vec3(.02),saturate(dot(v,h)))*sh;
    // foam: shoreline swash and a few whitecaps
    float sw = sin(depth*.42-uTime*.9+vnoise(w*.05)*6.)*.5+.5; float foam = smoothstep(9.,0.,depth)*smoothstep(.55,.95,sw*vnoise(w*.9+uTime*.1)*1.5)*smoothstep(900.,60.,dist);
    foam += smoothstep(.86,.97,vnoise(w*.16+uWind*uTime*.02)*vnoise(w*.9-uWind*uTime*.05)*1.35)*.6*smoothstep(1800.,200.,dist)*smoothstep(80.,400.,depth);
    wc = mix(wc, .75*(ambientCube(vec3(0,1,0))+sunC*max(uSunDir.y,0.)/PI*sh), saturate(foam)*.85); col = wc;
  }
  if (land > .001) {
    float veg = msk.b, tree = msk.g, slope = 1.-n.y; Surf s; s.metal=0.; s.emit=vec3(0.); s.ao=1.; s.rough=.95; s.spec=.35; s.n=n; s.alb=alb;
    float lum = dot(alb,vec3(.3,.6,.1)); float beach = smoothstep(26.,4.,sd)*(1.-smoothstep(.05,.2,slope))*step(uCamAlt+vP.y,6.);
    if (dist < 1400. && uDetOn>.5) {
      float k = smoothstep(1400.,250.,dist), k2 = smoothstep(150.,30.,dist);
      // layers: 0 grass, 1 forest floor, 2 soil, 3 rock, 4 sand, 5 concrete/asphalt ground
      float rock = smoothstep(.18,.38,slope+vnoise(w*.05)*.08), grass = smoothstep(.55,.85,veg)*(1.-tree)*(1.-rock), forest = tree*(1.-rock), paved = smoothstep(.42,.12,veg)*(1.-rock)*(1.-tree), soil = saturate(1.-rock-grass-forest-paved);
      float W5[6]; W5[0]=grass; W5[1]=forest; W5[2]=soil*(1.-beach); W5[3]=rock; W5[4]=beach; W5[5]=paved*(1.-beach);
      vec4 dc = vec4(0.); vec3 dn = vec3(0.); float sum = 1e-4, dr = 0.;
      for (int i=0;i<6;i++) if (W5[i]>.02) {
        float sc = i==3 ? .125 : i==5 ? .25 : .5; float ly = i==5 ? 8. : float(i); vec3 q = vec3(w*sc,ly); vec4 a = texture(uDet,q), b = texture(uDet,vec3(w*sc*.125+.3,ly)); vec4 e = texture(uDet, q+vec3(0,0,12));
        float ww = W5[i]*(.35+a.a); dc += vec4(mix(b.rgb, a.rgb*b.rgb*2., .8), a.a)*ww; dn += (e.xyz*2.-1.)*ww; dr += e.w*ww; sum += ww;
      }
      dc /= sum; dn /= sum; dr /= sum; vec3 lotC = vec3(.085); float lotR = -1.;
      if (paved > .05) { // every yard has its own surface, meeting at a joint
        vec2 q = mat2(.94,.34,-.34,.94)*w/vec2(13.,17.)+(vec2(vnoise(w*.021),vnoise(w*.021+9.))-.5)*1.6, id = floor(q), f = fract(q)-.5; float h1 = hash12(id+3.), h2 = hash12(id+41.), e = min(.5-abs(f.x),.5-abs(f.y))*13., px = max(fwidth(w.x),fwidth(w.y))+.004;
        float dirt = vnoise(w*.35)*.5+vnoise(w*1.7)*.3+vnoise(w*6.)*.2;
        if (h1 < .46) { lotC = mix(vec3(.062,.062,.066),vec3(.105,.104,.103),h2)*(.8+.4*dirt); lotR = .93; vec2 ps = q*vec2(4.7,1.)+.5; if (h2 > .55) { float ln = smoothstep(.055+px,.045,abs(fract(ps.x)-.5)*2.77)*step(abs(f.y),.33); lotC = mix(lotC, vec3(.5,.5,.48)*(.55+.45*dirt), ln*.85*k2); } }
        else if (h1 < .78) { vec2 j = abs(fract(w/2.9+h2)-.5)*2.9; float jt = 1.-smoothstep(.012,.02+px,1.45-max(j.x,j.y)); lotC = mix(vec3(.155,.153,.147),vec3(.215,.21,.2),h2)*(.74+.38*dirt)*mix(1.,.72,jt*k2); lotC = mix(lotC, vec3(.1,.095,.085), smoothstep(.62,.8,dirt)*.5); lotR = .85; }
        else if (h1 < .92) { vec2 b = w/vec2(.2,.1); b.x += floor(b.y)*.5; vec2 bf = min(fract(b),1.-fract(b))*vec2(.2,.1); float jt = smoothstep(.002,.006+px*.6,min(bf.x,bf.y)); vec3 c = h2<.4?vec3(.24,.17,.13):h2<.7?vec3(.2,.2,.195):vec3(.27,.24,.19); lotC = c*(.75+.4*hash12(floor(b)))*mix(1.,mix(.5,1.,jt),k2)*(.75+.35*dirt); lotR = .82; }
        else { lotC = vec3(.2,.188,.165)*(.6+.55*vnoise(w*9.))*(.8+.3*dirt); }
        lotC *= mix(.62,1.,smoothstep(.02,.1+px,e)); } vec3 base = (vec3(.064,.08,.034)*grass+vec3(.045,.05,.022)*forest+vec3(.16,.12,.08)*soil+vec3(.2,.18,.155)*rock+lotC*paved)/max(grass+forest+soil+rock+paved,.001);
      base *= mix(clamp(lum/max(dot(base,vec3(.3,.6,.1)),.01),.6,1.5), 1., saturate(paved*1.2)); base *= .8+.4*vnoise(w*.045); alb = mix(alb, base, mix(.72,.94,saturate(paved))*smoothstep(520.,90.,dist)*(1.-beach)); s.alb = mix(alb, alb*dc.rgb*2., k); // detail is stored around mid grey
      if (beach>.01) s.alb = mix(s.alb, vec3(.34,.285,.205)*dc.rgb*2., beach*k*.8);
      s.rough = mix(.95, clamp(dr,.35,1.), k); if (lotR > 0.) s.rough = mix(s.rough, lotR, paved*k); s.n = normalize(n + vec3(dn.x,0.,dn.y)*k*(.35+.65*k2)*.9);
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
  lv: Level[] = []; hTex: TexArray; nTex: TexArray; iTex: TexArray; mTex: TexArray; mesh: THREE.Mesh; mat: THREE.ShaderMaterial; geo: THREE.InstancedBufferGeometry;
  private blk = new Float32Array(1024 * 4); private aBlk: THREE.InstancedBufferAttribute; private store = new Map<string, TileData | null>(); private packs = new Map<string, Promise<void>>(); private packT = new Map<string, number>();
  private idx = { near: new Set<string>(), mid: new Set<string>() }; carver: Carver | null = null; gmin = 0; frustum = new THREE.Frustum(); private box = new THREE.Box3();
  u: Record<string, THREE.IUniform>; ready = 0; private rows = new Uint8Array(N * N * 4);
  constructor(private r: THREE.WebGLRenderer, idx: { near: number[][]; mid: number[][] }) {
    const gl = r.getContext() as WebGL2RenderingContext;
    idx.near.forEach(([a, b]) => this.idx.near.add(a + '_' + b)); idx.mid.forEach(([a, b]) => this.idx.mid.add(a + '_' + b));
    this.hTex = new TexArray(r, W, W, G, gl.R32F, gl.RED, gl.FLOAT, 1, false); this.nTex = new TexArray(r, W, W, G, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE);
    this.iTex = new TexArray(r, 1024, 1024, NL, gl.SRGB8_ALPHA8, gl.RGBA, gl.UNSIGNED_BYTE, 6, true, 8); this.mTex = new TexArray(r, 512, 512, NL, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE);
    for (let l = 0; l < NL; l++) { this.iTex.fill(l, SEA); this.mTex.fill(l, [0, 0, .3, 1]); }
    for (let g = 0; g < G; g++) { this.lv.push({ s: 4 * 2 ** g, T: 256 * 2 ** g, h: new Float32Array(W * W), m: g >= D0 ? new Uint8Array(512 * 512 * 4) : null, own: new Int32Array(32).fill(-1e9), old: new Uint8Array(16), ti: 1e9, tj: 1e9, fade: 0, on: g >= D0, dirty: false }); this.hTex.put(0, 0, g, W, W, this.lv[g].h); this.nTex.fill(g, [.5, .5, 1, 1]); }
    this.geo = new THREE.InstancedBufferGeometry(); this.aBlk = new THREE.InstancedBufferAttribute(this.blk, 4); this.aBlk.setUsage(THREE.DynamicDrawUsage); this.geo.setAttribute('aBlk', this.aBlk); this.grid();
    this.u = { ...U, uH: { value: this.hTex.tex }, uNrm: { value: this.nTex.tex }, uImg: { value: this.iTex.tex }, uMask: { value: this.mTex.tex }, uWave: { value: null }, uWaveT: { value: 0 }, uDetOn: { value: 0 }, uFields: { value: 1 }, uCamF: { value: new THREE.Vector2() }, uRun: { value: [0, 1, 2].map(() => new THREE.Vector4(1e6, 1e6, 1e6, 1e6)) }, uDeep: { value: new THREE.Vector3(.004, .017, .026) },
      uCell: { value: new Int32Array(18) }, uFrac: { value: new Float32Array(18) }, uFade: { value: new Float32Array(9) }, uStep: { value: tier.terrainHalf ? 2 : 1 }, uImgO: { value: new Float32Array(12) }, uNrmO: { value: new Float32Array(18) }, uCrater: { value: Array.from({ length: 8 }, () => new THREE.Vector4(0, 0, 0, 0)) } };
    this.mat = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: VERT, fragmentShader: FRAG, uniforms: this.u, side: THREE.FrontSide });
    this.mesh = new THREE.Mesh(this.geo, this.mat); this.mesh.frustumCulled = false; this.mesh.matrixAutoUpdate = false;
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
    const k = l + '_' + i + '_' + j; const t = this.store.get(k); if (t !== undefined) return t;
    let f: string, id: string;
    if (l >= 3) { f = 'w.json'; id = 'w'; } else if (l === 2) { const a = i >> 2, b = j >> 2; id = a + '_' + b; if (!this.idx.mid.has(id)) return null; f = `m_${id}.json`; id = 'm' + id; }
    else { const sh = 2 - l, a = i >> sh, b = j >> sh; id = a + '_' + b; if (!this.idx.near.has(id)) return null; f = `n_${id}.json`; id = 'n' + id; }
    this.packT.set(id, performance.now());
    if (!this.packs.has(id)) this.packs.set(id, loadTiles(f, prio).then((ts) => { for (const t of ts) this.store.set(t.l + '_' + t.i + '_' + t.j, t); this.fillHoles(id); }).catch((e) => { console.warn('tiles', f, String(e)); setTimeout(() => this.packs.delete(id), 5000); }));
    return undefined;
  }
  private fillHoles(id: string) {
    const set = (l: number, i: number, j: number) => { const k = l + '_' + i + '_' + j; if (!this.store.has(k)) this.store.set(k, null); };
    if (id === 'w') { for (let l = 3; l < 6; l++) for (let j = 0; j < 128 >> l; j++) for (let i = 0; i < 128 >> l; i++) set(l, i, j); return; }
    const [a, b] = id.slice(1).split('_').map(Number);
    if (id[0] === 'm') for (let j = 0; j < 4; j++) for (let i = 0; i < 4; i++) set(2, a * 4 + i, b * 4 + j);
    else { for (let j = 0; j < 4; j++) for (let i = 0; i < 4; i++) set(0, a * 4 + i, b * 4 + j); for (let j = 0; j < 2; j++) for (let i = 0; i < 2; i++) set(1, a * 2 + i, b * 2 + j); }
  }
  private evict() { const now = performance.now(); for (const [id, t] of this.packT) if (id !== 'w' && now - t > 60000 && this.packs.has(id) && this.packs.size > 40) { const [a, b] = id.slice(1).split('_').map(Number); const del = (l: number, i: number, j: number) => { const k = l + '_' + i + '_' + j, d = this.store.get(k); if (d && 'close' in d.bmp) d.bmp.close(); this.store.delete(k); };
      if (id[0] === 'm') for (let j = 0; j < 4; j++) for (let i = 0; i < 4; i++) del(2, a * 4 + i, b * 4 + j); else { for (let j = 0; j < 4; j++) for (let i = 0; i < 4; i++) del(0, a * 4 + i, b * 4 + j); for (let j = 0; j < 2; j++) for (let i = 0; i < 2; i++) del(1, a * 2 + i, b * 2 + j); } this.packs.delete(id); this.packT.delete(id); } }
  patches: Patch[] = [];
  private patch(g: number, i: number, j: number, h: Float32Array | null, d: TileData | null): { h: Float32Array; d: TileData } | null {
    const L = this.lv[g], x0 = -HALF + i * L.T, z0 = -HALF + j * L.T, P = this.patches.filter((p) => p.x1 > x0 && p.x0 < x0 + L.T && p.z1 > z0 && p.z0 < z0 + L.T); if (!P.length) return null; const H = h ? h.slice() : new Float32Array(N * N), m = d ? d.m.slice() : seaMask.slice(), q = .75 * 2 ** (g - D0), o = { sd: 0, tree: 0, veg: 0 };
    for (const p of P) { for (let y = 0, k = 0; y < N; y++) for (let x = 0; x < N; x++, k++) H[k] = p.h(x0 + x * L.s, z0 + y * L.s, L.s, H[k]); if (p.mask) for (let y = 0, k = 0; y < 128; y++) for (let x = 0; x < 128; x++, k += 4) { o.sd = (m[k] - 128) * q; o.tree = m[k + 1] / 255; o.veg = m[k + 2] / 255; p.mask(x0 + (x + .5) * L.T / 128, z0 + (y + .5) * L.T / 128, o); m[k] = Math.max(0, Math.min(255, o.sd / q + 128)); m[k + 1] = o.tree * 255; m[k + 2] = o.veg * 255; } }
    const cv = document.createElement('canvas'); cv.width = cv.height = 256; const c = cv.getContext('2d')!; if (d) c.drawImage(d.bmp as CanvasImageSource, 0, 0, 256, 256); else { c.fillStyle = `rgb(${seaImg[0]},${seaImg[1]},${seaImg[2]})`; c.fillRect(0, 0, 256, 256); } for (const p of P) p.paint?.(c, x0, z0, 256 / L.T); return { h: H, d: { ...(d || {}), m, bmp: cv } as unknown as TileData };
  }
  private place(g: number, i: number, j: number, h: Float32Array | null, d: TileData | null) {
    if (g >= D0 && this.patches.length) { const q = this.patch(g, i, j, h, d); if (q) { h = q.h; d = q.d; } }
    const L = this.lv[g], sx = (i & 3) * N, sz = (j & 3) * N;
    for (let y = 0; y < N; y++) { const o = (sz + y) * W + sx; if (h) L.h.set(h.subarray(y * N, y * N + N), o); else L.h.fill(0, o, o + N); }
    this.hTex.put(sx, sz, g, N, N, h ?? new Float32Array(N * N)); L.dirty = true;
    if (g >= D0) {
      const l = g - D0, mx = (i & 3) * 128, mz = (j & 3) * 128, M = L.m!;
      const m = d?.m ?? null; for (let y = 0; y < 128; y++) { const o = ((mz + y) * 512 + mx) * 4; if (m) M.set(m.subarray(y * 512, y * 512 + 512), o); else for (let x = 0; x < 128; x++) { M[o + x * 4] = 0; M[o + x * 4 + 1] = 0; M[o + x * 4 + 2] = 76; M[o + x * 4 + 3] = 255; } }
      this.mTex.put(mx, mz, l, 128, 128, m ?? seaMask); const ix = (i & 3) * 256, iz = (j & 3) * 256;
      if (d) this.iTex.putImage(ix, iz, l, d.bmp as TexImageSource, 256, 256); else this.iTex.put(ix, iz, l, 256, 256, seaImg); this.iTex.mips(ix, iz, l, 256, 6);
    }
    L.own[((j & 3) * 4 + (i & 3)) * 2] = i; L.own[((j & 3) * 4 + (i & 3)) * 2 + 1] = j; L.old[(j & 3) * 4 + (i & 3)] = 0;
  }
  private normals(g: number) {
    const L = this.lv[g], h = L.h, s = L.s, out = new Uint8Array(W * W * 4);
    for (let z = 0, k = 0; z < W; z++) { const zm = ((z - 1) & 255) * W, zp = ((z + 1) & 255) * W, z0 = z * W; for (let x = 0; x < W; x++, k += 4) {
      const dx = (h[z0 + ((x + 1) & 255)] - h[z0 + ((x - 1) & 255)]) / (2 * s), dz = (h[zp + x] - h[zm + x]) / (2 * s), q = 1 / Math.sqrt(1 + dx * dx + dz * dz);
      out[k] = (-dx * q * .5 + .5) * 255 + .5; out[k + 1] = (-dz * q * .5 + .5) * 255 + .5; out[k + 2] = (q * .5 + .5) * 255 + .5; out[k + 3] = 255; } }
    this.nTex.put(0, 0, g, W, W, out);
  }
  /** synthesised tile: smooth interpolation of the 32 m data + micro relief + roads */
  private synth(g: number, i: number, j: number): Float32Array | null {
    const L = this.lv[g], s = L.s, x0 = -HALF + i * L.T, z0 = -HALF + j * L.T, D = this.lv[D0], out = new Float32Array(N * N); if (this.carver && !this.carver.ready(x0 - 40, z0 - 40, x0 + L.T + 40, z0 + L.T + 40)) return null;
    for (let y = 0, k = 0; y < N; y++) for (let x = 0; x < N; x++, k++) out[k] = this.cubic(D, x0 + x * s, z0 + y * s);
    this.carver?.carve(x0, z0, s, N, out); return out;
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
  /** ground height from the finest loaded level */
  height(x: number, z: number): number {
    for (let g = 0; g < G; g++) { const L = this.lv[g]; if (L.fade < .99 && g < G - 1) continue; const u = (x + HALF) / L.s, v = (z + HALF) / L.s, i = Math.floor(u), j = Math.floor(v), ti = Math.floor(i / N), tj = Math.floor(j / N), k = ((tj & 3) * 4 + (ti & 3)) * 2;
      if (L.own[k] !== ti || L.own[k + 1] !== tj) continue; const ii = Math.floor((i + 1) / N), jj = Math.floor((j + 1) / N), k2 = ((jj & 3) * 4 + (ii & 3)) * 2; if (L.own[k2] !== ii || L.own[k2 + 1] !== jj) continue;
      const f = u - i, t = v - j, h = L.h, a = h[(j & 255) * W + (i & 255)], b = h[(j & 255) * W + ((i + 1) & 255)], c = h[((j + 1) & 255) * W + (i & 255)], d = h[((j + 1) & 255) * W + ((i + 1) & 255)];
      return f > t ? a + (b - a) * f + (d - b) * t : a + (d - c) * f + (c - a) * t; }
    return 0;
  }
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
  /** level-3 data present for a rectangle */
  has(x0: number, z0: number, x1: number, z1: number) { const L = this.lv[D0]; for (let tj = Math.floor((z0 + HALF) / L.T); tj <= Math.floor((z1 + HALF) / L.T); tj++) for (let ti = Math.floor((x0 + HALF) / L.T); ti <= Math.floor((x1 + HALF) / L.T); ti++) { const k = ((tj & 3) * 4 + (ti & 3)) * 2; if (L.own[k] !== ti || L.own[k + 1] !== tj) return false; } return true; }
  normal(x: number, z: number, out: THREE.Vector3, e = 3) { return out.set(this.height(x - e, z) - this.height(x + e, z), 2 * e, this.height(x, z - e) - this.height(x, z + e)).normalize(); }
  /** mask at a point: r water distance (m, positive land), g trees 0..1, b vegetation 0..1 */
  mask(x: number, z: number, out: { sd: number; tree: number; veg: number }) {
    for (let l = 0; l < NL; l++) { const L = this.lv[l + D0], ti = Math.floor((x + HALF) / L.T), tj = Math.floor((z + HALF) / L.T), k = ((tj & 3) * 4 + (ti & 3)) * 2; if (L.own[k] !== ti || L.own[k + 1] !== tj) continue;
      const u = (x + HALF) / L.T * 128 - .5, v = (z + HALF) / L.T * 128 - .5, i = Math.floor(u), j = Math.floor(v), f = u - i, t = v - j, M = L.m!, q = (a: number, b: number, c: number) => M[((b & 511) * 512 + (a & 511)) * 4 + c], bl = (c: number) => (q(i, j, c) * (1 - f) + q(i + 1, j, c) * f) * (1 - t) + (q(i, j + 1, c) * (1 - f) + q(i + 1, j + 1, c) * f) * t;
      out.sd = (bl(0) - 128) * .75 * 2 ** l; out.tree = bl(1) / 255; out.veg = bl(2) / 255; return out; }
    out.sd = -500; out.tree = 0; out.veg = .3; return out;
  }
  // ---------------- per frame
  instant = false;
  /** runways (x0, z0, x1, z1): no crops beside them */ runs: number[][] = []; private rT = 0;
  update(dt: number, camera: THREE.PerspectiveCamera, speed: number) {
    this.u.uCamF.value.set(cam.x, cam.z); if ((this.rT -= dt) <= 0 && this.runs.length) { this.rT = 1; const D = (r: number[]) => { const u = r[2] - r[0], v = r[3] - r[1], t = Math.max(0, Math.min(1, ((cam.x - r[0]) * u + (cam.z - r[1]) * v) / (u * u + v * v))); return Math.hypot(r[0] + u * t - cam.x, r[1] + v * t - cam.z); }; [...this.runs].sort((p, q) => D(p) - D(q)).slice(0, 3).forEach((r, i) => this.u.uRun.value[i].set(r[0], r[1], r[2], r[3])); }
    const agl = cam.y - this.height(cam.x, cam.z); this.gmin = agl > 5000 ? 4 : agl > 1500 || speed > 420 ? 3 : agl > 500 || speed > 200 ? 2 : agl > 180 ? 1 : 0; let budget = this.instant ? 999 : 4.2, waiting = 0; if (this.instant) dt = 9;
    for (let g = G - 1; g >= 0; g--) {
      const L = this.lv[g], ci = Math.floor((cam.x + HALF) / L.T + .5), cj = Math.floor((cam.z + HALF) / L.T + .5); let ok = true;
      if (g < this.gmin && g < D0) { L.fade = Math.max(0, L.fade - dt * 2); if (L.fade <= 0) continue; }
      if (g < D0 && (this.lv[D0].fade < 1 || !this.carver)) { L.fade = 0; continue; }
      const order: [number, number, number][] = []; for (let j = cj - 2; j < cj + 2; j++) for (let i = ci - 2; i < ci + 2; i++) { const k = ((j & 3) * 4 + (i & 3)) * 2; if (L.own[k] !== i || L.own[k + 1] !== j) { const cx = (i + .5) * L.T - HALF - cam.x, cz = (j + .5) * L.T - HALF - cam.z; order.push([Math.max(Math.abs(cx), Math.abs(cz)) / L.T, i, j]); } }
      order.sort((a, b) => a[0] - b[0]);
      for (const [d, i, j] of order) {
        const inner = d < 1.95; // needed now
        if (g >= D0) { const t = this.need(g - D0, i, j, () => (g > D0 + 2 ? -9 : (g - D0) * .6) + Math.hypot((i + .5) * L.T - HALF - cam.x, (j + .5) * L.T - HALF - cam.z) / L.T); if (t === undefined) { waiting++; if (inner) ok = false; continue; } if (budget <= 0) { if (inner) ok = false; continue; } budget -= t ? 1 : .2; this.place(g, i, j, t ? t.h : null, t); }
        else { if (budget <= 0) { if (inner) ok = false; continue; } budget -= .7; const h = this.synth(g, i, j); if (!h) { if (inner) ok = false; continue; } this.place(g, i, j, h, null); }
      }
      if (g < D0 && budget > 0) for (let k = 0; k < 16 && budget > 0; k++) if (L.old[k]) { const i = L.own[k * 2], j = L.own[k * 2 + 1], h = this.synth(g, i, j); if (h) { budget -= .7; this.place(g, i, j, h, null); if (!this.instant) break; } }
      if (L.dirty) { L.dirty = false; this.normals(g); if (g === D0) for (let q = 0; q < D0; q++) { /* finer levels keep their own copies */ } }
      if (g >= this.gmin || g >= D0) L.fade = ok ? Math.min(1, L.fade + dt * 1.6) : Math.max(0, L.fade - dt * 5);
      if (g === G - 1 && ok) L.fade = 1;
    }
    this.ready = waiting; if (Math.random() < .01) this.evict(); this.blocks(camera); const uC = this.u.uCell.value as Int32Array, uF = this.u.uFrac.value as Float32Array, fd = this.u.uFade.value as Float32Array, io = this.u.uImgO.value as Float32Array, no = this.u.uNrmO.value as Float32Array;
    for (let g = 0; g < G; g++) { const s = this.lv[g].s, a = (cam.x + HALF) / s, b = (cam.z + HALF) / s; uC[g * 2] = Math.floor(a); uC[g * 2 + 1] = Math.floor(b); uF[g * 2] = (a - Math.floor(a)) * s; uF[g * 2 + 1] = (b - Math.floor(b)) * s; fd[g] = this.lv[g].fade; const w = s * W; no[g * 2] = (cam.x + HALF) % w; no[g * 2 + 1] = (cam.z + HALF) % w; if (g >= D0) { io[(g - D0) * 2] = no[g * 2]; io[(g - D0) * 2 + 1] = no[g * 2 + 1]; } }
  }
  private blocks(camera: THREE.PerspectiveCamera) {
    let n = 0; const M = new THREE.Matrix4().multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse); this.frustum.setFromProjectionMatrix(M); const box = this.box, out = this.blk;
    const drop = (d: number) => d * d * 7.86e-8;
    const emit = (g: number, cx: number, cz: number) => { // 32-cell block, cell coords
      const s = this.lv[g].s, x0 = cx * s - HALF - cam.x, z0 = cz * s - HALF - cam.z, w = 32 * s; const nx = Math.max(0, x0, -(x0 + w)), nz = Math.max(0, z0, -(z0 + w)), fd = Math.hypot(Math.max(Math.abs(x0), Math.abs(x0 + w)), Math.max(Math.abs(z0), Math.abs(z0 + w))); let lo = 1e9, hi = -1e9; const L = this.lv[g].h, st = g > 5 ? 2 : 4;
      for (let z = 0; z <= 32; z += st) for (let x = 0; x <= 32; x += st) { const h = L[((cz + z) & 255) * W + ((cx + x) & 255)]; if (h < lo) lo = h; if (h > hi) hi = h; }
      const e = Math.min(60, s * .6) + 4; box.min.set(x0, lo - e - cam.y - drop(fd), z0); box.max.set(x0 + w, hi + e - cam.y - drop(Math.hypot(nx, nz)), z0 + w); if (!this.frustum.intersectsBox(box) || n >= 1000) return;
      // the lightest setting draws every second point, but never where roads are cut into the ground
      if (!tier.terrainHalf) { out[n * 4] = cx; out[n * 4 + 1] = cz; out[n * 4 + 2] = g; out[n * 4 + 3] = 1; n++; } else if (g >= 3) { out[n * 4] = cx; out[n * 4 + 1] = cz; out[n * 4 + 2] = g; out[n * 4 + 3] = 2; n++; } else for (let q = 0; q < 4; q++) { out[n * 4] = cx + (q & 1) * 16; out[n * 4 + 1] = cz + (q >> 1) * 16; out[n * 4 + 2] = g; out[n * 4 + 3] = 1; n++; } };
    const visit = (g: number, i: number, j: number) => { // tile of 64 cells at level g -> four 32-cell quadrants
      for (let q = 0; q < 4; q++) { const a = i * 2 + (q & 1), b = j * 2 + (q >> 1); if (g > 0 && this.lv[g - 1].fade > 0) { const T = this.lv[g - 1].T, x0 = a * T - HALF - cam.x, z0 = b * T - HALF - cam.z, d = Math.max(Math.max(0, x0, -(x0 + T)), Math.max(0, z0, -(z0 + T))); if (d < 1.45 * T) { visit(g - 1, a, b); continue; } } emit(g, a * 32, b * 32); } };
    for (let j = 0; j < 4; j++) for (let i = 0; i < 4; i++) visit(G - 1, i, j);
    this.geo.instanceCount = n; this.aBlk.needsUpdate = true; this.aBlk.clearUpdateRanges(); this.aBlk.addUpdateRange(0, n * 4);
  }
  get loaded() { return this.lv.slice(Math.max(this.gmin, D0)).every((l) => l.fade > .98); }
}
const seaImg = (() => { const a = new Uint8Array(256 * 256 * 4); for (let i = 0; i < a.length; i += 4) { a[i] = 39; a[i + 1] = 59; a[i + 2] = 67; a[i + 3] = 255; } return a; })();
const seaMask = (() => { const a = new Uint8Array(128 * 128 * 4); for (let i = 0; i < a.length; i += 4) { a[i + 2] = 76; a[i + 3] = 255; } return a; })();
void tmpN;
