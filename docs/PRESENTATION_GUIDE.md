# Presentation guide

## What to say in two minutes

1. **The problem the review found.** Every handoff lost exactly 8 packets because every delay in the model was a fixed number. Loss is
   rate times blackout, so a fixed blackout gives a fixed loss.
2. **What changed.** The blackout now starts with a link-layer scan drawn from a model calibrated to Mishra, Shin and Arbaugh (ACM SIGCOMM CCR
   2003: mean 399.8 ms, standard deviation 63.2 ms for the Cisco 340 card). Wireless loss comes in bursts (Gilbert 1960, Elliott 1963; Wi-Fi
   parameters from Nielsen et al. 2019). The time between handoffs is 1 s plus an exponential (RFC 5944 floor; exponential residence time is the
   standard analytical model). Loss per handoff is therefore random, not constant.
3. **Standards.** Registration follows RFC 5944 for the parts implemented (port 434, HMAC-MD5, 1 s doubling retransmission, replay protection).
   The TCP model uses the RFC 6298 timers and RFC 1122 give-up thresholds. The clause table is `docs/RFC_5944_CONFORMANCE.md`.
4. **Design.** Campaigns are 2^k full factorials (Czitrom 1999), so interactions are estimated; replicate counts are checked against a
   confidence-interval half-width (Law 1983).
5. **Honest limits.** See `docs/RESEARCH_BASIS.md` section 2 and the scenario/assumption rows of its table.

## About "packet loss is exponential"

Loss per handoff is rate times blackout, so it has the distribution of the blackout. What the literature models as exponential is the
duration of loss bursts and the time between handoffs, and those are exponential here. Ask the reviewer which one they meant.

## Live demo (about 5 minutes)

1. Start the stack (`make stack`), open **Configure experiment**, run *Basic Mobile IP* with seed 1, then seed 2: the lost-packet counts differ.
2. Run *Mobile IP make-before-break*: the scan is hidden by the old link, so loss is small.
3. Run *TCP reconnection* on notification and on the R1 notice: no loss, very different stalls.
4. Open `docs/TRACEABILITY.md` and show that every module lists its sources and status.

## Likely questions

* **Why 399.8 ms? That is old hardware.** It is the measured value for the card that scans 11 channels; modern cards are faster. The model
  accepts other values (`l2_handoff: exponential` or `fixed` with a mean) for sensitivity runs.
* **Is the Wi-Fi loss realistic?** It is one campus, high SNR, and "lost" means later than a deadline (Nielsen et al.). Two-state models
  miss the heavy-tailed loss runs of real 802.11 (Sensors 2022).
* **Why was route optimisation removed?** The only standardised route optimisation is Mobile IPv6 Return Routability (RFC 6275), which needs
  IPv6 mobility headers the IPv4 emulator cannot carry; no verified IPv4 source exists.
* **Which numbers have no source?** Wired link delays, mean time between handoffs, Home Agent processing time and the NIC-notification
  assumption of the "event" TCP variant. They are marked `scenario` or `assumption` in `netem/research.py`.
