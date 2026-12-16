# University Course Registration System
## An Operating Systems Course Project Demonstrating Threads, Synchronization and CPU Scheduling

**Technology:** Python 3, Tkinter, SQLite, threading (Lock, Semaphore, Condition)
**Platform:** Windows 10 / Windows 11
**Semester project deliverable:** application source code + database + verification suite + this report

---

## 1. Abstract

This project is a fully functional University Course Registration System built as a desktop
application in Python 3 with a Tkinter graphical interface and a persistent SQLite database.
Its purpose is dual: it performs real student/course/registration management, and it
deliberately demonstrates the core concepts of an Operating Systems course inside the working
application itself — threads executing concurrent registration requests, a reproduced and then
eliminated race condition on a shared course-seat counter, a mutex protecting the registration
critical section, a counting semaphore bounding access to a shared registration resource, a
monitor built on a condition variable that parks blocked threads until a seat is freed, and a
CPU scheduling simulator implementing First Come First Serve (FCFS), Shortest Job First (SJF)
and Round Robin (RR) with completion, turnaround and waiting-time metrics plus Gantt charts.
Every mechanism is real code executing real threads against a real database; nothing is a mock.
A headless verification suite of 18 checks confirms each required scenario, including that two
threads racing for the last seat of a course produce exactly one successful registration and a
seat count that never becomes negative.

---

## 2. Objectives

1. Build a working university registration system with persistent storage.
2. Process multiple student registration requests simultaneously using threads.
3. Reproduce a race condition on a shared seat counter, then eliminate it with a mutex.
4. Bound concurrent access to a shared resource with a counting semaphore.
5. Implement monitor-style synchronization with `threading.Condition`.
6. Implement and compare FCFS, SJF and Round Robin CPU scheduling.
7. Guarantee database consistency using transactions.
8. Verify all behaviours with automated, repeatable tests.

---

## 3. Tools and Technologies

| Component | Choice | Reason |
|---|---|---|
| Language | Python 3 | Beginner-friendly, standard threading and SQLite libraries |
| GUI | Tkinter | Ships with Python; native widgets on Windows |
| Database | SQLite (sqlite3) | File-based persistence; real transactions |
| Concurrency | threading.Thread, Lock, Semaphore, Condition, Barrier | Direct OS-concept primitives |
| Testing | Custom headless suite (test_core.py) | Runs without a GUI for classroom/CI verification |

No third-party packages are required; `requirements.txt` documents this explicitly.

---

## 4. Project Structure

```
University Course Registration System/
    main.py             Tkinter GUI: sidebar navigation + 9 pages
    database.py         SQLite layer, transactions, seeding, dashboard statistics
    student.py          Student model + create/read/update/delete (CRUD)
    course.py           Course model + CRUD with seat recomputation
    registration.py     Mutex-protected registration critical section + threads demo
    race_condition.py   Repeatable race condition simulator (without/with mutex)
    synchronization.py  Semaphore simulator + thread-safe event log
    monitor.py          Monitor simulator (threading.Condition)
    cpu_scheduling.py   FCFS, SJF, Round Robin algorithms + Gantt data
    test_core.py        Headless verification suite (18 checks)
    requirements.txt     Dependency notes
    README.md           Developer documentation and demo script
    REPORT.md           This report
    database/           registration.db (created automatically, persists across restarts)
    assets/             Screenshots for the report appendix
```

---

## 5. Application Modules (User-Facing)

1. **Dashboard** — cards for total registered students, total courses, total registrations and
   remaining course seats, plus a recent-registration-activity table produced by live SQL joins.
2. **Student Management** — add, search, update and delete students (ID, name, email,
   department, semester) with validation, duplicate-ID rejection and confirmation dialogs.
3. **Course Management** — add, search, update and delete courses (ID, name, instructor,
   credit hours, total seats). Available seats are recomputed from actual registration rows, so
   shrinking a course's seats below its registered count is refused.
4. **Course Registration** — register a selected student into a selected course, view any
   student's registered courses, and cancel a registration (which returns the seat). The same
   page hosts the live THREADS demonstration panel.
5. **Race Condition Simulator** — repeatable two-thread contention for one remaining seat,
   runnable with synchronization disabled (incorrect result shown and explained) or enabled
   with a mutex (correct result shown and explained).
6. **Synchronization Simulator** — Section A: counting semaphore with live counters for free
   slots, waiting threads, threads inside the resource and completions. Section B: monitor
   demonstration in which threads finding the course full block on the condition variable and
   are woken by a cancellation's `notify_all()`.
7. **CPU Scheduling Simulator** — manual process entry (arrival/burst) or sample loading,
   quantum control for RR, per-process completion/turnaround/waiting table, average metrics and
   a colour-coded Gantt chart drawn on a canvas, with an explanation of each algorithm.
