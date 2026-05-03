import tkinter as tk
from tkinter import ttk
import threading
import time
import math
import random
import psutil
import datetime
import asyncio
import traceback

from core.natural_tts import natural_tts
from core.wake_word import wake_listener
from core.whisper_engine import whisper_engine
from core.wake_trainer import wake_trainer
from core.command_parser import command_parser
from core.executor import executor
from services.ai_service import ai_service
from services.intent_parser import intent_parser
from core.dixa_manager import dixa_manager

STATE_IDLE = "idle"
STATE_LISTENING = "listening"
STATE_PROCESSING = "processing"
STATE_SPEAKING = "speaking"
STATE_SLEEP = "sleep"

class AJAnimations(tk.Canvas):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        self.configure(bg="#0a0a0f", highlightthickness=0)
        self.width, self.height = 700, 450
        self.state = STATE_SLEEP
        self.angle = 0
        self.breath = 0.5
        self.breath_dir = 1
        self.particles = []
        self.bind("<Configure>", self.on_resize)

    def on_resize(self, event):
        self.width = event.width
        self.height = event.height

    def set_state(self, state):
        self.state = state

    def start(self):
        self.running = True
        threading.Thread(target=self.animate, daemon=True).start()

    def stop(self):
        self.running = False

    def animate(self):
        while self.running:
            self.draw()
            self.angle += 1
            self.breath += 0.008 * self.breath_dir
            if self.breath >= 1:
                self.breath = 1
                self.breath_dir = -1
            elif self.breath <= 0.4:
                self.breath = 0.4
                self.breath_dir = 1

            if self.state == STATE_LISTENING:
                if random.random() < 0.3:
                    self.particles.append({
                        'x': random.randint(50, self.width - 50),
                        'y': self.height + 10,
                        'vy': random.uniform(-6, -3),
                        'life': random.randint(50, 100),
                        'color': random.choice(["#00ffff", "#00ff88", "#ff00ff"])
                    })

            for p in self.particles[:]:
                p['y'] += p['vy']
                p['life'] -= 1
                if p['life'] <= 0 or p['y'] < 0:
                    self.particles.remove(p)

            time.sleep(1/30)

    def draw(self):
        self.delete("all")
        cx, cy = self.width // 2, self.height // 2

        for i in range(0, self.width, 40):
            self.create_line(i, 0, i, self.height, fill="#0a1520", width=1)
        for i in range(0, self.height, 40):
            self.create_line(0, i, self.width, i, fill="#0a1520", width=1)

        for p in self.particles:
            self.create_oval(p['x']-2, p['y']-2, p['x']+2, p['y']+2, fill=p['color'], outline="")

        colors = {STATE_SLEEP: "#334455", STATE_IDLE: "#00ffff", STATE_LISTENING: "#00ff88",
                 STATE_PROCESSING: "#ffaa00", STATE_SPEAKING: "#ff4444"}
        color = colors.get(self.state, "#00ffff")

        b = self.breath
        size = 30 + int(b * 20)

        for i in range(3, 0, -1):
            gs = size + i * 15
            self.create_oval(cx-gs, cy-gs, cx+gs, cy+gs, outline=color, width=2)

        pts = []
        for i in range(6):
            a = math.radians(60 * i - 30)
            pts.append((cx + size * math.cos(a), cy + size * math.sin(a)))

        self.create_polygon(pts, fill=color, outline="#ffffff", width=2)
        self.create_text(cx, cy, text="DX", fill="#000000", font=("Consolas", 16, "bold"))

        for i in range(3):
            r = 55 + i * 35 + int(b * 20)
            c = ["#005555", "#007777", "#009999"][i]
            self.create_oval(cx-r, cy-r, cx+r, cy+r, outline=c, width=1)

            if self.state == STATE_LISTENING:
                for j in range(4):
                    a = math.radians(self.angle * 3 + j * 90)
                    x = cx + r * math.cos(a)
                    y = cy + r * math.sin(a)
                    self.create_oval(x-3, y-3, x+3, y+3, fill="#00ff88", outline="")

        if self.state == STATE_LISTENING:
            self.create_text(cx, cy + 90, text="Listening...", fill="#00ff88", font=("Consolas", 12))

        if self.state == STATE_PROCESSING:
            for i in range(8):
                a = self.angle + i * 45
                r = math.radians(a)
                x1, y1 = cx + 70 * math.cos(r), cy + 70 * math.sin(r)
                x2, y2 = cx + 95 * math.cos(r), cy + 95 * math.sin(r)
                self.create_line(x1, y1, x2, y2, fill="#ff00ff", width=2)

        if self.state == STATE_SPEAKING:
            self.create_text(cx, cy + 90, text="Speaking...", fill="#ff4444", font=("Consolas", 12))

        if self.state == STATE_SLEEP:
            self.create_text(cx, cy + 100, text="Say 'Hey Dixa' to wake me", fill="#445566", font=("Consolas", 10, "italic"))


