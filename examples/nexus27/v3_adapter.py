"""Optional adapter for existing CASSIOPIA v3 archives."""
import hashlib

import cassiopia as cas
from cassiopia._jcs import serialize_jcs as jcs_dumps

Engine = cas.CassiopiaEngineV3
Node = cas.SemanticNodeV3
ReplayGuard = cas.CausalReplayGuard


def authorization(public_key):
    policy = cas.KeyAuthorizationPolicy()
    policy.grant_key("local", public_key, ["babelia"], ["lookup"],
                     min_protocol_version=3, allowed_algs=["ed25519"])
    return policy


def sign(digits, key, cell, counter):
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
    return restored, bundle.to_jcs_json(), guard


def verify(text, public, cell, guard):
    bundle = cas.CassiopiaHydrationBundleV3.from_jcs_json(text)
    state, _ = Engine.verify_bundle(bundle, authorization(public), guard,
                                    min_protocol_version=3)
    digits = state.subgraph["location"].content_bytes
    expected = jcs_dumps({"cell": list(cell) if cell is not None else None,
                          "format": "babelia-decimal-v1",
                          "sha256": hashlib.sha256(digits).hexdigest()})
    if state.subgraph["request"].content_bytes != expected.encode():
        raise ValueError("archive address mismatch")
    return digits
