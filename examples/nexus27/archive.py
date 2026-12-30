"""Append and retrieve signed Babelia locations in a local SQLite archive."""
import argparse
import hashlib
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey, Ed25519PublicKey,
)

if __package__:
    from .babel_location import Engine, authorization, cas, extract, jcs_dumps, round_trip
else:
    from babel_location import Engine, authorization, cas, extract, jcs_dumps, round_trip


def address(cell, digest, public):
    x, y, face = cell
    if any(type(v) is not int or not 0 <= v <= limit
           for v, limit in zip(cell, (48, 48, 5))):
        raise ValueError("invalid cube coordinates")
    raw = public.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    return x, y, face, digest, hashlib.sha256(raw).hexdigest()


def put(path, cell, html, key):
    digest = hashlib.sha256(extract(html)).hexdigest()
    fields = address(cell, digest, key.public_key())
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("""CREATE TABLE IF NOT EXISTS locations (
            seq INTEGER PRIMARY KEY AUTOINCREMENT,
            x INTEGER NOT NULL CHECK(x BETWEEN 0 AND 48),
            y INTEGER NOT NULL CHECK(y BETWEEN 0 AND 48),
            face INTEGER NOT NULL CHECK(face BETWEEN 0 AND 5),
            digest TEXT NOT NULL, signer TEXT NOT NULL, bundle TEXT NOT NULL,
            UNIQUE(x,y,face,digest,signer))""")
        seq = db.execute("""INSERT INTO locations(x,y,face,digest,signer,bundle)
                            VALUES (?,?,?,?,?,'')""", fields).lastrowid
        _, bundle, _, _ = round_trip(html, key=key, cell=list(cell), counter=seq)
        db.execute("UPDATE locations SET bundle=? WHERE seq=?", (bundle.to_jcs_json(), seq))
    return digest


def get(path, cell, digest, public):
    fields = address(cell, digest, public)
    uri = Path(path).resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as db:
        row = db.execute("""SELECT bundle FROM locations
                            WHERE x=? AND y=? AND face=? AND digest=? AND signer=?""",
                         fields).fetchone()
    if row is None:
        raise KeyError("unknown location")
    bundle = cas.CassiopiaHydrationBundleV3.from_jcs_json(row[0])
    state, _ = Engine.verify_bundle(bundle, authorization(public), cas.CausalReplayGuard(),
                                    min_protocol_version=3)
    digits = state.subgraph["location"].content_bytes
    expected = jcs_dumps({"cell": list(cell), "format": "babelia-decimal-v1",
                          "sha256": digest}).encode()
    if (state.subgraph["request"].content_bytes != expected
            or hashlib.sha256(digits).hexdigest() != digest):
        raise ValueError("archive address mismatch")
    return digits


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("database", type=Path)
    parser.add_argument("cell", nargs=3, type=int)
    commands = parser.add_subparsers(dest="command", required=True)
    write = commands.add_parser("put")
    write.add_argument("private_pem", type=Path)
    read = commands.add_parser("get")
    read.add_argument("public_pem", type=Path)
    read.add_argument("digest")
    args = parser.parse_args()
    if args.command == "put":
        key = serialization.load_pem_private_key(args.private_pem.read_bytes(), password=None)
        if not isinstance(key, Ed25519PrivateKey):
            parser.error("expected Ed25519 private key")
        print(put(args.database, args.cell, sys.stdin.buffer.read().decode(), key))
    else:
        public = serialization.load_pem_public_key(args.public_pem.read_bytes())
        if not isinstance(public, Ed25519PublicKey):
            parser.error("expected Ed25519 public key")
        sys.stdout.buffer.write(get(args.database, args.cell, args.digest, public))
