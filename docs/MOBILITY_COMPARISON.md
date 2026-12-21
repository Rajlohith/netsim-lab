# Mobility comparison

Four approaches behind one experiment interface, measured with the same probes, the same movement and the same metrics.
Code: `backend/app/compare/` (interface, adapters, normaliser, matrix).
Generated results: `make compare` writes `comparison.md` / `comparison.json` and one run directory per scenario to `data/results/comparison/`.

## 1. What each approach is — and is not
| Approach | What it is | What it is **not** |
|---|---|---|
| `tcp-reconnect` TCP reconnection baseline | No mobility protocol. The address change kills the TCP connection; the application detects it, reconnects from the new address and resumes with its own sequence numbers. | Not "TCP that survives mobility". An unmodified TCP application just loses its connection. In the emulator TCP is the **TcpLite model** (`compare/tcplite.py`), not the Linux stack; the same application logic is validated over **real kernel TCP** on loopback. |
| `mip-basic` Basic Mobile IP | educational Mobile IPv4-style demo (registration, bindings, IP-in-IP via the Home Agent, triangle routing). | **Partial RFC 5944 implementation** (see `docs/RFC_5944_CONFORMANCE.md`). |
| `mip-mbb` Mobile IP, make-before-break | Basic Mobile IP where the new link is brought up and registered over **before** the old one is released (`old_link_hold_ms` later, so in-flight packets drain). | Not a different protocol: a testbed/handoff-procedure extension. In the live demo a single tunnel device means packets still in flight for the old care-of address are not decapsulated, so the full benefit is only shown in the emulator. |
| `quic-migration` QUIC connection migration | The real **aioquic** engine driven in virtual time: one QUIC connection, client moves to a new source address with a fresh connection ID, server validates the path. | **Applies only to applications that use QUIC.** It does not make arbitrary TCP applications mobile. Requires the `aioquic` package (in `requirements.txt`); the option is disabled with an install hint when it is missing. |

## 2. The common experiment interface
```bash
PYTHONPATH=backend python -m app.compare list                         # approaches, environments, availability here
PYTHONPATH=backend python -m app.compare run --approach mip-mbb       # one experiment (also: --handoff-mode, --tcp-detect, --hold-ms)
PYTHONPATH=backend python -m app.compare matrix --out-dir data/results/comparison
```
```python
from app.compare.experiment import ExperimentSpec
from app.compare.runner import run_experiment
result = run_experiment(ExperimentSpec("mip-basic", duration_s=10), "data/results")   # status, reason, metrics, run_dir
```
`ExperimentSpec` carries approach, environment (`emulated` | `loopback` | `live`), probe workload, the planned movements,
`handoff_mode` (`bbm` | `mbb`), the movement-detection delay (same for every approach) and approach parameters.
`run_experiment` always writes `experiment.json` to the run directory with `status` ∈ `ok | unsupported | unavailable | failed`
and the reason. **Unsupported scenarios are executed as refusals, recorded, and listed in the matrix** (e.g. TCP + make-before-break,
QUIC without aioquic) instead of being skipped.

Every adapter produces the same raw files: the probe files (`sent/received/echoes/events.csv`, metas, `scenario.json`),
`approach_events.csv` (common event kinds: `link_change, attach, signal_tx, signal_rx, recovered, conn_opened, conn_closed,
retransmit, failure, note`) and `experiment_summary.json`; one normaliser (`normalize.py`) turns them into
`comparison_metrics.json`. To add an approach: write an adapter that emits those files, register it in `approaches.py`, add its
independent validation tests, and the matrix picks it up.

## 3. Common conditions and core metrics
Topology `config/topology_ro.yaml` (namespace lab + direct links cn–ana / cn–anb), probes CN → MN at 100 pps × 64 B for 10 s (the
transport approaches carry them over one reliable stream with the same echo), moves A→B at 4 s and B→A at 7 s, movement
detected 20 ms after the link change for every approach.

| Metric | Definition (all from raw files; `null` when unavailable) |
|---|---|
| Handoff latency | link change → the approach's **recovery point** (below) |
| Service gap | longest inter-arrival gap at the mobile node around the handoff — the comparable "interruption" for reliable and unreliable carriers |
| Packets lost | probes never delivered (sequence numbers); reliable carriers resend, so this is ~0 and the cost shows up as gap/delay |
| RTT before → after | median echo RTT before/after the handoff (includes path change) |
| Signalling | mobility/transport messages and bytes the mobile node sent/received between link change and recovery |
| Mobility overhead | bytes added per packet *because of* the mobility mechanism (20 B IP-in-IP for Mobile IP; none for TCP/QUIC) |
| Continuity flags | transport connection preserved (n/a for connectionless UDP), endpoint address preserved, all handoffs recovered, data-loss free |

