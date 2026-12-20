import * as THREE from 'three';
import { smoothstep, lerp } from '../core/math';
import { ATMO, makeSkyMaterial, preetham, type SkyParams } from './Atmosphere';
import { deckState } from './Clouds';

export interface WeatherState {
  cloudCover: number; // 0..1
  overcast: number; // 0..1 darkening
  fog: number; // 0..1
  rain: number; // 0..1
  storm: boolean;
  windSpeed: number; // m/s
  windDir: number; // deg (direction wind blows FROM)
  turbulence: number; // 0..1
}

export const WEATHER_PRESETS: Record<string, { name: string; w: WeatherState }> = {
  clear: { name: '맑음', w: { cloudCover: 0.25, overcast: 0, fog: 0.1, rain: 0, storm: false, windSpeed: 3, windDir: 350, turbulence: 0.1 } },
  scattered: { name: '구름 조금', w: { cloudCover: 0.55, overcast: 0.1, fog: 0.2, rain: 0, storm: false, windSpeed: 6, windDir: 20, turbulence: 0.25 } },
  overcast: { name: '흐림', w: { cloudCover: 0.95, overcast: 0.55, fog: 0.45, rain: 0, storm: false, windSpeed: 9, windDir: 40, turbulence: 0.4 } },
  rain: { name: '비', w: { cloudCover: 1, overcast: 0.7, fog: 0.6, rain: 0.8, storm: false, windSpeed: 11, windDir: 70, turbulence: 0.55 } },
  storm: { name: '뇌우', w: { cloudCover: 1, overcast: 0.85, fog: 0.65, rain: 1, storm: true, windSpeed: 17, windDir: 100, turbulence: 0.9 } },
  fog: { name: '짙은 안개', w: { cloudCover: 0.6, overcast: 0.4, fog: 1, rain: 0, storm: false, windSpeed: 2, windDir: 0, turbulence: 0.05 } },
};

export class Sky {
  readonly sun = new THREE.DirectionalLight(0xffffff, 3);
  readonly moon = new THREE.DirectionalLight(0x9fb4ff, 0.0);
  readonly hemi = new THREE.HemisphereLight(0xbcd4ff, 0x4b4232, 0.25);
  readonly sunDir = new THREE.Vector3();
  readonly fog: THREE.FogExp2;
  readonly sky: THREE.Mesh<THREE.BoxGeometry, THREE.ShaderMaterial>;
  private stars: THREE.Points;
  private pmrem: THREE.PMREMGenerator;
  private envScene = new THREE.Scene();
  private envSky: THREE.Mesh<THREE.BoxGeometry, THREE.ShaderMaterial>;
  private envRT: THREE.WebGLRenderTarget | null = null;
  private lastEnvKey = '';
  hour = 10;
  weather: WeatherState = { ...WEATHER_PRESETS.clear.w };
  night = 0; // 0 day .. 1 full night
  horizonColor = new THREE.Color();
  private cNight = new THREE.Color();
  private cSun = new THREE.Color();
  private cSunLow = new THREE.Color(1, 0.55, 0.28);
  lightning = 0;
  /** extra uniform extinction while inside a cloud (whiteout), set by the game each frame */
  cloudFog = 0;
  private params: SkyParams = { turbidity: 2, rayleigh: 1, mie: 0.005, mieG: 0.8 };
  private tmp = [0, 0, 0];
  private acc = [0, 0, 0];

