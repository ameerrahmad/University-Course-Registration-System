"""
synchronization.py
==================
SEMAPHORE SIMULATOR + shared thread-safe event log.

OS CONCEPTS SHOWN HERE
----------------------
* SEMAPHORE (threading.Semaphore): think of the registration desk as a room
  with N chairs. Any number of students may queue outside, but at most N may
  sit and use the desk at the same time. A counting semaphore enforces exactly
  that limit: acquire() consumes a slot, release() returns one.

  In the real system, the semaphore models limiting concurrent accesses to a
  shared registration resource (e.g. the database writer / the seat table).
  Threads that call acquire() when all slots are taken simply WAIT until some
  other thread calls release().

* The EventLog class is itself a small synchronization example: many threads
  append events while the Tkinter main thread polls and drains them. A lock
  keeps the list consistent even though producer threads and the consumer
  (the GUI) touch it at the same time.
"""

import threading
import time

import database


class EventLog:
    """Thread-safe log shared between worker threads and the Tkinter UI."""

    def __init__(self):
        self._items = []
        self._lock = threading.Lock()

    def add(self, **event):
        event.setdefault("time", database.timestamp())
        event.setdefault("thread_name", threading.current_thread().name)
        event.setdefault("thread_id", threading.get_ident())
        with self._lock:
            self._items.append(event)

    def drain(self):
        """Return and clear all pending events (called only by the UI thread)."""
        with self._lock:
            items, self._items = self._items, []
        return items


class SemaphoreDemo:
    """
    Counting semaphore demonstration.

    run() launches `threads_count` student threads that all want to access
    the shared registration resource, while the semaphore permits only
    `slots` of them inside at once. Every state transition is written to the
    shared EventLog so the GUI can display:

        * semaphore status (slots free / used)
        * threads waiting
        * threads inside the resource
        * registration completion
    """

    def __init__(self, log):
        self.log = log
        self.semaphore = None
        self._state_lock = threading.Lock()
        self.waiting = 0
        self.inside = 0
        self.completed = 0
        self.running = False

    # -- live status snapshot for the GUI -----------------------------------
    def status(self):
        with self._state_lock:
            return {
                "waiting": self.waiting,
                "inside": self.inside,
                "completed": self.completed,
                "slots": self._slots,
                "free": self._slots_free(),
                "running": self.running,
            }

    def _slots_free(self):
        try:
            return self.semaphore._value  # CPython exposes the internal counter
        except Exception:
            return None

    # -- the demonstration ---------------------------------------------------
    def run(self, slots, threads_count, work_hold=0.6):
        self._slots = slots
        self.semaphore = threading.Semaphore(slots)
        with self._state_lock:
            self.waiting = 0
            self.inside = 0
            self.completed = 0
            self.running = True

        self.log.add(event="info",
                     text=f"Semaphore initialised with {slots} slot(s). "
                          f"{threads_count} student threads will compete for access.")

        def worker(index):
            name = f"Student-{index + 1}"
            tid = threading.get_ident()
            with self._state_lock:
                self.waiting += 1
            self.log.add(event="waiting", thread_id=tid, student=name,
                          status="WAITING",
                          result="waiting on semaphore.acquire() — no free slot yet")
            acquired = self.semaphore.acquire(timeout=10)
            if not acquired:
                with self._state_lock:
                    self.waiting -= 1
                self.log.add(event="done", thread_id=tid, student=name,
                              status="TIMEOUT", result="gave up waiting after 10s")
                return
            with self._state_lock:
                self.waiting -= 1
                self.inside += 1
            self.log.add(event="enter", thread_id=tid, student=name,
                         status="INSIDE RESOURCE",
                         result="acquired the semaphore — accessing the shared "
                                "registration resource")
            time.sleep(work_hold)          # simulate doing the seat update work
            self.semaphore.release()       # free the slot for a waiting thread
            with self._state_lock:
                self.inside -= 1
                self.completed += 1
            self.log.add(event="done", thread_id=tid, student=name,
                         status="COMPLETED",
                         result="released the semaphore — registration work finished")

        threads = [threading.Thread(target=worker, args=(i,), name=f"SemThread-{i + 1}",
                                    daemon=True)
                   for i in range(threads_count)]
        for t in threads:
            t.start()

        def watcher():
            for t in threads:
                t.join()
            with self._state_lock:
                self.running = False
            self.log.add(event="summary",
                         text=f"All {threads_count} threads completed. "
                              f"Max simultaneous access was capped at {slots} by the semaphore.")

        threading.Thread(target=watcher, name="SemWatcher", daemon=True).start()
