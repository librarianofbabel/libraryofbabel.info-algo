# From a Babelia image search to a verified location

The pipeline takes a saved UTF-8 response from imagesearch.cpp and returns
a canonical JSON receipt. Restoration uses the receipt, a trusted Ed25519
public key, the SQLite archive and a pinned local IPFS block. The output
is the exact decimal location with no trailing newline. It does not
regenerate the image or authenticate the source of the CGI response.

## Run locally

Use Python 3.12 with the external [CASSIOPIA/3.0 reference SDK](nexus27/README.md)
and cryptography installed, Kubo on PATH and OpenSSL. The SDK is not
bundled. See the [CGI fixture](nexus27/README.md) to build imagesearch
with ImageMagick 6. From this examples directory, use a fresh private
directory for each demonstration. Set CGI to the executable path.

```sh
set -eu
umask 077
work=$(mktemp -d)
echo "Keep this directory for later reads and protect the private key: $work"
export IPFS_PATH="$work/ipfs"
ipfs init --empty-repo
openssl genpkey -algorithm Ed25519 -out "$work/private.pem"
openssl pkey -in "$work/private.pem" -pubout -out "$work/public.pem"
python3 nexus27/cgi_fixture.py "$CGI" > "$work/result.html"

python3 pipeline.py "$work/archive.db" 48 48 5 ingest "$work/private.pem" \
    < "$work/result.html" > "$work/receipt.json"
python3 pipeline.py "$work/archive.db" 48 48 5 restore "$work/public.pem" \
    < "$work/receipt.json" > "$work/location.txt"
python3 nexus27/babel_location.py < "$work/result.html" | cmp - "$work/location.txt"
```

Keep the Kubo repository offline without a running daemon. Starting a
networked daemon could expose stored blocks. The receipt itself reveals
the location. Neither the receipt nor the database is encrypted.

## Verification and retries

1. [Babel 5D](babel5d/README.md) maps up to 1 MiB of canonical decimal
   bytes into ordered points. Their five axes are separate from the
   user-selected Context Cube cell (x and y from 0 through 48, face from
   0 through 5).
2. [Nexus-27](nexus27/README.md) signs the cell and location digest and
   stores the v3 bundle in SQLite. [Kubo](ipfs/README.md) pins the digits
   as a single raw block. The stores have independent commit boundaries.
3. Before emitting a receipt, ingest runs the same checks as restore.
   Restore decodes the points, derives the CID, and compares the complete
   RFC 8785 receipt byte for byte. It verifies the archived signature and
   compares the reconstructed digits with both the signed location and
   the IPFS block. Keep the receipt unchanged, including whitespace.

The receipt is derived from signed data and has no separate signature.
A trusted signer can have multiple valid locations at one cell. Retain
the expected CID separately if selection of a specific record matters.
After a Kubo failure, retry ingest with the same key, database, cell
and response. An existing row must verify before reuse. Repeated reads
are allowed. This example does not prevent database rollback.

## Tests

Run from this directory. The optional integration test initializes a
temporary Kubo repository and checks the pin and separate CLI processes.

```sh
for dir in nexus27 ipfs babel5d; do python3 -m unittest discover -s "$dir"; done
BABEL_CGI_RESULT="$work/result.html" python3 -m unittest test_pipeline
```
