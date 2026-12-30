"""Local Nexus-27 CAS/SIO/PIA 5D example for imagesearch.cpp."""
import hashlib
import sys
from html.parser import HTMLParser

import cassiopia as cas
from cassiopia._jcs import serialize_jcs as jcs_dumps
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

Engine = cas.CassiopiaEngineV3
Node = cas.SemanticNodeV3


class Result(HTMLParser):
    def __init__(self):
        super().__init__()
        self.locations = []

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if tag == "input" and fields.get("id") == "location":
            self.locations.append(fields.get("value") or "")


def extract(html):
    parser = Result()
    parser.feed(html)
    parser.close()
    if len(parser.locations) != 1:
        raise ValueError("expected one location input")
    value = parser.locations[0]
    if not (value.isascii() and value.isdecimal()) or (
        len(value) > 1 and value.startswith("0")
    ):
        raise ValueError("expected canonical unsigned decimal digits")
    return value.encode("ascii")


def authorization(public_key):
    policy = cas.KeyAuthorizationPolicy()
    policy.grant_key("local", public_key, ["babelia"], ["lookup"],
                     min_protocol_version=3, allowed_algs=["ed25519"])
    return policy


def round_trip(html, *, key=None, cell=None, counter=1):
    if key is None:
        key = Ed25519PrivateKey.generate()
    digits = extract(html)
    location = Node.new_bin("location", "observation", [], digits)
    root = Node.new_utf8("request", "invariant", ["location"], jcs_dumps({
        "cell": cell,
        "format": "babelia-decimal-v1",
        "sha256": hashlib.sha256(digits).hexdigest(),
    }))
    store = cas.SemanticOrbitStoreV3()
    pcid = store.register_graph([location, root])
    seeds = ("request",)
    state = cas.PromptStateV3(pcid, seeds, seeds, (), "lookup", "babelia",
                              "closure", store.expand_closure(pcid, seeds))
    policy = authorization(key.public_key())
    if state.subgraph["location"].content_bytes != digits:
        raise ValueError("location changed before signing")
    wire, _ = Engine.seal_v3(state, store, policy, [10000], True, "nexus27",
                             counter, counter, "local", key)
    bundle = Engine.export_bundle_v3(wire, store)
    guard = cas.CausalReplayGuard()
    verified, _ = Engine.verify_bundle(bundle, policy, guard, min_protocol_version=3)
    restored = verified.subgraph["location"].content_bytes
    if verified != state or restored != digits:
        raise ValueError("location reconstruction failed")
    return restored, bundle, policy, guard


if __name__ == "__main__":
    restored, *_ = round_trip(sys.stdin.buffer.read().decode("utf-8"))
    sys.stdout.buffer.write(restored)
