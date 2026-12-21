"""Bibliography and module-by-module support map.

Rules
  * `verified=True`: bibliographic data (title, venue, volume/pages or DOI) was checked against a retrievable record in the session
    that wrote this file. `verified=False`: written from memory; check before quoting.
  * `type` says what kind of source it is. A peer-reviewed journal article is `journal`; RFCs are `standard` (IETF standards track,
    not journal papers); `preprint`/`techreport` are not peer-reviewed publications.
  * MODULE_SUPPORT gives, per module, what it models, which references support it and how well (supported / partial / unsupported /
    engineering). `tests/test_references.py` fails if a module in mobileip/, netem/, compare/ or traffic/ is missing here or cites an
    unknown reference. `python -m app.references` regenerates docs/TRACEABILITY.md.
"""
from __future__ import annotations

REFERENCES = {
    # ---- journals -------------------------------------------------------------------------------------------------------
    "gilbert1960": dict(type="journal", verified=True, doi="10.1002/j.1538-7305.1960.tb03959.x",
                        cite="E. N. Gilbert, Capacity of a burst-noise channel, Bell System Technical Journal 39(5):1253-1265, 1960."),
    "elliott1963": dict(type="journal", verified=True, doi="10.1002/j.1538-7305.1963.tb00955.x",
                        cite="E. O. Elliott, Estimates of error rates for codes on burst-noise channels, Bell System Technical Journal 42(5):1977-1997, 1963."),
    "mishra2003": dict(type="journal", verified=True, doi="",
                       cite="A. Mishra, M. Shin, W. Arbaugh, An empirical analysis of the IEEE 802.11 MAC layer handoff process, ACM SIGCOMM Computer Communication Review 33(2):93-102, 2003."),
    "hong1986": dict(type="journal", verified=True, doi="10.1109/T-VT.1986.24076",
                     cite="D. Hong, S. S. Rappaport, Traffic model and performance analysis for cellular mobile radio telephone systems with prioritized and nonprioritized handoff procedures, IEEE Trans. Vehicular Technology 35(3):77-92, 1986. (That it uses exponential residence times is taken from tvt2017, not read in the original.)"),
    "tvt2017": dict(type="journal", verified=True, doi="",
                    cite="Modeling and Analysis of Channel Holding Time and Handoff Rate for Packet Sessions in All-IP Cellular Networks, IEEE Trans. Vehicular Technology 66(4):3331, 2017."),
    "sensors2022": dict(type="journal", verified=True, doi="",
                        cite="Packet Loss Characterization Using Cross Layer Information and HMM for Wi-Fi Networks, Sensors 22(22):8592, 2022."),
    "karn1991": dict(type="journal", verified=True, doi="10.1145/118544.118549",
                     cite="P. Karn, C. Partridge, Improving round-trip time estimates in reliable transport protocols, ACM Trans. Computer Systems 9(4):364-373, 1991."),
    "holm1979": dict(type="journal", verified=True, doi="",
                     cite="S. Holm, A simple sequentially rejective multiple test procedure, Scandinavian Journal of Statistics 6(2):65-70, 1979."),
    "efron1979": dict(type="journal", verified=True, doi="",
                      cite="B. Efron, Bootstrap methods: another look at the jackknife, Annals of Statistics 7(1):1-26, 1979."),
    "wilcoxon1945": dict(type="journal", verified=True, doi="",
                         cite="F. Wilcoxon, Individual comparisons by ranking methods, Biometrics Bulletin 1(6):80-83, 1945."),
    "czitrom1999": dict(type="journal", verified=True, doi="10.2307/2685731",
                        cite="V. Czitrom, One-factor-at-a-time versus designed experiments, The American Statistician 53(2):126-131, 1999."),
    "law1983": dict(type="journal", verified=True, doi="10.1287/opre.31.6.983",
                    cite="A. M. Law, Statistical analysis of simulation output data, Operations Research 31(6):983-1029, 1983. (survey; independent replications and half-width based run counts)"),
    # ---- conferences ----------------------------------------------------------------------------------------------------
    "langley2017": dict(type="conference", verified=True, doi="10.1145/3098822.3098842",
                        cite="A. Langley et al., The QUIC transport protocol: design and Internet-scale deployment, ACM SIGCOMM 2017."),
    "jacobson1988": dict(type="conference", verified=True, doi="",
                         cite="V. Jacobson, M. Karels, Congestion avoidance and control, ACM SIGCOMM 1988 (retrieved copy dated November 1988)."),
    # ---- preprint / report ----------------------------------------------------------------------------------------------
    "nielsen2019": dict(type="preprint", verified=True, doi="",
                        cite="J. J. Nielsen, I. Leyva-Mayorga, P. Popovski, Reliability and error burst length analysis of wireless multi-connectivity, arXiv:1909.03875, 2019. Not shown to be peer-reviewed here; replace with a journal source if one exists."),
    "waterloo2004": dict(type="techreport", verified=True, doi="",
                         cite="University of Waterloo Technical Report CS-2004-08 (GSM/GPRS delay and loss analysis)."),
    # ---- standards (IETF; not journal papers) ---------------------------------------------------------------------------
    "rfc5944": dict(type="standard", verified=True, doi="", cite="RFC 5944, IP Mobility Support for IPv4, Revised, 2010. Sections 1.3-3.6.3 read in full."),
    "rfc1122": dict(type="standard", verified=True, doi="", cite="RFC 1122, Requirements for Internet Hosts - Communication Layers, 1989, section 4.2.3.5: R1 = 3 retransmissions, R2 = 100 s (SYN: 3 min). Values read in the quotation in RFC 5482."),
    "rfc6298": dict(type="standard", verified=True, doi="", cite="RFC 6298, Computing TCP's Retransmission Timer, 2011. Sections 2.1-2.5, 5.5, 5.7 read in full text."),
    "rfc5681": dict(type="standard", verified=True, doi="", cite="RFC 5681, TCP Congestion Control, 2009, section 3.2: fast retransmit after three duplicate ACKs (as quoted in RFC 6582)."),
    "rfc2003": dict(type="standard", verified=True, doi="10.17487/RFC2003", cite="RFC 2003, IP Encapsulation within IP, 1996: outer header, protocol 4, 20-byte overhead."),
    "rfc3550": dict(type="standard", verified=True, doi="", cite="RFC 3550, RTP, 2003, section 6.4.1: J(i) = J(i-1) + (|D(i-1,i)| - J(i-1))/16 (formula read as quoted in several secondary sources)."),
    "rfc9000": dict(type="standard", verified=True, doi="", cite="RFC 9000, QUIC, 2021, sections 8.2 (path validation) and 9 (connection migration; only clients migrate)."),
    "rfc9002": dict(type="standard", verified=True, doi="", cite="RFC 9002, QUIC Loss Detection and Congestion Control, 2021 (existence and scope checked)."),
}

