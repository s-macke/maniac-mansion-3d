import {expect,test} from '@playwright/test';
import * as THREE from 'three';
import {loadModel,modelFiles} from './shared-fixture';
import data from '../lib/house/generated.json' with {type:'json'};
import {createCrawls} from '../lib/house/crawls';
import {segmentProjection} from '../lib/house/geometry';
import {createLadders} from '../lib/house/ladders';
import {EYE_HEIGHT,RADIUS} from '../lib/house/navigation';
import {toLocal,toWorld} from '../lib/house/placement';
import {portalCoordinates} from '../lib/house/portals';
import {createHouseRuntime} from '../lib/house/runtime';
import {stairEdges} from '../lib/rooms/connected_hall';

type XY=[number,number];
const approaches:{room:string;via:XY[];inside:XY;clearance:number}[]=[
 {room:'pool',via:[[2,9.7],[19.27,9.7]],inside:[19.27,10.23],clearance:.35},
 {room:'kitchen',via:[[-4.9,2.9]],inside:[-4.9,5.129],clearance:.24},
 {room:'wire_attic',via:[[1.72,3]],inside:[1.72,4.075],clearance:.24},
 {room:'green_bedroom',via:[[3,2],[3,2.95]],inside:[3.56,2.95],clearance:.23},
 {room:'windowed_hall',via:[[0,4]],inside:[0,5.675],clearance:.24},
 {room:'windowed_hall',via:[[0,.65],[-4.7,.65]],inside:[-4.7,1.088],clearance:.24},
 {room:'windowed_hall',via:[[-2.8,2],[-2.8,4.63]],inside:[-3.438,4.638],clearance:.24},
 {room:'security_hall',via:[[0,.64],[5.25,.64]],inside:[5.25,1.12],clearance:.28},
 {room:'cellar',via:[[4.243,2.6]],inside:[4.243,5.044],clearance:.24},
 {room:'cellar',via:[[4.256,2.6]],inside:[4.256,5.044],clearance:.24},
 {room:'outer_lab',via:[[-2.8,2],[-2.8,4.58]],inside:[-2.176,4.58],clearance:.33},
 {room:'wire_attic',via:[[-2.6,2]],inside:[-2.626,4.026],clearance:.29},
 {room:'heart_bedroom',via:[[-2.34,2],[-2.34,1.176]],inside:[-2.876,1.176],clearance:.23},
 {room:'hall',via:[[0,.7],[2.624,.7]],inside:[2.624,4.326],clearance:.11},
 {room:'music_room',via:[],inside:[0,.44],clearance:.26},
 // The forward aisle between the stool and the rail must stay open.
 {room:'music_room',via:[[0,.75],[-3,.75]],inside:[-3,3.515],clearance:.26},
];
for(const x of [-6.7,-4.9,-3.1,3.1,4.9,6.7]){
 approaches.push({room:'front_exterior',via:[[0,-1.1],[x,-1.1]],inside:[x,-.43],clearance:.35});
}
for(const x of [-1.68,1.68]){
 approaches.push({room:'front_exterior',via:[[0,-6.5],[x,-6.5]],inside:[x,-4.75],clearance:.32});
}

for(const {room,via,inside,clearance} of approaches)test(`${room} stops short of the solid at ${inside.join(',')}`,()=>{
 const v=createHouseRuntime(room),placement=v.rooms.find(r=>r.id===room)!;
 let p=v.START;
 function move([x,y]:XY){
  const q=toWorld({x,y,height:0},placement);
  p=v.moveWalker(p,q.x-p.x,q.y-p.y);
  return Math.hypot(p.x-q.x,p.y-q.y);
 }
 for(const waypoint of via)expect(move(waypoint)).toBeLessThan(.02);
 const gap=move(inside);
 expect(gap).toBeGreaterThanOrEqual(clearance);
 expect(gap).toBeLessThan(.5);
 const solid=toWorld({x:inside[0],y:inside[1],height:0},placement);
 expect(v.navigation.canStand(solid,p.height)).toBe(false);
 expect(v.navigation.canStand(p,p.height)).toBe(true);
});

