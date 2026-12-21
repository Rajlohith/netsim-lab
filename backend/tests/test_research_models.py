"""Research profile: the stochastic models reproduce the published figures they are calibrated to, losses and blackouts are no
longer constant, and every registered parameter names a source."""
import os, random, statistics as st, tempfile, unittest
from pathlib import Path

from app.compare.campaign import CampaignConfig, draw_schedule
from app.compare.experiment import ExperimentSpec
from app.compare.runner import run_experiment
from app.netem import research as R
from app.netem.conditions import NetworkConditions as N


class Provenance(unittest.TestCase):
    def test_every_parameter_has_a_known_source_and_kind(self):
        for k, v in R.PARAMS.items():
            self.assertIn(v["source"], R.SOURCES, k)
            self.assertIn(v["kind"], ("literature", "derived", "standard", "scenario", "assumption"), k)
            self.assertIsNotNone(v["value"], k)

    def test_unsourced_numbers_are_labelled_assumptions(self):
        for k, v in R.PARAMS.items():
            if v["source"] == "assumption":
                self.assertIn(v["kind"], ("scenario", "assumption"), k)


class TcpConstants(unittest.TestCase):
    def test_tcplite_defaults_are_the_registered_rfc_values(self):
        from app.compare.tcplite import TcpLiteStack
        import inspect
        d = {k: v.default for k, v in inspect.signature(TcpLiteStack.__init__).parameters.items()}
        self.assertEqual((d["initial_rto"], d["min_rto"], d["max_rto"], d["r2_s"], d["syn_r2_s"]),
                         (R.param("tcp.initial_rto_s"), R.param("tcp.min_rto_s"), R.param("tcp.max_rto_s"),
                          R.param("tcp.r2_data_s"), R.param("tcp.r2_syn_s")))
        self.assertEqual(TcpLiteStack.DUPACK_THRESHOLD, R.param("tcp.dupack_threshold"))


class L2Model(unittest.TestCase):
    def test_calibration_matches_published_mean_and_std(self):
        m = R.CISCO340
        self.assertAlmostEqual(m.mean_ms, 399.8, places=1)
        self.assertAlmostEqual(m.std_ms, 63.2, places=1)
        rng = random.Random(7)
        xs = [m.sample_ms(rng) for _ in range(60000)]
        self.assertAlmostEqual(st.mean(xs), 399.8, delta=2.0)
        self.assertAlmostEqual(st.pstdev(xs), 63.2, delta=3.0)
        self.assertGreaterEqual(min(xs), 11 * 17.0)          # never below N * MinChannelTime

    def test_delay_is_not_constant_and_is_reproducible(self):
        c = N.research(3)
        a = [R.handoff_l2_delay_ms(c, i) for i in (1, 2, 3)]
        self.assertEqual(a, [R.handoff_l2_delay_ms(c, i) for i in (1, 2, 3)])
        self.assertGreater(len(set(a)), 1)


class GilbertElliottModel(unittest.TestCase):
    def test_exponential_sojourns_and_loss_fraction(self):
        g = R.GilbertElliott(0.05, 100.0, random.Random(1))
        n, lost, runs, cur = 400000, 0, [], 0
        for i in range(n):
            b = g.lose(i * 10_000_000)                          # 100 packets/s
            lost += b
            if b: cur += 1
            elif cur: runs.append(cur); cur = 0
        self.assertAlmostEqual(lost / n, 0.05, delta=0.01)
        self.assertAlmostEqual(st.mean(runs) * 0.010, 0.100, delta=0.02)    # burst mean ~100 ms (10 ms packet spacing)
        mu = st.mean(runs)
        self.assertAlmostEqual(st.pstdev(runs) / mu, 1.0, delta=0.15)      # exponential/geometric: CV ~ 1

    def test_transition_probability_conversion(self):
        f, bad, good = R.ge_from_transition_probs(0.0515509, 0.946863, 100.0)
        self.assertAlmostEqual(f, 0.0516, places=3)
        self.assertAlmostEqual(bad, 105.6, delta=0.1)


class Dwell(unittest.TestCase):
    def test_floor_and_exponential_shape(self):
        c = CampaignConfig(name="t", duration_s=40.0, approaches=["mip-basic"], schedule={"dwell_model": "exponential", "dwell_s": 3.0})
        d = [draw_schedule(c, k)[1]["dwell_s"] for k in range(3000)]
        self.assertGreaterEqual(min(d), 1.0)                    # RFC 5944 section 1.3
        self.assertAlmostEqual(st.mean(d), 3.0, delta=0.15)
        self.assertAlmostEqual(st.pstdev([x - 1 for x in d]) / st.mean([x - 1 for x in d]), 1.0, delta=0.1)


class EndToEnd(unittest.TestCase):
    def loss_per_handoff(self, approach, conds, n=12):
        out = []
        for s in range(1, n + 1):
            r = run_experiment(ExperimentSpec(approach=approach, run_id=f"r{s}", conditions=conds(s), detect_delay_ms=0.0, seed=s),
                               Path(tempfile.mkdtemp()))
            self.assertEqual(r.status, "ok", r.reason)
            out += [h["loss_packets"] for h in r.metrics["handoffs"]]
        return out

    def test_ideal_profile_is_constant_research_profile_is_not(self):
        ideal = self.loss_per_handoff("mip-basic", N.ideal, 4)
        self.assertEqual(len(set(ideal)), 1)                    # the behaviour the review criticised
        res = self.loss_per_handoff("mip-basic", N.research)
        self.assertGreater(len(set(res)), 6)
        self.assertGreater(st.mean(res), 30)                    # ~400 ms scan + registration at 100 packets/s

    def test_make_before_break_hides_the_scan(self):
        res = self.loss_per_handoff("mip-mbb", N.research)
        self.assertLess(st.median(res), 3)


if __name__ == "__main__":
    unittest.main()
