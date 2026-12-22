/** The hall builder and navigation share the same tapered staircase in Blender floor coordinates. */
import type { Point } from '../house/types';
import { segmentProjection, inPolygon } from '../house/geometry';
import { RADIUS } from '../house/navigation';
import manifest from '../house/generated.json' with {type:'json'};
const config=manifest.definitions.connected_hall;
const {stair,gallery,planters}=config.geometry;
const N = stair.segments;
export const stairEdges = config.geometry.stairEdges;
const centers = stairEdges.map(({left,right}) => ({x:(left.x+right.x)/2,y:(left.y+right.y)/2}));
export const galleryBoundary: Point[] = [
  {x:-gallery.halfWidth,y:gallery.front},{x:gallery.openingLeft,y:gallery.front},stairEdges[N].left,stairEdges[N].right,
  {x:gallery.openingRight,y:gallery.front},{x:gallery.halfWidth,y:gallery.front},{x:gallery.halfWidth,y:gallery.back},{x:-gallery.halfWidth,y:gallery.back},
];
export function floorHeight(p: Point, currentHeight = 0) {
  for(let i=0;i<N;i++) {
    if(inPolygon(p,[stairEdges[i].left,stairEdges[i].right,stairEdges[i+1].right,stairEdges[i+1].left])) {
      return (i+segmentProjection(p,centers[i],centers[i+1]).t)*stair.rise/N;
    }
  }
  // Two floors overlap in plan. The current elevation determines which one
  // supports the player; walking beneath the balcony must not teleport upstairs.
  if(currentHeight>2.95 && inPolygon(p,galleryBoundary)) return stair.rise;
  return p.y<=6.5 ? 0 : Number.NaN;
}
const galleryRails = [
  [galleryBoundary[0],galleryBoundary[1]], [galleryBoundary[1],galleryBoundary[2]],
  [galleryBoundary[3],galleryBoundary[4]], [galleryBoundary[4],galleryBoundary[5]],
];

const barriers = stairEdges.slice(0,-1).flatMap((p,i) => [
  {a:p.left,b:stairEdges[i+1].left,i},{a:p.right,b:stairEdges[i+1].right,i},
]);
const boxes = [
  {x0:-5.53,x1:-4.71,y0:5.60,y1:6.24}, // clock case and plinth
  ...[stairEdges[0].left,stairEdges[0].right].map(p=>({x0:p.x-.24,x1:p.x+.24,y0:p.y-.23,y1:p.y+.23})),
];
export function canStand(p: Point, previousHeight = 0) {
  const h = floorHeight(p,previousHeight);
  if(!Number.isFinite(h))return false;
  if(p.x < -6.08+RADIUS || p.x > 6.08-RADIUS || p.y < .14+RADIUS) return false;
  if(p.y > (h>2.95 ? 9.42 : 6.26)-RADIUS) return false;
  if(Math.abs(h-previousHeight)>.34) return false;
  for(const c of planters) if(h<1.4 && Math.hypot(p.x-c.x,p.y-c.y)<c.radius+RADIUS) return false;
  for(const b of h<1.4 ? boxes : []) {
    const qx=Math.max(b.x0,Math.min(b.x1,p.x)),qy=Math.max(b.y0,Math.min(b.y1,p.y));
    if(Math.hypot(p.x-qx,p.y-qy)<RADIUS) return false;
  }
  for(const {a,b,i} of barriers) {
    // At a tread's outer edge the floor polygon can resolve to the floor below.
    const {t,distance}=segmentProjection(p,a,b);
    const railBase=(i+t)*stair.rise/N;
    if((h<1.4 || h<railBase+.95) && distance<RADIUS+.045)return false;
  }
  if(h>2.95)for(const [a,b] of galleryRails)if(segmentProjection(p,a,b).distance<RADIUS+.07)return false;
  return true;
}

export function zone(p: {height:number;y:number}) {
 return p.height>3.30 && p.y>6.5?"Upstairs landing":p.height>.2?"Grand staircase":"Entrance hall";
}
