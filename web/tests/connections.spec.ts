import {mobileTest,touchRoute} from './touch-route';
import {test,expect} from '@playwright/test';
import {createHouseRuntime} from '../lib/house/runtime';
test('living room, hall and landing are traversable in both directions',()=>{
 const view=createHouseRuntime('living_room');view.doors.toggle('hall:living_door');view.doors.update(1,{x:0,y:1,height:0});let p={...view.START};
 const visit=(x:number,y:number)=>{p=view.moveWalker(p,x-p.x,y-p.y);expect(Math.hypot(p.x-x,p.y-y)).toBeLessThan(.03);};
 visit(8,3.15);visit(4.4,3.15);expect(view.zoneAt(p)).toBe('Entrance hall');
 visit(4.4,.65);visit(-.55,.65);visit(-.55,2.15);
 const route=Array.from({length:201},(_,i)=>{const t=i/200;return{x:-.55+1.3*Math.sin(t*Math.PI*.8),y:2.15+4.13*t};});
 for(const q of route)visit(q.x,q.y);visit(.2,7.6);expect(p.height).toBe(3.36);
 for(const q of route.reverse())visit(q.x,q.y);
 visit(-.55,.65);visit(4.4,.65);visit(4.4,3.15);visit(8,3.15);expect(view.zoneAt(p)).toBe('Living room');
});
test('open door remains a solid leaf while the doorway stays passable',()=>{
 const view=createHouseRuntime('hall');view.doors.toggle('hall:living_door');view.doors.update(1,{x:0,y:1,height:0});
 expect(view.navigation.canStand({x:5.5,y:2.625},0)).toBe(false);
 const stopped=view.moveWalker({x:5.5,y:3.15,height:0},0,-1);
 expect(stopped.y).toBeGreaterThan(2.85);
 expect(view.moveWalker({x:5,y:3.15,height:0},3,0).x).toBeCloseTo(8);
});
test('door jambs and unloaded neighboring rooms remain solid',()=>{
 const view=createHouseRuntime('hall');view.doors.toggle('hall:living_door');view.doors.update(1,{x:0,y:1,height:0});const p={x:5,y:3.15,height:0};
 expect(view.moveWalker({...p,y:3.7},4,0).x).toBeLessThan(6);
 expect(view.moveWalker({...p,height:3.36},4,0).x).toBeLessThan(6);
 view.requireLoadedRooms();view.setRoomLoaded('hall',true);
 expect(view.moveWalker(p,4,0).x).toBeLessThan(6);
 view.setRoomLoaded('living_room',true);expect(view.moveWalker(p,4,0).x).toBeCloseTo(9);
 view.activate('hall');view.setRoomLoaded('living_room',false);expect(view.moveWalker(p,4,0).x).toBeLessThan(6);
});
mobileTest('mobile touch controls cross the doorway in both directions',async({page})=>{
 test.setTimeout(180000);
 const {walk,look,state,tapScene,errors}=await touchRoute(page,'living_room');
 await walk(8,3.15);await look(5,3.15);
 await expect(page.locator('.door-action')).toContainText('Open living room door');
 await tapScene();
 await expect(page.locator('.door-action')).toContainText('Close living room door');
 await expect.poll(async()=>(await state()).movingDoors).not.toContain('hall:living_door');
 await walk(5,3.15);await expect(page.getByRole('heading',{name:'Entrance hall',exact:true})).toBeVisible();
 await page.screenshot({path:'test-results/mobile-doorway-hall.png'});
 await walk(8,3.15);await expect(page.getByRole('heading',{name:'Living room',exact:true})).toBeVisible();
 expect(errors).toEqual([]);
});
