import speech_recognition as sr
import threading
import time

# All accepted wake phrases (add more as needed)
WAKE_PHRASES = [
    "hey dixa", "hello dixa", "hi dixa", "dixa",
    "hey diksha", "hello diksha", "hi diksha", "diksha",
    "hey diksa", "hello diksa", "diksa",
    "ok dixa", "yeah dixa", "yo dixa",
]

# Words that alone are enough to trigger wake
WAKE_KEYWORDS = ["dixa", "diksa", "diksha", "diksa", "dikhsa","dikhsha"]


def _is_wake_phrase(text: str) -> bool:
    """Return True if text contains a wake phrase or keyword."""
    t = text.lower().strip()

    # Exact / substring match against full phrases
    for phrase in WAKE_PHRASES:
        if phrase in t:
            return True

    # Single-keyword match (handles "dixa, open chrome" etc.)
    for kw in WAKE_KEYWORDS:
        if kw in t.split():
            return True

    return False


class WakeListener:
    def __init__(self):
        self.recognizer = sr.Recognizer()
        self.microphone = sr.Microphone()

        self.is_listening = False
        self.callback = None
        self.thread = None
        self.mic_ready = False
        self.last_detection_time = 0  # cooldown tracking
        self.detection_cooldown = 2.0  # 2 second cooldown after detection

        # Tune for continuous listening — better balance for wake word detection
        self.recognizer.pause_threshold = 0.5  # shorter silence gap for faster detection
        self.recognizer.energy_threshold = 200  # lower threshold to catch more audio
        self.recognizer.dynamic_energy_threshold = True
        self.recognizer.phrase_threshold = 0.3  # less strict phrase validation

        try:
            with self.microphone as source:
                self.recognizer.adjust_for_ambient_noise(source, duration=1)
            self.mic_ready = True
            print("[WAKE] Microphone ready")
        except Exception as e:
            print(f"[WAKE] Mic error: {e}")

    def set_callback(self, callback):
        self.callback = callback

    def start(self):
        if self.is_listening or not self.mic_ready:
            return
        self.is_listening = True
        self.thread = threading.Thread(target=self._listen_loop, daemon=True)
        self.thread.start()
        print("[WAKE] ✓ Listening for 'Hey Dixa'...")

    def stop(self):
        self.is_listening = False
        print("[WAKE] Stopped")

    def _listen_loop(self):
        """Continuous loop — listens in short bursts, checks for wake phrase."""
        while self.is_listening:
            try:
                with self.microphone as source:
                    # Shorter timeout for more responsive wake word detection
                    audio = self.recognizer.listen(
                        source,
                        timeout=1.5,  # shorter timeout = faster detection
                        phrase_time_limit=3   # shorter max phrase = faster response
                    )

                # Run recognition in a thread so we never block the loop
                threading.Thread(
                    target=self._check_audio,
                    args=(audio,),
                    daemon=True
                ).start()

            except sr.WaitTimeoutError:
                # Silence — keep looping
                continue
            except Exception as e:
                if self.is_listening:
                    print(f"[WAKE] Loop error: {e}")
                    time.sleep(0.2)  # shorter retry delay

    def _check_audio(self, audio):
        """Check a captured audio chunk for the wake phrase."""
        if not self.is_listening:
            return
        
        # Check cooldown — prevent double-triggering from echoes/TTS output
        current_time = time.time()
        if current_time - self.last_detection_time < self.detection_cooldown:
            return  # skip detection during cooldown
        
        try:
            # Try English with US locale for better recognition
            text = self.recognizer.recognize_google(audio, language="en-US")
            if _is_wake_phrase(text):
                print(f"[WAKE] ✓ Detected: '{text}'")
                self.is_listening = False
                self.last_detection_time = current_time  # set cooldown
                if self.callback:
                    self.callback("dixa", text)
                return
        except sr.UnknownValueError:
            pass  # couldn't understand — try Hindi
        except sr.RequestError as e:
            print(f"[WAKE] Google Speech error: {e}")
            return
        except Exception as e:
            pass
        
        # Try Hindi as fallback
        try:
            text = self.recognizer.recognize_google(audio, language="hi-IN")
            if text and _is_wake_phrase(text):
                print(f"[WAKE] ✓ Detected (HI): '{text}'")
                self.is_listening = False
                self.last_detection_time = current_time  # set cooldown
                if self.callback:
                    self.callback("dixa", text)
        except:
            pass  # ignore errors

    def listen_for_command(self, timeout=8) -> str | None:
        """
        Called AFTER wake word is detected.
        Listens for the actual command and returns transcribed text.
        Tries English then Hindi.
        """
        print("[LISTEN] Waiting for your command...")

        try:
            with self.microphone as source:
                # Re-calibrate quickly in case environment changed
                self.recognizer.adjust_for_ambient_noise(source, duration=0.3)
                audio = self.recognizer.listen(
                    source,
                    timeout=timeout,
                    phrase_time_limit=10
                )

            # Try English
            try:
                text = self.recognizer.recognize_google(audio, language="en-IN")
                if text:
                    print(f"[LISTEN] Got (EN): '{text}'")
                    return text
            except sr.UnknownValueError:
                pass

            # Try Hindi
            try:
                text = self.recognizer.recognize_google(audio, language="hi-IN")
                if text:
                    print(f"[LISTEN] Got (HI): '{text}'")
                    return text
            except sr.UnknownValueError:
                pass

        except sr.WaitTimeoutError:
            print("[LISTEN] Timeout — no speech detected")
        except Exception as e:
            print(f"[LISTEN] Error: {e}")

        return None


wake_listener = WakeListener()