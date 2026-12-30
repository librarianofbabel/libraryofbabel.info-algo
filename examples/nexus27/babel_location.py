"""Local Nexus-27 CAS/SIO/PIA 5D example for imagesearch.cpp."""
import os
import sys
from html.parser import HTMLParser
from importlib.util import find_spec

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

BACKEND = os.getenv("BABEL_RECEIPT_BACKEND")
if BACKEND is None:
    BACKEND = "v3" if find_spec("cassiopia") else "public"
if BACKEND == "public":
    import babelia_receipts as sdk
elif BACKEND == "v3":
    if __package__:
        from . import v3_adapter as sdk
    else:
        import v3_adapter as sdk
else:
    raise ValueError("BABEL_RECEIPT_BACKEND must be public or v3")

jcs_dumps = sdk.jcs_dumps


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


def verify(text, public, cell, guard=None):
    if guard is None:
        guard = sdk.ReplayGuard()
    return sdk.verify(text, public, cell=cell, guard=guard)


def round_trip(html, *, key=None, cell=None, counter=1):
    if key is None:
        key = Ed25519PrivateKey.generate()
    digits = extract(html)
    public = key.public_key()
    if BACKEND == "v3":
        restored, text, guard = sdk.sign(digits, key, cell, counter)
    else:
        guard = sdk.ReplayGuard()
        text = sdk.seal(digits, key, cell=cell, counter=counter)
        restored = verify(text, public, cell, guard)
    if restored != digits:
        raise ValueError("location reconstruction failed")
    return restored, text, public, guard


if __name__ == "__main__":
    restored, *_ = round_trip(sys.stdin.buffer.read().decode("utf-8"))
    sys.stdout.buffer.write(restored)
