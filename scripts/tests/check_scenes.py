"""Read-only Blender checks for editable and baked geometry after a full build."""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rooms import ROOT, catalog


def check_meshes(path):
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False)
    bpy.context.view_layer.update()
    for mesh in bpy.data.meshes:
        used = {loop.vertex_index for loop in mesh.loops}
        if len(used) != len(mesh.vertices):
            raise ValueError(f'{path.name} / {mesh.name} contains unused vertices')
        if not all(face.area > 0 for face in mesh.polygons):
            raise ValueError(f'{path.name} / {mesh.name} contains a zero-area face')


def surface(objects):
    vertices, faces, owners = [], [], []
    for obj in objects:
        if obj.type != 'MESH' or obj.get('shared_asset') or obj.get('door_node'):
            continue
        offset = len(vertices)
        vertices.extend(obj.matrix_world @ v.co for v in obj.data.vertices)
        for face in obj.data.polygons:
            faces.append(tuple(offset + i for i in face.vertices))
            owners.append(obj.name)
    if not faces:
        raise ValueError('Missing collision geometry')
    return BVHTree.FromPolygons(vertices, faces), owners


def check_swing(room, door_id, obstacle):
    door = next(d for d in room['geometry']['doors'] if d['id'] == door_id)
    static, owners = obstacle
    for leaf in door['leaves']:
        obj, = [o for o in bpy.context.scene.objects if o.get('door_node') == leaf['node']]
        hinge = Vector(leaf['hinge'])
        vertices = [obj.matrix_world @ v.co - hinge for v in obj.data.vertices]
        faces = [tuple(face.vertices) for face in obj.data.polygons]
        if not math.isclose(abs(leaf['openAngle']), math.pi / 2):
            raise ValueError(f'{door_id} must retain its full 90 degree swing')
        # Blender stores the open pose. Sample the same hinge rotation as the browser.
        for i in range(361):
            rotation = Matrix.Rotation((i / 360 - 1) * leaf['openAngle'], 3, 'Z')
            moving = BVHTree.FromPolygons([rotation @ v + hinge for v in vertices], faces)
            hits = moving.overlap(static)
            if hits:
                raise ValueError(f'{door_id} hits {owners[hits[0][1]]} at {i / 4} degrees')


def check_cutaway(room):
    # The reference camera hides the front wall, including masonry and door headers.
    wall = bpy.data.objects.get('Cutaway_front')
    if wall is None:
        raise ValueError(f"{room['id']} is missing its cutaway wall")
    visible, _ = surface(o for o in bpy.context.scene.objects if o != wall)
    g = room['geometry']
    for i in range(-5, 6):
        x = i * (g['halfWidth'] - g['wallThickness']) / 6
        for z in (.5, 1, 1.5, 2, 2.5, g['height'] - .08):
            point, _, _, _ = visible.ray_cast(Vector((x, -.1, z)), Vector((0, 1, 0)), .4)
            if point is not None:
                raise ValueError(f"{room['id']} reference is obscured by the front wall at {x}, {z}")


def main():
    _, rooms = catalog()
    for room in rooms.values():
        check_meshes(ROOT / room['baked'])
        if room['id'] in ('dungeon', 'attic_stairs'):
            check_cutaway(room)
        check_meshes(ROOT / room['source'])
        if room['id'] == 'connected_hall':
            plants = surface(bpy.data.collections['Plants'].objects)
            stairs, _ = surface(bpy.data.collections['Staircase'].objects)
            if stairs.overlap(plants[0]):
                raise ValueError('Hall planter intersects staircase')
            check_swing(room, 'cellar_door', plants)
        if room['id'] == 'dungeon':
            remains = surface(o for o in bpy.context.scene.objects
                              if o.name.startswith(('Leg_bones', 'Foot_toe')))
            check_swing(room, 'lab_door', remains)
        if room['id'] == 'windowed_hall':
            fixed = surface(obj for name in room['bake']['collections']
                            for obj in bpy.data.collections[name].objects)
            check_swing(room, 'higher_floor', fixed)
            check_swing(room, 'photo_door', fixed)
    for kit in ['doors/standard_doors_v1.blend', 'ladders/ladder_v1.blend']:
        check_meshes(ROOT / 'generated/blender/shared' / kit)
    print(f'Checked {len(rooms)} rooms, both shared kits and four door swings.', flush=True)


if __name__ == '__main__':
    main()
