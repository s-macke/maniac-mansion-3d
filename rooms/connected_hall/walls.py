"""Striped entrance and gallery walls with openings taken from the room ports."""
import math

from blender_shared.door_lining import WALL_OVERLAP

THICKNESS = .22


def wall(geo, name, width, origin, rotation, ports=(), *, base=0, height=3.65):
    """Place the finished wall at its inside face, in the final room coordinates."""
    cos, sin = math.cos(rotation), math.sin(rotation)

    def box(part, u, y, z, w, d, h, color):
        position = (origin[0] + u*cos - y*sin, origin[1] + u*sin + y*cos, base + z)
        obj = geo.box(name + '_' + part, position, (w, d, h), color)
        obj.rotation_euler.z = rotation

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
        box('shell', (a+b)/2, THICKNESS/2, height/2, b-a, THICKNESS, height, 'cyan')
    for a, b, top in openings:
        box('header', (a+b)/2, THICKNESS/2, (height+top)/2, b-a, THICKNESS, height-top, 'cyan')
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

    # Downstairs the wood backing continues right to each jamb. Upstairs
    # the artwork uses whole panels with exposed plaster between them.
    if not base:
        for a, b in spans:
            box('panel_backing', (a+b)/2, -.018, .43, b-a, .025, .84, 'brown')
    count = int(width/.85)
    step = width/count
    for i in range(count):
        start = -width/2 + i*step + .03
        end = start + step - .06
        for a, b in spans:
            if base and (start < a+.005 or end > b-.005):
                continue
            l, r = max(start, a+.025), min(end, b-.025)
            w, u = r-l, (l+r)/2
            if w < .35:
                continue
            box('panel_black', u, -.025, .43, w, .07, .84, 'black')
            box('panel_red', u, -.065, .43, w-.035, .025, .8, 'red')
            box('panel_gold', u, -.084, .43, w-.09, .018, .68, 'yellow')
            box('panel_wood', u, -.097, .43, w-.14, .016, .62, 'brown')
            box('panel_inset', u, -.107, .43, w-.27, .013, .44, 'red')
            box('panel_center', u, -.12, .43, w-.32, .016, .39, 'brown')
    for z, h, color in [(.07,.13,'red'), (.84,.07,'black'), (.91,.06,'yellow'),
                        (.97,.06,'brown'), (3.61,.07,'brown')]:
        if z < height:
            for a, b in spans:
                box('trim', (a+b)/2, -.08, z, b-a, .12, h, color)
