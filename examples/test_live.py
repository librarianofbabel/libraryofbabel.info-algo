"""Opt-in live Bitswap test using two disposable loopback-only Kubo nodes."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

import pipeline as p


class Node:
    def __init__(self, root):
        self.root = root
        root.mkdir()
        repo = root / "repo"
        self.env = dict(os.environ, IPFS_PATH=str(repo))
        subprocess.check_output(["ipfs", "init", "--empty-repo"], env=self.env)
        path = repo / "config"
        config = json.loads(path.read_bytes())
        config["Bootstrap"] = []
        config["Discovery"]["MDNS"]["Enabled"] = False
        config["Swarm"]["DisableNatPortMap"] = True
        loopback = "/ip4/127.0.0.1/tcp/0"
        config["Addresses"].update(API=loopback, Gateway=loopback, Swarm=[loopback])
        path.write_bytes(p.jcs_dumps(config).encode())
        self.proc = subprocess.Popen(["ipfs", "daemon", "--routing=none"], env=self.env,
                                     stdout=subprocess.DEVNULL, stderr=None)

    def ready(self):
        api = self.root / "repo" / "api"
        for _ in range(200):
            if self.proc.poll() is not None:
                raise RuntimeError("Kubo startup failed")
            if api.exists() and api.read_text().strip():
                self.rpc = api.read_text().strip()
                self.port = self.rpc.rsplit("/", 1)[1]
                info = json.loads(self.run("id"))
                self.peer = info["ID"]
                self.addr = next(a for a in info["Addresses"]
                                 if a.startswith("/ip4/127.0.0.1/tcp/"))
                return
            time.sleep(0.1)
        raise TimeoutError("Kubo did not start")

    def run(self, *args):
        return subprocess.check_output(["ipfs", "--api=" + self.rpc, *args],
                                       env=self.env, timeout=30)

    def received(self):
        stats = json.loads(self.run("--enc=json", "stats", "bitswap"))
        return stats["DataReceived"]

    def pipeline(self, command, pem, data):
        cmd = [sys.executable, "-B", p.__file__, "--api-port", self.port,
               self.root / "archive.db", "48", "48", "5", command, pem]
        return subprocess.check_output(cmd, input=data, env=self.env, timeout=90)

    def stop(self):
        if self.proc.poll() is None:
            try:
                self.run("shutdown")
                self.proc.wait(timeout=10)
            except (AttributeError, subprocess.SubprocessError, OSError):
                self.proc.kill()
                self.proc.wait()


@unittest.skipUnless(os.getenv("BABEL_LIVE_CGI"), "set BABEL_LIVE_CGI to a CGI result")
class LiveTest(unittest.TestCase):
    def test_two_nodes(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        sender = Node(root / "sender")
        self.addCleanup(sender.stop)
        sender.ready()
        receiver = Node(root / "receiver")
        self.addCleanup(receiver.stop)
        receiver.ready()
        self.assertNotEqual(sender.peer, receiver.peer)
        self.assertNotEqual(sender.port, receiver.port)
        html = Path(os.environ["BABEL_LIVE_CGI"]).read_bytes()
        key = p.Ed25519PrivateKey.generate()
        s = p.serialization
        private = sender.root / "private.pem"
        public = receiver.root / "public.pem"
        private.write_bytes(key.private_bytes(s.Encoding.PEM, s.PrivateFormat.PKCS8,
                                              s.NoEncryption()))
        public.write_bytes(key.public_key().public_bytes(
            s.Encoding.PEM, s.PublicFormat.SubjectPublicKeyInfo))
        raw = sender.pipeline("ingest", private, html)
        cid = json.loads(raw)["cid"]
        sender.run("pin", "ls", cid)
        # Distribute the closed signed archive separately from the IPFS blockstore.
        shutil.copyfile(sender.root / "archive.db", receiver.root / "archive.db")
        self.assertFalse(receiver.run("swarm", "peers").strip())
        self.assertNotIn(cid.encode(), receiver.run("refs", "local").splitlines())
        receiver.run("swarm", "connect", sender.addr)
        self.assertIn(sender.peer.encode(), receiver.run("swarm", "peers"))
        before = receiver.received()
        restored = receiver.pipeline("restore", public, raw)
        self.assertEqual(restored, p.extract(html.decode()))
        self.assertIn(cid.encode(), receiver.run("refs", "local").splitlines())
        received = receiver.received() - before
        self.assertEqual(received, len(restored))
        receiver.run("pin", "add", cid)
        sender.stop()
        self.assertEqual(receiver.pipeline("restore", public, raw), restored)
        print(sender.peer, "->", receiver.peer, cid, received, "Bitswap bytes")
