import unittest
from unittest.mock import patch

from location_ipfs import LIMIT, cid_for, ensure_direct, get, put


class TestLocation(unittest.TestCase):
    def test_cid(self):
        self.assertEqual(cid_for(b"123"),
                         "bafkreifgmwsfsiccf6ouc7sim7x5yt5yubfb6p77d6qh5gmoq337pit24m")
        self.assertEqual(len(cid_for(b"9" * LIMIT)), 59)

    def test_reject_invalid(self):
        for bad in (b"", b"00", b"-1", b"9\n", b"9" * (LIMIT + 1)):
            with self.assertRaises(ValueError):
                cid_for(bad)

    @patch("location_ipfs.kubo")
    def test_substitution(self, kubo):
        kubo.return_value = b"124"
        with self.assertRaises(ValueError):
            get(cid_for(b"123"))
        kubo.return_value = cid_for(b"124").encode()
        with self.assertRaises(ValueError):
            put(b"123")

    @patch("location_ipfs.subprocess.check_output")
    def test_relay_only_after_successful_dial(self, run):
        relay = b"/ip4/192.0.2.1/tcp/4001/p2p/r/p2p-circuit/p2p/target"
        run.side_effect = [relay, b"success", relay]
        with self.assertRaisesRegex(ConnectionError, "no direct path"):
            ensure_direct(5001, "/ip4/192.0.2.2/tcp/80/ws/p2p/target")
        self.assertEqual(run.call_count, 3)

    @patch("location_ipfs.subprocess.check_output")
    def test_existing_direct_peer(self, run):
        run.return_value = b"/ip4/192.0.2.2/tcp/80/ws/p2p/target"
        ensure_direct(5001, run.return_value.decode())
        run.assert_called_once()

    @patch("location_ipfs.subprocess.check_output")
    def test_reject_invalid_direct_target(self, run):
        for port, addr in ((None, "/ip4/192.0.2.2/tcp/80/ws/p2p/target"),
                           (5001, "/p2p/r/p2p-circuit/p2p/target"),
                           (5001, "--help")):
            with self.assertRaises(ValueError):
                ensure_direct(port, addr)
        run.assert_not_called()
