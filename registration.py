"""
registration.py
===============
Course registration logic — THE MUTEX / CRITICAL SECTION MODULE.

OS CONCEPTS SHOWN HERE
----------------------
* MUTEX (threading.Lock): _reg_lock guarantees that only ONE registration
  thread is inside the critical section at any moment. Without it, two
  threads could both read "1 seat left", both pass the check, and both
  write a registration row — an overbooked course.
* CRITICAL SECTION: the four steps below touch shared data (course seats
  + registration rows), so they must be executed atomically:
      1. check available seats
      2. check duplicate registration
      3. insert the registration record
      4. decrement available seats
* TRANSACTION: even if the process crashed between steps, SQLite's
  BEGIN IMMEDIATE ... COMMIT wraps the writes so no half-registration
  is ever stored.
* THREADS: register_many_concurrent() spawns real threads, each calling
  the protected register_student(), which the Registration page uses for
  the live "many students register at once" demonstration.
"""

import threading
import time

import database

# MUTEX protecting the registration critical section (shared by all threads).
registration_lock = threading.Lock()


def register_student(student_id, course_id, source="UI"):
    """
    Register one student for one course. Thread safe.

    Returns (success: bool, message: str).
    """
    log = []

    def note(text):
        # small per-call trace, useful for the concurrency demo log
        log.append(text)

    # ---- MUTEX: only one thread may enter this critical section ----------
    with registration_lock:
        note(f"[{database.timestamp()}] Mutex acquired by thread "
             f"{threading.current_thread().name}")
        with database.transaction() as conn:
            student = conn.execute(
                "SELECT name FROM students WHERE student_id = ?", (student_id,)
            ).fetchone()
            if student is None:
                return False, f"Student {student_id} does not exist."
            course = conn.execute(
                "SELECT name, available_seats FROM courses WHERE course_id = ?", (course_id,)
            ).fetchone()
            if course is None:
                return False, f"Course {course_id} does not exist."

            # (2) duplicate check inside the critical section
            duplicate = conn.execute(
                "SELECT 1 FROM registrations WHERE student_id = ? AND course_id = ?",
                (student_id, course_id),
            ).fetchone()
            if duplicate:
                return False, (f"{student['name']} is ALREADY registered in "
                               f"{course['name']} — duplicate blocked.")

            # (1) seat check inside the critical section
            if course["available_seats"] <= 0:
                return False, (f"{course['name']} is FULL — registration for "
                               f"{student['name']} denied.")

            # (3) + (4) insert registration and decrement seats atomically
            conn.execute(
                "INSERT INTO registrations (student_id, course_id, registered_at) VALUES (?,?,?)",
                (student_id, course_id, database.timestamp()),
            )
            conn.execute(
                "UPDATE courses SET available_seats = available_seats - 1 WHERE course_id = ?",
                (course_id,),
            )
        note(f"[{database.timestamp()}] Mutex released — DB consistent")
    # ---- end of critical section ------------------------------------------

    return True, (f"{student['name']} successfully registered in "
                  f"{course['name']} via {source}. Seats left: "
                  f"{course['available_seats'] - 1}")


def cancel_registration(student_id, course_id):
    """
    Cancel one registration. Also mutex protected and transactional:
    the row delete and the seat increment commit together.
    """
    with registration_lock:  # same mutex as register -> no interference
        with database.transaction() as conn:
            row = conn.execute(
                "SELECT 1 FROM registrations WHERE student_id = ? AND course_id = ?",
                (student_id, course_id),
            ).fetchone()
            if row is None:
                return False, "That student is not registered in that course."
            course = conn.execute(
                "SELECT name, available_seats, total_seats FROM courses WHERE course_id = ?",
                (course_id,),
            ).fetchone()
            conn.execute(
                "DELETE FROM registrations WHERE student_id = ? AND course_id = ?",
                (student_id, course_id),
            )
            # never allow available seats to exceed total seats
            if course and course["available_seats"] < course["total_seats"]:
                conn.execute(
                    "UPDATE courses SET available_seats = available_seats + 1 WHERE course_id = ?",
                    (course_id,),
                )
    return True, "Registration cancelled; one seat returned to the course."


