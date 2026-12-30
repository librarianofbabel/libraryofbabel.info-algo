# From a Babelia image search to a verified location

The pipeline takes a saved UTF-8 response from imagesearch.cpp and returns
a canonical JSON receipt. Restoration uses the receipt, a trusted Ed25519
public key, the SQLite archive and a pinned local IPFS block. The output
is the exact decimal location with no trailing newline. It does not
regenerate the image or authenticate the source of the CGI response.

## Run offline (default)

Use Python 3.12, Git, Kubo on PATH and OpenSSL. Follow the
[SDK installation instructions](nexus27/README.md) in a fresh environment.
The standalone public receipt SDK is separately licensed under NBEP 3.1.
The original v3 adapter remains available for existing archives.
See the [CGI fixture](nexus27/README.md) to build imagesearch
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

## Live IPFS with two peers

Pass the local Kubo RPC port before the database argument to use a
running daemon. Use the API port, not the gateway or swarm port. Only
loopback RPC is supported. Each machine runs its own Kubo daemon.
A networked daemon may advertise or serve the location to other peers.
Use only data you intend to share.

On the sender, with the same key and response setup as above and a
separate running Kubo repository, run the following.

```sh
python3 pipeline.py --api-port 5001 sender.db 48 48 5 ingest "$work/private.pem" \
    < "$work/result.html" > receipt.json
```

Give the receiver the unchanged receipt, a consistent snapshot of the
closed sender.db, and an independently trusted public key. Keep the
private key on the sender. The archive contains the location too, so
use a dedicated database for this exchange. No Kubo repository is copied.
Connect the receiver to the sender's reachable swarm multiaddress,
including its peer ID. Use the receiver's own RPC port here.

```sh
python3 pipeline.py --api-port 5001 receiver.db 48 48 5 restore public.pem --direct-peer "$SENDER_MULTIADDR" \
    < receipt.json > restored.txt
```

Use a trusted direct address such as
`/ip4/192.0.2.2/tcp/80/ws/p2p/PEER_ID` with real values substituted.
The optional --direct-peer flag checks for a non-circuit connection to
that peer, dials if necessary and checks again before fetching. It does
not constrain Bitswap to a particular source. Use peer ledgers for that
evidence. Omit the flag for ordinary discovery or offline recovery.

A successful swarm connect can still leave only a limited relay path.
For relay-only failures, use a reachable swarm listener and an isolated
receiver with relay transport disabled. On a new, stopped test repository
set `ipfs config --json Swarm.Transports.Network.Relay false` and
`ipfs config --json Swarm.RelayClient.Enabled false` before daemon
startup. Keep public DHT routing enabled. Never expose RPC for this.
See the [cross-ISP test](PUBLIC-IPFS.md#cross-isp-validation).

Restore requires a successful Kubo read even when the signed archive is
available. To retain the block on the receiver, pin the verified receipt
CID with `ipfs pin add` on that node. A read alone can leave it eligible
for garbage collection.

## Verification and retries

1. [Babel 5D](babel5d/README.md) maps up to 1 MiB of canonical decimal
   bytes into ordered points. Their five axes are separate from the
   user-selected Context Cube cell (x and y from 0 through 48, face from
   0 through 5).
2. [Nexus-27](nexus27/README.md) signs the cell and location digest and
   stores the signed bundle in SQLite. [Kubo](ipfs/README.md) pins the digits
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

For a live integration run, set BABEL_LIVE_CGI to the saved response.
This test uses Kubo 0.32.1 and creates two temporary repositories with
different peer IDs, loopback-only listeners and no bootstrap peers,
mDNS or DHT routing. It checks that the block starts absent, measures
the exact Bitswap bytes received, pins the result and repeats restore
after shutting down the sender. Both nodes run on one host. The test
does not use public gateways or test public network reachability.

```sh
BABEL_LIVE_CGI="$work/result.html" python3 -m unittest -v test_live
```

## Explore content and state addresses

[Try the public read-only demo on Apex1](https://pqr.info/babel5d/).

The [Silk Road routing example](srrp/README.md) compares independently
signed reconstructions in a read-only dashboard. See the [Apex1 validation
report](srrp/VALIDATION.md) for deployment results.
