"""
build_final_docs.py
===================
Produces two Word documents:

  1. Assignment2_OS.docx  — exactly what Mam Anbreen Kausar asked for:
       Introduction, Features, Critical Section, How Race Condition Occurs,
       Solution (Semaphore, Mutex, Monitor)  — explanation only, no code.

  2. Project_Report_OS.docx — project report per the second requirement sheet:
       Introduction, Main Objectives, Features/Modules (semaphores, CPU
       scheduling, threads mentioned explicitly), Output screenshots, Flowchart.

Group:
    Hamna Sajid   062
    Ameer Ahmad   143
    M. Ali        119

Run:  python build_final_docs.py
"""

import os
from docx import Document
from docx.shared import Pt, Cm, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

BASE   = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(BASE, "assets")

# ── colours ────────────────────────────────────────────────────────────────
C_DARK   = RGBColor(0x0F, 0x17, 0x2A)
C_BLUE   = RGBColor(0x25, 0x63, 0xEB)
C_GREEN  = RGBColor(0x16, 0xA3, 0x4A)
C_RED    = RGBColor(0xDC, 0x26, 0x26)
C_PURPLE = RGBColor(0x7C, 0x3A, 0xED)
C_GREY   = RGBColor(0x64, 0x74, 0x8B)
C_WHITE  = RGBColor(0xFF, 0xFF, 0xFF)
C_AMBER  = RGBColor(0xD9, 0x77, 0x06)


# ── shared helpers ──────────────────────────────────────────────────────────
def new_doc():
    doc = Document()
    for sec in doc.sections:
        sec.top_margin    = Cm(2.2)
        sec.bottom_margin = Cm(2.2)
        sec.left_margin   = Cm(2.8)
        sec.right_margin  = Cm(2.5)
    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(11)
    return doc


def _shade(cell, hexfill):
    tc  = cell._tc
    pr  = tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"),   "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"),  hexfill)
    pr.append(shd)


def hr(doc, color="2563EB"):
    p   = doc.add_paragraph()
    pPr = p._p.get_or_add_pPr()
    pb  = OxmlElement("w:pBdr")
    bot = OxmlElement("w:bottom")
    bot.set(qn("w:val"),   "single")
    bot.set(qn("w:sz"),    "8")
    bot.set(qn("w:space"), "1")
    bot.set(qn("w:color"), color)
    pb.append(bot)
    pPr.append(pb)
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after  = Pt(4)


def h1(doc, text, color=None):
    p   = doc.add_paragraph()
    run = p.add_run(text)
    run.bold           = True
    run.font.size      = Pt(16)
    run.font.color.rgb = color or C_DARK
    p.paragraph_format.space_before = Pt(16)
    p.paragraph_format.space_after  = Pt(2)
    return p


def h2(doc, text, color=None):
    p   = doc.add_paragraph()
    run = p.add_run(text)
    run.bold           = True
    run.font.size      = Pt(13)
    run.font.color.rgb = color or C_BLUE
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after  = Pt(2)
    return p


def h3(doc, text, color=None):
    p   = doc.add_paragraph()
    run = p.add_run(text)
    run.bold           = True
    run.font.size      = Pt(11.5)
    run.font.color.rgb = color or C_PURPLE
    p.paragraph_format.space_before = Pt(7)
    p.paragraph_format.space_after  = Pt(1)
    return p


def para(doc, text, color=None):
    p   = doc.add_paragraph()
    run = p.add_run(text)
    run.font.size = Pt(11)
    if color:
        run.font.color.rgb = color
    p.paragraph_format.space_after  = Pt(5)
    p.paragraph_format.space_before = Pt(2)
    return p


def bpara(doc, text, label=None):
    """Paragraph with an optional bold leading label."""
    p = doc.add_paragraph()
    if label:
        r = p.add_run(label + ": ")
        r.bold = True
        r.font.size = Pt(11)
    r2 = p.add_run(text)
    r2.font.size = Pt(11)
    p.paragraph_format.space_after  = Pt(4)
    p.paragraph_format.space_before = Pt(1)
    return p


