import * as THREE from 'three';

/**
 * Shared atmosphere: one height-fog model with sun in-scattering used by every material
 * (built-in materials through a ShaderChunk override, custom shaders through ATMO_GLSL), and a
 * Preetham sky whose horizon converges to exactly the same haze colour.
 *
 * The uniform values are plain objects on purpose: three's cloneUniforms() keeps plain objects by
 * reference, so every material compiled after installAtmosphere() shares them and Sky.update()
 * only has to mutate them once per frame.
 */
export const ATMO = {
  /** ambient in-scatter (horizon haze) radiance */
  col: { x: 0.3, y: 0.38, z: 0.5 },
  /** in-scatter radiance when looking straight into the sun */
  sunCol: { x: 0.6, y: 0.5, z: 0.4 },
  sunDir: { x: 0, y: 1, z: 0 },
  /** x: sea-level extinction (1/m), y: 1/scale height (1/m), z: extra uniform extinction (inside clouds), w: sun phase exponent */
  p: { x: 3e-5, y: 1 / 1800, z: 0, w: 8 },
  /** x/y: distance band over which everything fades fully into the haze (hides the far plane) */
  q: { x: 40000, y: 66000, z: 0, w: 0 },
};

export const ATMO_UNIFORMS = {
  uAtmoCol: { value: ATMO.col },
  uAtmoSunCol: { value: ATMO.sunCol },
  uAtmoSunDir: { value: ATMO.sunDir },
  uAtmoP: { value: ATMO.p },
  uAtmoQ: { value: ATMO.q },
};

/** GLSL helpers (needs cameraPosition, which three declares for every non-raw shader). */
export const ATMO_GLSL = /* glsl */ `
uniform vec3 uAtmoCol; uniform vec3 uAtmoSunCol; uniform vec3 uAtmoSunDir; uniform vec4 uAtmoP; uniform vec4 uAtmoQ;
float atmoOD(vec3 rel) {
  float d = length(rel);
  float y0 = max(cameraPosition.y, 0.0) * uAtmoP.y;
  float y1 = max(cameraPosition.y + rel.y, 0.0) * uAtmoP.y;
  float dy = y1 - y0;
  float I = abs(dy) > 1e-4 ? (exp(-y0) - exp(-y1)) / dy : exp(-y0);
  return (uAtmoP.x * I + uAtmoP.z) * d;
}
vec3 atmoInscatter(vec3 dir) {
  float s = pow(max(dot(dir, uAtmoSunDir), 0.0), uAtmoP.w);
  return mix(uAtmoCol, uAtmoSunCol, s);
}
float atmoFactor(vec3 rel) {
  return max(1.0 - exp(-atmoOD(rel)), smoothstep(uAtmoQ.x, uAtmoQ.y, length(rel)));
}
vec3 atmoApply(vec3 col, vec3 rel) {
  float f = atmoFactor(rel);
  return mix(col, atmoInscatter(rel / max(length(rel), 1e-3)), f);
}
float atmoFade(vec3 rel) { return 1.0 - atmoFactor(rel); }
`;

let installed = false;
/** Replace three's fog chunks with the shared height fog. Must run before the first material compiles. */
export function installAtmosphere() {
  if (installed) return;
  installed = true;
  const C = THREE.ShaderChunk as unknown as Record<string, string>;
  C.fog_pars_vertex = '#ifdef USE_FOG\nvarying vec3 vAtmoRel;\n#endif';
  C.fog_vertex = '#ifdef USE_FOG\nvAtmoRel = (vec4(mvPosition.xyz, 0.0) * viewMatrix).xyz;\n#endif';
  C.fog_pars_fragment = `#ifdef USE_FOG\nvarying vec3 vAtmoRel;\n${ATMO_GLSL}\n#endif`;
  C.fog_fragment = '#ifdef USE_FOG\ngl_FragColor.rgb = atmoApply(gl_FragColor.rgb, vAtmoRel);\n#endif';
  const lib = THREE.ShaderLib as unknown as Record<string, { uniforms: Record<string, THREE.IUniform> }>;
  for (const k of Object.keys(lib)) {
    const u = lib[k].uniforms;
    if (u && u.fogColor) Object.assign(u, ATMO_UNIFORMS);
  }
  Object.assign(THREE.UniformsLib.fog, ATMO_UNIFORMS);
}

