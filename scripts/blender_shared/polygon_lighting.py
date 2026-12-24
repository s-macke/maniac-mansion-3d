"""Bake selected planar faces at the room's existing light sample spacing."""
import math

from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt


def _interior(x, y, outline, clearance):
    """Even-odd containment, leaving room for samples along the outline."""
    inside = False
    for i, (ax, ay) in enumerate(outline):
        bx, by = outline[i - 1]
        dx, dy = bx - ax, by - ay
        length_squared = dx * dx + dy * dy
        if not length_squared:
            raise ValueError('Repeated corner in sampled polygon')
        t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / length_squared))
        if math.hypot(ax + t * dx - x, ay + t * dy - y) < clearance:
            return False
        if (ay > y) != (by > y) and x < ax + (y - ay) * dx / dy:
            inside = not inside
    return inside


def _candidates(points, normal, cell):
    # Project onto an orthonormal basis so the spacing stays in world metres.
    origin = points[0]
    if any(abs((p - origin).dot(normal)) > .0001 for p in points):
        raise ValueError('Lighting samples require a planar polygon')
    axis = min(range(3), key=lambda i: abs(normal[i]))
    u = Vector((0, 0, 0))
    u[axis] = 1
    u = (u - normal * normal.dot(u)).normalized()
    v = normal.cross(u).normalized()

    def project(p):
        return (p - origin).dot(u), (p - origin).dot(v)

    # Boundary samples come first, in winding order. Keep the exact corners.
    samples, corners = [], []
    for i, p in enumerate(points):
        corners.append(len(samples))
        q = points[(i + 1) % len(points)]
        steps = math.ceil((p - q).length / cell)
        samples.append(p)
        samples.extend(p.lerp(q, j / steps) for j in range(1, steps))
    boundary = len(samples)
    coords = [project(p) for p in samples]
    outline = [coords[i] for i in corners]
    (x0, x1), (y0, y1) = [(min(values), max(values)) for values in zip(*outline)]
    nx, ny = math.ceil((x1 - x0) / cell), math.ceil((y1 - y0) / cell)
    for j in range(1, ny):
        y = y0 + (y1 - y0) * j / ny
        for i in range(1, nx):
            x = x0 + (x1 - x0) * i / nx
            if _interior(x, y, outline, cell * .2):
                samples.append(origin + u * x + v * y)
                coords.append((x, y))
    return samples, coords, corners, boundary


def _triangulate(coords, selected, boundary):
    # Constrain the outline, including concave edges. Blender can reorder
    # vertices, so recover the original 3D samples by their input indices.
    order = sorted(selected)
    ring = [i for i, index in enumerate(order) if index < boundary]
    vertices, _, faces, origins, _, _ = delaunay_2d_cdt(
        [Vector(coords[i]) for i in order], [], [ring], 1, .000002)
    if len(vertices) != len(order) or any(len(ids) != 1 for ids in origins):
        raise ValueError('Lighting triangulation merged or split samples')
    indices = [order[ids[0]] for ids in origins]
    if len(faces) != 2 * len(order) - len(ring) - 2:
        raise ValueError('Incomplete lighting triangulation')
    return [tuple(indices[i] for i in face) for face in faces]


def _srgb(value):
    return 255 * (12.92 * value if value < .0031308 else 1.055 * value ** (1 / 2.4) - .055)


def _refine(triangles, coords, colors, remaining):
    """Keep the worst missed sample per triangle above four sRGB levels."""
    additions = set()
    uncovered = remaining.copy()
    for a, b, c in triangles:
        ax, ay = coords[a]
        bx, by = coords[b]
        cx, cy = coords[c]
        dx, dy = bx - ax, by - ay
        ex, ey = cx - ax, cy - ay
        det = dx * ey - ex * dy
        if det <= 1e-10:
            raise ValueError('Degenerate or reversed lighting triangle')
        worst, peak = None, 4.0
        for k in remaining:
            x, y = coords[k]
            s = ((x - ax) * ey - (y - ay) * ex) / det
            t = ((y - ay) * dx - (x - ax) * dy) / det
            if min(s, t, 1 - s - t) < -.0001:
                continue
            uncovered.discard(k)
            # The browser interpolates linear RGB before display conversion.
            error = max(abs(_srgb(colors[k][i]) - _srgb(
                (1 - s - t) * colors[a][i] + s * colors[b][i] + t * colors[c][i]))
                for i in range(3))
            if error > peak:
                worst, peak = k, error
        if worst is not None:
            additions.add(worst)
    # Edge rounding can put a boundary sample just outside both triangles.
    return additions | uncovered


def sample_polygon(points, normal, cell, sample):
    """Yield lit triangles, retaining extra vertices only where shading needs them."""
    samples, coords, corners, boundary = _candidates(points, normal, cell)
    colors = [sample(p) for p in samples]
    selected = set(corners)
    while True:
        triangles = _triangulate(coords, selected, boundary)
        remaining = set(range(len(samples))) - selected
        additions = _refine(triangles, coords, colors, remaining)
        if not additions:
            break
        selected.update(additions)
    for face in triangles:
        yield [samples[i] for i in face], [colors[i] for i in face]
