# Research basis of the simulation parameters

This file answers the review comments "packet loss is constant (about 8 per handoff)", "loss should follow an exponential
distribution" and "do not use arbitrary numbers". It is generated from `backend/app/netem/research.py`; edit that file, not this one.

## 1. Why every handoff lost 8 packets

In the old model every delay was a constant, so the blackout was always the same (about 85 ms) and loss = 100 packets/s x blackout
= 8 or 9 packets, every time. That was a property of the model, not of Mobile IP. Two things were missing: the link-layer handoff
(scan, authenticate, reassociate), which in measurements is by far the biggest part of the blackout, and any randomness in it.

## 2. What is random now, and what distribution each part uses

| Quantity | Model | Basis |
|---|---|---|
| Link-layer handoff delay (starts every blackout) | 802.11 active scan: per channel wait MinChannelTime (17 ms) or MaxChannelTime (38 ms), 11 channels, plus an **exponential** residual. Two free parameters solved so mean = 399.8 ms and std = 63.2 ms | Mishra, Shin, Arbaugh 2003. The paper gives mean and std, **not a distribution family**; the exponential residual is our modelling choice |
| Packet loss on the wireless links | Continuous-time **Gilbert-Elliott**: good and bad sojourn times are **exponential** (geometric in discrete time), so loss comes in bursts. Baseline: 0.507 % long-run loss, mean burst 129 ms | Nielsen et al. 2019, Table II (Wi-Fi, 0.995 success). Sweep level 5 % corresponds to their Table I (5.16 %) |
| Time between handoffs | 1 s + **Exponential**(mean - 1 s); first handoff after a 2 s warm-up + Exp(mean) | Exponential cell residence time is the standard analytical assumption (IEEE TVT 2017); 1 s floor from RFC 5944 s.1.3 |
| Registration delay, retransmissions, tunnel overhead | not drawn: they follow from the protocol and the path delays | RFC 5944 |

Packet loss **per handoff** is not itself assigned a distribution. It is rate x blackout, so its distribution is that of the
blackout. The loss mechanisms that the literature does model as exponential are the burst lengths of the wireless channel and the
time between handoffs, and those are what is exponential here. Ask the reviewer which of these "packet loss is exponential" meant.

Honest limits:
- Two-state Markov loss models do not reproduce the heavy-tailed loss runs of real 802.11 traces (Sensors 2022); the Nielsen
  parameters come from one campus, high SNR, and "loss" there means later than a 92.9 ms deadline.
- The cell residence time may not be exponential in reality (Waterloo TR CS-2004-08).
- Mishra et al. measured 2003 hardware (802.11b). Modern devices scan faster. Use `l2_handoff: exponential` or `fixed` to test other values.
- Because a draw that would not fit in the run is redrawn, the effective mean dwell of the default 12 s runs is about 2.5 s, not 3.0 s. Use longer runs to reduce this.
- Make-before-break assumes the old link stays fully usable during the scan (an ideal dual-radio case).
- Not modelled: care-of address acquisition (DHCP), proxy/gratuitous ARP at the Home Agent, ICMP agent discovery. `detect_delay_ms` can add a delay for the first.

Journal sources behind the models (full list with DOIs in docs/TRACEABILITY.md): Gilbert, Bell System Technical Journal 39(5), 1960
and Elliott, Bell System Technical Journal 42(5), 1963 (the burst-loss channel); Mishra, Shin and Arbaugh, ACM SIGCOMM CCR 33(2), 2003
(handoff delay); Hong and Rappaport, IEEE Trans. Vehicular Technology 35(3), 1986 (cellular handoff traffic model, exponential
residence time per the 2017 TVT paper). Nielsen et al. 2019 is an arXiv preprint, not a journal article.

## 3. Registry of every parameter

