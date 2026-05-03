import asyncio
import json
from datetime import datetime

from services.ai_service import ai_service


PLAN_PROMPT = """You are a task planner for Dixa, a desktop AI assistant.

Break the user's command into one or more tasks for the available agents.

=== AVAILABLE AGENTS & ACTIONS ===

system agent:
  - open_app       { target: "app_name" }
  - close_app      { target: "app_name" }
  - minimize_app   { target: "app_name" }
  - open_and_write { target: "notepad", text: "content to write" }
  - write_notepad  { text: "content to write" }
  - screenshot     {}
  - get_info       { type: "time|date|cpu|ram" }
  - shutdown       {}
  - restart        {}
  - volume         { action: "up|down|mute", amount: 10 }

browser agent:
  - search         { query: "search terms" }
  - open_url       { url: "https://..." }
  - weather        { location: "city" }

media agent:
  - play_music     { query: "song or artist name" }
  - pause          {}
  - next           {}
  - previous       {}

memory agent:
  - remember       { content: "what to remember" }
  - retrieve       {}

whatsapp agent:
  - whatsapp_message { contact: "person name", text: "message content" }
    Use for: "message X", "send message to X", "whatsapp X", "X ko message karo"
    If no message text given, use text: ""

assistant (fallback for pure conversation):
  - respond        { message: "..." }

=== RULES ===
1. Return ONLY a raw JSON array — no markdown, no explanation
2. Use multiple tasks if the command has multiple steps
3. For "open notepad and write X" → ONE task: open_and_write
4. For WhatsApp: extract contact name and message text carefully
   - "message Bivas kaya kor rahe ho" → contact: "Bivas", text: "kaya kor rahe ho"
   - "whatsapp Rahul hello"           → contact: "Rahul", text: "hello"
   - "send hi to mom on whatsapp"     → contact: "mom",   text: "hi"
5. For pure questions with no action, use assistant/respond

=== COMMAND ===
{command}

=== RESPONSE (JSON array only) ==="""


class DixaManager:
    def __init__(self):
        self.ai_service = ai_service
        self.agents = {}
        self.active_tasks = []
        self.completed_tasks = []
        self.context = {}
        self._register_agents()
        print("[MANAGER] Dixa Manager initialized")

    def _register_agents(self):
        from agents.system_agent import system_agent
        from agents.media_agent import media_agent
        from agents.memory_agent import memory_agent
        from agents.whatsapp_agent import whatsapp_agent   # ← proper agent

        self.agents = {
            "system":   system_agent,
            "media":    media_agent,
            "memory":   memory_agent,
            "whatsapp": whatsapp_agent,
        }

        # browser_agent is optional
        try:
            from agents.browser_agent import browser_agent
            self.agents["browser"] = browser_agent
        except ImportError:
            print("[MANAGER] browser_agent not found — skipping")

        print("[MANAGER] Registered: " + ", ".join(self.agents.keys()))

    # ─────────────────────────────────────────────
    #  Public entry point
    # ─────────────────────────────────────────────
    async def process(self, user_input: str) -> dict:
        print(f"[MANAGER] Processing: {user_input}")
        self.context["last_command"] = user_input
        self.context["timestamp"] = datetime.now().isoformat()

        tasks = await self._plan_tasks(user_input)
        print(f"[MANAGER] Tasks planned: {tasks}")

        results = []
        for task in tasks:
            result = await self._execute_task(task)
            results.append(result)
            self.completed_tasks.append(task)

        return {
            "success":  True,
            "input":    user_input,
            "tasks":    tasks,
            "results":  results,
            "response": self._aggregate_results(results),
        }

    # ─────────────────────────────────────────────
    #  AI task planner
    # ─────────────────────────────────────────────
    async def _plan_tasks(self, command: str) -> list:
        prompt = PLAN_PROMPT.replace("{command}", command)
        try:
            response = self.ai_service.chat(prompt)
            if response.get("success"):
                tasks = self._parse_tasks(response.get("message", ""))
                if tasks:
                    return tasks
        except Exception as e:
            print(f"[MANAGER] Planning error: {e}")

        return [{"agent": "assistant", "action": "respond",
                 "params": {"message": command}}]

    def _parse_tasks(self, text: str) -> list:
        tasks = []
        try:
            start = text.find("[")
            end   = text.rfind("]") + 1
            if start != -1 and end > start:
                for t in json.loads(text[start:end]):
                    tasks.append({
                        "agent":  t.get("agent", "assistant"),
                        "action": t.get("action", "respond"),
                        "params": t.get("params", {}),
                    })
        except Exception as e:
            print(f"[MANAGER] Task parse error: {e}")
        return tasks

    # ─────────────────────────────────────────────
    #  Task executor
    # ─────────────────────────────────────────────
    async def _execute_task(self, task: dict) -> dict:
        agent_name = task.get("agent", "assistant")
        action     = task.get("action", "respond")
        params     = task.get("params", {})

        agent = self.agents.get(agent_name)
        if agent and hasattr(agent, "execute"):
            try:
                result = await agent.execute(action, params)
                return result if isinstance(result, dict) else {"message": str(result)}
            except Exception as e:
                print(f"[MANAGER] Agent error ({agent_name}): {e}")
                return {"error": str(e)}

        return await self._assistant_respond(task)

    async def _assistant_respond(self, task: dict) -> dict:
        message = task.get("params", {}).get("message", "")
        if message:
            response = self.ai_service.chat(message)
            if response.get("success"):
                return {"message": response.get("message")}
        return {"message": "Done."}

    # ─────────────────────────────────────────────
    #  Helpers
    # ─────────────────────────────────────────────
    def _aggregate_results(self, results: list) -> str:
        messages = []
        for r in results:
            if isinstance(r, dict):
                msg = r.get("message") or r.get("result") or r.get("error")
                if msg:
                    messages.append(str(msg))
            elif isinstance(r, str):
                messages.append(r)
        return " | ".join(messages) if messages else "Done."

    def get_status(self) -> dict:
        return {
            "active_tasks":    len(self.active_tasks),
            "completed_tasks": len(self.completed_tasks),
            "agents":          list(self.agents.keys()),
            "context":         self.context,
        }


dixa_manager = DixaManager()