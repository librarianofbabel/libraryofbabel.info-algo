"""Store canonical Babelia decimal digits as a pinned IPFS raw block."""
import argparse
import base64
import hashlib
import subprocess
import sys

LIMIT = 1 << 20


def cid_for(data):
    if not data.isdigit() or len(data) > LIMIT or data.startswith(b"0") and len(data) > 1:
        raise ValueError("expected 1Ã¢â‚¬â€œ1048576 canonical decimal bytes without a newline")
    # CIDv1, raw codec, sha2-256, 32-byte digest. Each varint fits one byte.
    payload = bytes([1, 0x55, 0x12, 32]) + hashlib.sha256(data).digest()
    return "b" + base64.b32encode(payload).decode("ascii").lower().rstrip("=")


def target_for(api_port):
    target = "--offline"
    if api_port is not None:
        if type(api_port) is not int or not 1 <= api_port <= 65535:
            raise ValueError("invalid Kubo RPC port")
        target = f"--api=/ip4/127.0.0.1/tcp/{api_port}"
    return target


def ensure_direct(api_port, address):
    """Dial a trusted peer if necessary and verify the actual connection."""
    route, sep, peer = address.rpartition("/p2p/")
    if (api_port is None or not sep or not route.startswith("/")
            or "/p2p-circuit" in route or not peer.isascii() or not peer.isalnum()):
        raise ValueError("supply a live API port and direct /.../p2p/PEER address")
    cmd = ["ipfs", target_for(api_port), "--timeout=12s", "swarm"]

    def connected():
        peers = subprocess.check_output(cmd + ["peers"], timeout=15).decode()
        return any(line.endswith("/p2p/" + peer) and "/p2p-circuit" not in line
                   for line in peers.splitlines())

    try:
        if connected():
            return
        subprocess.check_output(cmd + ["connect", address], timeout=15)
        if connected():
            return
    except subprocess.SubprocessError as exc:
        raise ConnectionError("direct dial failed. Check the peer's swarm listener "
                              "or dial this node from the reachable side") from exc
    raise ConnectionError("no direct path confirmed. A relay alone may not carry Bitswap")


def kubo(*args, data=b"", api_port=None):
    return subprocess.run(["ipfs", target_for(api_port), "block", *args], input=data,
                          stdout=subprocess.PIPE, check=True, timeout=60).stdout


def put(data, *, api_port=None):
    expected = cid_for(data)
    actual = kubo("put", "--cid-codec=raw", "--mhtype=sha2-256", "--pin",
                  data=data, api_port=api_port).decode("ascii").strip()
    if actual != expected:
        raise ValueError("unexpected CID from Kubo")
    return actual


def get(cid, *, api_port=None):
    if len(cid) != 59 or not cid.startswith("bafkrei") or not cid.isalnum():
        raise ValueError("expected a base32 raw SHA-256 CIDv1")
    data = kubo("get", cid, api_port=api_port)
    if cid_for(data) != cid:
        raise ValueError("location does not match requested CID")
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("put")
    commands.add_parser("cid")
    commands.add_parser("get").add_argument("cid")
    args = parser.parse_args()
    if args.command == "get":
        sys.stdout.buffer.write(get(args.cid))
    else:
        data = sys.stdin.buffer.read(LIMIT + 1)
        print(put(data) if args.command == "put" else cid_for(data))
