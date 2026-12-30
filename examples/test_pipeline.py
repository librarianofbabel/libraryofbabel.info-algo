import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pipeline as p


class PipelineTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.db = self.root / "locations.db"
        self.key = p.Ed25519PrivateKey.generate()
        self.cell = [48, 48, 5]
        self.html = '<input id="location" value="123">'

    def test_retry_and_substitution(self):
        with patch.object(p.ipfs, "put", side_effect=OSError):
            with self.assertRaises(OSError):
                p.ingest(self.db, self.cell, self.key, self.html)
        with patch.object(p.ipfs, "put"), patch.object(p.ipfs, "get", return_value=b"123"):
            raw = p.ingest(self.db, self.cell, self.key, self.html)
        public = self.key.public_key()
        with patch.object(p.ipfs, "get", return_value=b"124"):
            with self.assertRaisesRegex(ValueError, "disagree"):
                p.restore(self.db, self.cell, public, raw)
        for altered in (raw + b"\n", raw.replace(b"123", b"124"),
                        raw.replace(b"bafk", b"bafx")):
            with self.assertRaisesRegex(ValueError, "receipt mismatch"):
                p.restore(self.db, self.cell, public, altered)

    @unittest.skipUnless(os.getenv("BABEL_CGI_RESULT"), "set BABEL_CGI_RESULT for Kubo test")
    def test_offline_cli(self):
        html = Path(os.environ["BABEL_CGI_RESULT"]).read_bytes()
        env = dict(os.environ, IPFS_PATH=str(self.root / "ipfs"))
        subprocess.check_output(["ipfs", "init", "--empty-repo"], env=env)
        s = p.serialization
        private = self.root / "private.pem"
        public = self.root / "public.pem"
        private.write_bytes(self.key.private_bytes(s.Encoding.PEM, s.PrivateFormat.PKCS8,
                                                   s.NoEncryption()))
        public.write_bytes(self.key.public_key().public_bytes(
            s.Encoding.PEM, s.PublicFormat.SubjectPublicKeyInfo))
        cmd = [sys.executable, "-B", p.__file__, self.db, "48", "48", "5"]
        raw = subprocess.check_output(cmd + ["ingest", private], input=html, env=env)
        doc = json.loads(raw)
        subprocess.check_output(["ipfs", "--offline", "pin", "ls", doc["cid"]], env=env)
        digits = subprocess.check_output(cmd + ["restore", public], input=raw, env=env)
        self.assertEqual(digits, p.extract(html.decode()))
        print(len(digits), "digits,", len(doc["points"]), "points,", doc["cid"])