  constructor(private scene: THREE.Scene, private renderer: THREE.WebGLRenderer) {
    this.sky = new THREE.Mesh(new THREE.BoxGeometry(1, 1, 1), makeSkyMaterial());
    this.sky.scale.setScalar(40000);
    this.sky.renderOrder = -10;
    this.sky.frustumCulled = false;
    scene.add(this.sky);

    this.envSky = new THREE.Mesh(new THREE.BoxGeometry(1, 1, 1), makeSkyMaterial());
    this.envSky.material.uniforms.uSunDisc.value = 0;
    this.envSky.material.uniforms.uGround.value.w = 1;
    this.envSky.material.uniforms.uAlt.value = 400;
    this.envSky.scale.setScalar(1000);
    this.envScene.add(this.envSky);
    this.pmrem = new THREE.PMREMGenerator(renderer);

    this.sun.castShadow = true;
    const sc = this.sun.shadow.camera;
    sc.left = -90; sc.right = 90; sc.top = 90; sc.bottom = -90; sc.near = 1; sc.far = 1200;
    this.sun.shadow.bias = -0.0004;
    this.sun.shadow.normalBias = 0.6;
    scene.add(this.sun, this.sun.target, this.moon, this.moon.target, this.hemi);

    this.fog = new THREE.FogExp2(0xa8c0dc, 0.00004);
    scene.fog = this.fog;

    // stars
    const N = 2500, pos = new Float32Array(N * 3), col = new Float32Array(N * 3);
    for (let i = 0; i < N; i++) {
      const u = Math.random() * 2 - 1, t = Math.random() * Math.PI * 2, r = Math.sqrt(1 - u * u);
      pos.set([r * Math.cos(t) * 30000, Math.abs(u) * 30000 + 200, r * Math.sin(t) * 30000], i * 3);
      const b = 0.5 + Math.random() * 0.5, warm = Math.random();
      col.set([b * (0.85 + warm * 0.15), b * 0.9, b * (1.05 - warm * 0.2)], i * 3);
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    g.setAttribute('color', new THREE.BufferAttribute(col, 3));
    this.stars = new THREE.Points(g, new THREE.PointsMaterial({ size: 2, sizeAttenuation: false, vertexColors: true, transparent: true, opacity: 0, fog: false, depthWrite: false }));
    this.stars.frustumCulled = false;
    this.stars.renderOrder = -9;
    scene.add(this.stars);

    this.setTime(this.hour);
  }

  setWeather(w: WeatherState) { this.weather = { ...w }; this.lastEnvKey = ''; }

  setTime(h: number) {
    this.hour = ((h % 24) + 24) % 24;
    const a = ((this.hour - 6) / 12) * Math.PI;
    const elev = Math.sin(a) * 62 * (Math.PI / 180) - 0.03;
    const az = a; // 6h east → 12h south → 18h west
    this.sunDir.set(Math.cos(elev) * Math.cos(az), Math.sin(elev), Math.cos(elev) * Math.sin(az) * 0.85 + 0.35 * Math.cos(elev)).normalize();
    this.lastEnvKey = '';
  }

  /** Average sky radiance at a low elevation: the colour distant terrain and the horizon converge to. */
  private horizonRadiance(sd: THREE.Vector3, ov: number, nightSky: THREE.Color, scale: number) {
    const e = 0.035, ce = Math.sqrt(1 - e * e);
    const a = this.acc; a[0] = a[1] = a[2] = 0;
    for (let i = 0; i < 8; i++) {
      const az = (i / 8) * Math.PI * 2;
      preetham(Math.cos(az) * ce, e, Math.sin(az) * ce, sd, this.params, this.tmp);
      a[0] += this.tmp[0] / 8; a[1] += this.tmp[1] / 8; a[2] += this.tmp[2] / 8;
    }
    const h = Math.hypot(sd.x, sd.z) || 1;
    preetham((sd.x / h) * ce, e, (sd.z / h) * ce, sd, this.params, this.tmp);
    const fin = (v: number[], o: { x: number; y: number; z: number }) => {
      let r = v[0] * scale, g = v[1] * scale, b = v[2] * scale;
      const lum = r * 0.2126 + g * 0.7152 + b * 0.0722;
      r = lerp(r, lum * 0.92 * 0.9, ov); g = lerp(g, lum * 0.96 * 0.9, ov); b = lerp(b, lum * 1.03 * 0.9, ov);
      o.x = r + nightSky.r * 1.3; o.y = g + nightSky.g * 1.3; o.z = b + nightSky.b * 1.3;
    };
    fin(a, ATMO.col);
    fin(this.tmp, ATMO.sunCol);
    // the sun-side glow never gets darker than the ambient haze
    ATMO.sunCol.x = Math.max(ATMO.sunCol.x, ATMO.col.x); ATMO.sunCol.y = Math.max(ATMO.sunCol.y, ATMO.col.y); ATMO.sunCol.z = Math.max(ATMO.sunCol.z, ATMO.col.z);
  }

  update(camera: THREE.Camera, focus: THREE.Vector3, dt: number) {
    const w = this.weather;
    const sd = this.sunDir;
    const el = sd.y;
    const day = smoothstep(-0.12, 0.08, el);
    this.night = 1 - day;
    const P = this.params;
    // above a stratus deck the sky is clear again and the sun shines at full strength
    const ds = deckState(w.cloudCover, w.overcast);
    const above = ds.amt * smoothstep(ds.y + 100, ds.y + 700, camera.position.y);
    const ov = w.overcast * (1 - above);
    P.turbidity = lerp(2.4, 12, ov) + w.fog * 2;
    P.rayleigh = lerp(1.1, 2.6, smoothstep(0.35, -0.05, el)) * (1 - ov * 0.5);
    P.mie = lerp(0.0035, 0.02, ov) + w.fog * 0.006;
    P.mieG = 0.8;
    const scale = 0.25;
    const nightSky = this.cNight.setRGB(0.0022, 0.0038, 0.0085).multiplyScalar(this.night * (1 - ov * 0.5));
    const setSky = (m: THREE.ShaderMaterial) => {
      const uu = m.uniforms;
      uu.turbidity.value = P.turbidity;
      uu.rayleigh.value = P.rayleigh;
      uu.mieCoefficient.value = P.mie;
      uu.mieDirectionalG.value = P.mieG;
      uu.sunPosition.value.copy(sd);
      uu.uScale.value = scale;
      uu.uOvercast.value = ov;
      uu.uNightSky.value.copy(nightSky);
    };
    setSky(this.sky.material);
    this.sky.material.uniforms.uAlt.value = camera.position.y;
    this.sky.position.copy(camera.position);
    this.stars.position.copy(camera.position);
    (this.stars.material as THREE.PointsMaterial).opacity = smoothstep(0.35, 0.95, this.night) * (1 - w.cloudCover * 0.8 * (1 - above));

    // Sun light: colour shifts to orange near horizon, dims with overcast
    const low = smoothstep(0.35, 0.0, el);
    const sunCol = this.cSun.setRGB(1, 0.96, 0.9).lerp(this.cSunLow, low);
    const sunI = day * (5.4 - low * 2.6) * (1 - ov * 0.8);
    this.sun.color.copy(sunCol);
    this.sun.intensity = sunI + this.lightning * 6;
    this.sun.position.copy(focus).addScaledVector(sd, 600);
    this.sun.target.position.copy(focus);
    this.moon.position.copy(focus).addScaledVector(sd, -600);
    this.moon.target.position.copy(focus);
    this.moon.intensity = this.night * 1.15 * (1 - ov * 0.6);
    this.hemi.intensity = 0.04 + day * 0.05 + ov * 0.22 * day + this.night * 0.06 + this.lightning * 2;
    this.hemi.color.setRGB(lerp(0.75, 0.6, ov), lerp(0.85, 0.65, ov), 1);

    // Haze: one height-fog model shared by every material and by the sky's horizon
    this.horizonRadiance(sd, ov, nightSky, scale);
    ATMO.sunDir.x = sd.x; ATMO.sunDir.y = sd.y; ATMO.sunDir.z = sd.z;
    ATMO.p.x = 2.2e-5 + w.fog * 2e-5 + Math.pow(w.fog, 4) * 7e-4 + w.rain * 7e-5;
    ATMO.p.y = 1 / (900 + (1 - w.fog) * 1800);
    ATMO.p.z = this.cloudFog;
    this.cloudFog = 0;
    ATMO.p.w = lerp(9, 4, low);
    const far = (camera as THREE.PerspectiveCamera).far || 70000;
    ATMO.q.x = far * 0.62; ATMO.q.y = far * 0.97;
    if (this.lightning > 0) {
      const l = this.lightning * 0.5;
      ATMO.col.x = lerp(ATMO.col.x, 0.8, l); ATMO.col.y = lerp(ATMO.col.y, 0.85, l); ATMO.col.z = lerp(ATMO.col.z, 1, l);
    }
    this.horizonColor.setRGB(ATMO.col.x, ATMO.col.y, ATMO.col.z);
    this.fog.color.copy(this.horizonColor);
    this.fog.density = ATMO.p.x;
    // exposure: brighter base so sunlit paint reads as it should, and the eye adapts as the sun gets low
    this.renderer.toneMappingExposure = lerp(0.8, 1.3, this.night) * lerp(1, 1.35, ov * day) * (1 + 0.85 * low * day);

    this.lightning = Math.max(0, this.lightning - dt * 4);

    // Environment map (IBL) refresh when the sun/weather changes noticeably
    const key = `${sd.x.toFixed(2)},${sd.y.toFixed(2)},${w.overcast.toFixed(2)},${w.fog.toFixed(2)}`;
    if (key !== this.lastEnvKey) {
      this.lastEnvKey = key;
      const em = this.envSky.material;
      setSky(em);
      // ground below the horizon: albedo x (sun + sky irradiance) / pi
      const irr = sunI * Math.max(el, 0) + (ATMO.col.x + ATMO.col.y + ATMO.col.z) / 3 * Math.PI * 0.9 + this.moon.intensity * 0.3;
      em.uniforms.uGround.value.set(0.11 * irr / Math.PI, 0.125 * irr / Math.PI, 0.085 * irr / Math.PI, 1);
      const old = this.envRT;
      this.envRT = this.pmrem.fromScene(this.envScene, 0, 1, 2000);
      this.scene.environment = this.envRT.texture;
      this.scene.environmentIntensity = lerp(1, 0.5, this.night) * lerp(1, 0.85, w.overcast);
      old?.dispose();
    }
  }
}
