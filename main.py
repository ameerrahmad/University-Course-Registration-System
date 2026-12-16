"""
main.py
=======
University Course Registration System — Tkinter front end.

Navigation (sidebar):
    1 Dashboard
    2 Students
    3 Courses
    4 Course Registration (+ live THREADS demo)
    5 Race Condition Simulator
    6 Synchronization Simulator (SEMAPHORE + MONITOR)
    7 CPU Scheduling Simulator (FCFS / SJF / Round Robin)
    8 OS Concepts
    9 About Project

Every button performs a real database operation or spawns real threads; there
are no mock screens. Worker threads never touch Tkinter widgets directly —
they write to a thread-safe EventLog and the GUI polls it every 150 ms
(producer/consumer pattern with a lock).
"""

import os
import sys
import threading
import tkinter as tk
from tkinter import ttk, messagebox

# make sibling modules importable no matter where the app is launched from
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import cpu_scheduling
import course
import database
import monitor as monitor_module
import race_condition
import registration
import student
import synchronization

APP_TITLE = "University Course Registration System — Operating Systems Project"
FONT = "Segoe UI"
COLORS = {
    "bg": "#f1f5f9",
    "card": "#ffffff",
    "sidebar": "#0f172a",
    "sidebar_active": "#1d4ed8",
    "sidebar_hover": "#1e293b",
    "accent": "#2563eb",
    "accent2": "#7c3aed",
    "success": "#16a34a",
    "warning": "#d97706",
    "danger": "#dc2626",
    "text": "#0f172a",
    "muted": "#64748b",
    "border": "#e2e8f0",
}
PALETTE = ["#2563eb", "#7c3aed", "#0ea5e9", "#16a34a", "#d97706",
           "#dc2626", "#db2777", "#0d9488", "#9333ea", "#65a30d"]


# ---------------------------------------------------------------------------
# shared UI helpers
# ---------------------------------------------------------------------------
def apply_style(root):
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", font=(FONT, 10), background=COLORS["bg"], foreground=COLORS["text"])
    style.configure("TFrame", background=COLORS["bg"])
    style.configure("Card.TFrame", background=COLORS["card"], relief="flat")
    style.configure("TLabel", background=COLORS["bg"], foreground=COLORS["text"])
    style.configure("Card.TLabel", background=COLORS["card"], foreground=COLORS["text"])
    style.configure("Muted.TLabel", background=COLORS["bg"], foreground=COLORS["muted"])
    style.configure("Title.TLabel", font=(FONT, 18, "bold"))
    style.configure("Subtitle.TLabel", font=(FONT, 11, "bold"))
    style.configure("CardTitle.TLabel", background=COLORS["card"], font=(FONT, 12, "bold"))
    style.configure("Big.TLabel", font=(FONT, 24, "bold"))
    style.configure("Treeview", rowheight=28, font=(FONT, 10))
    style.configure("Treeview.Heading", font=(FONT, 10, "bold"))
    style.configure("TButton", font=(FONT, 10, "bold"), padding=8)
    style.configure("Accent.TButton", foreground="#ffffff", background=COLORS["accent"])
    style.map("Accent.TButton", background=[("active", "#1d4ed8")])
    style.configure("Success.TButton", foreground="#ffffff", background=COLORS["success"])
    style.map("Success.TButton", background=[("active", "#15803d")])
    style.configure("Danger.TButton", foreground="#ffffff", background=COLORS["danger"])
    style.map("Danger.TButton", background=[("active", "#b91c1c")])
    style.configure("Purple.TButton", foreground="#ffffff", background=COLORS["accent2"])
    style.map("Purple.TButton", background=[("active", "#6d28d9")])


def page_header(parent, title, subtitle):
    frame = ttk.Frame(parent)
    frame.pack(fill="x", padx=24, pady=(18, 6))
    ttk.Label(frame, text=title, style="Title.TLabel").pack(anchor="w")
    ttk.Label(frame, text=subtitle, style="Muted.TLabel").pack(anchor="w")
    return frame


def card(parent, padding=16):
    """White rounded-look container card."""
    frame = tk.Frame(parent, bg=COLORS["card"], highlightbackground=COLORS["border"],
                     highlightthickness=1)
    return frame


def make_tree(parent, columns, headings, height=10):
    wrap = ttk.Frame(parent)
    wrap.pack(fill="both", expand=True, padx=6, pady=6)
    tree = ttk.Treeview(wrap, columns=columns, show="headings", height=height)
    vsb = ttk.Scrollbar(wrap, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=vsb.set)
    for col, head in zip(columns, headings):
        tree.heading(col, text=head)
        tree.column(col, width=110, anchor="w")
    tree.pack(side="left", fill="both", expand=True)
    vsb.pack(side="right", fill="y")
    return tree


def clear_tree(tree):
    for item in tree.get_children():
        tree.delete(item)


def format_event(event):
    """Turn an EventLog entry into one readable demo line."""
    parts = [f"{event.get('time', '')}"]
    if "thread_id" in event and event.get("event") != "info":
        parts.append(f"thread#{event['thread_id']}")
    if event.get("thread_name"):
        parts.append(f"({event['thread_name']})")
    if event.get("trial"):
        parts.append(f"trial {event['trial']}")
    if event.get("student"):
        parts.append(event["student"])
    if event.get("status"):
        parts.append(f"[{event['status']}]")
    text = event.get("result") or event.get("text") or ""
    return " ".join(parts) + (" — " + text if text else "")


class BasePage(ttk.Frame):
    """Common plumbing for every page: polling of thread-safe logs."""

    def __init__(self, parent, app):
        super().__init__(parent, style="TFrame")
        self.app = app

    def start_log_polling(self, log, text_widget, on_event=None, done=lambda: False,
                          interval=150):
        """GUI thread polls the shared EventLog; worker threads only append."""
        def poll():
            for event in log.drain():
                text_widget.configure(state="normal")
                text_widget.insert("end", format_event(event) + "\n")
                text_widget.see("end")
                text_widget.configure(state="disabled")
                if on_event:
                    on_event(event)
            if done():
                text_widget.configure(state="normal")
                text_widget.insert("end", "---- demonstration finished ----\n")
                text_widget.see("end")
                text_widget.configure(state="disabled")
                return
            self.after(interval, poll)
        self.after(interval, poll)


def demo_text_box(parent, height=14):
    box = tk.Text(parent, height=height, wrap="word", state="disabled",
                  bg="#0b1220", fg="#e2e8f0", insertbackground="#e2e8f0",
                  font=("Consolas", 9), relief="flat", padx=10, pady=8)
    box.pack(fill="both", expand=True, padx=6, pady=6)
    return box


