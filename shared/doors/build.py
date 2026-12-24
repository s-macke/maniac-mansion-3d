"""Build the reusable EGA door kit: unit-width/unit-height leaf and frame."""
import bpy,sys
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'scripts'))
from blender_shared.door_assets import TEMPLATE_WIDTH,leaf_size
from blender_shared.geometry import Geometry,linear
from finalize_baked_glb import finalize
for path in ['generated/models/doors','generated/blender/shared/doors','generated/previews/shared']:(ROOT/path).mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.preferences.filepaths.save_version=0
scene=bpy.context.scene;col=bpy.data.collections.new('Door_kit');scene.collection.children.link(col)
mats={}
for name,rgb in {'black':(0,0,0),'brown':(168,84,0),'yellow':(252,252,84),'red':(168,0,0),'gray':(168,168,168),'blue':(0,0,168),'white':(252,252,252),'darkgray':(84,84,84),'lightred':(252,84,84)}.items():
 m=bpy.data.materials.new(name);m.diffuse_color=(*[linear(v) for v in rgb],1);mats[name]=m
geo=Geometry({'Architecture':col},mats)
mat=bpy.data.materials.new('Shared_EGA_vertex_color');mat.use_nodes=True
n=mat.node_tree.nodes;n.clear();attr=n.new('ShaderNodeVertexColor');attr.layer_name='Col';e=n.new('ShaderNodeEmission');out=n.new('ShaderNodeOutputMaterial');mat.node_tree.links.new(attr.outputs['Color'],e.inputs['Color']);mat.node_tree.links.new(e.outputs[0],out.inputs[0])
sys.path.insert(0,str(Path(__file__).resolve().parent))
from designs import wooden_door,pool_door,security_door,entrance_transom,concealed_panel,grating_leaf,artwork_leaf,dungeon_reinforced_leaf
def new_parts(builder,*args):
 # Keep construction order when merging polygons into the exported mesh.
 before=set(col.objects)
 builder(geo,*args)
 bpy.context.view_layer.update()
 return [obj for obj in col.objects if obj not in before]

template_width,template_height=TEMPLATE_WIDTH,2.83
leaf_width,leaf_height=leaf_size(template_width,template_height)
panels,knobs,frame=wooden_door(geo,template_width,template_height)
parts=[('Standard_leaf',panels+knobs),('Standard_plain_leaf',panels),('Standard_frame',frame)]
pool_parts=new_parts(pool_door)
parts.extend([('Pool_leaf',[o for o in pool_parts if 'jamb' not in o.name]),('Pool_frame',[o for o in pool_parts if 'jamb' in o.name])])
security_parts=new_parts(security_door,ROOT)
parts.extend([('Security_leaf',[o for o in security_parts if not o.name.startswith('Security_door_frame')]),('Security_frame',[o for o in security_parts if o.name.startswith('Security_door_frame')])])
parts.extend([('Entrance_transom',new_parts(entrance_transom)),
              ('Concealed_leaf',new_parts(concealed_panel,ROOT)),
              ('Grating_leaf',new_parts(grating_leaf))])
for name,bg,crop in [('Dungeon_leaf','004',(482,18,524,102)),('Lab_leaf','030',(584,16,617,114)),('Metal_leaf','031',(378,18,391,109))]:
 parts.append((name,new_parts(artwork_leaf,ROOT,bg,crop)))
parts.append(('Dungeon_reinforced_leaf',new_parts(dungeon_reinforced_leaf,ROOT)))
for name,objects in parts:
 vs=[];fs=[];cs=[]
 for o in objects:
  for poly in o.data.polygons:
   normal=(o.matrix_world.to_3x3()@poly.normal).normalized()
   # Neutral soft edge shading, identical on both faces and stable while moving.
   factor=.82 if abs(normal.y)>.9 else .68 if abs(normal.x)>.9 else .92 if normal.z>0 else .62
   color=tuple(v*factor for v in o.data.materials[poly.material_index].diffuse_color[:3])+(1,)
   start=len(vs)
   for i in poly.vertices:
    p=o.matrix_world@o.data.vertices[i].co
    if name in ('Standard_leaf','Standard_plain_leaf'):p=Vector((p.x/leaf_width,p.y,p.z/leaf_height))
    elif name=='Standard_frame':p=Vector((p.x/template_width,p.y,p.z/template_height))
    vs.append(p);cs.append(color)
   fs.append(tuple(range(start,len(vs))))
 me=bpy.data.meshes.new(name);me.from_pydata(vs,[],fs);me.materials.append(mat);me.update()
 colors=me.color_attributes.new(name='Col',type='FLOAT_COLOR',domain='POINT')
 for item,c in zip(colors.data,cs):item.color=c
 ob=bpy.data.objects.new(name,me);col.objects.link(ob)
