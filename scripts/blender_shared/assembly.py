"""Render doorway checks using only the room spaces visible from each camera."""
import json
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

from room_config import load_config

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'generated/previews/assembly'


def load_rooms(scene, rooms):
    layout = json.loads((ROOT / 'house/layout.json').read_text())
    # Keep doors to omitted spaces closed, even in the open-door view.
    paired = set()
    for link in layout['connections']:
        ends = [link['a'], link['b']]
        if all(end['instance'] in rooms for end in ends):
            paired.update((end['instance'], end['port']) for end in ends)

    owners, hinges = {}, []
    for room in layout['rooms']:
        key = room['id']
        if key not in rooms:
            continue
        config = load_config(ROOT / room['definition'], generated=True)
        with bpy.data.libraries.load(str(ROOT / config['baked']), link=False) as (_, data):
            data.collections = ['Baked_cel_room']
        collection = data.collections[0]
        scene.collection.children.link(collection)
        bpy.context.view_layer.update()
        placement = Matrix.Translation(Vector(room['position'])) @ Matrix.Rotation(room['yaw'], 4, 'Z')
        for door in config['geometry'].get('doors', []):
            for leaf in door['leaves']:
                # Blender can rename pivots when two rooms use the same node name.
                pivots = {obj.parent for obj in collection.all_objects
                          if obj.get('door_node') == leaf['node'] and obj.parent}
                if len(pivots) != 1:
                    raise ValueError(f"{key} needs one pivot for {leaf['node']}")
                pivot = pivots.pop()
                hinges.append((pivot, placement @ pivot.matrix_world,
                               leaf['openAngle'], (key, door['port']) in paired))
        for obj in collection.objects:
            owners[obj] = key
            if not obj.parent:
                obj.matrix_world = placement @ obj.matrix_world
            obj.hide_render = False
    if set(owners.values()) != set(rooms):
        raise ValueError(f'Missing preview room in {rooms}')
    return hinges, owners


def check_view(scene, name, owners, destination, opened):
    """Catch cameras embedded in props and views obscured by an overlapping room."""
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    camera = scene.camera.matrix_world
    visible_leaf = False
    seen = set()
    for x in (-.14, 0, .14):
        for y in (-.14, 0, .14):
            direction = camera.to_3x3() @ Vector((x, y, -1))
            hit, point, _, _, obj, _ = scene.ray_cast(depsgraph, camera.translation, direction.normalized())
            if not hit:
                continue
            if (point - camera.translation).length < .5:
                raise ValueError(f'{name} camera is too close to {owners[obj]} / {obj.name}')
            if obj.get('door_node'):
                visible_leaf = True
            else:
                seen.add(owners[obj])
    if destination:
        if opened and destination not in seen:
            raise ValueError(f'{name} must show {destination}, saw {sorted(seen)}')
        if not opened and not visible_leaf:
            raise ValueError(f'{name} must show the closed door')


def render_doors(rooms, views, *, pattern='{name}_{state}_shared_v1.png',
                 size=(1000, 650), samples=12, lens=22, open_only=False):
    """Each view gives its filename stem, eye, aim and optional room visible through the door."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    hinges, owners = load_rooms(scene, rooms)
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = samples
    scene.cycles.use_denoising = False
    scene.world = bpy.data.worlds.new('Night')
    scene.world.use_nodes = True
    scene.world.node_tree.nodes['Background'].inputs[0].default_value = (0, 0, 0, 1)
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'None'
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.resolution_percentage = 100
    camera = bpy.data.objects.new('Connection', bpy.data.cameras.new('Connection'))
    scene.collection.objects.link(camera)
    camera.data.lens = lens
    scene.camera = camera
    OUT.mkdir(parents=True, exist_ok=True)
    for state in (['open'] if open_only else ['closed', 'open']):
        for pivot, rest, angle, connected in hinges:
            opened = connected and state == 'open'
            pivot.matrix_world = rest if opened else rest @ Matrix.Rotation(-angle, 4, 'Z')
        for name, eye, target, destination in views:
            camera.location = eye
            camera.rotation_euler = (Vector(target) - camera.location).to_track_quat('-Z', 'Y').to_euler()
            filename = pattern.format(name=name, state=state)
            check_view(scene, filename, owners, destination, state == 'open')
            scene.render.filepath = str(OUT / filename)
            bpy.ops.render.render(write_still=True)
