"""Striped entrance and gallery walls with openings taken from the room ports."""
import math

from blender_shared.door_lining import WALL_OVERLAP

THICKNESS = .18
REAR_THICKNESS = .22  # Lower rear wall fits the clock, sconces and gallery soffit.


def wall(geo, name, width, origin, rotation, ports=(), *, base=0, height=3.65,
         thickness=THICKNESS, trim_gap=0):
    """Place the finished wall at its inside face, in the final room coordinates."""
    cos, sin = math.cos(rotation), math.sin(rotation)

    def box(part, u, y, z, w, d, h, color):
        position = (origin[0] + u*cos - y*sin, origin[1] + u*sin + y*cos, base + z)
        obj = geo.box(name + '_' + part, position, (w, d, h), color)
        obj.rotation_euler.z = rotation
        if part in ('stripe', 'stripe_ink'):
            obj['bake_shadow_layer'] = 'wallpaper'
        elif part in ('shell', 'header'):
            obj['bake_ignore_shadow_layer'] = 'wallpaper'

    openings = []
    for port in ports:
        if port['state'] != 'open':
            continue
        x, y, _ = port['position']
        u = (x - origin[0])*cos + (y - origin[1])*sin
        openings.append((u - port['width']/2, u + port['width']/2, port['height']))
    openings.sort()
    left = [-width/2] + [b for a, b, h in openings]
    right = [a for a, b, h in openings] + [width/2]
    spans = [(a, b) for a, b in zip(left, right) if b > a]
    for a, b in spans:
        box('shell', (a+b)/2, thickness/2, height/2, b-a, thickness, height, 'cyan')
    for a, b, top in openings:
        box('header', (a+b)/2, thickness/2, (height+top)/2, b-a, thickness, height-top, 'cyan')
        if base:
            box('crown_above_door', (a+b)/2, -.08, 3.61, b-a, .12, .07, 'brown')

    # Stop both the aqua stripe and its black edge under the top of
    # the lining. At the flush landing door, extending them to the bare
    # opening lets the portal sample the stripe ends through the lintel.
    trim_top = WALL_OVERLAP - .001
    for i in range(int(width/.12)):
        u = -width/2 + (i+.5)*.12
        bottom = max((h + trim_top for a, b, h in openings
                      if u-.036-.017/2 < b and u+.045/2 > a), default=.92)
        if bottom < height:
            z = (bottom+height)/2
            box('stripe', u, -.007, z, .045, .016, height-bottom, 'aqua')
            box('stripe_ink', u-.036, -.009, z, .017, .02, height-bottom, 'black')

    # Keep the backing up to the jamb, behind the black and gold molding.
    # Raised panels and rails stop at the casing so the leaf can open fully.
    if not base:
        backing = -.006 if trim_gap else -.018
        for a, b in spans:
            box('panel_backing', (a+b)/2, backing, .43, b-a, .025, .84, 'brown')
    trim_spans = [(a + (trim_gap if a > -width/2 else 0),
                   b - (trim_gap if b < width/2 else 0)) for a, b in spans]
    count = int(width/.85)
    step = width/count
    for i in range(count):
        start = -width/2 + i*step + .03
        end = start + step - .06
        for a, b in trim_spans:
            if base and (start < a+.005 or end > b-.005):
                continue
            l, r = max(start, a+.025), min(end, b-.025)
            w, u = r-l, (l+r)/2
            if w < (.20 if trim_gap else .35):
                continue
            # Keep all six layers on the two narrow panels beside the front doors.
            scale = min(1, w / .35)
            box('panel_black', u, -.025, .43, w, .07, .84, 'black')
            box('panel_red', u, -.065, .43, w-.035*scale, .025, .8, 'red')
            box('panel_gold', u, -.084, .43, w-.09*scale, .018, .68, 'yellow')
            box('panel_wood', u, -.097, .43, w-.14*scale, .016, .62, 'brown')
            box('panel_inset', u, -.107, .43, w-.27*scale, .013, .44, 'red')
            box('panel_center', u, -.12, .43, w-.32*scale, .016, .39, 'brown')
    for z, h, color in [(.07,.13,'red'), (.84,.07,'black'), (.91,.06,'yellow'),
                        (.97,.06,'brown'), (3.61,.07,'brown')]:
        if z < height:
            for a, b in (trim_spans if z < 1 else spans):
                box('trim', (a+b)/2, -.08, z, b-a, .12, h, color)