8. **OS Concepts** — plain-English explanations of process, thread, multithreading, critical
   section, race condition, semaphore, mutex, monitor, CPU scheduling, FCFS, SJF and RR, each
   mapped to the exact file and function in this project that implements it.
9. **About Project** — stack summary, structure, concept-to-file map and run instructions.

---

## 6. Database Design

Tables (file `database/registration.db`, auto-created and seeded):

```sql
students(student_id TEXT PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL,
         department TEXT NOT NULL, semester INTEGER NOT NULL)

courses(course_id TEXT PRIMARY KEY, name TEXT NOT NULL, instructor TEXT NOT NULL,
        credit_hours INTEGER NOT NULL, total_seats INTEGER NOT NULL,
        available_seats INTEGER NOT NULL)

registrations(id INTEGER PRIMARY KEY AUTOINCREMENT,
             student_id TEXT REFERENCES students(student_id) ON DELETE CASCADE,
             course_id TEXT REFERENCES courses(course_id) ON DELETE CASCADE,
             registered_at TEXT NOT NULL)
CREATE UNIQUE INDEX uniq_registration ON registrations(student_id, course_id);
```

Concurrency safety of the data layer:

* One process-wide connection is shared by all worker threads and guarded by an `RLock`
  (mutex on the shared connection).
* Multi-statement writes run inside `BEGIN IMMEDIATE ... COMMIT` transactions with rollback on
  error, so a registration can never persist as a half-written record (seat decremented
  without a row, or a row without the seat decrement).
* The unique index gives a database-level second line of defence against duplicate
  registrations even if application logic were bypassed.

---

## 7. Operating System Concepts — Implementation Details

### 7.1 Threads
`registration.register_many_concurrent(course_id, n, log)` creates `n` real
`threading.Thread` objects (`RegThread-1..n`) that concurrently invoke the protected
`register_student()`. Each thread appends lifecycle events (thread ID, student name, request,
status, result) to a thread-safe event log that the Tkinter main thread polls every 150 ms —
a producer/consumer arrangement in which GUI widgets are never touched from worker threads.

### 7.2 Critical Section
The critical section in `registration.register_student()` consists of exactly four steps that
touch shared data:

1. check available seats,
2. check duplicate registration,
3. insert the registration record,
4. decrement available seats.

All four execute while holding `registration.registration_lock` (a `threading.Lock`) and inside
one SQLite transaction, making the sequence atomic with respect to both other threads and
process crashes.

### 7.3 Race Condition
`race_condition.py` constructs a repeatable trial: a course with one remaining seat; two
student threads released simultaneously by a `threading.Barrier`; and an explicit
`read → deliberate pause → write` sequence against a shared seat counter.

* **Without synchronization:** both threads read `available == 1`, both conclude a seat is
  free, both register, and one thread's decrement is lost (the classic *lost update*). The
  one-seat course ends up holding two registered students.
* **With synchronization:** the identical code wraps read-check-write in
  `threading.Lock`; exactly one student registers, the other receives "course FULL", and the
  counter never goes negative.

The simulator runs several trials per press of the button and reports how many trials were
overbooked, making the demonstration repeatable for the instructor.

### 7.4 Mutex
The mutex is `registration.registration_lock`. It guarantees mutual exclusion for the critical
section described in 7.2 and is also the lock used by the synchronized mode of the race
simulator. Cancellation (`cancel_registration`) acquires the same mutex, so a concurrent
cancel/register pair cannot interleave.

### 7.5 Semaphore
`synchronization.SemaphoreDemo` models the registration desk as a room with N chairs: a
`threading.Semaphore(N)` admits at most N student threads into the shared registration
resource at a time. Threads call `acquire()` (blocking when no slot is free) and `release()`
when finished. The GUI shows, live: free slots, threads waiting, threads inside the resource,
and completions — and "inside" provably never exceeds N.

### 7.6 Monitor
`monitor.CourseMonitor` implements the monitor construct: one lock, the shared variables it
protects (seat availability, registered set, waiter count), and a `threading.Condition`.
A thread that finds the course full executes `condition.wait()`, which releases the lock and
parks the thread in the operating system's wait queue (blocking, not busy waiting). A
cancellation executes `condition.notify_all()`, moving waiters back to the ready state; each
waiter re-checks the condition *while holding the monitor's lock*, so exactly one waiter
consumes the freed seat and overbooking remains impossible.

### 7.7 CPU Scheduling
`cpu_scheduling.py` implements three schedulers as pure functions over process records
`(pid, arrival, burst)`:

