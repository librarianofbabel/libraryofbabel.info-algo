"""Compose the three standalone examples with a canonical, replayable receipt."""
import argparse
import hashlib
import json
import sqlite3
import sys
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey, Ed25519PublicKey,
)

from babel5d import babel5d
from ipfs import location_ipfs as ipfs
from nexus27 import archive
from nexus27.babel_location import extract, jcs_dumps

PROFILE = "babelia-5d-v1"


def receipt(cell, digits):
    return jcs_dumps({
        "profile": PROFILE,
        "cell": list(cell),
        "cid": ipfs.cid_for(digits),
        "points": [list(p) for p in babel5d.encode(digits.decode("ascii"))],
    }).encode("utf-8")


def restore(db, cell, public, raw, *, api_port=None, direct_peer=None):
    doc = json.loads(raw)
    if not isinstance(doc, dict) or not isinstance(doc.get("points"), list):
        raise ValueError("missing points")
    points = doc["points"]
    if len(points) > (ipfs.LIMIT + babel5d.WIDTH - 1) // babel5d.WIDTH:
        raise ValueError("too many points")
    digits = babel5d.decode(points).encode("ascii")
    if receipt(cell, digits) != raw:
        raise ValueError("receipt mismatch")
    digest = hashlib.sha256(digits).hexdigest()
    signed = archive.get(db, cell, digest, public)
    if signed != digits:
        raise ValueError("signed location differs from geometry")
    if direct_peer is not None:
        ipfs.ensure_direct(api_port, direct_peer)
    if ipfs.get(doc["cid"], api_port=api_port) != signed:
        raise ValueError("archive, geometry and IPFS disagree")
    return signed


def ingest(db, cell, key, html, *, api_port=None):
    digits = extract(html)
    raw = receipt(cell, digits)
    public = key.public_key()
    digest = hashlib.sha256(digits).hexdigest()
    try:
        archive.put(db, cell, html, key)
    except sqlite3.IntegrityError as exc:
        if exc.sqlite_errorcode != sqlite3.SQLITE_CONSTRAINT_UNIQUE:
            raise
        # A previous run may have committed SQLite before Kubo failed.
        if archive.get(db, cell, digest, public) != digits:
            raise ValueError("conflicting archive entry") from exc
    ipfs.put(digits, api_port=api_port)
    if restore(db, cell, public, raw, api_port=api_port) != digits:
        raise ValueError("input reconstruction failed")
    return raw


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--api-port", type=int,
                        help="use live Kubo RPC on 127.0.0.1 at this port (default offline)")
    parser.add_argument("database", type=Path)
    parser.add_argument("cell", nargs=3, type=int, metavar="COORD")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("ingest").add_argument("private_pem", type=Path)
    read = commands.add_parser("restore")
    read.add_argument("public_pem", type=Path)
    read.add_argument("--direct-peer", help="trusted direct swarm multiaddress ending in /p2p/ID")
    args = parser.parse_args()
    if args.api_port is not None and not 1 <= args.api_port <= 65535:
        parser.error("invalid Kubo RPC port")
    if args.command == "ingest":
        key = serialization.load_pem_private_key(args.private_pem.read_bytes(), password=None)
        if not isinstance(key, Ed25519PrivateKey):
            parser.error("expected Ed25519 private key")
        output = ingest(args.database, args.cell, key, sys.stdin.buffer.read().decode(),
                        api_port=args.api_port)
    else:
        public = serialization.load_pem_public_key(args.public_pem.read_bytes())
        if not isinstance(public, Ed25519PublicKey):
            parser.error("expected Ed25519 public key")
        output = restore(args.database, args.cell, public, sys.stdin.buffer.read(),
                         api_port=args.api_port, direct_peer=args.direct_peer)
    sys.stdout.buffer.write(output)


if __name__ == "__main__":
    main()
