"""Shared static cel-light bake, driven by a room's bake configuration.
Run through scripts/rooms.py bake ROOM. No room geometry or destinations live here.
"""
import bpy, math, json, sys
from collections import Counter
from functools import cache
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[2]
config_path=Path(sys.argv[sys.argv.index('--room-config')+1])
sys.path.insert(0,str(ROOT/'scripts'))
from room_config import load_config,manifest_path
from blender_shared.polygon_lighting import sample_polygon
config=load_config(config_path,generated=True);settings=config['bake']
OUT=ROOT/'generated/previews/rooms'/config['id'];OUT.mkdir(parents=True,exist_ok=True)
asset=Path(config['asset']).stem
bpy.ops.wm.open_mainfile(filepath=str(ROOT/config['source']))
bpy.context.preferences.filepaths.save_version=0
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=24
light=Vector(settings['lights'][0]);cell=settings['cell']
names=settings['collections']
objects=[o for name in names for o in bpy.data.collections[name].objects if o.type=='MESH']

# Only a painted surface's backing needs a second tree. Keep the full set of
# casters for the stripes themselves, nearby trim, furniture and other surfaces.
@cache
def shadow_tree(ignored_layer):
    verts, polys = [], []
    for obj in objects:
        if obj.get('bake_unlit') or obj.get('bake_no_shadow') or obj.get('door_node'):
            continue
        if ignored_layer and obj.get('bake_shadow_layer') == ignored_layer:
            continue
        start = len(verts)
        verts.extend(obj.matrix_world @ v.co for v in obj.data.vertices)
        polys.extend(tuple(start + i for i in p.vertices) for p in obj.data.polygons)
    return BVHTree.FromPolygons(verts, polys)

mat=bpy.data.materials.new('Baked_cel_vertex_colors_UNLIT');mat.use_nodes=True
n=mat.node_tree.nodes;n.clear();attr=n.new('ShaderNodeVertexColor');attr.layer_name='Col'
e=n.new('ShaderNodeEmission');out=n.new('ShaderNodeOutputMaterial')
mat.node_tree.links.new(attr.outputs['Color'],e.inputs['Color']);mat.node_tree.links.new(e.outputs[0],out.inputs[0])
mat.diffuse_color=(1,1,1,1)
# Keep front wall and ceiling separate so reference cutaway and interior views remain available.
groups={}
# A small area source gives a soft penumbra. Lighting varies per vertex rather
# than painting one color over each grid cell; textures and geometry stay sharp.
lights=[Vector(v) for v in settings['lights']]
light_groups=[[l]+[l+Vector((math.cos(i*math.tau/8)*.32,math.sin(i*math.tau/8)*.32,0)) for i in range(8)] for l in lights]
light_samples=light_groups[0]
# Optional fixture lights are local, directed cones with a finite range. Legacy
# fill lights keep their existing behavior for rooms without this setting.
practical_lights=[]
for fixture in settings.get('practicalLights',[]):
 center=Vector(fixture['position']);radius=fixture.get('radius',.04)
 samples=[center]+[center+Vector((math.cos(i*math.tau/8)*radius,math.sin(i*math.tau/8)*radius,0)) for i in range(8)]
 practical_lights.append((fixture,center,samples,Vector(fixture.get('direction',[0,0,-1])).normalized()))
def smooth(a,b,x):
 t=max(0,min(1,(x-a)/(b-a)));return t*t*(3-2*t)
def visible_samples(samples,p,origin,bvh):
 visible=0
 for sample in samples:
  toward=sample-p;distance=toward.length;direction=toward.normalized()
  hit=bvh.ray_cast(origin+direction*.002,direction,max(0,distance-.015))[0]
  visible+=hit is None
 return visible
def shade(p,normal,base,bvh,shadow_bias):
 origin=p+normal*shadow_bias
 # The broad lights combine by maximum. Skip a group if even its fully
 # visible contribution cannot improve the light already measured here.
 factor=.43
 for center, samples in zip(lights,light_groups):
  if factor>=1:break
  direction=(center-p).normalized();nd=max(0,normal.dot(direction))
  lit=.56+.20*smooth(.21,.33,nd)+.24*smooth(.62,.74,nd)
  if lit<=factor:continue
  visible=visible_samples(samples,p,origin,bvh)
  factor=max(factor,.43+(lit-.43)*visible/len(samples))
 factor*=settings.get('fillStrength',1.)
 for fixture,center,samples,beam in practical_lights:
  toward=center-p;distance=toward.length
  if distance<.0001 or distance>=fixture['range']:continue
  direction=toward/distance;nd=max(0,normal.dot(direction))
  cone=smooth(math.cos(math.radians(fixture.get('coneAngle',70))),1.,-direction.dot(beam))
  if nd*cone<=0:continue
  visible=visible_samples(samples,p,origin,bvh)/len(samples)
  falloff=(1.-(distance/fixture['range'])**2)**2
  factor+=fixture.get('strength',.75)*nd*cone*falloff*visible
 return tuple(min(1.,c*factor) for c in base[:3])+(1.,)

def emit(group,points,colors):
 vs,fs,cs=groups.setdefault(group,([],[],[]));start=len(vs)
 vs.extend(points);fs.append(tuple(range(start,start+len(points))));cs.extend(colors)
