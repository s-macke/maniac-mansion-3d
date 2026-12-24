import {test,expect} from '@playwright/test';
import {readFile} from 'node:fs/promises';
import * as THREE from 'three';
import {meanSurfaceRed} from './shared-fixture';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';

test('medical desk lamp is baked locally with valid colors and no runtime lights',async()=>{
 const bytes=await readFile('../generated/models/rooms/medical_room_v1_compact.glb');
 const gltf=await new GLTFLoader().parseAsync(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength) as ArrayBuffer,'');
 expect(gltf.parser.json.extensionsUsed??[]).not.toContain('KHR_lights_punctual');
 let min=Infinity,max=-Infinity,finite=true;
 gltf.scene.updateMatrixWorld(true);
 gltf.scene.traverse(o=>{
  if(!(o instanceof THREE.Mesh))return;
  const positions=o.geometry.attributes.position,colors=o.geometry.attributes.color;
  expect(colors).toBeTruthy();
  for(let i=0;i<positions.count;i++){
   for(const value of [colors.getX(i),colors.getY(i),colors.getZ(i)]){
    finite&&=Number.isFinite(value);min=Math.min(min,value);max=Math.max(max,value);
   }
  }
 });
 expect(finite).toBe(true);expect(min).toBeGreaterThanOrEqual(0);expect(max).toBeLessThanOrEqual(1);
 // Sample the desktop just below the lamp base and again at the far end.
 const near=meanSurfaceRed(gltf.scene,-3.75,4.72,1.015,.15);
 const far=meanSurfaceRed(gltf.scene,-2.15,4.72,1.015,.15);
 expect(near).toBeGreaterThan(far*1.05);
});
