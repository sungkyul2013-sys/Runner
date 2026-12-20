import * as THREE from 'three';
import type { AircraftSpec, GearDef } from './specs';
import type { GearVis } from './Builder';

/**
 * Landing-gear legs with working suspension: the chrome oleo piston slides in a painted outer
 * cylinder, the torque links scissor with compression, tyres squash under load, spring-steel legs
 * flex, and gear-bay doors open with the extension cycle.
 */
export interface GearMats {
  strut: THREE.Material; chrome: THREE.Material; dark: THREE.Material; tyre: THREE.Material;
  hub: THREE.Material; door: THREE.Material; well: THREE.Material; pant: THREE.Material;
}

const UP = new THREE.Vector3(0, 1, 0);

/** Rounded tyre (lathe) with two tread grooves; axle along X. */
function tyreGeo(r: number, w: number) {
  const rin = r * 0.6, hw = w / 2, n = 4.5;
  const pts: THREE.Vector2[] = [];
  const N = 26;
  for (let i = 0; i <= N; i++) {
    const ph = -Math.PI / 2 + (i / N) * Math.PI;
    const c = Math.cos(ph), s = Math.sin(ph);
    let rad = rin + (r - rin) * Math.pow(Math.abs(c), 2 / n);
    const ax = hw * Math.sign(s) * Math.pow(Math.abs(s), 2 / n);
    const a = Math.abs(ax) / hw;
    if (a > 0.16 && a < 0.27) rad -= r * 0.018;
    pts.push(new THREE.Vector2(rad, ax));
  }
  const g = new THREE.LatheGeometry(pts, 28);
  g.rotateZ(Math.PI / 2);
  return g;
}

/** Wheel hub: rim, dished face with bolt circle (so the spin is visible), brake disc. */
function hubGeo(r: number, w: number) {
  const rin = r * 0.6;
  const parts: THREE.BufferGeometry[] = [];
  const rim = new THREE.CylinderGeometry(rin * 1.01, rin * 1.01, w * 0.86, 22, 1, true);
  parts.push(rim);
  for (const sd of [-1, 1]) {
    const face = new THREE.CylinderGeometry(rin * 0.97, rin * 0.97, 0.01, 22).translate(0, sd * w * 0.36, 0);
    const cap = new THREE.CylinderGeometry(rin * 0.32, rin * 0.4, w * 0.12, 14).translate(0, sd * (w * 0.4 + 0.01), 0);
    parts.push(face, cap);
    for (let k = 0; k < 6; k++) {
      const a = (k / 6) * Math.PI * 2;
      parts.push(new THREE.CylinderGeometry(rin * 0.07, rin * 0.07, w * 0.08, 6).translate(Math.cos(a) * rin * 0.62, sd * (w * 0.39), Math.sin(a) * rin * 0.62));
    }
  }
  const g = mergeGeos(parts);
  g.rotateZ(Math.PI / 2);
  return g;
}

export function mergeGeos(list: THREE.BufferGeometry[]) {
  const ni = list.map((g) => (g.index ? g.toNonIndexed() : g));
  let n = 0;
  for (const g of ni) n += g.getAttribute('position').count;
  const pos = new Float32Array(n * 3), nor = new Float32Array(n * 3), uv = new Float32Array(n * 2);
  let o = 0;
  for (const g of ni) {
    if (!g.getAttribute('normal')) g.computeVertexNormals();
    const p = g.getAttribute('position'), q = g.getAttribute('normal'), u = g.getAttribute('uv');
    for (let i = 0; i < p.count; i++) {
      pos[(o + i) * 3] = p.getX(i); pos[(o + i) * 3 + 1] = p.getY(i); pos[(o + i) * 3 + 2] = p.getZ(i);
      nor[(o + i) * 3] = q.getX(i); nor[(o + i) * 3 + 1] = q.getY(i); nor[(o + i) * 3 + 2] = q.getZ(i);
      if (u) { uv[(o + i) * 2] = u.getX(i); uv[(o + i) * 2 + 1] = u.getY(i); }
    }
    o += p.count;
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.BufferAttribute(nor, 3));
  g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  return g;
}

