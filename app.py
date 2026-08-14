"""Launcher for the Gesture-Based Web & Presentation Controller."""

import subprocess
import sys
import tkinter as tk
from pathlib import Path


PROJECT_FOLDER = Path(__file__).parent


def start_controller(script_name):
    """Launch the selected controller using the current Python environment."""
    print(f"Launching {script_name}...")
    subprocess.Popen([sys.executable, str(PROJECT_FOLDER / script_name)], cwd=PROJECT_FOLDER)
    window.destroy()


window = tk.Tk()
window.title("Gesture-Based Controller")
window.geometry("500x330")
window.resizable(False, False)
window.configure(bg="#151a24")

tk.Label(
    window,
    text="Gesture-Based Controller",
    font=("Segoe UI", 20, "bold"),
    fg="white",
    bg="#151a24",
).pack(pady=(38, 8))

tk.Label(
    window,
    text="What would you like to control?",
    font=("Segoe UI", 11),
    fg="#cbd5e1",
    bg="#151a24",
).pack(pady=(0, 22))

button_style = {
    "font": ("Segoe UI", 12, "bold"),
    "fg": "white",
    "width": 31,
    "height": 2,
    "bd": 0,
    "cursor": "hand2",
}

tk.Button(
    window,
    text="Control PowerPoint Slides",
    bg="#2563eb",
    activebackground="#1d4ed8",
    command=lambda: start_controller("ppt_controller.py"),
    **button_style,
).pack(pady=7)

tk.Button(
    window,
    text="Control Web Browser",
    bg="#059669",
    activebackground="#047857",
    command=lambda: start_controller("web_controller.py"),
    **button_style,
).pack(pady=7)

tk.Label(
    window,
    text="Choose one controller. Press q in its camera window to exit.",
    font=("Segoe UI", 9),
    fg="#94a3b8",
    bg="#151a24",
).pack(pady=(18, 0))

window.mainloop()
