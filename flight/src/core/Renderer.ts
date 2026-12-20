import * as THREE from 'three';
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';
import { ShaderPass } from 'three/examples/jsm/postprocessing/ShaderPass.js';
import { settings, Quality, IS_MOBILE } from './Save';
import { installAtmosphere } from '../world/Atmosphere';

export interface QualityProfile {
  /** device-pixel-ratio cap */ dpr: number;
  /** MSAA samples on the HDR scene target (0 = off) */ msaa: number;
  shadow: number; terrainSplit: number; clouds: number; trees: number; far: number;
  /** bloom chain resolution as a fraction of the render resolution */ bloomRes: number;
}
export const QUALITY: Record<Quality, QualityProfile> = {
  low: { dpr: 1, msaa: 0, shadow: 1024, terrainSplit: 1.5, clouds: 70, trees: 1800, far: 45000, bloomRes: 0.3 },
  medium: { dpr: 1.6, msaa: 4, shadow: 1024, terrainSplit: 1.9, clouds: 110, trees: 3000, far: 70000, bloomRes: 0.35 },
  high: { dpr: 2, msaa: 4, shadow: 2048, terrainSplit: 2.5, clouds: 200, trees: 7000, far: 100000, bloomRes: 0.4 },
  ultra: { dpr: 2.5, msaa: 4, shadow: 4096, terrainSplit: 3.2, clouds: 300, trees: 11000, far: 140000, bloomRes: 0.5 },
};

/**
 * The single full-resolution post pass: NaN guard, bloom add, exposure + ACES tone mapping, sRGB encode, then the
 * grade (vibrance, filmic contrast, split toning, vignette, grain, lens effects, G-LOC). Replaces three separate passes.
 */
/** The preset for this device: phones keep the desktop look but cap terrain split, cloud and tree counts. */
export function profileFor(q: Quality): QualityProfile {
  const p = QUALITY[q];
  return IS_MOBILE ? { ...p, terrainSplit: Math.min(p.terrainSplit, 2.2), clouds: Math.min(p.clouds, 160), trees: Math.min(p.trees, 5000) } : { ...p };
}

