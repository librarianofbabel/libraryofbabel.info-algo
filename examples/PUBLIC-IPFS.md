# Two-host public IPFS validation

On 2026-12-30 UTC, two physical Windows hosts ran the pipeline at
commit `d5f9527` with Kubo 0.32.1, independent repositories and distinct
peer identities. TED ran Python 3.12 and MAX ran Python 3.14. Both used
the external CASSIOPIA SDK. RPC stayed on loopback. Both nodes joined
the public swarm in DHT client mode with mDNS disabled.

## Result

| Check | Observation |
| --- | --- |
| Input | Saved imagesearch.cpp response for a generated black 640 Ã— 416 PPM |
| Signed cube cell | (48, 48, 5) |
| Geometry | 25,310 ordered points |
| Public provider lookup on MAX | Returned TED's peer ID before direct connection |
| MAX before restore | CID absent from local refs, zero received blocks |
| TED per-peer Bitswap ledger | One exchange, 961,760 bytes sent to MAX |
| MAX aggregate Bitswap counters | Increased by one block and 961,760 bytes |
| MAX live restore | Length and SHA-256 matched source |
| MAX offline restore | Recursive pin present, byte-identical to live output with both daemons stopped |

Raw CIDv1 of the synthetic digits

```
bafkreiewjw6e6n3bkn5y2j5bqqkxotr3hfetvlun3wohkpm4c37lzgq7qy
```

SHA-256 of the 961,760 ASCII digits without a trailing newline

```
964dbc4f3761537b8d27a18415774e3b39493aae8ddd9c753d9c16febc9a1f86
```

## What crossed the network

TED signed the location and ingested the digits into live Kubo. The
receipt, closed SQLite snapshot and verification key went separately
over authenticated SSH. The public key fingerprint was checked before
restore. No private signing key or Kubo blockstore was transferred.
Both the receipt and archive contain recoverable location data.
The missing local CID and the Bitswap deltas establish that the restore
also fetched the raw block from IPFS.

The explicit provider announcement timed out, but MAX's public
`routing findprovs` lookup returned TED. A circuit relay connected but
the first read timed out at 60 seconds with zero bytes received.
After enabling IPv6 swarm listeners, both peers dialed each other's
globally routable QUIC-v1 addresses. The successful data path stayed on
their shared IPv6 /64. This validates public discovery and a direct
two-host exchange. It does not establish cross-ISP delivery, relay
throughput, public gateway availability or long-term availability.
The temporary daemons were stopped after the test.

## Repeating the checks

Follow the [live instructions](README.md#live-ipfs-with-two-peers) with
dedicated repositories and only a fixture approved for public release.
Before connecting the peers, run `ipfs routing findprovs -n 1 CID` on
the receiver and compare with the sender's peer ID. Check `ipfs refs local`
for absence of the CID. Capture `ipfs stats bitswap` before and after
restore and `ipfs swarm peers` during transfer. Check the sender's
`ipfs bitswap ledger RECEIVER_PEER_ID` promptly, while connected.
Pin the CID on the receiver, stop both test daemons and rerun restore
without --api-port, using the receiver's original IPFS_PATH.
Compare the output with the live result and the source digest.

## Cross-ISP validation

On 2026-12-30 UTC a separate run used two public networks. Apex1
(Data Room, AS19624) signed and served the location. TED (T-Mobile USA,
AS21928) verified and restored it. Each host independently reported its
egress network through ipinfo.io/org. Kubo 0.32.1 ran on both hosts.

1. TED reran the local CGI with the generated black PPM. Apex1 verified
   the expected digest before signing the 961,760 digits at (48, 48, 5).
   It pinned the raw block in a fresh Kubernetes pod. The signer used
   a temporary loopback port forward to the pod's local RPC endpoint.
2. TED received the 25,310-point receipt, closed database and public
   verification key over authenticated SSH. SHA-256 checks matched on
   all three files. No private key or blockstore was copied.
3. The public provider lookup returned both an older provider record
   and Apex1. The first TCP listener timed out. An apparent successful
   swarm dial showed only a circuit connection. The new --direct-peer
   check rejected it before waiting for a block.
4. The receiver restarted with relay transport and relay client disabled.
   Apex1 exposed a temporary WebSocket swarm listener behind an HTTP
   reverse proxy. The receiver used its public IPv4 multiaddress with
   TCP port 80, ws and the expected peer ID. This was a libp2p connection,
   not an HTTP gateway download. The prior test connection was disconnected
   before invoking restore so the pipeline performed the dial itself.
5. TED started with the CID absent and zero received blocks. Its Bitswap
   counters increased by exactly one block and 961,760 bytes. Apex1's
   ledger for TED showed one exchange and 961,760 bytes sent. The live
   output matched the original digits byte for byte and had the SHA-256
   and CID listed above.
6. TED pinned the result. After removing the Apex1 pod and public routes
   and stopping TED's daemon, offline restore matched both the live output
   and the original. The temporary endpoint is no longer available.

This resolves the observed timeout by establishing a direct public path.
It does not demonstrate bulk transfer over a limited circuit relay.
See the [libp2p discussion of relay limits](https://github.com/libp2p/docs/issues/387).
