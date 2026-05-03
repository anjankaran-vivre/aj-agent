import random
import datetime
import re
from core.memory_db import add_memory, get_memories, add_reminder, get_reminders
from services.intent_parser import intent_parser   # AI-powered parser

# ── Fallback keyword map (only used when AI is unavailable / confidence too low) ──
KEYWORD_FALLBACK = {
    "open":       ["open", "launch", "start", "run", "kholo", "chalao"],
    "close":      ["close", "quit", "exit", "shut down", "band karo"],
    "minimize":   ["minimize", "hide", "chota karo"],
    "search":     ["search", "find", "look up", "google", "dhundo"],
    "time":       ["what time", "time", "kitna baj", "samay"],
    "date":       ["what date", "date", "aaj kya date", "tarikh"],
    "joke":       ["joke", "funny", "haas", "joke sunao"],
    "weather":    ["weather", "temperature", "mausam"],
    "shutdown":   ["shutdown", "turn off", "band karo system"],
    "restart":    ["restart", "reboot"],
    "screenshot": ["screenshot", "capture", "screen"],
    "repeat":     ["repeat", "say again", "dobara bolo"],
    "write":      ["write", "type", "note", "right", "rite"],
    "remember":   ["remember", "note this", "yaad rakhna"],
    "remind":     ["remind me", "remind", "reminder"],
    "memories":   ["what do you remember", "what do you recall", "kya yaad hai"],
}

JOKES = [
    "Why do programmers prefer dark mode? Because light attracts bugs.",
    "Why did the developer go broke? Because he used up all his cache.",
    "A SQL query walks into a bar and asks two tables: Can I join you?",
    "Why do Java developers wear glasses? Because they can't C#.",
    "There are 10 types of people: those who understand binary and those who don't.",
]

# Confidence threshold — below this, fall back to keyword matching
AI_CONFIDENCE_THRESHOLD = 0.5