// ---------------------------------------------------------------- Preetham sky (shader + CPU port)

export interface SkyParams { turbidity: number; rayleigh: number; mie: number; mieG: number }

const TOTAL_RAYLEIGH = [5.804542996261093e-6, 1.3562911419845635e-5, 3.0265902468824876e-5];
const MIE_CONST = [1.8399918514433978e14, 2.7798023919660528e14, 4.0790479543861094e14];
const CUTOFF = 1.6110731556870734;

/** CPU port of the sky shader below (without sun disc / overcast / night terms). Returns linear radiance before uScale. */
export function preetham(dx: number, dy: number, dz: number, sun: THREE.Vector3, p: SkyParams, out: number[]) {
  const zc = Math.max(-1, Math.min(1, sun.y));
  const sunE = 1000 * Math.max(0, 1 - Math.exp(-((CUTOFF - Math.acos(zc)) / 1.5)));
  const za = Math.acos(Math.max(0, dy));
  const inv = 1 / (Math.cos(za) + 0.15 * Math.pow(93.885 - (za * 180) / Math.PI, -1.253));
  const sR = 8.4e3 * inv, sM = 1.25e3 * inv;
  const cosT = dx * sun.x + dy * sun.y + dz * sun.z;
  const rPh = 0.05968310365946075 * (1 + Math.pow(cosT * 0.5 + 0.5, 2));
  const g = p.mieG, g2 = g * g;
  const mPh = 0.07957747154594767 * ((1 - g2) / Math.pow(1 - 2 * g * cosT + g2, 1.5));
  const mieC = 0.434 * (0.2 * p.turbidity * 10e-18);
  const hz = Math.max(0, Math.min(1, Math.pow(1 - sun.y, 5)));
  for (let i = 0; i < 3; i++) {
    const bR = TOTAL_RAYLEIGH[i] * p.rayleigh, bM = mieC * MIE_CONST[i] * p.mie;
    const fex = Math.exp(-(bR * sR + bM * sM));
    const ratio = (bR * rPh + bM * mPh) / (bR + bM);
    let lin = Math.pow(sunE * ratio * (1 - fex), 1.5);
    lin *= 1 + (Math.pow(sunE * ratio * fex, 0.5) - 1) * hz;
    const tex = (lin + 0.1 * fex) * 0.04 + (i === 1 ? 0.0003 : i === 2 ? 0.00075 : 0);
    out[i] = Math.pow(tex, 1 / 2.4);
  }
  return out;
}

