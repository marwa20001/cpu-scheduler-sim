"""Simulation core: processes, Gantt timeline and metrics.

Time is discrete (integer ticks). Each algorithm returns a list of
``Slice(pid, start, end)`` covering when each process held the CPU;
context switches cost ``cs`` idle ticks when the CPU moves between
two different processes.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Process:
    pid: str
    arrival: int
    burst: int
    priority: int = 0  # lower number = higher priority

    def __post_init__(self):
        if self.burst <= 0 or self.arrival < 0:
            raise ValueError(f"{self.pid}: burst must be positive and arrival non-negative")


@dataclass(frozen=True)
class Slice:
    pid: str  # "idle" or "cs" for gaps
    start: int
    end: int


class Timeline:
    def __init__(self, cs: int = 0):
        self.slices: list[Slice] = []
        self.t = 0
        self.cs = cs
        self.last_pid: str | None = None
        self.switches = 0

    def run(self, pid: str, ticks: int):
        if self.last_pid is not None and pid != self.last_pid:
            self.switches += 1
            if self.cs:
                self.slices.append(Slice("cs", self.t, self.t + self.cs))
                self.t += self.cs
        if self.slices and self.slices[-1].pid == pid:
            last = self.slices.pop()
            self.slices.append(Slice(pid, last.start, self.t + ticks))
        else:
            self.slices.append(Slice(pid, self.t, self.t + ticks))
        self.t += ticks
        self.last_pid = pid

    def idle_until(self, t: int):
        if t > self.t:
            self.slices.append(Slice("idle", self.t, t))
            self.t = t


def metrics(procs: list[Process], slices: list[Slice], switches: int) -> dict:
    per = {}
    for p in procs:
        mine = [s for s in slices if s.pid == p.pid]
        ran = sum(s.end - s.start for s in mine)
        if ran != p.burst:
            raise AssertionError(f"{p.pid} ran {ran} ticks, burst is {p.burst}")
        finish = max(s.end for s in mine)
        first = min(s.start for s in mine)
        per[p.pid] = {"finish": finish, "turnaround": finish - p.arrival,
                      "waiting": finish - p.arrival - p.burst, "response": first - p.arrival}
    n = len(procs)
    end = max(s.end for s in slices)
    busy = sum(s.end - s.start for s in slices if s.pid not in ("idle", "cs"))
    start = min(p.arrival for p in procs)
    return {
        "per_process": per,
        "avg_turnaround": sum(v["turnaround"] for v in per.values()) / n,
        "avg_waiting": sum(v["waiting"] for v in per.values()) / n,
        "avg_response": sum(v["response"] for v in per.values()) / n,
        "max_waiting": max(v["waiting"] for v in per.values()),
        "makespan": end - start,
        "cpu_utilisation": busy / (end - start),
        "context_switches": switches,
        "throughput_per_100_ticks": 100 * n / (end - start),
    }


def gantt(slices: list[Slice], width: int = 72) -> str:
    """Compact text Gantt chart."""
    end = slices[-1].end
    scale = max(1, -(-end // width))
    row, labels = "", ""
    for s in slices:
        cells = max(1, (s.end - s.start) // scale)
        ch = "." if s.pid == "idle" else "~" if s.pid == "cs" else "#"
        name = "" if s.pid in ("idle", "cs") else s.pid
        row += "|" + (name.center(cells, ch) if len(name) <= cells else ch * cells)
        labels += str(s.start).ljust(cells + 1)
    return row + "|\n" + labels + str(end)
