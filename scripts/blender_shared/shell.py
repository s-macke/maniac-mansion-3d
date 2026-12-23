"""Small building helpers for rectangular interior shells.
Room scripts keep colors, cameras, door ownership and special features explicit.
Outdoor and furnished rooms do not need to use these helpers.
"""
import bpy
from .geometry import Geometry,linear
from .door_assets import doorway


def setup(colors):
 bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.preferences.filepaths.save_version=0
 scene=bpy.context.scene;scene.unit_settings.system='METRIC';scene.render.engine='CYCLES';scene.cycles.samples=16
 scene.world=bpy.data.worlds.new('Night');scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs[0].default_value=(0,0,0,1)
 scene.view_settings.view_transform='Standard';scene.view_settings.look='None';scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG'
 mats={}
 for name,rgb in colors.items():
  m=bpy.data.materials.new('EGA_'+name);m.diffuse_color=(*[linear(v) for v in rgb],1);m.use_nodes=True
  n=m.node_tree.nodes;n.clear();e=n.new('ShaderNodeEmission');e.inputs[0].default_value=m.diffuse_color;o=n.new('ShaderNodeOutputMaterial');m.node_tree.links.new(e.outputs[0],o.inputs[0]);mats[name]=m
 collections={}
 for name in ['Architecture','Doors','Cameras','Reference','Connection_ports']:
  c=bpy.data.collections.new(name);scene.collection.children.link(c);collections[name]=c
 geo=Geometry(collections,mats)
 return scene,collections,geo


def port_wall(port):
 """Identify the wall of a rectangular shell from the opening's outward normal."""
 sides={(-1,0):'left',(1,0):'right',(0,-1):'front',(0,1):'back'}
 return sides[tuple(port['outward'])]


def build_shell(geo,g,name,*,floor,back,wall,trim,closed_right=False,back_port=None):
 W,D,H,T=(g[k] for k in ['halfWidth','depth','height','wallThickness']);box=geo.box
 box(name.capitalize()+'_floor',(0,D/2,-.06),(W*2,D,.12),floor)
 spans=[(-W,W)]
 if back_port:
  cx=back_port['position'][0];w=back_port['width'];h=back_port['height']
  spans=[(-W,cx-w/2),(cx+w/2,W)]
  box('Door_header',(cx,D-T/2,(H+h)/2),(w,T,H-h),back)
 for a,b in spans:
  box(name.capitalize()+'_back',((a+b)/2,D-T/2,H/2),(b-a,T,H),back)
  box('Back_skirting',((a+b)/2,D-T-.018,.13),(b-a,.036,.26),trim)
 if closed_right:
  box(name.capitalize()+'_right',(W-T/2,D/2,H/2),(T,D,H),wall)
  box('Right_skirting',(W-T-.018,D/2,.13),(.036,D,.26),trim)
 box('Front_inferred_'+name,(0,T/2,H/2),(W*2,T,H),wall)
 box('Ceiling_'+name,(0,D/2,H+.02),(W*2,D,.04),wall)
 box('Front_skirting',(0,T+.018,.13),(W*2,.036,.26),trim)


def side_door(config,geo,port,*,wall,trim,hinge=None,node=None,label=None):
 g=config['geometry'];side=port['outward'][0]
 D,H,T=(g[k] for k in ['depth','height','wallThickness']);box=geo.box
 x,y,_=port['position'];width=port['width'];dh=port['height']
 for a,b in [(0,y-width/2),(y+width/2,D)]:
  box('Side_wall',(x-side*T/2,(a+b)/2,H/2),(T,b-a,H),wall)
  box('Side_skirting',(x-side*(T+.018),(a+b)/2,.13),(.036,b-a,.26),trim)
 box('Door_header',(x-side*T/2,y,(dh+H)/2),(T,width,H-dh),wall)
 doorway(config,geo,port,T,hinge=hinge,node=node,label=label)


def reference(root,config,collections,background):
 # Packed reference and named ports make the independent Blender package reviewable.
 image=bpy.data.images.load(str(root/f'source/room {background}.png'));image.pack()
 ref=bpy.data.objects.new(f'Reference_room_{background}',None);collections['Reference'].objects.link(ref);ref.empty_display_type='IMAGE';ref.data=image;ref.hide_render=True;ref.hide_viewport=True
 for port in config['ports']:
  o=bpy.data.objects.new('PORT_'+port['id'],None);collections['Connection_ports'].objects.link(o);o.location=port['position'];o.empty_display_type='ARROWS';o['state']=port['state'];o['outward']=port['outward'];o['width']=port['width']
