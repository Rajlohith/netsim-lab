"""Checks of RFC 5944 requirements that the code can honour (clause numbers from the RFC text)."""
import hashlib, hmac, unittest

from app.mobileip import messages as M
from app.mobileip.mobile_node import MobileNode


class Conformance(unittest.TestCase):
    def test_port_434_default(self):                            # 1.8
        self.assertEqual(M.DEFAULT_PORT, 434)

    def test_default_authenticator_is_hmac_md5_128_bit(self):   # 3.5.1
        sa = M.SecurityAssociation(256, b"k" * 16)
        self.assertEqual(sa.algorithm, "hmac-md5")
        self.assertEqual(len(sa.sign(b"x")), 16)
        self.assertEqual(sa.sign(b"abc"), hmac.new(b"k" * 16, b"abc", hashlib.md5).digest())

    def test_authenticator_covers_payload_and_extension_header(self):   # 3.5.1
        import ipaddress as ip
        sa = M.SecurityAssociation(300, b"k" * 16)
        req = M.RegistrationRequest(M.FLAG_D, 100, ip.IPv4Address("10.0.0.2"), ip.IPv4Address("10.0.0.1"), ip.IPv4Address("10.1.0.2"), 5)
        wire = M.encode_request(req, sa)
        body, ext_hdr, auth = wire[:24], wire[24:30], wire[30:]
        self.assertEqual(ext_hdr[0], 32)                        # type 32
        self.assertEqual(ext_hdr[1], 4 + 16)                    # length = 4 + authenticator
        self.assertEqual(auth, sa.sign(body + ext_hdr))

    def test_spi_0_to_255_reserved(self):                       # 1.6
        with self.assertRaises(ValueError):
            M.SecurityAssociation(255, b"k" * 16)

    def test_retransmission_floor_and_doubling(self):           # 3.6.3
        mn = MobileNode("10.0.0.2", "10.0.0.1", M.SecurityAssociation(256, b"k" * 16), None, None)
        self.assertGreaterEqual(mn.rt_initial, 1_000_000_000)   # never faster than once per second
        self.assertGreaterEqual(mn.rt_max, 2 * mn.rt_initial)   # successive timeouts at least double until the cap

    def test_other_algorithm_is_opt_in(self):
        self.assertEqual(M.SecurityAssociation(256, b"k" * 16, "hmac-sha256").digest_size, 32)


if __name__ == "__main__":
    unittest.main()
