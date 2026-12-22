import type {HouseRuntime} from './runtime';
import type {LadderLink,LadderEnd,Walker} from './types';
import {toWorld} from './placement';
import {mapThrough,type Portal} from './portals';
import {EYE_HEIGHT} from './navigation';
type Choice={link:LadderLink;up:boolean;label:string;ready:boolean;yaw:number};
type Flight={choice:Choice;edge:Portal;reverse:Portal;start:Walker;shaft:Walker;finish:Walker;rise:number;elapsed:number;duration:number};
const mix=(a:Walker,b:Walker,t:number):Walker=>({x:a.x+(b.x-a.x)*t,y:a.y+(b.y-a.y)*t,height:a.height+(b.height-a.height)*t});
const ease=(t:number)=>t*t*(3-2*t);
/** Guided motion; camera crossing the horizontal portal changes the active room. No fade. */
export function createLadders(view:HouseRuntime){
 let flight:Flight|undefined;
 const room=(id:string)=>view.rooms.find(r=>r.id===id)!;
 const landing=(e:LadderEnd)=>toWorld(e.landing,room(e.room));
 function aimPoint(end:LadderEnd,up:boolean){
  const placement=room(end.room);
  let point=end.shaft;
  if(up){
   // The guided shaft leaves room for the camera in front of the rungs.
   // Aim at the actual ladder even after the walker passes that shaft.
   const ladders=view.definitions[placement.definition].geometry?.ladders??[];
   let closest=Infinity;
   for(const {position:[x,y]} of ladders){
    const distance=Math.hypot(x-end.shaft.x,y-end.shaft.y);
    if(distance<closest){closest=distance;point={x,y};}
   }
  }
  return toWorld({...point,height:end.landing.height},placement);
 }
 function target(p:Walker,yaw:number):Choice|null{
  if(flight)return null;
  for(const link of view.house.ladders??[])for(const up of [true,false]){
   const end=up?link.lower:link.upper,destination=up?link.upper:link.lower;
   if(view.activeRoom!==end.room)continue;
   const at=landing(end);
   if(Math.hypot(p.x-at.x,p.y-at.y)>1.15||Math.abs(p.height-at.height)>.3)continue;
   const aim=aimPoint(end,up),dx=aim.x-p.x,dy=aim.y-p.y,length=Math.hypot(dx,dy);
   if(length>.1&&(-Math.sin(yaw)*dx+Math.cos(yaw)*dy)/length<.35)continue;
   return {link,up,label:`Climb ${up?'up':'down'} to ${view.definitions[room(destination.room).definition].label}`,ready:view.isLoaded(end.room)&&view.isLoaded(destination.room),yaw:end.yaw+room(end.room).yaw};
  }
  return null;
 }
 function begin(choice:Choice,p:Walker,yaw:number){
  if(flight||target(p,yaw)?.link.id!==choice.link.id||!view.isLoaded(choice.link.lower.room)||!view.isLoaded(choice.link.upper.room))return false;
  const {lower,upper}=choice.link,edge=view.graph.portals.find(e=>e.from.room.id===lower.room&&e.from.port.id===lower.port)!;
  const reverse=view.graph.portals.find(e=>e.key===edge.reverse)!;
  const base=landing(lower),rise=edge.from.point.height-base.height;
  flight={choice,edge,reverse,start:choice.up?p:mapThrough(p,reverse),shaft:toWorld({...lower.shaft,height:lower.landing.height},room(lower.room)),finish:choice.up?mapThrough(landing(upper),reverse):base,rise,elapsed:0,duration:rise/1.25};
  return true;
 }
 function step(dt:number){
  if(!flight)return null;
  const f=flight;f.elapsed=Math.min(1+f.duration,f.elapsed+Math.max(0,dt));
  const low=f.shaft,high={...low,height:low.height+f.rise},a=f.choice.up?low:high,b=f.choice.up?high:low;
  const p=f.elapsed<.5?mix(f.start,a,ease(f.elapsed/.5)):f.elapsed<.5+f.duration?mix(a,b,(f.elapsed-.5)/f.duration):mix(b,f.finish,ease((f.elapsed-.5-f.duration)/.5));
  const upper=p.height+EYE_HEIGHT>=f.edge.from.point.height,destination=upper?f.choice.link.upper.room:f.choice.link.lower.room;
  const crossed=view.activeRoom!==destination,yawDelta=crossed?(upper?f.edge.yaw:f.reverse.yaw):0;
  if(crossed)view.activate(destination);
  const walker=upper?mapThrough(p,f.edge):p,done=f.elapsed>=1+f.duration;
  if(done)flight=undefined;
  return {walker,yawDelta,done};
 }
 return {target,begin,step,cancel(){flight=undefined;},get active(){return Boolean(flight);},get progress(){return flight?flight.elapsed/(1+flight.duration):null;}};
}
