"""Extend the editable entrance into a continuous double-height hall and landing.
Generates entrance and landing directly from their room geometry recipes. Run with Blender in background mode.
"""
import bpy, math, json, sys
from pathlib import Path
from mathutils import Matrix, Vector
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'scripts'))
from room_config import load_config,save_generated,manifest_path
from blender_shared.geometry import linear
from blender_shared.door_assets import casing_margin, doorway, port_matrix, register_static, register_hinged, surface_mount
from blender_shared.door_lining import line_doorway
CONFIG=load_config(OUT/'room.json',prepare=True)

sys.path.insert(0, str(Path(__file__).resolve().parent))
from entrance import build_entrance
from walls import REAR_THICKNESS, THICKNESS, wall
openings={p['id']:p for p in CONFIG['ports']}
geo,left,right=build_entrance(CONFIG['geometry'],openings)
stair=CONFIG['geometry']['stair'];gallery=CONFIG['geometry']['gallery']
Z=stair['rise'];BACK=gallery['back'];EDGE=gallery['front'];TOP=stair['y']+stair['length']
W=gallery['halfWidth'];opening_left=gallery['openingLeft'];opening_right=gallery['openingRight']
center_port=openings['landing_center']
scene=bpy.context.scene
collections,mats=geo.collections,geo.mats
for name in ['Landing','Landing_art']:
 c=bpy.data.collections.new(name);scene.collection.children.link(c);collections[name]=c
geo.active='Architecture'
put,box,mesh,beam,cyl,sphere,camera=geo.put,geo.box,geo.mesh,geo.beam,geo.cyl,geo.sphere,geo.camera
# Double-height outer shell, following the same wall finish.
side_x=W-THICKNESS
wall(geo,'Atrium_left',5.95,(-side_x,2.975),math.pi/2,base=Z)
wall(geo,'Atrium_right',5.95,(side_x,2.975),-math.pi/2,base=Z)
wall(geo,'Front_inferred_upper',2*W,(0,0),math.pi,base=Z)
geo.active='Landing'
# Preserve the staircase's angled final tread. The gallery floor meets that
# exact diagonal edge, so no gap or invisible threshold is needed.
boundary=[(-W,EDGE),(opening_left,EDGE),(left.x,left.y),(right.x,right.y),(opening_right,EDGE),(W,EDGE)]
for i,(a,b) in enumerate(zip(boundary,boundary[1:])):
 quad=[a,b,(b[0],BACK),(a[0],BACK)]
 verts=[(x,y,z) for z in [Z-.20,Z] for x,y in quad]
 mesh('Gallery_floor_'+str(i),verts,[(4,5,6,7),(3,2,1,0),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],'red')
# Upper rear and side walls with the same apertures as the door kit.
# Each wall ends at its own threshold, including the security corridor.
back_face=BACK-THICKNESS
wall(geo,'Gallery_back',2*W,(0,back_face),0,[center_port],base=Z,trim_gap=.08)
for side,key in [(-1,'left'),(1,'right')]:
 port=openings['landing_'+key]
 wall(geo,'Gallery_'+key,3.8,(side*side_x,7.85),-side*math.pi/2,[port],
      base=Z,trim_gap=casing_margin(port['width']))
# Visible wood fascia and a balustrade with an open stair arrival in its center.
def railing(a,b):
 beam('Gallery_rail_ink',(*a,Z+.99),(*b,Z+.99),.13,'black')
 beam('Gallery_rail_wood',(*a,Z+1.025),(*b,Z+1.025),.105,'brown')
 beam('Gallery_rail_highlight',(*a,Z+1.081),(*b,Z+1.081),.025,'yellow')
 length=math.dist(a,b);count=max(2,round(length/.29))
 for i in range(count+1):
  t=i/count;x=a[0]+(b[0]-a[0])*t;y=a[1]+(b[1]-a[1])*t
  cyl('Gallery_baluster',(x,y,Z+.49),.043,.86,'brown',8)
  for z in [.13,.74,.89]:cyl('Baluster_collar',(x,y,Z+z),.067,.065,'yellow',8)
 beam('Gallery_bottom_rail',(*a,Z+.08),(*b,Z+.08),.09,'brown')
railing((.05-W,EDGE),boundary[1]);railing(boundary[4],(W-.05,EDGE))
# Rails terminate at the same angled edge as the visible staircase.
railing(boundary[1],boundary[2]);railing(boundary[4],boundary[3])
# Source art is losslessly represented by flat colored runs, avoiding texture blur
# and allowing the same baked-vertex-color pipeline as the rest of the house.
geo.active='Landing_art'
image=bpy.data.images.load(str(ROOT/'source/room 011.png'));image.pack();pixels=list(image.pixels[:]);W,H=image.size
rgbmat={}
for m in mats.values():
 c=m.diffuse_color[:3]
 rgb=tuple(round((12.92*v if v<=.0031308 else 1.055*v**(1/2.4)-.055)*255) for v in c);rgbmat[rgb]=m

