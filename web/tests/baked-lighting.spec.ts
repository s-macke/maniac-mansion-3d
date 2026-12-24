import { expect, test } from '@playwright/test';
import * as THREE from 'three';
import { loadModel, modelFiles } from './shared-fixture';

// Probe the actual interpolated GLB colors in room-local Blender coordinates.
async function light(room: string) {
  const root = await loadModel(
    modelFiles().find((file) => file.room === room)!.path,
  );
  return (x: number, y: number, z: number, direction: THREE.Vector3) => {
    const ray = new THREE.Raycaster(
      new THREE.Vector3(x, z, -y),
      direction,
      0,
      0.25,
    );
    const hit = ray.intersectObject(root, true)[0];
    if (!(hit?.object instanceof THREE.Mesh) || !hit.face || !hit.barycoord)
      throw new Error(`Missing surface in ${room} at ${x}, ${y}, ${z}`);
    const { a, b, c } = hit.face;
    const rgb = THREE.Triangle.getInterpolatedAttribute(
      hit.object.geometry.attributes.color,
      a,
      b,
      c,
      hit.barycoord,
      new THREE.Vector3(),
    );
    return new THREE.Color(rgb.x, rgb.y, rgb.z).convertLinearToSRGB();
  };
}

const right = new THREE.Vector3(1, 0, 0);
const rear = new THREE.Vector3(0, 0, -1);
const down = new THREE.Vector3(0, -1, 0);

test('baked light follows the upholstery, platters, metal panel and roof overhang', async () => {
  const sofa = await light('living_room');
  expect(sofa(0, 4.55, 1.2, rear).r).toBeGreaterThan(0.85);
  // Start just above the cloth, below the serving platter.
  const cloth = await light('dining_room');
  expect(
    cloth(3.3, 2.8, 1.037, down).g - cloth(-2.2, 2.8, 1.037, down).g,
  ).toBeGreaterThan(0.12);
  const panel = await light('dungeon');
  expect(panel(6.11, 4, 2, right).b).toBeGreaterThan(0.9);
  const gable = await light('garage');
  expect(
    gable(3.9, 4, 3.5, right).r - gable(3.9, 5, 4.27, right).r,
  ).toBeGreaterThan(0.08);
});

test('wallpaper gaps have smooth lighting and painted attic boards retain their detail', async () => {
  const front = new THREE.Vector3(0, 0, 1);
  for (const [room, start, pitch] of [
    ['connected_hall', 2.2, 0.12],
    ['living_room', -1, 0.155],
  ] as const) {
    const wall = await light(room);
    const gaps = Array.from({ length: 7 }, (_, i) => {
      const color = wall(start + i * pitch, 0.1, 2, front);
      return Math.max(color.r, color.g);
    });
    expect(Math.max(...gaps) - Math.min(...gaps), room).toBeLessThan(0.05);
  }
  const wood = await light('safe_attic');
  expect(
    wood(-0.09, 4.1, 1.55, rear).r - wood(-3.61, 4.1, 1.55, rear).r,
  ).toBeGreaterThan(0.06);
  const stain = wood(3.43, 4.1, 1.55, rear);
  expect(stain.g - stain.r).toBeGreaterThan(0.4);
});
