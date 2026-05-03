import os
import subprocess
import webbrowser
import pyautogui

class MediaAgent:
    def __init__(self):
        self.name = "media"
        self.apps = {
            "spotify": "spotify.exe",
            "vlc": "vlc.exe",
            "windows media player": "wmplayer.exe",
        }
        self.current_app = None
    
    async def execute(self, action, params=None):
        params = params or {}
        
        if action == "play":
            return await self.play_app(params.get("app"))
        
        elif action == "play_music":
            return await self.play_music(params.get("song"))
        
        elif action == "pause":
            return await self.pause()
        
        elif action == "next":
            return await self.next()
        
        elif action == "previous":
            return await self.previous()
        
        elif action == "volume":
            return await self.volume(params.get("level"))
        
        else:
            return {"error": f"Unknown action: {action}"}
    
    async def play_app(self, app_name):
        if not app_name:
            return {"error": "Which app?"}
        
        app_name = app_name.lower().strip()
        path = self.apps.get(app_name)
        
        if path:
            try:
                subprocess.Popen(path)
                self.current_app = app_name
                return {"message": f"Opening {app_name}..."}
            except:
                pass
        
        return {"error": f"Could not find {app_name}"}
    
    async def play_music(self, song):
        if not song:
            return {"error": "Which song?"}
        
        url = f"https://open.spotify.com/search/{song.replace(' ', '%20')}"
        webbrowser.open(url)
        return {"message": f"Searching for {song} on Spotify..."}
    
    async def pause(self):
        pyautogui.press('playpause')
        return {"message": "Media paused/resumed"}
    
    async def next(self):
        pyautogui.press('nexttrack')
        return {"message": "Next track"}
    
    async def previous(self):
        pyautogui.press('prevtrack')
        return {"message": "Previous track"}
    
    async def volume(self, level):
        if level == "up":
            for _ in range(3):
                pyautogui.press('volumeup')
            return {"message": "Volume up"}
        elif level == "down":
            for _ in range(3):
                pyautogui.press('volumedown')
            return {"message": "Volume down"}
        
        return {"message": "Volume adjusted"}


media_agent = MediaAgent()