for o in {o for _,objects in parts for o in objects}:bpy.data.objects.remove(o,do_unlink=True)
bpy.ops.object.select_all(action='DESELECT')
for o in col.objects:o.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(ROOT/'generated/models/doors/standard_doors_v1.glb'),use_selection=True,export_format='GLB',export_cameras=False,export_lights=False)
finalize(ROOT/'generated/models/doors/standard_doors_v1.glb')
# Arrange the editable scene for inspection after exporting local-space meshes.
# Room builders append mesh data only, so these display transforms do not affect placement.
pair_width,pair_height=1.85,3.18
width,height=leaf_size(pair_width,pair_height,2)
left=bpy.data.objects['Standard_leaf']
left.location=(-4-width/2,-.18,pair_height/2);left.scale=(-width,1,height)
other=left.copy();col.objects.link(other);other.name='Preview_second_leaf';other.location.x=-4+width/2;other.scale.x=width
plain=bpy.data.objects['Standard_plain_leaf']
plain.location=(-8,0,template_height/2);plain.scale=(leaf_width,1,leaf_height)
frame=bpy.data.objects['Standard_frame']
frame.location.x=-4;frame.scale=(pair_width,1,pair_height)
bpy.data.objects['Entrance_transom'].location=(-4,0,pair_height)
bpy.data.objects['Concealed_leaf'].location=(6,0,template_height/2);bpy.data.objects['Concealed_leaf'].scale=(template_width,1,template_height)
bpy.data.objects['Security_leaf'].location.x=4;bpy.data.objects['Security_frame'].location.x=4
bpy.data.objects['Grating_leaf'].location=(-6,0,1);bpy.data.objects['Grating_leaf'].scale=(1.25,1,.72)
for i,name in enumerate(['Dungeon_leaf','Lab_leaf','Metal_leaf','Dungeon_reinforced_leaf']):
 bpy.data.objects[name].location=(8+i*2,0,template_height/2);bpy.data.objects[name].scale=(template_width,1,template_height)
scene.world=bpy.data.worlds.new('Door_library_preview');scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.05,.05,.05,1)
cam=bpy.data.objects.new('Library_preview',bpy.data.cameras.new('Library_preview'));scene.collection.objects.link(cam)
cam.location=(3,-18,4);cam.rotation_euler=(Vector((3,0,1.5))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=24;scene.camera=cam
scene.render.engine='CYCLES';scene.cycles.samples=4;scene.view_settings.view_transform='Standard';scene.view_settings.look='None'
scene.render.resolution_x=1200;scene.render.resolution_y=500;scene.render.resolution_percentage=100
scene.render.filepath=str(ROOT/'generated/previews/shared/doors.png')
for screen in bpy.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D':area.spaces.active.region_3d.view_perspective='CAMERA';area.spaces.active.shading.type='MATERIAL'
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'generated/blender/shared/doors/standard_doors_v1.blend'))
bpy.ops.render.render(write_still=True)
# Oblique close-ups make the new mechanical depth reviewable, unlike the
# front-facing library overview. These do not change the saved authoring scene.
for name in ['Security_leaf','Dungeon_leaf','Lab_leaf','Metal_leaf','Dungeon_reinforced_leaf']:
 for obj in col.objects:obj.hide_render=obj.name!=name
 obj=bpy.data.objects[name];bpy.context.view_layer.update()
 points=[obj.matrix_world@Vector(p) for p in obj.bound_box]
 low=Vector([min(p[i] for p in points) for i in range(3)]);high=Vector([max(p[i] for p in points) for i in range(3)]);center=(low+high)/2
 cam.location=center+Vector((3,-7,1.5));cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=(high.z-low.z)*1.25
 scene.render.resolution_x=700;scene.render.resolution_y=850
 scene.render.filepath=str(ROOT/'generated/previews/shared'/f'{name}_relief.png');bpy.ops.render.render(write_still=True)
print('DOOR_KIT_COMPLETE',flush=True)
