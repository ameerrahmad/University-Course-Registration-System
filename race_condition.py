"""
race_condition.py
=================
REPEATABLE RACE CONDITION SIMULATOR.

Setup used for every trial (so the demo always behaves the same in class):

    * a course with exactly ONE remaining seat
    * TWO student threads that fire simultaneously (threading.Barrier makes
      the "simultaneous" part real, not approximate)

WITHOUT SYNCHRONIZATION
-----------------------
Each thread executes the classic non-atomic sequence on a shared dict:

    avail = seats["available"]          # READ
    time.sleep(0.02)                    # interleaving window (scheduler may
                                        # switch threads here — this is exactly
                                        # when the OS can preempt a process)
    seats["available"] = avail - 1      # WRITE (lost update!)

Both threads read avail == 1, both conclude a seat is free, both register.
One thread's decrement is lost — the classic LOST UPDATE race condition.
We report a trial as OVERBOOKED when two registrations were granted for a
single seat, and we show the corrupted final seat counter.

WITH SYNCHRONIZATION
--------------------
The same two threads run the identical logic, but the READ-check-WRITE
sequence is wrapped in threading.Lock(), so only one thread may be inside
that critical section at a time. Exactly one student wins the seat, the
other is rejected with "course full", and the counter can never go negative.

Both simulations are pure in-memory mirrors of what registration.register_student
does to the real database, which keeps the demo fast, repeatable and safe.
"""

import threading
import time


def _run_trial(use_mutex, log, trial_number, seat_hold=0.02):
    """
    Run ONE trial (two threads fighting for one seat).

    Returns a summary dict for the trial:
        {overbooked, granted, rejected, final_counter, correct}
    """
    seats = {"available": 1}          # shared course seat counter (SHARED RESOURCE)
    lock = threading.Lock()            # the mutex used only in the synced run
    barrier = threading.Barrier(2)    # makes both threads start together
    granted = []                       # students who think they got a seat
    rejected = []
    errors = []

    def worker(student_name):
        tid = threading.get_ident()
        log.add(event="start", thread_id=tid, student=student_name,
                request="register -> RACE-101", status="RUNNING",
                trial=trial_number, mode="unsynchronized" if not use_mutex else "mutex")
        try:
            barrier.wait()             # both threads released at the same instant
            if use_mutex:
                lock.acquire()         # ---- enter critical section ----
            avail = seats["available"]                 # READ shared counter
            time.sleep(seat_hold)                      # scheduler window
            if avail <= 0:
                rejected.append(student_name)
                log.add(event="done", thread_id=tid, student=student_name,
                        status="REJECTED",
                        result="Course FULL — registration denied (correct behaviour)",
                        trial=trial_number,
                        mode="unsynchronized" if not use_mutex else "mutex")
            else:
                time.sleep(seat_hold / 2)              # more interleaving room
                seats["available"] = avail - 1          # WRITE shared counter
                granted.append(student_name)
                log.add(event="done", thread_id=tid, student=student_name,
                        status="SUCCESS",
                        result=f"Registered! Thread read seats={avail} and wrote {avail - 1}",
                        trial=trial_number,
                        mode="unsynchronized" if not use_mutex else "mutex")
            if use_mutex:
                lock.release()         # ---- leave critical section ----
        except Exception as exc:      # never let a demo thread die silently
            errors.append(str(exc))
            if lock.locked() and use_mutex:
                try:
                    lock.release()
                except RuntimeError:
                    pass

    t1 = threading.Thread(target=worker, args=("Student A (Ali)",), name="Race-A", daemon=True)
    t2 = threading.Thread(target=worker, args=("Student B (Sana)",), name="Race-B", daemon=True)
    t1.start()
    t2.start()
    t1.join()
    t2.join()

    # 1 seat, 2 grants = overbooked trial
    overbooked = len(granted) > 1
    summary = {
        "trial": trial_number,
        "granted": granted,
        "rejected": rejected,
        "final_counter": seats["available"],
        "overbooked": overbooked,
        "correct": (len(granted) == 1 and len(rejected) == 1 and seats["available"] >= 0),
        "errors": errors,
    }
    log.add(event="trial_result", trial=trial_number,
            mode="unsynchronized" if not use_mutex else "mutex",
            text=(f"Trial {trial_number} [{ 'WITHOUT' if not use_mutex else 'WITH' } sync] "
                  f"granted={len(granted)} rejected={len(rejected)} "
                  f"final_counter={seats['available']} "
                  f"overbooked={'YES — race condition!' if overbooked else 'no'}"))
    return summary


def run_race_simulation(use_mutex, trials=3, log=None):
    """
    Run several trials in the CURRENT thread (the GUI wraps this call in its
    own worker thread so the window stays responsive).

    use_mutex=False -> demonstrates the race condition / lost update.
    use_mutex=True  -> demonstrates the corrected, synchronized behaviour.
    """
    results = [_run_trial(use_mutex, log, trial) for trial in range(1, trials + 1)]
    overbooked_trials = sum(1 for r in results if r["overbooked"])
    correct_trials = sum(1 for r in results if r["correct"])
    return {
        "mode": "synchronized (mutex)" if use_mutex else "unsynchronized (race condition)",
        "trials": trials,
        "overbooked_trials": overbooked_trials,
        "correct_trials": correct_trials,
        "results": results,
        "conclusion": (
            "Every trial granted exactly one seat and rejected the second student. "
            "The seat counter never went negative. The mutex made the check-and-update "
            "sequence atomic, which is precisely how registration.register_student "
            "protects the real database."
            if use_mutex else
            "Both threads read seats=1 before either wrote back, so BOTH students were "
            "granted the single seat and one decrement was lost (lost update). "
            "Race condition reproduced: shared counter + non-atomic read-modify-write."
        ),
    }