S, P, U, E = "supported", "partial", "unsupported", "engineering"

# module -> list of (aspect, [reference ids], status, note)
MODULE_SUPPORT = {
    "mobileip/messages.py": [("Registration Request/Reply format, HMAC-MD5 authenticator, port 434", ["rfc5944"], S, "standard, not a journal paper")],
    "mobileip/mobile_node.py": [("registration state machine, retransmission 1 s doubling", ["rfc5944"], S, "")],
    "mobileip/home_agent.py": [("registration processing, replay protection, bindings", ["rfc5944"], P, "7 s replay window default not re-read in the RFC; proxy ARP absent")],
    "mobileip/binding.py": [("binding table", ["rfc5944"], S, "")],
    "mobileip/ipip.py": [("IP-in-IP tunnelling, 20-byte overhead", ["rfc2003"], S, "")],
    "mobileip/simnet.py": [("bursty link loss", ["gilbert1960", "elliott1963", "nielsen2019", "sensors2022"], P, "Nielsen parameters are a preprint, one campus; two-state models miss heavy-tailed 802.11 loss runs")],
    "mobileip/mobility_sim.py": [("link-layer handoff delay", ["mishra2003"], P, "2003 hardware; exponential residual is our choice"),
                                 ("time between handoffs", ["hong1986", "tvt2017", "waterloo2004"], P, "exponential residence time is an analytical convention; mean dwell is a scenario value")],
    "mobileip/metrics.py": [("handoff latency / loss definitions", [], E, "project-defined metrics, documented in docs/MOBILE_IP.md")],
    "mobileip/analyze.py": [("event analysis", [], E, "")], "mobileip/events.py": [("event log", [], E, "")],
    "mobileip/dataplane.py": [("kernel tunnel plumbing (privileged)", [], E, "")], "mobileip/runtime.py": [("real-socket agents", [], E, "")],
    "mobileip/demo.py": [("loopback demo", [], E, "")], "mobileip/applier.py": [("applies kernel config", [], E, "")], "mobileip/cli.py": [("CLI", [], E, "")],
    "netem/research.py": [("parameter registry, L2 / GE / dwell models", ["mishra2003", "nielsen2019", "gilbert1960", "elliott1963", "hong1986", "tvt2017", "rfc5944"], P, "see docs/RESEARCH_BASIS.md")],
    "netem/conditions.py": [("impairment profiles", ["nielsen2019", "mishra2003"], P, "inherits research.py")],
    "netem/topology.py": [("topology build", [], E, "")], "netem/topology_config.py": [("topology YAML", [], E, "wired delays are scenario constants, not measurements")],
    "netem/plan.py": [("tc netem plan", [], E, "")], "netem/runner.py": [("privileged runner", [], E, "")], "netem/safety.py": [("safety checks", [], E, "")],
    "netem/cli.py": [("CLI", [], E, "")], "netem/errors.py": [("errors", [], E, "")], "netem/measure.py": [("measure", [], E, "")], "netem/names.py": [("names", [], E, "")],
    "compare/tcplite.py": [("RTO estimator, Karn's rule, back-off, min/max RTO, SYN rule, give-up thresholds", ["rfc6298", "karn1991", "jacobson1988", "rfc1122"], S, "every timer default is the RFC value"),
                           ("fast retransmit after 3 duplicate ACKs", ["rfc5681"], S, "congestion control (slow start) is not modelled; stated in the module")],
    "compare/quic_sim.py": [("QUIC connection migration (uses aioquic engine)", ["rfc9000", "rfc9002", "langley2017"], P, "protocol logic is aioquic's; harness is single-connection")],
    "compare/transport_lab.py": [("TCP/QUIC handoff harness", ["mishra2003"], P, "same handoff model as mobility_sim")],
    "compare/stats.py": [("Holm correction, bootstrap CI, Wilcoxon signed-rank, t-based run count", ["holm1979", "efron1979", "wilcoxon1945", "law1983"], S, "order-statistic median CI is a textbook method with no reference attached")],
    "compare/analysis.py": [("per-run reduction, inference, 2^k factorial effects", ["holm1979", "efron1979", "wilcoxon1945", "czitrom1999"], P, "factorial contrasts are standard but the textbook reference was not verified")],
    "compare/campaign.py": [("2^k full factorial design", ["czitrom1999"], S, ""),
                            ("replicate count by confidence-interval half-width", ["law1983"], P, "default 12/20 is a pilot size; trial_study.py checks it"),
                            ("exponential dwell", ["hong1986", "tvt2017", "rfc5944"], P, "mean dwell is a scenario value")],
    "compare/apps.py": [("application reconnection: network-change event or TCP R1 notice", ["rfc1122"], P, "event mode assumes the OS reports the address change (scenario)")],
    "compare/loss_study.py": [("loss = rate x blackout regression", [], E, "arithmetic identity checked empirically")],
    "compare/trial_study.py": [("replicate count study", ["law1983"], P, "pilot-size resampling is the project's own method")], "compare/matrix.py": [("matrix", [], E, "")], "compare/plots.py": [("plots", [], E, "")],
    "compare/approaches.py": [("approach registry", [], E, "")], "compare/events.py": [("events", [], E, "")],
    "compare/experiment.py": [("experiment spec", [], E, "defaults route to the research profile")], "compare/runner.py": [("runner", [], E, "")], "compare/cli.py": [("CLI", [], E, "")],
    "compare/loopback.py": [("loopback environment (real kernel TCP)", [], E, "research profile does not apply")], "compare/normalize.py": [("normalise", [], E, "")],
    "compare/probe_files.py": [("probe files", [], E, "")], "compare/reproduce.py": [("reproduce", [], E, "")],
    "traffic/metrics.py": [("interarrival jitter", ["rfc3550"], P, "loss, gap, RTT and OWD definitions are project-defined")],
    "traffic/sender.py": [("probe sender", [], E, "")], "traffic/receiver.py": [("probe receiver", [], E, "")], "traffic/recorder.py": [("recorder", [], E, "")],
    "traffic/scenario.py": [("scenario", [], E, "")], "traffic/loopback_proxy.py": [("loss proxy", [], E, "")], "traffic/analyze.py": [("analyze", [], E, "")],
    "traffic/cli.py": [("CLI", [], E, "")], "traffic/clock.py": [("clock", [], E, "")], "traffic/loader.py": [("loader", [], E, "")],
    "traffic/schema.py": [("schema", [], E, "")], "traffic/shutdown.py": [("shutdown", [], E, "")], "traffic/wire.py": [("wire format", [], E, "")],
}
# package files with no research content (`__init__`, `__main__`) are exempt in the test.


