import {readFile} from 'node:fs/promises';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import * as THREE from 'three';
import {instantiateSharedAssets} from '../lib/house/shared-assets';
import type {RoomDefinition} from '../lib/house/types';
import catalog from '../lib/house/generated.json' with {type:'json'};

export function modelFiles(){
 const models=new Map<string,string>();
 for(const def of Object.values<RoomDefinition>(catalog.definitions)){
  models.set(def.asset,'rooms');
  if(def.sharedAssetLibrary)models.set(def.sharedAssetLibrary,'doors');
  for(const [kit,path] of Object.entries(def.sharedAssetLibraries??{}))models.set(path,kit);
 }
 return Array.from(models,([url,folder])=>{
  const [, ,room,name]=url.split('/');
  const file=name.replace(/\.glb$/,'_compact.glb');
  return {url,room,path:'../generated/models/'+folder+'/'+file};
 });
}

export async function loadModel(path:string){
 const bytes=await readFile(path);
 const gltf=await new GLTFLoader().parseAsync(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength) as ArrayBuffer,'');
 gltf.scene.updateMatrixWorld(true);
 return gltf.scene;
}

// The position uses room-local Blender coordinates and the direction uses Three.js axes.
export function bakedColor(root: THREE.Object3D, x: number, y: number, z: number,
                           direction: THREE.Vector3, far = 0.25) {
 const ray = new THREE.Raycaster(new THREE.Vector3(x, z, -y), direction, 0, far);
 const hit = ray.intersectObject(root, true)[0];
 if (!(hit?.object instanceof THREE.Mesh) || !hit.face || !hit.barycoord)
  throw new Error(`Missing baked surface at ${x}, ${y}, ${z}`);
 const { a, b, c } = hit.face;
 const rgb = THREE.Triangle.getInterpolatedAttribute(
  hit.object.geometry.attributes.color, a, b, c, hit.barycoord, new THREE.Vector3(),
 );
 return new THREE.Color(rgb.x, rgb.y, rgb.z);
}

// Equal-area samples give the same weight to smooth and detailed patches.
export function meanSurfaceRed(root: THREE.Object3D, x: number, y: number, z: number, spacing: number) {
 const down = new THREE.Vector3(0, -1, 0);
 let sum = 0;
 for (let i = -2; i <= 2; i++) {
  for (let j = -2; j <= 2; j++) {
   sum += bakedColor(root, x + i * spacing, y + j * spacing, z + .005, down, .01).r;
  }
 }
 return sum / 25;
}

export async function loadDoorKit(){
 return loadModel('../generated/models/doors/standard_doors_v1_compact.glb');
}
export async function addDoorKit(root:THREE.Object3D,definition:RoomDefinition){
 if(definition.sharedAssetLibrary)instantiateSharedAssets(root,definition,await loadDoorKit());
}
