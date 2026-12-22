import {toWorld} from './placement';
import type {HouseData, Placement, Port, Walker} from './types';

export type PortalEnd={room:Placement;port:Port;space:string;point:Walker;normal:{x:number;y:number;height:number}};
export type Portal={key:string;reverse:string;from:PortalEnd;to:PortalEnd;yaw:number;continuous:boolean};
export function createPortals(house:HouseData){
 const spaces=new Map<string,string>();
 for(const group of house.spaces??[])for(const id of group.rooms)spaces.set(id,group.id);
 const spaceOf=(id:string)=>spaces.get(id)??id;
 const end=(ref:{instance:string;port:string}):PortalEnd=>{
  const room=house.rooms.find(r=>r.id===ref.instance)!;
  const port=house.definitions[room.definition].ports.find(p=>p.id===ref.port)!;
  const c=Math.cos(room.yaw),s=Math.sin(room.yaw),[x,y,height]=port.position;
  return {room,port,space:spaceOf(room.id),point:toWorld({x,y,height},room),normal:{x:c*port.outward[0]-s*port.outward[1],y:s*port.outward[0]+c*port.outward[1],height:port.outward[2]??0}};
 };
 const portals=house.connections.flatMap((link,i)=>{
  const a=end(link.a),b=end(link.b);
  return [[a,b],[b,a]].map(([from,to],side)=>({key:`${i}:${side}`,reverse:`${i}:${1-side}`,from,to,
   yaw:from.port.kind==='hatch'?to.room.yaw-from.room.yaw:Math.atan2(-to.normal.y,-to.normal.x)-Math.atan2(from.normal.y,from.normal.x),continuous:from.space===to.space}));
 });
 // Membership and adjacency stay fixed while walking, including during door collision checks.
 const roomsBySpace=new Map<string,Placement[]>(),edgesBySpace=new Map<string,Portal[]>();
 for(const room of house.rooms){
  const space=spaceOf(room.id);
  if(!roomsBySpace.has(space))roomsBySpace.set(space,[]);
  roomsBySpace.get(space)!.push(room);
 }
 for(const edge of portals){
  if(!edgesBySpace.has(edge.from.space))edgesBySpace.set(edge.from.space,[]);
  edgesBySpace.get(edge.from.space)!.push(edge);
 }
 return {portals,spaceOf,members:(space:string)=>roomsBySpace.get(space)??[],outgoing:(space:string)=>edgesBySpace.get(space)??[]};
}
export function mapThrough(p:Walker,portal:Portal):Walker{
 const c=Math.cos(portal.yaw),s=Math.sin(portal.yaw),x=p.x-portal.from.point.x,y=p.y-portal.from.point.y;
 return {x:portal.to.point.x+c*x-s*y,y:portal.to.point.y+s*x+c*y,height:portal.to.point.height+p.height-portal.from.point.height};
}
export function portalCoordinates(p:Walker,portal:Portal){
 const {point,normal}=portal.from,dx=p.x-point.x,dy=p.y-point.y;
 return {along:dx*normal.x+dy*normal.y+(p.height-point.height)*normal.height,across:-dx*normal.y+dy*normal.x,height:p.height-point.height};
}
export function mapPlacement(room:Placement,portal:Portal):Placement{
 const p=mapThrough({x:room.position[0],y:room.position[1],height:room.position[2]},portal);
 return {...room,position:[p.x,p.y,p.height],yaw:room.yaw+portal.yaw};
}
