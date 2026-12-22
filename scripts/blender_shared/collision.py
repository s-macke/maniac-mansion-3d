"""Export collision bounds after furniture placement and wall mirroring."""
import bpy


def bounds(points):
    axes = list(zip(*points))
    return {'min': [min(axis) for axis in axes], 'max': [max(axis) for axis in axes]}


def collect_obstacles(config):
    bpy.context.view_layer.update()
    obstacles = config['geometry']['walkObstacles']
    for obj in bpy.context.scene.objects:
        if not obj.get('walk_obstacle'):
            continue
        vertices = [obj.matrix_world @ v.co for v in obj.data.vertices]
        # Clip leaning trunks and rising pipes to their specified walking height.
        if 'walk_top' in obj:
            top = obj['walk_top']
            points = [v for v in vertices if v.z <= top]
            for edge in obj.data.edges:
                a, b = (vertices[i] for i in edge.vertices)
                if min(a.z, b.z) < top < max(a.z, b.z):
                    points.append(a.lerp(b, (top - a.z) / (b.z - a.z)))
            vertices = points
        if vertices:
            obstacles.append({'id': obj.name, **bounds(vertices)})
