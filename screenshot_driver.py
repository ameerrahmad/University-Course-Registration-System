"""
screenshot_driver.py
====================
Automated screenshot capture for the report.

Launches the real application, walks through every page, triggers each OS
demonstration (threads, race condition without/with mutex, semaphore,
monitor, FCFS/SJF/Round Robin) and captures the actual application window
using the Windows GDI API through ctypes — no third-party packages needed.

Output: assets/NN_name.bmp (BMP keeps the capture dependency-free; the DOCX
report embeds them directly).

Run:  python screenshot_driver.py
"""

import ctypes
import os
import struct
import sys
import time
from ctypes import wintypes

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
ASSETS = os.path.join(BASE, "assets")

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", ctypes.c_uint32), ("biWidth", ctypes.c_int32),
        ("biHeight", ctypes.c_int32), ("biPlanes", ctypes.c_uint16),
        ("biBitCount", ctypes.c_uint16), ("biCompression", ctypes.c_uint32),
        ("biSizeImage", ctypes.c_uint32), ("biXPelsPerMeter", ctypes.c_int32),
        ("biYPelsPerMeter", ctypes.c_int32), ("biClrUsed", ctypes.c_uint32),
        ("biClrImportant", ctypes.c_uint32),
    ]


class RGBQUAD(ctypes.Structure):
    _fields_ = [("rgbBlue", ctypes.c_uint8), ("rgbGreen", ctypes.c_uint8),
                ("rgbRed", ctypes.c_uint8), ("rgbReserved", ctypes.c_uint8)]


class BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", RGBQUAD * 1)]


def capture_window(hwnd, path):
    """Capture a window (even if occluded) into a 32-bit BMP file."""
    rect = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    width = rect.right - rect.left
    height = rect.bottom - rect.top
    if width < 400 or height < 300:
        raise RuntimeError(f"unexpected window rect {width}x{height}; "
                           f"window minimised or closed")

    hdc_window = user32.GetWindowDC(hwnd)
    hdc_mem = gdi32.CreateCompatibleDC(hdc_window)
    hbmp = gdi32.CreateCompatibleBitmap(hdc_window, width, height)
    gdi32.SelectObject(hdc_mem, hbmp)

    # PW_RENDERFULLCONTENT = 2 captures even occluded windows on Windows 10/11
    captured = user32.PrintWindow(hwnd, hdc_mem, 2)
    if not captured:
        gdi32.BitBlt(hdc_mem, 0, 0, width, height, hdc_window, 0, 0, 0x00CC0020)

    bmi = BITMAPINFO()
    header = bmi.bmiHeader
    header.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    header.biWidth = width
    header.biHeight = -height          # top-down rows
    header.biPlanes = 1
    header.biBitCount = 32
    header.biCompression = 0           # BI_RGB
    buffer = ctypes.create_string_buffer(width * height * 4)
    gdi32.GetDIBits(hdc_mem, hbmp, 0, height, buffer, ctypes.byref(bmi), 0)

    pixels = bytearray(buffer.raw[:width * height * 4])
    pixels[3::4] = b"\xff" * (width * height)   # opaque alpha bytes
    stride = width * 4
    rows = [bytes(pixels[(height - 1 - y) * stride:(height - y) * stride])
            for y in range(height)]              # BMP files are bottom-up
    data = b"".join(rows)

    info = struct.pack("<IiiHHIIiiII", 40, width, height, 1, 32, 0,
                       len(data), 2835, 2835, 0, 0)
    file_header = b"BM" + struct.pack("<IHHI", 14 + len(info) + len(data), 0, 0,
                                      14 + len(info))
    with open(path, "wb") as handle:
        handle.write(file_header)
        handle.write(info)
        handle.write(data)

    gdi32.DeleteObject(hbmp)
    gdi32.DeleteDC(hdc_mem)
    user32.ReleaseDC(hwnd, hdc_window)
    print("captured", os.path.basename(path), f"{width}x{height}")


def main():
    import database
    import main as app_module

    database.init_db()
    app = app_module.App()

    def pump(seconds):
        end = time.time() + seconds
        while time.time() < end:
            app.update()
            time.sleep(0.03)

    def shot(name):
        pump(0.35)
        # keep the window restored and on top before every capture
        user32.ShowWindow(hwnd, 9)          # SW_RESTORE
        user32.SetForegroundWindow(hwnd)
        pump(0.25)
        capture_window(hwnd, os.path.join(ASSETS, name))

    pump(0.8)  # let the window map on screen
    hwnd = user32.FindWindowW(None, app_module.APP_TITLE)
    if not hwnd:
        raise RuntimeError("application window not found")

    def current_page():
        return app.content.winfo_children()[0]

    def visit(nav_name, filename, wait=0.9):
        app.show_page(nav_name)
        pump(wait)
        shot(filename)

    def wait_for(flag_getter, timeout=25):
        end = time.time() + timeout
        while time.time() < end:
            app.update()
            time.sleep(0.05)
            if flag_getter():
                return True
        return False

    # 1 — dashboard
    visit("Dashboard", "01_dashboard.bmp")

    # 2 — students
    visit("Students", "02_students.bmp")

    # 3 — courses
    visit("Courses", "03_courses.bmp")

    # 4 — registration page (static state)
    visit("Course Registration", "04_registration.bmp", wait=1.1)

    # 5 — threads demo on a small-seat course
    page = current_page()
    values = list(page.demo_course_box["values"])
    index = next((i for i, v in enumerate(values) if v.startswith("CS-304")), 0)
    page.demo_course_box.current(index)
    page.thread_count.set(10)
    page.run_threads()
    wait_for(lambda: page.demo_done)
    shot("05_registration_threads_demo.bmp")

    # 6/7 — race condition without and with mutex
    visit("Race Condition Simulator", "06_race_without_sync_page.bmp")
    page = current_page()
    page.run(False)
    wait_for(lambda: page.done)
    shot("06_race_without_sync.bmp")
    page.run(True)
    wait_for(lambda: page.done)
    shot("07_race_with_mutex.bmp")

    # 8/9/10 — semaphore and monitor demos
    visit("Synchronization Simulator", "08_sync_page.bmp")
    page = current_page()
    page.run_semaphore()
    pump(1.4)                      # capture while threads are queued/inside
    shot("08_semaphore_demo.bmp")
    wait_for(lambda: page.sem_done)
    page.run_monitor()
    pump(1.2)                      # capture threads WAITING inside the monitor
    shot("09_monitor_waiting.bmp")
    wait_for(lambda: page.mon_done)
    shot("10_monitor_resolved.bmp")

    # 11/12/13 — scheduling results with Gantt charts
    visit("CPU Scheduling Simulator", "11_scheduling_page.bmp")
    page = current_page()
    page.load_sample()
    page.run("FCFS")
    pump(0.6)
    shot("11_scheduling_fcfs.bmp")
    page.run("SJF")
    pump(0.6)
    shot("12_scheduling_sjf.bmp")
    page.run("RR")
    pump(0.6)
    shot("13_scheduling_round_robin.bmp")

    # 14/15 — concepts and about
    visit("OS Concepts", "14_os_concepts.bmp")
    visit("About Project", "15_about_project.bmp")

    app.destroy()
    print("ALL SCREENSHOTS CAPTURED")


if __name__ == "__main__":
    main()
