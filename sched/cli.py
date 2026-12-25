"""Schedule processes from a CSV (pid,arrival,burst[,priority]).

    python -m sched jobs.csv --algorithm SRTF --gantt
    python -m sched jobs.csv --algorithm all
"""

from __future__ import annotations

import argparse
import csv
import sys

from .algorithms import ALGORITHMS, round_robin
from .core import Process, gantt, metrics


def read_csv(path) -> list[Process]:
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    return [Process(r["pid"], int(r["arrival"]), int(r["burst"]), int(r.get("priority") or 0)) for r in rows]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="sched")
    ap.add_argument("csv")
    ap.add_argument("--algorithm", default="all", help=f"one of {', '.join(ALGORITHMS)}, RR, or all")
    ap.add_argument("--quantum", type=int, default=4)
    ap.add_argument("--cs", type=int, default=0)
    ap.add_argument("--gantt", action="store_true")
    args = ap.parse_args(argv)
    try:
        procs = read_csv(args.csv)
    except (OSError, KeyError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    algs = dict(ALGORITHMS)
    algs["RR"] = lambda p, cs=0: round_robin(p, args.quantum, cs)
    names = list(ALGORITHMS) if args.algorithm == "all" else [args.algorithm]
    for name in names:
        if name not in algs:
            print(f"error: unknown algorithm {name}", file=sys.stderr)
            return 2
        slices, sw = algs[name](procs, cs=args.cs)
        m = metrics(procs, slices, sw)
        print(f"{name:20} waiting {m['avg_waiting']:6.2f}  response {m['avg_response']:6.2f}  "
              f"turnaround {m['avg_turnaround']:6.2f}  switches {m['context_switches']}")
        if args.gantt:
            print(gantt(slices) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