export function makeSkyMaterial() {
  return new THREE.ShaderMaterial({
    name: 'AtmoSky',
    side: THREE.BackSide,
    depthWrite: false,
    uniforms: {
      turbidity: { value: 2 },
      rayleigh: { value: 1 },
      mieCoefficient: { value: 0.005 },
      mieDirectionalG: { value: 0.8 },
      sunPosition: { value: new THREE.Vector3() },
      up: { value: new THREE.Vector3(0, 1, 0) },
      uScale: { value: 0.3 },
      uOvercast: { value: 0 },
      uNightSky: { value: new THREE.Color(0, 0, 0) },
      /** rgb ground radiance, a = 1 to draw ground below the horizon (environment map) */
      uGround: { value: new THREE.Vector4(0.05, 0.06, 0.04, 0) },
      /** altitude used for the haze integral */
      uAlt: { value: 0 },
      uSunDisc: { value: 1 },
      ...ATMO_UNIFORMS,
    },
    vertexShader: /* glsl */ `
      uniform vec3 sunPosition; uniform float rayleigh; uniform float turbidity; uniform float mieCoefficient; uniform vec3 up;
      varying vec3 vWorldPosition; varying vec3 vSunDirection; varying vec3 vBetaR; varying vec3 vBetaM; varying float vSunE;
      const float e = 2.718281828459045;
      const vec3 totalRayleigh = vec3(5.804542996261093E-6, 1.3562911419845635E-5, 3.0265902468824876E-5);
      const vec3 MieConst = vec3(1.8399918514433978E14, 2.7798023919660528E14, 4.0790479543861094E14);
      const float cutoffAngle = 1.6110731556870734;
      void main() {
        vec4 worldPosition = modelMatrix * vec4(position, 1.0);
        vWorldPosition = worldPosition.xyz;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
        gl_Position.z = gl_Position.w;
        vSunDirection = normalize(sunPosition);
        float zc = clamp(dot(vSunDirection, up), -1.0, 1.0);
        vSunE = 1000.0 * max(0.0, 1.0 - pow(e, -((cutoffAngle - acos(zc)) / 1.5)));
        vBetaR = totalRayleigh * rayleigh;
        vBetaM = 0.434 * (0.2 * turbidity * 10E-18) * MieConst * mieCoefficient;
      }`,
    fragmentShader: /* glsl */ `
      varying vec3 vWorldPosition; varying vec3 vSunDirection; varying vec3 vBetaR; varying vec3 vBetaM; varying float vSunE;
      uniform float mieDirectionalG; uniform vec3 up; uniform float uScale; uniform float uOvercast; uniform vec3 uNightSky;
      uniform vec4 uGround; uniform float uAlt; uniform float uSunDisc;
      ${ATMO_GLSL}
      const float pi = 3.141592653589793;
      void main() {
        vec3 direction = normalize(vWorldPosition - cameraPosition);
        float zenithAngle = acos(max(0.0, dot(up, direction)));
        float inverse = 1.0 / (cos(zenithAngle) + 0.15 * pow(93.885 - ((zenithAngle * 180.0) / pi), -1.253));
        float sR = 8.4E3 * inverse, sM = 1.25E3 * inverse;
        vec3 Fex = exp(-(vBetaR * sR + vBetaM * sM));
        float cosTheta = dot(direction, vSunDirection);
        float rPhase = 0.05968310365946075 * (1.0 + pow(cosTheta * 0.5 + 0.5, 2.0));
        float g2 = mieDirectionalG * mieDirectionalG;
        float mPhase = 0.07957747154594767 * ((1.0 - g2) / pow(1.0 - 2.0 * mieDirectionalG * cosTheta + g2, 1.5));
        vec3 ratio = (vBetaR * rPhase + vBetaM * mPhase) / (vBetaR + vBetaM);
        vec3 Lin = pow(vSunE * ratio * (1.0 - Fex), vec3(1.5));
        Lin *= mix(vec3(1.0), pow(vSunE * ratio * Fex, vec3(0.5)), clamp(pow(1.0 - dot(up, vSunDirection), 5.0), 0.0, 1.0));
        vec3 L0 = vec3(0.1) * Fex;
        float sundisk = smoothstep(0.99995, 0.99998, cosTheta) * uSunDisc * (1.0 - uOvercast);
        L0 += (vSunE * 19000.0 * Fex) * sundisk;
        vec3 texColor = (Lin + L0) * 0.04 + vec3(0.0, 0.0003, 0.00075);
        vec3 col = pow(texColor, vec3(1.0 / 2.4)) * uScale;
        // overcast: flat grey dome, a little brighter towards the zenith
        float lum = dot(col, vec3(0.2126, 0.7152, 0.0722));
        col = mix(col, vec3(lum) * vec3(0.92, 0.96, 1.03) * (0.85 + 0.3 * max(direction.y, 0.0)), uOvercast);
        col += uNightSky * (1.3 - 0.6 * max(direction.y, 0.0));
        // aerial perspective: the haze integral to infinity, identical to what distant terrain converges to
        float k = max(uAtmoP.y, 1e-6);
        float od = uAtmoP.x * exp(-max(uAlt, 0.0) * k) / (k * max(direction.y, 0.004)) + uAtmoP.z * 6e4;
        vec3 haze = atmoInscatter(direction);
        col = mix(col, haze, 1.0 - exp(-od));
        if (uGround.a > 0.5 && direction.y < 0.0) {
          // environment map only: hazy ground below the horizon (darker underside lighting)
          float gd = max(uAlt, 300.0) / max(-direction.y, 0.02);
          col = mix(uGround.rgb, haze, 1.0 - exp(-uAtmoP.x * gd * 1.4));
        }
        gl_FragColor = vec4(col, 1.0);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  });
}
