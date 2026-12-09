"""JustFormat - Free Open source formatting and fixing tool; a cautious Windows disk and volume formatter and repair tool."""
import os
import sys
import re
import json
import math
import queue
import shutil
import tempfile
import threading
import subprocess
import datetime
import traceback
import ctypes
import webbrowser

try:
    from PIL import Image, ImageDraw
    HAS_PIL = True
except ImportError:
    HAS_PIL = False


def _get_app_dir():
    try:
        return os.path.dirname(os.path.abspath(sys.argv[0]))
    except Exception:
        return os.getcwd()


def _get_resource_path(filename):
    """Resolve bundled or same-folder resource path (supports PyInstaller _MEIPASS and script folder)."""
    candidates = []
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        candidates.append(os.path.join(meipass, filename))
    candidates.append(os.path.join(_get_app_dir(), filename))
    try:
        candidates.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), filename))
    except Exception:
        pass
    for path in candidates:
        if path and os.path.isfile(path):
            return path
    return candidates[0] if candidates else filename


def _get_default_crash_log_path():
    return os.path.join(_get_app_dir(), "crash_log.txt")


def handle_exception(exc_type, exc_value, exc_traceback):
    if issubclass(exc_type, KeyboardInterrupt):
        sys.__excepthook__(exc_type, exc_value, exc_traceback)
        return
    err_msg = "".join(traceback.format_exception(exc_type, exc_value, exc_traceback))
    try:
        with open(_get_default_crash_log_path(), "w", encoding="utf-8") as f:
            f.write(err_msg)
    except Exception:
        pass
    try:
        ctypes.windll.user32.MessageBoxW(
            0,
            f"Critical Error:\n\n{str(exc_value)}\n\nCheck crash_log.txt for details.",
            "JustFormat Crash",
            0x10
        )
    except Exception:
        pass


sys.excepthook = handle_exception

try:
    import tkinter as tk
    import tkinter.filedialog as filedialog
    import tkinter.messagebox as messagebox
    import customtkinter as ctk
except ImportError as e:
    ctypes.windll.user32.MessageBoxW(
        0,
        f"Missing required library: {e}\nRun: pip install customtkinter",
        "Dependency Error",
        0x10
    )
    sys.exit(1)

APP_NAME = "JustFormat"
APP_TITLE = "JustFormat - disk format and volume repair utility - v1.0.0- by IJUST-Apps"
SCAN_TIMEOUT = 10
QUICK_FORMAT_TIMEOUT = 90
FULL_FORMAT_TIMEOUT = 1800
REPAIR_TIMEOUT = 900
ALLOWED_FS = {"NTFS", "exFAT", "FAT32"}
PARTITION_TABLE_OPTIONS = ["Auto", "GPT (>2TB)", "GPT", "MBR"]
CLUSTER_SIZE_OPTIONS = ["Auto", "4K", "8K", "16K", "32K", "64K"]
CLUSTER_SIZE_BYTES = {
    "4K": 4096,
    "8K": 8192,
    "16K": 16384,
    "32K": 32768,
    "64K": 65536,
}

# Creative themes with Cool Gray as the default
THEMES = {
    "Cool Gray": {
        "mode": "Dark",
        "header_bg": "#181b20",
        "panel_bg": "#20242a",
        "card_bg": "#292e35",
        "log_bg": "#111318",
        "log_fg": "#f1f5f9",
        "accent": "#94a3b8",
        "accent_hover": "#64748b",
        "accent_text": "#cbd5e1",
        "on_accent": "#111318",
        "muted": "#a7b0bd",
        "info_fg": "#93c5fd",
        "repair_fg": "#facc15",
        "btn_unlock": "#16a34a",
        "btn_unlock_hover": "#15803d",
        "btn_repair": "#ca8a04",
        "btn_repair_hover": "#a16207",
        "btn_format": "#dc2626",
        "btn_format_hover": "#b91c1c",
        "btn_updates": "#2563eb",
        "btn_updates_hover": "#1d4ed8",
        "btn_contribute": "#059669",
        "btn_contribute_hover": "#047857",
        "btn_about": "#475569",
        "btn_about_hover": "#334155",
    },
    "Cool Light": {
        "mode": "Light",
        "header_bg": "#e8edf3",
        "panel_bg": "#f3f6f9",
        "card_bg": "#ffffff",
        "log_bg": "#ffffff",
        "log_fg": "#172033",
        "accent": "#64748b",
        "accent_hover": "#475569",
        "accent_text": "#334155",
        "on_accent": "#ffffff",
        "muted": "#64748b",
        "info_fg": "#2563eb",
        "repair_fg": "#a16207",
        "btn_unlock": "#16a34a",
        "btn_unlock_hover": "#15803d",
        "btn_repair": "#ca8a04",
        "btn_repair_hover": "#a16207",
        "btn_format": "#dc2626",
        "btn_format_hover": "#b91c1c",
        "btn_updates": "#2563eb",
        "btn_updates_hover": "#1d4ed8",
        "btn_contribute": "#059669",
        "btn_contribute_hover": "#047857",
        "btn_about": "#475569",
        "btn_about_hover": "#334155",
    },
    "Cyan Amber": {
        "mode": "Dark",
        "header_bg": "#18232e",
        "panel_bg": "#202d39",
        "card_bg": "#2b3a48",
        "log_bg": "#111b25",
        "log_fg": "#edf5fb",
        "accent": "#55c7db",
        "accent_hover": "#2aa9c1",
        "accent_text": "#a5eaf3",
        "on_accent": "#10212a",
        "muted": "#a9bac8",
        "info_fg": "#7dd3fc",
        "repair_fg": "#fcd34d",
        "btn_unlock": "#15803d",
        "btn_unlock_hover": "#166534",
        "btn_repair": "#a16207",
        "btn_repair_hover": "#854d0e",
        "btn_format": "#b91c1c",
        "btn_format_hover": "#991b1b",
        "btn_updates": "#2563eb",
        "btn_updates_hover": "#1d4ed8",
        "btn_contribute": "#059669",
        "btn_contribute_hover": "#047857",
        "btn_about": "#475569",
        "btn_about_hover": "#334155",
    },
    "Clean Light": {
        "mode": "Light",
        "header_bg": "#e2e8f0",
        "panel_bg": "#f8fafc",
        "card_bg": "#ffffff",
        "log_bg": "#ffffff",
        "log_fg": "#0f172a",
        "accent": "#0284c7",
        "accent_hover": "#0369a1",
        "accent_text": "#0369a1",
        "on_accent": "#ffffff",
        "muted": "#475569",
        "info_fg": "#0369a1",
        "repair_fg": "#b45309",
        "btn_unlock": "#0f766e",
        "btn_unlock_hover": "#115e59",
        "btn_repair": "#d97706",
        "btn_repair_hover": "#b45309",
        "btn_format": "#dc2626",
        "btn_format_hover": "#b91c1c",
        "btn_updates": "#2563eb",
        "btn_updates_hover": "#1d4ed8",
        "btn_contribute": "#16a34a",
        "btn_contribute_hover": "#15803d",
        "btn_about": "#334155",
        "btn_about_hover": "#1e293b",
    },
    "Dark Yellow": {
        "mode": "Dark",
        "header_bg": "#0b0e14",
        "panel_bg": "#151922",
        "card_bg": "#1e2430",
        "log_bg": "#0b0e14",
        "log_fg": "#f8fafc",
        "accent": "#eab308",
        "accent_hover": "#ca8a04",
        "accent_text": "#facc15",
        "on_accent": "#0b0e14",
        "muted": "#9ca3af",
        "info_fg": "#fde047",
        "repair_fg": "#facc15",
        "btn_unlock": "#00aa22",
        "btn_unlock_hover": "#008930",
        "btn_repair": "#c2b500",
        "btn_repair_hover": "#fcce01",
        "btn_format": "#dc2626",
        "btn_format_hover": "#b91c1c",
        "btn_updates": "#2563eb",
        "btn_updates_hover": "#1d4ed8",
        "btn_contribute": "#16a34a",
        "btn_contribute_hover": "#15803d",
        "btn_about": "#374151",
        "btn_about_hover": "#1f2937",
    },
    "Cyber Crimson": {
        "mode": "Dark",
        "header_bg": "#120c10",
        "panel_bg": "#1c1318",
        "card_bg": "#281b22",
        "log_bg": "#120c10",
        "log_fg": "#fdf2f4",
        "accent": "#f43f5e",
        "accent_hover": "#e11d48",
        "accent_text": "#fb7185",
        "on_accent": "#120c10",
        "muted": "#a8a29e",
        "info_fg": "#fda4af",
        "repair_fg": "#fbbf24",
        "btn_unlock": "#0284c7",
        "btn_unlock_hover": "#0369a1",
        "btn_repair": "#c2410c",
        "btn_repair_hover": "#9a3412",
        "btn_format": "#be123c",
        "btn_format_hover": "#9f1239",
        "btn_updates": "#7c3aed",
        "btn_updates_hover": "#6d28d9",
        "btn_contribute": "#059669",
        "btn_contribute_hover": "#047857",
        "btn_about": "#3f3f46",
        "btn_about_hover": "#27272a",
    },
    "Midnight Mint": {
        "mode": "Dark",
        "header_bg": "#081210",
        "panel_bg": "#101e1b",
        "card_bg": "#172b26",
        "log_bg": "#081210",
        "log_fg": "#ecfdf5",
        "accent": "#14b8a6",
        "accent_hover": "#0d9488",
        "accent_text": "#2dd4bf",
        "on_accent": "#081210",
        "muted": "#94a3b8",
        "info_fg": "#5eead4",
        "repair_fg": "#facc15",
        "btn_unlock": "#0284c7",
        "btn_unlock_hover": "#0369a1",
        "btn_repair": "#d97706",
        "btn_repair_hover": "#b45309",
        "btn_format": "#e11d48",
        "btn_format_hover": "#be123c",
        "btn_updates": "#3b82f6",
        "btn_updates_hover": "#2563eb",
        "btn_contribute": "#10b981",
        "btn_contribute_hover": "#059669",
        "btn_about": "#334155",
        "btn_about_hover": "#1e293b",
    },
    "Royal Violet": {
        "mode": "Dark",
        "header_bg": "#100d1a",
        "panel_bg": "#191528",
        "card_bg": "#241e38",
        "log_bg": "#100d1a",
        "log_fg": "#f5f3ff",
        "accent": "#a855f7",
        "accent_hover": "#9333ea",
        "accent_text": "#c084fc",
        "on_accent": "#100d1a",
        "muted": "#a1a1aa",
        "info_fg": "#d8b4fe",
        "repair_fg": "#facc15",
        "btn_unlock": "#0d9488",
        "btn_unlock_hover": "#0f766e",
        "btn_repair": "#d97706",
        "btn_repair_hover": "#b45309",
        "btn_format": "#dc2626",
        "btn_format_hover": "#b91c1c",
        "btn_updates": "#6366f1",
        "btn_updates_hover": "#4f46e5",
        "btn_contribute": "#16a34a",
        "btn_contribute_hover": "#15803d",
        "btn_about": "#3f3f46",
        "btn_about_hover": "#27272a",
    },
    "Warm Paper": {
        "mode": "Light",
        "header_bg": "#e7e1d5",
        "panel_bg": "#f5f1e8",
        "card_bg": "#fffdf8",
        "log_bg": "#fffdf8",
        "log_fg": "#1c1917",
        "accent": "#b45309",
        "accent_hover": "#92400e",
        "accent_text": "#92400e",
        "on_accent": "#ffffff",
        "muted": "#57534e",
        "info_fg": "#92400e",
        "repair_fg": "#b45309",
        "btn_unlock": "#0f766e",
        "btn_unlock_hover": "#115e59",
        "btn_repair": "#b45309",
        "btn_repair_hover": "#92400e",
        "btn_format": "#b91c1c",
        "btn_format_hover": "#991b1b",
        "btn_updates": "#1d4ed8",
        "btn_updates_hover": "#1e40af",
        "btn_contribute": "#15803d",
        "btn_contribute_hover": "#166534",
        "btn_about": "#44403c",
        "btn_about_hover": "#292524",
    },
}

DEFAULT_THEME_NAME = "Cool Gray"


def _get_config_path():
    base = os.environ.get("APPDATA") or _get_app_dir()
    return os.path.join(base, "JustFormatOrFix", "prefs.json")


def _load_saved_theme():
    try:
        path = _get_config_path()
        if os.path.isfile(path):
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            theme = data.get("default_theme")
            if theme == "Black & Gold":
                theme = "Dark Yellow"
            if theme in THEMES:
                return theme
    except Exception:
        pass
    return DEFAULT_THEME_NAME


def _load_saved_preferences():
    try:
        path = _get_config_path()
        if os.path.isfile(path):
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                return data
    except Exception:
        pass
    return {}


def _save_preferences(updates):
    try:
        path = _get_config_path()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        data = _load_saved_preferences()
        data.update(updates)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        return True
    except Exception:
        return False


def _launch_command():
    if getattr(sys, "frozen", False):
        command = [sys.executable]
    else:
        command = [sys.executable, os.path.abspath(sys.argv[0])]
    return subprocess.list2cmdline(command)


def _set_startup_with_windows(enabled):
    import winreg

    run_key = r"Software\Microsoft\Windows\CurrentVersion\Run"
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, run_key, 0, winreg.KEY_SET_VALUE) as key:
        if enabled:
            winreg.SetValueEx(key, "JustFormatOrFix", 0, winreg.REG_SZ, _launch_command())
        else:
            try:
                winreg.DeleteValue(key, "JustFormatOrFix")
            except FileNotFoundError:
                pass


def _set_drive_context_menu(enabled):
    import winreg

    item_key = r"Software\Classes\Drive\shell\FormatORfixByJustFormat"
    command_key = item_key + r"\command"
    if enabled:
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, item_key, 0, winreg.KEY_SET_VALUE) as key:
            winreg.SetValueEx(key, None, 0, winreg.REG_SZ, "FormatORfix by JustFormat")
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, command_key, 0, winreg.KEY_SET_VALUE) as key:
            winreg.SetValueEx(key, None, 0, winreg.REG_SZ, _launch_command() + ' "%1"')
    else:
        try:
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, command_key)
        except FileNotFoundError:
            pass
        try:
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, item_key)
        except FileNotFoundError:
            pass


