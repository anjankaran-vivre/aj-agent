"""
whisper_engine.py — Speech recognition using Google Speech API.
Whisper is not used (too slow for real-time commands on this hardware).
"""
import speech_recognition as sr

_recognizer: sr.Recognizer | None = None
_microphone: sr.Microphone | None = None


def load_whisper(model_size="tiny") -> bool:
    """Initialize Google Speech recognizer (model_size param kept for API compat)."""
    global _recognizer, _microphone
    try:
        print("[SPEECH] Initializing speech recognition...")
        _recognizer = sr.Recognizer()
        _microphone = sr.Microphone()

        _recognizer.pause_threshold = 0.6
        _recognizer.dynamic_energy_threshold = True

        with _microphone as source:
            _recognizer.adjust_for_ambient_noise(source, duration=0.8)

        print("[SPEECH] Ready — English & Hindi supported")
        return True
    except Exception as e:
        print(f"[SPEECH] Init error: {e}")
        return False


def listen_once(duration: int = 10) -> str | None:
    """
    Listen for a single utterance and return transcribed text.
    Tries English (en-IN) first, then Hindi (hi-IN).
    Returns None if nothing is detected.
    """
    global _recognizer, _microphone

    if _recognizer is None:
        load_whisper()

    print(f"[SPEECH] Listening...")

    try:
        with _microphone as source:
            audio = _recognizer.listen(source, timeout=5, phrase_time_limit=duration)

        # Try English
        try:
            text = _recognizer.recognize_google(audio, language="en-IN")
            if text:
                print(f"[SPEECH] Heard (EN): {text}")
                return text
        except sr.UnknownValueError:
            pass

        # Try Hindi
        try:
            text = _recognizer.recognize_google(audio, language="hi-IN")
            if text:
                print(f"[SPEECH] Heard (HI): {text}")
                return text
        except sr.UnknownValueError:
            pass

        print("[SPEECH] Could not understand speech")
        return None

    except sr.WaitTimeoutError:
        print("[SPEECH] Timeout — no speech detected")
        return None
    except Exception as e:
        print(f"[SPEECH] Error: {e}")
        return None


# Module-level interface (used by other modules)
whisper_engine = {
    "load":       load_whisper,
    "listen":     listen_once,
    "transcribe": lambda a: None,   # stub — not used
}