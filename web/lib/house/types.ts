export type Point = {x:number;y:number};
export type Walker = Point & {height:number};
export type Navigation = {
 floorHeight:(p:Point,height?:number)=>number;
 canStand:(p:Point,height?:number)=>boolean;
 zone:(p:Walker)=>string;
};
export type Placement = {id:string;definition:string;position:number[];yaw:number;previewOnly?:boolean};
export type Connection = {a:{instance:string;port:string};b:{instance:string;port:string}};
export type HouseData = {start:string;rooms:Placement[];definitions:Record<string,RoomDefinition>;connections:Connection[];ladders?:LadderLink[];crawls?:CrawlLink[];spaces?:{id:string;rooms:string[];origin:string}[];portalDepth?:number};

export type Obstacle={min:number[];max:number[];position?:number[];yaw?:number};
export type DescendingStairs={x0:number;x1:number;y0:number;y1:number;drop:number};
export type RoomDefinition={id:string;label:string;backgrounds:string[];asset:string;sharedAssetLibrary?:string;sharedAssetLibraries?:Record<string,string>;navigation:string;bounds:{min:number[];max:number[]};spawn:Walker & {yaw:number;pitch:number};geometry?:{
 [key:string]:unknown;
 sharedAssets?:SharedAssetInstance[];
 doors?:DoorDefinition[];
 doorObstacles?:Obstacle[];
 walkObstacles?:(Obstacle & {id:string})[];
 ladders?:{id:string;position:number[];yaw:number;height:number}[];
 descendingStairs?:DescendingStairs;
};ports:Port[]};
export type Port={seeThrough?:boolean;id:string;kind?:string;depth?:number;position:number[];outward:number[];width:number;state:string;height?:number};

export type DoorLeaf={node:string;hinge:number[];openAngle:number;min:number[];max:number[]};
export type DoorDefinition={id:string;label:string;port:string;initialOpen:boolean;leaves:DoorLeaf[]};

export type SharedAssetInstance={id:string;asset:string;matrix:number[];library?:string;doorNode?:string};

export type LadderEnd={room:string;port:string;landing:Walker;shaft:Point;yaw:number};
export type LadderLink={id:string;label:string;lower:LadderEnd;upper:LadderEnd};

export type CrawlLink={id:string;a:{room:string;port:string;landing:Walker};b:{room:string;port:string;landing:Walker};waypoints:Walker[]};
