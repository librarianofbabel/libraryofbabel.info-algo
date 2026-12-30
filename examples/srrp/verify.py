"""Run against the local example. Read-only API checks."""
import sys
import json
import urllib.request
from urllib.error import HTTPError

port = int(sys.argv[1]) if len(sys.argv) == 2 else 8590
BASE = f"http://127.0.0.1:{port}"


def get(path):
    with urllib.request.urlopen(BASE + path, timeout=15) as response:
        return json.load(response)


d = get("/api/corpus")
assert get("/health")["corpus"] == d["corpus"]
assert len(d["entries"]) == d["records"] == 921
assert len(set(r["sac"] for r in d["entries"])) == d["states"] == 920
a, b = d["entries"][:2]
assert a["sac"] == b["sac"] and a["cas"] != b["cas"] and a["lineage"] != b["lineage"]
for row in [a, b] + [next(e for e in d["entries"] if e["kind"] == k)
                     for k in d["counts"] if k != "signed"]:
    for key in ("cas", "sac", "lineage", "target"):
        try:
            v = get("/api/resolve/" + row[key])
        except HTTPError as exc:
            assert exc.code == 409 and key == "cas"
            answer = json.load(exc)
            assert answer["status"] == "AMBIGUOUS"
            assert {e["kind"] for e in answer["records"]} == {"roots", "leaves"}
            assert all(e["cas"] == row["cas"] for e in answer["records"])
            assert row in answer["records"]
            continue
        assert v["status"] == "UNIQUE" and row in v["records"]
        assert v["target"] == row["target"] and len(v["target"]) == 81
        assert v["next_hop"] == ("babel" if row["kind"] == "signed" else "invariantdb")
        assert len(v["records"]) == (2 if row["kind"] == "signed" and key in ("sac","target") else 1)
for key in ["00" * 32, "0" * 81]:
    try:
        get("/api/resolve/" + key)
        raise AssertionError("unknown address resolved")
    except HTTPError as exc:
        assert exc.code == 404
print("28 route checks, 2 misses", d["corpus"], a["sac"])
