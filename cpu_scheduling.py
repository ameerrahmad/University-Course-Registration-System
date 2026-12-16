"""
cpu_scheduling.py
=================
CPU SCHEDULING SIMULATOR — FCFS, SJF (non-preemptive) and Round Robin.

Each algorithm is a PURE function: it takes a list of process dicts
(pid, arrival, burst) and returns computed metrics plus a Gantt segment list
that the GUI draws on a Canvas. Keeping the algorithms free of Tkinter code
also makes them directly unit-testable (see test_core.py).

Metrics
-------
    Completion Time (CT) : clock time when the process finished
    Turnaround Time (TAT): CT - Arrival   (total time in the system)
    Waiting Time (WT)    : TAT - Burst   (time spent waiting in the ready queue)
"""

from collections import deque


def _result(algorithm, procs, rows, gantt, explanation=None):
    avg_wt = sum(r["waiting"] for r in rows) / len(rows) if rows else 0.0
    avg_tat = sum(r["turnaround"] for r in rows) / len(rows) if rows else 0.0
    return {
        "algorithm": algorithm,
        "rows": rows,
        "avg_waiting": avg_wt,
        "avg_turnaround": avg_tat,
        "gantt": gantt,
        "explanation": explanation or EXPLANATIONS.get(algorithm, ""),
    }


def _rows_for(order_completed, procs):
    by_pid = {p["pid"]: p for p in procs}
    rows = []
    for pid, ct in order_completed:
        p = by_pid[pid]
        tat = ct - p["arrival"]
        rows.append({
            "pid": pid,
            "arrival": p["arrival"],
            "burst": p["burst"],
            "completion": ct,
            "turnaround": tat,
            "waiting": tat - p["burst"],
        })
    return rows


# ---------------------------------------------------------------------------
# 1. First Come First Serve
# ---------------------------------------------------------------------------
def fcfs(procs):
    """
    FCFS: the ready queue is a plain FIFO queue. Whichever process arrives
    first runs to completion (non-preemptive). Simple and fair by arrival
    order, but short jobs can wait behind one long job (the convoy effect).
    """
    remaining = sorted(procs, key=lambda p: (p["arrival"], p["pid"]))
    clock = 0
    completed = []
    gantt = []
    for p in remaining:
        start = max(clock, p["arrival"])   # CPU idles if nothing is ready
        end = start + p["burst"]
        gantt.append((p["pid"], start, end))
        completed.append((p["pid"], end))
        clock = end
    return _result("First Come First Serve (FCFS)", procs, _rows_for(completed, procs), gantt)


# ---------------------------------------------------------------------------
# 2. Shortest Job First (non-preemptive)
# ---------------------------------------------------------------------------
def sjf(procs):
    """
    SJF: whenever the CPU becomes free, pick the READY process with the
    smallest burst time (ties broken by pid). Optimal average waiting time
    among non-preemptive schedulers, but long jobs can starve.
    """
    remaining = sorted(procs, key=lambda p: (p["arrival"], p["pid"]))
    clock = 0
    completed = []
    gantt = []
    ready = []
    while remaining or ready:
        while remaining and remaining[0]["arrival"] <= clock:
            ready.append(remaining.pop(0))
        if not ready:                        # CPU idle: jump to next arrival
            clock = remaining[0]["arrival"]
            continue
        ready.sort(key=lambda p: (p["burst"], p["pid"]))
        p = ready.pop(0)
        start = max(clock, p["arrival"])
        end = start + p["burst"]
        gantt.append((p["pid"], start, end))
        completed.append((p["pid"], end))
        clock = end
    return _result("Shortest Job First (SJF)", procs, _rows_for(completed, procs), gantt)


# ---------------------------------------------------------------------------
# 3. Round Robin
# ---------------------------------------------------------------------------
def round_robin(procs, quantum=2):
    """
    Round Robin: each process gets at most `quantum` time units, then it is
    preempted and moved to the tail of the circular ready queue. Time-sliced
    and responsive like a real interactive OS scheduler.
    """
    arrival_sorted = sorted(procs, key=lambda p: (p["arrival"], p["pid"]))
    queue = deque()
    remaining_burst = {p["pid"]: p["burst"] for p in procs}
    arrival_map = {p["pid"]: p["arrival"] for p in procs}
    clock = 0
    completed = []
    gantt = []
    i = 0                                   # next process to admit on arrival
    finished = {}

    def admit():
        nonlocal i
        while i < len(arrival_sorted) and arrival_sorted[i]["arrival"] <= clock:
            queue.append(arrival_sorted[i]["pid"])
            i += 1

    admit()
    while queue or i < len(arrival_sorted):
        if not queue:                        # idle CPU -> jump to next arrival
            clock = arrival_sorted[i]["arrival"]
            admit()
            continue
        pid = queue.popleft()
        run = min(quantum, remaining_burst[pid])
        start = clock
        clock += run
        remaining_burst[pid] -= run
        gantt.append((pid, start, clock))
        admit()                              # arrivals during this slice
        if remaining_burst[pid] > 0:
            queue.append(pid)                # preempted: back of the queue
        else:
            completed.append((pid, clock))
            finished[pid] = clock
    return _result(f"Round Robin (RR, quantum={quantum})", procs,
                  _rows_for(completed, procs), gantt, RR_EXPLANATION)


EXPLANATIONS = {
    "First Come First Serve (FCFS)":
        "FCFS keeps a FIFO ready queue: the first process to arrive is the "
        "first to run, and it keeps the CPU until it finishes (non-preemptive). "
        "It is the simplest scheduler, but one long process delays every short "
        "process behind it — the convoy effect.",
    "Shortest Job First (SJF)":
        "SJF always picks the ready process with the smallest burst time. It "
        "gives the lowest possible average waiting time for non-preemptive "
        "scheduling, but a stream of short jobs can starve a long job.",
}

RR_EXPLANATION = (
    "Round Robin gives every ready process a fixed time slice (the quantum), "
    "then preempts it and moves it to the back of the circular queue. "
    "Response time stays small even with long jobs, which is why interactive "
    "systems like Windows and Linux use RR variants."
)

SAMPLE_PROCESSES = [
    {"pid": "P1", "arrival": 0, "burst": 5},
    {"pid": "P2", "arrival": 1, "burst": 3},
    {"pid": "P3", "arrival": 2, "burst": 8},
    {"pid": "P4", "arrival": 3, "burst": 6},
]


def run(algorithm, procs, quantum=2):
    """Dispatch helper used by the GUI."""
    if not procs:
        return None
    if algorithm == "FCFS":
        return fcfs(procs)
    if algorithm == "SJF":
        return sjf(procs)
    if algorithm == "RR":
        return round_robin(procs, quantum)
    raise ValueError(f"Unknown algorithm: {algorithm}")