def _save_default_theme(theme_name):
    if theme_name not in THEMES:
        return False
    try:
        path = _get_config_path()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        data = {}
        if os.path.isfile(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                if isinstance(loaded, dict):
                    data = loaded
            except Exception:
                data = {}
        data["default_theme"] = theme_name
        data["theme"] = theme_name
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        return True
    except Exception:
        return False


def is_admin():
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def relaunch_as_admin():
    if os.name != "nt" or is_admin():
        return True
    try:
        if getattr(sys, "frozen", False):
            executable = sys.executable
            args = subprocess.list2cmdline(sys.argv[1:])
        else:
            executable = sys.executable
            script = os.path.abspath(sys.argv[0])
            args = subprocess.list2cmdline([script] + sys.argv[1:])
        result = ctypes.windll.shell32.ShellExecuteW(None, "runas", executable, args, None, 1)
        return int(result) > 32
    except Exception:
        return False


def hidden_startupinfo():
    if os.name != "nt":
        return None
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    return si


def run_isolated(command, timeout, input_text=None):
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
    proc = subprocess.Popen(
        command,
        stdin=subprocess.PIPE if input_text is not None else subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        startupinfo=hidden_startupinfo(),
        creationflags=flags
    )
    try:
        out, err = proc.communicate(input=input_text, timeout=timeout)
        return proc.returncode, out, err
    except subprocess.TimeoutExpired:
        if os.name == "nt":
            try:
                subprocess.run(
                    ["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=3,
                    creationflags=flags
                )
            except Exception:
                pass
        try:
            proc.kill()
        except Exception:
            pass
        try:
            proc.communicate(timeout=2)
        except Exception:
            pass
        raise TimeoutError(f"Command exceeded {timeout} seconds")


def _draw_icon_on_canvas(canvas, icon_name, fg_hex, size):
    """Draw actual vector-style icon symbols (heart, gear, scan lens, lock, wrench, warning, clear X, save/export)."""
    w = h = float(size)
    cx, cy = w * 0.5, h * 0.5
    stroke = max(1.6, size * 0.11)

    if icon_name == "heart":
        r = size * 0.21
        left_cx = cx - r * 0.85
        right_cx = cx + r * 0.85
        top_cy = cy - r * 0.35
        canvas.create_oval(left_cx - r, top_cy - r, left_cx + r, top_cy + r, fill=fg_hex, outline="")
        canvas.create_oval(right_cx - r, top_cy - r, right_cx + r, top_cy + r, fill=fg_hex, outline="")
        canvas.create_polygon(
            left_cx - r * 0.92, top_cy + r * 0.25,
            right_cx + r * 0.92, top_cy + r * 0.25,
            cx, cy + size * 0.36,
            fill=fg_hex, outline=""
        )

    elif icon_name == "gear":
        outer_r = size * 0.31
        hole_r = size * 0.10
        tooth_w = max(2.2, size * 0.11)
        tooth_len = size * 0.11
        for i in range(6):
            ang = i * (math.pi / 3.0)
            tx = cx + math.cos(ang) * (outer_r + tooth_len * 0.35)
            ty = cy + math.sin(ang) * (outer_r + tooth_len * 0.35)
            canvas.create_oval(
                tx - tooth_w * 0.55, ty - tooth_w * 0.55,
                tx + tooth_w * 0.55, ty + tooth_w * 0.55,
                fill=fg_hex, outline=""
            )
        canvas.create_oval(
            cx - outer_r, cy - outer_r, cx + outer_r, cy + outer_r,
            outline=fg_hex, width=max(2.0, stroke * 1.15)
        )
        canvas.create_oval(
            cx - hole_r, cy - hole_r, cx + hole_r, cy + hole_r,
            fill=fg_hex, outline=""
        )

    elif icon_name == "scan":
        r = size * 0.23
        lcx, lcy = cx - size * 0.06, cy - size * 0.06
        canvas.create_oval(
            lcx - r, lcy - r, lcx + r, lcy + r,
            outline=fg_hex, width=max(1.8, stroke)
        )
        hx1 = lcx + r * 0.72
        hy1 = lcy + r * 0.72
        hx2 = cx + size * 0.36
        hy2 = cy + size * 0.36
        canvas.create_line(hx1, hy1, hx2, hy2, fill=fg_hex, width=max(2.0, stroke * 1.25), capstyle="round")

    elif icon_name == "unlock":
        bx1, by1 = cx - size * 0.24, cy - size * 0.02
        bx2, by2 = cx + size * 0.24, cy + size * 0.36
        canvas.create_rectangle(bx1, by1, bx2, by2, fill=fg_hex, outline="")
        sr = size * 0.16
        canvas.create_arc(
            cx - sr, cy - size * 0.34, cx + sr, cy + size * 0.02,
            start=15, extent=150, style="arc", outline=fg_hex, width=max(1.8, stroke)
        )
        canvas.create_oval(cx - 1.5, cy + size * 0.10, cx + 1.5, cy + size * 0.22, fill="#ffffff", outline="")

    elif icon_name == "repair":
        canvas.create_line(
            cx - size * 0.28, cy + size * 0.28,
            cx + size * 0.24, cy - size * 0.24,
            fill=fg_hex, width=max(2.2, stroke * 1.2), capstyle="round"
        )
        canvas.create_oval(
            cx + size * 0.10, cy - size * 0.36,
            cx + size * 0.36, cy - size * 0.10,
            outline=fg_hex, width=max(1.8, stroke)
        )
        canvas.create_oval(
            cx - size * 0.36, cy + size * 0.10,
            cx - size * 0.10, cy + size * 0.36,
            outline=fg_hex, width=max(1.8, stroke)
        )

    elif icon_name == "format":
        canvas.create_polygon(
            cx, cy - size * 0.36,
            cx - size * 0.36, cy + size * 0.32,
            cx + size * 0.36, cy + size * 0.32,
            outline=fg_hex, fill="", width=max(1.8, stroke)
        )
        canvas.create_line(
            cx, cy - size * 0.12, cx, cy + size * 0.10,
            fill=fg_hex, width=max(2.0, stroke), capstyle="round"
        )
        canvas.create_oval(
            cx - 1.5, cy + size * 0.16, cx + 1.5, cy + size * 0.24,
            fill=fg_hex, outline=""
        )

    elif icon_name == "info":
        r = size * 0.34
        canvas.create_oval(cx - r, cy - r, cx + r, cy + r, outline=fg_hex, width=max(1.8, stroke))
        canvas.create_oval(cx - 1.5, cy - size * 0.18, cx + 1.5, cy - size * 0.08, fill=fg_hex, outline="")
        canvas.create_line(cx, cy - size * 0.01, cx, cy + size * 0.20, fill=fg_hex, width=max(2.0, stroke), capstyle="round")

    elif icon_name == "clear":
        pad = size * 0.25
        canvas.create_line(pad, pad, w - pad, h - pad, fill=fg_hex, width=max(2.0, stroke * 1.15), capstyle="round")
        canvas.create_line(w - pad, pad, pad, h - pad, fill=fg_hex, width=max(2.0, stroke * 1.15), capstyle="round")

    elif icon_name == "save":
        canvas.create_line(cx, cy - size * 0.32, cx, cy + size * 0.10, fill=fg_hex, width=max(2.0, stroke), capstyle="round")
        canvas.create_line(cx - size * 0.14, cy - size * 0.04, cx, cy + size * 0.12, fill=fg_hex, width=max(2.0, stroke), capstyle="round")
        canvas.create_line(cx + size * 0.14, cy - size * 0.04, cx, cy + size * 0.12, fill=fg_hex, width=max(2.0, stroke), capstyle="round")
        canvas.create_line(cx - size * 0.28, cy + size * 0.26, cx + size * 0.28, cy + size * 0.26, fill=fg_hex, width=max(2.0, stroke), capstyle="round")

    elif icon_name == "export":
        canvas.create_rectangle(
            cx - size * 0.26, cy - size * 0.14, cx + size * 0.26, cy + size * 0.32,
            outline=fg_hex, width=max(1.8, stroke)
        )
        canvas.create_line(cx, cy + size * 0.14, cx, cy - size * 0.34, fill=fg_hex, width=max(2.0, stroke), capstyle="round")
        canvas.create_line(cx - size * 0.13, cy - size * 0.20, cx, cy - size * 0.35, fill=fg_hex, width=max(2.0, stroke), capstyle="round")
        canvas.create_line(cx + size * 0.13, cy - size * 0.20, cx, cy - size * 0.35, fill=fg_hex, width=max(2.0, stroke), capstyle="round")


def _build_icon_image(root_widget, icon_name, fg_hex, disp_size=18):
    """Build a CTkImage (preferred) or tk.PhotoImage with actual icon symbols, never raw text."""
    scale = 2
    render_px = disp_size * scale

    if HAS_PIL:
        pil_img = Image.new("RGBA", (render_px, render_px), (0, 0, 0, 0))
        draw = ImageDraw.Draw(pil_img)
        w = h = float(render_px)
        cx, cy = w * 0.5, h * 0.5
        stroke = max(3, int(round(render_px * 0.11)))

        if icon_name == "heart":
            r = render_px * 0.21
            lx, rx = cx - r * 0.85, cx + r * 0.85
            ty = cy - r * 0.35
            draw.ellipse([lx - r, ty - r, lx + r, ty + r], fill=fg_hex)
            draw.ellipse([rx - r, ty - r, rx + r, ty + r], fill=fg_hex)
            draw.polygon([
                (lx - r * 0.92, ty + r * 0.25),
                (rx + r * 0.92, ty + r * 0.25),
                (cx, cy + render_px * 0.36)
            ], fill=fg_hex)

        elif icon_name == "gear":
            outer_r = render_px * 0.30
            tooth_r = render_px * 0.065
            hole_r = render_px * 0.10
            for i in range(6):
                ang = i * (math.pi / 3.0)
                tx = cx + math.cos(ang) * (outer_r + tooth_r * 0.5)
                ty = cy + math.sin(ang) * (outer_r + tooth_r * 0.5)
                draw.ellipse([tx - tooth_r, ty - tooth_r, tx + tooth_r, ty + tooth_r], fill=fg_hex)
            draw.ellipse([cx - outer_r, cy - outer_r, cx + outer_r, cy + outer_r], outline=fg_hex, width=stroke + 1)
            draw.ellipse([cx - hole_r, cy - hole_r, cx + hole_r, cy + hole_r], fill=fg_hex)

        elif icon_name == "scan":
            r = render_px * 0.23
            lcx, lcy = cx - render_px * 0.06, cy - render_px * 0.06
            draw.ellipse([lcx - r, lcy - r, lcx + r, lcy + r], outline=fg_hex, width=stroke)
            hx1, hy1 = lcx + r * 0.72, lcy + r * 0.72
            hx2, hy2 = cx + render_px * 0.36, cy + render_px * 0.36
            draw.line([hx1, hy1, hx2, hy2], fill=fg_hex, width=stroke + 1)

        elif icon_name == "unlock":
            bx1, by1 = cx - render_px * 0.24, cy - render_px * 0.02
            bx2, by2 = cx + render_px * 0.24, cy + render_px * 0.36
            draw.rectangle([bx1, by1, bx2, by2], fill=fg_hex)
            sr = render_px * 0.16
            draw.arc([cx - sr, cy - render_px * 0.34, cx + sr, cy + render_px * 0.02], start=15, end=165, fill=fg_hex, width=stroke)

        elif icon_name == "repair":
            draw.line([cx - render_px * 0.26, cy + render_px * 0.26, cx + render_px * 0.24, cy - render_px * 0.24], fill=fg_hex, width=stroke + 1)
            draw.ellipse([cx + render_px * 0.10, cy - render_px * 0.36, cx + render_px * 0.36, cy - render_px * 0.10], outline=fg_hex, width=stroke)
            draw.ellipse([cx - render_px * 0.36, cy + render_px * 0.10, cx - render_px * 0.10, cy + render_px * 0.36], outline=fg_hex, width=stroke)

        elif icon_name == "format":
            draw.polygon([
                (cx, cy - render_px * 0.36),
                (cx - render_px * 0.36, cy + render_px * 0.32),
                (cx + render_px * 0.36, cy + render_px * 0.32)
            ], outline=fg_hex, fill=None)
            draw.line([cx, cy - render_px * 0.10, cx, cy + render_px * 0.10], fill=fg_hex, width=stroke)
            draw.ellipse([cx - 3, cy + render_px * 0.16, cx + 3, cy + render_px * 0.24], fill=fg_hex)

        elif icon_name == "info":
            r = render_px * 0.34
            draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=fg_hex, width=stroke)
            draw.ellipse([cx - 3, cy - render_px * 0.20, cx + 3, cy - render_px * 0.10], fill=fg_hex)
            draw.line([cx, cy - render_px * 0.01, cx, cy + render_px * 0.22], fill=fg_hex, width=stroke)

        elif icon_name == "clear":
            pad = render_px * 0.25
            draw.line([pad, pad, w - pad, h - pad], fill=fg_hex, width=stroke + 1)
            draw.line([w - pad, pad, pad, h - pad], fill=fg_hex, width=stroke + 1)

        elif icon_name == "save":
            draw.line([cx, cy - render_px * 0.32, cx, cy + render_px * 0.10], fill=fg_hex, width=stroke)
            draw.line([cx - render_px * 0.14, cy - render_px * 0.04, cx, cy + render_px * 0.12], fill=fg_hex, width=stroke)
            draw.line([cx + render_px * 0.14, cy - render_px * 0.04, cx, cy + render_px * 0.12], fill=fg_hex, width=stroke)
            draw.line([cx - render_px * 0.28, cy + render_px * 0.26, cx + render_px * 0.28, cy + render_px * 0.26], fill=fg_hex, width=stroke)

        elif icon_name == "export":
            draw.rectangle([cx - render_px * 0.26, cy - render_px * 0.14, cx + render_px * 0.26, cy + render_px * 0.32], outline=fg_hex, width=stroke)
            draw.line([cx, cy + render_px * 0.14, cx, cy - render_px * 0.34], fill=fg_hex, width=stroke)
            draw.line([cx - render_px * 0.13, cy - render_px * 0.20, cx, cy - render_px * 0.35], fill=fg_hex, width=stroke)
            draw.line([cx + render_px * 0.13, cy - render_px * 0.20, cx, cy - render_px * 0.35], fill=fg_hex, width=stroke)

        smooth = pil_img.resize((disp_size, disp_size), Image.Resampling.LANCZOS)
        return ctk.CTkImage(light_image=smooth, dark_image=smooth, size=(disp_size, disp_size))

    c = tk.Canvas(root_widget, width=disp_size, height=disp_size, highlightthickness=0, bd=0, bg="#ffffff")
    _draw_icon_on_canvas(c, icon_name, fg_hex, disp_size)
    ps_data = c.postscript(colormode="color")
    c.destroy()
    photo = tk.PhotoImage(data=ps_data.encode("utf-8"))
    return ctk.CTkImage(light_image=photo, dark_image=photo, size=(disp_size, disp_size))


class JustFormatApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("1380x960")
        self.minsize(1180, 820)

        self.saved_default_theme = _load_saved_theme()
        self.saved_preferences = _load_saved_preferences()
        selected_theme = self.saved_preferences.get("theme")
        if selected_theme not in THEMES:
            selected_theme = self.saved_default_theme
        self.active_theme = selected_theme
        try:
            self.opacity_value = max(0.45, min(1.0, float(self.saved_preferences.get("opacity", 1.0))))
        except (TypeError, ValueError):
            self.opacity_value = 1.0
        self.always_on_top = self.saved_preferences.get("always_on_top") is True
        self.startup_with_windows = self.saved_preferences.get("startup_with_windows") is True
        self.drive_context_menu = self.saved_preferences.get("drive_context_menu") is True
        self.requested_target = self._get_requested_volume(sys.argv[1:])
        self.settings_dialog = None
        ctk.set_appearance_mode(THEMES[self.active_theme]["mode"])
        ctk.set_default_color_theme("dark-blue")

        self.font_title = ctk.CTkFont(size=16, weight="bold")
        self.font_header = ctk.CTkFont(size=13, weight="bold")
        self.font_bold = ctk.CTkFont(size=11, weight="bold")
        self.font_normal = ctk.CTkFont(size=12)
        self.font_small = ctk.CTkFont(size=10)
        self.font_console = ctk.CTkFont(family="Consolas", size=11)

        self._btn_icons = {}
        self._window_icon_path = None
        self.events = queue.Queue()
        self.drives_map = {}
        self.scan_running = False
        self.format_running = False
        self.unlock_running = False
        self.repair_running = False
        self.last_unlock_result = None
        self.closing = False
        self._auto_scan_job = None

        self._build_ui()
        self._prepare_just_format_layout()
        self.on_mode_switched(log_change=False)
        self._apply_theme(self.active_theme)
        self.attributes("-alpha", self.opacity_value)
        self.attributes("-topmost", self.always_on_top)
        if self.requested_target:
            self.after(250, self.scan_drives)
        self._apply_window_icon()
        self.after(150, self._apply_window_icon)
        self.after(450, self._apply_window_icon)
        self._poll_events()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        icon_status = self._window_icon_path if (self._window_icon_path and os.path.isfile(self._window_icon_path)) else "not found (place icon.ico in app folder)"
        self.log(
            f"Startup theme: '{self.active_theme}' (saved default: '{self.saved_default_theme}'). "
            f"Window icon: {icon_status}. Crash log: crash_log.txt in app folder."
        )

    @staticmethod
    def _get_requested_volume(arguments):
        for argument in arguments:
            if re.fullmatch(r"[A-Za-z]:\\?", argument):
                return argument[0].upper()
        return None

    def _apply_window_icon(self):
        """Apply icon.ico from the same folder (or _MEIPASS) to the main window & taskbar."""
        if self.closing:
            return
        icon_path = _get_resource_path("icon.ico")
        self._window_icon_path = icon_path
        if not icon_path or not os.path.isfile(icon_path):
            return
        try:
            self.iconbitmap(icon_path)
        except Exception:
            pass
        try:
            self.wm_iconbitmap(icon_path)
        except Exception:
            pass
        if os.name == "nt":
            try:
                hwnd = int(self.winfo_id())
                user32 = ctypes.windll.user32
                GA_ROOT = 2
                root_hwnd = user32.GetAncestor(hwnd, GA_ROOT) or hwnd
                IMAGE_ICON = 1
                LR_LOADFROMFILE = 0x0010
                WM_SETICON = 0x0080
                ICON_SMALL = 0
                ICON_BIG = 1
                hicon_big = user32.LoadImageW(None, icon_path, IMAGE_ICON, 48, 48, LR_LOADFROMFILE)
                hicon_small = user32.LoadImageW(None, icon_path, IMAGE_ICON, 16, 16, LR_LOADFROMFILE)
                if hicon_big:
                    user32.SendMessageW(root_hwnd, WM_SETICON, ICON_BIG, hicon_big)
                if hicon_small:
                    user32.SendMessageW(root_hwnd, WM_SETICON, ICON_SMALL, hicon_small)
            except Exception:
                pass

    def _busy(self):
        return (
            self.scan_running
            or self.format_running
            or self.unlock_running
            or self.repair_running
        )

    def _set_controls_state(self, state):
        self.just_format_mode_checkbox.configure(state=state)
        self.scan_btn.configure(state=state)
        self.unlock_btn.configure(state=state)
        self.repair_btn.configure(state=state)
        self.format_btn.configure(state=state)
        self.partition_checkbox.configure(state=state)
        self.auto_scan_checkbox.configure(state=state)
        self.drive_menu.configure(state=state)
        self.fs_menu.configure(state=state)
        self.fs_help_btn.configure(state=state)
        self.part_help_btn.configure(state=state)
        self.cluster_menu.configure(state=state)
        self.cluster_help_btn.configure(state=state)
        self.label_entry.configure(state=state)
        self.quick_checkbox.configure(state=state)
        self.clear_log_btn.configure(state=state)
        self.save_log_btn.configure(state=state)
        self.export_crash_btn.configure(state=state)
        if state == "disabled":
            self.clean_checkbox.configure(state="disabled")
            self.part_table_menu.configure(state="disabled")
        else:
            if self.partition_mode_var.get():
                self.clean_checkbox.configure(state="disabled")
                self.part_table_menu.configure(state="disabled")
            else:
                self.clean_checkbox.configure(state="normal")
                self.part_table_menu.configure(state="normal" if self.clean_var.get() else "disabled")

    def _set_button_icon(self, button, key, icon_name, fg_hex, disp_size=18):
        img = _build_icon_image(self, icon_name, fg_hex, disp_size=disp_size)
        self._btn_icons[key] = img
        button.configure(image=img, compound="left")

    def _resolve_partition_style(self, size_bytes):
        choice = self.part_table_var.get()
        size_gb = (size_bytes or 0) / (1024 ** 3)
        if choice == "Auto":
            return "gpt" if size_gb > 2048 else "mbr"
        if choice == "GPT (>2TB)":
            return "gpt" if size_gb > 2048 else "mbr"
        if choice == "GPT":
            return "gpt"
        if choice == "MBR":
            return "mbr"
        return "gpt" if size_gb > 2048 else "mbr"

    def show_partition_table_help(self):
        summary = (
            "Partition Table Options Summary\n"
            "-------------------------------\n"
            "• Auto (Recommended): Automatically chooses GPT for disks larger than 2 TB (>2,048 GB) "
            "and MBR for disks 2 TB or smaller, balancing modern capacity with broad compatibility.\n"
            "• GPT (>2TB): Uses GPT when disk size exceeds 2 TB; otherwise uses MBR.\n"
            "• GPT (GUID Partition Table): Modern layout supporting large drives (>2 TB), "
            "many partitions, and UEFI systems. Legacy BIOS-only tools may not boot from it.\n"
            "• MBR (Master Boot Record): Classic layout widely supported on older systems, TVs, car stereos, "
            "and bootable media, but limited to 2 TB addressable space and 4 primary partitions.\n\n"
            "Note: Changing the partition table only applies when wiping and rebuilding a whole disk."
        )
        messagebox.showinfo("What Is Partition Table?", summary)

    def show_file_system_help(self):
        summary = (
            "File System Options Summary\n"
            "---------------------------\n"
            "• NTFS: Default Windows file system. Supports very large files and volumes, file permissions, "
            "compression, and journaling for crash recovery. Best for internal/external Windows drives.\n"
            "• exFAT: Built for USB flash drives, SD cards, and external storage shared across Windows, "
            "macOS, and newer devices. Supports files larger than 4 GB without FAT32 limits.\n"
            "• FAT32: Legacy format with wide compatibility on older devices, media players, and embedded "
            "gear, but caps individual files at 4 GB and has smaller native volume size limits."
        )
        messagebox.showinfo("What Is File System?", summary)

    def show_cluster_size_help(self):
        summary = (
            "Cluster Size (Allocation Unit Size) Summary\n"
            "-------------------------------------------\n"
            "• Auto: Lets Windows pick the best cluster size based on drive size and file system.\n"
            "• 4K (4,096 bytes): Standard default; saves space on many small files, ideal for OS/general use.\n"
            "• 8K / 16K: Balanced middle ground for mixed everyday files and documents.\n"
            "• 32K / 64K: Faster sequential reads/writes for large media/backups, but wastes more slack space on many tiny files.\n\n"
            "Note: Very small clusters on huge volumes can hit FAT32/NTFS limits, and changing cluster size only applies when formatting."
        )
        messagebox.showinfo("What Is Cluster Size?", summary)

    # Failed-recovery popup
    def show_failed_tool_message(self):
        cfg = THEMES.get(self.active_theme, THEMES[DEFAULT_THEME_NAME])
        dialog = ctk.CTkToplevel(self)
        dialog.title("It might be time to move on—I've been there too")
        dialog.geometry("650x390")
        dialog.minsize(560, 350)
        dialog.resizable(False, False)
        dialog.configure(fg_color=cfg["panel_bg"])
        dialog.transient(self)
        dialog.grab_set()
        dialog.focus()

        accent_bar = ctk.CTkFrame(dialog, height=8, fg_color="#dc2626", corner_radius=0)
        accent_bar.pack(fill="x")

        content = ctk.CTkFrame(dialog, fg_color=cfg["panel_bg"], corner_radius=0)
        content.pack(fill="both", expand=True, padx=24, pady=(18, 20))

        ctk.CTkLabel(
            content,
            text="It might be time to move on—I've been there too",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color="#5fe71b"
        ).pack(anchor="w")

        message = (
            "If you tested more than one tool to fix it and went to a a pro-repair shop and all failed.. this drive is broken "
            "beyond recovery, and pushing it further will only cost you more time and stress. "
            "Accept that it has failed, let it go cleanly, and move on. 🌱"

            
        )
            
        message_box = ctk.CTkTextbox(
            content,
            height=170,
            wrap="word",
            font=ctk.CTkFont(family="Segoe UI", size=17),
            fg_color=cfg["log_bg"],
            text_color=cfg["log_fg"],
            border_width=1,
            border_color=cfg["card_bg"]
        )
        message_box.pack(fill="both", expand=True, pady=(14, 18))
        message_box.insert("1.0", message)
        message_box.configure(state="disabled")

        # Popup actions
        actions = ctk.CTkFrame(content, fg_color="transparent")
        actions.pack(fill="x")

        ctk.CTkButton(
            actions,
            text="ok i will move on this drive",
            width=265,
            height=40,
            font=self.font_bold,
            fg_color="#16a34a",
            hover_color="#15803d",
            text_color="#ffffff",
            command=dialog.destroy
        ).pack(side="left", expand=True, fill="x", padx=(0, 6))

        ctk.CTkButton(
            actions,
            text="I will keep wasting time on This drive",
            width=265,
            height=40,
            font=self.font_bold,
            fg_color="#dc2626",
            hover_color="#b91c1c",
            text_color="#ffffff",
            command=dialog.destroy
        ).pack(side="left", expand=True, fill="x", padx=(6, 0))

        dialog.bind("<Escape>", lambda _event: dialog.destroy())

    def _confirm_task_action(self, title, task_label, target_desc, details, destructive=False):
        lines = [
            f"Task: {task_label}",
            f"Target: {target_desc}",
        ]
        for k, v in details:
            lines.append(f"{k}: {v}")
        if destructive:
            lines.append("")
            lines.append("WARNING: This action can permanently erase data or alter disk layout.")
        lines.append("")
        lines.append(f"Do you want to proceed with '{task_label}'?")
        return messagebox.askyesno(
            title,
            "\n".join(lines),
            icon="warning" if destructive else "question"
        )

    def _build_ui(self):
        self.header = ctk.CTkFrame(self, corner_radius=0, height=64)
        self.header.pack(side="top", fill="x")

        self.title_label = ctk.CTkLabel(
            self.header,
            text=APP_NAME,
            font=self.font_title,
        )
        self.title_label.pack(side="left", padx=18, pady=14)

        self.just_format_mode_var = ctk.BooleanVar(value=False)
        self.just_format_mode_checkbox = ctk.CTkCheckBox(
            self.header,
            text="JustFormat Mode",
            variable=self.just_format_mode_var,
            font=self.font_bold,
            command=self.on_just_format_mode_toggled,
        )
        self.just_format_mode_checkbox.pack(side="left", padx=(0, 8), pady=14)

        self.about_btn = ctk.CTkButton(
            self.header, text="About", width=88, command=self.about,
            font=self.font_bold
        )
        self.about_btn.pack(side="right", padx=(4, 16), pady=14)

        self.contribute_btn = ctk.CTkButton(
            self.header, text="Contribute", width=116,
            command=self.open_contribute_link,
            font=self.font_bold
        )
        self.contribute_btn.pack(side="right", padx=4, pady=14)

        self.updates_btn = ctk.CTkButton(
            self.header, text="Updates & Support", width=152,
            command=self.updates_and_support,
            font=self.font_bold
        )
        self.updates_btn.pack(side="right", padx=4, pady=14)

        self.opacity_toggle_btn = ctk.CTkButton(
            self.header,
            text="Opacity ▼",
            width=88,
            height=32,
            font=self.font_bold,
            command=self.toggle_opacity_controls,
        )
        self.opacity_toggle_btn.pack(side="right", padx=(4, 8), pady=14)

        theme_box = ctk.CTkFrame(self.header, fg_color="transparent")
        theme_box.pack(side="right", padx=(4, 8), pady=10)
        self.theme_lbl = ctk.CTkLabel(theme_box, text="Theme:", font=self.font_bold)
        self.theme_lbl.pack(side="left", padx=(0, 6))
        self.theme_var = ctk.StringVar(value=self.active_theme)
        self.theme_menu = ctk.CTkOptionMenu(
            theme_box,
            variable=self.theme_var,
            values=list(THEMES.keys()),
            width=150,
            font=self.font_bold,
            command=self.on_theme_changed,
        )
        self.theme_menu.pack(side="left")

        self.opacity_popover = ctk.CTkFrame(self, width=300, corner_radius=10, border_width=1)
        opacity_header = ctk.CTkFrame(self.opacity_popover, fg_color="transparent")
        opacity_header.pack(fill="x", padx=10, pady=(8, 4))
        self.opacity_label = ctk.CTkLabel(
            opacity_header,
            text=f"Window opacity: {int(round(self.opacity_value * 100))}%",
            font=self.font_bold,
        )
        self.opacity_label.pack(side="left", padx=4)
        self.opacity_close_btn = ctk.CTkButton(
            opacity_header,
            text="×",
            width=24,
            height=24,
            corner_radius=12,
            font=ctk.CTkFont(size=15, weight="bold"),
            fg_color="#dc2626",
            hover_color="#b91c1c",
            text_color="#ffffff",
            command=self._hide_opacity_controls,
        )
        self.opacity_close_btn.pack(side="right")
        self.opacity_slider = ctk.CTkSlider(
            self.opacity_popover,
            from_=0.45,
            to=1.0,
            number_of_steps=55,
            width=270,
            command=self.on_opacity_changed,
        )
        self.opacity_slider.set(self.opacity_value)
        self.opacity_slider.pack(fill="x", padx=14, pady=(0, 12))
        self.opacity_popover.place_forget()

        self.quick_settings_btn = ctk.CTkButton(
            self.header,
            text="Quick App Settings",
            width=176,
            height=34,
            font=self.font_bold,
            fg_color="#7c3aed",
            hover_color="#6d28d9",
            text_color="#ffffff",
            command=self.open_quick_settings
        )
        self.quick_settings_btn.pack(side="right", padx=(4, 14), pady=14)

        main = ctk.CTkFrame(self, fg_color="transparent")
        main.pack(fill="both", expand=True, padx=14, pady=14)

        self.left_panel = ctk.CTkFrame(main, width=620, corner_radius=12)
        self.left_panel.pack(side="left", fill="y", padx=(0, 8))
        self.left_panel.pack_propagate(False)

        self.right_panel = ctk.CTkFrame(main, corner_radius=12)
        self.right_panel.pack(side="right", fill="both", expand=True, padx=(8, 0))

        self.left_header = ctk.CTkLabel(
            self.left_panel, text="Drive & Volume Controls", font=self.font_header
        )
        self.left_header.pack(anchor="w", padx=18, pady=(10, 4))

        self.just_format_note = ctk.CTkLabel(
            self.left_panel,
            text="SMART AUTO SETTINGS ARE ON— Just select a target, Just Format.BUT it's always recomended to check preferred settings to get better results.",
            font=self.font_bold,
            text_color="#eaff00",
            wraplength=580,
            justify="left",
        )

        self.modes_row = ctk.CTkFrame(self.left_panel, fg_color="transparent")
        self.modes_row.pack(fill="x", padx=18, pady=(2, 3))

        self.partition_mode_var = ctk.BooleanVar(value=True)
        self.partition_checkbox = ctk.CTkCheckBox(
            self.modes_row,
            text="Single-target mode (volumes & whole disks)",
            variable=self.partition_mode_var,
            font=self.font_bold,
            command=self.on_mode_switched
        )
        self.partition_checkbox.pack(side="left")

        self.auto_scan_var = ctk.BooleanVar(value=False)
        self.auto_scan_checkbox = ctk.CTkCheckBox(
            self.modes_row,
            text="Auto-scan (session only)",
            variable=self.auto_scan_var,
            font=self.font_bold,
            command=self.on_auto_scan_toggled
        )
        self.auto_scan_checkbox.pack(side="right")

        self.auto_scan_hint = ctk.CTkLabel(
            self.left_panel,
            text="Manual scan is default. Auto-scan runs every 4s in background and resets on restart.",
            font=self.font_small,
            wraplength=580,
            justify="left"
        )
        self.auto_scan_hint.pack(anchor="w", padx=18, pady=(0, 4))

        self.target_row = ctk.CTkFrame(self.left_panel, fg_color="transparent")
        self.target_row.pack(fill="x", padx=18, pady=(2, 3))
        self.target_label_txt = ctk.CTkLabel(self.target_row, text="Select physical disk:", font=self.font_bold)
        self.target_label_txt.pack(side="left")
        self.scan_btn = ctk.CTkButton(
            self.target_row, text="Scan Targets", width=136, height=28,
            command=self.scan_drives, font=self.font_bold
        )
        self.scan_btn.pack(side="right")

        self.drive_var = ctk.StringVar(value="Click Scan Targets to list drives")
        self.drive_menu = ctk.CTkOptionMenu(
            self.left_panel,
            variable=self.drive_var,
            values=["Click Scan Targets to list drives"],
            width=584,
            height=32,
            font=self.font_normal,
            command=self.on_disk_selected
        )
        self.drive_menu.pack(anchor="w", padx=18, pady=(0, 3))

        self.disk_info = ctk.CTkLabel(
            self.left_panel,
            text="Choose a volume or whole-disk target, then click Scan Targets.",
            font=self.font_small,
            wraplength=580,
            justify="left"
        )
        self.disk_info.pack(anchor="w", padx=18, pady=(0, 6))

        self.settings_row = ctk.CTkFrame(self.left_panel, fg_color="transparent")
        self.settings_row.pack(fill="x", padx=18, pady=(2, 4))

        fs_col = ctk.CTkFrame(self.settings_row, fg_color="transparent")
        fs_col.pack(side="left", fill="x", expand=True, padx=(0, 8))
        fs_top = ctk.CTkFrame(fs_col, fg_color="transparent")
        fs_top.pack(fill="x", pady=(0, 2))
        ctk.CTkLabel(fs_top, text="File system:", font=self.font_bold).pack(side="left")
        self.fs_help_btn = ctk.CTkButton(
            fs_top,
            text="?",
            width=22,
            height=20,
            corner_radius=10,
            font=self.font_bold,
            command=self.show_file_system_help
        )
        self.fs_help_btn.pack(side="right")
        self.fs_var = ctk.StringVar(value="NTFS")
        self.fs_menu = ctk.CTkOptionMenu(
            fs_col, variable=self.fs_var, values=["NTFS", "exFAT", "FAT32"],
            width=272, height=28, font=self.font_normal
        )
        self.fs_menu.pack(anchor="w")

        lbl_col = ctk.CTkFrame(self.settings_row, fg_color="transparent")
        lbl_col.pack(side="right", fill="x", expand=True, padx=(8, 0))
        ctk.CTkLabel(lbl_col, text="Drive name:", font=self.font_bold).pack(anchor="w", pady=(0, 2))
        self.label_entry = ctk.CTkEntry(lbl_col, width=288, height=28, font=self.font_normal)
        self.label_entry.insert(0, "JustDrive")
        self.label_entry.pack(anchor="w")

        self.layout_cluster_row = ctk.CTkFrame(self.left_panel, fg_color="transparent")
        self.layout_cluster_row.pack(fill="x", padx=18, pady=(2, 4))

        pt_col = ctk.CTkFrame(self.layout_cluster_row, fg_color="transparent")
        pt_col.pack(side="left", fill="x", expand=True, padx=(0, 8))
        pt_top = ctk.CTkFrame(pt_col, fg_color="transparent")
        pt_top.pack(fill="x", pady=(0, 2))
        ctk.CTkLabel(pt_top, text="Partition table:", font=self.font_bold).pack(side="left")
        self.part_help_btn = ctk.CTkButton(
            pt_top,
            text="?",
            width=22,
            height=20,
            corner_radius=10,
            font=self.font_bold,
            command=self.show_partition_table_help
        )
        self.part_help_btn.pack(side="right")
        self.part_table_var = ctk.StringVar(value="Auto")
        self.part_table_menu = ctk.CTkOptionMenu(
            pt_col, variable=self.part_table_var, values=PARTITION_TABLE_OPTIONS,
            width=272, height=28, font=self.font_normal
        )
        self.part_table_menu.pack(anchor="w")

        cl_col = ctk.CTkFrame(self.layout_cluster_row, fg_color="transparent")
        cl_col.pack(side="right", fill="x", expand=True, padx=(8, 0))
        cl_top = ctk.CTkFrame(cl_col, fg_color="transparent")
        cl_top.pack(fill="x", pady=(0, 2))
        ctk.CTkLabel(cl_top, text="Cluster size:", font=self.font_bold).pack(side="left")
        self.cluster_help_btn = ctk.CTkButton(
            cl_top,
            text="?",
            width=22,
            height=20,
            corner_radius=10,
            font=self.font_bold,
            command=self.show_cluster_size_help
        )
        self.cluster_help_btn.pack(side="right")

        self.cluster_var = ctk.StringVar(value="Auto")
        self.cluster_menu = ctk.CTkOptionMenu(
            cl_col, variable=self.cluster_var, values=CLUSTER_SIZE_OPTIONS,
            width=288, height=28, font=self.font_normal
        )
        self.cluster_menu.pack(anchor="w")

        self.clean_var = ctk.BooleanVar(value=True)
        self.clean_checkbox = ctk.CTkCheckBox(
            self.left_panel,
            text="Wipe & rebuild partition table",
            variable=self.clean_var,
            font=self.font_bold,
            command=self.on_clean_toggled
        )
        self.clean_checkbox.pack(anchor="w", padx=18, pady=(3, 1))

        self.clean_tip = ctk.CTkLabel(
            self.left_panel,
            text="Erases all partitions and layouts on the whole disk and creates one fresh partition. Do not use on drives with data you want to keep.",
            font=self.font_small,
            wraplength=580,
            justify="left"
        )
        self.clean_tip.pack(anchor="w", padx=18, pady=(0, 4))

        self.quick_var = ctk.BooleanVar(value=True)
        self.quick_checkbox = ctk.CTkCheckBox(
            self.left_panel,
            text="Quick format",
            variable=self.quick_var,
            font=self.font_bold
        )
        self.quick_checkbox.pack(anchor="w", padx=18, pady=(2, 1))

        self.quick_tip = ctk.CTkLabel(
            self.left_panel,
            text="Creates a new file table fast without scanning every sector. Uncheck for a slow full surface overwrite.",
            font=self.font_small,
            wraplength=580,
            justify="left"
        )
        self.quick_tip.pack(anchor="w", padx=18, pady=(0, 7))

        self.unlock_btn = ctk.CTkButton(
            self.left_panel,
            text="UNLOCK WRITE PROTECTION",
            text_color="#ffffff",
            height=32,
            font=self.font_bold,
            command=self.start_unlock
        )
        self.unlock_btn.pack(fill="x", padx=18, pady=(2, 2))

        self.next_step_label = ctk.CTkLabel(
            self.left_panel,
            text="Clears read-only locks without erasing files.",
            font=self.font_small,
            wraplength=580,
            justify="left"
        )
        self.next_step_label.pack(anchor="w", padx=18, pady=(0, 5))

        self.repair_btn = ctk.CTkButton(
            self.left_panel,
            text="Fix Errors-bad sectors",
            text_color="#ffffff",
            height=32,
            font=self.font_bold,
            command=self.start_repair
        )
        self.repair_btn.pack(fill="x", padx=18, pady=(2, 2))

        self.repair_hint_label = ctk.CTkLabel(
            self.left_panel,
            text="Runs Windows repair & CHKDSK to fix file system errors and bad sectors.",
            font=self.font_small,
            wraplength=580,
            justify="left"
        )
        self.repair_hint_label.pack(anchor="w", padx=18, pady=(0, 5))

        self.format_btn = ctk.CTkButton(
            self.left_panel,
            text="FORMAT TARGET",
            text_color="#ffffff",
            height=36,
            font=self.font_bold,
            command=self.confirm_format
        )
        self.format_btn.pack(fill="x", padx=18, pady=(2, 3))

        self.format_tip_label = ctk.CTkLabel(
            self.left_panel,
            text="Tip: Not sure about the settings above? Leave everything on Auto / Quick format and hit Format — smart defaults have your back.",
            font=self.font_small,
            wraplength=580,
            justify="left"
        )
        self.format_tip_label.pack(anchor="w", padx=18, pady=(0, 8))

        log_top_bar = ctk.CTkFrame(self.right_panel, fg_color="transparent")
        log_top_bar.pack(fill="x", padx=14, pady=(12, 6))

        self.log_header = ctk.CTkLabel(
            log_top_bar, text="See What is happening", font=self.font_header
        )
        self.log_header.pack(side="left")

        self.failed_tool_btn = ctk.CTkButton(
            log_top_bar,
            text="All Failed?click here",
            width=132,
            height=28,
            font=self.font_bold,
            fg_color="#dc2626",
            hover_color="#b91c1c",
            text_color="#ffffff",
            command=self.show_failed_tool_message
        )
        self.failed_tool_btn.pack(side="left", padx=(10, 4))

        self.export_crash_btn = ctk.CTkButton(
            log_top_bar,
            text="Export Crash Logs",
            width=142,
            height=28,
            font=self.font_bold,
            command=self.export_crash_logs
        )
        self.export_crash_btn.pack(side="right", padx=(4, 0))

        self.save_log_btn = ctk.CTkButton(
            log_top_bar,
            text="Save Log",
            width=102,
            height=28,
            font=self.font_bold,
            command=self.save_activity_log
        )
        self.save_log_btn.pack(side="right", padx=4)

        self.clear_log_btn = ctk.CTkButton(
            log_top_bar,
            text="Clear Log",
            width=102,
            height=28,
            font=self.font_bold,
            command=self.clear_activity_log
        )
        self.clear_log_btn.pack(side="right", padx=4)

        self.log_box = ctk.CTkTextbox(
            self.right_panel,
            wrap="word",
            font=self.font_console
        )
        self.log_box.pack(fill="both", expand=True, padx=14, pady=(0, 14))
        self.log_box.configure(state="disabled")

    def _prepare_just_format_layout(self):
        self._just_format_panel_widgets = [
            self.left_header,
            self.modes_row,
            self.auto_scan_hint,
            self.target_row,
            self.drive_menu,
            self.disk_info,
            self.settings_row,
            self.layout_cluster_row,
            self.clean_checkbox,
            self.clean_tip,
            self.quick_checkbox,
            self.quick_tip,
            self.unlock_btn,
            self.next_step_label,
            self.repair_btn,
            self.repair_hint_label,
            self.format_btn,
            self.format_tip_label,
        ]
        self._just_format_pack_info = {
            widget: widget.pack_info() for widget in self._just_format_panel_widgets
        }
        self._just_format_saved_options = None
        self._just_format_saved_target_label = None

    def on_just_format_mode_toggled(self):
        if self._busy():
            self.just_format_mode_var.set(not self.just_format_mode_var.get())
            self._sync_just_format_mode_style()
            messagebox.showwarning(
                "JustFormat Mode",
                "Wait for the current storage operation to finish before changing modes.",
            )
            return

        if self.just_format_mode_var.get():
            self._just_format_saved_target_label = self.target_label_txt.cget("text")
            self._just_format_saved_options = {
                "filesystem": self.fs_var.get(),
                "label": self.label_entry.get(),
                "partition_table": self.part_table_var.get(),
                "cluster_size": self.cluster_var.get(),
                "clean": self.clean_var.get(),
                "quick": self.quick_var.get(),
            }
            self.target_label_txt.configure(text="Select target:")
            self.fs_var.set("NTFS")
            self.label_entry.delete(0, "end")
            self.label_entry.insert(0, "JustDrive")
            self.part_table_var.set("Auto")
            self.cluster_var.set("Auto")
            self.clean_var.set(not self.partition_mode_var.get())
            self.quick_var.set(True)

            for widget in self._just_format_panel_widgets:
                widget.pack_forget()
            self.just_format_note.pack(anchor="w", padx=18, pady=(10, 8))
            for widget in (self.target_row, self.drive_menu, self.format_btn):
                widget.pack(**self._just_format_pack_info[widget])
        else:
            self.just_format_note.pack_forget()
            for widget in self._just_format_panel_widgets:
                widget.pack_forget()
            for widget in self._just_format_panel_widgets:
                widget.pack(**self._just_format_pack_info[widget])
            self.target_label_txt.configure(text=self._just_format_saved_target_label)
            saved = self._just_format_saved_options
            if saved is not None:
                self.fs_var.set(saved["filesystem"])
                self.label_entry.delete(0, "end")
                self.label_entry.insert(0, saved["label"])
                self.part_table_var.set(saved["partition_table"])
                self.cluster_var.set(saved["cluster_size"])
                self.clean_var.set(saved["clean"])
                self.quick_var.set(saved["quick"])
            self._just_format_saved_options = None
            self._just_format_saved_target_label = None

        self._sync_just_format_mode_style()
        self._set_controls_state("normal")

    def _sync_just_format_mode_style(self):
        cfg = THEMES.get(self.active_theme, THEMES[DEFAULT_THEME_NAME])
        enabled = self.just_format_mode_var.get()
        self.just_format_mode_checkbox.configure(
            text_color="#dc2626" if enabled else cfg["accent_text"],
            fg_color="#dc2626" if enabled else cfg["accent"],
            hover_color="#b91c1c" if enabled else cfg["accent_hover"],
        )

    def _apply_theme(self, theme_name):
        cfg = THEMES.get(theme_name, THEMES[DEFAULT_THEME_NAME])
        ctk.set_appearance_mode(cfg["mode"])
        self.header.configure(fg_color=cfg["header_bg"])
        self.title_label.configure(text_color=cfg["accent_text"])
        self.theme_lbl.configure(text_color=cfg["accent_text"])
        self.opacity_label.configure(text_color=cfg["accent_text"])
        self._sync_just_format_mode_style()
        self.left_panel.configure(fg_color=cfg["panel_bg"])
        self.right_panel.configure(fg_color=cfg["panel_bg"])
        self.left_header.configure(text_color=cfg["accent_text"])
        self.log_header.configure(text_color=cfg["accent_text"])

        self.scan_btn.configure(
            fg_color=cfg["accent"], hover_color=cfg["accent_hover"], text_color=cfg["on_accent"]
        )
        self._set_button_icon(self.scan_btn, "scan", "scan", cfg["on_accent"], disp_size=16)

        self.quick_settings_btn.configure(fg_color="#7c3aed", hover_color="#6d28d9")
        self.opacity_popover.configure(
            fg_color=cfg["panel_bg"],
            border_color=cfg["accent"],
        )
        self.opacity_toggle_btn.configure(
            fg_color=cfg["card_bg"],
            hover_color=cfg["accent_hover"],
            text_color=cfg["log_fg"],
        )
        self.theme_menu.configure(
            fg_color=cfg["card_bg"],
            button_color=cfg["accent"],
            button_hover_color=cfg["accent_hover"],
            text_color=cfg["log_fg"],
            dropdown_fg_color=cfg["card_bg"],
            dropdown_hover_color=cfg["header_bg"],
            dropdown_text_color=cfg["log_fg"],
        )
        self.opacity_slider.configure(
            progress_color=cfg["accent"],
            button_color=cfg["accent"],
            button_hover_color=cfg["accent_hover"],
        )
        self.about_btn.configure(
            fg_color=cfg["btn_about"], hover_color=cfg["btn_about_hover"], text_color="#ffffff"
        )
        self._set_button_icon(self.about_btn, "about", "info", "#ffffff", disp_size=16)

        self.contribute_btn.configure(
            fg_color=cfg["btn_contribute"], hover_color=cfg["btn_contribute_hover"], text_color="#ffffff"
        )
        self._set_button_icon(self.contribute_btn, "contribute", "heart", "#ffffff", disp_size=16)

        self.updates_btn.configure(
            fg_color=cfg["btn_updates"], hover_color=cfg["btn_updates_hover"], text_color="#ffffff"
        )
        self._set_button_icon(self.updates_btn, "updates", "gear", "#ffffff", disp_size=16)

        self.unlock_btn.configure(
            fg_color=cfg["btn_unlock"], hover_color=cfg["btn_unlock_hover"], text_color="#ffffff"
        )
        self._set_button_icon(self.unlock_btn, "unlock", "unlock", "#ffffff", disp_size=17)

        self.repair_btn.configure(
            fg_color=cfg["btn_repair"], hover_color=cfg["btn_repair_hover"], text_color="#ffffff"
        )
        self._set_button_icon(self.repair_btn, "repair", "repair", "#ffffff", disp_size=17)

        self.format_btn.configure(
            fg_color=cfg["btn_format"], hover_color=cfg["btn_format_hover"], text_color="#ffffff"
        )
        self._set_button_icon(self.format_btn, "format", "format", "#ffffff", disp_size=18)

        self.clear_log_btn.configure(
            fg_color=cfg["card_bg"], hover_color=cfg["btn_about_hover"], text_color=cfg["log_fg"]
        )
        self._set_button_icon(self.clear_log_btn, "clear_log", "clear", cfg["log_fg"], disp_size=15)

        self.failed_tool_btn.configure(
            fg_color="#dc2626", hover_color="#b91c1c", text_color="#ffffff"
        )

        self.save_log_btn.configure(
            fg_color=cfg["card_bg"], hover_color=cfg["btn_updates_hover"], text_color=cfg["log_fg"]
        )
        self._set_button_icon(self.save_log_btn, "save_log", "save", cfg["log_fg"], disp_size=15)

        self.export_crash_btn.configure(
            fg_color=cfg["card_bg"], hover_color=cfg["btn_repair_hover"], text_color=cfg["log_fg"]
        )
        self._set_button_icon(self.export_crash_btn, "export_crash", "export", cfg["log_fg"], disp_size=15)

        self.drive_menu.configure(
            fg_color=cfg["card_bg"], button_color=cfg["accent"],
            button_hover_color=cfg["accent_hover"], text_color=cfg["log_fg"],
            dropdown_fg_color=cfg["card_bg"], dropdown_hover_color=cfg["header_bg"],
            dropdown_text_color=cfg["log_fg"]
        )
        self.fs_menu.configure(
            fg_color=cfg["card_bg"], button_color=cfg["accent"],
            button_hover_color=cfg["accent_hover"], text_color=cfg["log_fg"],
            dropdown_fg_color=cfg["card_bg"], dropdown_hover_color=cfg["header_bg"],
            dropdown_text_color=cfg["log_fg"]
        )
        self.fs_help_btn.configure(
            fg_color=cfg["card_bg"], hover_color=cfg["accent_hover"], text_color=cfg["accent_text"]
        )
        self.part_table_menu.configure(
            fg_color=cfg["card_bg"], button_color=cfg["accent"],
            button_hover_color=cfg["accent_hover"], text_color=cfg["log_fg"],
            dropdown_fg_color=cfg["card_bg"], dropdown_hover_color=cfg["header_bg"],
            dropdown_text_color=cfg["log_fg"]
        )
        self.part_help_btn.configure(
            fg_color=cfg["card_bg"], hover_color=cfg["accent_hover"], text_color=cfg["accent_text"]
        )
        self.cluster_menu.configure(
            fg_color=cfg["card_bg"], button_color=cfg["accent"],
            button_hover_color=cfg["accent_hover"], text_color=cfg["log_fg"],
            dropdown_fg_color=cfg["card_bg"], dropdown_hover_color=cfg["header_bg"],
            dropdown_text_color=cfg["log_fg"]
        )
        self.cluster_help_btn.configure(
            fg_color=cfg["card_bg"], hover_color=cfg["accent_hover"], text_color=cfg["accent_text"]
        )
        self.partition_checkbox.configure(
            text_color=cfg["accent_text"], fg_color=cfg["accent"], hover_color=cfg["accent_hover"]
        )
        self.auto_scan_checkbox.configure(
            text_color=cfg["accent_text"], fg_color=cfg["accent"], hover_color=cfg["accent_hover"]
        )
        self.quick_checkbox.configure(
            fg_color=cfg["accent"], hover_color=cfg["accent_hover"]
        )
        self.auto_scan_hint.configure(text_color=cfg["muted"])
        self.clean_tip.configure(text_color=cfg["muted"])
        self.quick_tip.configure(text_color=cfg["muted"])
        self.format_tip_label.configure(text_color=cfg["info_fg"])
        self.repair_hint_label.configure(text_color=cfg["repair_fg"])
        self.log_box.configure(fg_color=cfg["log_bg"], text_color=cfg["log_fg"])
        if not self.partition_mode_var.get():
            self.clean_checkbox.configure(
                text_color=cfg["accent_text"], fg_color=cfg["accent"], hover_color=cfg["accent_hover"]
            )
        if self.settings_dialog is not None and self.settings_dialog.winfo_exists():
            self.settings_dialog.refresh_theme()
        self.on_disk_selected()

    def on_clean_toggled(self):
        if not self._busy() and not self.partition_mode_var.get():
            self.part_table_menu.configure(state="normal" if self.clean_var.get() else "disabled")

    def clear_activity_log(self):
        if self._busy():
            return
        if not self._confirm_task_action(
            "Confirm Clear Log",
            "Clear Activity Log",
            "Activity Log Console",
            [("Action", "Remove all current log lines from view")],
            destructive=False
        ):
            self.log("Clear log cancelled by user.")
            return
        self.log_box.configure(state="normal")
        self.log_box.delete("1.0", "end")
        self.log_box.configure(state="disabled")
        self._append_log("Activity log cleared.")

    def save_activity_log(self):
        if self._busy():
            return
        content = self.log_box.get("1.0", "end").strip()
        if not content:
            messagebox.showinfo("Save Log", "Activity log is currently empty.")
            return
        if not self._confirm_task_action(
            "Confirm Save Log",
            "Save Activity Log",
            "Activity Log Console",
            [("Lines", str(len(content.splitlines()))), ("Destination", "Text/Log file dialog")],
            destructive=False
        ):
            self.log("Save log cancelled by user.")
            return
        stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        default_name = f"JustFormat_log_{stamp}.txt"
        dest = filedialog.asksaveasfilename(
            title="Save Activity Log",
            initialdir=_get_app_dir(),
            initialfile=default_name,
            defaultextension=".txt",
            filetypes=[("Text Files", "*.txt"), ("Log Files", "*.log"), ("All Files", "*.*")]
        )
        if not dest:
            return
        try:
            with open(dest, "w", encoding="utf-8") as f:
                f.write(content + "\n")
            self.log(f"Saved activity log to: {dest}")
            messagebox.showinfo("Log Saved", f"Activity log exported to:\n{dest}")
        except Exception as exc:
            self.log(f"Failed to save activity log: {exc}", True)
            messagebox.showerror("Save Error", f"Could not save log file:\n{exc}")

    def export_crash_logs(self):
        if self._busy():
            return
        default_crash_path = _get_default_crash_log_path()
        if not os.path.isfile(default_crash_path):
            messagebox.showinfo(
                "No Crash Log Found",
                f"No crash_log.txt exists yet in:\n{_get_app_dir()}"
            )
            self.log("Export Crash Logs: crash_log.txt not found.")
            return
        if not self._confirm_task_action(
            "Confirm Export Crash Logs",
            "Export Crash Logs",
            default_crash_path,
            [("Action", "Copy existing crash_log.txt to chosen location")],
            destructive=False
        ):
            self.log("Export crash log cancelled by user.")
            return

        stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        dest = filedialog.asksaveasfilename(
            title="Export Crash Log",
            initialdir=_get_app_dir(),
            initialfile=f"crash_log_export_{stamp}.txt",
            defaultextension=".txt",
            filetypes=[("Text Files", "*.txt"), ("Log Files", "*.log"), ("All Files", "*.*")]
        )
        if not dest:
            return
        try:
            shutil.copyfile(default_crash_path, dest)
            self.log(f"Exported crash log from '{default_crash_path}' to '{dest}'.")
            messagebox.showinfo("Crash Log Exported", f"Crash log exported to:\n{dest}")
        except Exception as exc:
            self.log(f"Failed to export crash log: {exc}", True)
            messagebox.showerror("Export Error", f"Could not export crash log:\n{exc}")

    def on_theme_changed(self, value):
        if value not in THEMES:
            return
        self.active_theme = value
        self.theme_var.set(value)
        self._apply_theme(value)
        if _save_default_theme(value):
            self.saved_default_theme = value
            self.saved_preferences.update({"theme": value, "default_theme": value})
            self.log(f"Theme changed to {value} and saved as the default.")
        else:
            detail = f"Theme changed to {value}, but the default theme could not be saved."
            self.log(detail, True)
            messagebox.showerror("Theme Save Failed", detail)

    def on_opacity_changed(self, value):
        val = max(0.45, min(1.0, float(value)))
        self.attributes("-alpha", val)
        self.opacity_value = val
        self.opacity_label.configure(text=f"Window opacity: {int(round(val * 100))}%")

    def toggle_opacity_controls(self):
        if self.opacity_popover.winfo_manager():
            self._hide_opacity_controls()
            return

        self.update_idletasks()
        popover_width = self.opacity_popover.winfo_reqwidth()
        button_x = self.opacity_toggle_btn.winfo_rootx() - self.winfo_rootx()
        button_y = max(
            self.opacity_toggle_btn.winfo_rooty()
            - self.winfo_rooty()
            + self.opacity_toggle_btn.winfo_height()
            + 6,
            self.header.winfo_height() + 6,
        )
        x = min(
            button_x + self.opacity_toggle_btn.winfo_width() - popover_width,
            self.winfo_width() - popover_width - 8,
        )
        self.opacity_popover.place(x=max(8, x), y=button_y)
        self.opacity_popover.lift()
        self.opacity_toggle_btn.configure(text="Opacity ▲")

    def _hide_opacity_controls(self):
        self.opacity_popover.place_forget()
        self.opacity_toggle_btn.configure(text="Opacity ▼")

    def open_quick_settings(self):
        if self.settings_dialog is not None and self.settings_dialog.winfo_exists():
            self.settings_dialog.focus()
            return
        self._hide_opacity_controls()
        self.settings_dialog = SettingsTab(self)

    def save_quick_settings(self, dialog):
        context_menu = bool(dialog.context_menu_var.get())
        startup = bool(dialog.startup_var.get())

        old_values = {
            "theme": self.active_theme,
            "default_theme": self.saved_default_theme,
            "opacity": self.opacity_value,
            "always_on_top": self.always_on_top,
            "startup_with_windows": self.startup_with_windows,
            "drive_context_menu": self.drive_context_menu,
        }
        registry_changes = []
        try:
            if startup != self.startup_with_windows:
                _set_startup_with_windows(startup)
                registry_changes.append(("startup", self.startup_with_windows))
            if context_menu != self.drive_context_menu:
                _set_drive_context_menu(context_menu)
                registry_changes.append(("context_menu", self.drive_context_menu))

            selected_theme = self.active_theme
            selected_opacity = self.opacity_value
            selected_topmost = bool(dialog.topmost_var.get())
            self.attributes("-alpha", selected_opacity)
            self.attributes("-topmost", selected_topmost)
            self.active_theme = selected_theme
            self.opacity_value = selected_opacity
            self.always_on_top = selected_topmost
            self.startup_with_windows = startup
            self.drive_context_menu = context_menu
            self._apply_theme(selected_theme)
            if not _save_preferences({
                "theme": selected_theme,
                "default_theme": self.saved_default_theme,
                "opacity": selected_opacity,
                "always_on_top": selected_topmost,
                "startup_with_windows": startup,
                "drive_context_menu": context_menu,
            }):
                raise OSError("Unable to save Quick App Settings to the preferences file.")
            self.saved_preferences.update({
                "theme": selected_theme,
                "default_theme": self.saved_default_theme,
                "opacity": selected_opacity,
                "always_on_top": selected_topmost,
                "startup_with_windows": startup,
                "drive_context_menu": context_menu,
            })
            self.log("Quick App Settings saved.")
            return True
        except Exception as exc:
            self.active_theme = old_values["theme"]
            self.saved_default_theme = old_values["default_theme"]
            self.opacity_value = old_values["opacity"]
            self.always_on_top = old_values["always_on_top"]
            self.startup_with_windows = old_values["startup_with_windows"]
            self.drive_context_menu = old_values["drive_context_menu"]
            try:
                self.attributes("-alpha", self.opacity_value)
                self.attributes("-topmost", self.always_on_top)
                self._apply_theme(self.active_theme)
            except Exception:
                pass
            rollback_errors = []
            for kind, old_value in reversed(registry_changes):
                try:
                    if kind == "startup":
                        _set_startup_with_windows(old_value)
                    else:
                        _set_drive_context_menu(old_value)
                except Exception as rollback_exc:
                    rollback_errors.append(str(rollback_exc))
            detail = f"Could not save settings: {exc}"
            if rollback_errors:
                detail += "\n\nA Windows setting could not be rolled back: " + "; ".join(rollback_errors)
            self.log(detail, True)
            messagebox.showerror("Settings Save Failed", detail, parent=dialog)
            return False

    def on_auto_scan_toggled(self):
        if self.auto_scan_var.get():
            proceed = messagebox.askyesno(
                "Enable Auto-Scan Mode?",
                "Auto-scan runs background storage queries every 4 seconds and increases system usage.\n\n"
                "Note: For safety and low resource usage, this option always resets to Manual Mode the next time you open JustFormat.\n\n"
                "Enable Auto-Scan for this session?",
                icon="warning"
            )
            if not proceed:
                self.auto_scan_var.set(False)
                return
            cfg = THEMES.get(self.active_theme, THEMES[DEFAULT_THEME_NAME])
            self.auto_scan_hint.configure(
                text="Auto-scan active (background polling every 4s). Will reset to Manual on exit.",
                text_color=cfg["accent_text"]
            )
            self.log("Auto-scan enabled for this session (resets to Manual on restart).")
            self._schedule_auto_scan(immediate=True)
        else:
            if self._auto_scan_job is not None:
                try:
                    self.after_cancel(self._auto_scan_job)
                except Exception:
                    pass
                self._auto_scan_job = None
            cfg = THEMES.get(self.active_theme, THEMES[DEFAULT_THEME_NAME])
            self.auto_scan_hint.configure(
                text="Manual scan is default. Auto-scan runs every 4s in background and resets on restart.",
                text_color=cfg["muted"]
            )
            self.log("Switched back to Manual scan mode.")

    def _schedule_auto_scan(self, immediate=False):
        if self.closing or not self.auto_scan_var.get():
            return
        if immediate and not self._busy():
            self.scan_drives(silent=True)
        self._auto_scan_job = self.after(4000, self._auto_scan_tick)

    def _auto_scan_tick(self):
        self._auto_scan_job = None
        if self.closing or not self.auto_scan_var.get():
            return
        if not self._busy():
            self.scan_drives(silent=True)
        self._auto_scan_job = self.after(4000, self._auto_scan_tick)

    def on_mode_switched(self, log_change=True):
        is_partition = self.partition_mode_var.get()
        cfg = THEMES.get(self.active_theme, THEMES[DEFAULT_THEME_NAME])
        if is_partition:
            self.target_label_txt.configure(text="Select target:")
            self.clean_checkbox.configure(state="disabled", text_color="#71717a")
            self.part_table_menu.configure(state="disabled")
            self.clean_var.set(False)
            if log_change:
                self.log("Switched to Single-target mode (volumes and whole disks).")
        else:
            self.target_label_txt.configure(text="Select physical disk:")
            self.clean_checkbox.configure(state="normal", text_color=cfg["accent_text"])
            self.clean_var.set(True)
            self.part_table_menu.configure(state="normal")
            if log_change:
                self.log("Switched to Physical Disk mode.")
        if self.auto_scan_var.get() and not self._busy():
            self.scan_drives(silent=True)

    def open_contribute_link(self):
        url = "https://ko-fi.com/ijustapps"
        try:
            webbrowser.open(url)
            self.log(f"Opened contribution page: {url}")
        except Exception as e:
            messagebox.showinfo("Contribute", f"Support development at:\n{url}\n\n(Browser error: {e})")

    def updates_and_support(self):
        url = "https://github.com/IJUST-Apps/JustFormat"
        try:
            webbrowser.open(url)
            self.log(f"Opened updates & support page: {url}")
        except Exception as e:
            messagebox.showinfo("Updates & Support", f"Visit:\n{url}\n\n(Browser error: {e})")

    def _post(self, kind, payload=None):
        if not self.closing:
            self.events.put((kind, payload))

    def _poll_events(self):
        if self.closing:
            return
        try:
            while True:
                kind, payload = self.events.get_nowait()
                if kind == "log":
                    self._append_log(*payload)
                elif kind == "scan_done":
                    previous_choice = self.drive_var.get()
                    self.drives_map = payload
                    labels = list(payload) or ["No targets found"]
                    self.drive_menu.configure(values=labels)
                    if self.requested_target:
                        matched_label = next(
                            (
                                label for label, target in payload.items()
                                if target.get("mode") == "volume"
                                and str(target.get("letter", "")).upper() == self.requested_target
                            ),
                            None
                        )
                        if matched_label:
                            self.drive_var.set(matched_label)
                            self.log(f"Selected requested volume {self.requested_target}: automatically.")
                        else:
                            missing_label = f"Requested volume {self.requested_target}: not found"
                            self.drive_menu.configure(values=labels + [missing_label])
                            self.drive_var.set(missing_label)
                            self.log(
                                f"Requested volume {self.requested_target}: was not found. "
                                "Select a target manually before continuing.",
                                True
                            )
                        self.requested_target = None
                    elif previous_choice in payload:
                        self.drive_var.set(previous_choice)
                    else:
                        self.drive_var.set(labels[0])
                    self.scan_running = False
                    self.unlock_btn.configure(text="UNLOCK WRITE PROTECTION")
                    self.on_disk_selected()
                    self._set_controls_state("normal")
                elif kind == "scan_failed":
                    self.scan_running = False
                    self._set_controls_state("normal")
                elif kind == "format_done":
                    cfg = THEMES.get(self.active_theme, THEMES[DEFAULT_THEME_NAME])
                    self.format_running = False
                    self.format_btn.configure(fg_color=cfg["btn_format"], hover_color=cfg["btn_format_hover"])
                    self._set_controls_state("normal")
                elif kind == "repair_done":
                    self.repair_running = False
                    self.repair_btn.configure(text="Fix Errors-bad sectors")
                    self._set_controls_state("normal")
                elif kind == "unlock_done":
                    self.unlock_running = False
                    self._set_controls_state("normal")
                    result = payload or {}
                    if result.get("success"):
                        self.unlock_btn.configure(text="RE-CHECK WRITE PROTECTION")
                        self.next_step_label.configure(
                            text="Target reported writable. Reconnect if needed, then test writing.",
                            text_color="#10b981"
                        )
                    else:
                        self.unlock_btn.configure(text="SHOW RECOVERY GUIDANCE")
                        self.next_step_label.configure(
                            text="Could not confirm unlock. Review hardware guidance.",
                            text_color="#f59e0b"
                        )
                        self.show_unlock_guidance(result.get("reasons", []))
        except queue.Empty:
            pass
        self.after(100, self._poll_events)

    def log(self, message, error=False):
        self._post("log", (message, error))

    def _append_log(self, message, error=False):
        stamp = datetime.datetime.now().strftime("[%H:%M:%S]")
        prefix = "[ERROR]" if error else "[INFO]"
        self.log_box.configure(state="normal")
        self.log_box.insert("end", f"{stamp} {prefix} {message}\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

    def about(self):
        messagebox.showinfo(
            "About JustFormat",
            "JustFormat\n"
            "Made by IJUST-Apps\n\n"
            "Version: 1.0.0\n"
            "Clean, lightweight Windows utility for formatting drives, removing software write protection, and fixing file system errors.\n\n"
            "Updates & Support: https://github.com/IJUST-Apps\n"
            "contribute: https://ko-fi.com/ijustapps"
        )

    def scan_drives(self, silent=False):
        if self._busy():
            return
        if os.name != "nt":
            self.log("Windows operating system required.", True)
            return
        is_partition_mode = self.partition_mode_var.get()
        mode_name = "single-target volumes and whole disks" if is_partition_mode else "physical disks"
        # Direct scan on Scan Targets click without confirmation dialog
        self.scan_running = True
        self._set_controls_state("disabled")
        if not silent:
            self.log(f"Scanning {mode_name}...")
        threading.Thread(target=self._scan_worker, args=(is_partition_mode, silent), daemon=True).start()

    @staticmethod
    def _format_disk_target(disk):
        number = disk.get("Number")
        if number is None or not str(number).isdigit():
            return None
        number = int(number)
        size = int(disk.get("Size") or 0)
        name = str(disk.get("FriendlyName") or "Unknown device").strip()
        bus = str(disk.get("BusType") or "Unknown")
        media = str(disk.get("MediaType") or "Unknown")
        status = disk.get("OperationalStatus") or "Unknown"
        style = str(disk.get("PartitionStyle") or "RAW")
        if isinstance(status, list):
            status = ", ".join(map(str, status))
        size_gb = size / (1024 ** 3)
        boot = bool(disk.get("IsBoot")) or bool(disk.get("IsSystem"))
        if boot:
            kind = "[SYSTEM DISK]"
        elif "USB" in bus.upper():
            kind = "[USB]"
        elif "SSD" in media.upper() or "SSD" in name.upper() or "NVME" in bus.upper():
            kind = "[SSD]"
        elif "HDD" in media.upper():
            kind = "[HDD]"
        else:
            kind = f"[{bus}]"
        part_count = int(disk.get("PartitionCount") or 0)
        letters = str(disk.get("DriveLetters") or "").strip()
        volume_labels = disk.get("VolumeLabels") or []
        if not isinstance(volume_labels, list):
            volume_labels = [volume_labels]
        readonly = bool(disk.get("IsReadOnly"))
        offline = bool(disk.get("IsOffline"))
        details = f"{part_count} part(s)"
        if letters:
            details += f" | {letters}"
        if readonly:
            details += " | [READ-ONLY]"
        if offline:
            details += " | [OFFLINE]"
        label = f"Disk {number}: {name} | {size_gb:.2f} GB | {kind} | {details}"
        target = {
            "mode": "disk",
            "number": number,
            "system": boot,
            "size": size,
            "name": name,
            "read_only": readonly,
            "offline": offline,
            "partitions": part_count,
            "letters": letters,
            "volume_labels": [str(label) for label in volume_labels if label],
            "kind": kind,
            "status": status,
            "style": style,
        }
        return label, target

    @staticmethod
    def _format_volume_target(vol):
        letter = vol.get("DriveLetter")
        if not letter:
            return None
        letter = str(letter)
        fs = vol.get("FileSystem") or "RAW"
        label = vol.get("FileSystemLabel", "")
        size = int(vol.get("Size") or 0)
        size_gb = size / (1024 ** 3)
        dtype = str(vol.get("DriveType") or "Unknown")
        health = str(vol.get("HealthStatus") or "Unknown")
        bus = str(vol.get("BusType") or "Unknown")
        media = str(vol.get("MediaType") or "Unknown")
        is_ro = bool(vol.get("IsReadOnly"))
        windows_flag = vol.get("IsWindows")
        windows_drive = os.environ.get("SystemDrive", "C:").rstrip(":").upper()
        is_windows = bool(windows_flag) if windows_flag is not None else letter.upper() == windows_drive
        is_sys = bool(vol.get("IsSystem")) or is_windows
        try:
            disk_num = int(vol.get("DiskNumber") if vol.get("DiskNumber") is not None else -1)
        except (TypeError, ValueError):
            disk_num = -1

        is_usb = "USB" in bus.upper()
        if is_windows:
            role_tag = "[WINDOWS]"
            conn_text = "Windows OS"
        elif is_sys:
            role_tag = "[SYSTEM DISK]"
            conn_text = "System/boot disk volume"
        elif is_usb:
            role_tag = "[USB]"
            conn_text = "USB Removable" if "REMOVABLE" in dtype.upper() else "USB Drive"
        elif "REMOVABLE" in dtype.upper():
            role_tag = "[REMOVABLE]"
            conn_text = f"Removable ({bus})"
        else:
            role_tag = "[INTERNAL]"
            conn_text = f"Internal ({dtype})"

        ro_tag = " | [READ-ONLY]" if is_ro else ""
        display_label = (
            f"{role_tag} | {letter}: ({label or 'No Label'}) | {size_gb:.2f} GB | "
            f"{fs} | {conn_text}{ro_tag}"
        )
        target = {
            "mode": "volume",
            "letter": letter,
            "size": size,
            "fs": fs,
            "label": label,
            "health": health,
            "disk_number": disk_num,
            "dtype": dtype,
            "bus": bus,
            "media": media,
            "conn_text": conn_text,
            "read_only": is_ro,
            "system": is_sys,
            "windows": is_windows,
        }
        return display_label, target

    @classmethod
    def _format_partition_targets(cls, disks, volumes):
        grouped_volumes = {}
        for volume in volumes:
            entry = cls._format_volume_target(volume)
            if entry is None:
                continue
            label, target = entry
            disk_number = target["disk_number"]
            if disk_number < 0:
                grouped_volumes.setdefault(None, []).append((label, target))
            else:
                grouped_volumes.setdefault(disk_number, []).append((label, target))

        def disk_number(disk):
            try:
                return int(disk.get("Number"))
            except (TypeError, ValueError):
                return -1

        found = {}
        for disk in sorted(disks, key=disk_number):
            entry = cls._format_disk_target(disk)
            if entry is None:
                continue
            label, target = entry
            label += " | [WHOLE DISK]"
            found[label] = target
            child_volumes = grouped_volumes.pop(target["number"], [])
            child_volumes.sort(key=lambda item: item[1]["letter"].upper())
            for volume_label, volume_target in child_volumes:
                found[f"   └─ {volume_label}"] = volume_target

        for volume_label, volume_target in grouped_volumes.pop(None, []):
            found[volume_label] = volume_target
        for orphaned_volumes in grouped_volumes.values():
            for volume_label, volume_target in orphaned_volumes:
                found[volume_label] = volume_target
        return found

    @staticmethod
    def _next_just_format_label(targets, selected_target, file_system):
        used_labels = set()
        selected_mode = selected_target.get("mode")
        selected_letter = str(selected_target.get("letter", "")).upper()
        selected_disk_number = selected_target.get("number")
        has_volume_targets = any(
            target.get("mode") == "volume" for target in targets.values()
        )

        def normalized_label(value):
            name = str(value or "").strip()
            if file_system == "FAT32":
                name = name[:11]
            return name.casefold()

        for existing_target in targets.values():
            if existing_target.get("mode") == "volume":
                if (
                    selected_mode == "volume"
                    and str(existing_target.get("letter", "")).upper() == selected_letter
                ):
                    continue
                if (
                    selected_mode == "disk"
                    and existing_target.get("disk_number") == selected_disk_number
                ):
                    continue
                existing_labels = [existing_target.get("label")]
            elif existing_target.get("mode") == "disk" and not has_volume_targets:
                if (
                    selected_mode == "disk"
                    and existing_target.get("number") == selected_disk_number
                ):
                    continue
                existing_labels = existing_target.get("volume_labels", [])
            else:
                continue

            for existing_label in existing_labels:
                if existing_label:
                    used_labels.add(normalized_label(existing_label))

        suffix = 1
        while True:
            candidate = "JustDrive" if suffix == 1 else f"JustDrive{suffix}"
            if normalized_label(candidate) not in used_labels:
                return candidate
            suffix += 1

    def _scan_worker(self, is_partition_mode, silent=False):
        try:
            if is_partition_mode:
                ps_script = (
                    "$ErrorActionPreference='Stop'; "
                    "$disks = foreach ($d in Get-Disk) { "
                    "$parts = @(Get-Partition -DiskNumber $d.Number -ErrorAction SilentlyContinue); "
                    "$letters = @($parts | Where-Object DriveLetter | ForEach-Object { [string]$_.DriveLetter + ':' }); "
                    "[pscustomobject]@{ Number=$d.Number; FriendlyName=$d.FriendlyName; Size=$d.Size; "
                    "BusType=$d.BusType; MediaType=$d.MediaType; OperationalStatus=($d.OperationalStatus -join ', '); "
                    "PartitionStyle=[string]$d.PartitionStyle; "
                    "IsBoot=$d.IsBoot; IsSystem=$d.IsSystem; IsOffline=$d.IsOffline; IsReadOnly=$d.IsReadOnly; "
                    "PartitionCount=$parts.Count; DriveLetters=($letters -join ', ') } }; "
                    "$volumes = foreach ($v in Get-Volume | Where-Object { $_.DriveLetter }) { "
                    "$part = Get-Partition -DriveLetter $v.DriveLetter -ErrorAction SilentlyContinue; "
                    "$diskNum = if ($part) { $part.DiskNumber } else { -1 }; "
                    "$isSys = $false; $bus = 'Unknown'; $media = 'Unknown'; $isRO = $false; "
                    "if ($diskNum -ge 0) { "
                    "$d = Get-Disk -Number $diskNum -ErrorAction SilentlyContinue; "
                    "if ($d) { "
                    "if ($d.IsBoot -or $d.IsSystem) { $isSys = $true }; "
                    "$bus = [string]$d.BusType; $media = [string]$d.MediaType; $isRO = [bool]$d.IsReadOnly "
                    "} }; "
                    "[pscustomobject]@{ "
                    "DriveLetter = [string]$v.DriveLetter; "
                    "FileSystem = [string]$v.FileSystem; "
                    "FileSystemLabel = [string]$v.FileSystemLabel; "
                    "Size = [int64]$v.Size; "
                    "DriveType = [string]$v.DriveType; "
                    "HealthStatus = [string]$v.HealthStatus; "
                    "DiskNumber = $diskNum; "
                    "BusType = $bus; "
                    "MediaType = $media; "
                    "IsReadOnly = $isRO; "
                    "IsSystem = $isSys; "
                    "IsWindows = (([string]$v.DriveLetter + ':') -ieq [string]$env:SystemDrive) "
                    "} }; "
                    "[pscustomobject]@{ Disks=@($disks); Volumes=@($volumes) } | ConvertTo-Json -Compress -Depth 4"
                )
            else:
                ps_script = (
                    "$ErrorActionPreference='Stop'; "
                    "$items = foreach ($d in Get-Disk) { "
                    "$parts = @(Get-Partition -DiskNumber $d.Number -ErrorAction SilentlyContinue); "
                    "$letters = @($parts | Where-Object DriveLetter | ForEach-Object { [string]$_.DriveLetter + ':' }); "
                    "$volumeLabels = @($parts | Where-Object DriveLetter | ForEach-Object { "
                    "$v = Get-Volume -DriveLetter $_.DriveLetter -ErrorAction SilentlyContinue; "
                    "if ($v -and $v.FileSystemLabel) { [string]$v.FileSystemLabel } }); "
                    "[pscustomobject]@{ Number=$d.Number; FriendlyName=$d.FriendlyName; Size=$d.Size; "
                    "BusType=$d.BusType; MediaType=$d.MediaType; OperationalStatus=($d.OperationalStatus -join ', '); "
                    "PartitionStyle=[string]$d.PartitionStyle; "
                    "IsBoot=$d.IsBoot; IsSystem=$d.IsSystem; IsOffline=$d.IsOffline; IsReadOnly=$d.IsReadOnly; "
                    "PartitionCount=$parts.Count; DriveLetters=($letters -join ', '); VolumeLabels=$volumeLabels } }; "
                    "$items | ConvertTo-Json -Compress -Depth 4"
                )

            code, out, err = run_isolated(
                ["powershell.exe", "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", ps_script],
                SCAN_TIMEOUT
            )
            if code != 0:
                raise RuntimeError(err.strip() or f"PowerShell exited with code {code}")
            if is_partition_mode:
                data = json.loads(out) if out.strip() else {}
                if data is None:
                    data = {}

                def as_records(value):
                    if value is None:
                        return []
                    return value if isinstance(value, list) else [value]

                found = self._format_partition_targets(
                    as_records(data.get("Disks", [])),
                    as_records(data.get("Volumes", [])),
                )
            else:
                data = json.loads(out) if out.strip() else []
                if data is None:
                    data = []
                if isinstance(data, dict):
                    data = [data]
                found = {}
                for disk in data:
                    entry = self._format_disk_target(disk)
                    if entry is not None:
                        label, target = entry
                        found[label] = target

            self._post("scan_done", found)
            if not silent:
                self.log(f"Scan complete. Found {len(found)} target(s).")
                if not found:
                    self.log("No storage targets returned by Windows.", True)
        except TimeoutError as exc:
            self.log(f"Scan timed out: {exc}", True)
            self._post("scan_failed")
        except Exception as exc:
            self.log(f"Scan failed: {exc}", True)
            self._post("scan_failed")

    def on_disk_selected(self, _value=None):
        cfg = THEMES.get(self.active_theme, THEMES[DEFAULT_THEME_NAME])
        target = self.drives_map.get(self.drive_var.get())
        if not target:
            self.disk_info.configure(text_color=cfg["muted"])
            return
        if target.get("mode") == "volume":
            if target.get("windows"):
                sys_note = "  •  [WINDOWS OS - Protected]"
            elif target.get("system"):
                sys_note = "  •  [SYSTEM/BOOT DISK - Protected]"
            else:
                sys_note = ""
            ro_note = "  •  [READ-ONLY]" if target.get("read_only") else ""
            self.disk_info.configure(
                text=(
                    f"Volume {target['letter']}:\\  •  {target.get('conn_text', target.get('dtype', 'Volume'))}  •  {target['size'] / (1024 ** 3):.2f} GB  •  {target['fs']}{sys_note}{ro_note}\n"
                    f"Label: {target.get('label') or 'None'}  •  Health: {target.get('health', 'Unknown')}  •  Disk: {target.get('disk_number', 'N/A')}"
                ),
                text_color="#ef4444" if target.get("system") else ("#f59e0b" if target.get("read_only") else cfg["info_fg"])
            )
        else:
            letters = target.get("letters") or "None"
            self.disk_info.configure(
                text=(
                    f"Disk {target['number']} ({target.get('kind', 'Storage')})  •  {target['size'] / (1024 ** 3):.2f} GB  •  Style: {target.get('style', 'RAW')}\n"
                    f"Volumes: {letters}  •  Read-only: {'YES' if target.get('read_only') else 'No'}"
                ),
                text_color="#f59e0b" if target.get("read_only") else cfg["muted"]
            )

    def start_unlock(self):
        if self._busy():
            return
        target = self.drives_map.get(self.drive_var.get())
        if not target:
            messagebox.showwarning("No Target", "Scan and select a target first.")
            return
        if target.get("system"):
            messagebox.showerror("Blocked", "System/boot drives cannot be modified.")
            return
        if self.unlock_btn.cget("text").endswith("SHOW RECOVERY GUIDANCE"):
            self.show_unlock_guidance((self.last_unlock_result or {}).get("reasons", []))
            return

        target_name = f"Volume {target['letter']}:\\" if target.get("mode") == "volume" else f"Disk {target['number']} — {target['name']}"
        if not self._confirm_task_action(
            "Confirm Unlock Write Protection",
            "Unlock Write Protection",
            target_name,
            [("Action", "Bring disk online and clear software read-only attributes"), ("Data impact", "Preserves existing files")],
            destructive=False
        ):
            self.log("Write-protection unlock cancelled.")
            return

        self.unlock_running = True
        self._set_controls_state("disabled")
        self.unlock_btn.configure(text="UNLOCKING...")
        self.log(f"Running write-protection recovery on {target_name}...")
        threading.Thread(target=self._unlock_worker, args=(target,), daemon=True).start()

    def _unlock_worker(self, target):
        reasons = []
        success = False
        tmp_path = None
        try:
            if target.get("mode") == "volume":
                letter = target["letter"]
                disk_num = target.get("disk_number", -1)
                ps_script = (
                    f"Set-Volume -DriveLetter {letter} -IsReadOnly $false -ErrorAction SilentlyContinue; "
                    f"if ({disk_num} -ge 0) {{ "
                    f"Set-Disk -Number {disk_num} -IsOffline $false -ErrorAction SilentlyContinue; "
                    f"Set-Disk -Number {disk_num} -IsReadOnly $false -ErrorAction SilentlyContinue; "
                    f"}}; "
                    f"$v = Get-Volume -DriveLetter {letter}; "
                    f"Write-Output 'OK'"
                )
                code, out, err = run_isolated(
                    ["powershell.exe", "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", ps_script], 12
                )
                if disk_num >= 0:
                    commands = [
                        f"select disk {disk_num}",
                        "online disk noerr",
                        "attributes disk clear readonly noerr",
                        "exit"
                    ]
                    with tempfile.NamedTemporaryFile("w", encoding="ascii", suffix=".txt", delete=False, newline="\r\n") as tmp:
                        tmp.write("\r\n".join(commands))
                        tmp_path = tmp.name
                    run_isolated(["diskpart.exe", "/s", tmp_path], 15)
                success = code == 0 and "OK" in (out or "")
                if not success:
                    reasons.append((err or out or "Could not clear volume read-only flag.").strip())
            else:
                number = target["number"]
                ps_script = (
                    f"Set-Disk -Number {number} -IsOffline $false -ErrorAction SilentlyContinue; "
                    f"Set-Disk -Number {number} -IsReadOnly $false -ErrorAction SilentlyContinue;"
                )
                run_isolated(["powershell.exe", "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", ps_script], 12)

                commands = [
                    f"select disk {number}",
                    "online disk noerr",
                    "attributes disk clear readonly",
                    "exit"
                ]
                with tempfile.NamedTemporaryFile("w", encoding="ascii", suffix=".txt", delete=False, newline="\r\n") as tmp:
                    tmp.write("\r\n".join(commands))
                    tmp_path = tmp.name
                dp_code, dp_out, _ = run_isolated(["diskpart.exe", "/s", tmp_path], 15)
                output = (dp_out or "").lower()
                success = dp_code == 0 and "successfully" in output
                if not success:
                    reasons.append("DiskPart could not clear read-only attributes.")

            if success:
                self.log("SUCCESS: Write protection cleared.")
            else:
                self.log("Unlock not confirmed. Check hardware lock or controller state.", True)
        except Exception as exc:
            reasons.append(str(exc))
            self.log(f"Unlock error: {exc}", True)
        finally:
            if tmp_path:
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass
            self.last_unlock_result = {"success": success, "reasons": reasons}
            self._post("unlock_done", self.last_unlock_result)

    def show_unlock_guidance(self, reasons=None):
        details = "\n".join(f"- {item}" for item in (reasons or []) if item)
        message = (
            "Write-protection removal could not be confirmed. No formatting occurred.\n\n"
            "Check the following:\n"
            "1. Physical LOCK switch on the USB or SD adapter.\n"
            "2. Try a different USB port directly on the motherboard.\n"
            "3. Worn flash controllers permanently lock into read-only mode.\n\n"
            f"Details:\n{details[:1200]}"
        )
        messagebox.showwarning("Recovery Guidance", message)

    def start_repair(self):
        if self._busy():
            return
        target = self.drives_map.get(self.drive_var.get())
        if not target:
            messagebox.showwarning("No Target", "Scan and select a target first.")
            return

        letters = []
        if target.get("mode") == "volume":
            letters = [target["letter"]]
        else:
            raw_letters = target.get("letters", "")
            letters = [x.strip().rstrip(":") for x in raw_letters.split(",") if x.strip()]

        if not letters:
            messagebox.showwarning(
                "No Drive Letter",
                "This disk has no mounted drive letters to scan with Windows Repair.\n\n"
                "If the disk is RAW or unpartitioned, format it first."
            )
            return

        if not self._confirm_task_action(
            "Confirm Fix Errors-bad sectors",
            "Fix Errors-bad sectors",
            ", ".join(l + ":" for l in letters),
            [("Engine", "Repair-Volume + CHKDSK"), ("Next step", "Choose Standard or Deep scan in the next prompt")],
            destructive=False
        ):
            self.log("Repair cancelled by user.")
            return

        deep_scan = messagebox.askyesno(
            "Fix Errors-bad sectors",
            f"Target drive letter(s): {', '.join(l + ':' for l in letters)}\n\n"
            "Click YES for Deep Repair (fixes file system errors + scans/recovers bad sectors - slower).\n"
            "Click NO for Standard File System Repair (fast).",
            icon="question"
        )

        self.repair_running = True
        self._set_controls_state("disabled")
        self.repair_btn.configure(text="REPAIRING ERRORS...")
        mode_str = "Deep Repair (CHKDSK /R + Repair-Volume)" if deep_scan else "Standard Repair (CHKDSK /F + Repair-Volume)"
        self.log(f"Starting {mode_str} on {', '.join(l + ':' for l in letters)}...")
        threading.Thread(target=self._repair_worker, args=(letters, deep_scan), daemon=True).start()

    def _repair_worker(self, letters, deep_scan):
        try:
            for letter in letters:
                self.log(f"Checking volume {letter}:\\ ...")
                ps_flag = "-OfflineScanAndFix" if deep_scan else "-SpotFix"
                ps_cmd = (
                    f"$res = Repair-Volume -DriveLetter {letter} {ps_flag} -ErrorAction SilentlyContinue; "
                    f"if ($res) {{ Write-Output $res }}"
                )
                run_isolated(
                    ["powershell.exe", "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", ps_cmd],
                    REPAIR_TIMEOUT
                )

                chkdsk_flags = ["/r", "/x"] if deep_scan else ["/f", "/x"]
                code, out, err = run_isolated(
                    ["chkdsk.exe", f"{letter}:"] + chkdsk_flags,
                    REPAIR_TIMEOUT,
                    input_text="Y\r\n"
                )
                lines = [ln.strip() for ln in (out or "").splitlines() if ln.strip()]
                summary = " | ".join(lines[-4:]) if lines else "Completed."
                if code in (0, 1, 2):
                    self.log(f"Volume {letter}:\\ repair finished (code {code}): {summary}")
                else:
                    self.log(f"Volume {letter}:\\ CHKDSK returned code {code}: {err.strip() or summary}", True)
        except TimeoutError as exc:
            self.log(f"Repair timed out: {exc}", True)
        except Exception as exc:
            self.log(f"Repair error: {exc}", True)
        finally:
            self._post("repair_done")

    def confirm_format(self):
        if self._busy():
            return
        label = self.drive_var.get()
        target = self.drives_map.get(label)
        if not target:
            messagebox.showwarning("No Target", "Scan and select a target first.")
            return
        if target.get("system"):
            messagebox.showerror("Blocked", "System/boot drives cannot be formatted.")
            return

        fs = self.fs_var.get()
        if fs not in ALLOWED_FS:
            messagebox.showerror("Invalid File System", "Choose NTFS, exFAT, or FAT32.")
            return

        vol_label = self.label_entry.get().strip() or "JustDrive"
        vol_label = re.sub(r"[^A-Za-z0-9 _-]", "", vol_label)[:32].strip() or "JustDrive"
        if self.just_format_mode_var.get():
            vol_label = self._next_just_format_label(self.drives_map, target, fs)
        if fs == "FAT32":
            vol_label = vol_label[:11].upper() or "JUSTDRIVE"

        clean = bool(self.clean_var.get())
        if self.partition_mode_var.get() and target.get("mode") == "disk":
            clean = True
        quick = bool(self.quick_var.get())
        cluster_choice = self.cluster_var.get()
        part_style_choice = self.part_table_var.get()
        resolved_style = self._resolve_partition_style(target.get("size", 0))

        if target.get("mode") == "disk" and not clean:
            messagebox.showwarning(
                "Option Required",
                "Enable 'Wipe & rebuild partition table' to format a whole physical disk, or switch to Single-target mode."
            )
            return

        warning = (
            f"Task: Format Target\n"
            f"Target: {label}\n\n"
            f"File system: {fs}\n"
            f"Partition table: {part_style_choice} -> {resolved_style.upper()}\n"
            f"Cluster size: {cluster_choice}\n"
            f"Drive name: {vol_label}\n"
            f"Format type: {'Quick' if quick else 'Full (slow zero-fill)'}\n\n"
            "ALL DATA ON THIS TARGET WILL BE PERMANENTLY ERASED.\nContinue?"
        )
        if not messagebox.askyesno("Confirm Format", warning, icon="warning"):
            self.log("Format cancelled by user.")
            return

        self.format_running = True
        self._set_controls_state("disabled")
        self.format_btn.configure(fg_color="#475569")
        self.log(
            f"Formatting {label} as {fs} | Table: {resolved_style.upper()} ({part_style_choice}) | "
            f"Cluster: {cluster_choice} ({'Quick' if quick else 'Full'})..."
        )
        threading.Thread(
            target=self._format_worker,
            args=(target, fs, vol_label, clean, quick, resolved_style, cluster_choice),
            daemon=True
        ).start()

    def _format_worker(self, target, fs, label, clean, quick, part_style, cluster_choice):
        tmp_path = None
        timeout = QUICK_FORMAT_TIMEOUT if quick else FULL_FORMAT_TIMEOUT
        cluster_bytes = CLUSTER_SIZE_BYTES.get(cluster_choice)
        try:
            if target.get("mode") == "volume":
                letter = target["letter"]
                size_gb = target.get("size", 0) / (1024 ** 3)
                if fs == "FAT32" and size_gb > 32:
                    self.log("Volume exceeds 32 GB; using Windows format.com FAT32 engine...")
                    cmd = ["format.com", f"{letter}:", "/FS:FAT32", f"/V:{label[:11]}", "/Y"]
                    if cluster_bytes:
                        cmd.append(f"/A:{cluster_bytes}")
                    if quick:
                        cmd.append("/Q")
                    code, out, err = run_isolated(cmd, timeout)
                    if code != 0:
                        raise RuntimeError((err or out or f"format.com failed with code {code}").strip())
                else:
                    q_flag = "-Quick" if quick else ""
                    alloc_flag = f"-AllocationUnitSize {cluster_bytes}" if cluster_bytes else ""
                    ps_script = (
                        f"$ErrorActionPreference='Stop'; "
                        f"Set-Volume -DriveLetter {letter} -IsReadOnly $false -ErrorAction SilentlyContinue; "
                        f"Format-Volume -DriveLetter {letter} -FileSystem {fs} -NewFileSystemLabel '{label}' {alloc_flag} {q_flag} -Confirm:$false -Force | Out-Null; "
                        f"Write-Output 'OK'"
                    )
                    code, out, err = run_isolated(
                        ["powershell.exe", "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", ps_script],
                        timeout
                    )
                    if code != 0 or "OK" not in (out or ""):
                        raise RuntimeError(err.strip() or f"PowerShell Format-Volume failed (code {code})")
                self.log(f"SUCCESS: Volume {letter}:\\ formatted to {fs} ('{label}', cluster: {cluster_choice}).")
            else:
                number = target["number"]
                size_gb = target.get("size", 0) / (1024 ** 3)
                if not clean:
                    raise ValueError("Enable 'Wipe & rebuild partition table' to format a whole physical disk.")

                quick_str = "quick " if quick else ""
                unit_str = f" unit={cluster_choice}" if cluster_bytes else ""

                if fs == "FAT32" and size_gb > 32:
                    commands = [
                        f"select disk {number}",
                        "online disk noerr",
                        "attributes disk clear readonly noerr",
                        "clean",
                        f"convert {part_style}",
                        "create partition primary",
                        "active" if part_style == "mbr" else "rem gpt",
                        "assign",
                        "exit"
                    ]
                    with tempfile.NamedTemporaryFile("w", encoding="ascii", suffix=".txt", delete=False, newline="\r\n") as tmp:
                        tmp.write("\r\n".join(commands))
                        tmp_path = tmp.name
                    code, out, err = run_isolated(["diskpart.exe", "/s", tmp_path], QUICK_FORMAT_TIMEOUT)
                    if code != 0 or "DiskPart successfully" not in (out or ""):
                        raise RuntimeError(err.strip() or "DiskPart partitioning failed.")

                    ps_letter = (
                        f"$p = Get-Partition -DiskNumber {number} | Where-Object DriveLetter | Select-Object -First 1; "
                        f"if ($p) {{ Write-Output $p.DriveLetter }}"
                    )
                    _, l_out, _ = run_isolated(
                        ["powershell.exe", "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", ps_letter],
                        10
                    )
                    assigned = (l_out or "").strip()
                    if not assigned:
                        raise RuntimeError("Partition created, but Windows did not assign a drive letter for FAT32 formatting.")
                    cmd = ["format.com", f"{assigned}:", "/FS:FAT32", f"/V:{label[:11]}", "/Y"]
                    if cluster_bytes:
                        cmd.append(f"/A:{cluster_bytes}")
                    if quick:
                        cmd.append("/Q")
                    f_code, f_out, f_err = run_isolated(cmd, timeout)
                    if f_code != 0:
                        raise RuntimeError((f_err or f_out or "FAT32 formatting failed.").strip())
                else:
                    commands = [
                        f"select disk {number}",
                        "online disk noerr",
                        "attributes disk clear readonly noerr",
                        "clean",
                        f"convert {part_style}",
                        "create partition primary",
                        f'format fs={fs}{unit_str} {quick_str}label="{label}"',
                        "assign",
                        "exit"
                    ]
                    with tempfile.NamedTemporaryFile("w", encoding="ascii", suffix=".txt", delete=False, newline="\r\n") as tmp:
                        tmp.write("\r\n".join(commands))
                        tmp_path = tmp.name
                    code, out, err = run_isolated(["diskpart.exe", "/s", tmp_path], timeout)
                    output = (out or "").strip()
                    if code != 0 or "DiskPart successfully" not in output:
                        raise RuntimeError(err.strip() or output or "DiskPart formatting failed.")

                self.log(
                    f"SUCCESS: Disk {number} ({part_style.upper()}) wiped and formatted to {fs} "
                    f"('{label}', cluster: {cluster_choice})."
                )
        except TimeoutError as exc:
            self.log(f"Format timed out: {exc}", True)
        except Exception as exc:
            self.log(f"Format failed: {exc}", True)
        finally:
            if tmp_path:
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass
            self._post("format_done")

    def _on_close(self):
        self.closing = True
        if self._auto_scan_job is not None:
            try:
                self.after_cancel(self._auto_scan_job)
            except Exception:
                pass
        self.destroy()


class SettingsTab(ctk.CTkToplevel):
    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.title("Quick App Settings")
        self.geometry("560x390")
        self.resizable(False, False)
        self.transient(app)
        self.grab_set()
        self._saved_status_job = None

        cfg = THEMES.get(app.active_theme, THEMES[DEFAULT_THEME_NAME])
        self.configure(fg_color=cfg["panel_bg"])

        self.accent_bar = ctk.CTkFrame(self, height=8, fg_color="#7c3aed", corner_radius=0)
        self.accent_bar.pack(fill="x")

        content = ctk.CTkFrame(self, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=24, pady=20)

        self.title_label = ctk.CTkLabel(
            content,
            text="Quick App Settings",
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color=cfg["accent_text"],
        )
        self.title_label.pack(anchor="w")
        self.description_label = ctk.CTkLabel(
            content,
            text="Configure startup behavior and drive-volume shortcuts.",
            font=app.font_normal,
            text_color=cfg["muted"],
        )
        self.description_label.pack(anchor="w", pady=(3, 18))

        self.behavior_card = ctk.CTkFrame(content, fg_color=cfg["card_bg"], corner_radius=12)
        self.behavior_card.pack(fill="x")
        self.topmost_var = ctk.BooleanVar(value=app.always_on_top)
        self.startup_var = ctk.BooleanVar(value=app.startup_with_windows)
        self.context_menu_var = ctk.BooleanVar(value=app.drive_context_menu)

        self.topmost_checkbox = ctk.CTkCheckBox(
            self.behavior_card,
            text="Always on top",
            variable=self.topmost_var,
            font=app.font_bold,
            fg_color="#7c3aed",
            hover_color="#6d28d9",
        )
        self.topmost_checkbox.pack(anchor="w", padx=16, pady=(14, 8))
        self.startup_checkbox = ctk.CTkCheckBox(
            self.behavior_card,
            text="Start JustFormat with Windows",
            variable=self.startup_var,
            font=app.font_bold,
            fg_color="#7c3aed",
            hover_color="#6d28d9",
        )
        self.startup_checkbox.pack(anchor="w", padx=16, pady=8)
        self.context_menu_checkbox = ctk.CTkCheckBox(
            self.behavior_card,
            text="Add to right-click menu for drive volumes (might not always work)",
            variable=self.context_menu_var,
            font=app.font_bold,
            fg_color="#7c3aed",
            hover_color="#6d28d9",
            command=self._on_context_menu_toggled,
        )
        self.context_menu_checkbox.pack(anchor="w", padx=16, pady=(8, 14))

        footer = ctk.CTkFrame(content, fg_color="transparent")
        footer.pack(fill="x", side="bottom", pady=(18, 0))
        self.saved_status_label = ctk.CTkLabel(
            footer,
            text="",
            font=app.font_small,
            text_color="#22c55e",
        )
        self.saved_status_label.pack(side="left", anchor="w")
        self.close_btn = ctk.CTkButton(
            footer,
            text="Close",
            width=112,
            height=36,
            font=app.font_bold,
            fg_color=cfg["card_bg"],
            hover_color=cfg["header_bg"],
            command=self.close,
        )
        self.close_btn.pack(side="right", padx=(8, 0))
        self.save_btn = ctk.CTkButton(
            footer,
            text="Save Settings",
            width=142,
            height=36,
            font=app.font_bold,
            fg_color="#7c3aed",
            hover_color="#6d28d9",
            text_color="#ffffff",
            command=self.save,
        )
        self.save_btn.pack(side="right")

        self.refresh_theme()
        self.protocol("WM_DELETE_WINDOW", self.close)

    def _on_context_menu_toggled(self):
        if self.context_menu_var.get():
            message = (
                "When you save, JustFormat will add “FormatORfix by JustFormat” to the right-click "
                "menu for drive volumes. Choosing it opens JustFormat, scans in single-volume mode, "
                "and selects that drive; it never formats automatically.\n\n"
                "Windows context-menu behavior may vary. Manually opening JustFormat and choosing "
                "the target is more reliable. This checkbox only stages the change—Save Settings "
                "applies it, while Close discards it."
            )
            title = "Add Drive Right-Click Entry"
        else:
            message = (
                "When you save, JustFormat will remove its entry from the right-click menu for drive "
                "volumes. The entry remains installed until you choose Save Settings. Close discards "
                "this change."
            )
            title = "Remove Drive Right-Click Entry"
        messagebox.showinfo(title, message, parent=self)

    def refresh_theme(self):
        cfg = THEMES.get(self.app.active_theme, THEMES[DEFAULT_THEME_NAME])
        self.configure(fg_color=cfg["panel_bg"])
        self.title_label.configure(text_color=cfg["accent_text"])
        self.description_label.configure(text_color=cfg["muted"])
        self.behavior_card.configure(fg_color=cfg["card_bg"])
        for checkbox in (self.topmost_checkbox, self.startup_checkbox, self.context_menu_checkbox):
            checkbox.configure(text_color=cfg["accent_text"])
        self.close_btn.configure(
            fg_color=cfg["card_bg"],
            hover_color=cfg["header_bg"],
            text_color=cfg["accent_text"],
        )

    def save(self):
        if self.app.save_quick_settings(self):
            if self._saved_status_job is not None:
                self.after_cancel(self._saved_status_job)
            self.saved_status_label.configure(text="Settings saved")
            self._saved_status_job = self.after(1800, self._clear_saved_status)

    def _clear_saved_status(self):
        self._saved_status_job = None
        if self.winfo_exists():
            self.saved_status_label.configure(text="")

    def close(self):
        self._close()

    def _close(self):
        if self.app.settings_dialog is self:
            self.app.settings_dialog = None
        if self._saved_status_job is not None:
            self.after_cancel(self._saved_status_job)
            self._saved_status_job = None
        self.grab_release()
        self.destroy()


if __name__ == "__main__":
    if os.name != "nt":
        ctypes.windll.user32.MessageBoxW(0, "JustFormat is a Windows-only utility.", "OS Error", 0x10)
        sys.exit(1)

    if not is_admin():
        if not relaunch_as_admin():
            ctypes.windll.user32.MessageBoxW(
                0,
                "JustFormat needs administrator permission to access disks and volumes.",
                "Administrator Permission Required",
                0x10
            )
        sys.exit(0)

    try:
        app = JustFormatApp()
        app.mainloop()
    except Exception as e:
        crash_dump = "".join(traceback.format_exception(type(e), e, e.__traceback__))
        try:
            with open(_get_default_crash_log_path(), "w", encoding="utf-8") as f:
                f.write(crash_dump)
        except Exception:
            pass
        ctypes.windll.user32.MessageBoxW(0, f"Critical Error:\n\n{str(e)}\n\nCheck crash_log.txt", "JustFormat Crash", 0x10)
        sys.exit(1)