# ---------------------------------------------------------------------------
# Page 1 — Dashboard
# ---------------------------------------------------------------------------
class DashboardPage(BasePage):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        page_header(self, "Dashboard",
                    "Live overview of students, courses, seats and registration activity")

        stats = database.get_dashboard_stats()
        cards_frame = ttk.Frame(self)
        cards_frame.pack(fill="x", padx=24, pady=12)
        specs = [
            ("Registered Students", stats["students"], COLORS["accent"], "👥"),
            ("Available Courses", stats["courses"], COLORS["accent2"], "📚"),
            ("Total Registrations", stats["registrations"], COLORS["success"], "📝"),
            ("Seats Remaining", stats["seats_available"], COLORS["warning"], "🪑"),
        ]
        for index, (label, value, color, icon) in enumerate(specs):
            c = card(cards_frame)
            c.grid(row=0, column=index, sticky="nsew", padx=6)
            tk.Label(c, text=icon, bg=COLORS["card"], font=(FONT, 20)).pack(pady=(12, 0))
            tk.Label(c, text=str(value), bg=COLORS["card"], fg=color,
                     font=(FONT, 26, "bold")).pack()
            tk.Label(c, text=label, bg=COLORS["card"], fg=COLORS["muted"],
                     font=(FONT, 10, "bold")).pack(pady=(0, 12))
        cards_frame.columnconfigure(tuple(range(4)), weight=1)

        activity = card(self)
        activity.pack(fill="both", expand=True, padx=24, pady=(0, 18))
        head = ttk.Frame(activity, style="Card.TFrame")
        head.pack(fill="x", padx=12, pady=(10, 0))
        ttk.Label(head, text="Recent Registration Activity", style="CardTitle.TLabel").pack(side="left")
        ttk.Button(head, text="Refresh", style="Accent.TButton",
                   command=lambda: self.app.show_page("Dashboard")).pack(side="right")
        ttk.Label(activity, text=f"Seat utilisation: "
                                 f"{stats['seats_total'] - stats['seats_available']} of "
                                 f"{stats['seats_total']} total seats taken",
                   style="Card.TLabel").pack(anchor="w", padx=14, pady=4)
        self.tree = make_tree(activity,
                              ["time", "student", "sid", "course", "cid"],
                              ["Time", "Student Name", "Student ID", "Course", "Course ID"],
                              height=9)
        for row in database.get_recent_registrations(12):
            self.tree.insert("", "end", values=(row["registered_at"], row["student_name"],
                                               row["student_id"], row["course_name"], row["course_id"]))


