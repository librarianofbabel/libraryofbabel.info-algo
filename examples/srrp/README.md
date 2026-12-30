# Silk Road Routing Protocol and Babel 5D

The optional dashboard lets you compare two questions about a Babelia
location. Which signed bundle do these bytes identify? Which signed
bundles reconstructed the same location in the same cube cell?

## Try the live demo

[Open the read-only Apex1 dashboard](https://pqr.info/babel5d/).
Select **CAS** to see one signed bundle and **SAC** to see both origins.
For a content hash shared across two roles, select **roots** and then **CAS**.

The public service routes requests against a fixed, verified example index.
It uses generated invariants and two fresh signatures over the black-image
fixture. The [public index](https://pqr.info/babel5d/api/corpus) contains
metadata only. It does not expose the private snapshot, accept uploads or
run signing jobs. For live local verification, run the example below.

## Verify the public API with Python

From this directory run `python3 -B verify.py --public` with the Python
standard library. No local server, SDK or IPFS installation is required
for this mode. It checks the public index, route encodings, representative
lookups across all collections, ambiguous content, misses and read-only
method enforcement. The method checks send empty requests to the demo
resolver and require HTTP 405. The index must remain unchanged.

Cloudflare returned HTTP 403 with error 1010 for the default Python 3.12
urllib identifier during testing. The verifier identifies itself with an
application-specific User-Agent. Keep HTTPS certificate checks enabled.
For a single request, use an identifier for your application, for example:

```python
import json
from urllib.request import Request, urlopen

request = Request("https://pqr.info/babel5d/health",
                  headers={"User-Agent": "Babel5D-Example/1.0"})
with urlopen(request, timeout=15) as response:
    print(json.load(response))
```

## Run the local example

Use the [pipeline prerequisites](../README.md), including the external
Babelia Receipts SDK, cryptography and Kubo, plus Go. Tested with
Python 3.12 and Kubo 0.32.1. From this directory on Linux or macOS:

```sh
go build -o router router.go
python3 -B -m unittest -v test_srrp
python3 -B app.py /path/to/new-demo-directory --init
```

On Windows build with `go build -o router.exe router.go` and use
`python` for Python 3.12. Choose a new directory outside the checkout.
The first invocation generates two signing keys in memory and saves
only the public keys, signed bundles, receipts, fixture, trust pins
and local Kubo repository. The keys used to sign are disposable.
Keep the directory private, particularly Kubo's node identity.

Open [the local dashboard](http://127.0.0.1:8590/). In another terminal
run `python3 -B verify.py`. Stop the server with Ctrl+C and start it
again without --init to reuse the snapshot. For a different port, use
`--port 18590` on the server and pass `18590` to verify.py.
The demo listens on loopback, has no application authentication and
uses Kubo offline.

The default location is 123. For a full-size run use
`--init --cgi /path/to/result.html` with a new directory and a
[trusted CGI response](../nexus27/README.md). The demo processes the
location locally. It does not authenticate the original image or CGI.

## What to inspect

* Start on **signed**. The two origins use different keys. Content
  addressing (CAS) identifies one exact bundle. State Addressed
  Computing (SAC) groups both bundles by verified location digest,
  format and cube cell. Lineage selects one originating record.
* Select **roots** and **CAS**. Eleven records also occur verbatim in
  leaves. The service returns HTTP 409 with both roles. Select **SAC**
  or **Lineage** for an explicit choice. An unknown address returns 404.
* Select **buoys** to inspect bounded cube cells. The fixture's graph
  is synthetic and carries no claims about real invariants.

## Routing contract

The read-only API exposes `/health`, `/api/corpus` and
`/api/resolve/<address>`. The index lists identifiers and labels.
The resolver returns metadata and checks content integrity before
returning a match. It never executes instructions from an address.

CAS uses SHA-256 of the stored signed bundle text or exact JSONL row without
the line ending. Each state digest hashes an RFC 8785 array with domain
`sac-demo-v1` and the state definition. For invariant rows this includes
the collection name and parsed record. Fixture numbers are integers.
Lineage binds state, content and source separately. The fixture stores
trust pins beside its data for repeatability. A writer able to replace
both is outside this demonstration's trust model.

The example maps each state to an 81-character logical route. The first
27 characters select the store, with zero-padded 1 for Babel and 2 for
InvariantDB. The remaining 54 encode the full digest in base 27 using
0-9 and A-Q. The Go executable accepts one route and prints the store
name. Invalid input or an unknown prefix fails closed. This local
profile implements the two prefix rules used by the Apex1 SRRP adapter.
The private mesh engine and production forwarding tables are excluded.
This is a state lookup demonstration, not a distributed execution service.

See [Apex1 and local verification](VALIDATION.md).
