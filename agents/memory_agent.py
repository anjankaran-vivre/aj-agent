import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict

MEMORY_FILE = Path(__file__).parent.parent / "data" / "memory.json"

class MemoryAgent:
    def __init__(self):
        self.name = "memory"
        self.memory = {}
        self.context = {}
        self.load()
    
    def load(self):
        if MEMORY_FILE.exists():
            try:
                with open(MEMORY_FILE) as f:
                    self.memory = json.load(f)
            except:
                self.memory = {}
    
    def save(self):
        MEMORY_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(MEMORY_FILE, "w") as f:
            json.dump(self.memory, f, indent=2)
    
    async def execute(self, action, params=None):
        params = params or {}
        
        if action == "store":
            return await self.store(params.get("key"), params.get("value"))
        
        elif action == "retrieve":
            return await self.retrieve(params.get("key"))
        
        elif action == "context":
            return {"context": self.context}
        
        elif action == "clear":
            return await self.clear()
        
        elif action == "remember":
            return await self.remember(params.get("info"))
        
        else:
            return {"error": f"Unknown action: {action}"}
    
    async def store(self, key: str, value: Any):
        if not key:
            return {"error": "No key provided"}
        
        self.memory[key] = {
            "value": value,
            "timestamp": datetime.now().isoformat()
        }
        
        self.save()
        return {"message": f"Stored: {key}"}
    
    async def retrieve(self, key: str = None):
        if not key:
            keys = list(self.memory.keys())
            return {"keys": keys, "message": f"Stored: {', '.join(keys) if keys else 'nothing'}"}
        
        data = self.memory.get(key)
        
        if data:
            return {"key": key, "value": data.get("value"), "timestamp": data.get("timestamp")}
        
        return {"error": f"No memory for: {key}"}
    
    async def clear(self):
        self.memory = {}
        self.context = {}
        self.save()
        return {"message": "Memory cleared"}
    
    async def remember(self, info: str):
        if not info:
            return {"error": "Nothing to remember"}
        
        self.context["last_interaction"] = info
        self.context["timestamp"] = datetime.now().isoformat()
        
        return {"message": f"Remembered"}


memory_agent = MemoryAgent()