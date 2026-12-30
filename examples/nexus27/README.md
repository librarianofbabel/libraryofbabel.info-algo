# Nexus-27-CAS-SIO-PIA_5D for Babelia

This optional Python example reads the hidden location field from a saved
UTF-8 imagesearch.cpp response. The CGI and generator require no changes.

Install the standalone [Babelia Receipts 1.0.0](https://github.com/thealanphipps-del/babelia-receipts/releases/tag/v1.0.0)
SDK using Python 3.12 and Git in a fresh virtual environment. It is a
separate source-available dependency under
[NBEP 3.1](https://github.com/thealanphipps-del/babelia-receipts/blob/v1.0.0/LICENSE).
Review those terms before use. The upstream generator is unchanged.

```sh
python -m pip install "git+https://github.com/thealanphipps-del/babelia-receipts.git@9567f61c7260ce88fe22ea6497dab3ab3e351cad"
export BABEL_RECEIPT_BACKEND=public
```

The public profile signs the decimal bytes, digest, counter and optional
cell using Ed25519 and RFC 8785 JSON. It supports the complete example
pipeline. It does not implement CASSIOPIA/3.0 graph or wire semantics.

Existing users with a trusted CASSIOPIA/3.0 installation can set
`BABEL_RECEIPT_BACKEND=v3` to use the original adapter. When unset, the
example keeps v3 if cassiopia is installed and otherwise uses the public
profile. Use the same backend for writing and reading. The archive
formats differ. Keep separate databases and signing keys for each.
Verification errors never trigger automatic format switching.

From this directory, run the following in a POSIX shell.

```sh
python -m unittest
printf '%s' '<input type="hidden" id="location" value="123">' | python babel_location.py
python babel_location.py < result.html > location.txt
```

The first pipeline prints 123. Decimal digits stay as bytes so even very
large locations avoid integer conversion. Validation checks syntax only.
Use trusted local responses since the parser reads the whole file.

With v3, the Semantic Invariant Orbit graph links a request to its location.
The request records the SHA-256 digest of the digits in RFC 8785 JSON.
The Constitutional Autonomous State check compares stored bytes with
the input before signing. The Prompt Instruction Address v3 bundle
is verified under a local key restricted to the babelia lookup task.
Output comes from the verified graph.

Each standalone babel_location.py invocation creates a fresh Ed25519 key and in-memory replay guard.
Replay protection lasts only for that guard. This demonstrates local
byte preservation. It cannot authenticate the CGI response, establish
image ownership, or prove that a location maps to a particular image.

## Local CGI and persistent archive

Build the upstream CGI with the dependencies in the repository README.
For example on Linux with ImageMagick 6, run from this directory.

```sh
g++ -std=c++17 -include list ../../imagesearch.cpp $(pkg-config --cflags --libs Magick++) -lgmp -lcgicc -pthread -o /tmp/imagesearch
python cgi_fixture.py /tmp/imagesearch > result.html
```

The fixture executes the binary with a multipart POST containing a generated
640 by 416 black PPM, landscape stretch and frame 1. It checks CGI headers.
No HTTP server or external upload is involved.

Use a dedicated private directory outside the checkout for the following
files. Run the example with absolute paths to archive.py and result.html
if necessary. Generate the key once and protect the unencrypted private PEM.

```sh
umask 077
openssl genpkey -algorithm Ed25519 -out private.pem
openssl pkey -in private.pem -pubout -out public.pem
digest=$(python archive.py locations.db 48 48 5 put private.pem < result.html)
python archive.py locations.db 48 48 5 get public.pem "$digest" > location.txt
```

This example defines a local five-field SQLite index over x and y (0–48),
face (0–5), SHA-256 of the digits and SHA-256 of the raw public key.
The signed request binds the coordinates and digest. The database stores
canonical signed bundles, never private keys. Inserts reserve an increasing
counter inside a transaction. Duplicate addresses fail. Keep one database
per signing identity and avoid counter reuse after restoring backups.
Reads require an independently trusted public key and check the signed
address on every retrieval. Repeated reads are intentional. This archive
does not detect database rollback or synchronize with a remote cube.