def bullet(doc, text, bold_prefix=None):
    p = doc.add_paragraph(style="List Bullet")
    if bold_prefix:
        r = p.add_run(bold_prefix + ": ")
        r.bold = True
        r.font.size = Pt(11)
    r2 = p.add_run(text)
    r2.font.size = Pt(11)
    p.paragraph_format.space_after  = Pt(3)
    p.paragraph_format.space_before = Pt(1)
    return p


def numbered(doc, items):
    for i, (label, text) in enumerate(items, 1):
        p = doc.add_paragraph(style="List Number")
        r = p.add_run(f"{label}: " if label else "")
        r.bold = True
        r.font.size = Pt(11)
        r2 = p.add_run(text)
        r2.font.size = Pt(11)
        p.paragraph_format.space_after = Pt(3)


def img(doc, fname, caption, width=14.5):
    path = os.path.join(ASSETS, fname)
    if not os.path.exists(path):
        para(doc, f"[image {fname} not found]", color=C_RED)
        return
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(path, width=Cm(width))
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r   = cap.add_run(caption)
    r.italic         = True
    r.font.size      = Pt(9)
    r.font.color.rgb = C_GREY
    cap.paragraph_format.space_after = Pt(10)


def simple_table(doc, headers, rows, hfill="0F172A"):
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.style     = "Table Grid"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    for ci, h in enumerate(headers):
        cell = tbl.rows[0].cells[ci]
        cell.text = ""
        run = cell.paragraphs[0].add_run(h)
        run.bold = True; run.font.size = Pt(10); run.font.color.rgb = C_WHITE
        _shade(cell, hfill)
    for ri, row in enumerate(rows):
        for ci, val in enumerate(row):
            cell = tbl.rows[ri+1].cells[ci]
            cell.text = ""
            r = cell.paragraphs[0].add_run(str(val))
            r.font.size = Pt(10)
            if ri % 2 == 0:
                _shade(cell, "F1F5F9")
    doc.add_paragraph().paragraph_format.space_after = Pt(6)


def cover(doc, title, subtitle, group, subject, instructor):
    for _ in range(5):
        doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(title)
    r.bold = True; r.font.size = Pt(26); r.font.color.rgb = C_DARK

    p2 = doc.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r2 = p2.add_run(subtitle)
    r2.font.size = Pt(14); r2.font.color.rgb = C_BLUE

    doc.add_paragraph()

    for label, value in [("Subject", subject), ("Instructor", instructor)]:
        px = doc.add_paragraph()
        px.alignment = WD_ALIGN_PARAGRAPH.CENTER
        rx = px.add_run(f"{label}: ")
        rx.bold = True; rx.font.size = Pt(12)
        rx.font.color.rgb = C_DARK
        rx2 = px.add_run(value)
        rx2.font.size = Pt(12); rx2.font.color.rgb = C_GREY

    doc.add_paragraph()
    pg = doc.add_paragraph()
    pg.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rg = pg.add_run("Group Members")
    rg.bold = True; rg.font.size = Pt(13); rg.font.color.rgb = C_DARK

    tbl = doc.add_table(rows=1 + len(group), cols=3)
    tbl.style     = "Table Grid"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    for ci, h in enumerate(["Name", "Roll No", "Role"]):
        cell = tbl.rows[0].cells[ci]
        cell.text = ""
        r = cell.paragraphs[0].add_run(h)
        r.bold = True; r.font.size = Pt(11); r.font.color.rgb = C_WHITE
        _shade(cell, "0F172A")
    for ri, (name, roll, role) in enumerate(group):
        for ci, val in enumerate([name, roll, role]):
            cell = tbl.rows[ri+1].cells[ci]
            cell.text = ""
            cell.paragraphs[0].add_run(val).font.size = Pt(11)
            if ri % 2 == 0:
                _shade(cell, "EFF6FF")
    doc.add_page_break()


GROUP = [
    ("Hamna Sajid", "062", "Team Member"),
    ("Ameer Ahmad", "143", "Team Lead"),
    ("M. Ali",      "119", "Team Member"),
]