def render_markdown() -> str:
    out = ["# Traceability: every module, what it claims, and what supports it", "",
           "Generated from `backend/app/references.py` (`python -m app.references`). Status: **supported** = the modelled behaviour is "
           "described in the cited source; **partial** = some inputs are sourced and some are not (see note); **unsupported** = "
           "constants or procedure have no verified source; **engineering** = no scientific claim (plumbing, CLI, formats).", "",
           "Source types: `journal` = peer-reviewed journal article; `conference` = peer-reviewed conference; `standard` = IETF RFC "
           "(authoritative for protocol behaviour, not a journal paper); `preprint` / `techreport` = not peer-reviewed. "
           "`verified: no` means the bibliographic data was written from memory.", "", "## Modules", "",
           "| Module | Aspect | References | Status | Note |", "|---|---|---|---|---|"]
    for mod, rows in MODULE_SUPPORT.items():
        for aspect, refs, status, note in rows:
            out.append(f"| `{mod}` | {aspect} | {', '.join(refs) or '-'} | **{status}** | {note} |")
    out += ["", "## Bibliography", "", "| Id | Type | Verified | Citation |", "|---|---|---|---|"]
    for k, v in REFERENCES.items():
        doi = f" doi:{v['doi']}" if v["doi"] else ""
        out.append(f"| {k} | {v['type']} | {'yes' if v['verified'] else '**no**'} | {v['cite']}{doi} |")
    counts = {}
    for rows in MODULE_SUPPORT.values():
        for r in rows:
            counts[r[2]] = counts.get(r[2], 0) + 1
    out += ["", "## Summary", "", ", ".join(f"{n} {s}" for s, n in sorted(counts.items())), ""]
    return "\n".join(out)


if __name__ == "__main__":
    import pathlib
    p = pathlib.Path(__file__).resolve().parents[2] / "docs" / "TRACEABILITY.md"
    p.write_text(render_markdown())
    print("wrote", p)
