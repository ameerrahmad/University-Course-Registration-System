"""
database.py
===========
SQLite data layer for the University Course Registration System.

OS CONCEPT SHOWN HERE
---------------------
* A single shared SQLite connection is a SHARED RESOURCE used by many
  threads (the concurrent registration demo spawns several threads).
* We protect that shared resource with a LOCK (_conn_lock), the same way
  an Operating System protects a shared file or table with a mutex.
* database.transaction() is a TRANSACTIONS demo: either every statement
  inside the critical section commits (seat check + insert registration
  + decrement seats) or nothing commits. This prevents inconsistent
  registration records if an error happens halfway through.
"""

import os
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime

# ---------------------------------------------------------------------------
# Database location: <project>/database/registration.db
# The folder is created automatically, so data survives app restarts.
# ---------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_DIR = os.path.join(BASE_DIR, "database")
DB_PATH = os.path.join(DB_DIR, "registration.db")

# One shared connection used by all threads.
# check_same_thread=False is required because worker threads also touch it.
_conn = None
# RLock guarding every use of the shared connection (mutex for the DB).
_conn_lock = threading.RLock()

SCHEMA_STATEMENTS = [
    """
    CREATE TABLE IF NOT EXISTS students (
        student_id  TEXT PRIMARY KEY,
        name        TEXT NOT NULL,
        email       TEXT NOT NULL,
        department  TEXT NOT NULL,
        semester    INTEGER NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS courses (
        course_id       TEXT PRIMARY KEY,
        name            TEXT NOT NULL,
        instructor      TEXT NOT NULL,
        credit_hours    INTEGER NOT NULL,
        total_seats     INTEGER NOT NULL,
        available_seats INTEGER NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS registrations (
        id           INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id   TEXT NOT NULL REFERENCES students(student_id) ON DELETE CASCADE,
        course_id    TEXT NOT NULL REFERENCES courses(course_id) ON DELETE CASCADE,
        registered_at TEXT NOT NULL
    )
    """,
    "CREATE UNIQUE INDEX IF NOT EXISTS uniq_registration ON registrations(student_id, course_id)",
]

SEED_STUDENTS = [
    ("STU-1001", "Ayesha Khan", "ayesha.khan@uni.edu", "Computer Science", 3),
    ("STU-1002", "Bilal Ahmed", "bilal.ahmed@uni.edu", "Computer Science", 3),
    ("STU-1003", "Sara Malik", "sara.malik@uni.edu", "Software Engineering", 4),
    ("STU-1004", "Usman Tariq", "usman.tariq@uni.edu", "Electrical Engineering", 2),
    ("STU-1005", "Hina Raza", "hina.raza@uni.edu", "Computer Science", 1),
    ("STU-1006", "Danish Iqbal", "danish.iqbal@uni.edu", "Software Engineering", 5),
]

SEED_COURSES = [
    # (course_id, name, instructor, credit_hours, total_seats, available_seats)
    ("CS-301", "Operating Systems", "Dr. Farhan Ali", 4, 30, 30),
    ("CS-302", "Data Structures", "Dr. Nadia Aslam", 3, 25, 25),
    ("CS-303", "Database Systems", "Mr. Kamran Shah", 3, 20, 20),
    ("CS-304", "Computer Networks", "Dr. Saima Yusuf", 3, 5, 5),
    ("EE-201", "Digital Logic Design", "Mr. Adeel Noor", 3, 15, 15),
    ("MG-101", "Technical Writing", "Ms. Rabia Anwar", 2, 10, 10),
]


# ---------------------------------------------------------------------------
# Connection handling
# ---------------------------------------------------------------------------
def get_connection():
    """Return the process-wide SQLite connection, creating it on first use."""
    global _conn
    with _conn_lock:  # critical section: lazy connection creation
        if _conn is None:
            os.makedirs(DB_DIR, exist_ok=True)
            _conn = sqlite3.connect(DB_PATH, check_same_thread=False)
            _conn.row_factory = sqlite3.Row
            _conn.execute("PRAGMA foreign_keys = ON")
        return _conn