const FinalShader = {
  uniforms: {
    tDiffuse: { value: null },
    tBloom: { value: null },
    uBloom: { value: 0 },
    uExposure: { value: 0.8 },
    uTime: { value: 0 },
    uVignette: { value: 0.22 },
    uGrain: { value: 0.018 },
    uChroma: { value: 0.0012 },
    uRedout: { value: 0 }, // +blackout / -redout
    uDamage: { value: 0 },
    uFlash: { value: 0 },
    uRain: { value: 0 },
    uSat: { value: 1.12 },
    uContrast: { value: 1.07 },
    // split toning: a touch of cool in the shadows, warmth in the highlights
    uShadowTint: { value: new THREE.Vector3(-0.006, 0.0, 0.012) },
    uHighTint: { value: new THREE.Vector3(1.015, 1.0, 0.975) },
  },
  vertexShader: `varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0);} `,
  fragmentShader: `
    uniform sampler2D tDiffuse; uniform sampler2D tBloom; uniform float uBloom, uExposure;
    uniform float uTime,uVignette,uGrain,uChroma,uRedout,uDamage,uFlash,uRain,uSat,uContrast; uniform vec3 uShadowTint,uHighTint;
    varying vec2 vUv;
    vec3 acesFit(vec3 v){ vec3 a = v*(v+0.0245786)-0.000090537; vec3 b = v*(0.983729*v+0.4329510)+0.238081; return a/b; }
    vec3 hdr(vec2 uv){
      vec3 c = texture2D(tDiffuse, uv).rgb;
      if (any(isnan(c)) || any(isinf(c))) c = vec3(0.0);
      return min(c, vec3(60.0));
    }
    vec3 display(vec3 c){
      const mat3 IN = mat3(vec3(0.59719,0.07600,0.02840), vec3(0.35458,0.90834,0.13383), vec3(0.04823,0.01566,0.83777));
      const mat3 OUT = mat3(vec3(1.60475,-0.10208,-0.00327), vec3(-0.53108,1.10813,-0.07276), vec3(-0.07367,-0.00605,1.07602));
      c = clamp(OUT * acesFit(IN * (c * uExposure / 0.6)), 0.0, 1.0);
      return mix(pow(c, vec3(0.41666)) * 1.055 - vec3(0.055), c * 12.92, vec3(lessThanEqual(c, vec3(0.0031308))));
    }
    float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898,78.233)))*43758.5453); }
    vec2 drop(vec2 uv){
      // cheap raindrops on the lens
      vec2 g = uv*vec2(14.0,8.0); g.y += uTime*0.25; vec2 id=floor(g); vec2 f=fract(g)-0.5;
      float r = h(id); if(r<0.55) return vec2(0.0);
      vec2 c = vec2(h(id+3.1)-0.5, fract(r*7.0+uTime*0.15)-0.5)*0.6;
      float d = length(f-c); float m = smoothstep(0.16,0.02,d);
      return (f-c)*m*0.06;
    }
    void main(){
      vec2 uv=vUv; vec2 c=uv-0.5;
      if(uRain>0.0) uv += drop(uv)*uRain;
      float ca = uChroma*(1.0+uDamage*4.0)*length(c)*2.0;
      vec3 col;
      if (ca > 0.0004) { col = vec3(hdr(uv + c*ca).r, hdr(uv).g, hdr(uv - c*ca).b); } else col = hdr(uv);
      col += texture2D(tBloom, uv).rgb * uBloom;
      col = display(col);
      float l = dot(col, vec3(0.2126,0.7152,0.0722));
      // saturation that spares already-saturated colours (vibrance), then a gentle filmic S around mid-grey
      float mx = max(col.r, max(col.g, col.b)), mn = min(col.r, min(col.g, col.b));
      col = mix(vec3(l), col, uSat + (1.0 - (mx - mn)) * 0.06);
      col = clamp(col, 0.0, 1.0);
      vec3 s = col * col * (3.0 - 2.0 * col);
      col = mix(col, s, (uContrast - 1.0) * 2.2);
      col += uShadowTint * (1.0 - smoothstep(0.0, 0.45, l));
      col *= mix(vec3(1.0), uHighTint, smoothstep(0.45, 1.0, l));
      float v = smoothstep(0.85, 0.2, length(c*vec2(1.0,0.85)));
      col *= mix(1.0, v, uVignette);
      // G-LOC tunnel
      float tunnel = smoothstep(0.75-abs(uRedout)*0.55, 0.15, length(c));
      if(uRedout>0.0){ col *= mix(1.0, tunnel, uRedout); col = mix(col, vec3(l*0.6), uRedout*0.6); }
      else if(uRedout<0.0){ col = mix(col, vec3(0.6,0.0,0.0)*l+vec3(0.25,0,0), -uRedout*(1.0-tunnel*0.5)); }
      col = mix(col, vec3(0.8,0.05,0.02), uDamage*0.25*(1.0-v));
      col += uFlash;
      col += (h(uv*vec2(1920.0,1080.0)+fract(uTime))-0.5)*uGrain;
      gl_FragColor = vec4(clamp(col,0.0,1.0),1.0);
    }`,
};

export class Renderer {
  readonly renderer: THREE.WebGLRenderer;
  readonly scene = new THREE.Scene();
  readonly camera: THREE.PerspectiveCamera;
  readonly composer: EffectComposer;
  readonly bloom: UnrealBloomPass;
  readonly grade: ShaderPass;
  private renderPass: RenderPass;
  private samples = -1;
  profile: QualityProfile;
  pixelRatio = 1;
  private frameAvg = 16;
  private adaptT = 0;

