import { expect, test } from '@playwright/test';
import * as THREE from 'three';
import { bakedColor, loadModel, modelFiles } from './shared-fixture';

async function light(room: string) {
  const root = await loadModel(
    modelFiles().find((file) => file.room === room)!.path,
  );
  return (x: number, y: number, z: number, direction: THREE.Vector3) =>
    bakedColor(root, x, y, z, direction).convertLinearToSRGB();
}

const right = new THREE.Vector3(1, 0, 0);
const left = new THREE.Vector3(-1, 0, 0);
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

test('siding stays evenly lit above the pantry while the canopy casts a shadow', async () => {
  const wall = await light('pool');
  const red = (z: number) => wall(0.035, 3.45, z, left).r;
  // Halfway between each pair of horizontal joints above the canopy.
  const gaps = Array.from({ length: 11 }, (_, i) => red(4.44 + i * 0.24));
  expect(Math.max(...gaps) - Math.min(...gaps)).toBeLessThan(0.04);
  expect(Math.min(...gaps) - red(3)).toBeGreaterThan(0.15);
});

test('flat wallpaper patterns cast no dark patches between repeats', async () => {
  const front = new THREE.Vector3(0, 0, 1);
  // Sample two rows of gaps between the cyan crosses, squares and stripes.
  for (const [room, x, pitch, count, y, direction] of [
    ['windowed_hall', -4.35 + 0.225 / 2, 0.225, 3, 5.86, rear],
    ['security_hall', -6.42 + 22 * 0.091, 0.091, 7, 0.25, front],
    ['tentacle_room', -0.031, 0.09, 11, 0.25, front],
  ] as const) {
    const wall = await light(room);
    const gaps = [2, 2.4].flatMap((z) =>
      Array.from({ length: count }, (_, i) => wall(x + i * pitch, y, z, direction).b),
    );
    expect(Math.max(...gaps) - Math.min(...gaps), room).toBeLessThan(0.05);
  }
});

test('the examination sheet and attic boards catch light on their exposed sides', async () => {
  const sheet = await light('medical_room');
  expect(sheet(1, 2.88, 0.75, left).r).toBeGreaterThan(0.78);

  const boards = await light('wire_attic');
  for (const z of [1.43, 1.71, 2.03, 2.29, 2.55]) {
    expect(boards(2.2, 3.9, z, rear).g).toBeGreaterThan(0.62);
  }
  // The upper board darkens just where the next plank crosses it.
  const exposed = boards(2.35, 3.9, 2.84, rear).g;
  expect(exposed).toBeGreaterThan(0.62);
  expect(exposed - boards(2, 3.9, 2.756, rear).g).toBeGreaterThan(0.04);
});

test('light reaches the center of the cellar treads between dark edges', async () => {
  const stairs = await light('cellar');
  for (const step of [2, 6, 9]) {
    const y = 1.1 + (step - 1) * 0.205;
    const z = step * 0.168 + 0.02;
    const brightness = (offset: number) => stairs(6.7, y + offset, z, down).r;
    expect(brightness(0.1025) - Math.max(brightness(0.05), brightness(0.19))).toBeGreaterThan(0.03);
  }
});