def get_registrations_for_student(student_id):
    """All courses a given student is registered in (for the Registration page)."""
    return database.query(
        """
        SELECT r.course_id, c.name AS course_name, c.instructor, c.credit_hours,
               r.registered_at
        FROM registrations r
        JOIN courses c ON c.course_id = r.course_id
        WHERE r.student_id = ?
        ORDER BY c.course_id
        """,
        (student_id,),
    )


def get_students_in_course(course_id):
    """All students registered in a given course."""
    return database.query(
        """
        SELECT r.student_id, s.name, s.department, s.semester, r.registered_at
        FROM registrations r
        JOIN students s ON s.student_id = r.student_id
        WHERE r.course_id = ?
        ORDER BY s.name
        """,
        (course_id,),
    )


def ensure_demo_students(count, log=None):
    """
    Create DM-#### demo students on demand so the concurrency demonstration
    always has enough distinct students, even after deletions.
    """
    existing = database.query("SELECT student_id FROM students WHERE student_id LIKE 'DM-%' ORDER BY student_id")
    have = len(existing)
    for i in range(have, count):
        sid = f"DM-{i + 1:03d}"
        database.execute(
            "INSERT INTO students (student_id, name, email, department, semester) VALUES (?,?,?,?,?)",
            (sid, f"Demo Student {i + 1}", f"demo{i + 1}@uni.edu", "Computer Science", 4),
        )
        if log is not None:
            log.add(event="info", text=f"Created demo student {sid}")
    return database.query(
        "SELECT student_id, name FROM students WHERE student_id LIKE 'DM-%' ORDER BY student_id LIMIT ?",
        (count,),
    )


def register_many_concurrent(course_id, num_threads, log, source="THREAD DEMO"):
    """
    THREAD DEMO: spawn num_threads real threads that all try to register
    for the SAME course at the same time.

    Each event recorded in `log` carries:
        thread id, student name, request, status and result — which the GUI
    shows live while the threads run. The mutex guarantees the seat count
    never goes negative and duplicates never slip through.
    """
    students = ensure_demo_students(num_threads, log)
    course = database.get_course(course_id)
    if course is None:
        log.add(event="error", text=f"Course {course_id} not found.")
        return

    # repeatable demos: drop leftover DM registrations for THIS course so the
    # same demo can be re-run live in front of the instructor any number of times
    with database.transaction() as conn:
        stale = conn.execute(
            "SELECT COUNT(*) AS c FROM registrations WHERE course_id = ? AND student_id LIKE 'DM-%'",
            (course_id,)).fetchone()["c"]
        if stale:
            conn.execute(
                "DELETE FROM registrations WHERE course_id = ? AND student_id LIKE 'DM-%'",
                (course_id,))
            conn.execute(
                "UPDATE courses SET available_seats = MIN(total_seats, available_seats + ?) "
                "WHERE course_id = ?", (stale, course_id))
            course = database.get_course(course_id)
            log.add(event="info",
                    text=f"Cleared {stale} leftover demo registration(s) for {course_id}; "
                         f"seats restored to {course['available_seats']}")


    log.add(event="info",
            text=f"Launching {num_threads} threads for '{course['name']}' "
                 f"({course['available_seats']} of {course['total_seats']} seats available)")

    threads = []

    def worker(index, student):
        tid = threading.get_ident()
        log.add(event="start", thread_id=tid, student=student["name"],
                request=f"register -> {course_id}",
                status="RUNNING", result="processing...")
        # tiny stagger so the log reads naturally; correctness never relies on it
        time.sleep(0.02 * index)
        ok, msg = register_student(student["student_id"], course_id, source=source)
        log.add(event="done", thread_id=tid, student=student["name"],
                request=f"register -> {course_id}",
                status="SUCCESS" if ok else "REJECTED",
                result=msg)

    for index, student in enumerate(students):
        t = threading.Thread(target=worker, args=(index, student),
                             name=f"RegThread-{index + 1}", daemon=True)
        threads.append(t)

    for t in threads:
        t.start()

    # background watcher marks the demo finished when every thread has ended
    def watcher():
        for t in threads:
            t.join()
        final = database.get_course(course_id)
        log.add(event="summary",
                text=f"All {num_threads} threads finished. Final seats for {course_id}: "
                     f"{final['available_seats']} of {final['total_seats']}")

    threading.Thread(target=watcher, name="DemoWatcher", daemon=True).start()