# ════════════════════════════════════════════════════════════════════════════
#  DOCUMENT 1 — Assignment 2
# ════════════════════════════════════════════════════════════════════════════
def build_assignment():
    doc = new_doc()
    cover(doc,
          title      = "Operating System — Assignment No 2",
          subtitle   = "Race Condition, Critical Section & Synchronization",
          group      = GROUP,
          subject    = "Operating Systems",
          instructor = "Mam Anbreen Kausar")

    # ── 1. Introduction ──────────────────────────────────────────────────
    h1(doc, "1.  Introduction"); hr(doc)
    para(doc,
        "Our project is a University Course Registration System — a desktop application "
        "built in Python 3 with a graphical interface (Tkinter) and a persistent database "
        "(SQLite). The system allows administrators to manage students and courses, and "
        "allows students to register for courses, cancel registrations and view their "
        "enrolled subjects.")
    para(doc,
        "Because multiple students can attempt to register at exactly the same moment "
        "(concurrent access), the system is a perfect real-life scenario for studying "
        "critical sections, race conditions and their solutions using semaphores, mutex "
        "locks and monitors — the three classic Operating System synchronization tools.")
    para(doc,
        "This assignment identifies the critical section in our system, explains precisely "
        "how a race condition arises, and describes how we solved it using all three "
        "synchronization mechanisms.")

    # ── 2. Features ──────────────────────────────────────────────────────
    h1(doc, "2.  Features"); hr(doc)
    para(doc,
        "The system is divided into the following modules, each of which uses one or more "
        "Operating System concepts:")

    simple_table(doc,
        ["Module / Feature", "OS Concept Used", "Description"],
        [
            ["Student Management",        "Database transactions",
             "Add, search, update, delete students; deletes are atomic (student + registrations removed together)"],
            ["Course Management",         "Database transactions",
             "Add, update, delete courses; available seats always recomputed from real registrations"],
            ["Course Registration",       "Mutex Lock (threading.Lock)",
             "Mutex-protected critical section: seat check → duplicate check → insert row → decrement seat"],
            ["Concurrent Registration Demo", "Threads (threading.Thread)",
             "Multiple students register simultaneously; named threads show thread ID, status and result live"],
            ["Race Condition Simulator",  "Race Condition demonstration",
             "Two threads fight for the last seat — shown first WITHOUT sync (overbooking), then WITH mutex (correct)"],
            ["Semaphore Simulator",       "Semaphore (threading.Semaphore)",
             "Counting semaphore limits how many threads access the registration resource at once"],
            ["Monitor Simulator",         "Monitor (threading.Condition)",
             "Threads finding course full block on condition.wait(); freed by notify_all() after a cancellation"],
            ["CPU Scheduling Simulator",  "CPU Scheduling (FCFS, SJF, Round Robin)",
             "Simulates three scheduling algorithms with Gantt charts and average waiting/turnaround metrics"],
            ["OS Concepts Page",          "Educational",
             "Plain-English explanation of every OS concept, linked to the exact file that implements it"],
        ],
        hfill="1E3A5F"
    )

    # ── 3. Critical Section ───────────────────────────────────────────────
    h1(doc, "3.  Critical Section"); hr(doc)
    para(doc,
        "A critical section is a part of the program where shared resources are read "
        "and written. Only one process (or thread) should be allowed inside the critical "
        "section at a time, otherwise the shared data can become inconsistent.")

    h2(doc, "3.1  Identifying the Critical Section in Our System")
    para(doc,
        "In our University Course Registration System, the critical section is the "
        "course registration operation. It involves four steps that all touch shared data:")

    numbered(doc, [
        ("Step 1 — Check available seats",
         "Read the available_seats counter for the selected course from the database."),
        ("Step 2 — Check for duplicate registration",
         "Query the registrations table to see if this student is already enrolled."),
        ("Step 3 — Insert the registration record",
         "Write a new row into the registrations table (student_id, course_id, timestamp)."),
        ("Step 4 — Decrement available seats",
         "Update the course row: available_seats = available_seats − 1."),
    ])

    para(doc,
        "These four steps form the critical section because they all access shared data "
        "(the course seat counter and the registrations table) which is visible to every "
        "thread running concurrently. If two threads enter this section at the same time, "
        "the data can be corrupted.")

    h2(doc, "3.2  Shared Resources in the Critical Section")
    for item in [
        ("available_seats column in the courses table",
         "read and decremented by every registration thread"),
        ("registrations table",
         "written by every thread that successfully registers a student"),
        ("SQLite database connection",
         "shared by all threads in the same process"),
    ]:
        bullet(doc, item[1], bold_prefix=item[0])

    # ── 4. How Race Condition Occurs ──────────────────────────────────────
    h1(doc, "4.  How Race Condition Will Occur"); hr(doc)
    para(doc,
        "A race condition occurs when the final result of a program depends on the "
        "order or timing of thread execution — and that order is not guaranteed by the "
        "programmer. In our system, the following sequence of events causes a race condition:")

    h2(doc, "4.1  The Scenario")
    para(doc,
        "Suppose a course has exactly ONE seat remaining. "
        "Student A (Thread 1) and Student B (Thread 2) both click Register at the same moment.")

    h2(doc, "4.2  The Non-Atomic Read-Modify-Write Sequence")
    para(doc,
        "Without synchronization, each thread independently executes this sequence:")

    p = doc.add_paragraph()
    r = p.add_run(
        "Thread 1 reads:   available_seats = 1   ← seat looks free\n"
        "Thread 2 reads:   available_seats = 1   ← seat looks free  (interleaving!)\n"
        "Thread 1 writes:  available_seats = 0   ← thinks it took the seat\n"
        "Thread 2 writes:  available_seats = 0   ← also thinks it took the seat\n"
        "Result:  TWO students registered for ONE seat — overbooking!"
    )
    r.font.name = "Consolas"
    r.font.size = Pt(10)
    p.paragraph_format.left_indent = Cm(1.0)
    p.paragraph_format.space_after = Pt(8)

    h2(doc, "4.3  Why This Happens")
    para(doc,
        "The read (Step 1) and the write (Step 4) are not performed as one indivisible "
        "(atomic) operation. The operating system scheduler can interrupt Thread 1 "
        "between the read and the write and give CPU time to Thread 2. Both threads "
        "therefore read the same stale value of available_seats = 1, both decide a "
        "seat is free, and both register — this is the classic LOST UPDATE race condition.")

    h2(doc, "4.4  Proof from Our Simulator")
    para(doc,
        "Our Race Condition Simulator runs this exact scenario with a threading.Barrier "
        "to release both threads simultaneously. Running 3 trials WITHOUT synchronization "
        "produces overbooked trials: 3 / 3, correct trials: 0 — the race condition "
        "is reproduced reliably every time.")

    # ── 5. Solution ───────────────────────────────────────────────────────
    h1(doc, "5.  Solution — Semaphore, Mutex and Monitor"); hr(doc)
    para(doc,
        "We implemented all three classic synchronization solutions. Each one prevents "
        "the race condition by ensuring that the critical section is executed by only "
        "one thread at a time, or that threads wait safely when a resource is unavailable.")

    h2(doc, "5.1  Mutex Lock  (threading.Lock)", color=C_BLUE)
    para(doc,
        "A mutex (mutual exclusion lock) is a binary lock — only one thread can hold it "
        "at a time. We placed a module-level threading.Lock() called registration_lock "
        "around the entire four-step critical section in registration.py.")
    bpara(doc,
        "Thread acquires the lock → checks seats → checks duplicates → inserts registration "
        "row → decrements seats → releases the lock. While the lock is held, every other "
        "thread that tries to register is blocked at the acquire() call and waits.",
        label="How it works")
    bpara(doc,
        "Running the Race Condition Simulator WITH mutex: overbooked trials: 0 / 3, "
        "correct trials: 3. Exactly one student wins the seat; the second receives "
        "'Course FULL — registration denied'. The seat counter never goes below zero.",
        label="Result in our system")
    bpara(doc,
        "The same mutex also wraps cancel_registration(), so a concurrent "
        "cancel + register pair cannot interleave and produce an inconsistent seat count.",
        label="Additional protection")

    h2(doc, "5.2  Semaphore  (threading.Semaphore)", color=C_GREEN)
    para(doc,
        "A counting semaphore is like a room with N chairs. At most N threads may be "
        "inside the shared resource simultaneously; every other thread waits outside "
        "until a chair becomes free. We demonstrate this in synchronization.py with "
        "a SemaphoreDemo class.")
    bpara(doc,
        "threading.Semaphore(N) is created where N is the number of allowed concurrent "
        "accesses. Each thread calls semaphore.acquire() before entering the resource "
        "and semaphore.release() on exit. If all N slots are taken, acquire() blocks "
        "the calling thread in the OS wait queue until a slot is released.",
        label="How it works")
    bpara(doc,
        "The GUI shows in real time: free slots, threads waiting, threads inside the "
        "resource and total completions. The 'threads inside' counter is provably never "
        "greater than N — the semaphore enforces this invariant automatically.",
        label="Result in our system")
    bpara(doc,
        "Semaphore vs Mutex: a mutex is a semaphore with N = 1. A counting semaphore "
        "is more general and suits situations where multiple registrars (clerks) can "
        "work in parallel, but only a limited number at once.",
        label="Key distinction")

    h2(doc, "5.3  Monitor  (threading.Condition)", color=C_PURPLE)
    para(doc,
        "A monitor is a higher-level synchronization construct that bundles together: "
        "(1) a lock, (2) the shared variables the lock protects, and (3) condition "
        "variables for safely waiting inside the lock. Python's threading.Condition "
        "provides exactly this model. We demonstrate it with CourseMonitor in monitor.py.")
    bpara(doc,
        "A thread entering the monitor acquires its lock automatically. If the course "
        "is full it calls condition.wait(), which atomically releases the lock and "
        "parks the thread in the OS wait queue — no busy spinning, no wasted CPU. "
        "When another thread cancels a registration and calls condition.notify_all(), "
        "all waiting threads are moved back to the ready queue. Each waiter re-checks "
        "the available seats condition while still holding the monitor's lock, so "
        "exactly one thread takes the freed seat and overbooking is impossible.",
        label="How it works")
    bpara(doc,
        "Demo scenario: course capacity 2, 4 student threads. Two register immediately. "
        "Threads W-3 and W-4 call condition.wait() and block. After 1.5 seconds a "
        "cancellation is sent for W-1; notify_all() fires; W-3 wakes, rechecks, "
        "registers successfully. The monitor guaranteed at most 2 registrations at all "
        "times with zero overbooking.",
        label="Result in our system")

    h2(doc, "5.4  Summary Comparison")
    simple_table(doc,
        ["Mechanism", "Type", "How It Prevents the Race", "Used In"],
        [
            ["Mutex (threading.Lock)",
             "Binary lock",
             "Only 1 thread in the critical section at a time; others blocked at acquire()",
             "registration.py — protects the 4-step registration sequence"],
            ["Semaphore (threading.Semaphore(N))",
             "Counting lock",
             "At most N threads in the resource; excess threads queue on acquire()",
             "synchronization.py — SemaphoreDemo class"],
            ["Monitor (threading.Condition)",
             "Lock + condition variable",
             "Threads wait() inside the lock when condition not met; notified by notify_all()",
             "monitor.py — CourseMonitor class"],
        ],
        hfill="1E3A5F"
    )

    out = os.path.join(BASE, "Assignment2_OS.docx")
    doc.save(out)
    print("Written:", out, f"({os.path.getsize(out)//1024} KB)")
    return out


