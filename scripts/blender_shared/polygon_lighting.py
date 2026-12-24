"""Fit static vertex colors to direct lighting at the room's base spacing."""
import math
from bisect import bisect_left, bisect_right
from collections import defaultdict

from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt


# Maximum target error per channel on the 0–255 display scale.
COLOR_ERROR = 4.0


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


def _polygon_samples(points, normal, cell):
    # Project onto an orthonormal basis so the spacing stays in world metres.
    origin = points[0]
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


def _grid_samples(points, nx, ny, sample):
    """Test cell centers even when all corners agree. Probe edges near changes."""
    a, b, c, d = points
    width, height = 2 * nx, 2 * ny
    outline = [(0, 0), (width, 0), (width, height), (0, height)]
    samples = {xy: (p, sample(p)) for xy, p in zip(outline, points)}

    def add(x, y):
        if (x, y) not in samples:
            p = a.lerp(b, x / width).lerp(d.lerp(c, x / width), y / height)
            samples[x, y] = p, sample(p)
        return samples[x, y][1]

    for y in range(1, height, 2):
        for x in range(1, width, 2):
            mid = add(x, y)
            corners = (add(x - 1, y - 1), add(x + 1, y - 1),
                       add(x + 1, y + 1), add(x - 1, y + 1))
            for i in range(3):
                values = [color[i] for color in corners]
                if (_srgb(max(values)) - _srgb(min(values)) > COLOR_ERROR
                        or abs(_srgb(mid[i]) - _srgb(sum(values) / 4)) > COLOR_ERROR / 2):
                    add(x - 1, y)
                    add(x + 1, y)
                    add(x, y - 1)
                    add(x, y + 1)
                    break

    # Integer coordinates keep long straight boundaries exactly collinear.
    ring = ([(x, 0) for x in range(width)] + [(width, y) for y in range(height)]
            + [(x, height) for x in range(width, 0, -1)] + [(0, y) for y in range(height, 0, -1)])
    coords = [key for key in ring if key in samples]
    boundary = len(coords)
    corners = [coords.index(key) for key in outline]
    coords.extend((x, y) for x, y in samples if 0 < x < width and 0 < y < height)
    positions, colors = zip(*(samples[key] for key in coords))
    return positions, coords, corners, boundary, colors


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


def _refine(triangles, coords, channels, remaining):
    """Find the worst missed sample per triangle, searching only nearby rows."""
    rows = defaultdict(list)
    for k in remaining:
        x, y = coords[k]
        rows[y].append((x, k))
    for row in rows.values():
        row.sort()
    ys = sorted(rows)
    additions = {}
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
        worst, peak = None, COLOR_ERROR
        left, right = min(ax, bx, cx), max(ax, bx, cx)
        for y in ys[bisect_left(ys, min(ay, by, cy)):bisect_right(ys, max(ay, by, cy))]:
            row = rows[y]
            for x, k in row[bisect_left(row, (left,)):bisect_right(row, (right, len(coords)))]:
                s = ((x - ax) * ey - (y - ay) * ex) / det
                t = ((y - ay) * dx - (x - ax) * dy) / det
                if min(s, t, 1 - s - t) < -.0001:
                    continue
                uncovered.discard(k)
                # The browser interpolates linear RGB before display conversion.
                for linear, display in channels:
                    value = (1 - s - t) * linear[a] + s * linear[b] + t * linear[c]
                    error = abs(display[k] - _srgb(value))
                    if error > peak:
                        worst, peak = k, error
        if worst is not None:
            additions[worst] = peak
    # Edge rounding can put a boundary sample just outside both triangles.
    for k in uncovered:
        additions[k] = math.inf
    return additions


def _warped_quad(points, nx, ny, sample):
    """Keep the original bilinear patches on twisted fabric and leaves."""
    a, b, c, d = points
    grid = [[a.lerp(b, i / nx).lerp(d.lerp(c, i / nx), j / ny)
             for i in range(nx + 1)] for j in range(ny + 1)]
    colors = [[sample(p) for p in row] for row in grid]
    for j in range(ny):
        for i in range(nx):
            ids = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]
            yield [grid[y][x] for y, x in ids], [colors[y][x] for y, x in ids]


def _fit(coords, corners, boundary, channels, limit):
    """Spend the available vertices on the largest remaining lighting errors."""
    selected = set(corners)
    while True:
        triangles = _triangulate(coords, selected, boundary)
        if not channels or len(selected) == limit:
            return triangles, selected
        remaining = set(range(len(coords))) - selected
        additions = _refine(triangles, coords, channels, remaining)
        if not additions:
            return triangles, selected
        slots = limit - len(selected)
        selected.update(sorted(additions, key=additions.get, reverse=True)[:slots])


def sample_polygon(points, normal, cell, sample, stats=None):
    """Fit a lit face within its base sampling budget, preserving its corners."""
    edges = [(p - points[i - 1]).length for i, p in enumerate(points)]
    # Many-sided faces can have short edges but span an entire table.
    if max(edges) <= cell and (len(points) <= 4 or all((p - points[0]).length <= cell for p in points)):
        yield points, [sample(p) for p in points]
        return
    planar = all(abs((p - points[0]).dot(normal)) < .00001 for p in points)
    if len(points) == 4:
        a, b, c, d = points
        nx = math.ceil(max(edges[1], edges[3]) / cell)
        ny = math.ceil(max(edges[0], edges[2]) / cell)
        if not planar:
            yield from _warped_quad(points, nx, ny, sample)
            return
    elif not planar:
        yield points, [sample(p) for p in points]
        return

    grid = len(points) == 4 and (a + c - b - d).length < .00001
    if grid:
        samples, coords, corners, boundary, colors = _grid_samples(points, nx, ny, sample)
        limit = (nx + 1) * (ny + 1)
    else:
        samples, coords, corners, boundary = _polygon_samples(points, normal, cell)
        colors = [sample(p) for p in samples]
        limit = len(samples)

    # EGA channels often match exactly. Compute each varying channel once
    # and reuse its display values throughout the refinement passes.
    rgb = list(zip(*colors))[:3]
    channels = [(c, tuple(map(_srgb, c))) for c in dict.fromkeys(rgb)
                if _srgb(max(c)) - _srgb(min(c)) > COLOR_ERROR]
    if grid and not channels:
        faces, selected = [corners], corners
    else:
        faces, selected = _fit(coords, corners, boundary, channels, limit)
        # On a single row of cells a shadow can run across the full width.
        # An interior vertex can then waste a slot needed on the opposite
        # edge. Retry with edge vertices only if the first fit fell short,
        # and accept the alternative only if it passes every probe.
        if grid and min(nx, ny) == 1 and len(selected) == limit and max(selected) >= boundary:
            probes = set(range(len(coords)))
            if _refine(faces, coords, channels, probes - selected):
                edges, edge_ids = _fit(coords[:boundary], corners, boundary, channels, limit)
                if not _refine(edges, coords, channels, probes - edge_ids):
                    faces, selected = edges, edge_ids
    if stats is not None:
        stats.update(faces=1, probes=len(samples), vertex_limit=limit, retained_vertices=len(selected))
    for face in faces:
        yield [samples[i] for i in face], [colors[i] for i in face]
