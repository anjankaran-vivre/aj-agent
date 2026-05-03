import os
import json
import requests
import re
from dotenv import load_dotenv

load_dotenv()

# ── NOTE: Use single braces for the JSON example blocks ──────────────────────
# We build the prompt with .replace() so no f-string / .format() interference

INTENT_PROMPT = """You are a voice command parser for a desktop AI assistant called Dixa.
The user speaks in English, Hindi, or Hinglish.

--- SPEECH RECOGNITION QUIRKS ---
- "right" / "rite" → "write"
- "pad" / "note pad" → "notepad"
- "vivash" / "bivash" / "bivas" → could be a contact name, keep as-is
- "watsup" / "what's up" in a messaging context → "whatsapp"
- "massage" → "message"

--- CONVERSATION CONTEXT ---
Last command: LAST_INTENT
Last contact: LAST_CONTACT
Last app: LAST_APP

Use context for follow-up commands like:
- "write again" / "same file likhdo" → write_notepad with same app context
- "send it" / "bhej do" → whatsapp_message with same contact
- "open it" → open_app with same target

--- INTENTS ---

| Intent            | Trigger examples                                                        |
|-------------------|-------------------------------------------------------------------------|
| open_app          | "open chrome", "notepad kholo", "start calculator"                      |
| close_app         | "close notepad", "band karo chrome"                                     |
| write_notepad     | "write hello in notepad", "notepad me likho hello"                      |
| open_and_write    | "open notepad and write hello", "notepad kholo aur hello likho"         |
| search            | "search python", "google the news", "dhundo cats"                       |
| tell_time         | "what time is it", "kitna baj raha hai", "time batao"                   |
| tell_date         | "what date today", "aaj kya date hai"                                   |
| tell_joke         | "tell me a joke", "koi joke sunao"                                      |
| weather           | "what is the weather", "mausam kaisa hai"                               |
| screenshot        | "take a screenshot", "screen capture karo"                              |
| remember          | "remember that I have a meeting", "note this: buy milk"                 |
| remind            | "remind me to call mom", "reminder set karo"                            |
| get_memories      | "what do you remember", "what have I told you"                          |
| shutdown          | "shutdown the computer", "band karo system"                             |
| restart           | "restart the PC", "reboot karo"                                         |
| minimize_app      | "minimize chrome", "chota karo notepad"                                 |
| repeat            | "repeat that", "say again", "dobara bolo"                               |
| whatsapp_message  | "message X", "send message to X", "whatsapp X", "X ko message karo"    |
| unknown           | anything that doesn't match above                                       |

--- RULES ---
1. "open notepad and write X" → intent: open_and_write, text: X
2. "write X in notepad" → intent: write_notepad, text: X
3. "message X [message]" or "send [message] to X on whatsapp" → intent: whatsapp_message, contact: X, text: message
4. "message X in whatsapp" with no message text → intent: whatsapp_message, contact: X, text: ""
5. Contact names: preserve exact spelling from the user speech
6. NEVER include command words in the "text" field
7. For follow-up commands, use context from Last command / Last contact / Last app fields above

--- USER COMMAND ---
"USER_TEXT"

--- RESPONSE FORMAT ---
Return ONLY raw JSON, one line, no markdown, no backticks, no explanation.

Example output (copy this structure exactly):
{"intent": "whatsapp_message", "target": "whatsapp", "contact": "bivas", "text": "how are you", "confidence": 0.95}

Fields:
- intent: one of the intents listed above
- target: app name lowercase, empty string if not applicable
- contact: person name for whatsapp_message, empty string otherwise
- text: content to write/search/send, empty string if not applicable
- confidence: float 0.0 to 1.0
"""


class IntentParser:
    def __init__(self):
        self.api_key  = os.getenv("OPEN_ROUTER_KEY")
        self.base_url = "https://openrouter.ai/api/v1"

        # Conversation context
        self.last_intent  = ""
        self.last_contact = ""
        self.last_app     = ""
        self.last_text    = ""

    # ── helpers ──────────────────────────────────────────────────────────────

    def _build_prompt(self, user_text: str) -> str:
        """
        Use plain string replacement so curly braces in the JSON examples
        are never touched by Python's format machinery.
        """
        prompt = INTENT_PROMPT
        prompt = prompt.replace("USER_TEXT",    user_text)
        prompt = prompt.replace("LAST_INTENT",  self.last_intent  or "none")
        prompt = prompt.replace("LAST_CONTACT", self.last_contact or "none")
        prompt = prompt.replace("LAST_APP",     self.last_app     or "none")
        return prompt

    @staticmethod
    def _clean_response(raw: str) -> str:
        """Strip markdown fences and grab the first {...} block."""
        # Remove triple-backtick fences
        raw = re.sub(r"```(?:json)?", "", raw).strip()

        # Extract first JSON object in case model added explanation
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if match:
            return match.group(0).strip()
        return raw

    # ── main parse ───────────────────────────────────────────────────────────

    def parse(self, user_text: str) -> dict:
        prompt = self._build_prompt(user_text)
        content = ""

        try:
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                    "HTTP-Referer": "http://localhost",
                    "X-Title": "Dixa Intent Parser",
                },
                json={
                    "model": "openai/gpt-4o-mini",
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.1,
                    "max_tokens": 150,
                },
                timeout=15,
            )
            response.raise_for_status()

            data    = response.json()
            content = data["choices"][0]["message"]["content"].strip()
            content = self._clean_response(content)

            print(f"[INTENT] Raw cleaned response: {content!r}")

            result = json.loads(content)

            # Ensure all keys exist
            result.setdefault("intent",     "unknown")
            result.setdefault("target",     "")
            result.setdefault("contact",    "")
            result.setdefault("text",       "")
            result.setdefault("confidence", 0.5)

            # Handle "write again" placeholder
            if result.get("text") == "[SAME_AS_BEFORE]":
                result["text"] = self.last_text

            # Update rolling context
            if result["intent"] != "unknown":
                self.last_intent = result["intent"]
                if result.get("target"):
                    self.last_app = result["target"]
                if result.get("contact"):
                    self.last_contact = result["contact"]
                if result.get("text"):
                    self.last_text = result["text"]

            print(f"[INTENT] '{user_text}' → {result}")
            return result

        except json.JSONDecodeError as e:
            print(f"[INTENT] JSON parse error: {e} | Raw: {content!r}")
            return {
                "intent": "unknown", "target": "", "contact": "",
                "text": user_text,   "confidence": 0.0,
            }
        except Exception as e:
            print(f"[INTENT] Error: {e}")
            return {
                "intent": "unknown", "target": "", "contact": "",
                "text": user_text,   "confidence": 0.0,
            }

    def clear_context(self):
        self.last_intent  = ""
        self.last_contact = ""
        self.last_app     = ""
        self.last_text    = ""


intent_parser = IntentParser()