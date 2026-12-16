"""
course.py
=========
Course model and CRUD operations.

The available_seats column is a denormalised copy of
(total_seats - number of registrations). registration.py keeps it in sync
inside the mutex-protected critical section, and course updates recompute
it here so the column can never drift away from reality.
"""

import database


class Course:
    def __init__(self, course_id, name, instructor, credit_hours, total_seats):
        self.course_id = course_id.strip()
        self.name = name.strip()
        self.instructor = instructor.strip()
        self.credit_hours = credit_hours
        self.total_seats = total_seats

    def validate(self):
        if not self.course_id or not self.name or not self.instructor:
            return False, "Course ID, Name and Instructor are required."
        try:
            self.credit_hours = int(self.credit_hours)
            self.total_seats = int(self.total_seats)
        except (TypeError, ValueError):
            return False, "Credit hours and total seats must be whole numbers."
        if self.credit_hours < 1 or self.credit_hours > 6:
            return False, "Credit hours must be between 1 and 6."
        if self.total_seats < 1:
            return False, "Total seats must be at least 1."
        return True, "ok"


def _registered_count(conn, course_id):
    row = conn.execute(
        "SELECT COUNT(*) AS c FROM registrations WHERE course_id = ?", (course_id,)
    ).fetchone()
    return row["c"]


def add_course(course):
    """Insert a new course; available seats start equal to total seats."""
    ok, msg = course.validate()
    if not ok:
        return False, msg
    if database.get_course(course.course_id):
        return False, f"Course ID {course.course_id} already exists."
    database.execute(
        "INSERT INTO courses (course_id, name, instructor, credit_hours, total_seats, available_seats) "
        "VALUES (?,?,?,?,?,?)",
        (course.course_id, course.name, course.instructor, course.credit_hours,
         course.total_seats, course.total_seats),
    )
    return True, f"Course {course.name} added with {course.total_seats} seats."


def get_courses(search=""):
    if not search:
        return database.query("SELECT * FROM courses ORDER BY course_id")
    like = f"%{search.strip()}%"
    return database.query(
        "SELECT * FROM courses WHERE course_id LIKE ? OR name LIKE ? OR instructor LIKE ? ORDER BY course_id",
        (like, like, like),
    )


def update_course(course):
    """
    Update course details and recompute available seats from the real
    registration count, so shrinking seats never overbooks a course.
    """
    ok, msg = course.validate()
    if not ok:
        return False, msg
    if not database.get_course(course.course_id):
        return False, "Course not found."
    with database.transaction() as conn:
        registered = _registered_count(conn, course.course_id)
        if course.total_seats < registered:
            return False, (
                f"Cannot set seats below {registered}: {registered} students are already registered."
            )
        conn.execute(
            "UPDATE courses SET name=?, instructor=?, credit_hours=?, total_seats=?, available_seats=? "
            "WHERE course_id=?",
            (course.name, course.instructor, course.credit_hours, course.total_seats,
             course.total_seats - registered, course.course_id),
        )
    return True, f"Course {course.course_id} updated."


def delete_course(course_id):
    """Delete a course and its registrations in one transaction."""
    if not database.get_course(course_id):
        return False, "Course not found."
    with database.transaction() as conn:
        conn.execute("DELETE FROM registrations WHERE course_id = ?", (course_id,))
        conn.execute("DELETE FROM courses WHERE course_id = ?", (course_id,))
    return True, f"Course {course_id} and its registrations were deleted."
