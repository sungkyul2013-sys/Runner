import * as THREE from 'three';
/** Uniform objects shared by reference between all materials */
export const U = {
  uSunDir: { value: new THREE.Vector3(.5, .5, .5).normalize() }, uSunE: { value: new THREE.Vector3(1, 1, 1) },
  /** the eight nearest street lamps: place from the camera and half size, colour times strength, how many */ uLp: { value: Array.from({ length: 8 }, () => new THREE.Vector4()) }, uLq: { value: Array.from({ length: 8 }, () => new THREE.Vector3()) }, uLn: { value: 0 },
  /** the tunnel around the player's machine, see cvEnv: direction and offsets; along, half width, height, strength */ uCv: { value: new THREE.Vector4(1, 0, 0, 0) }, uCw: { value: new THREE.Vector4(0, 5, 5, 0) }, /** which light surrounds the machine: 0 a tunnel, above that the stages of core/stage.ts */ uCk: { value: 0 },
  uCamW: { value: new THREE.Vector3() }, uCamAlt: { value: 2 }, uTime: { value: 0 }, uNight: { value: 0 }, uWet: { value: 0 }, /** showroom lights: floor centre relative to the camera, strength */ uStd: { value: new THREE.Vector4(0, 0, 0, 0) },
  uTrans: { value: null as THREE.Texture | null }, uSkyView: { value: null as THREE.Texture | null }, uAmbient: { value: null as THREE.Texture | null },
  uAP: { value: null as THREE.Texture | null }, uAPp: { value: new THREE.Vector4(100000, 0, 1, 0) }, uViewR: { value: new THREE.Matrix3() }, uProjT: { value: new THREE.Vector2(1, 1) },
  uSunMask: { value: null as THREE.Texture | null }, uSunMaskP: { value: new THREE.Vector4(0, 0, 1 / 64000, 0) },
  uShadow: { value: null as THREE.Texture | null }, uShadowM: { value: [new THREE.Matrix4(), new THREE.Matrix4(), new THREE.Matrix4(), new THREE.Matrix4()] }, /** hero cascade: on, texel in metres */ uShadowH: { value: new THREE.Vector2(0, .01) }, uShadowS: { value: new THREE.Vector4(40, 160, 700, 1 / 2048) },
  uEnv: { value: null as THREE.Texture | null }, uWind: { value: new THREE.Vector2(6, 2) }, uLampT: { value: null as THREE.Texture | null }, uLampP: { value: new THREE.Vector4(0, 0, 1 / 640, 0) }, uOccH: { value: null as THREE.Texture | null }, uOccA: { value: null as THREE.Texture | null }, uOccB: { value: null as THREE.Texture | null }, uOccP: { value: new THREE.Vector4(0, 0, 1e9, 0) }, uOccQ: { value: new THREE.Vector4(0, 0, 1e9, 0) }, uOccF: { value: 1 }, uTier: { value: 2 }, uOccN: { value: 160 }, uDet: { value: null as THREE.Texture | null }, uFa: { value: null as THREE.Texture | null }, uFn: { value: null as THREE.Texture | null },
};
export type Shared = typeof U;
/** world position of the camera in doubles; all meshes are placed relative to it */
export const cam = { x: 0, y: 10, z: 0 };
export const tier = { name: 'high' as 'low' | 'mid' | 'high' | 'ultra', msaa: 4, cloudScale: .5, cloudSteps: 40, shadow: 2048, terrainHalf: false, buildingR: 1500, treeR: 900, scale: 1 };
export const isTouch = typeof matchMedia !== 'undefined' && matchMedia('(pointer: coarse)').matches;
