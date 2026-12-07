"""Provider-neutral research with real source verification.

Uses a search adapter (DuckDuckGo HTML) to find sources, verifies URLs are
reachable, and produces claim objects with citations. No API key required.
"""
from __future__ import annotations
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

USER_AGENT = "Mozilla/5.0 (compatible; AIAnimationStudio/0.1)"


def _fetch(url: str, timeout: int = 15) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


def search_web(query: str, max_results: int = 5) -> list:
    """Search DuckDuckGo HTML and return result URLs + titles."""
    url = "https://html.duckduckgo.com/html/?q=" + urllib.parse.quote(query)
    try:
        html = _fetch(url)
    except Exception:
        return []
    results = []
    for match in re.finditer(r'<a[^>]+href="(https?://[^"]+)"[^>]*>(.*?)</a>', html, re.DOTALL):
        href = match.group(1)
        title = re.sub(r"<[^>]+>", "", match.group(2)).strip()
        if "duckduckgo.com" in href or not title:
            continue
        results.append({"url": href, "title": title})
        if len(results) >= max_results:
            break
    return results


def verify_url(url: str, timeout: int = 10) -> dict:
    """Check a URL is reachable and return status metadata."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT}, method="HEAD")
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return {"url": url, "reachable": True, "status": resp.status}
    except urllib.error.HTTPError as exc:
        return {"url": url, "reachable": exc.code < 500, "status": exc.code}
    except Exception as exc:
        return {"url": url, "reachable": False, "error": str(exc)}


def research_topic(topic: str, max_sources: int = 5) -> dict:
    """Search for sources, verify them, and return a research result."""
    results = search_web(topic, max_results=max_sources)
    verified = []
    for r in results:
        v = verify_url(r["url"])
        if v["reachable"]:
            verified.append({"url": r["url"], "title": r["title"], "status": v.get("status")})
    claims = []
    for i, src in enumerate(verified):
        claims.append({
            "id": f"claim-{i+1}",
            "text": f"Source: {src['title']}",
            "kind": "cited",
            "source": src["url"],
            "approved": False,
        })
    return {
        "status": "review" if claims else "blocked",
        "claims": claims,
        "sources": verified,
    }