# ---------------------------------------------------------------------------
# Page 2 — Students
# ---------------------------------------------------------------------------
class StudentsPage(BasePage):
    FIELDS = ["Student ID", "Name", "Email", "Department", "Semester"]

    def __init__(self, parent, app):
        super().__init__(parent, app)
        page_header(self, "Student Management",
                    "Add, search, update and delete student records (persisted in SQLite)")

        form = card(self)
        form.pack(fill="x", padx=24, pady=10)
        for col in range(5):
            form.grid_columnconfigure(col, weight=1)
        self.entries = {}
        for index, field in enumerate(self.FIELDS):
            ttk.Label(form, text=field, style="CardTitle.TLabel").grid(
                row=0, column=index, sticky="w", padx=10, pady=(10, 0))
            entry = ttk.Entry(form, width=18)
            entry.grid(row=1, column=index, sticky="ew", padx=10, pady=(0, 10))
            self.entries[field] = entry
        buttons = ttk.Frame(form, style="Card.TFrame")
        buttons.grid(row=2, column=0, columnspan=5, pady=(0, 12))
        for text, style, cmd in [
            ("Add Student", "Success.TButton", self.add),
            ("Update Selected", "Accent.TButton", self.update),
            ("Delete Selected", "Danger.TButton", self.delete),
            ("Clear Form", "TButton", self.clear),
        ]:
            ttk.Button(buttons, text=text, style=style, command=cmd).pack(side="left", padx=6)

        search_bar = ttk.Frame(self)
        search_bar.pack(fill="x", padx=24)
        self.search_var = tk.StringVar()
        ttk.Label(search_bar, text="Search:").pack(side="left")
        ttk.Entry(search_bar, textvariable=self.search_var, width=34).pack(side="left", padx=6)
        ttk.Button(search_bar, text="Search", style="Accent.TButton",
                   command=self.refresh).pack(side="left")
        ttk.Button(search_bar, text="Show All", command=self.reset_search).pack(side="left", padx=6)

        table = card(self)
        table.pack(fill="both", expand=True, padx=24, pady=(10, 18))
        self.tree = make_tree(table, ["id", "name", "email", "dept", "sem"],
                              ["Student ID", "Name", "Email", "Department", "Semester"], height=12)
        self.tree.bind("<<TreeviewSelect>>", self.on_select)
        self.refresh()

    def refresh(self):
        clear_tree(self.tree)
        for row in student.get_students(self.search_var.get()):
            self.tree.insert("", "end", values=(row["student_id"], row["name"], row["email"],
                                               row["department"], row["semester"]))

    def reset_search(self):
        self.search_var.set("")
        self.refresh()

    def read_form(self):
        values = [self.entries[f].get() for f in self.FIELDS]
        return student.Student(*values)

    def fill_form(self, values):
        for field, value in zip(self.FIELDS, values):
            self.entries[field].delete(0, "end")
            self.entries[field].insert(0, value)

    def clear(self):
        self.fill_form(["", "", "", "", ""])

    def on_select(self, _event):
        selected = self.tree.selection()
        if selected:
            self.fill_form(self.tree.item(selected[0], "values"))

    def add(self):
        ok, msg = student.add_student(self.read_form())
        (messagebox.showinfo if ok else messagebox.showerror)("Students", msg)
        self.refresh()

    def update(self):
        ok, msg = student.update_student(self.read_form())
        (messagebox.showinfo if ok else messagebox.showerror)("Students", msg)
        self.refresh()

    def delete(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Students", "Select a student row first.")
            return
        sid = self.tree.item(selected[0], "values")[0]
        if messagebox.askyesno("Students", f"Delete {sid} and all of their registrations?"):
            ok, msg = student.delete_student(sid)
            (messagebox.showinfo if ok else messagebox.showerror)("Students", msg)
            self.clear()
            self.refresh()


# ---------------------------------------------------------------------------
# Page 3 — Courses
# ---------------------------------------------------------------------------
class CoursesPage(BasePage):
    FIELDS = ["Course ID", "Course Name", "Instructor", "Credit Hours", "Total Seats"]

    def __init__(self, parent, app):
        super().__init__(parent, app)
        page_header(self, "Course Management",
                    "Add, update and delete courses; seats are recomputed from registrations")

        form = card(self)
        form.pack(fill="x", padx=24, pady=10)
        for col in range(5):
            form.grid_columnconfigure(col, weight=1)
        self.entries = {}
        for index, field in enumerate(self.FIELDS):
            ttk.Label(form, text=field, style="CardTitle.TLabel").grid(
                row=0, column=index, sticky="w", padx=10, pady=(10, 0))
            entry = ttk.Entry(form, width=18)
            entry.grid(row=1, column=index, sticky="ew", padx=10, pady=(0, 10))
            self.entries[field] = entry
        buttons = ttk.Frame(form, style="Card.TFrame")
        buttons.grid(row=2, column=0, columnspan=5, pady=(0, 12))
        for text, style, cmd in [
            ("Add Course", "Success.TButton", self.add),
            ("Update Selected", "Accent.TButton", self.update),
            ("Delete Selected", "Danger.TButton", self.delete),
            ("Clear Form", "TButton", self.clear),
        ]:
            ttk.Button(buttons, text=text, style=style, command=cmd).pack(side="left", padx=6)

        search_bar = ttk.Frame(self)
        search_bar.pack(fill="x", padx=24)
        self.search_var = tk.StringVar()
        ttk.Label(search_bar, text="Search:").pack(side="left")
        ttk.Entry(search_bar, textvariable=self.search_var, width=34).pack(side="left", padx=6)
        ttk.Button(search_bar, text="Search", style="Accent.TButton", command=self.refresh).pack(side="left")
        ttk.Button(search_bar, text="Show All", command=self.reset_search).pack(side="left", padx=6)

        table = card(self)
        table.pack(fill="both", expand=True, padx=24, pady=(10, 18))
        self.tree = make_tree(table, ["id", "name", "inst", "ch", "total", "avail"],
                              ["Course ID", "Name", "Instructor", "Credit Hours",
                               "Total Seats", "Available Seats"], height=12)
        self.tree.bind("<<TreeviewSelect>>", self.on_select)
        self.refresh()

    def refresh(self):
        clear_tree(self.tree)
        for row in course.get_courses(self.search_var.get()):
            self.tree.insert("", "end", values=(row["course_id"], row["name"], row["instructor"],
                                               row["credit_hours"], row["total_seats"],
                                               row["available_seats"]))

    def reset_search(self):
        self.search_var.set("")
        self.refresh()

    def read_form(self):
        values = [self.entries[f].get() for f in self.FIELDS]
        return course.Course(*values)

    def fill_form(self, values):
        for field, value in zip(self.FIELDS, values):
            self.entries[field].delete(0, "end")
            self.entries[field].insert(0, value)

    def clear(self):
        self.fill_form(["", "", "", "", ""])

    def on_select(self, _event):
        selected = self.tree.selection()
        if selected:
            values = self.tree.item(selected[0], "values")
            self.fill_form(values[:5])  # available seats is computed, never edited

    def add(self):
        ok, msg = course.add_course(self.read_form())
        (messagebox.showinfo if ok else messagebox.showerror)("Courses", msg)
        self.refresh()

    def update(self):
        ok, msg = course.update_course(self.read_form())
        (messagebox.showinfo if ok else messagebox.showerror)("Courses", msg)
        self.refresh()

    def delete(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Courses", "Select a course row first.")
            return
        cid = self.tree.item(selected[0], "values")[0]
        if messagebox.askyesno("Courses", f"Delete {cid} and all of its registrations?"):
            ok, msg = course.delete_course(cid)
            (messagebox.showinfo if ok else messagebox.showerror)("Courses", msg)
            self.clear()
            self.refresh()


# ---------------------------------------------------------------------------
# Page 4 — Course Registration (+ threads demo)
# ---------------------------------------------------------------------------
class RegistrationPage(BasePage):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        page_header(self, "Course Registration",
                    "Mutex-protected critical section: seat check, duplicate check, insert, decrement")

        top = card(self)
        top.pack(fill="x", padx=24, pady=10)
        ttk.Label(top, text="Single registration", style="CardTitle.TLabel").pack(anchor="w", padx=14, pady=(10, 0))
        row = ttk.Frame(top, style="Card.TFrame")
        row.pack(fill="x", padx=14, pady=10)
        ttk.Label(row, text="Student:", style="Card.TLabel").pack(side="left")
        self.student_box = ttk.Combobox(row, width=30, state="readonly")
        self.student_box.pack(side="left", padx=8)
        ttk.Label(row, text="Course:", style="Card.TLabel").pack(side="left", padx=(16, 0))
        self.course_box = ttk.Combobox(row, width=38, state="readonly")
        self.course_box.pack(side="left", padx=8)
        ttk.Button(row, text="Register", style="Success.TButton", command=self.register).pack(side="left", padx=8)

        registered = card(self)
        registered.pack(fill="both", expand=False, padx=24, pady=6)
        ttk.Label(registered, text="My registrations", style="CardTitle.TLabel").pack(anchor="w", padx=14, pady=(10, 0))
        rrow = ttk.Frame(registered, style="Card.TFrame")
        rrow.pack(fill="x", padx=14, pady=8)
        ttk.Label(rrow, text="Student:", style="Card.TLabel").pack(side="left")
        self.reg_student_box = ttk.Combobox(rrow, width=30, state="readonly")
        self.reg_student_box.pack(side="left", padx=8)
        self.reg_student_box.bind("<<ComboboxSelected>>", lambda e: self.load_registrations())
        ttk.Button(rrow, text="Cancel Selected Registration", style="Danger.TButton",
                   command=self.cancel).pack(side="left", padx=8)
        self.reg_tree = make_tree(registered, ["cid", "name", "inst", "ch", "at"],
                                  ["Course ID", "Course", "Instructor", "Credit Hours", "Registered At"],
                                  height=5)

        demo = card(self)
        demo.pack(fill="both", expand=True, padx=24, pady=(6, 18))
        ttk.Label(demo, text="THREADS DEMO — many students register for the same course at the same time",
                  style="CardTitle.TLabel").pack(anchor="w", padx=14, pady=(10, 0))
        ttk.Label(demo, text="Each row shows the thread ID, student, request, status and result. The "
                            "threading.Lock in registration.py keeps seats consistent.",
                  style="Card.TLabel", wraplength=900).pack(anchor="w", padx=14)
        drow = ttk.Frame(demo, style="Card.TFrame")
        drow.pack(fill="x", padx=14, pady=8)
        ttk.Label(drow, text="Course:", style="Card.TLabel").pack(side="left")
        self.demo_course_box = ttk.Combobox(drow, width=38, state="readonly")
        self.demo_course_box.pack(side="left", padx=8)
        ttk.Label(drow, text="Threads:", style="Card.TLabel").pack(side="left", padx=(16, 0))
        self.thread_count = tk.IntVar(value=8)
        ttk.Spinbox(drow, from_=2, to=10, textvariable=self.thread_count, width=5).pack(side="left", padx=8)
        ttk.Button(drow, text="Run Concurrent Registrations", style="Purple.TButton",
                   command=self.run_threads).pack(side="left", padx=8)
        ttk.Button(drow, text="Reset demo students", command=self.reset_demo_students).pack(side="left", padx=8)
        self.demo_log_text = demo_text_box(demo, height=12)
        self.demo_log = synchronization.EventLog()
        self.demo_done = False
        self.refresh()

    # -- combos -------------------------------------------------------------
    def refresh(self):
        students = student.get_students()
        self._student_map = {}
        values = []
        for s in students:
            label = f"{s['student_id']} — {s['name']}"
            values.append(label)
            self._student_map[label] = s["student_id"]
        self.student_box["values"] = values
        self.reg_student_box["values"] = values
        if values and not self.student_box.get():
            self.student_box.current(0)
            self.reg_student_box.current(0)

        courses = course.get_courses()
        self._course_map = {}
        cvalues = []
        for c in courses:
            label = f"{c['course_id']} — {c['name']} ({c['available_seats']}/{c['total_seats']} seats)"
            cvalues.append(label)
            self._course_map[label] = c["course_id"]
        self.course_box["values"] = cvalues
        self.demo_course_box["values"] = cvalues
        if cvalues:
            self.course_box.current(0)
            self.demo_course_box.current(0)
        self.load_registrations()

    def selected_student(self, box):
        return self._student_map.get(box.get())

    def selected_course(self, box):
        return self._course_map.get(box.get())

    # -- single registration -------------------------------------------------
    def register(self):
        sid = self.selected_student(self.student_box)
        cid = self.selected_course(self.course_box)
        if not sid or not cid:
            messagebox.showwarning("Registration", "Pick both a student and a course.")
            return
        ok, msg = registration.register_student(sid, cid, source="UI form")
        (messagebox.showinfo if ok else messagebox.showerror)("Registration", msg)
        self.refresh()

    def load_registrations(self):
        clear_tree(self.reg_tree)
        sid = self.selected_student(self.reg_student_box)
        if not sid:
            return
        for row in registration.get_registrations_for_student(sid):
            self.reg_tree.insert("", "end", values=(row["course_id"], row["course_name"],
                                                   row["instructor"], row["credit_hours"],
                                                   row["registered_at"]))

    def cancel(self):
        sid = self.selected_student(self.reg_student_box)
        selected = self.reg_tree.selection()
        if not sid or not selected:
            messagebox.showwarning("Registration", "Select a registered course row to cancel.")
            return
        cid = self.reg_tree.item(selected[0], "values")[0]
        ok, msg = registration.cancel_registration(sid, cid)
        (messagebox.showinfo if ok else messagebox.showerror)("Registration", msg)
        self.refresh()

    # -- threads demonstration ----------------------------------------------
    def run_threads(self):
        cid = self.selected_course(self.demo_course_box)
        if not cid:
            messagebox.showwarning("Threads demo", "Pick a course.")
            return
        self.demo_done = False
        self.demo_log_text.configure(state="normal")
        self.demo_log_text.delete("1.0", "end")
        self.demo_log_text.configure(state="disabled")
        registration.register_many_concurrent(cid, int(self.thread_count.get()), self.demo_log)
        self.start_log_polling(self.demo_log, self.demo_log_text,
                               on_event=self._flag_done, done=lambda: self.demo_done)

    def _flag_done(self, event):
        if event.get("event") == "summary":
            self.demo_done = True
            self.refresh()

    def reset_demo_students(self):
        with database.transaction() as conn:
            conn.execute("DELETE FROM registrations WHERE student_id LIKE 'DM-%'")
            conn.execute("DELETE FROM students WHERE student_id LIKE 'DM-%'")
            seat_rows = conn.execute(
                "SELECT course_id, total_seats - (SELECT COUNT(*) FROM registrations r "
                "WHERE r.course_id = courses.course_id) AS avail FROM courses"
            ).fetchall()
            for row in seat_rows:
                conn.execute("UPDATE courses SET available_seats = ? WHERE course_id = ?",
                             (row["avail"], row["course_id"]))
        messagebox.showinfo("Threads demo",
                             "Demo students removed, registrations cleared and seat counts recomputed.")
        self.refresh()


# ---------------------------------------------------------------------------
# Page 5 — Race Condition Simulator
# ---------------------------------------------------------------------------
class RacePage(BasePage):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        page_header(self, "Race Condition Simulator",
                    "Two threads fight for the last seat — first WITHOUT sync, then WITH a mutex")

        expl = card(self)
        expl.pack(fill="x", padx=24, pady=10)
        text = (
            "One seat is left. Student A and Student B press Register at the same moment.\n\n"
            "WITHOUT synchronization each thread runs:  read available_seats  ->  check  ->  write "
            "available_seats - 1.\nBoth threads read the value 1 before either writes back, so both "
            "pass the check and both take the seat: one decrement is lost (the classic LOST UPDATE "
            "race condition) and a one-seat course ends up with two registered students.\n\n"
            "WITH synchronization the read-check-write sequence is wrapped in threading.Lock(), so "
            "only one thread may be inside that critical section at a time. Exactly one student "
            "wins, the other is rejected, and the counter can never go negative.\n\n"
            "Each run repeats the trial several times — press the buttons again any time."
        )
        tk.Label(expl, text=text, bg=COLORS["card"], fg=COLORS["text"], justify="left",
                 font=(FONT, 10), wraplength=940).pack(fill="both", expand=True, padx=14, pady=12)

        controls = card(self)
        controls.pack(fill="x", padx=24, pady=6)
        crow = ttk.Frame(controls, style="Card.TFrame")
        crow.pack(fill="x", padx=14, pady=10)
        ttk.Label(crow, text="Trials per run:", style="Card.TLabel").pack(side="left")
        self.trials = tk.IntVar(value=3)
        ttk.Spinbox(crow, from_=1, to=10, textvariable=self.trials, width=5).pack(side="left", padx=8)
        ttk.Button(crow, text="Run WITHOUT synchronization", style="Danger.TButton",
                   command=lambda: self.run(False)).pack(side="left", padx=8)
        ttk.Button(crow, text="Run WITH mutex", style="Success.TButton",
                   command=lambda: self.run(True)).pack(side="left", padx=8)

        result = card(self)
        result.pack(fill="x", padx=24, pady=6)
        self.result_label = tk.Label(result, text="No simulation run yet — press one of the buttons above.",
                                     bg=COLORS["card"], fg=COLORS["muted"], font=(FONT, 11, "bold"),
                                     wraplength=940, justify="left")
        self.result_label.pack(fill="x", padx=14, pady=10)

        log_card = card(self)
        log_card.pack(fill="both", expand=True, padx=24, pady=(6, 18))
        ttk.Label(log_card, text="Thread-level trace (thread ID, student, status, result)",
                  style="CardTitle.TLabel").pack(anchor="w", padx=14, pady=(10, 0))
        self.log_text = demo_text_box(log_card, height=13)
        self.log = synchronization.EventLog()
        self.done = True

    def run(self, use_mutex):
        self.done = False
        self._summary = None
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.configure(state="disabled")
        self.result_label.configure(
            text="Running trials…", fg=COLORS["muted"])
        # read Tk state in the MAIN thread only; pass a plain int to the worker
        trials_value = int(self.trials.get())

        def work():
            # runs on a background thread: NO Tkinter calls in here, results
            # travel back through the thread-safe event log (producer/consumer)
            summary = race_condition.run_race_simulation(
                use_mutex, trials=trials_value, log=self.log)
            self._summary = summary
            self.log.add(event="summary", text="CONCLUSION: " + summary["conclusion"])

        threading.Thread(target=work, name="RaceSim", daemon=True).start()
        self.start_log_polling(self.log, self.log_text,
                               on_event=self._race_event, done=lambda: self.done)

    def _race_event(self, event):
        if event.get("event") == "summary":
            self.show_result(self._summary)

    def show_result(self, summary):
        self.done = True
        color = COLORS["success"] if summary["mode"].startswith("synchronized") else COLORS["danger"]
        text = (f"Mode: {summary['mode']}   |   trials: {summary['trials']}   |   "
                f"overbooked trials: {summary['overbooked_trials']}   |   "
                f"correct trials: {summary['correct_trials']}\n\n{summary['conclusion']}")
        self.result_label.configure(text=text, fg=color)


# ---------------------------------------------------------------------------
# Page 6 — Synchronization Simulator (Semaphore + Monitor)
# ---------------------------------------------------------------------------
class SyncPage(BasePage):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        page_header(self, "Synchronization Simulator",
                    "Counting SEMAPHORE limits concurrent access; MONITOR blocks threads on a Condition")

        # ---------- Section A: semaphore -------------------------------------
        sem_card = card(self)
        sem_card.pack(fill="both", expand=True, padx=24, pady=10)
        ttk.Label(sem_card, text="A. Semaphore — limited seats at the registration desk",
                  style="CardTitle.TLabel").pack(anchor="w", padx=14, pady=(10, 0))
        tk.Label(sem_card, text=(
            "The registration desk is a shared resource with a fixed number of chairs. "
            "threading.Semaphore(N) lets at most N threads use the resource at once; every "
            "other thread waits on acquire() until some thread calls release(). Watch the "
            "'Inside resource' counter — it never exceeds the semaphore limit."),
            bg=COLORS["card"], fg=COLORS["muted"], wraplength=940, justify="left").pack(
            anchor="w", padx=14)
        srow = ttk.Frame(sem_card, style="Card.TFrame")
        srow.pack(fill="x", padx=14, pady=8)
        ttk.Label(srow, text="Resource slots:", style="Card.TLabel").pack(side="left")
        self.sem_slots = tk.IntVar(value=2)
        ttk.Spinbox(srow, from_=1, to=6, textvariable=self.sem_slots, width=5).pack(side="left", padx=6)
        ttk.Label(srow, text="Student threads:", style="Card.TLabel").pack(side="left", padx=(16, 0))
        self.sem_threads = tk.IntVar(value=6)
        ttk.Spinbox(srow, from_=2, to=12, textvariable=self.sem_threads, width=5).pack(side="left", padx=6)
        ttk.Button(srow, text="Run Semaphore Demo", style="Purple.TButton",
                   command=self.run_semaphore).pack(side="left", padx=8)
        self.sem_status = tk.Label(sem_card, text="Semaphore status: idle", bg=COLORS["card"],
                                   fg=COLORS["accent"], font=(FONT, 11, "bold"))
        self.sem_status.pack(anchor="w", padx=14, pady=4)
        self.sem_log_text = demo_text_box(sem_card, height=11)
        self.sem_log = synchronization.EventLog()
        self.sem_demo = None
        self.sem_done = False

        # ---------- Section B: monitor ----------------------------------------
        mon_card = card(self)
        mon_card.pack(fill="both", expand=True, padx=24, pady=(0, 18))
        ttk.Label(mon_card, text="B. Monitor — Condition variable guards course seats",
                  style="CardTitle.TLabel").pack(anchor="w", padx=14, pady=(10, 0))
        tk.Label(mon_card, text=(
            "CourseMonitor wraps one lock plus the seat counter plus threading.Condition. "
            "Threads that find the course FULL call condition.wait() and sleep in the OS wait "
            "queue. A cancellation calls notify_all(), waking one waiter which rechecks the "
            "condition while still holding the monitor lock — no overbooking, no busy waiting."),
            bg=COLORS["card"], fg=COLORS["muted"], wraplength=940, justify="left").pack(
            anchor="w", padx=14)
        mrow = ttk.Frame(mon_card, style="Card.TFrame")
        mrow.pack(fill="x", padx=14, pady=8)
        ttk.Label(mrow, text="Seat capacity:", style="Card.TLabel").pack(side="left")
        self.mon_capacity = tk.IntVar(value=2)
        ttk.Spinbox(mrow, from_=1, to=5, textvariable=self.mon_capacity, width=5).pack(side="left", padx=6)
        ttk.Label(mrow, text="Competing threads:", style="Card.TLabel").pack(side="left", padx=(16, 0))
        self.mon_threads = tk.IntVar(value=4)
        ttk.Spinbox(mrow, from_=2, to=8, textvariable=self.mon_threads, width=5).pack(side="left", padx=6)
        ttk.Button(mrow, text="Run Monitor Demo", style="Accent.TButton",
                   command=self.run_monitor).pack(side="left", padx=8)
        self.mon_status = tk.Label(mon_card, text="Monitor status: idle", bg=COLORS["card"],
                                   fg=COLORS["accent2"], font=(FONT, 11, "bold"))
        self.mon_status.pack(anchor="w", padx=14, pady=4)
        self.mon_log_text = demo_text_box(mon_card, height=11)
        self.mon_log = synchronization.EventLog()
        self.mon_done = False

    def run_semaphore(self):
        self.sem_done = False
        self.sem_log_text.configure(state="normal")
        self.sem_log_text.delete("1.0", "end")
        self.sem_log_text.configure(state="disabled")
        self.sem_demo = synchronization.SemaphoreDemo(self.sem_log)
        self.sem_demo.run(int(self.sem_slots.get()), int(self.sem_threads.get()))

        def tick():
            if self.sem_demo is None:
                return
            status = self.sem_demo.status()
            self.sem_status.configure(
                text=(f"Semaphore status: free slots = {status['free']}  |  "
                      f"threads waiting = {status['waiting']}  |  "
                      f"threads inside resource = {status['inside']}  |  "
                      f"completed = {status['completed']}  |  running = {status['running']}"))
            if status["completed"] >= int(self.sem_threads.get()) and not status["running"]:
                self.sem_done = True
            if not self.sem_done:
                self.after(150, tick)
        self.after(150, tick)
        self.start_log_polling(self.sem_log, self.sem_log_text, done=lambda: self.sem_done)

    def run_monitor(self):
        self.mon_done = False
        self.mon_log_text.configure(state="normal")
        self.mon_log_text.delete("1.0", "end")
        self.mon_log_text.configure(state="disabled")
        count = int(self.mon_threads.get())
        students = tuple(f"W-{i}" for i in range(1, count + 1))
        monitor_obj = monitor_module.run_monitor_demo(
            self.mon_log, capacity=int(self.mon_capacity.get()), students=students)

        def tick():
            snap = monitor_obj.snapshot()
            self.mon_status.configure(
                text=(f"Monitor status: seats available = {snap['available']}/{snap['total']}  |  "
                      f"registered = {snap['registered']}  |  threads waiting = {snap['waiting']}"))
            if not self.mon_done:
                self.after(150, tick)
        self.after(150, tick)
        self.start_log_polling(self.mon_log, self.mon_log_text,
                               on_event=self._mon_event, done=lambda: self.mon_done)

    def _mon_event(self, event):
        if event.get("event") == "summary":
            self.mon_done = True


# ---------------------------------------------------------------------------
# Page 7 — CPU Scheduling Simulator
# ---------------------------------------------------------------------------
class SchedulingPage(BasePage):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        page_header(self, "CPU Scheduling Simulator",
                    "FCFS, SJF and Round Robin with completion, turnaround and waiting metrics")

        body = ttk.Frame(self)
        body.pack(fill="both", expand=True, padx=24, pady=(6, 18))
        body.grid_columnconfigure(0, weight=2)
        body.grid_columnconfigure(1, weight=3)
        body.grid_rowconfigure(0, weight=1)

        # ---------- left column: process input -------------------------------
        left = card(body)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        ttk.Label(left, text="Processes (arrival / burst)", style="CardTitle.TLabel").pack(
            anchor="w", padx=14, pady=(10, 0))
        form = ttk.Frame(left, style="Card.TFrame")
        form.pack(fill="x", padx=14, pady=8)
        ttk.Label(form, text="PID", style="Card.TLabel").grid(row=0, column=0, padx=4)
        ttk.Label(form, text="Arrival", style="Card.TLabel").grid(row=0, column=1, padx=4)
        ttk.Label(form, text="Burst", style="Card.TLabel").grid(row=0, column=2, padx=4)
        self.pid_var = tk.StringVar(value="P1")
        self.arrival_var = tk.StringVar(value="0")
        self.burst_var = tk.StringVar(value="5")
        ttk.Entry(form, textvariable=self.pid_var, width=8).grid(row=1, column=0, padx=4)
        ttk.Entry(form, textvariable=self.arrival_var, width=8).grid(row=1, column=1, padx=4)
        ttk.Entry(form, textvariable=self.burst_var, width=8).grid(row=1, column=2, padx=4)
        ttk.Button(form, text="Add", style="Success.TButton", command=self.add_process).grid(
            row=1, column=3, padx=8)
        btns = ttk.Frame(left, style="Card.TFrame")
        btns.pack(fill="x", padx=14, pady=6)
        ttk.Button(btns, text="Load sample", command=self.load_sample).pack(side="left", padx=4)
        ttk.Button(btns, text="Remove selected", style="Danger.TButton",
                   command=self.remove_selected).pack(side="left", padx=4)
        ttk.Label(btns, text="Quantum:", style="Card.TLabel").pack(side="left", padx=(16, 0))
        self.quantum_var = tk.IntVar(value=2)
        ttk.Spinbox(btns, from_=1, to=10, textvariable=self.quantum_var, width=5).pack(side="left", padx=4)
        self.proc_tree = make_tree(left, ["pid", "arrival", "burst"],
                                   ["PID", "Arrival Time", "Burst Time"], height=7)
        runrow = ttk.Frame(left, style="Card.TFrame")
        runrow.pack(fill="x", padx=14, pady=(6, 12))
        ttk.Button(runrow, text="Run FCFS", style="Accent.TButton",
                   command=lambda: self.run("FCFS")).pack(side="left", padx=4)
        ttk.Button(runrow, text="Run SJF", style="Purple.TButton",
                   command=lambda: self.run("SJF")).pack(side="left", padx=4)
        ttk.Button(runrow, text="Run Round Robin", style="Success.TButton",
                   command=lambda: self.run("RR")).pack(side="left", padx=4)

        # ---------- right column: results -------------------------------------
        right = card(body)
        right.grid(row=0, column=1, sticky="nsew")
        ttk.Label(right, text="Scheduling results", style="CardTitle.TLabel").pack(
            anchor="w", padx=14, pady=(10, 0))
        self.avg_label = tk.Label(right, text="Average waiting / turnaround: run an algorithm to see results.",
                                  bg=COLORS["card"], fg=COLORS["accent"], font=(FONT, 11, "bold"))
        self.avg_label.pack(anchor="w", padx=14, pady=4)
        self.result_tree = make_tree(right, ["pid", "at", "bt", "ct", "tat", "wt"],
                                     ["PID", "Arrival", "Burst", "Completion",
                                      "Turnaround", "Waiting"], height=7)
        self.gantt_canvas = tk.Canvas(right, bg=COLORS["card"], height=90,
                                      highlightthickness=0)
        self.gantt_canvas.pack(fill="x", padx=14, pady=6)
        self.explain_label = tk.Label(right, text="Gantt chart appears here after a run.",
                                      bg=COLORS["card"], fg=COLORS["muted"], wraplength=620,
                                      justify="left")
        self.explain_label.pack(anchor="w", padx=14, pady=(2, 12))
        self.processes = []
        self.load_sample()

    def add_process(self):
        try:
            arrival = int(self.arrival_var.get())
            burst = int(self.burst_var.get())
        except ValueError:
            messagebox.showerror("Scheduler", "Arrival and burst must be whole numbers.")
            return
        pid = self.pid_var.get().strip() or f"P{len(self.processes) + 1}"
        if burst <= 0 or arrival < 0:
            messagebox.showerror("Scheduler", "Burst must be positive and arrival non-negative.")
            return
        if any(p["pid"] == pid for p in self.processes):
            messagebox.showerror("Scheduler", f"{pid} already exists.")
            return
        self.processes.append({"pid": pid, "arrival": arrival, "burst": burst})
        self.refresh_process_table()
        self.pid_var.set(f"P{len(self.processes) + 1}")

    def load_sample(self):
        self.processes = [dict(p) for p in cpu_scheduling.SAMPLE_PROCESSES]
        self.refresh_process_table()

    def remove_selected(self):
        selected = self.proc_tree.selection()
        if not selected:
            messagebox.showwarning("Scheduler", "Select a process row first.")
            return
        pid = self.proc_tree.item(selected[0], "values")[0]
        self.processes = [p for p in self.processes if p["pid"] != pid]
        self.refresh_process_table()

    def refresh_process_table(self):
        clear_tree(self.proc_tree)
        for p in self.processes:
            self.proc_tree.insert("", "end", values=(p["pid"], p["arrival"], p["burst"]))

    def run(self, algorithm):
        result = cpu_scheduling.run(algorithm, self.processes,
                                    quantum=int(self.quantum_var.get()))
        if result is None:
            messagebox.showwarning("Scheduler", "Add at least one process.")
            return
        clear_tree(self.result_tree)
        for row in result["rows"]:
            self.result_tree.insert("", "end", values=(row["pid"], row["arrival"], row["burst"],
                                                       row["completion"], row["turnaround"],
                                                       row["waiting"]))
        self.avg_label.configure(
            text=(f"{result['algorithm']} — average waiting time: "
                  f"{result['avg_waiting']:.2f}   |   average turnaround time: "
                  f"{result['avg_turnaround']:.2f}"))
        self.draw_gantt(result["gantt"])
        self.explain_label.configure(text=result["explanation"])

    def draw_gantt(self, gantt):
        canvas = self.gantt_canvas
        canvas.delete("all")
        if not gantt:
            return
        total = max(seg[2] for seg in gantt) or 1
        canvas.update_idletasks()
        width = max(canvas.winfo_width(), 400) - 30
        x0, y0, bar_h = 15, 30, 34
        scale = width / total
        for index, (pid, start, end) in enumerate(gantt):
            x_start = x0 + start * scale
            x_end = max(x_start + (end - start) * scale, x_start + 2)
            color = PALETTE[hash(pid) % len(PALETTE)]
            canvas.create_rectangle(x_start, y0, x_end, y0 + bar_h, fill=color, outline="#ffffff")
            canvas.create_text((x_start + x_end) / 2, y0 + bar_h / 2, text=pid,
                               fill="#ffffff", font=(FONT, 9, "bold"))
            canvas.create_text(x_start, y0 + bar_h + 10, text=str(start),
                               fill=COLORS["muted"], font=(FONT, 8))
        canvas.create_text(x0 + total * scale, y0 + bar_h + 10, text=str(total),
                           fill=COLORS["muted"], font=(FONT, 8))
        canvas.create_text(x0 + width / 2, 12, text="Gantt chart", fill=COLORS["muted"],
                           font=(FONT, 9, "bold"))


# ---------------------------------------------------------------------------
# Page 8 — OS Concepts
# ---------------------------------------------------------------------------
CONCEPT_TEXT = """\
OPERATING SYSTEM CONCEPTS — explained with THIS system

PROCESS
A program in execution, with its own memory space. When you launch
python main.py, the OS starts a process owning the Tkinter GUI and the
SQLite database file.
In this project: the GUI process is the "system"; every registration
request is work that the process divides among threads.

THREAD
A lightweight unit of execution inside a process; threads of one process
share the same memory.
In this project: each concurrent registration request runs on its own
thread (RegThread-1, RegThread-2, ...) created in
registration.register_many_concurrent(). They all share the SQLite
connection and the course seat counters — which is exactly why
synchronization is needed.

MULTITHREADING
Running several threads at once so many students can be served
concurrently instead of one-by-one.
Benefit shown: responsive GUI — the window keeps drawing while worker
threads register students in the background.
Danger shown: threads reading/writing the same seat counter at the same
moment — solved with mutex, semaphore and monitor.

CRITICAL SECTION
The part of code that touches shared data and therefore must be entered
by only one thread at a time.
In this project, registration.register_student() protects exactly four
steps with threading.Lock:
    1) check available seats
    2) check duplicate registration
    3) insert the registration record
    4) decrement available seats
All four steps happen inside one lock AND one SQLite transaction.

RACE CONDITION
When the result depends on which thread touches shared data first.
Demonstrated in race_condition.py: two threads both read "1 seat left",
both register, one decrement is lost (LOST UPDATE) and a one-seat course
holds two students. Run the Race Condition Simulator WITHOUT
synchronization to see it happen repeatedly; then run it WITH the mutex
to see it disappear.

SEMAPHORE
An integer counter with two atomic operations: wait() (decrement or
block) and signal() (increment and possibly wake a waiter). A counting
semaphore limits how many threads may use a resource together.
Demonstrated in synchronization.SemaphoreDemo: the registration desk
allows N students inside at once; the rest wait on acquire() and enter
as soon as someone calls release(). Watch "threads inside resource" —
it never exceeds the semaphore value.

MUTEX
A lock with ownership: one thread locks it, the same thread unlocks it.
It guarantees mutual exclusion for a critical section.
Demonstrated as registration.registration_lock — the mutex around the
seat check/update sequence, and as the lock inside the race simulator's
synchronized mode.

MONITOR
A language-level construct: one lock + the shared variables it protects
+ condition variables for waiting inside the lock. Python's
threading.Condition gives exactly this model.
Demonstrated in monitor.CourseMonitor: a thread finding the course full
calls condition.wait() (it sleeps in the OS wait queue, not busy
spinning). A cancellation calls notify_all(), waking waiters which
RE-CHECK the condition while still holding the monitor lock, so exactly
one of them takes the freed seat and overbooking is impossible.

CPU SCHEDULING
The OS decides which READY process gets the CPU next. The simulator
implements three policies on arbitrary arrival/burst inputs:
FCFS — FIFO queue, non-preemptive; fair by arrival order but suffers
       the convoy effect (one long job delays all short jobs).
SJF  — always run the ready job with the smallest burst; optimal
       average waiting time among non-preemptive policies, but long
       jobs may starve.
RR   — give each ready process one quantum, then preempt it to the
       tail of the circular queue; small response time for everyone,
       which is why interactive systems use RR variants.

Try it in the app: add processes on the CPU Scheduling Simulator page
(or load the sample set), then run FCFS, SJF and Round Robin and
compare the average waiting and turnaround times plus the Gantt charts.
"""


class ConceptsPage(BasePage):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        page_header(self, "OS Concepts",
                    "Every concept above is implemented in this project — file references included")
        frame = card(self)
        frame.pack(fill="both", expand=True, padx=24, pady=(6, 18))
        text = tk.Text(frame, wrap="word", font=(FONT, 10), padx=14, pady=10,
                       bg=COLORS["card"], fg=COLORS["text"], relief="flat")
        vsb = ttk.Scrollbar(frame, orient="vertical", command=text.yview)
        text.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        text.pack(side="left", fill="both", expand=True)
        text.insert("1.0", CONCEPT_TEXT)
        text.configure(state="disabled")


# ---------------------------------------------------------------------------
# Page 9 — About Project
# ---------------------------------------------------------------------------
ABOUT_TEXT = """\
University Course Registration System
Operating Systems course project — Python 3 + Tkinter + SQLite

WHAT THIS PROJECT DEMONSTRATES
* Threads            : concurrent student registration requests
                       (registration.register_many_concurrent)
* Race condition     : reproduced and then eliminated
                       (race_condition.py)
* Mutex lock         : critical section protection
                       (registration.registration_lock)
* Semaphore          : bounded access to the shared registration resource
                       (synchronization.SemaphoreDemo)
* Monitor            : threading.Condition based seat management
                       (monitor.CourseMonitor)
* CPU scheduling     : FCFS, SJF and Round Robin simulator with Gantt chart
                       (cpu_scheduling.py)
* Persistence        : SQLite with transactions, surviving restarts
                       (database.py)

FOLDER STRUCTURE
main.py             Tkinter GUI, sidebar navigation, all nine pages
database.py          SQLite layer, transactions, seeding, dashboard stats
student.py           student CRUD
course.py            course CRUD with seat recomputation
registration.py      mutex-protected registration critical section + threads
race_condition.py    repeatable race condition simulator
synchronization.py   semaphore simulator + thread-safe event log
monitor.py           monitor (Condition variable) simulator
cpu_scheduling.py    FCFS / SJF / Round Robin algorithms
test_core.py         headless verification of every required scenario

HOW TO RUN (Windows)
    python main.py

Test suite (no GUI required):
    python test_core.py
"""


class AboutPage(BasePage):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        page_header(self, "About Project",
                    "Technology stack, structure and how each OS concept maps to a file")
        frame = card(self)
        frame.pack(fill="both", expand=True, padx=24, pady=(6, 18))
        text = tk.Text(frame, wrap="word", font=(FONT, 10), padx=14, pady=10,
                       bg=COLORS["card"], fg=COLORS["text"], relief="flat")
        vsb = ttk.Scrollbar(frame, orient="vertical", command=text.yview)
        text.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        text.pack(side="left", fill="both", expand=True)
        text.insert("1.0", ABOUT_TEXT)
        text.configure(state="disabled")


# ---------------------------------------------------------------------------
# Application shell
# ---------------------------------------------------------------------------
NAV = [
    ("Dashboard", "📊", DashboardPage),
    ("Students", "👥", StudentsPage),
    ("Courses", "📚", CoursesPage),
    ("Course Registration", "📝", RegistrationPage),
    ("Race Condition Simulator", "⚠️", RacePage),
    ("Synchronization Simulator", "🔒", SyncPage),
    ("CPU Scheduling Simulator", "⏱️", SchedulingPage),
    ("OS Concepts", "🎓", ConceptsPage),
    ("About Project", "ℹ️", AboutPage),
]


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("1180x780")
        self.minsize(1024, 680)
        self.configure(bg=COLORS["bg"])
        apply_style(self)

        # sidebar
        sidebar = tk.Frame(self, bg=COLORS["sidebar"], width=240)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        tk.Label(sidebar, text="🎓 Uni-Reg", bg=COLORS["sidebar"], fg="#ffffff",
                 font=(FONT, 18, "bold")).pack(pady=(26, 2))
        tk.Label(sidebar, text="OS Course Project", bg=COLORS["sidebar"],
                 fg="#94a3b8", font=(FONT, 9)).pack(pady=(0, 18))
        self.nav_buttons = {}
        for label, icon, page_class in NAV:
            btn = tk.Label(sidebar, text=f"  {icon}  {label}", anchor="w",
                           bg=COLORS["sidebar"], fg="#cbd5e1",
                           font=(FONT, 10, "bold"), padx=14, pady=9, cursor="hand2")
            btn.pack(fill="x", padx=8, pady=2)
            btn.bind("<Button-1>", lambda e, name=label: self.show_page(name))
            btn.bind("<Enter>", lambda e, b=btn: b.configure(bg=COLORS["sidebar_hover"]))
            btn.bind("<Leave>", lambda e, b=btn, name=label: b.configure(
                bg=COLORS["sidebar"] if self.current_page != name else COLORS["sidebar_active"]))
            self.nav_buttons[label] = btn
        tk.Label(sidebar, text="Threads • Mutex • Semaphore\nMonitor • Scheduling",
                 bg=COLORS["sidebar"], fg="#475569", font=(FONT, 8), justify="left").pack(
            side="bottom", pady=14)

        # content area
        self.content = tk.Frame(self, bg=COLORS["bg"])
        self.content.pack(side="right", fill="both", expand=True)
        self.current_page = None
        self.show_page("Dashboard")

    def show_page(self, name):
        for label, button in self.nav_buttons.items():
            active = label == name
            button.configure(bg=COLORS["sidebar_active"] if active else COLORS["sidebar"],
                             fg="#ffffff" if active else "#cbd5e1")
        for child in self.content.winfo_children():
            child.destroy()
        page_class = dict((label, cls) for label, _icon, cls in NAV).get(name, DashboardPage)
        page_class(self.content, self).pack(fill="both", expand=True)
        self.current_page = name


def main():
    database.init_db()
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
