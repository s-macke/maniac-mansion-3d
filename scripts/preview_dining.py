"""Kitchen and dining room. Look along the aisle beside the high-backed end chair."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_shared.assembly import render_doors

render_doors(['kitchen', 'dining_room'], [
    ('kitchen_to_dining', (-3.72, 17.6, 1.62), (-3.72, 23, 1.62), 'dining_room'),
    ('dining_to_kitchen', (-2.14, 21.9, 1.62), (-3.72, 19.3, 1.41), 'kitchen'),
])
print('DINING_CONNECTION_PREVIEWS_COMPLETE', flush=True)
