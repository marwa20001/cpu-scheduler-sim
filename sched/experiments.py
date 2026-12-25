"""Compare algorithms on many random workloads.

    python -m sched.experiments --workloads 300
"""

from __future__ import annotations

import argparse
import json
import statistics
from pathlib import Path

from .algorithms import ALGORITHMS, round_robin
from .core import metrics
from .workloads import mixed

KEYS = ["avg_waiting", "avg_response", "avg_turnaround", "max_waiting", "context_switches", "cpu_utilisation"]


def summarise(results):
    return {k: round(statistics.mean(r[k] for r in results), 2) for k in KEYS}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--workloads", type=int, default=300)
    ap.add_argument("--cs", type=int, default=1, help="context switch cost in ticks")
    ap.add_argument("--out", default="results")
    args = ap.parse_args(argv)
    loads = [mixed(20, seed=s) for s in range(args.workloads)]
    res = {"workloads": args.workloads, "processes_per_workload": 20, "context_switch_ticks": args.cs, "algorithms": {}}
    for name, alg in ALGORITHMS.items():
        runs = []
        for w in loads:
            slices, sw = alg(w, cs=args.cs)
            runs.append(metrics(w, slices, sw))
        res["algorithms"][name] = summarise(runs)
    res["rr_quantum_sweep"] = {}
    for q in (1, 2, 4, 8, 16, 32):
        runs = []
        for w in loads:
            slices, sw = round_robin(w, q, cs=args.cs)
            runs.append(metrics(w, slices, sw))
        res["rr_quantum_sweep"][q] = summarise(runs)
    Path(args.out).mkdir(exist_ok=True)
    Path(args.out, "comparison.json").write_text(json.dumps(res, indent=2))
    print(f"{'algorithm':22}" + "".join(f"{k:>18}" for k in KEYS))
    for name, s in res["algorithms"].items():
        print(f"{name:22}" + "".join(f"{s[k]:>18}" for k in KEYS))
    print("\nRound robin quantum sweep")
    for q, s in res["rr_quantum_sweep"].items():
        print(f"q={q:<20}" + "".join(f"{s[k]:>18}" for k in KEYS))


if __name__ == "__main__":
    main()
