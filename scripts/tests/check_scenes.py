"""Read-only Blender checks for editable and baked geometry after a full build."""
import json
import math
import sys
from collections import Counter
from pathlib import Path

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from blender_shared.polygon_lighting import sample_polygon
from room_config import manifest_path
from rooms import ROOT, catalog


def check_polygon_lighting():
    # A corner-only bake misses the highlight. Uniform regions should stay
    # compact, even on a concave outline or the opposite side of the wall.
    peak = Vector((.5, 0, .5))
    for outline, area in [
        ([(0, 0), (2, 0), (0, 2)], 2),
        ([(0, 0), (2, 0), (1.5, 2), (0, 2)], 3.5),
        ([(0, 0), (2, 0), (2, 1), (1, 1), (1, 2), (0, 2)], 3),
    ]:
        corners = [Vector((x, 0, z)) for x, z in outline]
        for points, normal in [(corners, Vector((0, -1, 0))), (corners[::-1], Vector((0, 1, 0)))]:
            for intensity in (.12, .121, .25):
                def light(p):
                    return (.12, intensity if p == peak else .12, .12, 1.)

                vertices, total = set(), 0
                for triangle, colors in sample_polygon(points, normal, .5, light):
                    a, b, c = triangle
                    signed_area = (b - a).cross(c - a).dot(normal) / 2
                    if signed_area <= 0 or colors != [light(p) for p in triangle]:
                        raise ValueError('Sampled triangle changed winding or vertex colors')
                    total += signed_area
                    vertices.update(tuple(p) for p in triangle)
                if not math.isclose(total, area, abs_tol=1e-6) or not set(map(tuple, points)) <= vertices:
                    raise ValueError('Sampled polygon changed its outline')
                if intensity == .25 and tuple(peak) not in vertices:
                    raise ValueError('Missing interior light sample')
                if intensity < .25 and len(vertices) != len(points):
                    raise ValueError('Unnecessary vertices in a uniformly lit polygon')


def check_grid_lighting():
    # One row of cells like a stair tread. The entire original grid is dark,
    # including the corners of the cell containing the highlight.
    points = [Vector((x, y, 0)) for x, y in [(0, 0), (2, 0), (2, .5), (0, .5)]]
    normal = Vector((0, 0, 1))
    center = Vector((.75, .25, 0))
    edge = Vector((.75, .5, 0))
    for mode in ('flat', 'gradient', 'highlight', 'stripes'):
        probes, stats = {}, Counter()

        def light(p):
            key = tuple(p)
            if key in probes:
                raise ValueError('Duplicate lighting probe')
            if mode == 'gradient':
                probes[key] = (.1 + .2 * p.x, .1, .1, 1.)
            else:
                lit = (mode == 'highlight' and p in (center, edge)
                       or mode == 'stripes' and round(p.x * 4) % 2)
                probes[key] = (.1, .8 if lit else .1, .1, 1.)
            return probes[key]

        vertices, area = set(), 0
        for face, colors in sample_polygon(points, normal, .5, light, stats):
            vertices.update(map(tuple, face))
            if colors != [probes[tuple(p)] for p in face]:
                raise ValueError('Adaptive grid changed sampled colors')
            for b, c in zip(face[1:], face[2:]):
                signed = (b - face[0]).cross(c - face[0]).dot(normal) / 2
                if signed <= 0:
                    raise ValueError('Adaptive grid changed winding')
                area += signed
        if not math.isclose(area, 1.) or not set(map(tuple, points)) <= vertices:
            raise ValueError('Adaptive grid changed coverage')
        if not (len(vertices) == stats['retained_vertices'] <= stats['vertex_limit'] == 10):
            raise ValueError('Adaptive grid exceeded its original vertex budget')
        if stats['probes'] != len(probes) or tuple(center) not in probes:
            raise ValueError('Missing cell center or incorrect probe count')
        if mode in ('flat', 'gradient') and len(vertices) != 4:
            raise ValueError('Subdivided a directly interpolable surface')
        if mode == 'flat' and tuple(edge) in probes:
            raise ValueError('Unnecessary extra probes in flat light')
        if mode == 'highlight' and not {tuple(center), tuple(edge)} <= vertices:
            raise ValueError('Missed lighting between grid corners')
        if mode == 'stripes' and len(vertices) != stats['vertex_limit']:
            raise ValueError('Stopped refinement before resolving alternating stripes')

    # The two ladder rails shade opposite ends of a narrow hatch frame.
    # Spending a vertex in the middle can smear one shadow across the opening.
    for axis, (w, h) in enumerate([(2.5, .5), (.5, 2.5)]):
        strip = [Vector((x, y, 0)) for x, y in [(0, 0), (w, 0), (w, h), (0, h)]]

        def rails(p):
            return (.1 if .9 < abs(p[axis] - 1.25) < 1.1 else .8, .1, .1, 1.)

        patches = sample_polygon(strip, normal, .5, rails)
        vertices = {(round(p[axis], 5), p[1 - axis]) for face, _ in patches for p in face}
        if vertices != {(x, y) for x in (0, .25, .5, 2, 2.25, 2.5) for y in (0, .5)}:
            raise ValueError('Hatch shadows spread across the frame')

    # A warped quad must retain its bilinear profile even in flat light.
    points[2].z = .25
    faces = list(sample_polygon(points, normal, .6, lambda p: (.2, .2, .2, 1.)))
    if len(faces) != 4 or not any(Vector((1, .5, .125)) in face for face, _ in faces):
        raise ValueError('Flattened a nonplanar surface')