/** A unit-length bar (along +Y from 0..1) that can be stretched between two points every frame. */
function bar(w: number, t: number, mat: THREE.Material, parent: THREE.Object3D, round = false) {
  const g = round ? new THREE.CylinderGeometry(w / 2, w / 2, 1, 8).translate(0, 0.5, 0) : new THREE.BoxGeometry(w, 1, t).translate(0, 0.5, 0);
  const m = new THREE.Mesh(g, mat);
  m.castShadow = true;
  parent.add(m);
  const d = new THREE.Vector3();
  return (a: THREE.Vector3, b: THREE.Vector3) => {
    d.subVectors(b, a);
    const l = d.length();
    m.position.copy(a);
    m.scale.set(1, Math.max(l, 1e-3), 1);
    if (l > 1e-4) m.quaternion.setFromUnitVectors(UP, d.multiplyScalar(1 / l));
  };
}

function cyl(r0: number, r1: number, y0: number, y1: number, mat: THREE.Material, parent: THREE.Object3D, x = 0, z = 0, seg = 12) {
  const m = new THREE.Mesh(new THREE.CylinderGeometry(r1, r0, Math.abs(y1 - y0), seg).translate(x, (y0 + y1) / 2, z), mat);
  m.castShadow = true;
  parent.add(m);
  return m;
}

/**
 * @param bellyY  fuselage lower-surface height (body frame) at a given z, used to seat bay doors
 */
