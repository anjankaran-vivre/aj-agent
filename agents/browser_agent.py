import webbrowser
import requests
from bs4 import BeautifulSoup
import urllib.parse

class BrowserAgent:
    def __init__(self):
        self.name = "browser"
        self.search_engine = "https://www.google.com/search?q="
    
    async def execute(self, action, params=None):
        params = params or {}
        
        if action == "search":
            return await self.search(params.get("query"))
        
        elif action == "open_url":
            return await self.open_url(params.get("url"))
        
        elif action == "scrape":
            return await self.scrape(params.get("url"))
        
        elif action == "weather":
            return await self.get_weather()
        
        else:
            return {"error": f"Unknown action: {action}"}
    
    async def search(self, query):
        if not query:
            return {"error": "What to search?"}
        
        url = self.search_engine + urllib.parse.quote(query)
        webbrowser.open(url)
        return {"message": f"Searching for {query}..."}
    
    async def open_url(self, url):
        if not url:
            return {"error": "No URL provided"}
        
        if not url.startswith("http"):
            url = "https://" + url
        
        webbrowser.open(url)
        return {"message": f"Opening {url}..."}
    
    async def scrape(self, url):
        if not url:
            return {"error": "No URL provided"}
        
        try:
            response = requests.get(url, timeout=10)
            soup = BeautifulSoup(response.text, 'html.parser')
            
            title = soup.title.string if soup.title else "No title"
            links = len(soup.find_all('a'))
            
            return {"message": f"Page: {title} | Links: {links}"}
        except Exception as e:
            return {"error": str(e)}
    
    async def get_weather(self):
        try:
            resp = requests.get(
                "https://api.weatherapi.com/v1/current.json",
                params={"key": "demo", "q": "auto:ip"},
                timeout=5
            )
            data = resp.json()
            temp = data.get("current", {}).get("temp_c", "N/A")
            return {"message": f"Temperature: {temp}°C"}
        except:
            return {"message": "Weather unavailable"}


browser_agent = BrowserAgent()