def check_meshes(path):
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False)
    bpy.context.view_layer.update()
    for mesh in bpy.data.meshes:
        used = {loop.vertex_index for loop in mesh.loops}
        if len(used) != len(mesh.vertices):
            raise ValueError(f'{path.name} / {mesh.name} contains unused vertices')
        if not all(face.area > 0 for face in mesh.polygons):
            raise ValueError(f'{path.name} / {mesh.name} contains a zero-area face')


def check_bake_report(room):
    suffix = room['bake'].get('previewSuffix', 'v1')
    path = manifest_path(room).with_name(f'shading_report_{suffix}.json')
    report = json.loads(path.read_text())
    stats = report['adaptive_sampling']
    if report['cell_size_m'] != room['bake']['cell']:
        raise ValueError(f'{path} uses stale lighting settings')
    if not (0 < stats['faces'] <= report['faces']
            and 3 * stats['faces'] <= stats['retained_vertices'] <= stats['vertex_limit'] <= stats['probes']):
        raise ValueError(f'{path} has invalid adaptive lighting counts')


def polygons(objects):
    vertices, faces, owners = [], [], []
    for obj in objects:
        if obj.type != 'MESH' or obj.hide_render:
            continue
        offset = len(vertices)
        vertices.extend(obj.matrix_world @ v.co for v in obj.data.vertices)
        for face in obj.data.polygons:
            faces.append(tuple(offset + i for i in face.vertices))
            owners.append(obj.name)
    if not faces:
        raise ValueError('Missing collision geometry')
    return vertices, faces, owners


def surface(objects):
    vertices, faces, _ = polygons(objects)
    return BVHTree.FromPolygons(vertices, faces)


def nearby(objects, hinge, points):
    # The entire swing fits inside this box, including protruding hardware.
    radius = max(math.hypot(p.x - hinge.x, p.y - hinge.y) for p in points) + .001
    low = (hinge.x - radius, hinge.y - radius, min(p.z for p in points) - .001)
    high = (hinge.x + radius, hinge.y + radius, max(p.z for p in points) + .001)
    for obj in objects:
        axes = zip(*(obj.matrix_world @ Vector(v) for v in obj.bound_box))
        if all(max(axis) >= a and min(axis) <= b for axis, a, b in zip(axes, low, high)):
            yield obj


