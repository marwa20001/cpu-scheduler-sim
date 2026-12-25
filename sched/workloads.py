"""Random workloads: Poisson arrivals, mostly short interactive jobs and a few long batch jobs."""

from __future__ import annotations

import random

from .core import Process


def mixed(n: int = 20, mean_gap: float = 5.0, short_share: float = 0.7, seed: int = 0) -> list[Process]:
    r = random.Random(seed)
    t, out = 0.0, []
    for i in range(n):
        t += r.expovariate(1 / mean_gap)
        if r.random() < short_share:
            burst = max(1, round(r.expovariate(1 / 3)))
        else:
            burst = max(5, round(r.expovariate(1 / 30)))
        out.append(Process(f"P{i + 1}", int(t), burst, r.randint(1, 5)))
    return out
