# Nexus-27-CAS-SIO-PIA_5D for Babelia

This optional Python example reads the hidden location field from a saved
UTF-8 imagesearch.cpp response. The CGI and generator require no changes.

Use a trusted copy of the standalone CASSIOPIA/3.0 Python reference SDK
with CassiopiaEngineV3 and its dependencies (including cryptography).
The SDK is external and is not bundled here. From this directory with
Python 3.12 and the SDK installed, run the following in a POSIX shell.

```sh
python -m unittest
printf '%s' '<input type="hidden" id="location" value="123">' | python babel_location.py
python babel_location.py < result.html > location.txt
```

The first pipeline prints 123. Decimal digits stay as bytes so even very
large locations avoid integer conversion. Validation checks syntax only.
Use trusted local responses since the parser reads the whole file.

The Semantic Invariant Orbit graph links a request to its location.
The request records the SHA-256 digest of the digits in RFC 8785 JSON.
The Constitutional Autonomous State check compares stored bytes with
the input before signing. The Prompt Instruction Address v3 bundle
is verified under a local key restricted to the babelia lookup task.
Output comes from the verified graph.

Each invocation creates a fresh Ed25519 key and in-memory replay guard.
Replay protection lasts only for that guard. This demonstrates local
byte preservation. It cannot authenticate the CGI response, establish
image ownership, or prove that a location maps to a particular image.