| Parameter | Value | Kind | Source | Read in source text? | Note |
|---|---|---|---|---|---|
| `mip.udp_port` | 434  | standard | rfc5944 | yes | Section 1.8: well-known UDP port 434. |
| `mip.auth_default` | HMAC-MD5 (128-bit)  | standard | rfc5944 | yes | Section 3.5.1: default authentication algorithm; every implementation MUST implement it. |
| `mip.spi_min` | 256  | standard | rfc5944 | yes | Section 1.6: SPI 0-255 reserved. |
| `mip.min_registration_interval_s` | 1.0 s | standard | rfc5944 | yes | Sections 1.3, 2.4.2, 3.6.3: a mobile node MUST NOT register more often than once per second on average; minimum time between requests MUST NOT be below 1 s. |
| `mip.retransmit_backoff` | 2.0 x | standard | rfc5944 | yes | Section 3.6.3: each successive timeout SHOULD be at least twice the previous. |
| `mip.retransmit_floor_ms` | 100.0 ms | standard | rfc5944 | yes | Section 3.6.3: minimum timeout covers 2 x RTT plus at least 100 ms of processing. |
| `mip.lifetime_default_s` | 1800 s | standard | rfc5944 | yes | Section 3.6.1.2: default ICMP Router Advertisement lifetime of 1800 s MAY be used when the care-of address source gives no lifetime. |
| `l2.cisco340.channels` | 11  | literature | mishra2003 | yes | Section 5.2: Cisco 340 STA sends 11 probe requests, one per channel. |
| `l2.min_channel_time_ms` | 17.0 ms | literature | mishra2003 | yes | Section 5.2: MinChannelTime 'around 17 ms' for the Cisco NIC. |
| `l2.max_channel_time_ms` | 38.0 ms | literature | mishra2003 | yes | Section 5.2: MaxChannelTime 'around 38 ms' for the Cisco NIC. |
| `l2.cisco340.mean_ms` | 399.8 ms | literature | mishra2003 | yes | Section 5.3: average 399.8 ms for 11 probe requests. |
| `l2.cisco340.std_ms` | 63.2 ms | literature | mishra2003 | yes | Section 4: largest reported standard deviation (Cisco STA on Cisco AP). Check Fig. 8 that mean and std belong to the same bar. |
| `l2.probe_share` | 0.9  | literature | mishra2003 | yes | Section 4: probe delay is more than 90 % of the handoff; authentication and reassociation are not added here (<10 %). |
| `wifi.ge.step_ms` | 100.0 ms | literature | nielsen2019 | yes | Section IV: one probe every 100 ms; p and r are per probe. |
| `wifi.ge.p_995` | 0.00394534  | literature | nielsen2019 | yes | Table II, Wi-Fi, 0.995 success (deadline 92.9 ms): P(good -> bad). |
| `wifi.ge.r_995` | 0.774916  | literature | nielsen2019 | yes | Table II, Wi-Fi, 0.995 success: P(bad -> good). |
| `wifi.ge.p_95` | 0.0499014  | literature | nielsen2019 | yes | Table II, Wi-Fi, 0.95 success (deadline 39.6 ms). |
| `wifi.ge.r_95` | 0.946788  | literature | nielsen2019 | yes | Table II, Wi-Fi, 0.95 success. |
| `wifi.one_way_ms` | 5.0 ms | literature | nielsen2019 | yes | Section IV: Wi-Fi one-way uplink latency down to 5 ms for 90 % of packets (a 90th percentile, not a median). |
| `wifi.rate_mbit` | 11.0 Mbit/s | literature | mishra2003 | yes | Section 1: 802.11b, up to 11 Mbit/s. |
| `tcp.initial_rto_s` | 1.0 s | standard | rfc6298 | yes | Section 2.1. |
| `tcp.min_rto_s` | 1.0 s | standard | rfc6298 | yes | Section 2.4: RTO below 1 s is rounded up to 1 s (SHOULD). |
| `tcp.max_rto_s` | 60.0 s | standard | rfc6298 | yes | Section 2.5: a maximum MAY be used provided it is at least 60 s. |
| `tcp.syn_rto_s` | 3.0 s | standard | rfc6298 | yes | Section 5.7: after a SYN timeout RTO is 3 s when data transmission begins. |
| `tcp.r1_retransmissions` | 3  | standard | rfc1122 | yes | 4.2.3.5: R1 corresponds to at least 3 retransmissions; TCP should inform the application. |
| `tcp.r2_data_s` | 100.0 s | standard | rfc1122 | yes | 4.2.3.5: R2 at least 100 s (value as quoted in RFC 5482). |
| `tcp.r2_syn_s` | 180.0 s | standard | rfc1122 | yes | R2 for SYN segments at least 3 minutes (as quoted in RFC 5482). |
| `tcp.dupack_threshold` | 3  | standard | rfc5681 | yes | Section 3.2: fast retransmit on the third duplicate ACK. |
| `wifi.loss_percent_995` | 0.5066 % | derived | nielsen2019 | yes | 100 * p/(p+r) with the 0.995 pair. |
| `wifi.mean_bad_ms_995` | 129.046 ms | derived | nielsen2019 | yes | step_ms / r with the 0.995 pair. |
| `mobility.mean_dwell_s` | 3.0 s | scenario | assumption | **no** | Mean time between handoffs for the shifted-exponential model. Depends on walking speed and cell size; no source chosen. Sweep it. |
| `mobility.dwell_floor_s` | 1.0 s | standard | rfc5944 | yes | Section 1.3: nodes assumed not to move more often than once per second. |
| `path.cn_ha_ms` | 5.0 ms | scenario | assumption | **no** | Wired topology delay. Not measured; sweep 'ha_distance_ms'. |
| `path.ha_an_ms` | 10.0 ms | scenario | assumption | **no** | Wired topology delay (HA to access router). Not measured. |
| `ha.processing_ms` | 1.0 ms | assumption | assumption | **no** | Home Agent registration processing time. No measurement found. RFC 5944 3.6.3 plans for up to 100 ms; sweep 0-100 ms. |

