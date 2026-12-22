"""Show the landing separately from the overlapping exterior and living room."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_shared.assembly import render_doors

pattern = '{name}_{state}_v1.png'
render_doors(['hall', 'plant_room', 'music_room', 'security_hall', 'medical_room', 'arcade'], [
    ('landing', (-3.8, 7, 4.98), (.2, 9.75, 4.95), None),
    ('plant_door', (-4.8, 8.5, 4.98), (-9.6, 8.5, 4.98), 'plant_room'),
    ('music_door', (4.8, 8.5, 4.98), (10.4, 8.5, 4.98), 'music_room'),
    ('security_door', (.2, 8.2, 4.98), (.2, 13, 4.98), 'security_hall'),
    ('security_rooms', (-4.5, 11, 4.98), (2, 15.3, 4.98), None),
], pattern=pattern, samples=8)
render_doors(['living_room', 'library'], [
    ('library_door', (17.6, 3.15, 1.62), (24, 3.15, 1.62), 'library'),
], pattern=pattern, samples=8)
print('FIRST_FLOOR_PREVIEWS_COMPLETE', flush=True)
