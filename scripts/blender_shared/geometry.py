"""Shared EGA geometry helpers. Each builder owns its materials and collections."""
import bpy, math
from mathutils import Vector

def linear(v):
 v=v/255
 return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4

class Geometry:

    def __init__(self, collections, materials):
        self.collections = collections
        self.mats = materials
        self.active = "Architecture"

    def put(self, obj, name, mat):
        obj.name = name
        for c in list(obj.users_collection):
            c.objects.unlink(obj)
        self.collections[self.active].objects.link(obj)
        if mat:
            obj.data.materials.append(self.mats[mat] if isinstance(mat, str) else mat)
        return obj

    def box(self, name, loc, size, mat):
        w, d, h = [v / 2 for v in size]
        verts = [(x, y, z) for z in [-h, h] for y in [-d, d] for x in [-w, w]]
        o = self.mesh(name, verts, [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)], mat)
        o.location = loc
        return o

    def mesh(self, name, verts, faces, mat):
        me = bpy.data.meshes.new(name)
        me.from_pydata(verts, [], faces)
        me.update()
        o = bpy.data.objects.new(name, me)
        self.collections[self.active].objects.link(o)
        if mat:
            me.materials.append(self.mats[mat] if isinstance(mat, str) else mat)
        return o

    def mesh_subset(self, name, verts, faces, mat):
        """Build one material's faces from a larger shared vertex list."""
        used = sorted({i for face in faces for i in face})
        remap = {i: j for j, i in enumerate(used)}
        return self.mesh(name, [verts[i] for i in used],
                         [tuple(remap[i] for i in face) for face in faces], mat)

    def revolve(self, name, x, y, profile, mat, segments=32):
        """Join (x radius, y radius, z) rings, using a triangle fan at each pole."""
        verts, faces = [], []
        previous = None
        for rx, ry, z in profile:
            start = len(verts)
            if rx == ry == 0:
                verts.append((x, y, z))
                ring = [start] * segments
            else:
                for i in range(segments):
                    angle = i * math.tau / segments
                    verts.append((x + rx * math.cos(angle), y + ry * math.sin(angle), z))
                ring = list(range(start, start + segments))
            if previous is not None:
                for i in range(segments):
                    j = (i + 1) % segments
                    face = (previous[i], previous[j], ring[j], ring[i])
                    faces.append(tuple(dict.fromkeys(face)))
            previous = ring
        return self.mesh(name, verts, faces, mat)

    def beam(self, name, a, b, width, mat):
        a, b = (Vector(a), Vector(b))
        o = self.box(name, (a + b) / 2, (width, width, (b - a).length), mat)
        o.rotation_euler = (b - a).to_track_quat('Z', 'Y').to_euler()
        return o

    def cyl(self, name, loc, radius, depth, mat, vertices=12):
        verts = [(loc[0] + radius * math.cos(i * math.tau / vertices), loc[1] + radius * math.sin(i * math.tau / vertices), loc[2] + z) for z in [-depth / 2, depth / 2] for i in range(vertices)]
        faces = [tuple(reversed(range(vertices))), tuple(range(vertices, 2 * vertices))] + [(i, (i + 1) % vertices, (i + 1) % vertices + vertices, i + vertices) for i in range(vertices)]
        return self.mesh(name, verts, faces, mat)

    def sphere(self, name, loc, scale, mat):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=1, location=loc)
        o = self.put(bpy.context.object, name, mat)
        o.scale = scale
        return o

    def camera(self, name, loc, target, lens=26, ortho=None):
        bpy.ops.object.camera_add(location=loc)
        o = self.put(bpy.context.object, name, None)
        o.rotation_euler = (Vector(target) - o.location).to_track_quat('-Z', 'Y').to_euler()
        o.data.lens = lens
        o.data.clip_start = 0.05
        o.data.clip_end = 150
        if ortho:
            o.data.type = 'ORTHO'
            o.data.ortho_scale = ortho
        return o
