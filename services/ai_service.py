import os
import json
import requests
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

class AIService:
    def __init__(self):
        self.api_key = os.getenv("OPEN_ROUTER_KEY")
        self.model = os.getenv("MODEL", "openai/gpt-4o-mini")
        self.base_url = "https://openrouter.ai/api/v1"
        
        self.conversation_history = []
        self.max_history = 15
        
        self.system_prompt = """You are Dixa, an intelligent AI assistant.

Capabilities:
- Open applications (notepad, calculator, chrome, etc.)
- Search the web
- Control media (play/pause music)
- Get system info (time, CPU usage)
- Take screenshots
- Volume control

When given a command, break it into tasks for specialists.
Respond clearly and concisely."""

        print(f"[AI] Service ready: {self.model}")
    
    def chat(self, user_message):
        self.conversation_history.append({"role": "user", "content": user_message})
        
        messages = [{"role": "system", "content": self.system_prompt}]
        
        for msg in self.conversation_history[-self.max_history:]:
            messages.append(msg)
        
        try:
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                    "HTTP-Referer": "http://localhost",
                    "X-Title": "Dixa Assistant"
                },
                json={
                    "model": self.model,
                    "messages": messages
                },
                timeout=30
            )
            
            response.raise_for_status()
            data = response.json()
            
            assistant_message = data["choices"][0]["message"]["content"]
            
            self.conversation_history.append({"role": "assistant", "content": assistant_message})
            
            return {
                "success": True,
                "message": assistant_message,
                "model": data.get("model", self.model)
            }
            
        except requests.exceptions.RequestException as e:
            print(f"[AI] Error: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": "Sorry, I encountered an error."
            }
    
    def clear_history(self):
        self.conversation_history = []
    
    def get_history(self):
        return self.conversation_history


ai_service = AIService()