test('the leaf behind the den planter blocks the gap to the wall',()=>{
 const v=createHouseRuntime('typewriter_room'),den=v.rooms.find(r=>r.id==='typewriter_room')!;
 const leaf=toWorld({x:-3.588,y:4.613,height:0},den);
 expect(v.navigation.canStand(leaf,leaf.height)).toBe(false);
});

test('all lower ladders stop walking at the rungs and remain actionable from the front',()=>{
 for(const link of data.ladders){
  const end=link.lower,v=createHouseRuntime(end.room),actions=createLadders(v);
  const room=v.rooms.find(r=>r.id===end.room)!,yaw=end.yaw+room.yaw;
  const [x,y,height]=v.definitions[room.definition].geometry!.ladders![0].position;
  const ladder=toWorld({x,y,height},room);
  let p=toWorld(end.landing,room);
  const distance=()=>Math.hypot(p.x-ladder.x,p.y-ladder.y);
  const initial=distance();
  for(let i=0;i<300;i++){
   expect(actions.target(p,yaw)?.link.id,end.room).toBe(link.id);
   expect(actions.target(p,yaw+Math.PI),end.room).toBeNull();
   const next=v.moveWalker(p,-.005*Math.sin(yaw),.005*Math.cos(yaw));
   if(Math.hypot(next.x-p.x,next.y-p.y)<.001)break;
   p=next;
  }
  expect(distance()).toBeLessThan(initial-.1);
  expect(distance()).toBeGreaterThanOrEqual(RADIUS+.085-1e-6);
  expect(distance()).toBeLessThan(RADIUS+.091);
  expect(v.navigation.canStand(ladder,ladder.height)).toBe(false);
  expect(actions.begin(actions.target(p,yaw)!,p,yaw)).toBe(true);
 }
});

test('grand staircase keeps the walker inside both rails throughout the curve',()=>{
 const v=createHouseRuntime('hall'),s=data.definitions.connected_hall.geometry.stair;
 let p=v.moveWalker(v.START,-.55-v.START.x,1-v.START.y);
 for(let i=0;i<s.segments;i++){
  const t=i/s.segments,x=s.x+s.sweep*Math.sin(t*Math.PI*s.angle),y=s.y+t*s.length;
  p=v.moveWalker(p,x-p.x,y-p.y);
  expect(Math.hypot(p.x-x,p.y-y)).toBeLessThan(.01);
  for(const side of ['left','right'] as const){
   const a=stairEdges[i][side],b=stairEdges[i+1][side];
   const stop=v.moveWalker(p,(a.x+b.x)/2-p.x,(a.y+b.y)/2-p.y);
   expect(segmentProjection(stop,a,b).distance,`${side} rail ${i}`).toBeGreaterThanOrEqual(RADIUS+.045-1e-6);
  }
  if(i===10){
   const stop=v.moveWalker(p,1.52-p.x,3.78-p.y);
   expect(segmentProjection(stop,stairEdges[9].right,stairEdges[10].right).distance).toBeGreaterThanOrEqual(RADIUS+.045);
  }
 }
});

test('front step heights agree at exact edges after the outdoor room rotation',()=>{
 const v=createHouseRuntime('front_exterior'),g=data.definitions.front_exterior.geometry;
 const room=v.rooms.find(r=>r.id==='front_exterior')!;
 let p=v.START;
 for(let i=0;i<g.steps;i++){
  const y=g.stairFront+(g.porchFront-g.stairFront)*i/g.steps;
  const q=toWorld({x:0,y,height:g.ground*(1-(i+1)/g.steps)},room);
  p=v.moveWalker(p,q.x-p.x,q.y-p.y);
  expect(p.height).toBeCloseTo(q.height,6);
  expect(v.navigation.floorHeight(q,q.height)).toBeCloseTo(p.height,6);
 }
});

