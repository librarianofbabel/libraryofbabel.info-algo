"""Offline integration tests. Build the router and install Kubo before running."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import app
import fixture


class SnapshotTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        base = Path(tmp.name).resolve() / "demo"
        fixture.create(base, None)
        cls.root = base / "corpus"
        pins = json.loads((base / "pins.json").read_bytes())
        env = patch.dict(os.environ, IPFS_PATH=str(base / "kubo"))
        env.start()
        cls.addClassCleanup(env.stop)
        cls.summary = app.load(cls.root, pins["manifest"], pins["keys"], pins["digits"])

    def test_equivalence(self):
        a, b = app.entries[-2:]
        self.assertEqual(self.summary["records"], 921)
        self.assertEqual(self.summary["states"], 920)
        self.assertNotEqual(a["cas"], b["cas"])
        self.assertNotEqual(a["lineage"], b["lineage"])
        self.assertEqual(a["sac"], b["sac"])
        self.assertEqual(app.resolve(a["sac"])[1]["records"], [a, b])
        self.assertEqual(app.resolve(a["cas"])[1]["records"], [a])

    def test_ambiguous_content(self):
        shared = {e["cas"] for e in app.entries if len(set(app.lookup[e["cas"]])) > 1}
        self.assertEqual(len(shared), 11)
        for digest in shared:
            status, response = app.resolve(digest)
            self.assertEqual(status, 409)
            self.assertEqual({e["kind"] for e in response["records"]}, {"roots", "leaves"})

    def test_invalid_routes(self):
        for target in ("A" * 80, "A" * 82, "1".zfill(27) + "Z" * 54, "0" * 81):
            self.assertNotEqual(subprocess.run([str(app.ROUTER), target]).returncode, 0)
        self.assertEqual(app.resolve("unknown")[0], 404)

    def test_integrity(self):
        digest = app.entries[-1]["cas"]
        with patch.dict(app.raw_content, {digest: b"changed"}):
            with self.assertRaises(ValueError):
                app.resolve(digest)
        with patch("app.subprocess.check_output", side_effect=FileNotFoundError):
            with self.assertRaises(FileNotFoundError):
                app.resolve(digest)

    def test_signer_and_geometry(self):
        east = self.root / "east"
        public = app.p.serialization.load_pem_public_key((east / "trusted.pem").read_bytes())
        raw = (east / "receipt.json").read_bytes()
        with self.assertRaises(KeyError):
            app.p.restore(self.root / "west" / "signed.db", [48, 48, 5], public, raw)
        doc = json.loads(raw)
        doc["points"][0][-1] ^= 1
        with self.assertRaises(ValueError):
            app.p.restore(east / "signed.db", [48, 48, 5], public,
                          app.p.jcs_dumps(doc).encode())


if __name__ == "__main__":
    unittest.main()
