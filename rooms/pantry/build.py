"""Room 036: independent colors, cameras and door ownership for the shared shell helpers."""
import bpy,sys,math
from pathlib import Path
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'scripts'))
sys.path.insert(0,str(OUT))
from interior import furnish
from blender_shared.layout_shell import PALETTE
from room_config import load_config,save_generated
from blender_shared import shell
from blender_shared.door_assets import port_matrix,register_static,register_hinged
from blender_shared.door_lining import line_doorway
config=load_config(OUT/'room.json',prepare=True);g=config['geometry']
ports={p['id']:p for p in config['ports']}
scene,collections,geo=shell.setup(PALETTE)
pool=ports['pool_door'];T=g['wallThickness']
shell.build_shell(geo,g,'pantry',floor='darkgray',back='gray',wall='gray',trim='darkgray',
                  closed_right=True,back_port=pool)
shell.side_door(config,geo,ports['dining_door'],wall='gray',trim='darkgray')
line_doorway(geo,pool,T+.002,profile='metal')

# The blue posts sit against the wall. Their kit origin is 7 cm behind
# their centers. The white rails project another 10.5 cm from the panel.
base=port_matrix(pool)
post_depth=T+.032
panel_depth=post_depth+.03+.105+.004
frame=base @ Matrix.Translation((0,.07-post_depth,0))
panel=base @ Matrix.Translation((0,-panel_depth,.004))
hinge=panel @ Vector((-pool['width']/2,0,0))
register_static(config,'Pool_frame',frame,collections['Doors'])
register_hinged(config,'Pool_leaf',panel,hinge,-math.pi/2,collections['Doors'],
                port=pool['id'],node='Door_pool',label='Pool door')
furnish(geo,ROOT)
from blender_shared.opposite_walls import apply as opposite_walls
opposite_walls(geo,config)
shell.reference(ROOT,config,collections,'036')
geo.active='Cameras'
geo.camera('01_Reference',(0,-8,3.4),(0,3,1.4),lens=27)
geo.camera('02_Inside',(-1.9,1.1,1.62),(-.1,5.4,1.5),lens=22)
geo.camera('03_Reverse',(1.8,4.4,1.62),(-3.2,2.9,1.5),lens=22)
scene.camera=bpy.data.objects['02_Inside'];scene['room_id']='036';scene['version']=Path(config['source']).stem;scene['scope']='Stocked pantry shelf, exposed brick and plaster cracks; shared doors remain operable.'
scene.render.resolution_x=1000;scene.render.resolution_y=650
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/config['source']))
print('PANTRY_SOURCE_COMPLETE',flush=True)

save_generated(config)
