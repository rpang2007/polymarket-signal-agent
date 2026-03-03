import re
import requests
import xml.etree.ElementTree as ET

HN_API = "https://hn.algolia.com/api/v1/search"
DDG_API = "https://api.duckduckgo.com/"
GOOGLE_NEWS_RSS = "https://news.google.com/rss/search"

STOP = {
    "will", "be", "before", "after", "between", "more", "less", "than", "to",
    "in", "the", "a", "an", "of", "for", "and", "or", "on", "by", "with"
}


def _normalize_query(q: str) -> str:
    q = (q or "").lower()
    q = re.sub(r"[^a-z0-9\s]", " ", q)
    parts = [w for w in q.split() if w not in STOP and len(w) > 2]
    return " ".join(parts[:6])


def _token_overlap(query: str, text: str) -> int:
    q_tokens = set(query.split())
    t = (text or "").lower()
    return len([tok for tok in q_tokens if tok in t])


def _hn_evidence(query: str, limit: int = 5):
    try:
        resp = requests.get(
            HN_API,
            params={"query": query, "hitsPerPage": limit},
            timeout=15,
        )
        resp.raise_for_status()
        data = resp.json()
    except Exception:
        return []

    evidence = []
    for hit in data.get("hits", []):
        title = hit.get("title") or hit.get("story_title") or "Untitled"
        url = hit.get("url") or hit.get("story_url") or ""
        created_at = hit.get("created_at")
        overlap = _token_overlap(query, title)
        if overlap == 0:
            continue

        evidence.append(
            {
                "source": "hackernews",
                "title": title,
                "url": url,
                "timestamp": created_at,
                "relevance_overlap": overlap,
                "query_used": query,
            }
        )

    return evidence


def _ddg_evidence(query: str, limit: int = 3):
    try:
        resp = requests.get(
            DDG_API,
            params={"q": query, "format": "json", "no_html": 1, "no_redirect": 1},
            timeout=15,
        )
        resp.raise_for_status()
        data = resp.json()
    except Exception:
        return []

    out = []

    abstract = (data.get("AbstractText") or "").strip()
    abstract_url = (data.get("AbstractURL") or "").strip()
    heading = (data.get("Heading") or "").strip()
    if abstract:
        overlap = max(1, _token_overlap(query, abstract + " " + heading))
        out.append(
            {
                "source": "duckduckgo",
                "title": heading or "DuckDuckGo Abstract",
                "url": abstract_url,
                "timestamp": None,
                "relevance_overlap": overlap,
                "query_used": query,
            }
        )

    for topic in data.get("RelatedTopics", []):
        if len(out) >= limit:
            break
        if isinstance(topic, dict) and "Text" in topic:
            txt = topic.get("Text") or ""
            url = topic.get("FirstURL") or ""
            overlap = _token_overlap(query, txt)
            if overlap == 0:
                continue
            out.append(
                {
                    "source": "duckduckgo",
                    "title": txt[:140],
                    "url": url,
                    "timestamp": None,
                    "relevance_overlap": overlap,
                    "query_used": query,
                }
            )

    return out[:limit]


def _news_rss_evidence(query: str, limit: int = 3):
    try:
        resp = requests.get(
            GOOGLE_NEWS_RSS,
            params={"q": query, "hl": "en-US", "gl": "US", "ceid": "US:en"},
            timeout=15,
        )
        resp.raise_for_status()
        xml_text = resp.text
    except Exception:
        return []

    out = []
    try:
        root = ET.fromstring(xml_text)
    except Exception:
        return []

    for item in root.findall(".//item"):
        if len(out) >= limit:
            break
        title = (item.findtext("title") or "Untitled").strip()
        link = (item.findtext("link") or "").strip()
        pub = (item.findtext("pubDate") or "").strip()
        overlap = _token_overlap(query, title)
        if overlap == 0:
            continue
        out.append(
            {
                "source": "google_news_rss",
                "title": title,
                "url": link,
                "timestamp": pub,
                "relevance_overlap": overlap,
                "query_used": query,
            }
        )

    return out


def fetch_evidence(question: str, limit: int = 5):
    query = _normalize_query(question)
    if not query:
        return []

    evidence = _hn_evidence(query, limit=limit)
    if len(evidence) < 1:
        evidence.extend(_ddg_evidence(query, limit=3))
    if len(evidence) < 1:
        evidence.extend(_news_rss_evidence(query, limit=3))

    return evidence[:limit]
