import subprocess
import webbrowser
import os
import time
import datetime
import urllib.parse
import random

import pyautogui
import pygetwindow as gw
import win32gui
import win32con
import win32api

# ── correct import path ───────────────────────────────────────────────────────
from agents.whatsapp_agent import whatsapp_agent


class Executor:
    """
    Central command dispatcher.
    Receives a parsed-intent dict and routes to the correct handler.
    speak_fn is injected by main.py so responses go through the UI TTS.
    """

    def __init__(self, speak_fn=None):
        self.speak      = speak_fn or print
        self.opened_app = None

        # Wire speak_fn into whatsapp_agent so it uses the same TTS
        whatsapp_agent.speak = self.speak

        # Track the notepad edit control hwnd (child window, not main window)
        # None = no notepad open yet
        self._notepad_hwnd      = None   # main notepad window
        self._notepad_edit_hwnd = None   # inner edit control (where text goes)

        username = os.environ.get("USERNAME", "")
        self.apps: dict[str, str] = {
            "notepad":     "notepad.exe",
            "calculator":  "calc.exe",
            "chrome":      r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            "browser":     r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            "explorer":    "explorer.exe",
            "cmd":         "cmd.exe",
            "powershell":  "powershell.exe",
            "vscode":      rf"C:\Users\{username}\AppData\Local\Programs\Microsoft VS Code\Code.exe",
            "music":       r"C:\Program Files\Windows Media Player\wmplayer.exe",
            "word":        r"C:\Program Files\Microsoft Office\root\Office16\WINWORD.EXE",
            "excel":       r"C:\Program Files\Microsoft Office\root\Office16\EXCEL.EXE",
            "whatsapp":    whatsapp_agent._wa_path,
        }

    # ── dispatcher ─────────────────────────────────────────────────────────────

    def execute(self, command: dict) -> str:
        action = (command.get("intent") or command.get("action", "")).strip()
        print(f"[EXEC] action='{action}' | {command}")

        handlers = {
            "open_app":         lambda: self._open_app(command.get("target", "")),
            "close_app":        lambda: self._close_app(command.get("target", "")),
            "minimize_app":     lambda: self._minimize_app(command.get("target", "")),
            "write_notepad":    lambda: self._write_notepad(
                                    command.get("text", ""),
                                    same_file=command.get("same_file", False),
                                ),
            "open_and_write":   lambda: self._open_and_write(command.get("text", "")),
            "search":           lambda: self._search(
                                    command.get("text", "")
                                    or command.get("query", "")
                                ),
            "screenshot":       lambda: self._screenshot(),
            "tell_time":        lambda: self._tell_time(),
            "tell_date":        lambda: self._tell_date(),
            "tell_joke":        lambda: self._tell_joke(),
            "weather":          lambda: self._weather(),
            "shutdown":         lambda: self._shutdown(),
            "restart":          lambda: self._restart(),
            "whatsapp_message": lambda: self._whatsapp_message(
                                    command.get("contact", ""),
                                    command.get("text", ""),
                                ),
        }

        handler = handlers.get(action)
        if handler:
            return handler()

        fallback = command.get("text", "")
        print(f"[EXEC] Unknown action '{action}' — echoing: {fallback}")
        return fallback or f"I don't know how to handle '{action}'."

    # ── app control ────────────────────────────────────────────────────────────

    def _open_app(self, app_name: str) -> str:
        if not app_name:
            return "Which application should I open?"

        app_name = app_name.lower().strip()

        for key, path in self.apps.items():
            if key in app_name or app_name in key:
                try:
                    os.startfile(path)
                    self.opened_app = key
                    return f"Opening {key}."
                except Exception as e:
                    print(f"[EXEC] startfile failed for '{key}': {e}")
                    try:
                        subprocess.Popen(path, shell=True)
                        self.opened_app = key
                        return f"Opening {key}."
                    except Exception as e2:
                        return f"Could not open {key}: {e2}"

        # Generic fallback
        try:
            subprocess.Popen(app_name, shell=True)
            self.opened_app = app_name
            return f"Opening {app_name}."
        except Exception as e:
            return f"Couldn't open '{app_name}': {e}"

    def _close_app(self, app_name: str) -> str:
        app_name = (app_name or self.opened_app or "").lower().strip()
        if not app_name:
            return "Which app should I close?"

        if "notepad" in app_name:
            self._notepad_hwnd      = None
            self._notepad_edit_hwnd = None

        try:
            for win in gw.getAllWindows():
                if app_name in win.title.lower():
                    win.close()
                    return f"Closing {app_name}."
        except Exception:
            pass

        result = subprocess.run(
            f"taskkill /IM {app_name}.exe /F",
            shell=True, capture_output=True, text=True
        )
        return (
            f"Closed {app_name}."
            if result.returncode == 0
            else f"Could not close '{app_name}'."
        )

    def _minimize_app(self, app_name: str) -> str:
        app_name = (app_name or self.opened_app or "").lower().strip()
        if not app_name:
            return "Which app should I minimize?"

        try:
            for win in gw.getAllWindows():
                if app_name in win.title.lower():
                    win.minimize()
                    return f"Minimized {app_name}."
        except Exception as e:
            return f"Could not minimize {app_name}: {e}"

        return f"Window '{app_name}' not found."

    # ── notepad window helpers ─────────────────────────────────────────────────

    def _find_notepad_hwnd(self):
        """Return hwnd of the most recently opened visible Notepad main window."""
        hwnds = []

        def cb(hwnd, _):
            if win32gui.IsWindowVisible(hwnd):
                title = win32gui.GetWindowText(hwnd)
                # Works for classic Notepad ("Untitled - Notepad")
                # and Windows 11 Notepad ("Notepad")
                if "Notepad" in title or "notepad" in title.lower():
                    hwnds.append(hwnd)

        win32gui.EnumWindows(cb, None)
        return hwnds[-1] if hwnds else None

    def _get_notepad_edit_hwnd(self, main_hwnd: int):
        """
        Get the child Edit control inside Notepad where text is actually typed.

        Classic Notepad  → class "Edit"
        Windows 11 Notepad → class "RichEditD2DPT" inside a chain of children
        We walk all children and grab the first Edit-like control.
        """
        edit_hwnd = [None]

        def cb(hwnd, _):
            if edit_hwnd[0]:
                return  # already found
            cls = win32gui.GetClassName(hwnd)
            print(f"[NOTEPAD] Child class: {cls}")
            if cls in ("Edit", "RichEditD2DPT", "RICHEDIT50W", "RichEdit20W"):
                edit_hwnd[0] = hwnd

        win32gui.EnumChildWindows(main_hwnd, cb, None)
        return edit_hwnd[0]

    def _is_hwnd_alive(self, hwnd) -> bool:
        """Check if a window handle is still valid and visible."""
        if not hwnd:
            return False
        try:
            return bool(win32gui.IsWindow(hwnd) and win32gui.IsWindowVisible(hwnd))
        except Exception:
            return False

    def _focus_notepad(self, main_hwnd: int):
        """Bring Notepad to front and focus its edit area."""
        win32gui.ShowWindow(main_hwnd, win32con.SW_RESTORE)
        win32gui.SetForegroundWindow(main_hwnd)
        time.sleep(0.6)

    def _type_into_edit(self, edit_hwnd: int, text: str, interval: float = 0.04):
        """
        Type text into a Notepad edit control character by character
        using WM_CHAR sent directly to the edit hwnd.
        This mimics real keystrokes — no clipboard involved.
        """
        WM_CHAR = 0x0102
        print(f"[NOTEPAD] Typing {len(text)} chars into edit hwnd={edit_hwnd}")
        for char in text:
            # Handle newline properly
            if char == '\n':
                # Send Enter key via WM_KEYDOWN + WM_KEYUP
                VK_RETURN = 0x0D
                win32api.SendMessage(edit_hwnd, 0x0100, VK_RETURN, 0)  # WM_KEYDOWN
                win32api.SendMessage(edit_hwnd, 0x0101, VK_RETURN, 0)  # WM_KEYUP
            else:
                win32api.SendMessage(edit_hwnd, WM_CHAR, ord(char), 0)
            time.sleep(interval)

    def _move_cursor_to_end(self, edit_hwnd: int):
        """Move caret to end of text in the edit control."""
        # EM_SETSEL with -1,-1 moves to end, then EM_SCROLLCARET
        EM_SETSEL     = 0x00B1
        EM_SCROLLCARET = 0x00B7
        win32api.SendMessage(edit_hwnd, EM_SETSEL, -1, -1)
        win32api.SendMessage(edit_hwnd, EM_SCROLLCARET, 0, 0)
        time.sleep(0.1)

    # ── notepad write ──────────────────────────────────────────────────────────

    def _open_and_write(self, text: str) -> str:
        """
        Always opens a BRAND NEW Notepad window and writes text into it.
        Tracks the new hwnd so future 'write in same file' goes here.
        Intent: open_and_write
        """
        if not text:
            return "What should I write?"

        print(f"[EXEC] Opening NEW Notepad → writing: {text}")

        # Remember old hwnd so we can detect the NEW one
        old_hwnd = self._notepad_hwnd

        subprocess.Popen("notepad.exe")

        # Poll for a NEW notepad window (different from old_hwnd)
        main_hwnd = None
        for attempt in range(14):
            time.sleep(0.5)
            found = self._find_notepad_hwnd()
            if found and found != old_hwnd:
                main_hwnd = found
                print(f"[EXEC] New Notepad hwnd={main_hwnd} (attempt {attempt + 1})")
                break

        if not main_hwnd:
            # Last resort — take whatever notepad exists
            main_hwnd = self._find_notepad_hwnd()

        if not main_hwnd:
            return "Notepad did not open in time."

        # Give Notepad a moment to fully render its child controls
        time.sleep(0.5)

        # Find the edit control child
        edit_hwnd = self._get_notepad_edit_hwnd(main_hwnd)
        if not edit_hwnd:
            print("[NOTEPAD] Edit control not found — falling back to pyautogui")
            return self._fallback_type(main_hwnd, text, new_window=True)

        print(f"[NOTEPAD] Edit hwnd={edit_hwnd}")

        # Save for future "write in same file"
        self._notepad_hwnd      = main_hwnd
        self._notepad_edit_hwnd = edit_hwnd

        self._focus_notepad(main_hwnd)
        self._move_cursor_to_end(edit_hwnd)
        self._type_into_edit(edit_hwnd, text)

        return f"Written in Notepad: {text}"

    def _write_notepad(self, text: str, same_file: bool = False) -> str:
        """
        Write text into Notepad.

        same_file=False (default):
            → Always opens a NEW Notepad window.

        same_file=True (user said "write in same file"):
            → Writes into the SAME Notepad we last used.
            → Adds a newline before the new text.
            → If that window was closed, opens a new one automatically.
        """
        if not text:
            return "What should I write?"

        if same_file and self._is_hwnd_alive(self._notepad_hwnd):
            # ── Append to existing notepad on a new line ──────────────
            print(f"[EXEC] Writing into SAME Notepad hwnd={self._notepad_hwnd}")

            main_hwnd = self._notepad_hwnd
            edit_hwnd = self._notepad_edit_hwnd

            # Re-fetch edit hwnd in case it changed
            if not self._is_hwnd_alive(edit_hwnd):
                edit_hwnd = self._get_notepad_edit_hwnd(main_hwnd)
                self._notepad_edit_hwnd = edit_hwnd

            if not edit_hwnd:
                print("[NOTEPAD] Edit control lost — fallback")
                return self._fallback_type(main_hwnd, "\n" + text, new_window=False)

            self._focus_notepad(main_hwnd)
            self._move_cursor_to_end(edit_hwnd)

            # Send newline then text
            self._type_into_edit(edit_hwnd, "\n" + text)

            return f"Written in same file (new line): {text}"

        else:
            # ── Open a NEW Notepad ────────────────────────────────────
            return self._open_and_write(text)

    def _fallback_type(self, main_hwnd: int, text: str, new_window: bool) -> str:
        """
        Last-resort fallback using pyautogui.write() when we can't find
        the edit control hwnd.  Still types char by char, no clipboard.
        """
        print("[NOTEPAD] Using pyautogui fallback typing")
        self._focus_notepad(main_hwnd)

        # Click centre of window
        rect = win32gui.GetWindowRect(main_hwnd)
        cx   = (rect[0] + rect[2]) // 2
        cy   = (rect[1] + rect[3]) // 2
        pyautogui.click(cx, cy)
        time.sleep(0.3)

        pyautogui.hotkey("ctrl", "end")   # go to end
        time.sleep(0.2)

        # Type character by character
        pyautogui.write(text, interval=0.04)

        prefix = "Written in Notepad" if new_window else "Written in same file"
        return f"{prefix}: {text}"

    # ── WhatsApp — delegates entirely to whatsapp_agent ───────────────────────

    def _whatsapp_message(self, contact: str, message: str) -> str:
        result = whatsapp_agent.send_message(contact=contact, message=message)
        return result.get("message") or result.get("error", "WhatsApp error.")

    # ── web search ─────────────────────────────────────────────────────────────

    def _search(self, query: str) -> str:
        if not query:
            return "What should I search for?"
        encoded = urllib.parse.quote_plus(query)
        webbrowser.open(f"https://www.google.com/search?q={encoded}")
        return f"Searching for {query}."

    # ── screenshot ─────────────────────────────────────────────────────────────

    def _screenshot(self) -> str:
        try:
            ts       = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"screenshot_{ts}.png"
            pyautogui.screenshot(filename)
            return f"Screenshot saved as {filename}."
        except Exception as e:
            return f"Screenshot error: {e}"

    # ── time / date / joke / weather ───────────────────────────────────────────

    def _tell_time(self) -> str:
        now = datetime.datetime.now().strftime("%I:%M %p")
        return f"The current time is {now}."

    def _tell_date(self) -> str:
        today = datetime.datetime.now().strftime("%A, %d %B %Y")
        return f"Today is {today}."

    def _tell_joke(self) -> str:
        jokes = [
            "Why don't scientists trust atoms? Because they make up everything!",
            "Why did the computer go to the doctor? Because it had a virus!",
            "I told my computer I needed a break. Now it won't stop sending me KitKat ads.",
            "Why do programmers prefer dark mode? Because light attracts bugs!",
            "How many programmers does it take to change a light bulb? None — that's a hardware problem.",
        ]
        return random.choice(jokes)

    def _weather(self) -> str:
        return "I don't have live weather access yet. Try asking Google!"

    # ── system ─────────────────────────────────────────────────────────────────

    def _shutdown(self) -> str:
        os.system('shutdown /s /t 60 /c "Shutting down in 60 seconds"')
        return "Shutting down in 60 seconds."

    def _restart(self) -> str:
        os.system('shutdown /r /t 60 /c "Restarting in 60 seconds"')
        return "Restarting in 60 seconds."


# ── singleton ──────────────────────────────────────────────────────────────────
executor = Executor()