Kinds: literature = copied from the source; derived = computed from source values; standard = fixed by an RFC clause; scenario =
chosen by the experimenter and swept; assumption = **no source**. The scenario and assumption rows are what a reviewer can still
attack: wired link delays, mean time between handoffs, Home Agent processing time. `tests/test_research_models.py` checks that the
TCP model uses exactly the registered RFC values.

## 4. Sources

- **rfc5944** - C. Perkins (ed.), IP Mobility Support for IPv4, Revised, RFC 5944, IETF, November 2010. https://www.rfc-editor.org/rfc/rfc5944  
  _Sections 1.3, 1.8, 2.4.2, 3.2, 3.5.1, 3.6, 3.6.1.2, 3.6.3 read in full text. Sections 4.6 (ARP) and 5.7.1 (replay window default) were NOT read in this session._
- **mishra2003** - A. Mishra, M. Shin, W. Arbaugh, An Empirical Analysis of the IEEE 802.11 MAC Layer Handoff Process, ACM SIGCOMM Computer Communication Review 33(2):93-102, April 2003. https://cs.uwaterloo.ca/~brecht/courses/856/readings/handoff/empirical-analysis-of-handoff.pdf  
  _Quoted numbers read from the paper text. The paper does not state a distribution family._
- **nielsen2019** - J. J. Nielsen, I. Leyva-Mayorga, P. Popovski, Reliability and Error Burst Length Analysis of Wireless Multi-Connectivity, arXiv:1909.03875, 2019 (Tables I and II; Section IV). https://arxiv.org/abs/1909.03875  
  _One campus, high-SNR, 128-byte UDP packet every 100 ms; 'lost' means later than the stated deadline (MAC retransmissions hid real losses). The authors call the findings indicative, not generic._
- **gilbert1960** - E. N. Gilbert, Capacity of a burst-noise channel, Bell System Technical Journal 39(5):1253-1265, 1960. https://doi.org/10.1002/j.1538-7305.1960.tb03959.x  
  _Two-state burst-noise model._
- **elliott1963** - E. O. Elliott, Estimates of error rates for codes on burst-noise channels, Bell System Technical Journal 42(5):1977-1997, 1963. https://doi.org/10.1002/j.1538-7305.1963.tb00955.x  
  _Adds errors in the good state._
- **hong1986** - D. Hong, S. S. Rappaport, IEEE Trans. Vehicular Technology 35(3):77-92, 1986. https://doi.org/10.1109/T-VT.1986.24076  
  _Handoff traffic model. That it assumes exponential residence times is taken from tvt2017, not read in the original._
