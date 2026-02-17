from lego_framework.observability.langfuse_client import get_langfuse_client
from typing import List, Protocol, Dict, Any, Optional
import json
import warnings
import time
import random

# Suppress the duckduckgo_search rename warning at module level
warnings.filterwarnings("ignore", message="This package.*has been renamed to ddgs")

class SearchProvider(Protocol):
    def search(self, query: str, max_results: int = 5) -> List[Dict[str, str]]:
        """
        Executes a web search and returns a list of results.
        Each result should have 'title', 'href', 'body'.
        """
        ...

class DuckDuckGoSearchProvider:
    """
    Uses duckduckgo-search package with rate limit handling and retries.
    """
    def __init__(self):
        try:
            import warnings
            # Suppress the duckduckgo_search rename warning
            warnings.filterwarnings("ignore", message="This package.*has been renamed to ddgs")
            
            from duckduckgo_search import DDGS
            self._ddgs = DDGS()
            self._available = True
            self._last_search_time = 0
            self._min_delay = 1.0  # Minimum delay between searches (seconds)
            self._rate_limit_errors = 0
        except ImportError:
            self._available = False
            print("Warning: 'duckduckgo-search' not found. Please install it: `pip install duckduckgo-search`")

    @property
    def name(self) -> str:
        return "duckduckgo"
    
    def _rate_limit_delay(self):
        """Add delay between searches to avoid rate limiting."""
        current_time = time.time()
        time_since_last = current_time - self._last_search_time
        if time_since_last < self._min_delay:
            sleep_time = self._min_delay - time_since_last + random.uniform(0.1, 0.5)
            time.sleep(sleep_time)
        self._last_search_time = time.time()
    
    def _search_with_retry(self, query: str, max_results: int = 5, search_type: str = "text", max_retries: int = 2) -> List[Dict[str, Any]]:
        """Search with retry logic and rate limit handling."""
        for attempt in range(max_retries + 1):
            try:
                self._rate_limit_delay()
                
                if search_type == "text":
                    results = list(self._ddgs.text(query, max_results=max_results))
                elif search_type == "news":
                    results = list(self._ddgs.news(query, max_results=max_results))
                else:
                    results = []
                
                # Reset rate limit error counter on success
                if results:
                    self._rate_limit_errors = 0
                    return results
                    
            except Exception as e:
                error_str = str(e).lower()
                # Check if it's a rate limit error
                if "ratelimit" in error_str or "rate limit" in error_str or "429" in error_str or "blocked" in error_str:
                    self._rate_limit_errors += 1
                    if attempt < max_retries:
                        # Exponential backoff
                        wait_time = (2 ** attempt) + random.uniform(0.5, 1.5)
                        get_langfuse_client().log_event(name="Search Rate Limit", level="WARNING", status_message=f"Rate limited on attempt {attempt+1}", metadata={"query": query, "wait_time": wait_time}); print(f"  [SEARCH] Rate limited. Waiting {wait_time:.1f}s before retry {attempt + 1}/{max_retries}...")
                        time.sleep(wait_time)
                        continue
                    else:
                        get_langfuse_client().log_event(name="Search Failure", level="ERROR", status_message="Rate limit exceeded", metadata={"query": query}); print(f"  [SEARCH] Rate limit exceeded after {max_retries} retries. Using fallback.")
                        return []
                else:
                    # Other errors - don't retry
                    print(f"  [SEARCH] Error ({search_type}): {e}")
                    return []
        
        return []

    def search(self, query: str, max_results: int = 5) -> List[Dict[str, str]]:
        if not self._available:
             print(f"[WARNING] 'duckduckgo-search' not installed. Returning MOCK results for: {query}")
             return [
                {
                    "title": f"Simulated Result for {query}",
                    "href": "http://mock-search.com",
                    "body": f"This is a simulated search result for '{query}' because the search library is not installed."
                }
             ]
        
        # Try text search first
        results = self._search_with_retry(query, max_results, "text", max_retries=2)
        
        # Fallback to news if text search returns nothing or is rate limited
        if not results:
            if self._rate_limit_errors > 0:
                print(f"  [SEARCH] Text search rate limited. Trying news search with delay...")
                time.sleep(2.0)  # Extra delay before switching to news
            else:
                print(f"  [SEARCH] Text search returned no results. Trying news search for: {query}")
            
            results = self._search_with_retry(query, max_results, "news", max_retries=1)
        
        # If still no results (rate limited or blocked), return informative mock results
        if not results:
            get_langfuse_client().log_event(name="Search Final Fallback", level="WARNING", status_message="No results found after all attempts", metadata={"query": query}); print(f"  [SEARCH] All search attempts failed (likely rate limited). Returning informative fallback results.")
            return [
                {
                    "title": f"Search temporarily unavailable: {query}",
                    "href": "https://duckduckgo.com",
                    "body": f"Search for '{query}' is temporarily unavailable due to rate limiting. Please try again in a few minutes. This is a limitation of the free DuckDuckGo search API."
                }
            ]
                
        # Normalize to standard format
        clean_results = []
        for r in results:
            # Text results use 'body', news results use 'body' as well in newer versions or snippets
            clean_results.append({
                "title": r.get("title", ""),
                "href": r.get("href", r.get("url", "")),
                "body": r.get("body", r.get("snippet", r.get("description", "")))
            })
        return clean_results

class MockSearchProvider:
    """
    For testing without internet or keys.
    """
    def search(self, query: str, max_results: int = 5) -> List[Dict[str, str]]:
        return [
            {
                "title": f"Mock Result for {query}",
                "href": "http://example.com",
                "body": f"This is a simulated search result for the query '{query}'. In a real scenario, this would be content from the web."
            }
        ]
