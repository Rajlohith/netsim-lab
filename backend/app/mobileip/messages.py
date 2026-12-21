"""Registration Request / Reply wire format, RFC 5944 section 3 (fixed parts and the Mobile-Home Authentication Extension).

Conformance (clause numbers are RFC 5944; see docs/RFC_5944_CONFORMANCE.md for the full matrix):
  * UDP port 434 (section 1.8). The emulator uses it. Real sockets (runtime.py, the live demo) use UNPRIVILEGED_PORT because an
    unprivileged process cannot bind ports below 1024; that is the one deliberate deviation and it is configurable.
  * Default authenticator: HMAC-MD5, 128 bits, over the UDP payload, all prior extensions and the Type, Length and SPI of the
    authentication extension (sections 3.5.1, 5.1). HMAC-SHA256 can be selected per security association (an extension: any SPI
    may be bound to any algorithm, section 3.5.1) and is NOT the default.
  * SPI 0-255 reserved (section 1.6), registration codes 0/1/128-136 (section 3.4).
Still absent: Foreign Agent extensions (33, 34), NAI, other extension types, ICMP agent discovery (docs/MOBILE_IP.md).
"""
from __future__ import annotations

import hmac
import hashlib
import ipaddress
import struct
from dataclasses import dataclass, field

TYPE_REQUEST, TYPE_REPLY = 1, 3
EXT_MH_AUTH = 32
LIFETIME_INFINITE = 0xFFFF
DEFAULT_PORT = 434                  # RFC 5944 section 1.8
UNPRIVILEGED_PORT = 4340            # real-socket tools only: ports below 1024 need privileges

# request flags (first byte after type)
FLAG_S, FLAG_B, FLAG_D, FLAG_M, FLAG_G, FLAG_R, FLAG_T, FLAG_X = 0x80, 0x40, 0x20, 0x10, 0x08, 0x04, 0x02, 0x01

# reply codes (RFC 5944 numbering for the ones used here)
CODE_ACCEPTED, CODE_ACCEPTED_NO_SIMULTANEOUS = 0, 1
CODE_HA_UNSPECIFIED, CODE_HA_ADMIN_PROHIBITED, CODE_HA_INSUFFICIENT_RESOURCES = 128, 129, 130
CODE_HA_MN_AUTH_FAILED, CODE_HA_IDENT_MISMATCH, CODE_HA_POORLY_FORMED, CODE_HA_UNKNOWN_HA = 131, 133, 134, 136
CODE_NAMES = {0: "accepted", 1: "accepted, simultaneous bindings unsupported", 128: "unspecified (HA)",
              129: "administratively prohibited", 130: "insufficient resources",
              131: "mobile node failed authentication", 133: "identification mismatch",
              134: "poorly formed request", 136: "unknown home agent"}


class MessageError(ValueError):
    pass


ALGORITHMS = {"hmac-md5": hashlib.md5, "hmac-sha256": hashlib.sha256}
DIGEST_SIZE = {"hmac-md5": 16, "hmac-sha256": 32}


@dataclass(frozen=True)
class SecurityAssociation:
    spi: int
    key: bytes
    algorithm: str = "hmac-md5"           # RFC 5944 section 3.5.1: the default every implementation MUST support

    def __post_init__(self):
        if not (256 <= self.spi <= 0xFFFFFFFF):
            raise ValueError("SPI must be in 256..2^32-1 (0-255 are reserved by RFC 5944)")
        if len(self.key) < 16:
            raise ValueError("key must be at least 16 bytes")
        if self.algorithm not in ALGORITHMS:
            raise ValueError(f"unknown algorithm {self.algorithm!r}; known: {sorted(ALGORITHMS)}")

    @property
    def digest_size(self) -> int:
        return DIGEST_SIZE[self.algorithm]

    def sign(self, data: bytes) -> bytes:
        return hmac.new(self.key, data, ALGORITHMS[self.algorithm]).digest()

    def verify(self, data: bytes, authenticator: bytes) -> bool:
        return hmac.compare_digest(self.sign(data), authenticator)


