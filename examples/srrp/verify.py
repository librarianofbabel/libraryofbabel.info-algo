"""Check a local SRRP example or the public read-only Apex1 snapshot."""
import argparse
import json
import re
from collections import Counter, defaultdict
from urllib.error import HTTPError
from urllib.request import Request, urlopen

PUBLIC = "https://pqr.info/babel5d"
AGENT = "Babel5D-Validator/1.0 (+https://pqr.info/babel5d/)"
COUNTS = dict(roots=11, trunks=8, leaves=90, buoys=90, cic_edges=720, signed=2)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fetch(base, path, expected=200, method="GET"):
    request = Request(base + path, method=method, headers={"User-Agent": AGENT})
    try:
        response = urlopen(request, timeout=15)
    except HTTPError as exc:
        response = exc
    with response:
        require(response.status == expected,
                f"{method} {path}: expected {expected}, got {response.status}")
        if method != "GET":
            return None
        require(response.headers.get_content_type() == "application/json", "expected JSON")
        return json.load(response)


def target(row):
    n = int(row["sac"], 16)
    digits = ""
    for _ in range(54):
        n, digit = divmod(n, 27)
        digits = "0123456789ABCDEFGHIJKLMNOPQ"[digit] + digits
    return ("1" if row["kind"] == "signed" else "2").zfill(27) + digits


def verify(base):
    data = fetch(base, "/api/corpus")
    health = fetch(base, "/health")
    rows = data["entries"]
    require(health["ready"] is True, "service not ready")
    if base == PUBLIC:
        require(health["records"] == len(rows), "public health count mismatch")
        require((data["digits"], data["points"]) == (961760, 25310), "fixture mismatch")
    else:
        require(health["corpus"] == data["corpus"], "local snapshot mismatch")
    require(Counter(r["kind"] for r in rows) == data["counts"] == COUNTS, "collections")
    require(len(rows) == data["records"] == 921, "record count")
    require(len({r["sac"] for r in rows}) == data["states"] == 920, "state count")
    require(len({r["lineage"] for r in rows}) == len(rows), "duplicate lineage")
    index = defaultdict(list)
    for row in rows:
        for field in ("cas", "sac", "lineage"):
            require(re.fullmatch("[0-9a-f]{64}", row[field]), f"invalid {field}")
            index[row[field]].append(row)
        require(target(row) == row["target"], "invalid route encoding")
        index[row["target"]].append(row)

    signed = [r for r in rows if r["kind"] == "signed"]
    a, b = signed
    require(a["sac"] == b["sac"] and a["cas"] != b["cas"], "invalid signed pair")
    shared = {r["cas"] for r in rows if len(index[r["cas"]]) > 1}
    require(len(shared) == 11, "unexpected number of shared hashes")
    sample = signed + [next(r for r in rows if r["kind"] == kind)
                       for kind in COUNTS if kind != "signed"]
    keys = {r[k] for r in sample for k in ("cas", "sac", "lineage", "target")}
    for key in sorted(keys | shared):
        matches = index[key]
        status = 409 if key in shared else 200
        result = fetch(base, "/api/resolve/" + key, status)
        require(sorted(result["records"], key=lambda r: r["lineage"]) ==
                sorted(matches, key=lambda r: r["lineage"]), "incorrect resolution")
        if status == 409:
            require(result["status"] == "AMBIGUOUS" and
                    {r["kind"] for r in matches} == {"roots", "leaves"}, "role ambiguity")
        else:
            hop = "babel" if matches[0]["kind"] == "signed" else "invariantdb"
            require(result["status"] == "UNIQUE" and result["next_hop"] == hop and
                    result["target"] == matches[0]["target"], "wrong destination")
    for key in ("0" * 64, "0" * 81):
        result = fetch(base, "/api/resolve/" + key, 404)
        require(result["status"] == "NOT_FOUND", "unexpected fallback")
    if base == PUBLIC:
        fetch(base, "/api/corpus", method="HEAD")
        for method in ("POST", "PUT", "PATCH", "DELETE"):
            fetch(base, "/api/resolve/" + a["sac"], 405, method)
        require(fetch(base, "/api/corpus") == data, "snapshot changed during checks")
    print(f"Verified {len(rows)} route encodings, {len(keys | shared)} distinct lookups "
          f"({len(shared)} ambiguous), 2 misses. Corpus {data['corpus']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("port", type=int, nargs="?", help="local port (default 8590)")
    parser.add_argument("--public", action="store_true", help="verify the fixed Apex1 URL")
    args = parser.parse_args()
    if args.public and args.port is not None:
        parser.error("choose either --public or a local port")
    verify(PUBLIC if args.public else f"http://127.0.0.1:{args.port or 8590}")
