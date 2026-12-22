"""Reusable ladder sections, referenced rather than duplicated in room GLBs."""
import bpy,math
from pathlib import Path
from mathutils import Matrix,Vector
from .collision import bounds
ROOT=Path(__file__).resolve().parents[2]
KIT='generated/models/ladders/ladder_v1.glb'
def register(config,collection):
 ladders=config['geometry'].get('ladders',[])
 if not ladders:return
 config.setdefault('sharedAssetLibraries',{})['ladders']=KIT
 with bpy.data.libraries.load(str(ROOT/'generated/blender/shared/ladders/ladder_v1.blend'),link=False) as (_,data):data.meshes=['Ladder_section']
 mesh=data.meshes[0]
 section=bounds(v.co for v in mesh.vertices)
 step=round(section['max'][2]-section['min'][2],6)
 for ladder in ladders:
  count=round(ladder['height']/step)
  if count<1 or not math.isclose(count*step,ladder['height'],abs_tol=1e-6):
   raise ValueError('Ladder must use whole kit sections: '+ladder['id'])
  base=Matrix.Translation(Vector(ladder['position']))@Matrix.Rotation(ladder['yaw'],4,'Z')
  # Keep the entire run in kit coordinates so rotated rails still have a tight footprint.
  config['geometry']['walkObstacles'].append({
   'id':ladder['id'],'position':ladder['position'],'yaw':ladder['yaw'],
   'min':section['min'],'max':[*section['max'][:2],section['max'][2]+(count-1)*step]})
  for i in range(count):
   matrix=base@Matrix.Translation(Vector((0,0,i*step)));id=f"{ladder['id']}_{i}"
   o=bpy.data.objects.new('Shared_'+id,mesh);collection.objects.link(o);o.matrix_world=matrix;o['shared_asset']='Ladder_section'
   config['geometry']['sharedAssets'].append({'id':id,'asset':'Ladder_section','library':'ladders','matrix':[float(matrix[r][c]) for c in range(4) for r in range(4)]})
 bpy.context.view_layer.update()
