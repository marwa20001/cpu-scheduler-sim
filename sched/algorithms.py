"""Scheduling algorithms. Each takes processes and returns (slices, switches)."""

from __future__ import annotations

from collections import deque

from .core import Process, Timeline


def _sorted(procs):
    return sorted(procs, key=lambda p: p.arrival)  # stable: ties keep submission order


def fcfs(procs: list[Process], cs: int = 0):
    tl = Timeline(cs)
    for p in _sorted(procs):
        tl.idle_until(p.arrival)
        tl.run(p.pid, p.burst)
    return tl.slices, tl.switches


def _nonpreemptive(procs, key, cs):
    tl = Timeline(cs)
    pending = _sorted(procs)
    ready: list[Process] = []
    while pending or ready:
        while pending and pending[0].arrival <= tl.t:
            ready.append(pending.pop(0))
        if not ready:
            tl.idle_until(pending[0].arrival)
            continue
        p = min(ready, key=key)
        ready.remove(p)
        tl.run(p.pid, p.burst)
    return tl.slices, tl.switches


def sjf(procs, cs: int = 0):
    """Shortest job first, non-preemptive."""
    return _nonpreemptive(procs, lambda p: (p.burst, p.arrival, p.pid), cs)


def priority_np(procs, cs: int = 0):
    return _nonpreemptive(procs, lambda p: (p.priority, p.arrival, p.pid), cs)


def _preemptive(procs, key, cs, aging: int = 0):
    """Tick-by-tick preemptive scheduler. ``key(p, remaining, waited)`` picks the next process."""
    tl = Timeline(cs)
    pending = _sorted(procs)
    remaining = {p.pid: p.burst for p in procs}
    waited = {p.pid: 0 for p in procs}
    ready: list[Process] = []
    while pending or ready:
        while pending and pending[0].arrival <= tl.t:
            ready.append(pending.pop(0))
        if not ready:
            tl.idle_until(pending[0].arrival)
            continue
        p = min(ready, key=lambda q: key(q, remaining[q.pid], waited[q.pid]))
        before = tl.t
        tl.run(p.pid, 1)
        for q in ready:
            if q is not p:
                waited[q.pid] += tl.t - before
        waited[p.pid] = 0
        remaining[p.pid] -= 1
        if remaining[p.pid] == 0:
            ready.remove(p)
    return tl.slices, tl.switches


def srtf(procs, cs: int = 0):
    """Shortest remaining time first (preemptive SJF)."""
    return _preemptive(procs, lambda p, rem, w: (rem, p.arrival, p.pid), cs)


def priority_p(procs, cs: int = 0, aging: int = 0):
    """Preemptive priority. With ``aging`` > 0, priority improves by 1 every ``aging`` ticks of waiting."""
    if aging:
        return _preemptive(procs, lambda p, rem, w: (p.priority - w // aging, p.arrival, p.pid), cs)
    return _preemptive(procs, lambda p, rem, w: (p.priority, p.arrival, p.pid), cs)


def round_robin(procs, quantum: int = 4, cs: int = 0):
    if quantum <= 0:
        raise ValueError("quantum must be positive")
    tl = Timeline(cs)
    pending = deque(_sorted(procs))
    remaining = {p.pid: p.burst for p in procs}
    queue: deque[Process] = deque()

    def admit():
        while pending and pending[0].arrival <= tl.t:
            queue.append(pending.popleft())

    admit()
    while queue or pending:
        if not queue:
            tl.idle_until(pending[0].arrival)
            admit()
            continue
        p = queue.popleft()
        run = min(quantum, remaining[p.pid])
        tl.run(p.pid, run)
        remaining[p.pid] -= run
        admit()  # arrivals during the slice go ahead of the preempted process
        if remaining[p.pid]:
            queue.append(p)
    return tl.slices, tl.switches


def mlfq(procs, quanta=(4, 8), boost: int = 100, cs: int = 0):
    """Multi-level feedback queue: new jobs start at the top; using a full quantum
    demotes a job; the last level is FCFS; every ``boost`` ticks all jobs return
    to the top so long jobs cannot starve."""
    levels = len(quanta) + 1
    tl = Timeline(cs)
    pending = deque(_sorted(procs))
    remaining = {p.pid: p.burst for p in procs}
    queues = [deque() for _ in range(levels)]
    next_boost = boost

    def admit():
        while pending and pending[0].arrival <= tl.t:
            queues[0].append(pending.popleft())

    admit()
    while pending or any(queues):
        if boost and tl.t >= next_boost:
            for q in queues[1:]:
                while q:
                    queues[0].append(q.popleft())
            next_boost = (tl.t // boost + 1) * boost
        level = next((i for i, q in enumerate(queues) if q), None)
        if level is None:
            tl.idle_until(pending[0].arrival)
            admit()
            continue
        p = queues[level].popleft()
        slice_len = quanta[level] if level < len(quanta) else remaining[p.pid]
        if level == levels - 1 and boost:
            slice_len = min(slice_len, max(1, next_boost - tl.t))
        # a job in a lower queue gives way as soon as a new job arrives
        run = min(slice_len, remaining[p.pid])
        if level > 0 and pending:
            run = min(run, max(1, pending[0].arrival - tl.t))
        tl.run(p.pid, run)
        remaining[p.pid] -= run
        admit()
        if remaining[p.pid]:
            used_full = level < len(quanta) and run == quanta[level]
            queues[min(level + 1, levels - 1) if used_full else level].append(p)
    return tl.slices, tl.switches


ALGORITHMS = {
    "FCFS": fcfs, "SJF": sjf, "SRTF": srtf, "RR(q=4)": lambda p, cs=0: round_robin(p, 4, cs),
    "Priority": priority_np, "Priority-preemptive": priority_p, "MLFQ": mlfq,
}
