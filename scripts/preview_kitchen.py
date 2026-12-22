"""Kitchen and hall doorway from both sides."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_shared.assembly import render_doors

render_doors(['hall', 'kitchen'], [
    ('hall_to_kitchen', (-3.72, 4.8, 1.62), (-3.72, 10, 1.62), 'kitchen'),
    ('kitchen_to_hall', (-3.72, 8.5, 1.62), (-3.72, 4, 1.62), 'hall'),
])
print('KITCHEN_CONNECTION_PREVIEWS_COMPLETE', flush=True)