* **FCFS** — FIFO ready queue, non-preemptive; suffers the convoy effect.
* **SJF** — non-preemptive selection of the arrived process with the smallest burst; optimal
  average waiting time among non-preemptive policies, but can starve long jobs.
* **Round Robin** — each ready process receives one quantum, is preempted, and rejoins the
  tail of the circular queue; small response time for all processes.

Outputs per process: completion time, turnaround time (CT − arrival) and waiting time
(TAT − burst); plus averages and Gantt segments rendered as a canvas timeline chart.

---

## 8. Verification and Results

Command: `python test_core.py` (headless — no GUI required). Latest run output:

```
=== Registration rules (SQLite, mutex protected) ===
  [PASS] 1. successful registration
  [PASS] 1b. seat decremented — 4/5
  [PASS] 2. course became full — 0 seats left
  [PASS] 2b. registration denied when course full — Digital Logic Design is FULL
  [PASS] 3. duplicate registration rejected — ... duplicate blocked.
  [PASS] 3c. cancellation returns the seat
=== Last-seat contention (threads + mutex + transaction) ===
  [PASS] 4. exactly one racer won the last seat — registrations=1, seats left=0
  [PASS] 4b. seat count never negative — available=0
=== Race condition simulator ===
  [PASS] 5. race reproduced WITHOUT synchronization — overbooked 5/5 trials
  [PASS] 6. mutex prevents the race — correct 5/5 trials
=== Semaphore synchronization ===
  [PASS] 7. semaphore capped concurrency at N slots — completed=6
=== Monitor synchronization ===
  [PASS] 8a. threads blocked on the monitor condition — 3 wait events
  [PASS] 8b. notify_all let a waiter register — registered=2
  [PASS] 8c. no overbooking through the monitor — available=0
=== CPU scheduling algorithms ===
  [PASS] 9.  FCFS metrics — avg WT=5.75, avg TAT=11.25
  [PASS] 10. SJF metrics — avg WT=5.25 (waiting times 0/4/12/5)
  [PASS] 11. Round Robin conservation — executed 22 == total burst 22; avg WT=9.75
  [PASS] 11b. Round Robin waiting times all non-negative
RESULT: 18 passed, 0 failed
ALL SCENARIOS VERIFIED SUCCESSFULLY
```

Additional end-to-end check of the threads demonstration against the real database
(course CS-304 with 5 seats, 8 concurrent registration threads): exactly 5 registrations were
granted and 3 rejected with "course FULL"; available seats ended at 0 and never went negative.
A second identical run reproduced the same outcome, confirming the demo is repeatable.

Scheduling comparison on the sample process set (P1: arrival 0/burst 5; P2: 1/3; P3: 2/8;
P4: 3/6):

| Algorithm | Average Waiting Time | Average Turnaround Time |
|---|---|---|
| FCFS | 5.75 | 11.25 |
| SJF | 5.25 | 10.75 |
| Round Robin (q=2) | 9.75 | 15.75 |

SJF achieves the lowest average waiting time, as theory predicts; Round Robin trades average
waiting time for uniformly small response time — visible directly in the app's Gantt charts.

---

## 9. How to Run

```powershell
python main.py       # launch the GUI (window titled "University Course Registration System")
python test_core.py   # optional: print the verification suite results
```

Database seeding and schema creation are automatic on first launch; data persists in
`database/registration.db` across restarts.

---

## 10. Limitations and Future Work

* Registration rules demonstrated are seat capacity and duplicates; prerequisites, timetable
  clashes and credit-load caps can be added on the same critical-section pattern.
* The scheduling simulator covers FCFS, SJF and RR; Priority scheduling and pre-emptive SRTF
  are natural extensions of the same pure-function design.
* Tkinter is single-threaded by design; the project therefore also demonstrates the correct
  pattern for combining threads with a GUI (worker threads communicate through a locked,
  polled event log).

## 11. Conclusion

The system meets every stated requirement: it manages students, courses and registrations with
persistent SQLite storage and transactions; it executes concurrent student requests on real
threads; it reproduces a genuine race condition and eliminates it with a mutex; it bounds
resource access with a counting semaphore; it implements monitor semantics with a condition
variable; and it simulates FCFS, SJF and Round Robin scheduling with correct, hand-verified
metrics and Gantt visualisation. All eleven required scenarios, implemented as 18 automated
checks, pass, making the project suitable for live demonstration.

## Appendix — Screenshots

Save demonstration captures into `assets/` and reference them here, e.g.
`assets/dashboard.png`, `assets/race_condition_without_sync.png`,
`assets/race_condition_with_mutex.png`, `assets/semaphore_demo.png`,
`assets/monitor_demo.png`, `assets/scheduling_round_robin.png`.
