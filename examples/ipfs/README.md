# Offline IPFS storage for Babelia locations

Save the decimal value of the hidden location input emitted by
imagesearch.cpp as location.txt with no whitespace or final newline.
This Python 3 example stores just those digits, not the image or HTML.
It also accepts the verified output of a separate location archive.

Use a dedicated local Kubo repository with no running daemon. Tested with
Kubo 0.32.1. Run from this directory with ipfs on PATH.

```sh
export IPFS_PATH=$(mktemp -d)
ipfs init --empty-repo
python3 location_ipfs.py cid < location.txt
cid=$(python3 location_ipfs.py put < location.txt)
python3 location_ipfs.py get "$cid" > restored.txt
cmp location.txt restored.txt
python3 -m unittest
```

The cid command works without Kubo. A single raw block (up to 1 MiB)
makes the CID independent of UnixFS chunking. The example checks the
CIDv1 against the local SHA-256 digest on both writes and reads.
A pin retains the block in this repository until unpinned. Keep the
repository if you need the data later. Offline operation provides no
replication. Starting a networked daemon with this repository could
expose the location. Anyone with the digits can compute the same CID.
