import unittest

from babel_location import extract, round_trip, verify


class LocationTest(unittest.TestCase):
    def test_large_location(self):
        value = "7" * 510000
        restored, bundle, public, guard = round_trip(
            f'<input type = "hidden" id = "location" value = "{value}">'
        )
        self.assertEqual(restored, value.encode())
        with self.assertRaisesRegex(Exception, "(?i)replay|counter"):
            verify(bundle, public, None, guard)

    def test_input(self):
        field = '<input id="location" value="{}">'
        self.assertEqual(extract(field.format("0")), b"0")
        for bad in ("", "-1", "01", "1e9", "ï¼‘ï¼’", "1 "):
            with self.assertRaises(ValueError):
                extract(field.format(bad))
        for html in ("", field.format("1") * 2):
            with self.assertRaises(ValueError):
                extract(html)