class CommandParser:
    def __init__(self):
        self.last_response = None

    # ──────────────────────────────────────────────
    #  Public entry point
    # ──────────────────────────────────────────────
    def parse(self, text: str) -> dict:
        """
        Parse a voice command and return an action dict.
        Uses AI intent parser first; falls back to keyword matching if needed.
        """
        text_clean = text.strip()

        # ── 1. Try AI parser ──
        try:
            parsed = intent_parser.parse(text_clean)
            if parsed["intent"] != "unknown" and parsed.get("confidence", 0) >= AI_CONFIDENCE_THRESHOLD:
                result = self._execute_intent(parsed)
                self.last_response = result
                return result
        except Exception as e:
            print(f"[CMD] AI parser failed, falling back: {e}")

        # ── 2. Keyword fallback ──
        result = self._keyword_fallback(text_clean)
        self.last_response = result
        return result

    # ──────────────────────────────────────────────
    #  Execute structured AI intent
    # ──────────────────────────────────────────────
    def _execute_intent(self, parsed: dict) -> dict:
        intent = parsed["intent"]
        target = parsed.get("target", "").strip()
        text   = parsed.get("text", "").strip()

        if intent == "open_app":
            return {"action": "open_app", "target": target}

        if intent == "close_app":
            return {"action": "close_app", "target": target}

        if intent == "minimize_app":
            return {"action": "minimize_app", "target": target}

        if intent == "write_notepad":
            return {"action": "write_notepad", "text": text}

        if intent == "open_and_write":
            # Caller should: open app THEN write text
            return {"action": "open_and_write", "target": target or "notepad", "text": text}

        if intent == "search":
            return {"action": "search", "query": text}

        if intent == "tell_time":
            return {"action": "tell_time",
                    "text": f"It is {datetime.datetime.now().strftime('%I:%M %p')}"}

        if intent == "tell_date":
            return {"action": "tell_date",
                    "text": f"Today is {datetime.datetime.now().strftime('%B %d, %Y')}"}

        if intent == "tell_joke":
            return {"action": "tell_joke", "text": random.choice(JOKES)}

        if intent == "weather":
            return {"action": "search", "query": f"{target} weather" if target else "current weather"}

        if intent == "screenshot":
            return {"action": "screenshot", "text": "Taking screenshot..."}

        if intent == "remember":
            if text:
                add_memory(text)
                return {"action": "remember", "text": f"I'll remember: {text}"}
            return {"action": "remember", "text": "What should I remember?"}

        if intent == "remind":
            if text:
                add_reminder(text)
                return {"action": "reminder", "text": f"Reminder set: {text}"}
            return {"action": "reminder", "text": "What should I remind you about?"}

        if intent == "get_memories":
            memories = get_memories()
            if memories:
                return {"action": "tell_memories",
                        "text": "You told me: " + ", ".join(memories[:3])}
            return {"action": "tell_memories", "text": "I don't remember anything yet."}

        if intent == "shutdown":
            return {"action": "shutdown", "text": "Shutting down the system..."}

        if intent == "restart":
            return {"action": "restart", "text": "Restarting the system..."}

        if intent == "repeat":
            if self.last_response:
                return self.last_response
            return {"action": "repeat", "text": "I have nothing to repeat."}

        # Fallthrough
        return {"action": "unknown", "text": parsed.get("text", "")}

    # ──────────────────────────────────────────────
    #  Keyword-based fallback (no AI)
    # ──────────────────────────────────────────────
    def _keyword_fallback(self, text: str) -> dict:
        lower = text.lower()

        # Notepad write patterns — check before generic "open"
        notepad_write_patterns = [
            r"open\s+notepad\s+(?:and\s+)?(?:write|type|note|right|rite)\s+(.+)",
            r"(?:write|type|note|right|rite)\s+(.+?)\s+in\s+notepad",
            r"notepad\s+(?:me\s+)?(?:likho|write|type)\s+(.+)",
        ]
        for pattern in notepad_write_patterns:
            match = re.search(pattern, lower, re.IGNORECASE)
            if match:
                return {"action": "open_and_write", "target": "notepad",
                        "text": match.group(1).strip()}

        # Match keywords
        for cmd, keywords in KEYWORD_FALLBACK.items():
            for kw in sorted(keywords, key=len, reverse=True):  # longest match first
                if kw in lower:
                    return self._fallback_execute(cmd, lower, kw)

        return {"action": "unknown", "text": text}

    def _fallback_execute(self, cmd: str, text: str, keyword: str) -> dict:
        remainder = text.replace(keyword, "").strip()

        if cmd == "open":
            return {"action": "open_app", "target": remainder}

        if cmd == "close":
            return {"action": "close_app", "target": remainder}

        if cmd == "minimize":
            return {"action": "minimize_app", "target": remainder}

        if cmd == "search":
            return {"action": "search", "query": remainder}

        if cmd == "time":
            return {"action": "tell_time",
                    "text": f"It is {datetime.datetime.now().strftime('%I:%M %p')}"}

        if cmd == "date":
            return {"action": "tell_date",
                    "text": f"Today is {datetime.datetime.now().strftime('%B %d, %Y')}"}

        if cmd == "joke":
            return {"action": "tell_joke", "text": random.choice(JOKES)}

        if cmd == "weather":
            return {"action": "search", "query": "current weather"}

        if cmd == "screenshot":
            return {"action": "screenshot", "text": "Taking screenshot..."}

        if cmd == "remember":
            content = re.sub(r'\b(remember|that|note this)\b', '', text).strip()
            if content:
                add_memory(content)
                return {"action": "remember", "text": f"I'll remember: {content}"}
            return {"action": "remember", "text": "What should I remember?"}

        if cmd == "remind":
            content = re.sub(r'\b(remind|me|reminder)\b', '', text).strip()
            if content:
                add_reminder(content)
                return {"action": "reminder", "text": f"Reminder set: {content}"}
            return {"action": "reminder", "text": "What should I remind you about?"}

        if cmd == "memories":
            memories = get_memories()
            if memories:
                return {"action": "tell_memories",
                        "text": "You told me: " + ", ".join(memories[:3])}
            return {"action": "tell_memories", "text": "I don't remember anything yet."}

        if cmd == "write":
            # strip all write-trigger words
            note_text = re.sub(r'\b(write|type|note|right|rite)\b', '', text).strip()
            note_text = re.sub(r'\s+', ' ', note_text)
            return {"action": "write_notepad", "text": note_text}

        if cmd == "shutdown":
            return {"action": "shutdown", "text": "Shutting down the system..."}

        if cmd == "restart":
            return {"action": "restart", "text": "Restarting the system..."}

        if cmd == "repeat":
            if self.last_response:
                return self.last_response
            return {"action": "repeat", "text": "I have nothing to repeat."}

        return {"action": cmd, "text": text}


command_parser = CommandParser()