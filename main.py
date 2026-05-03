#!/usr/bin/env python3
"""
Dixa AI Assistant — Main Entry Point
"""

import sys
import os
import tkinter as tk

# ── path setup ────────────────────────────────────────────────────────────────
sys.path.insert(0, os.path.dirname(__file__))

# ── imports ───────────────────────────────────────────────────────────────────
from ui.app import AJAssistant
from core.executor import executor                 # singleton
from agents.whatsapp_agent import whatsapp_agent   # singleton


def main():
    # ── 1. Tkinter root ───────────────────────────────────────────────────────
    root = tk.Tk()

    # ── 2. Build UI ───────────────────────────────────────────────────────────
    app = AJAssistant(root)

    # ── 3. Resolve TTS speak function ────────────────────────────────────────
    from core.natural_tts import natural_tts
    speak_fn = natural_tts.speak

    # ── 4. Wire speak_fn into executor & whatsapp_agent ──────────────────────
    executor.speak       = speak_fn
    whatsapp_agent.speak = speak_fn

    # ── 5. Expose executor to UI ──────────────────────────────────────────────
    app.executor = executor

    # ── 6. Start WhatsApp notification monitor ────────────────────────────────
    whatsapp_agent.start_notification_monitor()

    # ── 7. Agent status at boot ───────────────────────────────────────────────
    print("[MAIN] Agents status:")
    print(f"       whatsapp  → {whatsapp_agent.status}")
    print(f"       executor  → ready")

    # ── 8. Graceful shutdown ──────────────────────────────────────────────────
    def on_close():
        print("[MAIN] Shutting down …")
        whatsapp_agent.stop_notification_monitor()
        app.anim.stop()
        from core.wake_word import wake_listener
        wake_listener.stop()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_close)

    # ── 9. Run ────────────────────────────────────────────────────────────────
    print("[MAIN] Dixa is running.")
    root.mainloop()


if __name__ == "__main__":
    main()