  constructor(canvas: HTMLCanvasElement) {
    installAtmosphere();
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance', preserveDrawingBuffer: false, logarithmicDepthBuffer: true });
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 0.55;
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    this.camera = new THREE.PerspectiveCamera(62, innerWidth / innerHeight, 0.3, 60000);
    this.profile = profileFor(settings.quality);

    this.composer = new EffectComposer(this.renderer, new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType }));
    this.renderPass = new RenderPass(this.scene, this.camera);
    this.composer.addPass(this.renderPass);
    // Only genuinely hot pixels bloom (sun, lights, flames, specular glints); the sky and lit surfaces stay crisp.
    // The bloom chain runs at a fraction of the render resolution; its result is added in the final pass instead of a
    // separate full-resolution blend.
    this.bloom = new UnrealBloomPass(new THREE.Vector2(256, 256), 0.44, 0.42, 1.55);
    const bl = this.bloom as unknown as { highPassUniforms: Record<string, THREE.IUniform>; materialHighPassFilter: THREE.ShaderMaterial; blendMaterial: THREE.ShaderMaterial; renderTargetsHorizontal: THREE.WebGLRenderTarget[] };
    bl.highPassUniforms.smoothWidth.value = 0.45;
    // NaN/Inf from any shader must not reach the blur chain (it would spread into black blocks), and extreme HDR peaks
    // (sun glints on water) are compressed softly so the widest blur levels never show their square footprint
    bl.materialHighPassFilter.fragmentShader = bl.materialHighPassFilter.fragmentShader.replace(
      'vec4 texel = texture2D( tDiffuse, vUv );',
      'vec4 texel = texture2D( tDiffuse, vUv ); if ( any( isnan( texel ) ) || any( isinf( texel ) ) ) texel = vec4( 0.0 ); texel.rgb *= 1.0 / ( 1.0 + max( max( texel.r, texel.g ), texel.b ) / 12.0 );');
    bl.blendMaterial.visible = false;
    const bloomSize = this.bloom.setSize.bind(this.bloom);
    this.bloom.setSize = (w: number, h: number) => bloomSize(Math.max(2, w * this.profile.bloomRes * 2), Math.max(2, h * this.profile.bloomRes * 2));
    this.composer.addPass(this.bloom);
    this.grade = new ShaderPass(FinalShader);
    this.grade.material.toneMapped = false;
    this.grade.uniforms.tBloom.value = bl.renderTargetsHorizontal[0].texture;
    this.composer.addPass(this.grade);
    this.applyQuality();
    addEventListener('resize', () => this.resize());
  }

  applyQuality() {
    this.profile = profileFor(settings.quality);
    const p = this.profile;
    this.pixelRatio = Math.min(devicePixelRatio || 1, p.dpr) * settings.resScale;
    this.renderer.shadowMap.enabled = settings.shadows;
    this.bloom.enabled = settings.bloom;
    this.camera.far = p.far;
    this.camera.updateProjectionMatrix();
    // hardware MSAA on the HDR scene target: cheap on tile-based mobile GPUs and far cleaner than post AA
    const samples = Math.min(p.msaa, this.renderer.capabilities.maxSamples || 0);
    if (samples !== this.samples) {
      this.samples = samples;
      for (const rt of [this.composer.renderTarget1, this.composer.renderTarget2]) { rt.samples = samples; rt.dispose(); }
    }
    this.resize();
  }

  resize() {
    const w = innerWidth, h = innerHeight;
    this.renderer.setPixelRatio(this.pixelRatio);
    this.renderer.setSize(w, h, false);
    this.composer.setPixelRatio(this.pixelRatio);
    this.composer.setSize(w, h);
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
  }

  /** Dynamic resolution: keeps mobile at a smooth frame rate. */
  adapt(dt: number) {
    // gentle dynamic resolution: small steps, high floor, hysteresis — no sudden blur
    this.frameAvg = this.frameAvg * 0.97 + Math.min(dt * 1000, 80) * 0.03;
    this.adaptT += dt;
    if (this.adaptT < 2.5) return;
    this.adaptT = 0;
    const cap = Math.min(devicePixelRatio || 1, this.profile.dpr) * settings.resScale;
    const floor = Math.max(0.85, cap * 0.72);
    let pr = this.pixelRatio;
    if (this.frameAvg > 34 && pr > floor) pr = Math.max(floor, pr - 0.05);
    else if (this.frameAvg < 20 && pr < cap) pr = Math.min(cap, pr + 0.05);
    if (pr !== this.pixelRatio) { this.pixelRatio = pr; this.resize(); }
  }

  render(dt: number, t: number) {
    const u = this.grade.uniforms;
    u.uTime.value = t;
    u.uExposure.value = this.renderer.toneMappingExposure;
    u.uBloom.value = this.bloom.enabled ? 1 : 0;
    this.composer.render(dt);
  }

  screenshot(): string {
    this.composer.render(0);
    return this.renderer.domElement.toDataURL('image/png');
  }
}