test('the ascending and descending stair routes keep their slope through the aperture',()=>{
 for(const from of ['windowed_hall','security_hall']){
  const v=createHouseRuntime(from);
  const edge=v.graph.outgoing(from).find(e=>e.to.room.id===(from==='windowed_hall'?'security_hall':'windowed_hall'))!;
  const {point,normal}=edge.from;
  let p={x:point.x-normal.x*.7,y:point.y-normal.y*.7,height:point.height};
  p.height=v.navigation.floorHeight(p,p.height);
  let largest=0,crossings=0;
  for(let i=0;i<140;i++){
   const n=crossings?edge.to.normal:normal,step=crossings?-.01:.01;
   const q=v.moveWalker(p,n.x*step,n.y*step);
   largest=Math.max(largest,Math.abs(q.height-p.height-q.heightDelta));
   if(q.crossed)crossings++;
   p=q;
  }
  expect(crossings).toBe(1);
  expect(largest).toBeCloseTo(.0048,5);
  const end=v.graph.portals.find(e=>e.key===edge.reverse)!;
  expect(portalCoordinates(p,end).along).toBeCloseTo(-.7,4);
 }
});

test('pool and garage change owner at the shared plane in both directions',()=>{
 for(const room of ['pool','garage']){
  const v=createHouseRuntime(room);
  const edge=v.graph.outgoing(v.activeSpace).find(e=>e.continuous&&e.from.room.id===room)!;
  const {normal:n,point}=edge.from;
  let p={x:point.x-n.x*.705,y:point.y-n.y*.705,height:point.height};
  for(let i=0;i<141;i++){
   const q=v.moveWalker(p,n.x*.01,n.y*.01);
   expect(Math.hypot(q.x-p.x,q.y-p.y)).toBeCloseTo(.01,5);
   const owner=portalCoordinates(q,edge).along>0?edge.to.room.id:room;
   expect(v.activeRoom).toBe(owner);
   expect(v.zoneAt(q)).toBe(owner==='pool'?'Pool deck':'Garage forecourt');
   expect(v.activeSpace).toBe('pool_garage');
   expect(q.crossed).toBe(false);
   p=q;
  }
 }
});

function loadRoom(asset:string){
 return loadModel(modelFiles().find(file=>file.url===asset)!.path);
}

test('walking limits follow the wall faces beside the living room and security doors',async()=>{
 for(const [id,x,y,dx,dy] of [
  ['living_room',-5.4,1,-1,0],['living_room',5.4,1,1,0],['security_hall',2,1,0,-1],
 ] as const){
  const v=createHouseRuntime(id),room=v.rooms.find(r=>r.id===id)!;
  const root=await loadRoom(data.definitions[id].asset);
  const ray=new THREE.Raycaster(new THREE.Vector3(x,EYE_HEIGHT,-y),new THREE.Vector3(dx,0,-dy),0,1);
  const [wall]=ray.intersectObject(root,true);
  expect(wall,id).toBeDefined();
  // Allow for the thin relief of the wallpaper on the corridor side.
  for(const delta of [-.02,.02]){
   const distance=wall.distance-RADIUS+delta;
   const p=toWorld({x:x+distance*dx,y:y+distance*dy,height:0},room);
   expect(v.navigation.canStand(p,p.height),id+' at '+p.x+','+p.y).toBe(delta<0);
  }
 }
});

test('hatch frames and shaft walls meet without overlapping at the corners',async()=>{
 type Hole={x0:number;x1:number;y0:number;y1:number;top?:number};
 let corners=0;
 for(const room of Object.values(data.definitions)){
  const g=room.geometry as {height?:number;floorHoles?:Hole[];ceilingHoles?:Hole[]};
  if(!g.floorHoles?.length&&!g.ceilingHoles?.length)continue;
  const root=await loadRoom(room.asset);
  for(const ceiling of [false,true]){
   for(const hole of (ceiling?g.ceilingHoles:g.floorHoles)??[]){
    // Sample just inside both rails, away from triangle diagonals.
    for(const x of [hole.x0+.02,hole.x1-.02])for(const y of [hole.y0+.01,hole.y1-.01]){
     const hits=(z:number,dy:number,near:number,far:number)=>{
      const ray=new THREE.Raycaster(new THREE.Vector3(x,z,-y),new THREE.Vector3(0,dy,0),near,far);
      return ray.intersectObject(root,true).length;
     };
     const label=room.id+' corner '+x+','+y;
     // View the ceiling frame from below and each floor rim from above.
     if(ceiling)expect(hits(g.height!-.025,1,.019,.021),label).toBe(1);
     else expect(hits(.07,-1,.014,.021),label).toBe(1);
     if(hole.top!==undefined)expect(hits(hole.top+.02,-1,.019,.021),label+' shaft').toBe(1);
     corners++;
    }
   }
  }
 }
 expect(corners).toBeGreaterThanOrEqual(44);
});