def check_swing(door, fixed):
    for leaf in door['leaves']:
        obj, = [o for o in bpy.context.scene.objects if o.get('door_node') == leaf['node']]
        hinge, angle = Vector(leaf['hinge']), leaf['openAngle']
        if not math.isclose(abs(angle), math.pi / 2):
            raise ValueError(f"{door['id']} must retain its full 90 degree swing")
        vertices, faces, _ = polygons([obj])
        other_vertices, other_faces, owners = polygons(nearby(fixed, hinge, vertices))
        # Rotate the smaller mesh. On a detailed relief door it is much faster
        # to hold the leaf still and rotate its surroundings the other way.
        inverse = len(other_faces) < len(faces)
        if inverse:
            vertices, other_vertices = other_vertices, vertices
            faces, other_faces = other_faces, faces
            angle = -angle
        static = BVHTree.FromPolygons(other_vertices, other_faces)
        # Blender saves the open pose. Sweep from closed to open as the browser does.
        relative = [v - hinge for v in vertices]
        for i in range(361):
            rotation = Matrix.Rotation((i / 360 - 1) * angle, 3, 'Z')
            moving = BVHTree.FromPolygons([rotation @ v + hinge for v in relative], faces)
            hits = moving.overlap(static)
            if hits:
                moving_face, static_face = hits[0]
                hit = owners[moving_face if inverse else static_face]
                raise ValueError(f"{door['id']} hits {hit} at {i / 4} degrees")


def check_cutaway(room):
    # The reference camera hides the front wall, including masonry and door headers.
    wall = bpy.data.objects.get('Cutaway_front')
    if wall is None:
        raise ValueError(f"{room['id']} is missing its cutaway wall")
    visible = surface(o for o in bpy.context.scene.objects if o != wall and not o.get('shared_asset'))
    g = room['geometry']
    for i in range(-5, 6):
        x = i * (g['halfWidth'] - g['wallThickness']) / 6
        for z in (.5, 1, 1.5, 2, 2.5, g['height'] - .08):
            point, _, _, _ = visible.ray_cast(Vector((x, -.1, z)), Vector((0, 1, 0)), .4)
            if point is not None:
                raise ValueError(f"{room['id']} reference is obscured by the front wall at {x}, {z}")


def main():
    check_polygon_lighting()
    check_grid_lighting()
    _, rooms = catalog()
    checked = 0
    for room in rooms.values():
        check_bake_report(room)
        check_meshes(ROOT / room['baked'])
        if room['id'] in ('dungeon', 'attic_stairs'):
            check_cutaway(room)
        check_meshes(ROOT / room['source'])
        doors = room['geometry']['doors']
        if doors:
            fixed = [o for o in bpy.context.scene.objects
                     if o.type == 'MESH' and not o.get('door_node')]
            ports = {p['id']: p for p in room['ports']}
            for door in doors:
                port = ports[door['port']]
                if port.get('kind') != 'crawl' and 'Lining_' + port['id'] not in bpy.context.scene.objects:
                    raise ValueError(f"{room['id']} / {port['id']} is missing its lining")
                check_swing(door, fixed)
                checked += len(door['leaves'])
        if room['id'] == 'connected_hall':
            plants = surface(bpy.data.collections['Plants'].objects)
            stairs = surface(bpy.data.collections['Staircase'].objects)
            if stairs.overlap(plants):
                raise ValueError('Hall planter intersects staircase')
    for kit in ['doors/standard_doors_v1.blend', 'ladders/ladder_v1.blend']:
        check_meshes(ROOT / 'generated/blender/shared' / kit)
    print(f'Checked {len(rooms)} rooms, both shared kits and {checked} moving leaves '
          'against their frames and all fixed room geometry.', flush=True)


if __name__ == '__main__':
    main()