export function buildGearLeg(spec: AircraftSpec, gd: GearDef, M: GearMats, body: THREE.Object3D, bellyY: (z: number) => number, noBay = false): GearVis {
  const G = spec.geom;
  const r = gd.wheelR, tr = gd.travel;
  const top = gd.p[1] + r + gd.travel + Math.max(0.35, r * 1.6);
  const len = top - (gd.p[1] + r);
  const side = Math.sign(gd.p[0]);
  const nose = !!gd.nose;
  const heavy = G.style === 'airliner' || G.style === 'turboprop';
  const tail = nose && gd.p[2] > 0; // taildragger tail wheel
  const spring = !spec.retract && !nose; // spring-steel main legs
  const twin = (!nose && spec.mass > 30000) || (nose && heavy);
  const w = r * (heavy ? 0.74 : 0.66);
  const ro = THREE.MathUtils.clamp(r * 0.2, 0.035, 0.16), ri = ro * 0.7;

  const rootO = new THREE.Group();
  rootO.position.set(gd.p[0], top, gd.p[2]);
  body.add(rootO);

  // ---- layout (rootO frame, y=0 at the pivot, axle at -len + compression)
  type Kind = 'trail' | 'twin' | 'side' | 'crown' | 'spring' | 'tail';
  const kind: Kind = tail ? 'tail' : spring ? 'spring' : twin ? 'twin' : nose ? (spec.retract ? 'trail' : 'crown') : 'side';
  let sx = 0, sz = 0, yPB = 0;
  if (kind === 'trail') { sz = -(r + ro + 0.05); yPB = r * 0.3; }
  else if (kind === 'side') { sx = side * (w / 2 + ro + 0.035); }
  else if (kind === 'crown') { yPB = r + ro + 0.04; }

  const piston = new THREE.Group();
  piston.position.set(sx, -len, sz);
  rootO.add(piston);
  const squash = new THREE.Group();
  squash.position.set(-sx, 0, -sz);
  piston.add(squash);
  const wheel = new THREE.Group();
  squash.add(wheel);

  // wheels
  const tyreG = tyreGeo(r, w), hubG = hubGeo(r, w);
  const offs = twin ? [-(w / 2 + ro + 0.03), w / 2 + ro + 0.03] : [0];
  for (const ox of offs) {
    const t = new THREE.Mesh(tyreG, M.tyre); t.position.x = ox; t.castShadow = true; t.receiveShadow = true;
    const h = new THREE.Mesh(hubG, M.hub); h.position.x = ox; h.castShadow = true;
    wheel.add(t, h);
  }
  // axle + brake housing (non-rotating)
  const axleL = twin ? (w + ro + 0.03) * 2 : Math.abs(sx) + w * 0.55;
  const axle = new THREE.Mesh(new THREE.CylinderGeometry(r * 0.13, r * 0.13, axleL, 10), M.dark);
  axle.rotation.z = Math.PI / 2; axle.position.x = twin ? 0 : sx / 2;
  squash.add(axle);
  if (!twin) {
    const brake = new THREE.Mesh(new THREE.CylinderGeometry(r * 0.42, r * 0.42, w * 0.16, 14), M.dark);
    brake.rotation.z = Math.PI / 2; brake.position.x = Math.sign(sx || 1) * w * 0.36;
    squash.add(brake);
  }

  const anims: ((comp: number, gearFrac: number) => void)[] = [];
  const squashMax = heavy ? 0.035 : spec.retract ? 0.045 : 0.07;
  anims.push((comp) => {
    const s = squashMax * THREE.MathUtils.clamp(comp / (tr * 0.6), 0, 1);
    squash.scale.set(1 + s * 0.35, 1 - s, 1);
    squash.position.y = -s * r;
  });

  if (kind === 'spring' || kind === 'tail') {
    // spring-steel leg: fixed root on the fuselage, flexes down to the axle
    const R0 = G.radius;
    const A = kind === 'spring'
      ? new THREE.Vector3(side * R0 * 0.42 - gd.p[0], -R0 * G.heightScale * 0.72 - top, 0.05)
      : new THREE.Vector3(0, bellyY(gd.p[2] - 0.6) + 0.05 - top, -0.75);
    const leg = bar(kind === 'spring' ? 0.1 : 0.05, kind === 'spring' ? 0.032 : 0.04, M.strut, rootO);
    const hubX = kind === 'spring' ? -side * (w / 2 + 0.035) : 0;
    const B = new THREE.Vector3();
    anims.push((comp) => { B.set(hubX, -len + comp + (kind === 'tail' ? r * 1.25 : 0), 0); leg(A, B); });
    if (kind === 'spring') {
      // wheel spat
      const pant = new THREE.Mesh(new THREE.SphereGeometry(1, 20, 12), M.pant);
      pant.scale.set(w * 0.95, r * 1.02, r * 2.3); pant.position.set(0, r * 0.3, r * 0.22); pant.castShadow = true;
      piston.add(pant); pant.position.x -= sx;
    } else {
      // small fork over the tail wheel
      const fk = new THREE.Mesh(new THREE.BoxGeometry(w + 0.05, 0.03, r * 0.6), M.dark); fk.position.set(0, r * 1.25, 0.02); piston.add(fk);
      for (const sd of [-1, 1]) { const p = new THREE.Mesh(new THREE.BoxGeometry(0.02, r * 1.3, 0.04), M.dark); p.position.set(sd * (w / 2 + 0.02), r * 0.62, 0); piston.add(p); }
    }
  } else {
    // ---- oleo: painted outer cylinder fixed to the airframe, chrome piston sliding inside
    const yOB = -len + tr + yPB + 0.05; // outer-cylinder bottom (4-5 cm of chrome left at full stroke)
    if (yOB < -0.03) {
      cyl(ro, ro, 0.06, yOB, M.strut, rootO, sx, sz);
      cyl(ro * 1.16, ro * 1.16, yOB + 0.035, yOB, M.strut, rootO, sx, sz); // gland nut
    }
    const pLen = 0.06 + len - yPB;
    cyl(ri, ri, yPB, yPB + pLen, M.chrome, piston, 0, 0, 10);
    // fork / axle yoke
    if (kind === 'trail') {
      const yoke = new THREE.Mesh(new THREE.BoxGeometry(w + 0.12, ro * 0.9, ro * 1.6), M.strut); yoke.position.set(0, yPB, 0); yoke.castShadow = true; piston.add(yoke);
      for (const sd of [-1, 1]) {
        const a = new THREE.Vector3(sd * (w / 2 + 0.04), yPB, 0), b = new THREE.Vector3(-sx + sd * (w / 2 + 0.04), 0, -sz);
        bar(ro * 0.75, ro * 0.55, M.strut, piston)(a, b);
      }
    } else if (kind === 'crown') {
      const crown = new THREE.Mesh(new THREE.BoxGeometry(w + 0.1, ro, ro * 1.6), M.strut); crown.position.set(0, yPB, 0); piston.add(crown);
      for (const sd of [-1, 1]) { const p = new THREE.Mesh(new THREE.BoxGeometry(0.03, yPB, ro * 1.1), M.strut); p.position.set(sd * (w / 2 + 0.035), yPB / 2, 0); piston.add(p); }
      const pant = new THREE.Mesh(new THREE.SphereGeometry(1, 20, 12), M.pant);
      pant.scale.set(w * 0.95, r * 1.0, r * 2.15); pant.position.set(0, r * 0.32, r * 0.15); pant.castShadow = true; piston.add(pant);
    } else if (kind === 'twin') {
      const yk = new THREE.Mesh(new THREE.CylinderGeometry(ro * 1.05, ro * 1.05, ro * 2.2, 12), M.strut); yk.position.y = 0.0; piston.add(yk);
    } else {
      const yk = new THREE.Mesh(new THREE.BoxGeometry(ro * 2.1, ro * 1.6, ro * 2.0), M.strut); yk.position.y = 0; piston.add(yk);
    }
    // torque links (scissor) on the front of the strut, rotating with nose-wheel steering
    const links = new THREE.Group();
    links.position.set(sx, 0, sz);
    rootO.add(links);
    const zl = -ro * 1.35, lw = ro * 0.75;
    const upper = bar(lw, 0.025, M.strut, links), lower = bar(lw, 0.025, M.strut, links);
    const Dmax = tr + 0.02;
    const Lk = Dmax * 0.52 + 0.01;
    const U = new THREE.Vector3(0, yOB - 0.01, zl), L = new THREE.Vector3(), J = new THREE.Vector3();
    anims.push((comp) => {
      links.rotation.y = piston.rotation.y;
      L.set(0, -len + comp + yPB + 0.035, zl);
      const D = Math.max(U.y - L.y, Lk * 0.2);
      const e = Math.sqrt(Math.max(Lk * Lk - (D / 2) * (D / 2), 0));
      J.set(0, (U.y + L.y) / 2, zl - e);
      upper(U, J); lower(J, L);
    });
    // drag brace for main legs (in the fold plane)
    if (!nose && spec.retract) {
      const a = new THREE.Vector3(sx, yOB * 0.55, sz), b = new THREE.Vector3(sx * 0.3, 0.02, sz - len * 0.45);
      bar(ro * 0.7, ro * 0.7, M.strut, rootO, true)(a, b);
    }
    // taxi light on the nose leg
    if (nose && spec.retract && yOB < -0.1) {
      const lamp = new THREE.Mesh(new THREE.CylinderGeometry(ro * 0.9, ro * 1.1, ro * 0.8, 12), M.chrome);
      lamp.rotation.x = Math.PI / 2; lamp.position.set(sx, yOB * 0.45, sz - ro * 1.25); rootO.add(lamp);
    }
  }

  // ---- doors & bays (retractable gear; scanned airframes bring their own)
  if (spec.retract && !noBay) {
    if (nose) {
      const bw = (twin ? 2 * w + 2 * ro + 0.12 : w + 0.12) + 0.08;
      const bl = len + r + 0.15;
      const z0 = gd.p[2] - 0.12, zc = z0 + bl / 2;
      const by = bellyY(zc) - 0.004;
      const well = new THREE.Mesh(new THREE.PlaneGeometry(bw, bl), M.well);
      well.rotation.x = Math.PI / 2; well.position.set(gd.p[0], by - 0.002, zc);
      body.add(well);
      const doors: THREE.Object3D[] = [];
      for (const sd of [-1, 1]) {
        const hingeO = new THREE.Group(); hingeO.position.set(gd.p[0] + sd * bw / 2, by - 0.006, zc);
        const d = new THREE.Mesh(new THREE.BoxGeometry(bw / 2, 0.012, bl).translate(-sd * bw / 4, 0, 0), M.door);
        d.castShadow = true; hingeO.add(d); body.add(hingeO); doors.push(hingeO);
      }
      anims.push((_c, gf) => {
        const open = THREE.MathUtils.clamp(gf * 1.6, 0, 1);
        const vis = gf > 0.02;
        well.visible = vis;
        doors.forEach((h, i) => { h.visible = vis; h.rotation.z = (i === 0 ? -1 : 1) * open * (Math.PI / 2 - 0.12); });
      });
    } else {
      // leg-mounted main door on the outboard side, folds with the leg
      const dl = Math.max(len - r * 0.4, 0.3), dw = r * 1.7;
      const door = new THREE.Mesh(new THREE.BoxGeometry(0.014, dl, dw).translate(0, -dl / 2 + 0.04, 0), M.door);
      door.position.set(sx + side * (ro + 0.035), 0, sz);
      door.castShadow = true;
      rootO.add(door);
      // dark bay where the leg retracts
      const reach = len + r;
      const well = new THREE.Mesh(new THREE.PlaneGeometry(reach * 0.95, r * 2.3 + 0.1), M.well);
      well.rotation.x = Math.PI / 2;
      well.position.set(gd.p[0] - side * reach * 0.42, top - 0.012, gd.p[2]);
      body.add(well);
      anims.push((_c, gf) => { well.visible = gf > 0.02; });
    }
  }

  const foldAxis = nose ? new THREE.Vector3(1, 0, 0) : new THREE.Vector3(0, 0, -(side || 1));
  return {
    def: gd, root: rootO, piston, wheel, foldAxis, foldAngle: nose ? -Math.PI / 2 : Math.PI / 2,
    anim: (comp, gf) => { for (const a of anims) a(comp, gf); },
  };
}
