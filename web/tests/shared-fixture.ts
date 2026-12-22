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
export async function loadDoorKit(){
 return loadModel('../generated/models/doors/standard_doors_v1_compact.glb');
}
export async function addDoorKit(root:THREE.Object3D,definition:RoomDefinition){
 if(definition.sharedAssetLibrary)instantiateSharedAssets(root,definition,await loadDoorKit());
}