Recovery points: TCP — first new data on the *new* connection; Mobile IP / MBB — first accepted registration reply; QUIC — first new data after the address change (aioquic does not expose path validation).
These are *protocol-defined* points, so latency is not strictly comparable across approaches; the service gap is.

## 4. Results
Numbers are not listed here: the default profile is stochastic (see `docs/RESEARCH_BASIS.md`), so a table from one seed would mislead.
Run `make compare` for one seed or a campaign (`make exp-example`) for medians with confidence intervals and factorial effects.

How to read results honestly:
* These are **model results** on one topology, not measurements of real networks. They show mechanisms: reconnection costs detection plus about 2 RTT; Mobile IP costs the link-layer scan plus a registration round trip to the Home Agent and loses what is in flight; overlap (make-before-break) hides the scan if the old link stays usable.
* TCP shows zero loss because the application buffers and resumes; its price is the stall and the new connection. Loss is therefore not comparable between reliable and unreliable carriers: use the service gap.
* Mobile IP keeps the home address (peers see no change); TCP and QUIC expose a new address.
* Overhead: 20 B per packet is 21.7 % of these small 92-byte packets and about 1.3 % of a 1500-byte one.

## 5. How each approach was validated before being compared
Exact, generated pass/fail/skip counts per module are in **`data/reports/TEST_REPORT.md`** (written by `scripts/run_all_tests.py` from an actual run;
nothing below is hand-counted).
| Approach | Independent validation |
|---|---|
| TcpLite model | `test_compare_tcplite`: handshake timing, RFC 6298 RTO estimate (min RTO 1 s) and back-off schedule (1, 3, 7 s), SYN give-up after R2 = 180 s, data give-up after R2 = 100 s, timeout at 20.6 s, RST handling, in-order recovery of a lost segment, checksum rejection, refusal to send from a vanished address |
| TCP application logic | `test_compare_apps`: framing, resume/replace-stale-connection, failure on unsupported reconnect, duplicates; **over real kernel TCP**: 200 probes, 0 lost, 0 duplicated, 3 connections |
| TCP baseline in the emulator | `test_compare_emulated`: contiguous in-order delivery, exact latency, R1-notice policy, **expected failure** (server stops accepting → no recovery), repeatability |
| Basic Mobile IP | Mobile IP suites (`test_mip_*`): protocol, real UDP on loopback, emulator, data plane, demo against a fake host |
| MBB | `test_compare_mbb`: zero loss with drain, losses without drain, release exactly `hold` after registration, registration from the new interface, refusal by other approaches, **rapid back-and-forth regression** |
| QUIC | `test_compare_quic`: **skipped unless `aioquic` is installed**. `test_compare_quic_glue`: our adapter code against a clearly labelled **stub** (`tests/stubs/`); it says nothing about aioquic itself |
| Common interface | `test_compare_interface`, `test_compare_validation`, `test_compare_semantics`: same files and metric structure for every approach, explicit reporting of unsupported/unavailable/invalid, workload and movement parity across approaches, provenance |
| Real Linux kernel | `test_live_kernel_lab`: the project's own namespace command plans executed on the real kernel (veth, routing, forwarding, cleanup, failover, stale-address behaviour); `test_kernel_wire_formats`: our IPv4/UDP/TCP/IP-in-IP bytes accepted by the real stack |

## 6. Limits
* The live Mobile IP / make-before-break adapters need iproute2, sudo and kernel `ipip` support, and are validated mainly through command plans and the emulator.
* **Not implemented (reported as unsupported):** live TCP and QUIC runs, loopback QUIC.
* Emulated timings depend on the model (no queues, no bandwidth, TcpLite without congestion control). Loopback runs have `timing_comparable: false`.

## 7. Provenance of the numbers
**What is a measurement, what is simulated, what is analytic** (every `comparison_metrics.json` carries a `provenance` block):
| Value | Origin |
|---|---|
| All numbers in section 4 | **Simulated** (deterministic virtual time; no real delays, queues or kernel stacks) |
| Real-kernel UDP probe failover (below) | **Measured** on a real kernel (veth + routing, no netem, no mobility protocol) |
| TCP loopback runs | **Measured** on real kernel TCP, but with no path delay (`timing_comparable: false`) |
| Tunnel overhead, emulator | **Counted** from real encapsulated bytes in the emulator |
| Tunnel overhead, live demo | **Analytic** (20 B; the kernel does the tunnelling) |
| Registration delay, handoff latency (all) | **Simulated** (model path delays + 1 ms modelled HA processing) |

Real-kernel measurement (3 runs, 600 probes at 200 pps each, MN -> CN across the real veth lab, `eth-a` taken down at +1 s, default
route fails over to `eth-b` by itself): **0 packets lost, maximum inter-arrival gap 5.9 - 7.0 ms, median RTT 0.10 - 0.14 ms**. This is a
plain routing failover; it contains no registration, no tunnel, no netem delay, so it must not be compared with the Mobile IP numbers.
