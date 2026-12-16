"""
student.py
==========
Student model and CRUD (Create / Read / Update / Delete) operations.

All persistent state lives in SQLite through database.py, so records survive
application restarts. Every write runs inside database.transaction() so a
student delete also removes that student's registrations atomically.
"""

import database


class Student:
    """Simple value object for one student record."""

    def __init__(self, student_id, name, email, department, semester):
        self.student_id = student_id.strip()
        self.name = name.strip()
        self.email = email.strip()
        self.department = department.strip()
        self.semester = semester

    def validate(self):
        """Return (ok, message). Input validation at the trust boundary."""
        if not self.student_id or not self.name:
            return False, "Student ID and Name are required."
        if self.email and "@" not in self.email:
            return False, "Email must contain '@'."
        try:
            self.semester = int(self.semester)
            if self.semester < 1 or self.semester > 8:
                return False, "Semester must be between 1 and 8."
        except (TypeError, ValueError):
            return False, "Semester must be a whole number."
        return True, "ok"


def add_student(student):
    """Insert a new student. Fails on duplicate Student ID."""
    ok, msg = student.validate()
    if not ok:
        return False, msg
    if database.get_student(student.student_id):
        return False, f"Student ID {student.student_id} already exists."
    database.execute(
        "INSERT INTO students (student_id, name, email, department, semester) VALUES (?,?,?,?,?)",
        (student.student_id, student.name, student.email, student.department, student.semester),
    )
    return True, f"Student {student.name} added successfully."


def get_students(search=""):
    """Return students, optionally filtered by ID / name / department."""
    if not search:
        return database.query("SELECT * FROM students ORDER BY student_id")
    like = f"%{search.strip()}%"
    return database.query(
        "SELECT * FROM students WHERE student_id LIKE ? OR name LIKE ? OR department LIKE ? ORDER BY student_id",
        (like, like, like),
    )


def update_student(student):
    """Update an existing student's details."""
    ok, msg = student.validate()
    if not ok:
        return False, msg
    if not database.get_student(student.student_id):
        return False, "Student not found."
    rows = database.execute(
        "UPDATE students SET name=?, email=?, department=?, semester=? WHERE student_id=?",
        (student.name, student.email, student.department, student.semester, student.student_id),
    )
    return rows > 0, f"Student {student.student_id} updated." if rows else "Nothing changed."


def delete_student(student_id):
    """
    Delete a student AND all of that student's registrations.

    Done inside one transaction: either both deletes happen or neither does,
    so the database never keeps orphan registration rows.
    """
    if not database.get_student(student_id):
        return False, "Student not found."
    with database.transaction() as conn:
        conn.execute("DELETE FROM registrations WHERE student_id = ?", (student_id,))
        conn.execute("DELETE FROM students WHERE student_id = ?", (student_id,))
    return True, f"Student {student_id} and their registrations were deleted."
