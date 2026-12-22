"""Closed and open front and living room doors."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_shared.assembly import render_doors

render_doors(['hall', 'living_room', 'front_exterior'], [
    ('door_living', (8.2, 3.15, 1.62), (5.9, 3.15, 1.62), 'hall'),
    ('door_front', (-8.5, 2.35, 1.62), (-5.9, 2.35, 1.62), 'hall'),
], size=(800, 600), samples=8)
print('DOOR_PREVIEWS_COMPLETE', flush=True)
