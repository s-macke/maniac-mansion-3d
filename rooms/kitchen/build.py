"""Room 007: independent colors, cameras and door ownership for the shared shell helpers."""
import bpy,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'scripts'))
sys.path.insert(0,str(OUT))
from room_config import load_config,save_generated
from blender_shared import shell
from blender_shared.layout_shell import PALETTE
from interior import furnish
from blender_shared.collision import collect_obstacles
config=load_config(OUT/'room.json',prepare=True);g=config['geometry']
ports={p['id']:p for p in config['ports']}
scene,collections,geo=shell.setup(PALETTE)
shell.build_shell(geo,g,'kitchen',floor='blue',back='lightblue',wall='blue',trim='brown')
shell.side_door(config,geo,ports['hall_door'],wall='blue',trim='brown')
shell.side_door(config,geo,ports['dining_door'],wall='blue',trim='brown',hinge='left',node='Door_dining',label='Dining room door')
furnish(geo,ROOT)
from blender_shared.opposite_walls import apply as opposite_walls
opposite_walls(geo,config)
collect_obstacles(config)
shell.reference(ROOT,config,collections,'007')
geo.active='Cameras'
geo.camera('01_Reference',(0,-9,3.4),(0,3,1.4),lens=27)
geo.camera('02_Inside',(-4.5,1.25,1.62),(5,3.15,1.5),lens=22)
geo.camera('03_Reverse',(4.5,3.8,1.62),(-6.4,2.9,1.5),lens=22)
scene.camera=bpy.data.objects['02_Inside'];scene['room_id']='007';scene['version']=Path(config['source']).stem;scene['scope']='Furnished interior based on original artwork, with shared interactive doors.'
scene.render.resolution_x=1000;scene.render.resolution_y=650
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/config['source']))
print('KITCHEN_SOURCE_COMPLETE',flush=True)

save_generated(config)
