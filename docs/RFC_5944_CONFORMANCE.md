# RFC 5944 conformance matrix (Mobile IPv4)

Checked against the RFC text (sections 1.3, 1.6, 1.8, 2.4.2, 3.2-3.6.3). Tests: `backend/tests/test_rfc5944_conformance.py`.
This is **not** a full implementation of the RFC. It is a Mobile IPv4 home agent / mobile node with co-located care-of address.

| RFC 5944 | Requirement | Status |
|---|---|---|
| 1.8 | Registration messages on UDP port 434 | **Met** in the emulator. Real-socket tools use 4340 (unprivileged) |
| 3.3, 3.4 | Request / Reply field layout, flags, reply codes | **Met** for the co-located mode subset (D flag required; M, G, T answered with 128) |
| 3.5.1 | Default authenticator HMAC-MD5, 128 bit, over UDP payload + prior extensions + Type, Length, SPI | **Met** (was HMAC-SHA256). SHA-256 is optional per SPI |
| 1.6 | SPI 0-255 reserved | **Met** |
| 3.6.3 | Minimum time between requests 1 s; each timeout at least twice the previous | **Met** (1, 2, 4, 8 s cap) |
| 1.3, 2.4.2, 3.6 | Mobile node must not register more than once per second on average | **Met by schedule**: dwell floor 1 s; validated in campaigns |
| 3.6.1.2 | Lifetime default 1800 s if no other source | Not applied: runs use 30 s so re-registration is exercised. Parameter, not a violation |
| 3.6.2.1 | Compare low-order 32 bits of Identification of the reply | Partly: the full 64 bits are compared (stricter) |
| 5.7.1 | Timestamp replay protection, allowed time difference | Implemented, 7 s window. **Default not re-read from the RFC in this session: verify** |
| 2.1-2.4 | ICMP agent advertisement / solicitation, move detection | **Absent**. Movement is detected from the link-layer event, which the RFC permits (2.4.2 "other mechanisms", Appendix A) |
| 3.7, 3.5.3, 3.5.4 | Foreign agents, Mobile-Foreign and Foreign-Home authentication | **Absent** |
| 4.6 | Proxy ARP and gratuitous ARP at the home agent | **Absent** (home network is virtual; 2.3 treats a virtual home network as always away from home) |
| 4.2.3, RFC 2003 | IP-in-IP tunnelling | Implemented |
| RFC 3024 | Reverse tunnelling | Absent |

Route optimisation was removed: the only standardised route optimisation is Mobile IPv6 Return Routability (RFC 6275), which needs IPv6 mobility headers that the IPv4 emulator cannot carry, and no verified IPv4 source exists to model it on.