# ════════════════════════════════════════════════════════════════════════════
#  DOCUMENT 2 — Project Report
# ════════════════════════════════════════════════════════════════════════════
def build_report():
    doc = new_doc()
    cover(doc,
          title      = "University Course Registration System",
          subtitle   = "Operating System Project Report",
          group      = GROUP,
          subject    = "Operating Systems",
          instructor = "Mam Anbreen Kausar")

    # ── 1. Introduction ───────────────────────────────────────────────────
    h1(doc, "1.  Introduction"); hr(doc)
    para(doc,
        "The University Course Registration System is a fully functional desktop "
        "application developed in Python 3 using Tkinter for the graphical interface "
        "and SQLite for persistent data storage. It allows administrators to manage "
        "students and courses, and allows students to register for courses, view their "
        "enrolled subjects and cancel registrations.")
    para(doc,
        "The project was designed as an Operating Systems course assignment. Every "
        "major OS concept — threads, race condition, mutex, semaphore, monitor and "
        "CPU scheduling — is not only explained inside the application but actually "
        "implemented and demonstrated live with real Python threads operating against "
        "a real database. The application contains 9 navigation pages, 10 Python "
        "modules, a 15-screenshot automated capture suite and a 18-scenario headless "
        "verification suite that confirms every requirement passes.")

    img(doc, "01_dashboard.png",
        "Figure 1 — Dashboard: live stat cards and recent registration activity")

    # ── 2. Main Objectives ────────────────────────────────────────────────
    h1(doc, "2.  Main Objectives"); hr(doc)
    for obj in [
        "Build a working course registration system with persistent SQLite storage that "
        "survives application restarts.",
        "Process multiple student registration requests simultaneously using real Python "
        "threads (threading.Thread).",
        "Reproduce a race condition on a shared course-seat counter and eliminate it "
        "with a mutex lock.",
        "Bound concurrent access to a shared registration resource using a counting "
        "semaphore (threading.Semaphore).",
        "Implement monitor-style blocking synchronization using threading.Condition "
        "so full-course threads wait and wake automatically on a cancellation.",
        "Simulate and compare FCFS, SJF and Round Robin CPU scheduling algorithms "
        "with Gantt charts and average waiting/turnaround time metrics.",
        "Guarantee database consistency using SQLite transactions "
        "(BEGIN IMMEDIATE … COMMIT / ROLLBACK).",
        "Verify every required behaviour with an automated, repeatable headless test "
        "suite (18 checks, 0 failures).",
    ]:
        bullet(doc, obj)

    doc.add_page_break()

    # ── 3. Features / Modules ─────────────────────────────────────────────
    h1(doc, "3.  Features / Modules"); hr(doc)
    para(doc,
        "The system is organised into the following modules. Where a module uses "
        "semaphores, CPU scheduling algorithms, threads or other OS concepts, "
        "this is explicitly noted.")

    # 3.1 Student Management
    h2(doc, "3.1  Student Management")
    para(doc,
        "Full CRUD (Create, Read, Update, Delete) for student records. Each student "
        "has a unique ID, name, email, department and semester. Deleting a student "
        "also removes all their registrations atomically in one database transaction.")
    img(doc, "02_students.png", "Figure 2 — Student Management page")

    # 3.2 Course Management
    h2(doc, "3.2  Course Management")
    para(doc,
        "Courses are managed with ID, name, instructor, credit hours and total seats. "
        "Available seats are never entered manually — they are computed from the actual "
        "count of registration rows, so they can never disagree with reality.")
    img(doc, "03_courses.png", "Figure 3 — Course Management page")

    doc.add_page_break()

    # 3.3 Course Registration + THREADS
    h2(doc, "3.3  Course Registration  [OS Concept: THREADS]", color=C_BLUE)
    para(doc,
        "Single registration: pick a student and course, press Register. The backend "
        "runs the four-step mutex-protected critical section (seat check → duplicate "
        "check → insert row → decrement seats) inside one lock and one transaction.")
    para(doc,
        "Threads Demo — OS concept demonstrated: when Run Concurrent Registrations is "
        "pressed, N real Python threads (named RegThread-1 … RegThread-N) are spawned "
        "simultaneously. They all call the same register_student() function. The dark "
        "console logs each thread's ID, student name, request, status (RUNNING / "
        "SUCCESS / REJECTED) and result message in real time as threads complete.")
    img(doc, "04_registration.png",
        "Figure 4 — Course Registration page (single registration + My Registrations)")
    img(doc, "05_registration_threads_demo.png",
        "Figure 5 — Threads Demo: 10 concurrent threads, 8 granted, 2 rejected (course full)")

    doc.add_page_break()

    # 3.4 Race Condition Simulator
    h2(doc, "3.4  Race Condition Simulator  [OS Concept: RACE CONDITION + MUTEX]",
       color=C_RED)
    para(doc,
        "Demonstrates the classic lost-update race condition and its elimination. "
        "One seat remains in the course. Two student threads are released simultaneously "
        "by a threading.Barrier. Each thread executes read → pause → write on a shared "
        "counter.")
    bpara(doc,
        "Both threads read available = 1 before either writes. Both pass the check. "
        "Both register. One decrement is lost. Result: overbooked trials: 3 / 3 shown in RED.",
        label="Without synchronization")
    bpara(doc,
        "The read-check-write sequence is wrapped in threading.Lock(). Only one thread "
        "enters the critical section. Exactly one student wins; the other is rejected. "
        "Result: correct trials: 3 / 3 shown in GREEN.",
        label="With mutex")
    img(doc, "06_race_without_sync.png",
        "Figure 6 — Race Condition WITHOUT sync: 3/3 trials overbooked (shown in red)")
    img(doc, "07_race_with_mutex.png",
        "Figure 7 — Race Condition WITH mutex: 3/3 trials correct (shown in green)")

    doc.add_page_break()

    # 3.5 Synchronization Simulator
    h2(doc, "3.5  Synchronization Simulator  [OS Concepts: SEMAPHORE + MONITOR]",
       color=C_GREEN)

    h3(doc, "A.  Semaphore (threading.Semaphore)")
    para(doc,
        "threading.Semaphore(N) allows at most N threads to access the registration "
        "resource simultaneously. Any excess thread blocks on acquire() and enters "
        "only when a thread inside calls release(). The GUI shows free slots, threads "
        "waiting, threads inside and completions in real time. The 'inside' counter "
        "never exceeds N — the semaphore enforces this automatically.")
    img(doc, "08_semaphore_demo.png",
        "Figure 8 — Semaphore Demo: 6 threads competing for 2 slots; at most 2 inside at once")

    h3(doc, "B.  Monitor (threading.Condition)")
    para(doc,
        "CourseMonitor wraps one lock + seat counter + threading.Condition. A thread "
        "finding the course full calls condition.wait() — it releases the lock and "
        "parks in the OS wait queue (blocking, not busy-spinning). A cancellation "
        "calls condition.notify_all(); a waiting thread wakes, rechecks the condition "
        "while holding the lock, and takes the freed seat. Overbooking is impossible.")
    img(doc, "09_monitor_waiting.png",
        "Figure 9 — Monitor Demo: threads W-3 and W-4 blocking on condition.wait()")
    img(doc, "10_monitor_resolved.png",
        "Figure 10 — Monitor Demo: after notify_all(), a waiting thread completes registration")

    doc.add_page_break()

    # 3.6 CPU Scheduling
    h2(doc, "3.6  CPU Scheduling Simulator  [OS Concepts: FCFS, SJF, Round Robin]",
       color=C_PURPLE)
    para(doc,
        "Accepts manual process entry (PID, arrival time, burst time) or a built-in "
        "sample set, then runs any of three scheduling algorithms and shows "
        "per-process completion time, turnaround time and waiting time, averages and "
        "a colour-coded Gantt chart on a canvas.")

    h3(doc, "FCFS — First Come First Serve")
    para(doc,
        "Non-preemptive FIFO queue. First process to arrive runs to completion. "
        "Simple but suffers the convoy effect. Sample set: Avg WT = 5.75.")
    img(doc, "11_scheduling_fcfs.png",
        "Figure 11 — FCFS: Gantt chart and per-process metrics (avg waiting time 5.75)")

    h3(doc, "SJF — Shortest Job First")
    para(doc,
        "Always picks the ready process with the smallest burst time. Optimal average "
        "waiting time among non-preemptive schedulers. Sample set: Avg WT = 5.25.")
    img(doc, "12_scheduling_sjf.png",
        "Figure 12 — SJF: lowest average waiting time of the three algorithms")

    h3(doc, "Round Robin (RR)")
    para(doc,
        "Each process gets one quantum time slice then is preempted to the back of "
        "the circular queue. Gives uniform response time. Sample set (q=2): Avg WT = 9.75.")
    img(doc, "13_scheduling_round_robin.png",
        "Figure 13 — Round Robin (q=2): preemption pattern clearly visible in Gantt chart")

    simple_table(doc,
        ["Algorithm", "Avg Waiting Time", "Avg Turnaround Time", "Best suited for"],
        [
            ["FCFS",             "5.75", "11.25",
             "Simple batch systems where order matters"],
            ["SJF",              "5.25", "10.75",
             "Minimising average waiting time (optimal non-preemptive)"],
            ["Round Robin q=2",  "9.75", "15.75",
             "Interactive systems — small, uniform response time"],
        ],
        hfill="1E3A5F"
    )

    doc.add_page_break()

    # ── 4. Output and Code Explanation ────────────────────────────────────
    h1(doc, "4.  Output and Code Explanation"); hr(doc)
    para(doc,
        "Every output shown above is produced by real Python code — no mocked data. "
        "Below is a brief explanation of the most important code modules and what "
        "each one does:")

    simple_table(doc,
        ["File", "What it does", "OS Concept"],
        [
            ["main.py",           "9-page Tkinter GUI with dark sidebar navigation",
             "Event loop, GUI thread"],
            ["database.py",       "SQLite connection (guarded by RLock), schema, seed data, "
                                  "transaction() context manager",
             "Shared resource, mutex (RLock), transactions"],
            ["student.py",        "Student model, validation, CRUD functions",
             "Database transactions"],
            ["course.py",         "Course model, CRUD, seat recomputation from real registrations",
             "Database consistency"],
            ["registration.py",   "register_student() — four-step critical section under "
                                  "threading.Lock and SQLite transaction",
             "Mutex, Critical Section, Threads"],
            ["race_condition.py", "run_race_simulation() — repeatable trials with Barrier; "
                                  "without sync (overbooking) and with Lock (correct)",
             "Race Condition, Mutex"],
            ["synchronization.py","SemaphoreDemo — Semaphore(N) with live status; "
                                  "EventLog — thread-safe producer/consumer log",
             "Semaphore, Producer-Consumer"],
            ["monitor.py",        "CourseMonitor — Condition variable; register() blocks "
                                  "on wait(); cancel() calls notify_all()",
             "Monitor, Condition Variable"],
            ["cpu_scheduling.py", "fcfs(), sjf(), round_robin() — pure functions returning "
                                  "metrics + Gantt segments",
             "CPU Scheduling"],
            ["test_core.py",      "18 automated headless scenario checks; 0 failures",
             "Verification"],
        ],
        hfill="1E3A5F"
    )

    para(doc, "Additional output screenshots:")
    img(doc, "14_os_concepts.png",
        "Figure 14 — OS Concepts page: every concept explained with project references")
    img(doc, "15_about_project.png",
        "Figure 15 — About Project page: stack summary and concept-to-file mapping")

    doc.add_page_break()

    # ── 5. Flowchart ──────────────────────────────────────────────────────
    h1(doc, "5.  Flowchart of the Project"); hr(doc)
    para(doc,
        "The flowchart below describes the complete registration flow, including "
        "the mutex-protected critical section and the conditions that lead to "
        "SUCCESS, REJECTED (full) or REJECTED (duplicate).")

    # draw flowchart with a table grid (dependency-free, no graphviz needed)
    fc_rows = [
        ("START",                          "0F172A", C_WHITE),
        ("Student selects a course",        "EFF6FF", C_DARK),
        ("Thread spawned / mutex acquired", "1E3A5F", C_WHITE),
        ("Check: available_seats > 0 ?",   "D97706", C_WHITE),
        ("YES → Check: duplicate? →",      "EFF6FF", C_DARK),
        ("NO duplicate → Insert registration row", "16A34A", C_WHITE),
        ("Decrement available_seats",       "16A34A", C_WHITE),
        ("Mutex released → SUCCESS ✓",     "16A34A", C_WHITE),
        ("NO seats → REJECTED (Course Full) ✗",    "DC2626", C_WHITE),
        ("YES duplicate → REJECTED (Duplicate) ✗", "DC2626", C_WHITE),
        ("END",                             "0F172A", C_WHITE),
    ]
    tbl = doc.add_table(rows=len(fc_rows), cols=1)
    tbl.style     = "Table Grid"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    for ri, (text, fill, fgcol) in enumerate(fc_rows):
        cell = tbl.rows[ri].cells[0]
        cell.text = ""
        p  = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r  = p.add_run(text)
        r.bold           = ri in (0, 10)
        r.font.size      = Pt(11)
        r.font.color.rgb = fgcol
        _shade(cell, fill)
        cell.width = Cm(12)

    doc.add_paragraph()
    para(doc,
        "The mutex (threading.Lock) wraps steps 3–6 above as one atomic unit. "
        "Without the mutex, two threads can both pass step 3 and both reach step 5 "
        "simultaneously — the race condition. With the mutex, only one thread executes "
        "steps 3–6 at a time; the second thread waits at the acquire() call and "
        "then correctly finds 0 seats and is rejected.")

    out = os.path.join(BASE, "Project_Report_OS.docx")
    doc.save(out)
    print("Written:", out, f"({os.path.getsize(out)//1024} KB)")
    return out


# ════════════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    a = build_assignment()
    r = build_report()
    print("\nDone.")
    print("  Assignment:", a)
    print("  Report:    ", r)