def artwork(name,rect,x,y,z,width,exclude=None):
 u0,v0,u1,v1=rect;pitch=width/(u1-u0);verts=[];faces=[];indices=[];materials=[]
 for v in range(v0,v1):
  u=u0
  while u<u1:
   def color(k):
    off=((H-1-v)*W+k)*4;return tuple(round(pixels[off+i]*255) for i in range(3))
   c=color(u);end=u+1
   while end<u1 and color(end)==c:end+=1
   if exclude is None or c not in exclude:
    if c not in rgbmat:
     m=bpy.data.materials.new('EGA_pixel_'+'_'.join(map(str,c)));m.diffuse_color=(*[linear(k) for k in c],1);m.use_nodes=True
     n=m.node_tree.nodes;n.clear();e=n.new('ShaderNodeEmission');e.inputs[0].default_value=m.diffuse_color;o=n.new('ShaderNodeOutputMaterial');m.node_tree.links.new(e.outputs[0],o.inputs[0]);rgbmat[c]=m
    m=rgbmat[c]
    if m not in materials:materials.append(m)
    a=x-width/2+(u-u0)*pitch;b=x-width/2+(end-u0)*pitch;lo=z+(v1-v-1)*pitch*1.2;hi=lo+pitch*1.2
    start=len(verts);verts.extend([(a,y,lo),(b,y,lo),(b,y,hi),(a,y,hi)]);faces.append((start,start+1,start+2,start+3));indices.append(materials.index(m))
   u=end
 obj=mesh(name,verts,faces,None)
 for m in materials:obj.data.materials.append(m)
 for face,i in zip(obj.data.polygons,indices):face.material_index=i
 obj['reference']='source/room 011.png';return obj
for x,rect in [(-2.25,(184,16,240,64)),(2.65,(376,17,434,65))]:
 geo.active='Landing';box('Portrait_frame_depth',(x,back_face-.10,Z+1.84),(1.45,.19,1.48),'brown')
 geo.active='Landing_art';artwork('Original_family_portrait',rect,x,back_face-.21,Z+1.12,1.40)
# Solid twin wall lights retain the white shades and ornate gold/red arms in 011.
geo.active='Landing'
# Anchor the bracket to the new wall face. Keep the shades clear of both
# side doors at full swing and centered over their existing baked lights.
lamp_y=BACK-.44
for x in [-4.55,4.85]:
 sphere('Landing_lamp_backplate',(x,back_face-.05,Z+2.38),(.095,.055,.18),'brown')
 sphere('Landing_lamp_gold_plate',(x,back_face-.11,Z+2.38),(.068,.022,.145),'yellow')
 beam('Landing_lamp_bracket',(x,back_face-.11,Z+2.39),(x,lamp_y+.05,Z+2.39),.045,'brown')
 sphere('Landing_lamp_center',(x,lamp_y+.04,Z+2.39),(.07,.055,.10),'yellow')
 beam('Landing_lamp_drop',(x,lamp_y+.04,Z+2.32),(x,lamp_y+.04,Z+2.14),.035,'red')
 sphere('Landing_lamp_finial',(x,lamp_y+.04,Z+2.12),(.043,.04,.065),'yellow')
 for side in [-1,1]:
  points=[(x,lamp_y+.05,Z+2.38),(x+side*.14,lamp_y+.02,Z+2.36),(x+side*.25,lamp_y,Z+2.44),(x+side*.23,lamp_y,Z+2.57)]
  for start,end in zip(points,points[1:]):beam('Landing_lamp_curled_arm',start,end,.036,'yellow')
  cx=x+side*.23;cy=lamp_y
  cyl('Landing_lamp_cup',(cx,cy,Z+2.58),.083,.045,'brown',16)
  cyl('Landing_lamp_cup_rim',(cx,cy,Z+2.61),.095,.022,'yellow',16)
  bulb=sphere('Landing_lamp_bulb',(cx,cy,Z+2.67),(.045,.045,.065),'white')
  bulb['bake_unlit']=True;bulb['bake_no_shadow']=True
  # Hollow truncated shades, with real inner walls and an open underside.
  n=16;verts=[(cx+r*math.cos(i*math.tau/n),cy+r*math.sin(i*math.tau/n),Z+z) for r,z in [(.18,2.68),(.085,2.85),(.165,2.68),(.073,2.84)] for i in range(n)]
  faces=[]
  for i in range(n):
   j=(i+1)%n
   faces.extend([(i,j,n+j,n+i),(2*n+i,3*n+i,3*n+j,2*n+j),(i,2*n+i,2*n+j,j),(n+i,n+j,3*n+j,3*n+i)])
  mesh('Landing_lamp_shade',verts,faces,'white')
  bpy.ops.mesh.primitive_torus_add(major_segments=16,minor_segments=4,location=(cx,cy,Z+2.68),major_radius=.174,minor_radius=.011)
  put(bpy.context.object,'Landing_lamp_shade_rim','gray')
  beam('Landing_lamp_upper_stem',(cx,cy,Z+2.85),(cx,cy,Z+3.10),.024,'gray')
  sphere('Landing_lamp_top',(cx,cy,Z+3.12),(.036,.036,.045),'white')
