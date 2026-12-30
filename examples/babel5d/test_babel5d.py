import unittest
from collections import Counter
from itertools import product

from babel5d import CAPACITY, RADICES, decode, encode, index, point


class GeometryTest(unittest.TestCase):
    def test_capacity(self):
        self.assertEqual((CAPACITY - 1).bit_length(), 129)
        self.assertEqual((2 * CAPACITY - 1).bit_length(), 130)
        for value in (0, 1, 2**128 - 1, 2**128, CAPACITY - 1):
            self.assertEqual(index(point(value)), value)
        with self.assertRaises(ValueError):
            point(CAPACITY)

    def test_axes(self):
        for axes in product(*[(0, 1, r - 1) for r in RADICES]):
            self.assertEqual(point(index(axes)), axes)
        for i, r in enumerate(RADICES):
            for bad in (-1, r, True):
                axes = [0] * 5
                axes[i] = bad
                with self.assertRaises(ValueError):
                    index(axes)

    def test_projection_collision(self):
        # Flipping the omitted bit pairs vertices with opposite parity.
        vertices = list(product(range(2), repeat=5))
        even = [v for v in vertices if sum(v) % 2 == 0]
        odd = [v for v in vertices if sum(v) % 2 == 1]
        for i in range(5):
            def project(group):
                return Counter(v[:i] + v[i + 1:] for v in group)
            self.assertEqual(project(even), project(odd))
        self.assertTrue(set(map(index, even)).isdisjoint(map(index, odd)))

    def test_locations(self):
        for digits in ("0", "9" * 38, "1" + "0" * 76, "123" * 5000):
            self.assertEqual(decode(encode(digits)), digits)
        for bad in ("", "01", "１２", "-1", "1\n"):
            with self.assertRaises(ValueError):
                list(encode(bad))
        for invalid in ([], [point(0), point(1)], [point(10**38)]):
            with self.assertRaises(ValueError):
                decode(invalid)
