import type { Walker, Navigation, Obstacle, Point, DescendingStairs } from './types';
export const EYE_HEIGHT=1.62;
export const RADIUS=.24;
export function descendingHeight(p:Point, stairs?:DescendingStairs) {
  if(!stairs || p.x<stairs.x0 || p.x>stairs.x1 || p.y<stairs.y0 || p.y>stairs.y1)return;
  return -(p.x-stairs.x0)/(stairs.x1-stairs.x0)*stairs.drop;
}
/** Test the standing cylinder in the obstacle's local frame. */
export function blocksWalker(p: Walker, box: Obstacle) {
  const {min,max,position,yaw}=box;
  const h=p.height-(position?.[2]??0);
  if(h>=max[2] || h+EYE_HEIGHT<=min[2])return false;
  let x=p.x-(position?.[0]??0),y=p.y-(position?.[1]??0);
  if(yaw){
    const c=Math.cos(yaw),s=Math.sin(yaw);
    [x,y]=[c*x+s*y,c*y-s*x];
  }
  const dx=Math.max(0,min[0]-x,x-max[0]),dy=Math.max(0,min[1]-y,y-max[1]);
  return dx*dx+dy*dy<RADIUS*RADIUS;
}
export function moveWalker(walker: Walker, dx: number, dy: number, navigation: Navigation): Walker {
  let p={...walker};
  // Small fixed spatial substeps avoid tunneling at low frame rates; axis sliding
  // lets the player move along walls instead of getting caught on them.
  const count=Math.max(1,Math.ceil(Math.hypot(dx,dy)/.045));
  for(let i=0;i<count;i++) {
    let q={x:p.x+dx/count,y:p.y+dy/count};
    if(navigation.canStand(q,p.height)) p={...q,height:navigation.floorHeight(q,p.height)};
    else {
      q={x:p.x+dx/count,y:p.y};if(navigation.canStand(q,p.height))p={...q,height:navigation.floorHeight(q,p.height)};
      q={x:p.x,y:p.y+dy/count};if(navigation.canStand(q,p.height))p={...q,height:navigation.floorHeight(q,p.height)};
    }
  }
  return p;
}
