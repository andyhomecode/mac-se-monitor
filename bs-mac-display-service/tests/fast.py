#!/usr/bin/env python3
"""All the tests, in several processes at once: python3 bs-mac-display-service/tests/fast.py [part of a name ...]

The same tests as `python3 -m unittest discover`. The long ones go through every scene, so each process takes a share of those: see part()."""
import os
import subprocess
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor

MANY = 7
SHARED = ("_draw_for_ten_minutes", "_every_page_by_wheel", "_every_way_in_and_out", "_draw_with_made_up_data", "_draw_with_no_data_at_all", "_can_be_shorter_and_longer", "_to_a_new_moon", "_to_a_waning_moon")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]


def names(suite):
    for t in suite:
        yield from names(t) if isinstance(t, unittest.TestSuite) else [t.id()]


def run(job):
    some, part = job
    env = dict(os.environ, TEST_PART=part, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
    p = subprocess.run([sys.executable, "-m", "unittest", *some], cwd=HERE, env=env, capture_output=True, text=True, timeout=900)
    return p.returncode, p.stderr


if __name__ == "__main__":
    every = [n for n in names(unittest.defaultTestLoader.loadTestsFromName("test_show")) if not sys.argv[1:] or any(a in n for a in sys.argv[1:])]
    shared, rest = [n for n in every if n.endswith(SHARED)], [n for n in every if not n.endswith(SHARED)]
    jobs = [(shared, f"{k}/{MANY}") for k in range(MANY)] * bool(shared) + [(rest[k::MANY], "0/1") for k in range(MANY) if rest[k::MANY]]
    with ThreadPoolExecutor(MANY) as pool:
        done = list(pool.map(run, jobs))
    bad = [said for code, said in done if code]
    print("\n".join(bad))
    print(f"{len(every)} tests", "FAILED" if bad or not every else "OK")
    sys.exit(bool(bad or not every))
