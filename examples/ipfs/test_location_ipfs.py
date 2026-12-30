import unittest
from unittest.mock import patch

from location_ipfs import LIMIT, cid_for, get, put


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