def execute(query, params=(), fetch=False):
    """Run a single auto-committed statement (thread safe)."""
    with _conn_lock:
        conn = get_connection()
        cur = conn.execute(query, params)
        conn.commit()
        if fetch:
            return [dict(row) for row in cur.fetchall()]
        return cur.rowcount


def query(query_str, params=()):
    """Run a SELECT and return a list of plain dictionaries (thread safe)."""
    with _conn_lock:
        conn = get_connection()
        cur = conn.execute(query_str, params)
        return [dict(row) for row in cur.fetchall()]


@contextmanager
def transaction():
    """
    DATABASE TRANSACTION used as the correctness half of the critical section.

    BEGIN IMMEDIATE takes the database WRITE lock up front, so even if some
    other code forgot the mutex, SQLite itself serialises writers and the
    registration record can never end up half written.

    Usage:
        with database.transaction() as conn:
            conn.execute(...)
            conn.execute(...)
        # everything commits together, or rolls back together on error
    """
    with _conn_lock:
        conn = get_connection()
        conn.execute("BEGIN IMMEDIATE")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise


# ---------------------------------------------------------------------------
# Initialisation + seed data
# ---------------------------------------------------------------------------
def init_db(seed=True):
    """Create tables (and seed sample data the first time)."""
    conn = get_connection()
    for statement in SCHEMA_STATEMENTS:
        conn.execute(statement)
    conn.commit()
    if not seed:
        return
    if query("SELECT COUNT(*) AS c FROM students")[0]["c"] == 0:
        conn.executemany(
            "INSERT INTO students (student_id, name, email, department, semester) VALUES (?,?,?,?,?)",
            SEED_STUDENTS,
        )
    if query("SELECT COUNT(*) AS c FROM courses")[0]["c"] == 0:
        conn.executemany(
            "INSERT INTO courses (course_id, name, instructor, credit_hours, total_seats, available_seats) "
            "VALUES (?,?,?,?,?,?)",
            SEED_COURSES,
        )
    conn.commit()


def reset_db():
    """Drop everything and rebuild (used by tests and the About page)."""
    conn = get_connection()
    conn.execute("DROP TABLE IF EXISTS registrations")
    conn.execute("DROP TABLE IF EXISTS courses")
    conn.execute("DROP TABLE IF EXISTS students")
    conn.commit()
    init_db(seed=True)


# ---------------------------------------------------------------------------
# Read models
# ---------------------------------------------------------------------------
def get_student(student_id):
    rows = query("SELECT * FROM students WHERE student_id = ?", (student_id,))
    return rows[0] if rows else None


def get_course(course_id):
    rows = query("SELECT * FROM courses WHERE course_id = ?", (course_id,))
    return rows[0] if rows else None


# ---------------------------------------------------------------------------
# Dashboard statistics + recent activity
# ---------------------------------------------------------------------------
def get_dashboard_stats():
    def scalar(sql, params=()):
        rows = query(sql, params)
        return rows[0]["value"] if rows and rows[0]["value"] is not None else 0

    return {
        "students": scalar("SELECT COUNT(*) AS value FROM students"),
        "courses": scalar("SELECT COUNT(*) AS value FROM courses"),
        "registrations": scalar("SELECT COUNT(*) AS value FROM registrations"),
        "seats_total": scalar("SELECT SUM(total_seats) AS value FROM courses"),
        "seats_available": scalar("SELECT SUM(available_seats) AS value FROM courses"),
    }


def get_recent_registrations(limit=8):
    """Latest registration activity for the dashboard feed."""
    return query(
        """
        SELECT r.registered_at, s.name AS student_name, s.student_id,
               c.name AS course_name, c.course_id
        FROM registrations r
        JOIN students s ON s.student_id = r.student_id
        JOIN courses  c ON c.course_id  = r.course_id
        ORDER BY r.id DESC
        LIMIT ?
        """,
        (limit,),
    )


def timestamp():
    """Shared timestamp helper (also used in demo logs)."""
    return datetime.now().strftime("%H:%M:%S.%f")[:-3]
