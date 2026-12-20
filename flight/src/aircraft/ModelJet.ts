import * as THREE from 'three';
import type { AircraftSpec } from './specs';
import { hinge, flameVS, flameFS, type AircraftVisual, type Hinged } from './Builder';
import { buildGearLeg } from './Gear';
import { missileGeo, buildPilot } from './Jet';
import { sharedMats } from './JetSkin';
import { modelAlbedo, type ModelAsset, type Marking } from './Models';
import { GLOW } from '../world/Airport';

const DEG = Math.PI / 180;

/** Per-airframe dressing: our own markings (atlas px, 1024 basis), nozzle exits, stores, paint gloss. */
interface Look {
  marks: Marking[];
  nozzles?: { x: number; y: number; z: number; r: number }[];
  flat?: boolean;
  stores?: [number, number, number, boolean][]; // right-side positions (mirrored); true = pylon
  coat: number;
}
const LOOK: Record<string, Look> = {
  f22: {
    marks: [{ kind: 'roundel', x: 101, y: 400, r: 24 }, { kind: 'roundel', x: 835, y: 746, r: 24 }, { kind: 'emblem', x: 60, y: 590, r: 22 }, { kind: 'emblem', x: 60, y: 818, r: 22 }],
    nozzles: [{ x: -0.62, y: 0.06, z: 6.45, r: 0.4 }, { x: 0.62, y: 0.06, z: 6.45, r: 0.4 }], flat: true, coat: 0.35,
  },
  f16: {
    marks: [{ kind: 'roundel', x: 220, y: 296, r: 14 }, { kind: 'roundel', x: 291, y: 296, r: 14 }, { kind: 'roundel', x: 66, y: 386, r: 17 }, { kind: 'roundel', x: 837, y: 766, r: 17 }, { kind: 'emblem', x: 828, y: 530, r: 20 }, { kind: 'emblem', x: 828, y: 652, r: 20 }],
    stores: [[4.74, 0.24, 0.55, false], [3.55, -0.1, 0.75, true], [2.62, -0.16, 0.35, true]], coat: 0.7,
  },
  su57: {
    marks: [57, 497, 388, 840].map((x, i) => ({ kind: 'roundel' as const, x, y: i < 2 ? 487 : 813, r: 14 })).concat([{ kind: 'roundel', x: 45, y: 645, r: 13 }, { kind: 'roundel', x: 100, y: 730, r: 13 }]),
    nozzles: [{ x: -0.78, y: -0.12, z: 6.8, r: 0.5 }, { x: 0.78, y: -0.12, z: 6.8, r: 0.5 }], coat: 0.45,
  },
  f15e: { marks: [{ kind: 'emblem', x: 62, y: 570, r: 24 }, { kind: 'emblem', x: 220, y: 845, r: 24 }, { kind: 'roundel', x: 80, y: 380, r: 15 }, { kind: 'roundel', x: 460, y: 376, r: 15 }], coat: 0.5 },
  rafale: { marks: [{ kind: 'roundel', x: 45, y: 284, r: 15 }, { kind: 'roundel', x: 535, y: 284, r: 15 }, { kind: 'roundel', x: 345, y: 905, r: 15 }, { kind: 'roundel', x: 861, y: 905, r: 15 }], coat: 0.6 },
};

/**
 * Assembles a scanned airframe into the game's visual contract: static skin split into
 * fuselage / wings / tail (for part loss), all-moving stabilators on their spindles, gear doors
 * on their hinge lines, our own oleo landing gear, burner plumes, nav lights, stores and pilot.
 * `liveryIdx < 0` keeps the factory scheme with hostile markings.
 */
