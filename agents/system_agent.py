import os
import subprocess
import pyautogui
import psutil
import datetime
import time
import win32gui
import win32con


class SystemAgent:
    def __init__(self):
        self.name = "system"
        self.apps = {
            "notepad":    "notepad.exe",
            "calculator": "calc.exe",
            "chrome":     r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            "browser":    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            "explorer":   "explorer.exe",
            "cmd":        "cmd.exe",
            "powershell": "powershell.exe",
            "vscode":     "code.exe",
            "spotify":    "spotify.exe",
            "discord":    "discord.exe",
            "telegram":   "telegram.exe",
        }

    async def execute(self, action: str, params: dict = None) -> dict:
        params = params or {}

        if action == "open_app":
            return await self._open_app(params.get("target") or params.get("app"))

        if action in ("write_notepad", "open_and_write"):
            return await self._write_notepad(params.get("text", ""))

        if action == "run_command":
            return await self._run_command(params.get("command"))

        if action == "screenshot":
            return await self._screenshot()

        if action == "get_info":
            return await self._get_system_info()

        if action == "volume":
            return await self._volume(params.get("action") or params.get("direction"))

        return {"error": f"Unknown action: {action}"}

    # ─────────────────────────────────────────────
    #  Open app
    # ─────────────────────────────────────────────
    async def _open_app(self, app_name: str) -> dict:
        if not app_name:
            return {"error": "Which application?"}
        app_name = app_name.lower().strip()
        path = self.apps.get(app_name)
        if path:
            try:
                subprocess.Popen(path)
                return {"message": f"Opening {app_name}..."}
            except Exception as e:
                return {"error": str(e)}
        try:
            subprocess.Popen(app_name, shell=True)
            return {"message": f"Opening {app_name}..."}
        except Exception as e:
            return {"error": f"Could not find {app_name}: {e}"}

    # ─────────────────────────────────────────────
    #  Notepad — fresh window, win32gui focus, direct type
    # ─────────────────────────────────────────────
    async def _write_notepad(self, text: str) -> dict:
        if not text:
            return {"error": "What should I write?"}

        print(f"[SYSTEM] Opening fresh Notepad and writing: {text}")

        subprocess.Popen("notepad.exe")

        hwnd = None
        for attempt in range(10):
            time.sleep(0.5)
            hwnd = self._find_notepad_hwnd()
            if hwnd:
                print(f"[SYSTEM] Notepad hwnd={hwnd} on attempt {attempt + 1}")
                break

        if not hwnd:
            return {"error": "Notepad did not open in time."}

        win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
        win32gui.SetForegroundWindow(hwnd)
        time.sleep(0.5)

        rect = win32gui.GetWindowRect(hwnd)
        cx = (rect[0] + rect[2]) // 2
        cy = (rect[1] + rect[3]) // 2
        pyautogui.click(cx, cy)
        time.sleep(0.3)

        pyautogui.write(text, interval=0.04)

        return {"message": f"Written: {text}"}

    def _find_notepad_hwnd(self):
        hwnds = []

        def callback(hwnd, _):
            if win32gui.IsWindowVisible(hwnd):
                if "Notepad" in win32gui.GetWindowText(hwnd):
                    hwnds.append(hwnd)

        win32gui.EnumWindows(callback, None)
        return hwnds[-1] if hwnds else None

    # ─────────────────────────────────────────────
    #  Other actions
    # ─────────────────────────────────────────────
    async def _run_command(self, command: str) -> dict:
        if not command:
            return {"error": "No command provided"}
        try:
            result = subprocess.run(command, shell=True, capture_output=True, text=True)
            return {"message": "Command executed", "output": result.stdout[:500]}
        except Exception as e:
            return {"error": str(e)}

    async def _screenshot(self) -> dict:
        try:
            filename = f"screenshot_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            pyautogui.screenshot(filename)
            return {"message": f"Screenshot saved: {filename}"}
        except Exception as e:
            return {"error": str(e)}

    async def _get_system_info(self) -> dict:
        cpu  = psutil.cpu_percent()
        mem  = psutil.virtual_memory()
        disk = psutil.disk_usage("C:")
        return {
            "message": f"CPU: {cpu}% | RAM: {mem.percent}% | Disk: {disk.percent}%",
            "cpu": cpu, "ram": mem.percent, "disk": disk.percent,
        }

    async def _volume(self, direction: str) -> dict:
        if direction == "up":
            for _ in range(3):
                pyautogui.press("volumeup")
            return {"message": "Volume up"}
        if direction == "down":
            for _ in range(3):
                pyautogui.press("volumedown")
            return {"message": "Volume down"}
        if direction == "mute":
            pyautogui.press("volumemute")
            return {"message": "Muted"}
        return {"message": "Volume adjusted"}


system_agent = SystemAgent()