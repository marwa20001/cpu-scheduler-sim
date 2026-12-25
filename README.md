# CPU Scheduler Simulator

A discrete-time simulator of operating-system **CPU scheduling**: FCFS, SJF, SRTF, Round Robin, non-preemptive and preemptive priority (with optional aging), and a **multi-level feedback queue (MLFQ)** with priority boost. It models context-switch cost, produces text Gantt charts, and compares algorithms on hundreds of random workloads.

Standard library only.

## Algorithms

| Algorithm | Preemptive | Idea |
|---|---|---|
| FCFS | no | run in arrival order (ties keep submission order) |
| SJF | no | shortest burst among arrived jobs |
| SRTF | yes | shortest remaining time, re-checked every tick |
| Round Robin | yes | fixed time quantum, arrivals queue ahead of the preempted job |
| Priority | no / yes | lowest priority number first; aging lifts waiting jobs one level per N ticks |
| MLFQ | yes | new jobs start at the top queue (quantum 4), using a full quantum demotes a job (quantum 8, then FCFS), all jobs return to the top every 100 ticks |

Metrics per run: average and maximum waiting time, response time (first time on the CPU), turnaround, context switches, CPU utilisation and throughput. Every run checks that each job ran exactly its burst length.

## Usage

```bash
$ cat examples.csv
pid,arrival,burst,priority
P1,0,8,2
P2,1,4,1
P3,2,9,3
P4,3,5,2

$ python -m sched examples.csv --algorithm SRTF --gantt
SRTF                 waiting   6.50  response   4.25  turnaround  13.00  switches 4
|#|#P2#|##P4#|###P1##|####P3###|
0 1    5     10      17        26

$ python -m sched examples.csv --algorithm all --cs 1     # every algorithm, 1-tick context switches
```

## Results on random workloads

`python -m sched.experiments --workloads 300`: 300 workloads of 20 jobs each, Poisson arrivals (mean gap 5 ticks), 70% short interactive jobs (mean burst 3) and 30% long batch jobs (mean burst 30), 1-tick context switches. Averages over all workloads:

| Algorithm | Avg waiting | Avg response | Max waiting | Context switches | CPU utilisation |
|---|---|---|---|---|---|
| FCFS | 77.6 | 77.6 | 154.7 | 19 | 89% |
| SJF | 34.1 | 34.1 | 136.1 | 19 | 89% |
| **SRTF** | **21.7** | 16.3 | 143.6 | 25 | 86% |
| Round Robin (q = 4) | 56.6 | 17.7 | 182.8 | 59 | 77% |
| Priority | 78.7 | 78.7 | 188.7 | 19 | 89% |
| Priority, preemptive | 75.7 | 69.0 | 195.9 | 23 | 87% |
| **MLFQ** | 49.9 | **6.5** | 176.9 | 45 | 81% |

Round Robin quantum sweep (same workloads):

| Quantum | 1 | 2 | 4 | 8 | 16 | 32 |
|---|---|---|---|---|---|---|
| Avg waiting | 98.8 | 69.4 | 56.6 | **52.0** | 55.6 | 63.8 |
| Avg response | **10.3** | 12.8 | 17.7 | 25.8 | 37.7 | 53.0 |
| CPU utilisation | 54% | 67% | 77% | 83% | 86% | 88% |

What this shows:

* **SRTF** gives the lowest average waiting time (a test confirms it is never beaten on sample workloads), but it needs to know burst lengths in advance, which a real OS does not.
* **MLFQ** needs no such knowledge and gives by far the best response time (6.5 ticks): short interactive jobs finish in the top queue while long jobs sink. Its cost is more context switches and longer waits for batch jobs.
* **Round Robin** trades response time against overhead: a 1-tick quantum responds fastest but spends almost half the CPU on context switches; around 8 ticks gave the lowest average wait here.
* **Priority** scheduling without aging starves low-priority jobs; with aging, a low-priority job that waited 90 ticks gets the CPU after 40 (see tests).

Full numbers: [`results/comparison.json`](results/comparison.json).

## Tests

```bash
pip install pytest && pytest -q     # 17 tests
```

Includes the classic textbook cases from *Operating System Concepts* (Silberschatz, Galvin and Gagne): FCFS convoy effect (17 vs 3 average wait), SJF (7), SRTF (6.5), Round Robin q = 4 (5.67) and priority (8.2), plus aging, idle gaps, context-switch accounting, MLFQ favouring short jobs, and a completeness check for every algorithm on random workloads.

## Limitations

* Single CPU, CPU-bound jobs only: no I/O bursts or blocking.
* Burst lengths are known to SJF and SRTF; real schedulers estimate them (for example with exponential averaging).

## License

MIT
