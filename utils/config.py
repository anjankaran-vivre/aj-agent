import json
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()


CONFIG_PATH = Path(__file__).parent / "config.json"


def setting()
    OPEN_ROUTER_KEY = os.getenv("OPEN_ROUTER_KEY")
    MODEL = os.getenv("MODEL")

DEFAULT_CONFIG = {
    "wake_word": ["hey dixa", "hello dixa", "dixa", "diksha","diksa"],
    "voice": "default",
    "speech_rate": 150,
    "volume": 1.0,
    "always_on_top": False,
    "start_minimized": False,
    "auto_start": False,
    "theme": "cyber"
}

class Config:
    def __init__(self):
        self.config = self.load()
    
    def load(self):
        if CONFIG_PATH.exists():
            try:
                with open(CONFIG_PATH, "r") as f:
                    return {**DEFAULT_CONFIG, **json.load(f)}
            except:
                return DEFAULT_CONFIG.copy()
        return DEFAULT_CONFIG.copy()
    
    def save(self):
        with open(CONFIG_PATH, "w") as f:
            json.dump(self.config, f, indent=2)
    
    def get(self, key, default=None):
        return self.config.get(key, default)
    
    def set(self, key, value):
        self.config[key] = value
        self.save()

config = Config()