- **yajnik1999** - M. Yajnik, S. Moon, J. Kurose, D. Towsley, Measurement and modelling of the temporal dependence in packet loss, IEEE INFOCOM 1999.   
  _Cited by Nielsen et al. as the method for estimating the Gilbert model from traces; not read directly._
- **tvt2017** - Modeling and Analysis of Channel Holding Time and Handoff Rate for Packet Sessions in All-IP Cellular Networks, IEEE Trans. Vehicular Technology 66(4):3331, April 2017. https://ueaeprints.uea.ac.uk/66048/1/Accepted_manuscript.pdf  
  _States that exponential cell residence time is a common assumption chosen for analytical tractability (first used for cellular telephone traffic by Hong and Rappaport)._
- **waterloo2004** - GSM/GPRS packet delay and loss analysis, University of Waterloo TR CS-2004-08. https://cs.uwaterloo.ca/research/tr/2004/08/TR-CS-2004-08.pdf  
  _Notes that the real cell residence time may not be exponential._
- **sensors2022** - Packet Loss Characterization Using Cross Layer Information and HMM for Wi-Fi Networks, Sensors 22(22):8592, 2022. https://mdpi.com/1424-8220/22/22/8592  
  _Gilbert-Elliott is the most used loss model, but two-state Markov models fail to reproduce heavy-tailed loss runs of real 802.11 traces._
- **rfc1122** - RFC 1122, Requirements for Internet Hosts - Communication Layers, 1989. https://www.rfc-editor.org/rfc/rfc1122  
  _Section 4.2.3.5 values read as quoted in RFC 5482._
- **rfc6298** - RFC 6298, Computing TCP's Retransmission Timer, 2011. https://www.rfc-editor.org/rfc/rfc6298  
  _Sections 2.1-2.5, 5.5, 5.7 read._
- **rfc5681** - RFC 5681, TCP Congestion Control, 2009. https://www.rfc-editor.org/rfc/rfc5681  
  _Fast retransmit threshold as quoted in RFC 6582._
- **assumption** - No source found. Modelling choice of this project.   
  _Replace with a measurement or keep as an explicitly labelled assumption._

The full bibliography with DOIs and the per-module support table is `docs/TRACEABILITY.md`.

## 5. TCP model, experiment design, and what was removed

* **TCP (TcpLite).** Timers and thresholds are the RFC values: RTO initial 1 s, minimum 1 s, maximum 60 s, alpha 1/8, beta 1/4, K = 4
  (RFC 6298); doubling back-off; RTO 3 s after a SYN timeout (RFC 6298 5.7); retransmit only the earliest segment on a timeout;
  fast retransmit after 3 duplicate ACKs (RFC 5681); give up after R2 = 100 s (data) or 180 s (SYN) (RFC 1122 4.2.3.5). Congestion control is not modelled.
* **TCP application policy.** "Notification" assumes the OS reports the address change (a scenario assumption). The old 0.5 s stall
  watchdog had no source and was replaced by TCP's own R1 notice: the application reconnects after 3 retransmissions of one segment (RFC 1122).
  The reconnect retry delay is 0.
* **Design.** Campaigns are 2^k full factorials (Czitrom, *The American Statistician* 53(2), 1999) with matched seeds, so main effects and
  interactions are estimated (`analysis/factorial_effects.csv`, contrast effects with Student-t intervals over replicates). One-factor-at-a-time
  remains available as `design: ofat` and cannot estimate interactions. The replicate count is a pilot size; `trial_study.py` / `stats.required_n`
  give the count for a target half-width (independent replications, Law, *Operations Research* 31(6), 1983).
* **Removed.** Route optimisation (the only standard is Mobile IPv6 Return Routability, RFC 6275, which needs IPv6 mobility headers; no
  verified IPv4 source) and all machine-learning code (its radio-model constants had no verified source).

## 6. Profiles

`NetworkConditions.research()` (default for the dashboard, API, `compare` CLI and campaigns) and `NetworkConditions.ideal()`
(no impairment, deterministic; `NETSIM_PROFILE=ideal`, used by the mechanics tests). Every run records its conditions in
`experiment.json`, so a result always states which profile produced it.
