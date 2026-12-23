"""Static door jambs and head, from the common threshold into one room."""
import bpy


# How far the lining covers the surrounding wall, above and to either side.
WALL_OVERLAP = .040

# Finish, jamb inset, head inset (metres). The stepped molding needs a
# deeper return than the straight lintel of the landing security frame.
# Raised metalwork needs a wider opening to clear the swinging latch edge.
PROFILES = {
    'wood':      ('brown',    .012, .038),
    'metal':     ('darkgray', .006, .038),
    'concealed': ('black',    .012, .038),
    'security':  ('black',    .012, .004),
}


def line_doorway(geo, port, depth, *, profile='wood', cutaway=False):
    """Run a U-shaped lining through this half of the wall, leaving the floor open.

    The face molding and the swinging leaf are separate. The standard return
    lies within the wooden leaf's 17.5 mm side and 50 mm top clearance.
    """
    if port['state'] != 'open' or profile is None:
        return
    finish, jamb, head = PROFILES[profile]
    x, y, z = port['position']
    nx, ny = port['outward']
    half, height = port['width'] / 2, port['height']

    def section(width, top, d):
        return [(x + ny*u - nx*d, y - nx*u - ny*d, z + h)
                for u, h in [(-width, 0), (-width, top), (width, top), (width, 0)]]

    # Cap the wall 1 mm inside the room. Continue the finish 12 mm past the
    # threshold so the portal texture can sample it even looking straight up.
    # Flare this lip toward the wall to avoid coincident faces in assemblies.
    inner = (half - jamb, height - head)
    outer = (half + WALL_OVERLAP, height + WALL_OVERLAP)
    lip = (inner[0] + .001, inner[1] + .001)
    vertices = (section(*lip, -.012) + section(*inner, .001) + section(*inner, depth)
                + section(*outer, depth) + section(*outer, .001))
    faces = []
    shades = []
    for start, end in [(0, 4), (4, 8), (8, 12), (12, 16), (16, 4)]:
        for i in range(3):
            faces.append((start+i, start+i+1, end+i+1, end+i))
            shades.append(2 if start in (8, 12) else (1 if i == 1 else 0))
    lining = geo.mesh('Lining_' + port['id'], vertices, faces, None)
    if cutaway:
        lining['bake_group'] = 'Cutaway_front'
    # Like the shared door kit, shade each orientation in the same EGA
    # material on both sides. Room-specific lights would reintroduce a seam.
    lining['bake_unlit'] = True
    for label, factor in [('jamb', .68), ('head', .48), ('face', .82)]:
        name = f'Lining_{finish}_{label}'
        mat = bpy.data.materials.get(name)
        if mat is None:
            mat = bpy.data.materials.new(name)
            mat.diffuse_color = (*[c * factor for c in geo.mats[finish].diffuse_color[:3]], 1)
        lining.data.materials.append(mat)
    for poly, shade in zip(lining.data.polygons, shades):
        poly.material_index = shade
