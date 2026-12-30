# Apex1 CAS/SAC validation

On 2026-12-30 UTC the private Apex1 deployment was checked from TED.
The persistent example runs in a non-root Docker container with a
read-only corpus mount, a persistent offline Kubo volume, a health
check and an unless-stopped restart policy. The original dashboard stays on the private network.
A [separate public service](https://pqr.info/babel5d/) on Apex1 uses
the generated example index described below. It is not a public IPFS gateway. The [public
IPFS transfer](../PUBLIC-IPFS.md#cross-isp-validation) was a separate test.

The deployed adapter uses the Go SRRP mesh engine to select two logical
stores. At startup it checks the pinned manifest, restores both signed
Babel bundles against distinct pinned keys, reproduces the geometry and
checks the pinned IPFS bytes. The invariant data is a fixed InvariantDB
snapshot. No ticket state, credentials or private records are included
in this pull request.

| Collection | Records |
| --- | ---: |
| Roots | 11 |
| Trunks | 8 |
| Leaves | 90 |
| Buoys | 90 |
| CIC edges | 720 |
| Signed Babel reconstructions | 2 |
| Total | 921 |

The two signed histories yielded one state for the same 961,760 digits,
25,310 points and cell (48, 48, 5). The combined index had 920 states.
Eleven byte-identical root/leaf pairs required an explicit role.

## Checks against the deployed snapshot

* The service reported healthy and the corpus fingerprint stayed the
  same across a container restart. The recursive pin survived.
* The client exercised 28 lookups covering content, state, lineage and
  routing addresses, plus two unknown-address checks.
* A separate process recomputed all 921 route encodings. It confirmed
  the 11 ambiguous contents and rejection of invalid route lengths,
  an invalid alphabet, an unknown prefix, a wrong signer, altered
  geometry and corrupted content. A missing router did not trigger
  a fallback.

## Public reproduction

The included generated fixture has the same collection counts and
ambiguity cases. It does not reproduce private data or its fingerprint.
Five integration tests passed. With the black-image CGI response the
local server reproduced 961,760 digits and 25,310 points. Its 28 lookups
and two misses passed before and after restart with an unchanged local
fingerprint. Independent initializations produce different lineages.

## Public endpoint

The HTTPS service accepts GET and HEAD. Tests of content, state,
lineage and route resolution returned the expected records. Ambiguous
content returned 409, unknown addresses returned 404, and POST, PUT,
PATCH and DELETE to the resolver returned 405. The public index matched
the exported fixture after redeployment. The service resolves routes
at request time. Signature and offline IPFS checks ran at export time.

### Python verification on 2026-12-30 UTC

The standard-library verifier identified itself as Babel5D-Validator/1.0.
It checked 921 route encodings against the state digests, 920 distinct
states, 36 distinct resolver keys including all 11 ambiguous hashes,
two missing keys, HEAD and four rejected write methods. The index
matched before and after the requests. The same lookup checks passed
on the local full-size fixture before and after restarting the server.

This validates the published metadata and routing behavior. The public
endpoint does not provide private bundles for signature revalidation.