class SystemPanel(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.configure(bg="#1a1a2e")
        self.labels = {}
        self.setup()

    def setup(self):
        tk.Label(self, text="SYSTEM", font=("Consolas", 9, "bold"),
               bg="#1a1a2e", fg="#00ffff").pack(pady=(0, 5))

        f = tk.Frame(self, bg="#1a1a2e")
        f.pack(fill="both", expand=True)

        items = [("CPU", "cpu"), ("RAM", "ram"), ("TIME", "time"), ("DISK", "disk"), ("NET", "net")]

        for i, (lbl, key) in enumerate(items):
            r, c = i // 2, i % 2
            fr = tk.Frame(f, bg="#1a1a2e")
            fr.grid(row=r, column=c, padx=6, pady=3, sticky="nsew")

            tk.Label(fr, text=lbl, font=("Consolas", 8), bg="#1a1a2e", fg="#667788").pack(anchor="w")

            self.labels[key] = tk.Label(fr, text="--", font=("Consolas", 11, "bold"),
                                     bg="#1a1a2e", fg="#00ff88")
            self.labels[key].pack(anchor="w")

        f.rowconfigure(0, weight=1)
        f.columnconfigure(0, weight=1)
        f.columnconfigure(1, weight=1)

    def update(self):
        try:
            self.labels["cpu"].configure(text=f"{psutil.cpu_percent():.0f}%")
            self.labels["ram"].configure(text=f"{psutil.virtual_memory().percent:.0f}%")
            self.labels["time"].configure(text=datetime.datetime.now().strftime("%H:%M:%S"))
            self.labels["disk"].configure(text=f"{psutil.disk_usage('/').percent:.0f}%")
            self.labels["net"].configure(text=f"{psutil.net_io_counters().bytes_sent / 1024 / 1024:.1f}MB")
        except:
            pass
        self.after(1500, self.update)


class AgentsPanel(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.configure(bg="#1a1a2e")
        self.setup()

    def setup(self):
        tk.Label(self, text="AGENTS", font=("Consolas", 9, "bold"),
               bg="#1a1a2e", fg="#ff00ff").pack(pady=(5, 5))

        agents = [
            ("system", "Apps, commands"),
            ("browser", "Web search"),
            ("media", "Spotify, volume"),
            ("memory", "Context"),
            ("whatsapp", "Messaging"),
            ("system", "File ops")
        ]

        for name, desc in agents:
            f = tk.Frame(self, bg="#0a0a15", pady=1)
            f.pack(fill="x", padx=4)

            tk.Label(f, text="●", font=("Consolas", 8), bg="#0a0a15", fg="#00ff88").pack(side="left")
            tk.Label(f, text=name, font=("Consolas", 9), bg="#0a0a15", fg="#00ffff").pack(side="left", padx=3)
            tk.Label(f, text=desc, font=("Consolas", 7), bg="#0a0a15", fg="#556677").pack(side="right")


class LogPanel(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.configure(bg="#1a1a2e")
        self.setup()

    def setup(self):
        tk.Label(self, text="ACTIVITY", font=("Consolas", 9, "bold"),
               bg="#1a1a2e", fg="#00ffff").pack(pady=(5, 5))

        sb = tk.Scrollbar(self)
        sb.pack(side="right", fill="y")

        self.box = tk.Listbox(self, font=("Consolas", 8), bg="#0a0a15",
                           fg="#8899aa", selectbackground="#1a1a2e",
                           highlightthickness=0, borderwidth=0)
        self.box.pack(fill="both", expand=True)

        sb.config(command=self.box.yview)
        self.box.config(yscrollcommand=sb.set)

    def add(self, text):
        ts = datetime.datetime.now().strftime("%H:%M:%S")
        self.box.insert(0, f"[{ts}] {text}")
        if self.box.size() > 50:
            self.box.delete(50)


class SettingsPanel(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.configure(bg="#1a1a2e")
        self.setup()

    def setup(self):
        tk.Label(self, text="SETTINGS", font=("Consolas", 9, "bold"),
               bg="#1a1a2e", fg="#ffaa00").pack(pady=(5, 5))

        # Voice settings
        tk.Label(self, text="Voice Rate:", font=("Consolas", 8), bg="#1a1a2e", fg="#667788").pack(anchor="w", padx=10)
        self.rate_var = tk.DoubleVar(value=1.0)
        tk.Scale(self, from_=0.5, to=2.0, resolution=0.1, orient="horizontal", variable=self.rate_var,
                 bg="#1a1a2e", fg="#00ff88", troughcolor="#0a0a15").pack(fill="x", padx=10)

        # Wake word sensitivity
        tk.Label(self, text="Wake Sensitivity:", font=("Consolas", 8), bg="#1a1a2e", fg="#667788").pack(anchor="w", padx=10)
        self.sens_var = tk.DoubleVar(value=0.5)
        tk.Scale(self, from_=0.1, to=1.0, resolution=0.1, orient="horizontal", variable=self.sens_var,
                 bg="#1a1a2e", fg="#00ff88", troughcolor="#0a0a15").pack(fill="x", padx=10)

        # Listen timeout
        tk.Label(self, text="Listen Timeout (sec):", font=("Consolas", 8), bg="#1a1a2e", fg="#667788").pack(anchor="w", padx=10)
        self.timeout_var = tk.IntVar(value=15)
        tk.Scale(self, from_=5, to=30, orient="horizontal", variable=self.timeout_var,
                 bg="#1a1a2e", fg="#00ff88", troughcolor="#0a0a15").pack(fill="x", padx=10)

        # Sleep delay
        tk.Label(self, text="Sleep Delay (sec):", font=("Consolas", 8), bg="#1a1a2e", fg="#667788").pack(anchor="w", padx=10)
        self.sleep_delay_var = tk.IntVar(value=30)
        tk.Scale(self, from_=10, to=120, orient="horizontal", variable=self.sleep_delay_var,
                 bg="#1a1a2e", fg="#00ff88", troughcolor="#0a0a15").pack(fill="x", padx=10)

        # Listen delay (pause before listening)
        tk.Label(self, text="Listen Delay (sec):", font=("Consolas", 8), bg="#1a1a2e", fg="#667788").pack(anchor="w", padx=10)
        self.listen_delay_var = tk.DoubleVar(value=1.5)
        tk.Scale(self, from_=0.5, to=5.0, resolution=0.5, orient="horizontal", variable=self.listen_delay_var,
                 bg="#1a1a2e", fg="#00ff88", troughcolor="#0a0a15").pack(fill="x", padx=10)

        # Conversation delay
        tk.Label(self, text="Conversation Delay (sec):", font=("Consolas", 8), bg="#1a1a2e", fg="#667788").pack(anchor="w", padx=10)
        self.conversation_delay_var = tk.DoubleVar(value=2.0)
        tk.Scale(self, from_=0.5, to=5.0, resolution=0.5, orient="horizontal", variable=self.conversation_delay_var,
                 bg="#1a1a2e", fg="#00ff88", troughcolor="#0a0a15").pack(fill="x", padx=10)


class AJAssistant:
    def __init__(self, root):
        self.root = root
        self.root.title("◈ Dixa - AI Assistant")
        self.root.geometry("1000x700")
        self.root.configure(bg="#0a0a0f")
        self.root.minsize(800, 600)

        self.state = STATE_SLEEP
        self.wake_enabled = False
        self.fullscreen = False
        self.last_activity = time.time()
        self.inactivity_timeout = 30
        self.listen_timeout = 15
        self.listen_delay = 1.5
        self.conversation_delay = 2.0

        self.setup_ui()
        self.setup_handlers()
        self.root.after(500, self.init_system)

    def setup_ui(self):
        main = tk.Frame(self.root, bg="#0a0a0f")
        main.pack(fill="both", expand=True)

        top = tk.Frame(main, bg="#0a0a0f", height=40)
        top.pack(fill="x", padx=10, pady=5)

        tk.Label(top, text="◈ Dixa", font=("Consolas", 14, "bold"),
                 bg="#0a0a0f", fg="#00ffff").pack(side="left")

        self.status_dot = tk.Label(top, text="●", font=("Arial", 12),
                                   bg="#0a0a0f", fg="#445566")
        self.status_dot.pack(side="left", padx=5)

        self.status_label = tk.Label(top, text="Initializing...",
                                    font=("Consolas", 10), bg="#0a0a0f", fg="#667788")
        self.status_label.pack(side="left", padx=10)

        tk.Label(top, text="Whisper:", font=("Consolas", 9),
               bg="#0a0a0f", fg="#556677").pack(side="left", padx=(20, 0))

        self.whisper_status = tk.Label(top, text="READY", font=("Consolas", 9, "bold"),
               bg="#0a0a0f", fg="#00ff88")
        self.whisper_status.pack(side="left")

        tk.Button(top, text="⛶", font=("Arial", 10), command=self.toggle_fullscreen,
                  bg="#1a1a2e", fg="#00ffff", relief="flat", width=2).pack(side="right", padx=2)

        tk.Button(top, text="✕", font=("Arial", 10), command=self.on_close,
                  bg="#1a1a2e", fg="#ff4444", relief="flat", width=2).pack(side="right")

        content = tk.Frame(main, bg="#0a0a0f")
        content.pack(fill="both", expand=True, padx=10, pady=5)

        left = tk.Frame(content, bg="#1a1a2e", width=200)
        left.pack(side="left", fill="y")
        left.pack_propagate(False)

        self.sys_panel = SystemPanel(left)
        self.sys_panel.pack(fill="x", padx=6, pady=4)

        self.agents_panel = AgentsPanel(left)
        self.agents_panel.pack(fill="x", padx=6, pady=4)

        self.settings_panel = SettingsPanel(left)
        self.settings_panel.pack(fill="x", padx=6, pady=4)

        self.log_panel = LogPanel(left)
        self.log_panel.pack(fill="both", expand=True, padx=6, pady=4)

        center = tk.Frame(content, bg="#1a1a2e")
        center.pack(side="left", fill="both", expand=True, padx=5)

        self.anim = AJAnimations(center)
        self.anim.pack(fill="both", expand=True)

        right = tk.Frame(content, bg="#1a1a2e", width=180)
        right.pack(side="right", fill="y")
        right.pack_propagate(False)

        self.setup_right(right)

        viz = tk.Frame(main, bg="#1a1a2e", height=50)
        viz.pack(fill="x", padx=10, pady=5)
        viz.pack_propagate(False)

        self.viz = tk.Canvas(viz, bg="#0a0a0f", highlightthickness=0)
        self.viz.pack(fill="both", expand=True, padx=12, pady=5)

        ctrl = tk.Frame(main, bg="#0a0a0f", height=50)
        ctrl.pack(fill="x", padx=10, pady=5)
        ctrl.pack_propagate(False)

        self.listen_btn = tk.Button(ctrl, text="🎤 MANUAL LISTEN", command=self.manual_listen,
                                  font=("Consolas", 10, "bold"), bg="#1a1a2e", fg="#00ff88",
                                  activebackground="#00ff88", activeforeground="#0a0a0f",
                                  relief="flat", padx=12, pady=6)
        self.listen_btn.pack(side="left", padx=10)

        self.wake_btn = tk.Button(ctrl, text="🔊 ON", command=self.toggle_wake,
                                font=("Consolas", 9), bg="#1a1a2e", fg="#00ff88",
                                activebackground="#00ff88", activeforeground="#0a0a0f",
                                relief="flat", padx=10, pady=6)
        self.wake_btn.pack(side="left", padx=5)

        for lbl, act in [
            ("⏰", lambda: self.speak_time()),
            ("💻", lambda: self.speak_cpu()),
            ("🔊", self.test_voice),
            ("📊", lambda: self.speak_stats())
        ]:
            tk.Button(ctrl, text=lbl, command=act, font=("Arial", 14), bg="#1a1a2e", fg="#667788",
                     activebackground="#667788", activeforeground="#0a0a0f",
                     relief="flat", width=3, pady=6).pack(side="left", padx=3)

    def setup_right(self, parent):
        tk.Label(parent, text="QUICK", font=("Consolas", 9, "bold"),
                 bg="#1a1a2e", fg="#00ffff").pack(pady=(8, 5))

        frame = tk.Frame(parent, bg="#1a1a2e")
        frame.pack(fill="both", expand=True, padx=6)

        cmds = [
            ("Open Chrome", "app"),
            ("Search", "web"),
            ("Time", "clock"),
            ("Screenshot", "capture"),
            ("Joke", "funny"),
            ("Weather", "weather"),
            ("News", "news"),
            ("Music", "media")
        ]

        for cmd, d in cmds:
            f = tk.Frame(frame, bg="#0a0a15", pady=1)
            f.pack(fill="x")
            tk.Label(f, text=cmd, font=("Consolas", 9), bg="#0a0a15", fg="#00ffff").pack(side="left", padx=4)
            tk.Label(f, text=d, font=("Consolas", 7), bg="#0a0a15", fg="#556677").pack(side="right", padx=4)

        tk.Label(parent, text="TRAIN", font=("Consolas", 9, "bold"),
                bg="#1a1a2e", fg="#ff8800").pack(pady=(10, 5))

        tk.Button(parent, text="🎤 Train Wake", command=self.train_wake_word,
                font=("Consolas", 9), bg="#1a1a2e", fg="#ff8800",
                relief="flat", padx=8, pady=4).pack(pady=2)

    def setup_handlers(self):
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.root.bind("<F11>", lambda e: self.toggle_fullscreen())
        self.root.bind("<Escape>", lambda e: self.toggle_fullscreen())

    def speak_and_then(self, text, callback=None, delay_ms=200):
        natural_tts.speak(text)

        if callback is None:
            return

        def wait_for_speech():
            while natural_tts.is_speaking():
                time.sleep(0.05)
            if delay_ms:
                time.sleep(delay_ms / 1000)
            self.root.after(0, callback)

        threading.Thread(target=wait_for_speech, daemon=True).start()

    def init_system(self):
        self.set_state(STATE_SPEAKING)
        self.anim.start()
        self.viz_animate()
        self.sys_panel.update()
        self.start_inactivity_tracker()

        self.log("[START] Dixa starting...")

        print("[SPEECH] Initializing...")
        try:
            whisper_engine["load"]("base")
            self.log("[SPEECH] Ready")
        except Exception as e:
            print("[SPEECH] Failed: " + str(e))

        self.log("[AI] Service ready")
        self.log("[AGENTS] Loaded")

        self.welcome_and_listen()

    def welcome_and_listen(self):
        self.log("[START] Starting Dixa...")

        self.set_state(STATE_LISTENING)
        self.update_status("Say 'hey a' or 'hey j'...")

        # Enable wake mode automatically
        if not self.wake_enabled:
            self.wake_enabled = True
            self.wake_btn.configure(text="👂 LISTENING", fg="#00ff88")
            wake_listener.set_callback(self.on_wake)
            wake_listener.start()
            self.log("[WAKE] Auto-enabled")

        # Speak and start listening after speech finishes
        self.speak_and_then("Hello Boss! I'm Dixa. how can we help you today?", self.listen_first_command, delay_ms=1000)

    def listen_first_command(self):
        self.log(f"[LISTEN] Waiting for command ({self.listen_timeout} sec)...")
        self.update_status("Listening...")
        
        def delayed_listen():
            time.sleep(self.listen_delay)
            text = whisper_engine["listen"](duration=self.listen_timeout)
            if text:
                self.root.after(0, lambda: self.process_command(text))
            else:
                self.root.after(0, lambda: self.no_command_first())

        threading.Thread(target=delayed_listen, daemon=True).start()

    def no_command_first(self):
        self.log("[YOU] (no response)")
        self.set_state(STATE_LISTENING)
        self.update_status("Listening...")
        self.speak_and_then(
            "I didn't hear anything. Say your command.",
            lambda: threading.Thread(target=self.retry_listen, daemon=True).start()
        )

    def log(self, text):
        if hasattr(self, 'log_panel'):
            self.log_panel.add(text)
        print(text)

    def toggle_wake(self):
        self.wake_enabled = not self.wake_enabled

        if self.wake_enabled:
            self.wake_btn.configure(text="👂 LISTENING", fg="#00ff88")
            self.log("[WAKE] Enabled")

            wake_listener.set_callback(self.on_wake)
            wake_listener.start()
            self.set_state(STATE_IDLE)
            self.update_status("Say 'Hey Dixa' to wake me")
        else:
            self.wake_btn.configure(text="🔇 OFF", fg="#667788")
            wake_listener.stop()
            self.set_state(STATE_SLEEP)
            self.update_status("Sleep mode")

    def on_wake(self, wake, full_text):
        self.root.after(0, lambda: self.wake_detected(wake, full_text))

    def wake_detected(self, wake, text):
        self.log(f"[WAKE] {text}")
        self.reset_activity()
        self.set_state(STATE_LISTENING)
        self.update_status("I'm listening...")
        
        def delayed_wake():
            time.sleep(self.listen_delay)
            self.root.after(0, lambda: self.speak_and_then("Yes boss? I'm listening.", self.listen_command, delay_ms=200))
        
        threading.Thread(target=delayed_wake, daemon=True).start()

    def listen_command(self):
        self.reset_activity()
        self.log(f"[LISTEN] Waiting for command ({self.listen_timeout} sec)...")
        self.update_status("Listening...")
        
        def delayed_listen():
            time.sleep(self.listen_delay)
            text = whisper_engine["listen"](duration=self.listen_timeout)
            if text:
                self.root.after(0, lambda: self.process_command(text))
            else:
                self.root.after(0, lambda: self.no_command())

        threading.Thread(target=delayed_listen, daemon=True).start()

    def manual_listen(self):
        if self.state == STATE_LISTENING:
            return

        self.set_state(STATE_LISTENING)
        self.update_status("Listening...")

        threading.Thread(target=self.do_listen, daemon=True).start()

    def do_listen(self):
        text = whisper_engine["listen"](duration=self.listen_timeout)

        if text:
            self.root.after(0, lambda: self.process_command(text))
        else:
            self.root.after(0, lambda: self.no_command())

    def no_command(self):
        self.log("[YOU] (no response)")
        self.set_state(STATE_LISTENING)
        self.update_status("Listening...")
        self.speak_and_then(
            "I didn't hear anything. Please try again.",
            lambda: threading.Thread(target=self.retry_listen, daemon=True).start()
        )

    def retry_listen(self):
        text = whisper_engine["listen"](duration=self.listen_timeout)
        if text:
            self.root.after(0, lambda: self.process_command(text))
        else:
            self.root.after(0, lambda: self.go_sleep())

    def process_command(self, text):
        text = text.lower().strip()
        self.log(f"[YOU] {text}")
        self.update_status(f"You said: {text}")

        self.set_state(STATE_PROCESSING)

        if "hey dixa" in text or "hello dixa" in text or "dixa" in text:
            text = text.replace("hey dixa", "").replace("hello dixa", "").replace("dixa", "").strip()
            if not text:
                self.set_state(STATE_LISTENING)
                self.update_status("Listening...")
                self.speak_and_then("I'm listening. Say a command.", self.manual_listen, delay_ms=100)
                return

        self.set_state(STATE_PROCESSING)
        self.update_status("Thinking...")

        self.log("[INTENT] Using AI to parse...")
        try:
            intent_result = intent_parser.parse(text)
            self.log(f"[INTENT] {intent_result}")

            if intent_result:
                self.log("[EXEC] Running command...")
                result = executor.execute(intent_result)
                self.log(f"[RESULT] {result}")

                if result:
                    self.speak_and_then(result, lambda: self._continue_conversation())
                else:
                    self.speak_and_then("Command executed.", lambda: self._continue_conversation())
            else:
                self.speak_and_then("I didn't understand that command.", lambda: self._continue_conversation())

        except Exception as e:
            self.log(f"[ERROR] {str(e)}")
            self.speak_and_then("Something went wrong.", lambda: self._continue_conversation())

    def _continue_conversation(self):
        delay = self.conversation_delay
        if hasattr(self, 'settings_panel'):
            delay = self.settings_panel.conversation_delay_var.get()
        
        time.sleep(delay)
        self.listen_command()

    def speak_time(self):
        now = datetime.datetime.now()
        time_str = now.strftime("%I %M %p")
        self.speak_and_then(f"It's {time_str}", lambda: self.set_state(STATE_IDLE))

    def speak_cpu(self):
        cpu = psutil.cpu_percent()
        self.speak_and_then(f"CPU is at {int(cpu)} percent", lambda: self.set_state(STATE_IDLE))

    def speak_stats(self):
        cpu = psutil.cpu_percent()
        ram = psutil.virtual_memory().percent
        disk = psutil.disk_usage('/').percent
        self.speak_and_then(f"CPU {int(cpu)}%, RAM {int(ram)}%, Disk {int(disk)}%", lambda: self.set_state(STATE_IDLE))

    def test_voice(self):
        self.speak_and_then("Hello! I am Dixa. How can I help you?", lambda: self.set_state(STATE_IDLE))

    def train_wake_word(self):
        self.log("[TRAIN] Starting wake word training...")
        self.speak_and_then("Training mode. I will record 10 samples. Please say hey dixa clearly each time.", wake_trainer.start_training)

    def go_sleep(self):
        self.set_state(STATE_SLEEP)
        self.update_status("Sleep mode")

    def request_sleep(self):
        sleep_delay = 30
        if hasattr(self, 'settings_panel'):
            sleep_delay = self.settings_panel.sleep_delay_var.get()
        
        self.log(f"[SLEEP] Going to sleep in {sleep_delay} seconds...")
        
        def delayed_sleep():
            time.sleep(sleep_delay)
            if self.state == STATE_IDLE:
                self.root.after(0, self.go_sleep)
        threading.Thread(target=delayed_sleep, daemon=True).start()

    def reset_activity(self):
        self.last_activity = time.time()

    def start_inactivity_tracker(self):
        def check_inactivity():
            if time.time() - self.last_activity > self.inactivity_timeout:
                self.go_sleep()
            self.root.after(30000, check_inactivity)
        check_inactivity()

    def update_status(self, text):
        self.status_label.configure(text=text)
        colors = {STATE_SLEEP: "#445566", STATE_IDLE: "#00ffff", STATE_LISTENING: "#00ff88",
                 STATE_PROCESSING: "#ffaa00", STATE_SPEAKING: "#ff4444"}
        color = colors.get(self.state, "#00ffff")
        self.status_dot.configure(fg=color)

    def set_state(self, state):
        self.state = state
        self.anim.set_state(state)
        self.update_status("")

    def toggle_fullscreen(self):
        self.fullscreen = not self.fullscreen
        self.root.attributes("-fullscreen", self.fullscreen)

    def on_close(self):
        self.anim.stop()
        wake_listener.stop()
        self.root.destroy()

    def viz_animate(self):
        self.viz.delete("all")
        w, h = self.viz.winfo_width(), self.viz.winfo_height()
        if w > 1:
            for i in range(0, w, 20):
                self.viz.create_line(i, 0, i, h, fill="#0a1520", width=1)
            for i in range(0, h, 20):
                self.viz.create_line(0, i, w, i, fill="#0a1520", width=1)

            # Add some dynamic elements
            for i in range(10):
                x = random.randint(0, w)
                y = random.randint(0, h)
                self.viz.create_oval(x-2, y-2, x+2, y+2, fill="#00ff88", outline="")

        self.root.after(2000, self.viz_animate)


if __name__ == "__main__":
    root = tk.Tk()
    app = AJAssistant(root)
    root.mainloop()