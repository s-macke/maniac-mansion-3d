"""Place reusable doors from authored openings in Blender coordinates."""
import math
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

from .collision import bounds
from .door_lining import line_doorway

ROOT = Path(__file__).resolve().parents[2]
KIT = 'generated/models/doors/standard_doors_v1.glb'
LIBRARY = ROOT / 'generated/blender/shared/doors/standard_doors_v1.blend'


def _instance(config, asset, matrix, collection, instance_id, pivot=None):
    """Use one kit mesh per design in the room and record its local transform."""
    mesh = bpy.data.meshes.get(asset)
    if mesh is None:
        with bpy.data.libraries.load(str(LIBRARY), link=False) as (_, data):
            data.meshes = [asset]
        mesh = data.meshes[0]
    obj = bpy.data.objects.new('Shared_' + instance_id, mesh)
    collection.objects.link(obj)
    obj['shared_asset'] = asset
    entry = {'id': instance_id, 'asset': asset,
             'matrix': [v for column in matrix.col for v in column]}
    if pivot:
        obj.parent = pivot
        obj['door_node'] = entry['doorNode'] = pivot.name
    obj.matrix_local = matrix
    config['sharedAssetLibrary'] = KIT
    config['geometry']['sharedAssets'].append(entry)
    return mesh


def register_static(config, asset, matrix, collection, *, instance_id=None):
    _instance(config, asset, matrix, collection, instance_id or asset)


def register_hinged(config, asset, closed_matrix, hinge, angle, collection, *,
                    port, node, label, door_id=None, instance_id=None):
    """Blender shows the open pose. The browser starts every door closed."""
    doors = config['geometry']['doors']
    key = door_id or port
    door = next((d for d in doors if d['id'] == key), None)
    if door is None:
        door = {'id': key, 'label': label, 'port': port, 'initialOpen': False, 'leaves': []}
        doors.append(door)
    hinge = Vector(hinge)
    pivot = bpy.data.objects.new(node, None)
    collection.objects.link(pivot)
    pivot.location = hinge
    pivot['shared_asset'] = 'pivot'
    local = Matrix.Rotation(angle, 4, 'Z') @ Matrix.Translation(-hinge) @ closed_matrix
    mesh = _instance(config, asset, local, collection, instance_id or asset, pivot)
    opened = Matrix.Translation(hinge) @ local
    door['leaves'].append({'node': node, 'hinge': list(hinge), 'openAngle': angle,
                           **bounds(opened @ v.co for v in mesh.vertices)})


def port_matrix(port):
    """Local X goes right as seen from this room, positive Y points out."""
    nx, ny = port['outward']
    return Matrix.Translation(port['position']) @ Matrix.Rotation(math.atan2(-nx, ny), 4, 'Z')


def leaf_size(width, height, count=1):
    """Reserve 17.5 mm at each outer jamb and 50 mm above and below the panels."""
    return (width - .035) / count, height - .10


def doorway(config, geo, port, wall_depth, *, hinge=None, frame=True, lining='wood',
            asset='Standard_leaf', surface=False, leaf_depth=None, hinge_offset=None,
            cutaway=False, node=None, label=None, door_id=None):
    """Build one side of a doorway. Only the owner specifies a hinge.

    Depths run from the threshold into this room. A surface-mounted casing
    sits on the room face of the wall. A recessed casing sits at the opening.
    The pivot can stand farther into the room to clear projecting wall trim.
    """
    key = port['id']
    width, height = port['width'], port['height']
    base = port_matrix(port)
    collection = geo.collections.get('Doors', geo.collections['Architecture'])
    mount = wall_depth if surface else 0
    if frame:
        casing = base @ Matrix.Translation((0, -mount, 0)) @ Matrix.Diagonal((width, 1, height, 1))
        register_static(config, 'Standard_frame', casing, collection, instance_id=key + '_frame')
    # The outermost strip of the stepped casing projects 154.5 mm.
    depth = max(wall_depth, mount + .1545 if frame else 0)
    line_doorway(geo, port, depth + .002, profile=lining, cutaway=cutaway)
    if hinge is None:
        return

    sides = {'left': (-1,), 'right': (1,), 'double': (-1, 1)}[hinge]
    if leaf_depth is None:
        leaf_depth = wall_depth + (.18 if surface else 0)
    if hinge_offset is None:
        hinge_offset = 0 if surface or len(sides) == 2 else .022
    span, leaf_height = leaf_size(width, height, len(sides))
    for index, side in enumerate(sides):
        suffix = '_' + str(index) if len(sides) == 2 else ''
        center = side * span / 2 if len(sides) == 2 else 0
        closed = (base @ Matrix.Translation((center, -leaf_depth, height / 2))
                  @ Matrix.Diagonal((side * span, 1, leaf_height, 1)))
        instance = key + '_leaf' + suffix
        pivot = base @ Vector((side * width / 2, -leaf_depth - hinge_offset, 0))
        register_hinged(config, asset, closed, pivot, side * math.pi / 2, collection,
                        port=key, node=(node or 'Door_' + key) + suffix, door_id=door_id,
                        label=label or key.replace('_', ' ').capitalize(), instance_id=instance)
