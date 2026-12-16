# University Course Registration System — Operating Systems Project

A complete, functional university course registration desktop application built
with **Python 3 + Tkinter + SQLite**, designed specifically to demonstrate core
**Operating System** concepts live: threads, race conditions, mutex locks,
counting semaphores, monitors (condition variables) and CPU scheduling
algorithms (FCFS, SJF, Round Robin).

Runs on Windows 10 / Windows 11 with nothing but an official Python 3 install.

---

## 1. Installation and running (Windows)

Open **PowerShell** in this folder and run:

```powershell
# optional: confirm Python and Tkinter are available (both ship with python.org installs)
python --version
python -c "import tkinter; print('tkinter OK')"

# there are no third-party dependencies; requirements.txt documents this
python -m pip install -r requirements.txt

# run the application
python main.py
```

Headless verification of every required scenario (no GUI needed):

```powershell
python test_core.py
```

The SQLite file is created automatically at `database/registration.db` on first
launch and is seeded with 6 students and 6 courses, so data persists across
restarts.

---

## 2. Folder structure

```
University Course Registration System/
    main.py              Tkinter GUI: sidebar navigation + all 9 pages
    database.py          SQLite layer, transactions, seeding, dashboard stats
    student.py           Student model + CRUD
    course.py            Course model + CRUD (seat recomputation)
    registration.py     Mutex-protected registration critical section + threads demo
    race_condition.py    Repeatable race condition simulator (without/with mutex)
    synchronization.py   Semaphore simulator + thread-safe event log
    monitor.py           Monitor simulator (threading.Condition)
    cpu_scheduling.py    FCFS / SJF / Round Robin algorithms + Gantt data
    test_core.py         Headless scenario verification suite (18 checks)
    requirements.txt     Dependency notes (standard library only)
    README.md            This document
    database/            registration.db (auto-created)
    assets/              Place demonstration screenshots here
```

---

## 3. The nine pages

| Page | What it does |
|---|---|
| Dashboard | Cards for registered students, courses, total registrations and remaining seats, plus a recent-activity table fed by live SQL joins |
| Students | Add / search / update / delete students (ID, name, email, department, semester) with validation and confirmations |
| Courses | Add / search / update / delete courses (ID, name, instructor, credit hours, total seats); available seats are recomputed from real registrations |
| Course Registration | Register a student, view a student's registered courses, cancel a registration, plus the live THREADS demo panel |
| Race Condition Simulator | Two threads fight for one seat; run without sync (overbooking reproduced) or with a mutex (correct result), over repeatable trials |
| Synchronization Simulator | Section A: counting semaphore with live slots/waiting/inside/completed counters. Section B: monitor demo where blocked threads wake on `notify_all()` |
| CPU Scheduling Simulator | Enter or load processes, run FCFS / SJF / Round Robin, see per-process completion, turnaround and waiting times, averages, and a Gantt chart drawn on a canvas |
| OS Concepts | Plain-English explanations of process, thread, multithreading, critical section, race condition, semaphore, mutex, monitor and the three schedulers, each tied to this project |
| About Project | Stack, structure, concept-to-file mapping and run instructions |

---

## 4. How each OS concept is implemented

### Threads
`registration.register_many_concurrent(course_id, n, log)` spawns `n` real
`threading.Thread` objects (named `RegThread-1..n`) that simultaneously call
`register_student()`. The Registration page shows each thread's ID, the student
name, the request, RUNNING/SUCCESS/REJECTED status and the result message,
updated live while threads run.

### Race condition (and its fix)
`race_condition.py` runs repeatable trials: a one-seat course, two student
threads released together by a `threading.Barrier`, and a deliberate
read → pause → write sequence on a shared seat counter.

* **Without synchronization:** both threads read `available = 1`, both pass the
  check, both register; one decrement is lost (lost update). Every trial
  overbooks — reproduced 5/5 trials in the test suite.
