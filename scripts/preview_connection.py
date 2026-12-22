"""Open doorway views of the entrance and its two neighbors."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_shared.assembly import render_doors

render_doors(['hall', 'living_room', 'front_exterior'], [
    ('hall_to_living', (4.6, 3.15, 1.62), (10, 3.15, 1.62), 'living_room'),
    ('living_to_hall', (8.4, 3.15, 1.62), (1, 3.15, 1.62), 'hall'),
    ('exterior_approach', (-21.4, 2.35, .42), (-6.4, 2.35, 5.5), 'front_exterior'),
    ('exterior_front_door', (-9.8, 2.35, 1.1), (-3.5, 2.35, 1.62), 'hall'),
    ('hall_to_exterior', (-4.5, 2.35, 1.62), (-14, 2.35, .2), 'front_exterior'),
], pattern='{name}.png', size=(1280, 800), samples=16, lens=24, open_only=True)
print('CONNECTION_PREVIEWS_COMPLETE', flush=True)
