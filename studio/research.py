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


def verify_claim(claim_text: str, source_url: str, timeout: int = 10) -> dict:
    """Check whether a source page contains supporting terms for a claim.

    This is lexical claim-level checking, not semantic proof. It checks whether
    claim terms and numbers occur in the retrieved source text; human approval
    remains required.
    """
    try:
        html = _fetch(source_url, timeout=timeout)
    except Exception as exc:
        return {"supported": False, "status": "unverified", "score": 0.0, "reason": str(exc)}
    text = re.sub(r"<[^>]+>", " ", html)
    text = re.sub(r"\s+", " ", text).lower()
    stop = {"the", "a", "an", "and", "or", "of", "to", "in", "is", "are", "was", "were", "for", "on", "with", "that", "this"}
    words = [w for w in re.findall(r"[a-z0-9]+", claim_text.lower()) if w not in stop and len(w) > 2]
    if not words:
        return {"supported": False, "status": "unverified", "score": 0.0, "reason": "no checkable claim terms"}
    matched = [w for w in words if w in text]
    score = round(len(matched) / len(words), 3)
    numbers = re.findall(r"\d+(?:\.\d+)?", claim_text)
    missing_numbers = [n for n in numbers if n not in text]
    status = "supported" if score >= 0.55 and not missing_numbers else "partial" if score >= 0.30 and not missing_numbers else "unsupported"
    return {"supported": status == "supported", "status": status, "score": score, "matched_terms": matched, "unmatched_terms": [w for w in words if w not in text], "missing_numbers": missing_numbers}


def verify_claim_deep(claim_text: str, source_url: str, provider=None, max_age_days: int = 365, timeout: int = 10) -> dict:
    """Add recency, possible contradiction, and provider-assisted checks.

    Results remain evidence for human review, not automatic factual approval.
    """
    result=verify_claim(claim_text,source_url,timeout=timeout)
    try: html_source=_fetch(source_url,timeout=timeout)
    except Exception: html_source=""
    source_text=re.sub(r"<[^>]+>"," ",html_source);source_text=re.sub(r"\s+"," ",source_text).lower()
    contradictions=[]
    for term in result.get("matched_terms",[]):
        patterns=[rf"\bnot {re.escape(term)}\b",rf"\bno {re.escape(term)}\b",rf"\b{re.escape(term)} (?:is|are|was|were) not\b",rf"\bfalse\b.*\b{re.escape(term)}\b"]
        if any(re.search(pattern,source_text) for pattern in patterns): contradictions.append(term)
    dates=re.findall(r"\d{4}-\d{2}-\d{2}",source_text)
    recency={"dates_found":dates,"max_age_days":max_age_days,"status":"unknown"}
    if dates:
        from datetime import date, timedelta
        try:
            latest=max(date.fromisoformat(d) for d in dates);age=(date.today()-latest).days
            recency={"latest_date":latest.isoformat(),"age_days":age,"max_age_days":max_age_days,"status":"current" if age <= max_age_days else "stale"}
        except ValueError: pass
    result["possible_contradictions"]=contradictions
    result["recency"]=recency
    result["expert_review_required"]=True
    if provider:
        try:
            check=provider.generate({
                "task":"fact_check_claim",
                "claim":claim_text,"source":source_text[:8000],"url":source_url,
                "output_schema":{"supported":True,"contradictions":[],"recency_ok":True,"expert_field":"...","reason":"..."},
            })
            result["provider_check"]=check
        except Exception as exc: result["provider_check"]={"error":str(exc)}
    return result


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
        claim = {
            "id": f"claim-{i+1}",
            "text": f"Source: {src['title']}",
            "kind": "cited",
            "source": src["url"],
            "approved": False,
        }
        claim["verification"] = verify_claim(claim["text"], src["url"])
        claims.append(claim)
    return {
        "status": "review" if claims else "blocked",
        "claims": claims,
        "sources": verified,
    }