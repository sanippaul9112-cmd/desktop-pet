import os
import subprocess
import webbrowser
from datetime import datetime
import psutil
import pyautogui

pyautogui.FAILSAFE = False


def open_app_or_url(target: str) -> str:
    """Open an application, file, folder, or URL."""
    t = target.strip()
    if t.startswith(("http://", "https://", "www.")):
        url = t if t.startswith("http") else f"https://{t}"
        webbrowser.open(url)
        return f"Opened URL: {url}"

    app_map = {
        "chrome": "chrome",
        "edge": "msedge",
        "notepad": "notepad",
        "calculator": "calc",
        "calc": "calc",
        "paint": "mspaint",
        "cmd": "cmd",
        "powershell": "powershell",
        "explorer": "explorer",
        "vscode": "code",
        "code": "code",
        "task manager": "taskmgr",
        "settings": "start ms-settings:",
    }
    cmd = app_map.get(t.lower(), t)
    try:
        os.startfile(cmd)
        return f"Opened: {target}"
    except Exception:
        subprocess.Popen(cmd, shell=True)
        return f"Launched: {target}"


def control_volume(action: str, steps: int = 5) -> str:
    """action: 'up', 'down', or 'mute'."""
    act = action.lower()
    if act == "mute":
        pyautogui.press("volumemute")
        return "Toggled mute."
    key = "volumeup" if act == "up" else "volumedown"
    for _ in range(max(1, steps)):
        pyautogui.press(key)
    return f"Volume {act} by {steps} steps."


def control_media(action: str) -> str:
    """action: 'playpause', 'next', 'prev', 'stop'."""
    mapping = {
        "playpause": "playpause",
        "play": "playpause",
        "pause": "playpause",
        "next": "nexttrack",
        "prev": "prevtrack",
        "previous": "prevtrack",
        "stop": "stop",
    }
    key = mapping.get(action.lower(), "playpause")
    pyautogui.press(key)
    return f"Media action: {action}"


def set_brightness(level: int) -> str:
    """Set screen brightness (0-100) via PowerShell WMI."""
    lvl = max(0, min(100, int(level)))
    cmd = (
        f"(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods)"
        f".WmiSetBrightness(1,{lvl})"
    )
    subprocess.run(["powershell", "-Command", cmd], capture_output=True)
    return f"Brightness set to {lvl}%."


def take_screenshot() -> str:
    desktop = os.path.join(os.path.expanduser("~"), "Desktop")
    fname = f"vyre_screenshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
    path = os.path.join(desktop, fname)
    img = pyautogui.screenshot()
    img.save(path)
    return f"Screenshot saved to {path}"


def type_text(text: str) -> str:
    pyautogui.write(text, interval=0.03)
    return f"Typed text: {text}"


def press_hotkey(keys: str) -> str:
    """Press comma-separated keys, e.g. 'ctrl,c' or 'alt,tab'."""
    parts = [k.strip() for k in keys.split(",") if k.strip()]
    pyautogui.hotkey(*parts)
    return f"Pressed hotkey: {'+'.join(parts)}"


def system_power(action: str) -> str:
    """action: 'lock', 'sleep', 'restart', 'shutdown'."""
    act = action.lower()
    if act == "lock":
        subprocess.run("rundll32.exe user32.dll,LockWorkStation", shell=True)
        return "Screen locked."
    elif act == "sleep":
        subprocess.run("rundll32.exe powrprof.dll,SetSuspendState 0,1,0", shell=True)
        return "Going to sleep."
    elif act == "restart":
        subprocess.run("shutdown /r /t 5", shell=True)
        return "Restarting in 5 seconds."
    elif act == "shutdown":
        subprocess.run("shutdown /s /t 5", shell=True)
        return "Shutting down in 5 seconds."
    return f"Unknown power action: {action}"


def get_system_info() -> str:
    cpu = psutil.cpu_percent(interval=0.5)
    ram = psutil.virtual_memory().percent
    disk = psutil.disk_usage("C:\\").percent
    bat = psutil.sensors_battery()
    bat_str = f"{bat.percent}% ({'Charging' if bat.power_plugged else 'On Battery'})" if bat else "N/A"
    return f"CPU: {cpu}%, RAM: {ram}%, Disk C: {disk}%, Battery: {bat_str}"


