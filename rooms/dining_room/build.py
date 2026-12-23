"""Room 037: independent colors, cameras and door ownership for the shared shell helpers."""
import bpy,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'scripts'))
sys.path.insert(0,str(OUT))
from room_config import load_config,save_generated
from blender_shared import shell
from blender_shared.layout_shell import PALETTE
from interior import furnish
config=load_config(OUT/'room.json',prepare=True);g=config['geometry']
ports={p['id']:p for p in config['ports']}
scene,collections,geo=shell.setup(PALETTE)
shell.build_shell(geo,g,'dining_room',floor='pink',back='red',wall='red',trim='brown')
shell.side_door(config,geo,ports['kitchen_door'],wall='red',trim='brown')
shell.side_door(config,geo,ports['pantry_door'],wall='red',trim='brown',hinge='right',node='Door_pantry',label='Pantry door')
furnish(geo,ROOT)
from blender_shared.opposite_walls import apply as opposite_walls
opposite_walls(geo,config)
shell.reference(ROOT,config,collections,'037')
geo.active='Cameras'
geo.camera('01_Reference',(0,-14,4.2),(0,3,1.4),lens=27)
geo.camera('02_Inside',(-7.5,1.25,1.62),(8.5,3.15,1.5),lens=22)
geo.camera('03_Reverse',(7.5,3.8,1.62),(-9.6,2.9,1.5),lens=22)
scene.camera=bpy.data.objects['02_Inside'];scene['room_id']='037';scene['version']=Path(config['source']).stem;scene['scope']='Furnished interior based on original artwork, with shared interactive doors.'
scene.render.resolution_x=1000;scene.render.resolution_y=650
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/config['source']))
print('DINING_ROOM_SOURCE_COMPLETE',flush=True)

save_generated(config)