sampling=Counter()
for oi,o in enumerate(objects):
 if o.get('shared_asset'):continue
 bvh=shadow_tree(o.get('bake_ignore_shadow_layer'))
 shadow_bias=o.get('bake_shadow_bias',.008)
 if o.get('bake_group'):group=o['bake_group']
 # Unfurnished shells retain the default wall name, including doorway headers.
 elif o.name.startswith(('Front_inferred','Wall_front')):group='Cutaway_front'
 elif o.name.startswith('Ceiling_') or o.name.startswith('Stairwell_'):group='Cutaway_ceiling'
 else:group=next((name for name in names if o.name in bpy.data.collections[name].objects),'Room')
 for poly in o.data.polygons:
  pts=[o.matrix_world@o.data.vertices[i].co for i in poly.vertices]
  normal=(o.matrix_world.to_3x3().inverted().transposed()@poly.normal).normalized()
  # Opt-in analytic normals keep curved shells smooth after vertex-color baking.
  def shading_normal(p):
   if 'bake_curved_center' not in o:return normal
   center=o['bake_curved_center'];radii=o['bake_curved_radii'];sign=o['bake_curved_sign']
   return Vector([(p[i]-center[i])/(radii[i]*radii[i])*sign if radii[i] else 0 for i in range(3)]).normalized()
  original=o.data.materials[poly.material_index];base=original.diffuse_color
  if o.get('bake_unlit') or not any(base[:3]):
   emit(group,pts,[tuple(base)]*len(pts));continue
  def sample(p):return shade(p,shading_normal(p),base,bvh,shadow_bias)
  for patch,colors in sample_polygon(pts,normal,cell,sample,sampling):
   emit(group,patch,colors)
 if oi%300==0:print('Baking direct shadows',oi,'/',len(objects),flush=True)
# Replace render geometry with a handful of meshes for low browser draw-call overhead.
shared=[o for o in bpy.data.objects if o.get('shared_asset')]
for o in objects:
 if not o.get('shared_asset'):bpy.data.objects.remove(o,do_unlink=True)
baked=bpy.data.collections.new('Baked_cel_room');scene.collection.children.link(baked)
for o in shared:
 for c in list(o.users_collection):c.objects.unlink(o)
 baked.objects.link(o)
for name,(vs,fs,cs) in groups.items():
 me=bpy.data.meshes.new(name);me.from_pydata(vs,[],fs);me.materials.append(mat);me.update()
 col=me.color_attributes.new(name='Col',type='FLOAT_COLOR',domain='POINT')
 for item,value in zip(col.data,cs):item.color=value
 ob=bpy.data.objects.new(name,me);baked.objects.link(ob)
 ob['lighting']='Baked direct light, three lit bands plus shadow; no global illumination'
# All final surfaces use vertex-color emission: Cycles only rasterizes this fixed result.
front=[o for o in baked.objects if o.name=='Cutaway_front']
ceilings=[o for o in baked.objects if o.name=='Cutaway_ceiling']
scene['version']=asset;scene['style']='EGA base colors, baked cel bands and direct cast shadows'
scene['lighting']='Static vertex colors; no real-time lights, GI, or custom browser shader required'
views=settings['views'];suffix=settings.get('previewSuffix','v1')
for cam,name,w,h in views:
 scene.camera=bpy.data.objects[cam]
 for o in front+ceilings:o.hide_render=cam in ('01_Reference','07_Combined')
 scene.render.resolution_x=w;scene.render.resolution_y=h;scene.render.filepath=str(OUT/f'{name}_{suffix}.png')
 bpy.ops.render.render(write_still=True)
for o in front+ceilings:o.hide_render=False
bpy.ops.object.select_all(action='DESELECT')
for o in baked.objects:o.select_set(o.type=='MESH' and not o.get('shared_asset'))
bpy.ops.export_scene.gltf(filepath=str(ROOT/config['asset']),use_selection=True,export_format='GLB',export_cameras=False,export_lights=False)
import sys
sys.path.insert(0,str(ROOT/'scripts'))
from finalize_baked_glb import finalize
finalize(ROOT/config['asset'])
for o in front+ceilings:o.hide_render=settings.get('startupCutaway',False)
cam,name,w,h=views[0];scene.camera=bpy.data.objects[cam]
scene.render.resolution_x=w;scene.render.resolution_y=h;scene.render.filepath=str(OUT/f'{name}_{suffix}.png')
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/config['baked']))
report={'method':'Interpolated vertex lighting with soft direct shadows and softened cel bands; no GI','light_position':list(light),'light_positions':[list(v) for v in lights],'practical_lights':settings.get('practicalLights',[]),'fill_strength':settings.get('fillStrength',1.),'cell_size_m':cell,'shadow_samples':len(light_samples),'render_meshes':sum(o.type=='MESH' and not o.get('shared_asset') for o in baked.objects),'shared_instances':sum(o.type=='MESH' for o in shared),'vertices':sum(len(o.data.vertices) for o in baked.objects if o.type=='MESH' and not o.get('shared_asset')),'faces':sum(len(o.data.polygons) for o in baked.objects if o.type=='MESH' and not o.get('shared_asset')),'browser_requirements':'Standard glTF COLOR_0 and KHR_materials_unlit; no lights or custom shaders'}
report['adaptive_sampling']=sampling
(manifest_path(config).parent/f'shading_report_{suffix}.json').write_text(json.dumps(report,indent=2)+'\n')
print('ROOM_BAKE_COMPLETE',json.dumps(report),flush=True)