def run_shell_command(command: str) -> str:
    res = subprocess.run(
        ["powershell", "-Command", command],
        capture_output=True,
        text=True,
        timeout=15,
    )
    out = (res.stdout or res.stderr or "Done.").strip()
    return out[:1000]


def close_app(app_name: str) -> str:
    """Close a running Windows application by process name."""
    name = app_name.strip().lower().replace(".exe", "")
    aliases = {"chrome": "chrome", "edge": "msedge", "vscode": "Code", "code": "Code", "notepad": "notepad", "calc": "CalculatorApp"}
    proc = aliases.get(name, name)
    subprocess.run(["taskkill", "/F", "/IM", f"{proc}.exe"], capture_output=True)
    return f"Closed {app_name}."


def manage_window(action: str) -> str:
    """action: 'minimize_all', 'switch', 'close_current', 'maximize'."""
    act = action.lower()
    if act == "minimize_all":
        pyautogui.hotkey("win", "d")
        return "Minimized all windows."
    elif act == "switch":
        pyautogui.hotkey("alt", "tab")
        return "Switched window."
    elif act == "close_current":
        pyautogui.hotkey("alt", "f4")
        return "Closed current window."
    elif act == "maximize":
        pyautogui.hotkey("win", "up")
        return "Maximized current window."
    return f"Unknown window action: {action}"


def create_folder(folder_path: str) -> str:
    """Create a folder at the given path (supports Desktop/Downloads shortcuts)."""
    p = folder_path.strip()
    if p.lower().startswith("desktop\\") or p.lower().startswith("desktop/"):
        p = os.path.join(os.path.expanduser("~"), p)
    os.makedirs(p, exist_ok=True)
    return f"Created folder: {p}"


def write_and_open_file(
    filename: str,
    content: str,
    location: str = "Desktop",
    file_type: str = "",
    open_in_notepad: bool = True,
) -> str:
    """Write code or text to a file with chosen extension/type at Desktop/Documents/Downloads or custom path and open in Notepad."""
    fname = filename.strip()
    if file_type and not fname.lower().endswith(file_type.lower().lstrip("*")):
        ext = file_type.strip()
        if not ext.startswith("."):
            ext = "." + ext
        if "." not in fname:
            fname += ext

    loc = location.strip()
    home = os.path.expanduser("~")
    if loc.lower() in ("desktop", "downloads", "documents"):
        base_dir = os.path.join(home, loc.capitalize())
    else:
        base_dir = loc
    os.makedirs(base_dir, exist_ok=True)
    filepath = os.path.join(base_dir, fname)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)
    if open_in_notepad:
        subprocess.Popen(["notepad.exe", filepath])
    return f"Saved '{fname}' to {filepath} and opened in Notepad."


def archive_unused_files(
    source_drive: str = "D:\\",
    dest_folder: str = "C:\\Unused_Files_Archive",
    days: int = 90,
) -> str:
    """Find files on source_drive unused for `days` (default 90) and move them to dest_folder, skipping all software/system files."""
    import shutil
    import time

    cutoff = time.time() - (days * 86400)
    skip_dirs = {
        "program files", "program files (x86)", "windows", "$recycle.bin",
        "system volume information", "appdata", ".git", "node_modules",
        "__pycache__", "venv", "runtime",
    }
    skip_exts = {".exe", ".dll", ".sys", ".msi", ".bat", ".cmd", ".ini", ".lnk"}
    os.makedirs(dest_folder, exist_ok=True)
    moved = 0

    for root, dirs, files in os.walk(source_drive):
        dirs[:] = [d for d in dirs if d.lower() not in skip_dirs]
        for fname in files:
            if os.path.splitext(fname)[1].lower() in skip_exts:
                continue
            src = os.path.join(root, fname)
            try:
                if os.path.getatime(src) < cutoff and os.path.getmtime(src) < cutoff:
                    dst = os.path.join(dest_folder, fname)
                    if os.path.exists(dst):
                        base, ext = os.path.splitext(fname)
                        dst = os.path.join(dest_folder, f"{base}_{int(time.time())}{ext}")
                    shutil.move(src, dst)
                    moved += 1
            except Exception:
                continue
    return f"Moved {moved} unused files (older than {days} days) from {source_drive} to {dest_folder} without touching software files."