test('every connected opening clears its travel path in the exported room',async()=>{
 const v=createHouseRuntime();
 for(const room of v.rooms){
  const root=await loadRoom(v.definitions[room.definition].asset);
  for(const {from} of v.graph.portals){
   if(from.room.id!==room.id)continue;
   const port=from.port,[x,y,z]=port.position,[nx,ny,nz=0]=port.outward;
   const direction=new THREE.Vector3(nx,nz,-ny),width=port.width/2-RADIUS-.04;
   const levels=nz?[-.2,0,.2]:port.kind==='crawl'?[port.height!/2]:[.45,EYE_HEIGHT];
   for(const a of [-width,0,width])for(const h of levels){
    const point=nz?new THREE.Vector3(x+a,z,-y+h):new THREE.Vector3(x-ny*a,z+h,-y-nx*a);
    const ray=new THREE.Raycaster(point.addScaledVector(direction,-.2),direction,0,.4);
    expect(ray.intersectObject(root,true),room.id+' / '+port.id+' at '+[a,h]).toHaveLength(0);
   }
  }
 }
});

test('the exposed blanket end covers the white mattress without coincident faces',async()=>{
 const root=await loadRoom(data.definitions.green_bedroom.asset);
 for(const y of [2.65,2.95,3.15]){
  const ray=new THREE.Raycaster(new THREE.Vector3(.24,.62,-y),new THREE.Vector3(-1,0,0),0,1.2);
  const hits=ray.intersectObject(root,true);
  expect(hits[0].point.x).toBeCloseTo(-.772,4);
  expect(hits.find(hit=>hit.distance>hits[0].distance+.0001)!.distance-hits[0].distance).toBeCloseTo(.003,4);
 }
});

test('the landing portal extends to the modeled lintel on both sides',async()=>{
 const v=createHouseRuntime('hall'),edge=v.graph.outgoing('hall').find(e=>e.from.port.id==='landing_center')!;
 expect(edge.from.port.height).toBe(2.95);
 expect(edge.to.port.height).toBe(edge.from.port.height);
 const root=await loadRoom(data.definitions.connected_hall.asset);
 const [x,y,z]=edge.from.port.position;
 const ray=new THREE.Raycaster(new THREE.Vector3(x,z+edge.from.port.height!-.01,1-y),new THREE.Vector3(0,0,-1),0,1.3);
 expect(ray.intersectObject(root,true)).toHaveLength(0);
 ray.ray.origin.y+=.02;
 expect(ray.intersectObject(root,true).length).toBeGreaterThan(0);
});

test('the guided crawl clears the blue grating trim in both directions',async()=>{
 const v=createHouseRuntime('front_exterior'),crawls=createCrawls(v),link=v.house.crawls![0];
 const exterior=v.rooms.find(r=>r.id===link.a.room)!;
 const root=await loadRoom(data.definitions.front_exterior.asset);
 const door=v.doors.items.find(d=>d.def.port===link.a.port)!;
 const edgeX=door.port.position[0]-door.port.width/2-.02;
 door.amount=door.target=1;
 for(const end of [link.a,link.b]){
  const placement=v.rooms.find(r=>r.id===end.room)!,p=toWorld(end.landing,placement);
  const edge=v.graph.outgoing(v.activeSpace).find(e=>e.from.port.id===end.port)!;
  const yaw=-Math.atan2(edge.from.point.x-p.x,edge.from.point.y-p.y);
  expect(crawls.begin(crawls.target(p,yaw)!,p,yaw)).toBe(true);
  let samples=0;
  while(crawls.active){
   const step=crawls.step(.005)!;
   if(v.activeRoom!==exterior.id)continue;
   const q=toLocal(step.walker,exterior);
   if(Math.abs(q.x-edgeX)>.007)continue;
   const ray=new THREE.Raycaster(new THREE.Vector3(q.x,q.height+step.eyeHeight,-q.y),new THREE.Vector3(0,0,-1),0,.2);
   const hit=ray.intersectObject(root,true)[0];
   expect(hit.distance).toBeGreaterThan(.05);
   samples++;
  }
  expect(samples).toBeGreaterThan(1);
 }
});
