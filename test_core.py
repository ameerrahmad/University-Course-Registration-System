"""
test_core.py
============
Headless verification of every scenario required by the project brief.

Run it with:  python test_core.py

No GUI is started, so it also works over a plain terminal. It exercises:

    1  successful student registration
    2  registration when a course is FULL
    3  duplicate registration rejected
    4  two students racing for the last seat (mutex protects the DB)
    5  race condition WITHOUT synchronization reproduced
    6  race condition prevented WITH mutex
    7  semaphore synchronization
    8  monitor synchronization (blocked thread wakes on notify)
    9  FCFS scheduling
   10  SJF scheduling
   11  Round Robin scheduling
"""

import threading

import cpu_scheduling
import database
import race_condition
import registration
import synchronization as sync

PASS, FAIL = [], []


def check(name, condition, detail=""):
    (PASS if condition else FAIL).append(name)
    print(f"  [{'PASS' if condition else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))


class SilentLog:
    """EventLog stand-in: collects events without any GUI."""

    def __init__(self):
        self.events = []
        self._lock = threading.Lock()

    def add(self, **event):
        with self._lock:
            self.events.append(event)

    def drain(self):
        with self._lock:
            events, self.events = self.events, []
        return events


def section(title):
    print(f"\n=== {title} ===")


def main():
    database.init_db(seed=True)
    database.reset_db()  # clean, deterministic state for every run
    log = SilentLog()

    # 1 + 2 + 3: registration rules against the real SQLite database --------
    section("Registration rules (SQLite, mutex protected)")
    ok, _ = registration.register_student("STU-1001", "CS-304")
    check("1. successful registration", ok)
    course_row = database.get_course("CS-304")
    check("1b. seat decremented", course_row["available_seats"] == course_row["total_seats"] - 1,
          f"{course_row['available_seats']}/{course_row['total_seats']}")

    # fill CS-201 (15 seats) so it becomes FULL
    filler = registration.ensure_demo_students(15, log)
    for row in filler:
        registration.register_student(row["student_id"], "EE-201")
    full = database.get_course("EE-201")
    check("2. course became full", full["available_seats"] == 0,
          f"{full['available_seats']} seats left")
    ok, msg = registration.register_student("STU-1002", "EE-201")
    check("2b. registration denied when course full", not ok and "FULL" in msg, msg)

    ok, msg = registration.register_student("STU-1001", "CS-304")
    check("3. duplicate registration rejected", not ok and "duplicate" in msg.lower(), msg)

    ok, msg = registration.cancel_registration("STU-1001", "CS-304")
    check("3c. cancellation returns the seat", ok and
          database.get_course("CS-304")["available_seats"] ==
          database.get_course("CS-304")["total_seats"], msg)

    # 4: last-seat contention against the database with real threads ---------
    section("Last-seat contention (threads + mutex + transaction)")
    target = "MG-101"  # 10 seats
    database.execute("UPDATE courses SET available_seats = 1 WHERE course_id = ?", (target,))
    racers = registration.ensure_demo_students(2 + 100, log)[-2:]
    threads = [threading.Thread(target=registration.register_student,
                                args=(r["student_id"], target, "TEST"))
               for r in racers]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    reg_count = database.query(
        "SELECT COUNT(*) AS c FROM registrations WHERE course_id = ?", (target,))[0]["c"]
    final = database.get_course(target)
    check("4. exactly one racer won the last seat", reg_count == 1,
          f"registrations={reg_count}, seats left={final['available_seats']}")
    check("4b. seat count never negative", final["available_seats"] >= 0,
          f"available={final['available_seats']}")

    # 5 + 6: in-memory race simulator ----------------------------------------
    section("Race condition simulator")
    no_sync = race_condition.run_race_simulation(False, trials=5, log=log)
    check("5. race reproduced WITHOUT synchronization",
          no_sync["overbooked_trials"] == 5 and no_sync["correct_trials"] == 0,
          f"overbooked {no_sync['overbooked_trials']}/5 trials")
    with_sync = race_condition.run_race_simulation(True, trials=5, log=log)
    check("6. mutex prevents the race",
          with_sync["overbooked_trials"] == 0 and with_sync["correct_trials"] == 5,
          f"correct {with_sync['correct_trials']}/5 trials")

    # 7: semaphore ------------------------------------------------------------
    section("Semaphore synchronization")
    demo = sync.SemaphoreDemo(SilentLog())
    demo.run(slots=2, threads_count=6, work_hold=0.15)
    deadline = threading.Event()
    import time
    limit = time.time() + 10
    while time.time() < limit and not deadline.is_set():
        status = demo.status()
        if status["inside"] > 2:
            check("7. semaphore NEVER exceeded its limit", False,
                  f"inside={status['inside']}")
            break
        if status["completed"] == 6 and not status["running"]:
            deadline.set()
        time.sleep(0.05)
    status = demo.status()
    check("7. semaphore capped concurrency at N slots",
          status["inside"] <= 2 and status["completed"] == 6,
          f"max observed inside<=2, completed={status['completed']}")

    # 8: monitor --------------------------------------------------------------
    section("Monitor synchronization")
    import monitor as monitor_module
    mlog = SilentLog()
    mon = monitor_module.run_monitor_demo(mlog, capacity=2,
                                          students=("T-1", "T-2", "T-3", "T-4"),
                                          wake_after=0.8)
    time.sleep(2.5)
    snap = mon.snapshot()
    waiting_seen = any(e.get("event") in ("waiting",) for e in mlog.events)
    check("8a. threads blocked on the monitor condition", waiting_seen,
          f"{sum(1 for e in mlog.events if e.get('event') == 'waiting')} wait events")
    check("8b. notify_all let a waiter register", snap["registered"] == 2,
          f"registered={snap['registered']}")
    check("8c. no overbooking through the monitor", snap["available"] >= 0,
          f"available={snap['available']}")

    # 9–11: CPU scheduling ----------------------------------------------------
    section("CPU scheduling algorithms")
    procs = [{"pid": "P1", "arrival": 0, "burst": 5},
             {"pid": "P2", "arrival": 1, "burst": 3},
             {"pid": "P3", "arrival": 2, "burst": 8},
             {"pid": "P4", "arrival": 3, "burst": 6}]
    fcfs = cpu_scheduling.fcfs(procs)
    check("9. FCFS metrics",
          [r["completion"] for r in fcfs["rows"]] == [5, 8, 16, 22] and
          fcfs["avg_waiting"] == (0 + 4 + 6 + 13) / 4,
          f"avg WT={fcfs['avg_waiting']:.2f}, avg TAT={fcfs['avg_turnaround']:.2f}")
    sjf = cpu_scheduling.sjf(procs)
    check("10. SJF metrics",
          [r["waiting"] for r in sorted(sjf["rows"], key=lambda r: r["pid"])] ==
          [0, 4, 12, 5],
          f"avg WT={sjf['avg_waiting']:.2f}")
    rr = cpu_scheduling.round_robin(procs, quantum=2)
    total_burst = sum(p["burst"] for p in procs)
    gantt_total = sum(seg[2] - seg[1] for seg in rr["gantt"])
    check("11. Round Robin conservation", gantt_total == total_burst,
          f"executed {gantt_total} == total burst {total_burst}; "
          f"avg WT={rr['avg_waiting']:.2f}")
    check("11b. Round Robin waiting times", all(r["waiting"] >= 0 for r in rr["rows"]))

    print(f"\nRESULT: {len(PASS)} passed, {len(FAIL)} failed")
    if FAIL:
        print("Failed checks:")
        for name in FAIL:
            print("  -", name)
        raise SystemExit(1)
    print("ALL SCENARIOS VERIFIED SUCCESSFULLY")


if __name__ == "__main__":
    main()