@dataclass
class RegistrationRequest:
    flags: int
    lifetime: int
    home_address: ipaddress.IPv4Address
    home_agent: ipaddress.IPv4Address
    care_of_address: ipaddress.IPv4Address
    identification: int
    spi: int | None = None
    authenticator: bytes | None = None
    signed: bytes = field(default=b"", repr=False)     # bytes covered by the authenticator (decode only)


@dataclass
class RegistrationReply:
    code: int
    lifetime: int
    home_address: ipaddress.IPv4Address
    home_agent: ipaddress.IPv4Address
    identification: int
    spi: int | None = None
    authenticator: bytes | None = None
    signed: bytes = field(default=b"", repr=False)


_REQ = struct.Struct("!BBH4s4s4sQ")      # 24 bytes
_REP = struct.Struct("!BBH4s4sQ")        # 20 bytes
_EXT = struct.Struct("!BBI")             # type, length (= 4 + authenticator), SPI


def _ip(b):
    return ipaddress.IPv4Address(b)


def _with_auth(body: bytes, sa: SecurityAssociation | None) -> bytes:
    if sa is None:
        return body
    ext = _EXT.pack(EXT_MH_AUTH, 4 + sa.digest_size, sa.spi)
    covered = body + ext
    return covered + sa.sign(covered)


def encode_request(req: RegistrationRequest, sa: SecurityAssociation | None = None) -> bytes:
    if not (0 <= req.lifetime <= 0xFFFF):
        raise MessageError("lifetime out of range")
    body = _REQ.pack(TYPE_REQUEST, req.flags, req.lifetime, req.home_address.packed,
                     req.home_agent.packed, req.care_of_address.packed, req.identification)
    return _with_auth(body, sa)


def encode_reply(rep: RegistrationReply, sa: SecurityAssociation | None = None) -> bytes:
    body = _REP.pack(TYPE_REPLY, rep.code, rep.lifetime, rep.home_address.packed, rep.home_agent.packed,
                     rep.identification)
    return _with_auth(body, sa)


def _parse_ext(data: bytes, offset: int):
    """Returns (spi, authenticator, signed_bytes) or (None, None, b'')."""
    if len(data) == offset:
        return None, None, b""
    if len(data) < offset + _EXT.size:
        raise MessageError("truncated extension")
    etype, elen, spi = _EXT.unpack_from(data, offset)
    if etype != EXT_MH_AUTH:
        raise MessageError(f"unsupported extension type {etype}")
    if elen < 4 + 16 or offset + 2 + elen != len(data):
        raise MessageError("bad extension length / trailing bytes")
    start = offset + _EXT.size
    return spi, data[start:], data[:start]


def decode_request(data: bytes) -> RegistrationRequest:
    if len(data) < _REQ.size or data[0] != TYPE_REQUEST:
        raise MessageError("not a registration request")
    _t, flags, life, home, ha, coa, ident = _REQ.unpack_from(data)
    spi, auth, signed = _parse_ext(data, _REQ.size)
    return RegistrationRequest(flags, life, _ip(home), _ip(ha), _ip(coa), ident, spi, auth, signed)


def decode_reply(data: bytes) -> RegistrationReply:
    if len(data) < _REP.size or data[0] != TYPE_REPLY:
        raise MessageError("not a registration reply")
    _t, code, life, home, ha, ident = _REP.unpack_from(data)
    spi, auth, signed = _parse_ext(data, _REP.size)
    return RegistrationReply(code, life, _ip(home), _ip(ha), ident, spi, auth, signed)


# ---- identification (timestamp method, RFC 5944 section 3.6.1.1: NTP 64-bit timestamp) ----------
NTP_UNIX_OFFSET = 2_208_988_800


def ident_from_wall_ns(wall_ns: int) -> int:
    secs, ns = divmod(wall_ns, 1_000_000_000)
    return ((secs + NTP_UNIX_OFFSET) << 32) | ((ns << 32) // 1_000_000_000)


def wall_ns_from_ident(ident: int) -> int:
    secs, frac = ident >> 32, ident & 0xFFFFFFFF
    return (secs - NTP_UNIX_OFFSET) * 1_000_000_000 + (frac * 1_000_000_000) // (1 << 32)
