import {test,expect} from '@playwright/test';
import {createHouseRuntime} from '../lib/house/runtime';
import {toWorld} from '../lib/house/placement';

test('furniture blocks walking while each furnished room retains a continuous circulation route',()=>{
 const cases=[
  {id:'cellar',blocked:[[2.55,4.9],[-5.65,5.6]],route:[[0,2],[-6.4,2.6],[4.8,2.6],[4.8,.7],[6.7,.7]]},
  {id:'under_house',blocked:[[1.2,2.73]],route:[[0,2],[-10.8,1.75],[10.7,1.75],[0,2]]},
  {id:'dungeon',blocked:[[-2.7,3.83]],route:[[0,2],[3.9,2.7],[-3.9,2.7],[-3.9,4.25],[-3.9,2.7],[0,2.7]]},
  {id:'outer_lab',blocked:[[0,4.14],[3.3,4.4]],route:[[0,2],[4.6,2.6],[-4.6,2.6],[0,2.6]]},
  {id:'main_lab',blocked:[[-5.83,4.59],[-2.16,4.09],[1.8,4.09],[5.85,4.59]],route:[[0,2],[6.4,2.6],[-6.4,2.6],[0,2.6]]},
  {id:'meteor_chamber',blocked:[[-2.55,4.36],[.3,4.43],[3.47,4.38]],route:[[0,2],[-3.6,2.6],[4.9,2.6],[4.9,2.7],[4.9,2.6],[0,2]]},
  {id:'safe_attic',blocked:[[3.72,1.15]],route:[[0,1.3],[1.9,1.3],[2,3.2],[1.6,3.2],[1.6,1.3],[-2.5,1.3],[-2.5,3.6]]},
  {id:'tentacle_room',blocked:[[-1.9,3.91],[2.95,3.91],[0.46,3.25]],route:[[0,1.3],[-2,1.3],[-2,3.2],[-2,1.3],[2.9,1.3],[2.9,2.9]]},
  {id:'wire_attic',blocked:[[0,1.7]],route:[[0,3],[-3.2,3],[-3.2,.5],[3.2,.5],[3.2,3.6],[0,3.6],[0,3]]},
  {id:'observatory',blocked:[[1.55,6.14],[-3.1,5.62]],route:[[0,2.1],[-2.5,2.6],[-1.4,2.6],[-1.4,5.1],[-.5,6.6],[-.5,4.3],[2.6,4.3],[2.6,3]]},
  {id:'upper_corridor',blocked:[[-3.6,1.1],[0,1.1],[3.6,1.1]],route:[[0,2],[-7.5,2.4],[7.5,2.4],[5.4,2.4],[5.4,4],[-5.4,4],[-5.4,2.4]]},
  {id:'radio_bedroom',blocked:[[-1.15,3.3],[1.95,3.63]],route:[[0,1.4],[3.4,2.0],[0,1.4],[-3.25,1.4],[-3.25,3.65]]},
  {id:'heart_bedroom',blocked:[[-2.15,3.58],[1.15,3.22],[-3.45,1.18],[-3.4,1.97],[3.98,1.39]],route:[[0,1.4],[-3.4,2.2],[0,1.4],[0,2.1],[3.25,2.1],[3.25,3.65]]},
  {id:'green_bedroom',blocked:[[-2.1,3.18],[0.15,3.76],[1.08,1]],route:[[0,2],[1.5,2],[1.5,3.75],[1.5,2],[-2.8,1.7]]},
  {id:'mummy_room',blocked:[[-3.73,4.32],[-1.94,4.13],[.03,4.14]],route:[[0,2],[-4.1,2.6],[4.1,2.6],[0,2]]},
  {id:'mummy_bathroom',blocked:[[-2.13,3.78],[-2.78,2.22],[1.59,3.39]],route:[[0,1.4],[-0.7,2.7],[-0.7,3.7],[-0.7,2.7],[0,1.4],[2.6,1.7]]},
  {id:'typewriter_room',blocked:[[-1.8,4.39],[.56,4.14],[-3.59,4.05],[2.22,4.54]],route:[[0,2],[-3.6,2.6],[3.4,2.6],[3.1,3.55],[3.1,4.07]]},
  {id:'windowed_hall',blocked:[[.85,3.05],[-4.04,4.63],[4.38,4.75]],route:[[0,2],[0,4.1],[-2.7,4.1],[-2.7,5],[-2.7,2],[0,.65],[-5.45,.65]]},
  {id:'photo_room',blocked:[[-1.88,3.5],[1.42,3.87]],route:[[0,1.4],[2.9,2.0],[2.9,2.6],[0,2.4],[-3.1,2.2],[0,1.4]]},
  {id:'plant_room',blocked:[[0,3.6],[1.96,4.47],[-2.05,2.7]],route:[[0,2.5],[1.8,2.2],[1.8,1],[-2.4,1],[-2.5,1.6]]},
  {id:'music_room',blocked:[[-1.3,2.7],[-1.2,1.3],[0,.55],[1.3,3.12],[2.99,3.12],[2.65,.64]],route:[[-3.2,2.7],[-3.2,.775],[0,.775],[0,1.4],[2.3,1.4]]},
  {id:'medical_room',blocked:[[0,2.89],[-2.9,4.8],[4.15,3.95]],route:[[0,1.45],[3.3,1.45],[3.3,3.6],[-3.8,3.6],[-3.8,1.4],[0,1.45]]},
  {id:'arcade',blocked:[[0,4.8],[-4.15,2.27]],route:[[0,2.5],[4.6,2.5],[4.6,3.65],[-4.6,3.65],[-3,3.65],[-3,1.3],[0,1.3]]},
  {id:'security_hall',blocked:[[-5.45,3.78]],route:[[0,2.5],[-3,2.5],[-3,4.5],[-3,2.5],[3.2,2.5],[3.2,4.5],[3.2,2.5],[0,2.5]]},
  {id:'garage',blocked:[[8.45,4.6],[7.9,7]],route:[[2,4],[4.8,4],[4.8,2.2],[12,2.2],[12,2.9],[12,2.2],[4.8,2.2],[4.8,4],[2,4]]},
  {id:'pantry',blocked:[[1.4,4.9]],route:[[-1.6,2.9],[1.4,2.9],[1.4,4.1],[-.8,4.1],[-.8,3],[-1.6,2.9]]},
  {id:'library',blocked:[[0,3.3],[4.85,2.1],[0,4.9]],route:[[-4.5,2.8],[-3,1],[2.5,1],[2.5,3.5],[2.5,1],[-3,1],[-4.5,2.8]]},
  {id:'kitchen',blocked:[[-1.8,4.6],[4.48,4.7]],route:[[-5,2.9],[5,2.9],[5,1],[-5,1],[-5,2.9]]},
  {id:'dining_room',blocked:[[0,2.8],[-7.65,2.8],[7.65,2.8]],route:[[-8.7,2.9],[-8.7,1],[8.7,1],[8.7,4.6],[-8.7,4.6],[-8.7,2.9]]},
 ];
 for(const c of cases){
  const v=createHouseRuntime(c.id),room=v.rooms.find(r=>r.id===c.id)!;
  const at=(a:number[])=>toWorld({x:a[0],y:a[1],height:0},room);
  expect(v.navigation.canStand(v.START,v.START.height),c.id+' spawn').toBe(true);
  for(const q of c.blocked)expect(v.navigation.canStand(at(q),room.position[2]),c.id+' furniture '+q.join(',')).toBe(false);
  let p=at(c.route[0]);
  expect(v.navigation.canStand(p,p.height),c.id+' start of aisle').toBe(true);
  const roundTrip=[...c.route.slice(1),...c.route.slice(0,-1).reverse()];
  for(const step of roundTrip){
   const q=at(step);
   p=v.moveWalker(p,q.x-p.x,q.y-p.y);
   expect(v.activeRoom,c.id+' aisle').toBe(c.id);
   expect(Math.hypot(p.x-q.x,p.y-q.y),c.id+' aisle to '+step.join(',')).toBeLessThan(.03);
  }
 }
});
