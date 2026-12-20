import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';

/** Render state that decides whether two materials draw identically (so their meshes can share one draw call). */
function signature(m: THREE.Material): string {
  const a = m as THREE.MeshStandardMaterial & { map?: THREE.Texture | null };
  const col = (c?: THREE.Color) => (c ? c.getHexString() : '-');
  return [
    m.type, col(a.color), col(a.emissive), a.roughness, a.metalness, a.envMapIntensity, a.map?.uuid ?? '-', a.normalMap?.uuid ?? '-',
    m.transparent, m.opacity, m.side, m.depthWrite, m.depthTest, m.polygonOffset, m.polygonOffsetFactor, m.polygonOffsetUnits,
    m.vertexColors, (a as { flatShading?: boolean }).flatShading, m.blending, (m as { toneMapped?: boolean }).toneMapped, m.colorWrite,
  ].join('|');
}

/**
 * Merge static meshes under `root` that render identically into one mesh per material, in root-local space.
 * Skips anything `keep` returns true for (and its subtree), instanced meshes, multi-material meshes and mirrored
 * transforms. Cuts draw calls for scenes built from many small parts (airport buildings, markings, props).
 */
export function mergeStatic(root: THREE.Object3D, keep: (o: THREE.Object3D) => boolean = () => false): { before: number; after: number } {
  root.updateMatrixWorld(true);
  const inv = new THREE.Matrix4().copy(root.matrixWorld).invert();
  const skip = new Set<THREE.Object3D>();
  root.traverse((o) => { if (o !== root && keep(o)) o.traverse((c) => skip.add(c)); });
  const bins = new Map<string, { mat: THREE.Material; items: THREE.Mesh[] }>();
  let before = 0;
  root.traverse((o) => {
    const m = o as THREE.Mesh;
    if (!m.isMesh) return;
    before++;
    if (skip.has(m) || (m as THREE.InstancedMesh).isInstancedMesh || Array.isArray(m.material) || m.children.length) return;
    let vis = true;
    for (let p: THREE.Object3D | null = m; p && p !== root; p = p.parent) if (!p.visible) vis = false;
    const g = m.geometry;
    if (!vis || !g.attributes.position || !g.attributes.normal || Object.keys(g.morphAttributes).length || m.matrixWorld.determinant() <= 0) return;
    const mat = m.material as THREE.Material;
    // bin per ~15 km cell as well, so separate airfields still frustum-cull independently
    const cell = Math.floor(m.matrixWorld.elements[12] / 15000) + ',' + Math.floor(m.matrixWorld.elements[14] / 15000);
    const key = signature(mat) + '|' + (m.castShadow ? 1 : 0) + (m.receiveShadow ? 1 : 0) + '|' + m.renderOrder + '|' + cell;
    let b = bins.get(key);
    if (!b) bins.set(key, (b = { mat, items: [] }));
    b.items.push(m);
  });
  let removed = 0, added = 0;
  const rel = new THREE.Matrix4();
  for (const { mat, items } of bins.values()) {
    if (items.length < 2) continue;
    const needUv = !!(mat as THREE.MeshStandardMaterial).map || !!(mat as THREE.MeshStandardMaterial).normalMap;
    const allUv = items.every((m) => m.geometry.attributes.uv);
    const allCol = mat.vertexColors && items.every((m) => m.geometry.attributes.color);
    if (needUv && !allUv) continue;
    if (mat.vertexColors && !allCol) continue;
    const geos: THREE.BufferGeometry[] = [];
    for (const m of items) {
      let g = m.geometry.index ? m.geometry.toNonIndexed() : m.geometry.clone();
      const keepAttr = new Set(['position', 'normal', ...(allUv ? ['uv'] : []), ...(allCol ? ['color'] : [])]);
      for (const k of Object.keys(g.attributes)) if (!keepAttr.has(k)) g.deleteAttribute(k);
      g.clearGroups();
      rel.multiplyMatrices(inv, m.matrixWorld);
      g = g.applyMatrix4(rel);
      geos.push(g);
    }
    const merged = mergeGeometries(geos, false);
    geos.forEach((g) => g.dispose());
    if (!merged) continue;
    const mesh = new THREE.Mesh(merged, mat);
    mesh.castShadow = items[0].castShadow;
    mesh.receiveShadow = items[0].receiveShadow;
    mesh.renderOrder = items[0].renderOrder;
    mesh.name = 'merged';
    for (const m of items) { m.parent?.remove(m); removed++; }
    root.add(mesh);
    added++;
  }
  return { before, after: before - removed + added };
}
