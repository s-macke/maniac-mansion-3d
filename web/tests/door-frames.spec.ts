import {test,expect} from '@playwright/test';
import * as THREE from 'three';
import {createHouseRuntime} from '../lib/house/runtime';
import {instantiateSharedAssets} from '../lib/house/shared-assets';
import {leafAngle} from '../lib/house/doors';
import {EYE_HEIGHT} from '../lib/house/navigation';
import {mapThrough} from '../lib/house/portals';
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

test('every full-height doorway allows centered and off-center walks in both directions',()=>{
 const v=createHouseRuntime();
 for(const edge of v.graph.portals){
  const door=v.portalDoor(edge);
  if(!door||edge.from.port.kind==='crawl')continue;
  const {room,point,normal}=edge.from;
  door.amount=door.target=1;
  // An offset hinge can leave the center clear while the open leaf or knob
  // blocks a walker just 5 cm to one side in the narrower hall openings.
  for(const offset of [-.05,0,.05]){
   v.activate(room.id);
   const label=door.key+' from '+room.id+' at '+offset;
   const x=point.x-offset*normal.y,y=point.y+offset*normal.x;
   const start={x:x-.52*normal.x,y:y-.52*normal.y,height:point.height};
   expect(v.navigation.canStand(start,start.height),label).toBe(true);
   const end=v.moveWalker(start,normal.x*1.04,normal.y*1.04);
   const target=mapThrough({x:x+.52*normal.x,y:y+.52*normal.y,height:point.height},edge);
   expect(v.activeRoom,label).toBe(edge.to.room.id);
   expect(Math.hypot(end.x-target.x,end.y-target.y),label).toBeLessThan(.001);
  }
  door.amount=door.target=0;
 }
});

test('open doors have shallow, matching jambs and heads on both sides of the threshold',async()=>{
 const v=createHouseRuntime(),kit=await loadDoorKit(),files=modelFiles();
 const rooms=new Map<string,THREE.Group>();
 let checked=0;
 for(const edge of v.graph.portals){
  const door=v.portalDoor(edge);
  if(!door||door.room.id!==edge.from.room.id||edge.from.port.kind==='crawl')continue;
  const colors:number[][]=[];
  const sizes:number[][]=[];
  let passageDepth=0;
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
   const inward=new THREE.Vector3(-nx,0,ny);
   const eye=new THREE.Vector3(x,z+EYE_HEIGHT,-y);
   const label=room.id+' / '+port.id;
   const probe=(depth:number,direction:THREE.Vector3,offset=0)=>{
    const start=eye.clone().addScaledVector(inward,depth).addScaledVector(right,offset*port.width);
    const [hit]=new THREE.Raycaster(start,direction).intersectObject(root,true);
    expect(hit,label+' at '+depth).toBeDefined();
    const expected=direction.y?port.height!-EYE_HEIGHT:port.width/2;
    expect(Math.abs(hit.distance-expected),label).toBeLessThan(.05);
    const color=(hit.object as THREE.Mesh).geometry.attributes.color;
    return {color:new THREE.Color().fromBufferAttribute(color,hit.face!.a).getHex(),distance:hit.distance};
   };
   const left=right.clone().negate();
   const section=(depth:number)=>{
    const a=probe(depth,left),b=probe(depth,right),head=probe(depth,up);
    expect(a.color,label).toBe(b.color);
    colors.push([a.color,head.color]);
    return [a.distance,b.distance,head.distance];
   };
   const join=.015;
   const size=section(join);
   sizes.push(size);
   for(const offset of [-.35,-.18,.18,.35]){
    const sample=probe(join,up,offset);
    expect(sample.color,label).toBe(colors[0][1]);
    expect(sample.distance,label).toBeCloseTo(size[2],4);
   }
   // Follow the lining from the join into the room, 1 mm inside its edge.
   // This stops at its cap even with a raised ornament in front of it.
   const faceDepth=(direction:THREE.Vector3,distance:number)=>{
    const start=eye.clone().addScaledVector(direction,distance+.001);
    const hit=new THREE.Raycaster(start,inward,join,1).intersectObject(root,true)
     .find(h=>!h.object.userData.sharedDoorResource);
    expect(hit,label+' lining face').toBeDefined();
    return hit!.distance;
   };
   const end=faceDepth(up,size[2]);
   expect(faceDepth(left,size[0]),label).toBeCloseTo(end,4);
   expect(faceDepth(right,size[1]),label).toBeCloseTo(end,4);
   passageDepth+=end;
   section(end/2);
   section(end-.003);
  }
  // Two 18 cm wall sections plus up to 3 cm of casing and a 2 mm cap
  // per face. The exterior facade is 4 cm thicker than an interior wall.
  expect(passageDepth,door.key).toBeLessThanOrEqual(door.def.id==='front_doors' ? .47 : .43);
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
