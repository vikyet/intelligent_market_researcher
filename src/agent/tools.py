"""Tools for the LangGraph agent (e.g. Tavily search)."""

import os
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from langchain_core.tools import tool
from tavily import TavilyClient

# Load .env so TAVILY_API_KEY (and others) are available when this module is used
load_dotenv(Path(__file__).resolve().parents[2] / ".env")


def _get_tavily_client() -> TavilyClient:
    """Return a TavilyClient using TAVILY_API_KEY from the environment."""
    api_key = os.environ.get("TAVILY_API_KEY")
    if not api_key:
        raise ValueError(
            "TAVILY_API_KEY is not set. Get an API key at https://app.tavily.com"
        )
    return TavilyClient(api_key=api_key)


@tool
def tavily_search(
    query: str,
    max_results: int = 5,
    search_depth: str = "basic",
    topic: str = "general",
    include_answer: bool = False,
) -> str:
    """Search the web using the Tavily API. Use this for up-to-date market and web research.

    Args:
        query: The search query.
        max_results: Maximum number of results to return (1–20). Default 5.
        search_depth: "basic" or "advanced". Advanced returns more relevant content.
        topic: "general", "news", or "finance".
        include_answer: If True, include an LLM-generated answer based on the results.

    Returns:
        A string summary of the search results (titles, URLs, and content snippets).
    """
    client = _get_tavily_client()
    max_results = max(1, min(20, max_results))

    response = client.search(
        query=query,
        max_results=max_results,
        search_depth=search_depth,
        topic=topic,
        include_answer=include_answer,
    )

    parts = []
    if response.get("answer"):
        parts.append(f"Answer: {response['answer']}\n")

    for i, r in enumerate(response.get("results", []), 1):
        title = r.get("title", "No title")
        url = r.get("url", "")
        content = r.get("content", "")
        parts.append(f"{i}. {title}\n   URL: {url}\n   {content}")

    if not parts:
        return "No results found."

    return "\n".join(parts)


def tavily_search_raw(
    query: str,
    max_results: int = 5,
    search_depth: str = "basic",
    topic: str = "general",
    include_answer: bool = False,
    time_range: Optional[str] = None,
) -> dict:
    """Call the Tavily search API and return the raw response. Useful when you need full result objects.

    Args:
        query: The search query.
        max_results: Maximum number of results (1–20).
        search_depth: "basic" or "advanced".
        topic: "general", "news", or "finance".
        include_answer: Include LLM-generated answer in the response.
        time_range: Optional filter: "day", "week", "month", "year" (or "d", "w", "m", "y").

    Returns:
        The raw Tavily API response dict (results, query, response_time, etc.).
    """
    client = _get_tavily_client()
    max_results = max(1, min(20, max_results))
    kwargs = dict(
        query=query,
        max_results=max_results,
        search_depth=search_depth,
        topic=topic,
        include_answer=include_answer,
    )
    if time_range is not None:
        kwargs["time_range"] = time_range
    return client.search(**kwargs)
