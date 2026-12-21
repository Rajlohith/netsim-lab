"""Research-grounded parameters and stochastic models for the mobility emulator.

WHY THIS MODULE EXISTS
    Every number that drives a result must either come from a cited source or be declared an ASSUMPTION. Nothing in here
    is a silent default. `PARAMS` is the registry; `tests/test_research_params.py` checks that every entry names a
    source and that the models below reproduce the published figures they are calibrated to.

    `verified=True` means the number was read from the source text while this module was written. `verified=False`
    means it was taken from memory or derived and must be checked against the paper before it is quoted.

WHAT IS RANDOM, AND WHY
    * Link-layer handoff delay (the start of every blackout): bounded scan model + exponential residual, calibrated to the
      mean and standard deviation measured by Mishra, Shin & Arbaugh (2003). See `L2Handoff`.
    * Wireless packet loss: continuous-time Gilbert-Elliott channel. Good and bad sojourn times are EXPONENTIAL (the
      continuous-time counterpart of the geometric burst lengths of the discrete Gilbert-Elliott model); parameters from
      Nielsen, Leyva-Mayorga & Popovski (2019). See `GilbertElliott`.
    * Time between handoffs (cell residence / dwell time): shifted EXPONENTIAL, the standard analytical assumption in the
      mobility literature, with the 1 s floor RFC 5944 assumes. See `exponential_dwell_s`.
    Everything else (registration round trip, retransmissions, tunnelling) is not drawn from a distribution: it follows
    from the protocol and the path delays.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass

# --------------------------------------------------------------------------------------------------------------------
# Sources
# --------------------------------------------------------------------------------------------------------------------
SOURCES = {
    "rfc5944": {
        "cite": "C. Perkins (ed.), IP Mobility Support for IPv4, Revised, RFC 5944, IETF, November 2010.",
        "url": "https://www.rfc-editor.org/rfc/rfc5944", "verified": True,
        "note": "Sections 1.3, 1.8, 2.4.2, 3.2, 3.5.1, 3.6, 3.6.1.2, 3.6.3 read in full text. Sections 4.6 (ARP) and 5.7.1 "
                "(replay window default) were NOT read in this session."},
    "mishra2003": {
        "cite": "A. Mishra, M. Shin, W. Arbaugh, An Empirical Analysis of the IEEE 802.11 MAC Layer Handoff Process, "
                "ACM SIGCOMM Computer Communication Review 33(2):93-102, April 2003.",
        "url": "https://cs.uwaterloo.ca/~brecht/courses/856/readings/handoff/empirical-analysis-of-handoff.pdf",
        "verified": True,
        "note": "Quoted numbers read from the paper text. The paper does not state a distribution family."},
    "nielsen2019": {
        "cite": "J. J. Nielsen, I. Leyva-Mayorga, P. Popovski, Reliability and Error Burst Length Analysis of Wireless "
                "Multi-Connectivity, arXiv:1909.03875, 2019 (Tables I and II; Section IV).",
        "url": "https://arxiv.org/abs/1909.03875", "verified": True,
        "note": "One campus, high-SNR, 128-byte UDP packet every 100 ms; 'lost' means later than the stated deadline "
                "(MAC retransmissions hid real losses). The authors call the findings indicative, not generic."},
    "gilbert1960": {"cite": "E. N. Gilbert, Capacity of a burst-noise channel, Bell System Technical Journal 39(5):1253-1265, 1960.",
                    "url": "https://doi.org/10.1002/j.1538-7305.1960.tb03959.x", "verified": True, "note": "Two-state burst-noise model."},
    "elliott1963": {"cite": "E. O. Elliott, Estimates of error rates for codes on burst-noise channels, Bell System Technical Journal 42(5):1977-1997, 1963.",
                    "url": "https://doi.org/10.1002/j.1538-7305.1963.tb00955.x", "verified": True, "note": "Adds errors in the good state."},
    "hong1986": {"cite": "D. Hong, S. S. Rappaport, IEEE Trans. Vehicular Technology 35(3):77-92, 1986.",
                 "url": "https://doi.org/10.1109/T-VT.1986.24076", "verified": True,
                 "note": "Handoff traffic model. That it assumes exponential residence times is taken from tvt2017, not read in the original."},
    "yajnik1999": {
        "cite": "M. Yajnik, S. Moon, J. Kurose, D. Towsley, Measurement and modelling of the temporal dependence in packet "
                "loss, IEEE INFOCOM 1999.",
        "url": "", "verified": False,
        "note": "Cited by Nielsen et al. as the method for estimating the Gilbert model from traces; not read directly."},
    "tvt2017": {
        "cite": "Modeling and Analysis of Channel Holding Time and Handoff Rate for Packet Sessions in All-IP Cellular "
                "Networks, IEEE Trans. Vehicular Technology 66(4):3331, April 2017.",
        "url": "https://ueaeprints.uea.ac.uk/66048/1/Accepted_manuscript.pdf", "verified": True,
        "note": "States that exponential cell residence time is a common assumption chosen for analytical tractability "
                "(first used for cellular telephone traffic by Hong and Rappaport)."},
    "waterloo2004": {
        "cite": "GSM/GPRS packet delay and loss analysis, University of Waterloo TR CS-2004-08.",
        "url": "https://cs.uwaterloo.ca/research/tr/2004/08/TR-CS-2004-08.pdf", "verified": True,
        "note": "Notes that the real cell residence time may not be exponential."},
    "sensors2022": {
        "cite": "Packet Loss Characterization Using Cross Layer Information and HMM for Wi-Fi Networks, Sensors 22(22):8592, 2022.",
        "url": "https://mdpi.com/1424-8220/22/22/8592", "verified": True,
        "note": "Gilbert-Elliott is the most used loss model, but two-state Markov models fail to reproduce heavy-tailed "
                "loss runs of real 802.11 traces."},
    "rfc1122": {"cite": "RFC 1122, Requirements for Internet Hosts - Communication Layers, 1989.", "url": "https://www.rfc-editor.org/rfc/rfc1122",
                "verified": True, "note": "Section 4.2.3.5 values read as quoted in RFC 5482."},
    "rfc6298": {"cite": "RFC 6298, Computing TCP's Retransmission Timer, 2011.", "url": "https://www.rfc-editor.org/rfc/rfc6298", "verified": True,
                "note": "Sections 2.1-2.5, 5.5, 5.7 read."},
    "rfc5681": {"cite": "RFC 5681, TCP Congestion Control, 2009.", "url": "https://www.rfc-editor.org/rfc/rfc5681", "verified": True,
                "note": "Fast retransmit threshold as quoted in RFC 6582."},
    "assumption": {
        "cite": "No source found. Modelling choice of this project.", "url": "", "verified": False,
        "note": "Replace with a measurement or keep as an explicitly labelled assumption."},
}

# --------------------------------------------------------------------------------------------------------------------
# Parameter registry (id -> value, unit, source, kind, note)
#   kind: "literature" = value taken from the source, "derived" = computed from source values (formula in note),
#         "standard" = fixed by an RFC clause, "scenario" = chosen by the experimenter and swept, "assumption" = unsourced.
# --------------------------------------------------------------------------------------------------------------------
PARAMS = {
    # ---- RFC 5944 ----------------------------------------------------------------------------------------------
    "mip.udp_port": dict(value=434, unit="", source="rfc5944", kind="standard", note="Section 1.8: well-known UDP port 434."),
    "mip.auth_default": dict(value="HMAC-MD5 (128-bit)", unit="", source="rfc5944", kind="standard",
                             note="Section 3.5.1: default authentication algorithm; every implementation MUST implement it."),
    "mip.spi_min": dict(value=256, unit="", source="rfc5944", kind="standard", note="Section 1.6: SPI 0-255 reserved."),
    "mip.min_registration_interval_s": dict(value=1.0, unit="s", source="rfc5944", kind="standard",
                                           note="Sections 1.3, 2.4.2, 3.6.3: a mobile node MUST NOT register more often than once per "
                                                "second on average; minimum time between requests MUST NOT be below 1 s."),
    "mip.retransmit_backoff": dict(value=2.0, unit="x", source="rfc5944", kind="standard",
                                   note="Section 3.6.3: each successive timeout SHOULD be at least twice the previous."),
    "mip.retransmit_floor_ms": dict(value=100.0, unit="ms", source="rfc5944", kind="standard",
                                    note="Section 3.6.3: minimum timeout covers 2 x RTT plus at least 100 ms of processing."),
    "mip.lifetime_default_s": dict(value=1800, unit="s", source="rfc5944", kind="standard",
                                   note="Section 3.6.1.2: default ICMP Router Advertisement lifetime of 1800 s MAY be used "
                                        "when the care-of address source gives no lifetime."),
    # ---- Mishra et al. 2003 (IEEE 802.11b handoff measurements) --------------------------------------------------
    "l2.cisco340.channels": dict(value=11, unit="", source="mishra2003", kind="literature", note="Section 5.2: Cisco 340 STA sends 11 probe requests, one per channel."),
    "l2.min_channel_time_ms": dict(value=17.0, unit="ms", source="mishra2003", kind="literature", note="Section 5.2: MinChannelTime 'around 17 ms' for the Cisco NIC."),
    "l2.max_channel_time_ms": dict(value=38.0, unit="ms", source="mishra2003", kind="literature", note="Section 5.2: MaxChannelTime 'around 38 ms' for the Cisco NIC."),
    "l2.cisco340.mean_ms": dict(value=399.8, unit="ms", source="mishra2003", kind="literature", note="Section 5.3: average 399.8 ms for 11 probe requests."),
    "l2.cisco340.std_ms": dict(value=63.2, unit="ms", source="mishra2003", kind="literature", note="Section 4: largest reported standard deviation (Cisco STA on Cisco AP). Check Fig. 8 that mean and std belong to the same bar."),
    "l2.probe_share": dict(value=0.90, unit="", source="mishra2003", kind="literature", note="Section 4: probe delay is more than 90 % of the handoff; authentication and reassociation are not added here (<10 %)."),
    # ---- Nielsen et al. 2019 (Wi-Fi Gilbert-Elliott) -------------------------------------------------------------
    "wifi.ge.step_ms": dict(value=100.0, unit="ms", source="nielsen2019", kind="literature", note="Section IV: one probe every 100 ms; p and r are per probe."),
    "wifi.ge.p_995": dict(value=0.00394534, unit="", source="nielsen2019", kind="literature", note="Table II, Wi-Fi, 0.995 success (deadline 92.9 ms): P(good -> bad)."),
    "wifi.ge.r_995": dict(value=0.774916, unit="", source="nielsen2019", kind="literature", note="Table II, Wi-Fi, 0.995 success: P(bad -> good)."),
    "wifi.ge.p_95": dict(value=0.0499014, unit="", source="nielsen2019", kind="literature", note="Table II, Wi-Fi, 0.95 success (deadline 39.6 ms)."),
    "wifi.ge.r_95": dict(value=0.946788, unit="", source="nielsen2019", kind="literature", note="Table II, Wi-Fi, 0.95 success."),
    "wifi.one_way_ms": dict(value=5.0, unit="ms", source="nielsen2019", kind="literature", note="Section IV: Wi-Fi one-way uplink latency down to 5 ms for 90 % of packets (a 90th percentile, not a median)."),
    "wifi.rate_mbit": dict(value=11.0, unit="Mbit/s", source="mishra2003", kind="literature", note="Section 1: 802.11b, up to 11 Mbit/s."),
    # ---- TCP (RFC 6298, RFC 1122, RFC 5681); tests/test_research_models.py checks TcpLiteStack uses exactly these ------------------
    "tcp.initial_rto_s": dict(value=1.0, unit="s", source="rfc6298", kind="standard", note="Section 2.1."),
    "tcp.min_rto_s": dict(value=1.0, unit="s", source="rfc6298", kind="standard", note="Section 2.4: RTO below 1 s is rounded up to 1 s (SHOULD)."),
    "tcp.max_rto_s": dict(value=60.0, unit="s", source="rfc6298", kind="standard", note="Section 2.5: a maximum MAY be used provided it is at least 60 s."),
    "tcp.syn_rto_s": dict(value=3.0, unit="s", source="rfc6298", kind="standard", note="Section 5.7: after a SYN timeout RTO is 3 s when data transmission begins."),
    "tcp.r1_retransmissions": dict(value=3, unit="", source="rfc1122", kind="standard", note="4.2.3.5: R1 corresponds to at least 3 retransmissions; TCP should inform the application."),
    "tcp.r2_data_s": dict(value=100.0, unit="s", source="rfc1122", kind="standard", note="4.2.3.5: R2 at least 100 s (value as quoted in RFC 5482)."),
    "tcp.r2_syn_s": dict(value=180.0, unit="s", source="rfc1122", kind="standard", note="R2 for SYN segments at least 3 minutes (as quoted in RFC 5482)."),
    "tcp.dupack_threshold": dict(value=3, unit="", source="rfc5681", kind="standard", note="Section 3.2: fast retransmit on the third duplicate ACK."),
    # ---- derived -------------------------------------------------------------------------------------------------
    "wifi.loss_percent_995": dict(value=None, unit="%", source="nielsen2019", kind="derived", note="100 * p/(p+r) with the 0.995 pair."),
    "wifi.mean_bad_ms_995": dict(value=None, unit="ms", source="nielsen2019", kind="derived", note="step_ms / r with the 0.995 pair."),
    # ---- scenario (chosen and swept) -----------------------------------------------------------------------------
    "mobility.mean_dwell_s": dict(value=3.0, unit="s", source="assumption", kind="scenario", note="Mean time between handoffs for the shifted-exponential model. Depends on walking speed and cell size; no source chosen. Sweep it."),
    "mobility.dwell_floor_s": dict(value=1.0, unit="s", source="rfc5944", kind="standard", note="Section 1.3: nodes assumed not to move more often than once per second."),
    "path.cn_ha_ms": dict(value=5.0, unit="ms", source="assumption", kind="scenario", note="Wired topology delay. Not measured; sweep 'ha_distance_ms'."),
    "path.ha_an_ms": dict(value=10.0, unit="ms", source="assumption", kind="scenario", note="Wired topology delay (HA to access router). Not measured."),
    "ha.processing_ms": dict(value=1.0, unit="ms", source="assumption", kind="assumption", note="Home Agent registration processing time. No measurement found. RFC 5944 3.6.3 plans for up to 100 ms; sweep 0-100 ms."),
}


def _derive():
    p, r = PARAMS["wifi.ge.p_995"]["value"], PARAMS["wifi.ge.r_995"]["value"]
    PARAMS["wifi.loss_percent_995"]["value"] = round(100.0 * p / (p + r), 4)
    PARAMS["wifi.mean_bad_ms_995"]["value"] = round(PARAMS["wifi.ge.step_ms"]["value"] / r, 3)


_derive()


def param(key: str):
    return PARAMS[key]["value"]


# --------------------------------------------------------------------------------------------------------------------
# Link-layer handoff delay
# --------------------------------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class L2Handoff:
    """IEEE 802.11 active scan: for each of `channels` channels wait MinChannelTime, or MaxChannelTime when a probe response
    or traffic is heard (Mishra et al. section 5.1), plus an exponential residual for what the scan structure does not
    explain (driver and firmware variation). The two free parameters (`p_busy`, `extra_mean_ms`) are solved so that the
    model's mean and standard deviation equal the published ones; see `calibrate`. The paper reports no distribution
    family, so the exponential residual is a modelling choice, named as such."""
    name: str
    channels: int
    min_ms: float
    max_ms: float
    p_busy: float
    extra_mean_ms: float

    def sample_ms(self, rng: random.Random) -> float:
        t = sum(self.max_ms if rng.random() < self.p_busy else self.min_ms for _ in range(self.channels))
        return t + (rng.expovariate(1.0 / self.extra_mean_ms) if self.extra_mean_ms > 0 else 0.0)

    @property
    def mean_ms(self) -> float:
        return self.channels * (self.min_ms + (self.max_ms - self.min_ms) * self.p_busy) + self.extra_mean_ms

    @property
    def std_ms(self) -> float:
        v = self.channels * (self.max_ms - self.min_ms) ** 2 * self.p_busy * (1 - self.p_busy) + self.extra_mean_ms ** 2
        return math.sqrt(v)


def calibrate(name: str, channels: int, min_ms: float, max_ms: float, mean_ms: float, std_ms: float) -> L2Handoff:
    """Solve p_busy in [0,1] and extra_mean_ms >= 0 so that mean and std match (bisection on extra_mean_ms)."""
    span = max_ms - min_ms

    def p_for(e):                                   # from the mean equation
        return (mean_ms - e - channels * min_ms) / (channels * span)

    def std_for(e):
        p = min(1.0, max(0.0, p_for(e)))
        return math.sqrt(channels * span ** 2 * p * (1 - p) + e ** 2)

    lo, hi = 0.0, min(std_ms, mean_ms - channels * min_ms)
    if std_for(lo) >= std_ms:                       # the scan structure alone already explains the spread
        e = 0.0
    else:
        for _ in range(200):
            mid = (lo + hi) / 2
            if std_for(mid) < std_ms:
                lo = mid
            else:
                hi = mid
        e = (lo + hi) / 2
    p = min(1.0, max(0.0, p_for(e)))
    return L2Handoff(name, channels, min_ms, max_ms, p, e)


CISCO340 = calibrate("mishra2003-cisco340", param("l2.cisco340.channels"), param("l2.min_channel_time_ms"),
                     param("l2.max_channel_time_ms"), param("l2.cisco340.mean_ms"), param("l2.cisco340.std_ms"))

L2_MODELS = ("none", "mishra2003-cisco340", "exponential", "fixed")


def l2_delay_ms(model: str, mean_ms: float, rng: random.Random) -> float:
    """One link-layer handoff delay in ms. `model`: 'none' (instant, legacy), 'mishra2003-cisco340', 'exponential'
    (plain exponential with the given mean: for sensitivity runs) or 'fixed' (constant `mean_ms`)."""
    if model == "none":
        return 0.0
    if model == "mishra2003-cisco340":
        return CISCO340.sample_ms(rng)
    if model == "exponential":
        return rng.expovariate(1.0 / mean_ms)
    if model == "fixed":
        return float(mean_ms)
    raise ValueError(f"unknown l2_handoff model {model!r}; known: {L2_MODELS}")


def handoff_l2_delay_ms(conditions, n: int) -> float:
    """Link-layer delay of the n-th handoff of a run. Drawn from its own stream seeded by (conditions.seed, n), so every approach
    run with the same seed sees the same delays (common random numbers) and the draw does not depend on anything else."""
    return l2_delay_ms(conditions.l2_handoff, conditions.l2_handoff_mean_ms, random.Random(f"netsim-l2:{conditions.seed}:{n}"))


# --------------------------------------------------------------------------------------------------------------------
# Gilbert-Elliott channel in continuous time
# --------------------------------------------------------------------------------------------------------------------
class GilbertElliott:
    """Two-state channel. A packet entering a link while the channel is BAD is lost; GOOD delivers it. Sojourn times are
    exponential with means `mean_good_ns` and `mean_bad_ns`, so loss bursts last Exp(mean_bad) and the long-run loss
    fraction is mean_bad / (mean_good + mean_bad). Built from a target loss fraction and a mean burst duration.
    The initial state is drawn from the stationary distribution. Packets must be presented in time order (they are: one
    instance per link direction)."""

    def __init__(self, loss_fraction: float, mean_bad_ms: float, rng: random.Random):
        if not (0.0 < loss_fraction < 1.0):
            raise ValueError("loss_fraction must be in (0, 1)")
        self.mean_bad_ns = mean_bad_ms * 1e6
        self.mean_good_ns = self.mean_bad_ns * (1.0 - loss_fraction) / loss_fraction
        self.rng = rng
        self.bad = rng.random() < loss_fraction
        self.t = 0
        self.next_switch = int(self._draw())

    def _draw(self) -> float:
        return self.t + self.rng.expovariate(1.0 / (self.mean_bad_ns if self.bad else self.mean_good_ns))

    def lose(self, now_ns: int) -> bool:
        while now_ns >= self.next_switch:
            self.t = self.next_switch
            self.bad = not self.bad
            self.next_switch = int(self._draw()) + 1
        return self.bad


def ge_from_transition_probs(p: float, r: float, step_ms: float) -> tuple:
    """Discrete Gilbert-Elliott (p = P(G->B), r = P(B->G) per packet, spaced step_ms) -> (loss fraction, mean bad ms,
    mean good ms) of the continuous-time channel with the same mean sojourn times (geometric mean 1/p steps ~ exponential)."""
    return p / (p + r), step_ms / r, step_ms / p


# --------------------------------------------------------------------------------------------------------------------
# Mobility
# --------------------------------------------------------------------------------------------------------------------
def exponential_dwell_s(rng, mean_s: float, floor_s: float = 1.0) -> float:
    """Time spent on one access network: floor + Exp(mean - floor). Shifted so that RFC 5944's assumption of at most one
    attachment change per second holds, and the mean stays `mean_s`. `rng` is a random.Random or numpy Generator."""
    if mean_s <= floor_s:
        raise ValueError("mean dwell must exceed the floor")
    scale = mean_s - floor_s
    if hasattr(rng, "expovariate"):
        return floor_s + rng.expovariate(1.0 / scale)
    return floor_s + float(rng.exponential(scale))


def provenance_table() -> list:
    """Rows for docs and the API: every registered parameter with its source and verification state."""
    rows = []
    for k, v in PARAMS.items():
        s = SOURCES[v["source"]]
        rows.append({"id": k, "value": v["value"], "unit": v["unit"], "kind": v["kind"], "source": v["source"],
                     "verified_in_text": s["verified"], "note": v["note"]})
    return rows