* **With `threading.Lock`:** the read-check-write sequence becomes a critical
  section; exactly one student registers, the other is rejected, and the
  counter can never go negative — 5/5 correct trials in the test suite.

### Mutex
`registration.registration_lock` is a module-level `threading.Lock` around the
whole critical section: seat check → duplicate check → insert registration row
→ decrement seats. The same sequence also runs inside an SQLite transaction
(`BEGIN IMMEDIATE ... COMMIT`), so even an error mid-way rolls back cleanly.

### Semaphore
`synchronization.SemaphoreDemo` models the registration desk: a
`threading.Semaphore(N)` admits at most N student threads to the shared
resource at once; everyone else waits on `acquire()` and proceeds when a
thread calls `release()`. The GUI displays free slots, waiting threads, threads
inside the resource and completions in real time, and "inside" never exceeds N.

### Monitor
`monitor.CourseMonitor` wraps a lock, the shared seat count and a
`threading.Condition`. Threads finding the course full call `condition.wait()`
(parked in the OS wait queue — no busy waiting). A cancellation calls
`notify_all()`, and waiters re-check the condition while still holding the
monitor lock, so exactly one waiter takes the freed seat and overbooking stays
impossible. The Sync page runs this scenario live: capacity 2 seats, 4 threads,
one cancellation after ~1.5 s.

### CPU scheduling
`cpu_scheduling.py` implements pure, testable functions:

* **FCFS** — FIFO ready queue, non-preemptive.
* **SJF** — non-preemptive shortest-burst-first selection among arrived jobs.
* **Round Robin** — quantum time slices with preemption to the queue tail.

Each returns per-process completion/turnaround/waiting times, averages, and
Gantt segments the GUI renders as a colored timeline chart. The page accepts
manual process entry or the bundled sample set, and explains each algorithm.

### Persistence
SQLite tables `students`, `courses`, `registrations` (unique index on
`(student_id, course_id)`) in `database/registration.db`. The single shared
connection is guarded by an `RLock`, and multi-statement writes use
transactions, keeping concurrent registration consistent across restarts.

---

## 5. Verified scenarios (`python test_core.py`)

The headless suite asserts, against the real database and real threads:

1. Successful registration (seat decremented exactly once)
2. Course-full registration denied
3. Duplicate registration rejected; cancellation returns the seat
4. Two threads racing for the last seat → exactly one winner, seats never negative
5. Race condition reproduced without synchronization (5/5 trials overbooked)
6. Race prevented with mutex (5/5 trials correct)
7. Semaphore caps concurrency at N slots; all threads complete
8. Monitor blocks threads on the condition, `notify_all()` wakes a waiter, no overbooking
9. FCFS metrics (avg WT 5.75, avg TAT 11.25 on the sample set)
10. SJF metrics (waiting times 0/4/12/5, avg WT 5.25)
11. Round Robin burst conservation (executed time equals total burst) and non-negative waiting times

Result of the latest run: **18 passed, 0 failed.**

---

## 6. Suggested live demonstration script (5–8 minutes)

1. **Dashboard** — point at the stat cards and recent activity table.
2. **Students / Courses** — add one student and one course live; restart the app
   to show persistence.
3. **Course Registration** — register a student, attempt the duplicate again
   (rejected), then run the THREADS demo on a small-seat course (e.g. CS-304,
   5 seats, 8 threads) and read the SUCCESS/REJECTED results aloud.
4. **Race Condition Simulator** — run WITHOUT sync (overbooking), then WITH
   mutex (correct), two or three trials each.
5. **Synchronization Simulator** — run the semaphore demo (watch "inside"
   never exceed slots), then the monitor demo (watch threads WAIT and wake on
   cancellation).
6. **CPU Scheduling Simulator** — load the sample processes, run FCFS, SJF and
   Round Robin, compare averages and Gantt charts.
7. **OS Concepts** — close by tying each concept to the exact file that
   implements it.

Screenshots for the report can be saved into `assets/` (see
`assets/README.txt` for suggested file names).
