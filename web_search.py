import requests
from bs4 import BeautifulSoup
import wikipedia
from duckduckgo_search import DDGS
from googlesearch import search as google_search


def search_duckduckgo(query: str, max_results: int = 5) -> str:
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=max_results))
        if not results:
            return "No DuckDuckGo results found."
        lines = []
        for r in results:
            lines.append(f"- {r.get('title', '')}: {r.get('body', '')} ({r.get('href', '')})")
        return "\n".join(lines)
    except Exception as e:
        return f"DuckDuckGo error: {e}"


def search_google(query: str, max_results: int = 5) -> str:
    try:
        urls = list(google_search(query, num_results=max_results))
        if not urls:
            return "No Google results found."
        return "\n".join(f"- {u}" for u in urls)
    except Exception as e:
        return f"Google search error: {e}"


def search_wikipedia(query: str) -> str:
    try:
        return wikipedia.summary(query, sentences=4)
    except Exception as e:
        return f"Wikipedia error: {e}"


def fetch_webpage_text(url: str, max_chars: int = 2000) -> str:
    try:
        resp = requests.get(url, timeout=8, headers={"User-Agent": "Mozilla/5.0"})
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")
        for tag in soup(["script", "style", "noscript"]):
            tag.decompose()
        text = " ".join(soup.get_text(separator=" ").split())
        return text[:max_chars]
    except Exception as e:
        return f"Webpage fetch error: {e}"


def web_search_all(query: str) -> str:
    """Run DuckDuckGo + Wikipedia + Google search and combine results."""
    ddg = search_duckduckgo(query, max_results=4)
    wiki = search_wikipedia(query)
    return f"=== DuckDuckGo ===\n{ddg}\n\n=== Wikipedia ===\n{wiki}"
