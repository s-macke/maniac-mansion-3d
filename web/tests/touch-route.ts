import {expect, test, type Page} from '@playwright/test';

/** Drive the same two touch regions a visitor uses on the phone layout. */
export const mobileTest=test.extend({
 viewport:{width:390,height:844},isMobile:true,hasTouch:true,
});

export async function touchRoute(page:Page,room?:string){
 const errors:string[]=[];
 page.on('pageerror',error=>errors.push(error.message));
 await page.goto(room?'/?room='+room:'/');
 await expect(page.locator('.status')).toHaveText('EXPLORING',{timeout:45000});
 const cdp=await page.context().newCDPSession(page);
 const touch=(type:'touchStart'|'touchMove'|'touchEnd',x=0,y=0)=>
  cdp.send('Input.dispatchTouchEvent',{type,touchPoints:type==='touchEnd'?[]:[{x,y,id:1}]});
 const state=async()=>JSON.parse((await page.locator('.viewport').getAttribute('data-walker'))!);
 async function look(x:number,y:number){
  for(let i=0;i<24;i++){
   const p=await state(),angle=-Math.atan2(x-p.x,y-p.y)-p.yaw;
   const delta=Math.atan2(Math.sin(angle),Math.cos(angle));
   // Keep corrections outside the six-pixel tap threshold.
   if(Math.abs(delta)<.014)return;
   const dx=Math.max(-110,Math.min(110,-delta/.0022));
   await touch('touchStart',270,280);
   await touch('touchMove',270+dx,280);
   await touch('touchEnd');
   await expect.poll(async()=>Math.abs((await state()).yaw-p.yaw)).toBeGreaterThan(.001);
  }
  throw new Error('Touch steering failed');
 }
 async function forward(until:()=>Promise<void>,distance=48){
  await touch('touchStart',110,670);
  try{
   await touch('touchMove',110,670-distance);
   await until();
  }finally{await touch('touchEnd');}
 }
 async function walk(x:number,y:number,distance=48){
  await look(x,y);
  const p=await state(),dx=x-p.x,dy=y-p.y,length=Math.hypot(dx,dy);
  if(length<.14)return;
  await forward(()=>expect.poll(async()=>{
   const q=await state();
   return ((q.x-p.x)*dx+(q.y-p.y)*dy)/length;
  },{timeout:20000,intervals:[70]}).toBeGreaterThan(length-.14),distance);
 }
 async function tapScene(){
  await touch('touchStart',225,422);
  await touch('touchEnd');
 }
 return {state,look,walk,forward,tapScene,errors};
}
