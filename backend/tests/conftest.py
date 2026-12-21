"""Mechanics tests assert exact protocol timings, so they run in the impairment-free IDEAL profile. Tests of the research profile
(test_research_*.py) select it explicitly with NetworkConditions.research()."""
import os

os.environ.setdefault("NETSIM_PROFILE", "ideal")
