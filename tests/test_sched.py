import pytest

from sched.algorithms import ALGORITHMS, fcfs, mlfq, priority_np, priority_p, round_robin, sjf, srtf
from sched.cli import main
from sched.core import Process, gantt, metrics
from sched.workloads import mixed


def P(*rows):
    return [Process(*r) for r in rows]


def avg_wait(alg, procs, **kw):
    slices, sw = alg(procs, **kw)
    return metrics(procs, slices, sw)["avg_waiting"]


# Classic textbook examples (Silberschatz, Galvin and Gagne, Operating System Concepts)
def test_fcfs_convoy_effect():
    assert avg_wait(fcfs, P(("P1", 0, 24), ("P2", 0, 3), ("P3", 0, 3))) == 17
    assert avg_wait(fcfs, P(("P2", 0, 3), ("P3", 0, 3), ("P1", 0, 24))) == 3


def test_sjf():
    assert avg_wait(sjf, P(("P1", 0, 6), ("P2", 0, 8), ("P3", 0, 7), ("P4", 0, 3))) == 7


def test_srtf():
    assert avg_wait(srtf, P(("P1", 0, 8), ("P2", 1, 4), ("P3", 2, 9), ("P4", 3, 5))) == 6.5


def test_round_robin():
    assert avg_wait(round_robin, P(("P1", 0, 24), ("P2", 0, 3), ("P3", 0, 3)), quantum=4) == pytest.approx(17 / 3)


def test_priority():
    procs = P(("P1", 0, 10, 3), ("P2", 0, 1, 1), ("P3", 0, 2, 4), ("P4", 0, 1, 5), ("P5", 0, 5, 2))
    assert avg_wait(priority_np, procs) == pytest.approx(8.2)


def test_aging_prevents_starvation():
    procs = [Process("low", 0, 5, 9)] + [Process(f"h{i}", i * 3, 3, 1) for i in range(30)]
    no_age = metrics(procs, *priority_p(procs))["per_process"]["low"]["response"]
    aged = metrics(procs, *priority_p(procs, aging=5))["per_process"]["low"]["response"]
    assert no_age == 90 and aged == 40  # without aging it waits for the whole stream of high-priority jobs


def test_idle_gaps_and_context_switch_cost():
    procs = P(("A", 0, 2), ("B", 10, 2))
    slices, sw = fcfs(procs, cs=1)
    assert [s.pid for s in slices] == ["A", "idle", "cs", "B"]
    m = metrics(procs, slices, sw)
    assert m["context_switches"] == 1 and m["cpu_utilisation"] == pytest.approx(4 / 13)


@pytest.mark.parametrize("name", list(ALGORITHMS))
def test_every_algorithm_completes_every_job(name):
    for seed in range(5):
        w = mixed(25, seed=seed)
        slices, sw = ALGORITHMS[name](w, cs=1)
        m = metrics(w, slices, sw)  # raises if any job ran a wrong number of ticks
        assert len(m["per_process"]) == 25


def test_srtf_minimises_average_waiting():
    for seed in range(10):
        w = mixed(15, seed=seed)
        best = avg_wait(srtf, w)
        for alg in (fcfs, sjf, round_robin, mlfq):
            assert best <= avg_wait(alg, w) + 1e-9


def test_mlfq_favours_short_jobs():
    procs = P(("batch", 0, 60), ("i1", 5, 2), ("i2", 20, 2), ("i3", 40, 2))
    m = metrics(procs, *mlfq(procs))
    assert all(m["per_process"][p]["response"] <= 4 for p in ("i1", "i2", "i3"))


def test_validation_and_gantt(tmp_path, capsys):
    with pytest.raises(ValueError):
        Process("x", 0, 0)
    slices, _ = fcfs(P(("A", 0, 3), ("B", 0, 2)))
    assert gantt(slices).startswith("|")
    f = tmp_path / "jobs.csv"
    f.write_text("pid,arrival,burst,priority\nP1,0,8,2\nP2,1,4,1\nP3,2,9,3\n")
    assert main([str(f), "--algorithm", "SRTF", "--gantt"]) == 0
    assert "SRTF" in capsys.readouterr().out
    assert main([str(f), "--algorithm", "nope"]) == 2
