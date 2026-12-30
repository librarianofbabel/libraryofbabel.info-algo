"""Generate a synthetic snapshot without exporting any signing keys."""
from hashlib import sha256

import pipeline as p


def digest(data):
    return sha256(data).hexdigest()


def encode(value):
    return p.jcs_dumps(value).encode()


def create(base, cgi):
    html = cgi.read_bytes().decode() if cgi else '<input id="location" value="123">'
    digits = p.extract(html)
    cell = [48, 48, 5]
    receipt = p.receipt(cell, digits)
    base.mkdir(mode=0o700)
    root = base / "corpus"
    root.mkdir()
    (root / "babel-digits.txt").write_bytes(digits)
    pins = {"digits": digest(digits), "keys": {}}
    for origin in ("east", "west"):
        folder = root / origin
        folder.mkdir()
        key = p.Ed25519PrivateKey.generate()
        public = key.public_key().public_bytes(
            p.serialization.Encoding.PEM, p.serialization.PublicFormat.SubjectPublicKeyInfo)
        pins["keys"][origin] = digest(public)
        (folder / "trusted.pem").write_bytes(public)
        (folder / "receipt.json").write_bytes(receipt)
        p.archive.put(folder / "signed.db", cell, html, key)

    names = [f"example-{i:03d}" for i in range(90)]
    leaves = [{"invariant_id": name} for name in names]
    rows = {
        "roots": leaves[:11],
        "trunks": [{"trunk_id": f"group-{i}", "member_ids": names[i::8]} for i in range(8)],
        "leaves": leaves,
        "buoys": [{"invariant_id": name, "x": i % 49, "y": i // 49, "face": i % 6}
                  for i, name in enumerate(names)],
        "cic_edges": [{"source_id": name, "target_id": names[(i + step) % len(names)]}
                      for i, name in enumerate(names) for step in range(1, 9)],
    }
    files = {}
    for kind, records in rows.items():
        name = kind + ".jsonl"
        raw = b"".join(encode(r) + b"\n" for r in records)
        (root / name).write_bytes(raw)
        files[name] = digest(raw)
    manifest = encode({"files": files})
    (root / "manifest.json").write_bytes(manifest)
    pins["manifest"] = digest(manifest)
    (base / "pins.json").write_bytes(encode(pins))
