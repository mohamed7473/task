import requests

from langchain.tools import tool

@tool

def web_search(query: str) -> str:
   
    """Search the web for a short answer. Free, no key."""
   
    resp = requests.get("https://api.duckduckgo.com/", params={"q": query, "format": "json"}, timeout=10)
    
    return resp.json().get("Heading") or "No instant answer"

print(web_search.invoke({"query": "Chennai"}))