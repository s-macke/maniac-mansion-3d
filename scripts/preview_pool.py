"""Pantry and pool door from both sides."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_shared.assembly import render_doors

render_doors(['pantry', 'pool'], [
    ('pantry_to_pool', (-4.5, 40.9, 1.62), (-10, 40.9, 1.62), 'pool'),
    ('pool_to_pantry', (-8.4, 40.9, 1.62), (-4, 40.9, 1.62), 'pantry'),
])
print('POOL_CONNECTION_PREVIEWS_COMPLETE', flush=True)