export function buildModelJet(spec: AircraftSpec, A: ModelAsset, liveryIdx: number, withLights: boolean, physical: boolean): AircraftVisual {
  const F = A.fit;
  const look = LOOK[A.id] ?? { marks: [], coat: 0.5 };
  const hostile = liveryIdx < 0;
  const lv = hostile ? null : spec.liveries[liveryIdx % spec.liveries.length];
  const recolor = lv !== null && liveryIdx % spec.liveries.length !== 0;
  const map = modelAlbedo(A, hostile ? 'hostile' : `${liveryIdx % spec.liveries.length}`, recolor ? lv!.base : null, look.marks, hostile);
  const glossy = !!lv && lv.rough < 0.36;
  const pp = { map, normalMap: A.normal, normalScale: new THREE.Vector2(1, -1), roughnessMap: A.orm, metalnessMap: A.orm, roughness: 1, metalness: 1, envMapIntensity: 1.15 };
  const paint: THREE.MeshStandardMaterial = physical
    ? new THREE.MeshPhysicalMaterial({ ...pp, clearcoat: glossy ? 0.95 : look.coat, clearcoatRoughness: glossy ? 0.06 : 0.28 })
    : new THREE.MeshStandardMaterial(pp);
  const M = sharedMats(physical, true);
  const hud = new THREE.MeshBasicMaterial({ color: 0x7dffb0, transparent: true, opacity: 0.16, depthWrite: false, blending: THREE.AdditiveBlending });

  const root = new THREE.Group();
  const body = new THREE.Group(); root.add(body);
  const wingL = new THREE.Group(), wingR = new THREE.Group(), tail = new THREE.Group();
  body.add(wingL, wingR, tail);
  const interior = new THREE.Group(); body.add(interior);
  const elevators: Hinged[] = [];
  let canopy: THREE.Mesh | null = null;
  const doors: { o: THREE.Object3D; side: number }[] = [];
  const add = (g: THREE.BufferGeometry, m: THREE.Material, parent: THREE.Object3D, shadow = true) => {
    const o = new THREE.Mesh(g, m); o.castShadow = shadow; o.receiveShadow = true; parent.add(o); return o;
  };
  for (const p of A.parts) {
    const n = p.name;
    if (n === 'body') add(p.geo, paint, body);
    else if (n === 'wingL') add(p.geo, paint, wingL);
    else if (n === 'wingR') add(p.geo, paint, wingR);
    else if (n === 'tail') add(p.geo, paint, tail);
    else if (/^(stab|can)[LR]$/.test(n) && p.pivot) {
      const a = new THREE.Vector3(...p.pivot), b = a.clone().add(new THREE.Vector3(1, 0, 0));
      const can = n.startsWith('can'), left = n.endsWith('L');
      const h = hinge(p.geo.clone(), a, b, paint, can ? -1 : 1, (can ? 14 : 20) * DEG, can ? body : tail) as Hinged & { roll?: number };
      if (!can) h.roll = (left ? 1 : -1) * 12 * DEG;
      elevators.push(h);
    } else if (n === 'canopy') {
      canopy = add(p.geo, M.glass, body, false);
      canopy.renderOrder = 2;
      const r = add(p.geo, M.glassRefl, body, false); r.renderOrder = 3;
    } else if (n === 'cockpit') add(p.geo, paint, interior, false);
    else if (n === 'hud') add(p.geo, hud, interior, false);
    else if (n === 'iglass') add(p.geo, M.glass, interior, false);
    else if (n.startsWith('door') && p.pivot) {
      const piv = new THREE.Group(); piv.position.set(...p.pivot);
      const g = p.geo.clone(); g.translate(-p.pivot[0], -p.pivot[1], -p.pivot[2]);
      add(g, paint, piv); body.add(piv);
      doors.push({ o: piv, side: p.side ?? 1 });
    }
  }

  // ---- burner plumes + nozzle glow
  const flameUniforms = { uThr: { value: 0 }, uAB: { value: 0 }, uTime: { value: 0 } };
  const flameMat = new THREE.ShaderMaterial({ uniforms: flameUniforms, vertexShader: flameVS, fragmentShader: flameFS, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide });
  const flames: THREE.Mesh[] = [];
  const nozzles: THREE.Vector3[] = [];
  for (const N of look.nozzles ?? F.nozzles) {
    const r = Math.max(0.25, N.r);
    const fl = new THREE.Mesh(new THREE.CylinderGeometry(0.2, r * 0.92, 9, 18, 8, true).translate(0, -4.5, 0), flameMat);
    fl.rotation.x = -Math.PI / 2; fl.position.set(N.x, N.y, N.z - 0.15); fl.frustumCulled = false;
    if (look.flat) fl.scale.set(1.25, 1, 0.62);
    body.add(fl); flames.push(fl);
    const gl = new THREE.Mesh(new THREE.CircleGeometry(r * 0.86, 24), M.glow.clone());
    gl.position.set(N.x, N.y, N.z - 0.3); gl.name = 'nozzleGlow';
    if (look.flat) gl.scale.set(1.2, 0.62, 1);
    body.add(gl);
    nozzles.push(new THREE.Vector3(N.x, N.y, N.z));
  }

  // ---- stores (missiles on rails / pylons)
  if (look.stores) {
    const mg = missileGeo(3.65, 0.09);
    look.stores.forEach(([x, y, z, pylon], k) => {
      for (const sd of [-1, 1]) {
        const grp = sd < 0 ? wingL : wingR;
        if (pylon) {
          const py = new THREE.Mesh(new THREE.BoxGeometry(0.07, 0.26, 1.7), M.dark); py.position.set(sd * x, y + 0.13, z); grp.add(py);
        }
        const ms = new THREE.Group();
        const b = new THREE.Mesh(mg.body, M.missile); b.castShadow = true; ms.add(b);
        ms.add(new THREE.Mesh(mg.fins, M.missileFin));
        ms.position.set(sd * x, y - (pylon ? 0.12 : 0), z - 0.2);
        ms.name = 'missile'; ms.userData.slot = k * 2 + (sd > 0 ? 1 : 0);
        grp.add(ms);
      }
    });
  }

  // ---- pilot, arresting hook
  const pilot = buildPilot(M, F.eye[1], F.eye[2]);
  body.add(pilot);
  let hookObj: THREE.Object3D | null = null;
  if (spec.hook) {
    const h = new THREE.Group(); h.position.set(0, F.hook[1] + 0.05, F.hook[2]);
    const arm = new THREE.Mesh(new THREE.BoxGeometry(0.07, 0.06, 1.5).translate(0, 0, 0.75), M.metal);
    const shoe = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.08, 0.2).translate(0, -0.02, 1.5), M.dark);
    h.add(arm, shoe); body.add(h); hookObj = h;
  }

  // ---- landing gear: our oleo legs at the airframe's wells (the scan's own bays and doors are used)
  const gearMats = { strut: M.gear, chrome: M.chrome, dark: M.dark, tyre: M.tyre, hub: M.hub, door: paint, well: M.well, pant: paint };
  const gear = spec.gear.map((gd) => buildGearLeg(spec, gd, gearMats, body, () => F.yBot, true));
  const doorAnim = (gf: number) => {
    const open = THREE.MathUtils.smoothstep(gf, 0, 0.35);
    for (const d of doors) d.o.rotation.z = d.side * open * 92 * DEG;
  };

  // ---- nav lights + landing light
  const tipL = new THREE.Vector3(...F.tipL), tipR = new THREE.Vector3(...F.tipR);
  tipL.z = tipR.z = (tipL.z + tipR.z) / 2;
  const tailP = new THREE.Vector3(0, F.yWing + 0.25, F.zTail - 0.2);
  const navG = new THREE.BufferGeometry();
  navG.setAttribute('position', new THREE.Float32BufferAttribute([tipL.x - 0.05, tipL.y, tipL.z, tipR.x + 0.05, tipR.y, tipR.z, tailP.x, tailP.y, tailP.z, tipL.x, tipL.y, tipL.z + 0.3, tipR.x, tipR.y, tipR.z + 0.3, 0, F.yBot - 0.05, 0], 3));
  navG.setAttribute('color', new THREE.Float32BufferAttribute(new Array(18).fill(0), 3));
  const nav = new THREE.Points(navG, new THREE.PointsMaterial({ size: 9, sizeAttenuation: false, map: GLOW, vertexColors: true, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false }));
  nav.frustumCulled = false;
  body.add(nav);
  let landingLight: THREE.SpotLight | null = null;
  if (withLights) {
    landingLight = new THREE.SpotLight(0xfff4e0, 0, 900, 0.32, 0.5, 1.2);
    const ng = spec.gear.find((g) => g.nose);
    landingLight.position.set(0, (ng?.p[1] ?? -1) + 0.6, (ng?.p[2] ?? -4) - 0.2);
    landingLight.target.position.set(0, -F.length * 0.6, -F.length * 3);
    body.add(landingLight, landingLight.target);
  }

  return {
    root, body, ailerons: [], flaps: [], elevators, rudders: [], airbrakes: [], props: [], flames, nozzles, gear, nav, landingLight,
    wingL, wingR, tail, tipL, tipR, paint, canopy, radius: Math.max(F.length, F.span) / 2, flameUniforms,
    tvc: [], hook: hookObj, pilot, formation: [], interior, doorAnim, model: A.id,
  };
}
