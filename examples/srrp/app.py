"""Read-only SRRP, content and state resolver for the Apex1 demonstration."""
import hashlib
import json
import os
import sys
import sqlite3
import subprocess
from contextlib import closing
from collections import Counter, defaultdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import pipeline as p

ROUTER = HERE / ("router.exe" if os.name == "nt" else "router")
stores = {"babel": {}, "invariantdb": {}}
lookup = defaultdict(list)
raw_content = {}
entries = []


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def checked(path, digest):
    data = path.read_bytes()
    if sha(data) != digest:
        raise ValueError("digest mismatch: " + path.name)
    return data


def identity(domain, obj):
    return sha(p.jcs_dumps([domain, obj]).encode())


def route(store, state):
    # 27-character namespace + 54 base-27 digits, big-endian. No truncation.
    n = int(state, 16)
    digits = ""
    for _ in range(54):
        n, rem = divmod(n, 27)
        digits = "0123456789ABCDEFGHIJKLMNOPQ"[rem] + digits
    if n:
        raise OverflowError("route")
    return ("1" if store == "babel" else "2").zfill(27) + digits


def add(store, kind, label, raw, semantic, source, cell=None):
    digest = sha(raw)
    state = identity("sac-demo-v1", semantic)
    target = route(store, state)
    lineage = identity("lineage-v1", [state, digest, source])
    item = dict(kind=kind, label=label, bytes=len(raw), cas=digest, sac=state,
                lineage=lineage, target=target, cell=cell)
    raw_content[digest] = raw
    stores[store].setdefault(target, []).append(item)
    for key in (digest, state, target, lineage):
        lookup[key].append(target)
    entries.append(item)


def load(root, manifest_digest, keys, digit_digest):
    if entries:
        raise RuntimeError("one snapshot per process")
    if set(keys) != {"east", "west"} or len(set(keys.values())) != 2:
        raise ValueError("expected two distinct pinned origins")
    manifest = json.loads(checked(root / "manifest.json", manifest_digest))
    for kind in ["roots", "trunks", "leaves", "buoys", "cic_edges"]:
        name = kind + ".jsonl"
        data = checked(root / name, manifest["files"][name])
        for i, line in enumerate(data.splitlines()):
            row = json.loads(line)
            cell = None
            if kind == "buoys":
                cell = [row[k] for k in ("x", "y", "face")]
                if any(type(x) != int or not 0 <= x <= m for x, m in zip(cell, (48,48,5))):
                    raise ValueError("bad cell")
            label = row.get("invariant_id") or row.get("trunk_id")
            if kind == "cic_edges":
                label = row["source_id"] + " → " + row["target_id"]
            # The public fixture uses integers and strings only.
            decoded = row
            add("invariantdb", kind, label, line, [kind, decoded], [manifest_digest, name, i], cell)
    digits = checked(root / "babel-digits.txt", digit_digest)
    if not (Path(os.environ["IPFS_PATH"]) / "config").exists():
        subprocess.run(["ipfs", "init", "--empty-repo"], check=True)
    cid = p.ipfs.put(digits)
    for host, fingerprint in sorted(keys.items()):
        path = root / host
        key = p.serialization.load_pem_public_key(checked(path / "trusted.pem", fingerprint))
        receipt = (path / "receipt.json").read_bytes()
        restored = p.restore(path / "signed.db", [48,48,5], key, receipt)
        if restored != digits:
            raise ValueError("Babel mismatch")
        with closing(sqlite3.connect((path / "signed.db").as_uri()+"?mode=ro", uri=True)) as db:
            [(bundle,)] = db.execute("SELECT bundle FROM locations").fetchall()
        add("babel", "signed", host.upper(), bundle.encode(),
            ["babelia-decimal-v1", digit_digest, [48,48,5]], [fingerprint, sha(receipt)], [48,48,5])
    if entries[-1]["sac"] != entries[-2]["sac"] or entries[-1]["cas"] == entries[-2]["cas"]:
        raise ValueError("expected independent lineages")
    return dict(cid=cid, digits=len(digits), points=len(json.loads(receipt)["points"]),
                counts=dict(Counter(e["kind"] for e in entries)), records=len(entries),
                states=sum(map(len, stores.values())), manifest=manifest_digest,
                corpus=identity("combined-v1", sorted(e["lineage"] for e in entries)))


def resolve(key):
    targets = set(lookup.get(key, []))
    if not targets:
        return 404, {"status": "NOT_FOUND"}
    if len(targets) != 1:
        candidates = [row for t in sorted(targets) for row in resolve(t)[1]["records"]
                      if key in (row["cas"], row["sac"], row["lineage"])]
        return 409, {"status": "AMBIGUOUS", "records": candidates}
    target = targets.pop()
    hop = subprocess.check_output([str(ROUTER), target], timeout=3, text=True)
    matches = stores[hop][target]
    if key != target:
        matches = [e for e in matches if key in (e["cas"], e["sac"], e["lineage"])]
    if not matches or any(sha(raw_content[e["cas"]]) != e["cas"] for e in matches):
        raise ValueError("invalid content binding")
    return 200, dict(status="UNIQUE", next_hop=hop, target=target, records=matches)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = urlsplit(self.path).path
        status, mime = 200, "application/json"
        try:
            if path == "/":
                body, mime = (HERE / "index.html").read_bytes(), "text/html; charset=utf-8"
            else:
                if path == "/health":
                    value = {"ready": True, "corpus": summary["corpus"]}
                elif path == "/api/corpus":
                    value = dict(summary, entries=entries[::-1])
                elif path.startswith("/api/resolve/"):
                    status, value = resolve(path.split("/", 3)[-1])
                else:
                    status, value = 404, {"status":"NOT_FOUND"}
                body = p.jcs_dumps(value).encode()
        except Exception:
            status, body = 503, b'{"status":"UNAVAILABLE"}'
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    import argparse
    import fixture

    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path, help="dedicated demo directory")
    parser.add_argument("--init", action="store_true", help="create a new synthetic snapshot")
    parser.add_argument("--cgi", type=Path, help="optional trusted CGI response for --init")
    parser.add_argument("--port", type=int, default=8590)
    args = parser.parse_args()
    base = args.directory.resolve()
    if args.cgi and not args.init:
        parser.error("--cgi requires --init")
    if args.init:
        fixture.create(base, args.cgi)
    os.environ["IPFS_PATH"] = str(base / "kubo")
    pins = json.loads((base / "pins.json").read_bytes())
    summary = load(base / "corpus", pins["manifest"], pins["keys"], pins["digits"])
    for item in (entries[0], entries[-1]):
        if resolve(item["target"])[0] != 200:
            raise RuntimeError("unroutable")
    print(p.jcs_dumps(summary))
    ThreadingHTTPServer(("127.0.0.1", args.port), Handler).serve_forever()
