"""
monitor.py
==========
MONITOR SIMULATOR — synchronization built on threading.Condition.

WHAT IS A MONITOR?
------------------
A monitor is a programming-language construct: ONE lock plus the shared
variables it protects plus the condition variables used to sleep/wake
inside that lock. Java's `synchronized` blocks and Python's
`threading.Condition` give exactly this model.

    with self._condition:      # acquire the monitor's lock
        while seats == 0:     # condition not met
            self._condition.wait()   # release the lock and SLEEP
        ... critical work ...
        self._condition.notify_all()  # wake up waiters so they recheck

Unlike a raw semaphore, the waiting thread is not spinning and burning CPU:
wait() parks the thread in the OS wait queue; notify_all() moves eligible
waiters back to the ready queue (exactly what an Operating Systems course
means by blocking a process and later making it READY again).

WHY IT MATTERS IN THIS SYSTEM
-----------------------------
A monitor called CourseMonitor guards course seat availability:

    * register(student) blocks while the course is FULL instead of failing.
      The student thread waits patiently until a seat opens up.
    * cancel(student) returns a seat and calls notify_all(), so ONE waiting
      student thread wakes, rechecks the condition inside the lock, and
      takes the freed seat — with no lost updates and no overbooking,
      because the recheck happens while holding the monitor's lock.

run_monitor_demo() shows this live: capacity 2 seats, 4 student threads.
Two register immediately; the other two WAIT inside the monitor. After a
short pause the demo cancels one registration, the seat returns, and a
waiting thread completes its registration automatically.
"""

import threading
import time


class CourseMonitor:
    """A monitor protecting one course's seat availability."""

    def __init__(self, course_name, total_seats, log):
        self.course_name = course_name
        self.total_seats = total_seats
        self.log = log
        self._available = total_seats          # shared variable guarded by the monitor
        self._registered = {}                   # student_id -> True
        self._waiters = 0                       # threads blocked in wait()
        self._condition = threading.Condition()  # the monitor's lock + wait/notify

    # ------------------------------------------------------------------ API
    def register(self, student_id):
        """
        Register a student. If the course is full the calling THREAD WAITS
        inside the monitor until cancel() frees a seat.
        """
        tid = threading.get_ident()
        with self._condition:                     # enter the monitor
            self.log.add(event="enter_monitor", thread_id=tid, student=student_id,
                         status="ENTERED MONITOR",
                         result=f"acquired the monitor lock for '{self.course_name}'")
            while self._available <= 0:            # condition check INSIDE the lock
                self._waiters += 1
                self.log.add(event="waiting", thread_id=tid, student=student_id,
                             status="WAITING",
                             result="course full — thread parked on condition.wait()")
                self._condition.wait()             # blocking wait (OS wait queue)
                self._waiters -= 1
                self.log.add(event="woken", thread_id=tid, student=student_id,
                             status="WOKE UP",
                             result="notified of a freed seat — rechecking condition")
            if student_id in self._registered:
                self.log.add(event="done", thread_id=tid, student=student_id,
                             status="REJECTED", result="duplicate registration blocked")
                return False, "already registered"
            self._available -= 1
            self._registered[student_id] = True
            self.log.add(event="done", thread_id=tid, student=student_id,
                         status="SUCCESS",
                         result=f"registered in {self.course_name}; seats left "
                                f"in monitor: {self._available}")
            return True, "registered"

    def cancel(self, student_id):
        """Cancel a registration and wake waiting threads."""
        tid = threading.get_ident()
        with self._condition:                     # enter the monitor
            if student_id not in self._registered:
                return False, "not registered"
            del self._registered[student_id]
            self._available += 1
            self.log.add(event="cancel", thread_id=tid, student=student_id,
                         status="CANCELLED",
                         result=f"seat returned; seats available: {self._available}; "
                                f"waiters to notify: {self._waiters}")
            self._condition.notify_all()           # wake ALL waiting threads
            return True, "cancelled"

    def snapshot(self):
        """Read-only state for the GUI (taken under the monitor's lock)."""
        with self._condition:
            return {
                "available": self._available,
                "registered": len(self._registered),
                "waiting": self._waiters,
                "total": self.total_seats,
            }


def run_monitor_demo(log, capacity=2, students=("W-1", "W-2", "W-3", "W-4"),
                     wake_after=1.5):
    """
    Live demonstration of monitor behaviour (used by the Synchronization page).

    capacity seats exist, len(students) threads compete for them. Threads
    beyond capacity block inside the monitor. After `wake_after` seconds the
    demo thread cancels one registration; notify_all() then lets a waiter
    complete its registration. A summary event is written at the end.
    """
    monitor = CourseMonitor("CS-500 Monitor Demonstration", capacity, log)
    log.add(event="info",
            text=f"Monitor created: '{monitor.course_name}' with {capacity} seat(s); "
                 f"{len(students)} student threads will compete.")

    threads = []

    def worker(sid):
        monitor.register(sid)

    for sid in students:
        t = threading.Thread(target=worker, args=(sid,), name=f"MonThread-{sid}", daemon=True)
        threads.append(t)
        t.start()
        time.sleep(0.15)          # start order visible in the log

    def scenario():
        time.sleep(wake_after)
        log.add(event="info", text=f"Sending a cancellation for {students[0]} after "
                                   f"{wake_after}s to free a seat...")
        monitor.cancel(students[0])
        for t in threads:
            t.join()
        snap = monitor.snapshot()
        log.add(event="summary",
                text=(f"Monitor demo finished. Registered: {snap['registered']}, "
                      f"waiting at the end: {snap['waiting']}, "
                      f"seats free: {snap['available']}. "
                      f"The Condition variable slept blocked threads instead of busy "
                      f"waiting, and notify_all() woke them safely inside the lock."))

    threading.Thread(target=scenario, name="MonitorScenario", daemon=True).start()
    return monitor
