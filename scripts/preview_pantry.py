"""Dining room and pantry. Keep the dining camera in the aisle beside the chair."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_shared.assembly import render_doors

render_doors(['dining_room', 'pantry'], [
    ('dining_to_pantry', (-5.27, 35.95, 1.62), (-3.72, 38.5, 1.41), 'pantry'),
    ('pantry_to_dining', (-3.72, 40.5, 1.62), (-3.72, 35.2, 1.62), 'dining_room'),
])
print('PANTRY_CONNECTION_PREVIEWS_COMPLETE', flush=True)
