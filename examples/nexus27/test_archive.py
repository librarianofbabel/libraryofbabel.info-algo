import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from archive import Ed25519PrivateKey, get, put


class ArchiveTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "locations.db"
        self.key = Ed25519PrivateKey.generate()
        self.cell = (48, 48, 5)
        self.html = '<input id="location" value="123">'
        self.digest = put(self.path, self.cell, self.html, self.key)

    def read(self):
        return get(self.path, self.cell, self.digest, self.key.public_key())

    def test_reopen(self):
        with self.assertRaises(sqlite3.IntegrityError):
            put(self.path, self.cell, self.html, self.key)
        self.assertEqual(self.read(), b"123")
        with self.assertRaises(KeyError):
            get(self.path, self.cell, self.digest, Ed25519PrivateKey.generate().public_key())

    def test_relabel(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("UPDATE locations SET face=0")
        with self.assertRaisesRegex(ValueError, "address mismatch"):
            get(self.path, (48, 48, 0), self.digest, self.key.public_key())

    def test_bounds(self):
        for cell in ((-1, 0, 0), (49, 0, 0), (0, 49, 0), (0, 0, 6), (0, 0, -1)):
            with self.assertRaises(ValueError):
                put(self.path, cell, self.html, self.key)
