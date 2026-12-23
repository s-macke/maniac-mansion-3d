import {test,expect} from '@playwright/test';
import * as THREE from 'three';
import {createHouseRuntime} from '../lib/house/runtime';
import {instantiateSharedAssets} from '../lib/house/shared-assets';
import {leafAngle} from '../lib/house/doors';
import {loadDoorKit,loadModel,modelFiles} from './shared-fixture';

test('the rear hall doors swing clear of a walker 1.9 m from the threshold',()=>{
 const v=createHouseRuntime('hall');
 for(const key of ['rear_left','rear_right']){
  const edge=v.graph.outgoing('hall').find(e=>e.from.port.id===key)!;
  const {point,normal}=edge.from,door=v.portalDoor(edge)!;
  const walker={x:point.x-1.9*normal.x,y:point.y-1.9*normal.y,height:point.height};
  expect(v.navigation.canStand(walker,walker.height),key).toBe(true);
  for(const amount of [1,0]){
   v.doors.toggle(door.key);
   v.doors.update(1,walker);
   expect(door.blocked,key).toBe(false);
   expect(door.amount,key).toBe(amount);
  }
 }
});

test('the open centerline is walkable through every full-height doorway in both directions',()=>{
 const v=createHouseRuntime();
 for(const edge of v.graph.portals){
  const door=v.portalDoor(edge);
  if(!door||edge.from.port.kind==='crawl')continue;
  const {room,point,normal}=edge.from;
  v.activate(room.id);
  door.amount=door.target=1;
  const start={x:point.x-.52*normal.x,y:point.y-.52*normal.y,height:point.height};
  expect(v.navigation.canStand(start,start.height),door.key+' from '+room.id).toBe(true);
  v.moveWalker(start,normal.x*1.04,normal.y*1.04);
  expect(v.activeRoom,door.key+' from '+room.id).toBe(edge.to.room.id);
  door.amount=door.target=0;
 }
});

test('open doors have matching jambs and heads on both sides of the threshold',async()=>{
 const v=createHouseRuntime(),kit=await loadDoorKit(),files=modelFiles();
 const rooms=new Map<string,THREE.Group>();
 let checked=0;
 for(const edge of v.graph.portals){
  const door=v.portalDoor(edge);
  if(!door||door.room.id!==edge.from.room.id||edge.from.port.kind==='crawl')continue;
  const colors:number[][]=[];
  const sizes:number[][]=[];
  for(const {room,port} of [edge.from,edge.to]){
   const def=v.definitions[room.definition];
   let root=rooms.get(room.id);
   if(!root){
    root=await loadModel(files.find(f=>f.url===def.asset)!.path);
    instantiateSharedAssets(root,def,kit);
    root.updateMatrixWorld(true);
    rooms.set(room.id,root);
   }
   const [x,y,z]=port.position,[nx,ny]=port.outward;
   const right=new THREE.Vector3(ny,0,nx),up=new THREE.Vector3(0,1,0);
   const depths=room.id==='pool'?[.015,.09]:[.015,.14];
   if(door.def.id==='front_doors')depths.push(.23,.32,.37);
   for(const depth of depths){
    const origin=new THREE.Vector3(x-depth*nx,z+1.62,-y+depth*ny);
    const label=room.id+' / '+port.id+' at '+depth;
    const probe=(direction:THREE.Vector3,offset=0)=>{
     const start=origin.clone().addScaledVector(right,offset*port.width);
     const [hit]=new THREE.Raycaster(start,direction).intersectObject(root,true);
     expect(hit,label).toBeDefined();
     const expected=direction.y?port.height!-1.62:port.width/2;
     expect(Math.abs(hit.distance-expected),label).toBeLessThan(.05);
     const color=(hit.object as THREE.Mesh).geometry.attributes.color;
     return {color:new THREE.Color().fromBufferAttribute(color,hit.face!.a).getHex(),distance:hit.distance};
    };
    const left=probe(right.clone().negate()),rightSide=probe(right),head=probe(up);
    expect(left.color,label).toBe(rightSide.color);
    colors.push([left.color,head.color]);
    // The security frame is wider beyond its short return. Compare the
    // finished opening at the join and check for wallpaper between stripes.
    if(depth===depths[0]){
     sizes.push([left.distance,rightSide.distance,head.distance]);
     for(const offset of [-.35,-.18,.18,.35]){
      const sample=probe(up,offset);
      expect(sample.color,label).toBe(head.color);
      expect(sample.distance,label).toBeCloseTo(head.distance,4);
     }
    }
   }
  }
  for(const sample of colors)expect(sample,door.key).toEqual(colors[0]);
  sizes[0].forEach((distance,i)=>expect(distance,door.key).toBeCloseTo(sizes[1][i],4));
  checked++;
 }
 expect(checked).toBe(26);
});

test('paired leaves meet when closed and clear the centerline as they swing',async()=>{
 const v=createHouseRuntime(),kit=await loadDoorKit();
 const pairs=v.doors.items.filter(d=>d.def.leaves.length===2);
 expect(pairs).toHaveLength(2);
 for(const door of pairs){
  const root=new THREE.Group(),half=door.port.width/2;
  instantiateSharedAssets(root,v.definitions[door.room.definition],kit);
  for(const [index,leaf] of door.def.leaves.entries()){
   const pivot=root.getObjectByName(leaf.node)!;
   pivot.rotation.y=leafAngle(leaf,0);
   pivot.updateMatrixWorld(true);
   const mesh=pivot.children[0] as THREE.Mesh,vertices=mesh.geometry.attributes.position;
   const other=root.getObjectByName(door.def.leaves[1-index].node)!;
   const inward=other.position.clone().sub(pivot.position).normalize();
   let reach=0,radius=0;
   for(let i=0;i<vertices.count;i++){
    const p=new THREE.Vector3().fromBufferAttribute(vertices,i).applyMatrix4(mesh.matrixWorld).sub(pivot.position);
    reach=Math.max(reach,p.dot(inward));
    radius=Math.max(radius,Math.hypot(p.x,p.z));
   }
   expect(reach,door.key).toBeCloseTo(half,5);
   expect(radius,door.key).toBeLessThanOrEqual(half+.00001);
  }
 }
});
