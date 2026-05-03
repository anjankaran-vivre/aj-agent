import time
import os
import threading
import subprocess
import re

import pyautogui
import pyperclip
import win32gui
import win32con
import win32api


class WhatsAppAgent:
    """
    Handles all WhatsApp Desktop interactions.
    Contact search  → clipboard paste (Ctrl+V) — Electron search needs this
    Message typing  → character by character via pyautogui.write()
    """

    def __init__(self, speak_fn=None):
        self.speak           = speak_fn or print
        self._wa_hwnd        = None
        self._monitoring     = False
        self._monitor_thread = None
        self._last_notif     = ""
        self._wa_path        = self._find_whatsapp_exe()
        self._last_contact   = ""

    @property
    def status(self) -> str:
        if self._monitoring:
            return "online"
        if self._wa_path:
            return "idle"
        return "offline"

    # ── exe detection ──────────────────────────────────────────────────────────

    def _find_whatsapp_exe(self) -> str:
        username = os.environ.get("USERNAME", "")
        candidates = [
            rf"C:\Users\{username}\AppData\Local\WhatsApp\WhatsApp.exe",
            rf"C:\Users\{username}\AppData\Local\Programs\WhatsApp\WhatsApp.exe",
        ]
        for p in candidates:
            if os.path.exists(p):
                print(f"[WHATSAPP] EXE found: {p}")
                return p
        print("[WHATSAPP] EXE not found — using protocol handler 'whatsapp:'")
        return "whatsapp:"

    # ── window helpers ─────────────────────────────────────────────────────────

    def _get_whatsapp_hwnd(self):
        found = []

        def cb(hwnd, _):
            if win32gui.IsWindowVisible(hwnd):
                title = win32gui.GetWindowText(hwnd).strip().lower()
                if (
                    title == "whatsapp"
                    or title == "whatsapp desktop"
                    or title.startswith("whatsapp (")
                ):
                    found.append(hwnd)

        win32gui.EnumWindows(cb, None)
        return found[0] if found else None

    def _is_whatsapp_loaded(self) -> bool:
        hwnd = self._get_whatsapp_hwnd()
        if hwnd:
            self._wa_hwnd = hwnd
            return True
        return False

    def _focus_whatsapp(self) -> bool:
        """
        Bring WhatsApp to foreground.
        Click the centre of the window so Electron renderer gets focus.
        Returns True if WhatsApp is the foreground window after this.
        """
        hwnd = self._wa_hwnd or self._get_whatsapp_hwnd()
        if not hwnd:
            return False

        try:
            # Restore if minimised
            if win32gui.GetWindowPlacement(hwnd)[1] == win32con.SW_SHOWMINIMIZED:
                win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
                time.sleep(0.5)

            win32gui.BringWindowToTop(hwnd)
            win32gui.SetForegroundWindow(hwnd)
            time.sleep(0.6)

            # Click centre — forces Electron to accept keyboard focus
            rect = win32gui.GetWindowRect(hwnd)
            cx   = (rect[0] + rect[2]) // 2
            cy   = (rect[1] + rect[3]) // 2
            pyautogui.click(cx, cy)
            time.sleep(0.5)

            ok = win32gui.GetForegroundWindow() == hwnd
            print(f"[WHATSAPP] Focus {'✓ confirmed' if ok else '✗ failed'}")
            return ok

        except Exception as e:
            print(f"[WHATSAPP] Focus error: {e}")
            return False

    # ── open & wait ────────────────────────────────────────────────────────────

    def _ensure_whatsapp_open(self, timeout: int = 35) -> bool:
        if self._is_whatsapp_loaded():
            print("[WHATSAPP] Already open.")
            return True

        print("[WHATSAPP] Launching WhatsApp …")
        try:
            if self._wa_path == "whatsapp:":
                os.startfile("whatsapp:")
            else:
                subprocess.Popen([self._wa_path])
        except Exception as e:
            print(f"[WHATSAPP] Launch error: {e}")
            return False

        deadline = time.time() + timeout
        while time.time() < deadline:
            time.sleep(1)
            if self._is_whatsapp_loaded():
                print("[WHATSAPP] Window ready — settling 3s …")
                time.sleep(3)
                return True

        print("[WHATSAPP] Timed out.")
        return False

    # ── paste helper ───────────────────────────────────────────────────────────

    def _paste_text(self, text: str):
        """
        Put text in clipboard and paste with Ctrl+V.
        Used for search box — Electron search needs paste, not keystrokes.
        """
        pyperclip.copy(text)
        time.sleep(0.2)
        pyautogui.hotkey("ctrl", "v")
        time.sleep(0.3)

    # ── type helper ───────────────────────────────────────────────────────────

    def _type_text(self, text: str, interval: float = 0.05):
        """
        Type text character by character using pyautogui.write().
        Used for message box — works reliably once the input box is focused.
        Falls back to paste if text has non-ASCII characters.
        """
        try:
            # pyautogui.write only handles ASCII safely
            text.encode('ascii')
            pyautogui.write(text, interval=interval)
        except UnicodeEncodeError:
            # Non-ASCII (Hindi, emoji etc) → paste
            print("[WHATSAPP] Non-ASCII detected — using paste for message")
            self._paste_text(text)

    # ── click message input box ────────────────────────────────────────────────

    def _click_message_box(self) -> bool:
        """
        Click the message input area at the bottom of WhatsApp window.
        Tries multiple Y positions to handle different window sizes.
        """
        hwnd = self._wa_hwnd or self._get_whatsapp_hwnd()
        if not hwnd:
            return False

        rect = win32gui.GetWindowRect(hwnd)
        w    = rect[2] - rect[0]
        h    = rect[3] - rect[1]

        for y_pct in [0.93, 0.90, 0.95, 0.88]:
            mx = rect[0] + w // 2
            my = rect[1] + int(h * y_pct)
            pyautogui.click(mx, my)
            time.sleep(0.5)

            if win32gui.GetForegroundWindow() == hwnd:
                print(f"[WHATSAPP] Message box clicked at y={y_pct*100:.0f}%")
                return True

        # Last resort — press Tab to move focus to message box
        print("[WHATSAPP] Clicking failed — trying Tab key")
        pyautogui.press("tab")
        time.sleep(0.4)
        return True

    # ── send message ───────────────────────────────────────────────────────────

    def send_message(self, contact: str, message: str) -> dict:
        if not contact:
            return {"message": "Who should I message on WhatsApp?"}

        print(f"\n[WHATSAPP] ════ Sending to '{contact}': '{message}' ════")
        self.speak(f"Opening WhatsApp to message {contact}")

        # ── 1. Make sure WhatsApp is open ─────────────────────────────────────
        if not self._ensure_whatsapp_open(timeout=35):
            return {"error": "WhatsApp did not open in time."}

        # ── 2. Focus WhatsApp ─────────────────────────────────────────────────
        self._focus_whatsapp()
        time.sleep(0.5)

        try:
            # ── 3. Escape any open panel ──────────────────────────────────────
            pyautogui.press("escape")
            time.sleep(0.5)
            pyautogui.press("escape")   # double escape to be sure
            time.sleep(0.4)

            # ── 4. Open search with Ctrl+F ────────────────────────────────────
            print("[WHATSAPP] Opening search bar …")
            pyautogui.hotkey("ctrl", "f")
            time.sleep(1.5)             # wait for search box to appear

            # ── 5. Clear any previous search text ────────────────────────────
            pyautogui.hotkey("ctrl", "a")
            time.sleep(0.3)
            pyautogui.press("delete")
            time.sleep(0.3)

            # ── 6. Paste contact name into search box ─────────────────────────
            #       PASTE not type — Electron search box needs Ctrl+V
            print(f"[WHATSAPP] Pasting contact name: '{contact}'")
            self._paste_text(contact)
            time.sleep(2.5)             # wait for search results

            # ── 7. Press Enter to open first result ───────────────────────────
            pyautogui.press("enter")
            time.sleep(2.0)             # wait for chat panel to open

            # ── 8. Focus WhatsApp again (chat opening may shift focus) ─────────
            self._focus_whatsapp()
            time.sleep(0.5)

            # ── 9. Click the message input box ────────────────────────────────
            print("[WHATSAPP] Clicking message input box …")
            self._click_message_box()
            time.sleep(0.6)

            # ── 10. Type & send message ───────────────────────────────────────
            if message:
                print(f"[WHATSAPP] Typing message: '{message}'")
                self._type_text(message, interval=0.05)
                time.sleep(0.5)

                pyautogui.press("enter")
                time.sleep(0.3)

                self._last_contact = contact
                self.speak(f"Message sent to {contact}")
                return {"message": f"Sent '{message}' to {contact} on WhatsApp."}
            else:
                self._last_contact = contact
                self.speak(f"Opened chat with {contact}")
                return {"message": f"Opened chat with {contact} on WhatsApp."}

        except Exception as e:
            print(f"[WHATSAPP] Error: {e}")
            return {"error": f"WhatsApp error: {e}"}

    # ── notification monitor ───────────────────────────────────────────────────

    def start_notification_monitor(self):
        if self._monitoring:
            return
        self._monitoring     = True
        self._monitor_thread = threading.Thread(
            target=self._notification_loop, daemon=True
        )
        self._monitor_thread.start()
        print("[WHATSAPP] Notification monitor started.")

    def stop_notification_monitor(self):
        self._monitoring = False
        print("[WHATSAPP] Notification monitor stopped.")

    def _notification_loop(self):
        prev_title = ""
        while self._monitoring:
            time.sleep(3)
            try:
                hwnd = self._get_whatsapp_hwnd()
                if not hwnd:
                    continue
                title = win32gui.GetWindowText(hwnd)
                if title != prev_title:
                    prev_title = title
                    self._handle_title_change(title)
            except Exception as e:
                print(f"[WHATSAPP] Monitor error: {e}")

    def _handle_title_change(self, title: str):
        match = re.search(r"\((\d+)\)", title)
        if match:
            count = int(match.group(1))
            word  = "messages" if count > 1 else "message"
            alert = f"You have {count} new {word} on WhatsApp."
            if alert != self._last_notif:
                self._last_notif = alert
                print(f"[WHATSAPP] 🔔 {alert}")
                self.speak(alert)
        else:
            self._last_notif = ""


# ── singleton ─────────────────────────────────────────────────────────────────
whatsapp_agent = WhatsAppAgent()