import unittest

from babel_location import Engine, extract, round_trip


class LocationTest(unittest.TestCase):
    def test_large_location(self):
        value = "7" * 510000
        restored, bundle, policy, guard = round_trip(
            f'<input type = "hidden" id = "location" value = "{value}">'
        )
        self.assertEqual(restored, value.encode())
        with self.assertRaisesRegex(Exception, "(?i)replay|counter"):
            Engine.verify_bundle(bundle, policy, guard, min_protocol_version=3)

    def test_input(self):
        field = '<input id="location" value="{}">'
        self.assertEqual(extract(field.format("0")), b"0")
        for bad in ("", "-1", "01", "1e9", "１２", "1 "):
            with self.assertRaises(ValueError):
                extract(field.format(bad))
        for html in ("", field.format("1") * 2):
            with self.assertRaises(ValueError):
                extract(html)