# Finials at each gallery opening echo the source's stair-head ornaments.
geo.active='Landing'
for x in [opening_left,opening_right]:
 box('Gallery_newel',(x,EDGE,Z+.56),(.24,.26,1.12),'brown')
 box('Gallery_newel_cap',(x,EDGE,Z+1.08),(.38,.38,.10),'yellow')
 sphere('Gallery_finial',(x,EDGE,Z+1.22),(.14,.11,.13),'brown')
 for dx in [-.10,0,.10]:
  bpy.ops.mesh.primitive_cone_add(vertices=4,radius1=.045,radius2=0,depth=.17,location=(x+dx,EDGE,Z+1.37));put(bpy.context.object,'Gallery_finial_crown','yellow')
geo.active='Architecture'
box('Ceiling_combined',(0,BACK/2,7.11),(13,BACK+.1,.20),'cyan')
# The entrance and living-room casings sit on the face of the paneling.
doorway(CONFIG,geo,openings['right_side'],THICKNESS,surface=True,hinge='right',
        door_id='living_door',node='Door_living',label='Living room door')
front=openings['entrance']
doorway(CONFIG,geo,front,THICKNESS,surface=True,hinge='double',
        door_id='front_doors',node='Door_front',label='Front doors')
transom=surface_mount(front,THICKNESS) @ Matrix.Translation((0,0,front['height']))
register_static(CONFIG,'Entrance_transom',transom,collections['Doors'])

# Cover the raised wallpaper. Recess the two rear panels 2 cm and let
# their pivots clear the deep rails without moving the panels into the plants.
trimmed={'wall_depth':REAR_THICKNESS+.019,'leaf_depth':REAR_THICKNESS-.02,'hinge_offset':.085}
doorway(CONFIG,geo,openings['rear_left'],hinge='right',**trimmed,
        door_id='kitchen_door',node='Door_kitchen',label='Kitchen door')
doorway(CONFIG,geo,openings['rear_right'],hinge='left',**trimmed,
        door_id='cellar_door',node='Door_cellar',label='Cellar door',asset='Standard_plain_leaf')
# Like the narrow living-room door, mount both gallery casings on the wall
# face. This keeps the open panels tight to the jambs for a clear centerline.
for key in ('landing_left','landing_right'):
 doorway(CONFIG,geo,openings[key],THICKNESS,hinge='left',surface=True)

# The 20 cm security frame fits over the wall and its 19 mm wallpaper.
# Keep the rear edge on the threshold and the heavy panel on the hall side.
security=port_matrix(center_port)
line_doorway(geo,center_port,.202,profile='security')
register_static(CONFIG,'Security_frame',security @ Matrix.Translation((0,-.03,0)),collections['Landing'])
panel_depth=.34
# The kit places the panel center 20 cm inside the frame. Lift it clear
# of the gallery floor and let the wheel on the reverse clear the threshold.
panel=security @ Matrix.Translation((0,.20-panel_depth,.004))
hinge=security @ Vector((-center_port['width']/2,-panel_depth,0))
register_hinged(CONFIG,'Security_leaf',panel,hinge,-math.pi/2,collections['Landing'],
                port='landing_center',node='Door_security',label='Security corridor door')

geo.active='Cameras'
camera('05_Landing',(.18,6.75,Z+1.62),(.20,BACK,Z+1.55),lens=20)
camera('06_Balcony',(-4.2,7.65,Z+1.62),(-.1,2.4,1.7),lens=22)
camera('07_Combined',(-.2,-12,7.0),(0,5.6,3.0),lens=35)
scene['room_id']='010+011';scene['version']=Path(CONFIG['source']).stem;scene['limitations']='Exploration only. The browser connects the seven doorways through portals.'
scene.camera=bpy.data.objects['05_Landing'];scene.render.resolution_x=1280;scene.render.resolution_y=800
# Named connection markers are reviewable in Blender and excluded from the GLB.
ports=collections['Connection_ports']
for port in CONFIG['ports']:
 marker=bpy.data.objects.new('PORT_'+port['id'],None);ports.objects.link(marker)
 marker.location=port['position'];marker.empty_display_type='ARROWS';marker.empty_display_size=.4
 marker['outward']=port['outward'];marker['width']=port['width'];marker['state']=port['state']
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/CONFIG['source']))
# Write navigation dimensions for review; the browser uses the same values.
(manifest_path(CONFIG).parent/'layout.json').write_text(json.dumps({'rooms':['010','011'],'landing_height':Z,'gallery_front':EDGE,'gallery_back':BACK,'stair_end':TOP,'opening_left':opening_left,'opening_right':opening_right,'stair_end_left':[left.x,left.y],'stair_end_right':[right.x,right.y],'gallery_front_boundary':boundary},indent=2)+'\n')
print('CONNECTED_HALL_SOURCE_COMPLETE',flush=True)

save_generated(CONFIG)
