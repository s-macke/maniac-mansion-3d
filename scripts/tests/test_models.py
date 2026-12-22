"""Pure Python checks for the catalog and lossless GLB pipeline."""
import gzip
import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import optimize_baked_glb as optimizer
from rooms import validate_aperture, validate_port, validate_walk_obstacles, write_changed


def triangle_glb(count):
    """Reference the last distinct position so index width matters."""
    data = b''.join(struct.pack('<3f', i, i == 1, 0) for i in range(count))
    data += bytes([255] * 4) * count + struct.pack('<3I', 0, 1, count - 1)
    doc = {
        'asset': {'version': '2.0'},
        'materials': [{'extensions': {'KHR_materials_unlit': {}}}],
        'meshes': [{'primitives': [{'attributes': {'POSITION': 0, 'COLOR_0': 1}, 'indices': 2}]}],
        'buffers': [{'byteLength': len(data)}],
        'bufferViews': [
            {'buffer': 0, 'byteLength': 12 * count},
            {'buffer': 0, 'byteOffset': 12 * count, 'byteLength': 4 * count},
            {'buffer': 0, 'byteOffset': 16 * count, 'byteLength': 12},
        ],
        'accessors': [
            {'bufferView': 0, 'count': count, 'componentType': 5126, 'type': 'VEC3'},
            {'bufferView': 1, 'count': count, 'componentType': 5121, 'type': 'VEC4', 'normalized': True},
            {'bufferView': 2, 'count': 3, 'componentType': 5125, 'type': 'SCALAR'},
        ],
    }
    header = json.dumps(doc).encode()
    header += b' ' * (-len(header) % 4)
    return (struct.pack('<4sIII4s', b'glTF', 2, 28 + len(header) + len(data), len(header), b'JSON')
            + header + struct.pack('<I4s', len(data), b'BIN\0') + data)


class ModelTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.source = Path(temp.name) / 'source.glb'
        self.target = Path(temp.name) / 'compact.glb'
        self.packed = self.target.with_suffix('.glb.gz')
        self.report = self.target.with_suffix('.glb.json')

    def test_reserved_restart_index(self):
        for count, component in [(65535, 5123), (65536, 5125), (65537, 5125)]:
            with self.subTest(count=count):
                self.source.write_bytes(triangle_glb(count))
                optimizer.optimize(self.source, self.target)
                doc, _ = optimizer.read(self.target)
                indices = doc['accessors'][doc['meshes'][0]['primitives'][0]['indices']]
                self.assertEqual(indices['componentType'], component)
                self.assertEqual(indices['max'], [count - 1])

    def test_cache_verifies_input_optimizer_and_both_outputs(self):
        self.source.write_bytes(triangle_glb(3))
        def run():
            return optimizer.optimize(self.source, self.target)
        initial = run()
        with patch.object(optimizer, 'decode', side_effect=AssertionError('unexpected recompression')):
            self.assertEqual(run(), initial)
        for path in [self.packed, self.target, self.report]:
            expected = path.read_bytes()
            path.write_bytes(bytes(len(expected)))
            self.assertEqual(run(), initial)
            self.assertEqual(path.read_bytes(), expected)
            path.unlink()
            self.assertEqual(run(), initial)
        with patch.object(optimizer, 'OPTIMIZER_HASH', 'changed'):
            self.assertEqual(run()['optimizer_sha256'], 'changed')
        self.assertEqual(run(), initial)
        self.source.write_bytes(triangle_glb(4))
        self.assertNotEqual(run()['optimized_sha256'], initial['optimized_sha256'])
        self.assertEqual(gzip.decompress(self.packed.read_bytes()), self.target.read_bytes())

    def test_synchronization_preserves_unchanged_files(self):
        write_changed(self.target, b'first')
        with patch.object(Path, 'write_bytes', side_effect=AssertionError('redundant write')):
            write_changed(self.target, b'first')
        write_changed(self.target, b'other')
        self.assertEqual(self.target.read_bytes(), b'other')


class ApertureTests(unittest.TestCase):
    door = {'id': 'landing_center', 'width': 1.9, 'height': 2.95,
            'position': [0.2, 9.75, 3.36], 'outward': [0, 1]}

    def test_paired_dimensions(self):
        validate_port(self.door)
        validate_aperture(self.door, {**self.door, 'height': 2.93})
        with self.assertRaisesRegex(ValueError, 'heights differ'):
            validate_aperture(self.door, {**self.door, 'height': 2.72})
        hatch = {**self.door, 'kind': 'hatch', 'depth': 1.1, 'outward': [0, 0, 1]}
        del hatch['height']
        validate_port(hatch)
        other = {**hatch, 'outward': [0, 0, -1]}
        validate_aperture(hatch, other)
        with self.assertRaisesRegex(ValueError, 'depths differ'):
            validate_aperture(hatch, {**other, 'depth': 1.2})

    def test_invalid_port(self):
        for field, value in [('position', [0, 0]), ('outward', [0, float('nan')]),
                             ('height', float('inf')), ('width', 0)]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate_port({**self.door, field: value})

    def test_generated_footprints_match_authored_ladders(self):
        ladder = {'id': 'ladder', 'height': 3.36, 'position': [2, 1, 0], 'yaw': 1.57}
        box = {**ladder, 'min': [-.4, -.1, 0], 'max': [.4, .05, 3.36]}
        def check(*boxes):
            validate_walk_obstacles({'ladders': [ladder], 'walkObstacles': boxes})
        check(box)
        for boxes in [[], [box, box], [{**box, 'position': [2, 2, 0]}],
                      [{**box, 'yaw': float('nan')}], [{**box, 'min': [1, 0, 0]}],
                      [{**box, 'max': [.4, .05, 2.8]}]]:
            with self.subTest(boxes=boxes), self.assertRaises(ValueError):
                check(*boxes)

    def test_stair_treads_need_both_endpoint_sections(self):
        stair = {'segments': 1}
        rows = [{'left': {'x': -1, 'y': y}, 'right': {'x': 1, 'y': y}} for y in (0, 1)]
        validate_walk_obstacles({'stair': stair, 'stairEdges': rows})
        with self.assertRaisesRegex(ValueError, 'stair edges'):
            validate_walk_obstacles({'stair': stair, 'stairEdges': rows[:1]})


if __name__ == '__main__':
    unittest.main()
