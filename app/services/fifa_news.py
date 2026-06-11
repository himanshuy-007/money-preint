"""
FIFA 2026 World Cup News Monitor.

Fetches latest football / FIFA World Cup news from free RSS feeds,
extracts headlines, and uses the LLM to categorise each story into
one of the 5 content pillars for automatic video generation.

No API keys are needed for the RSS feeds — they are publicly available.

Usage:
    from app.services.fifa_news import fetch_fifa_news, categorise_headline

    headlines = fetch_fifa_news(max_items=10)
    for h in headlines:
        print(h["title"], h["source"])
"""

import hashlib
import json
import os
import re
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import requests
from loguru import logger

from app.config import config
from app.utils import utils

# ---------------------------------------------------------------------------
# RSS feed sources — all free, no API key required
# ---------------------------------------------------------------------------
RSS_FEEDS = [
    {
        "name": "BBC Sport Football",
        "url": "https://feeds.bbci.co.uk/sport/football/rss.xml",
        "filter_keywords": ["world cup", "fifa", "2026", "international"],
    },
    {
        "name": "Guardian Football",
        "url": "https://www.theguardian.com/football/rss",
        "filter_keywords": ["world cup", "fifa", "2026", "qualifier", "international"],
    },
    {
        "name": "Sky Sports Football",
        "url": "https://www.skysports.com/rss/12040",
        "filter_keywords": ["world cup", "fifa", "2026", "qualifier"],
    },
]

# Broader fallback keywords — if a headline matches ANY of these,
# it's considered FIFA/World Cup relevant even without source-specific filters.
GLOBAL_RELEVANCE_KEYWORDS = [
    "world cup",
    "fifa",
    "2026",
    "qualifier",
    "messi",
    "ronaldo",
    "mbappe",
    "bellingham",
    "haaland",
    "international football",
    "national team",
    "world cup 2026",
    "usa 2026",
    "mexico 2026",
    "canada 2026",
]

# History file to track already-processed headlines
_HISTORY_FILE = os.path.join(
    utils.storage_dir("fifa_news", create=True), "processed_headlines.json"
)


def _load_history() -> dict:
    """Load the set of already-processed headline hashes."""
    if os.path.exists(_HISTORY_FILE):
        try:
            with open(_HISTORY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            pass
    return {"processed": [], "last_updated": None}


def _save_history(history: dict):
    """Persist processed headline hashes to disk."""
    history["last_updated"] = datetime.now(timezone.utc).isoformat()
    # Keep only last 500 entries to prevent unbounded growth
    if len(history["processed"]) > 500:
        history["processed"] = history["processed"][-500:]
    with open(_HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2, ensure_ascii=False)


def _hash_headline(title: str, source: str) -> str:
    """Create a stable hash for deduplication."""
    key = f"{source}::{title.strip().lower()}"
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:16]


def _is_relevant(title: str, description: str, source_keywords: List[str]) -> bool:
    """Check if a headline is relevant to FIFA / World Cup."""
    text = f"{title} {description}".lower()

    # Source-specific keywords — if the source has no filter, everything passes
    if not source_keywords:
        return True

    for kw in source_keywords:
        if kw.lower() in text:
            return True

    # Fallback: check global relevance keywords
    for kw in GLOBAL_RELEVANCE_KEYWORDS:
        if kw.lower() in text:
            return True

    return False


def _parse_rss_feed(
    feed_url: str,
    feed_name: str,
    filter_keywords: List[str],
    max_items: int = 20,
    timeout: int = 15,
) -> List[Dict[str, str]]:
    """Parse a single RSS feed and return relevant headlines."""
    items = []
    try:
        tls_verify = config.app.get("tls_verify", True)
        headers = {
            "User-Agent": "MoneyPrinterTurbo/1.3.0 (FIFA News Monitor)"
        }
        resp = requests.get(feed_url, timeout=timeout, verify=tls_verify, headers=headers)
        resp.raise_for_status()

        root = ET.fromstring(resp.content)

        # Standard RSS 2.0 structure
        for item in root.iter("item"):
            title_el = item.find("title")
            desc_el = item.find("description")
            link_el = item.find("link")
            pub_date_el = item.find("pubDate")

            title = title_el.text.strip() if title_el is not None and title_el.text else ""
            description = desc_el.text.strip() if desc_el is not None and desc_el.text else ""
            link = link_el.text.strip() if link_el is not None and link_el.text else ""
            pub_date = pub_date_el.text.strip() if pub_date_el is not None and pub_date_el.text else ""

            if not title:
                continue

            # Strip HTML tags from description
            description = re.sub(r"<[^>]+>", "", description).strip()

            if _is_relevant(title, description, filter_keywords):
                items.append(
                    {
                        "title": title,
                        "description": description[:500],
                        "link": link,
                        "pub_date": pub_date,
                        "source": feed_name,
                    }
                )

            if len(items) >= max_items:
                break

    except requests.exceptions.RequestException as e:
        logger.warning(f"Failed to fetch RSS feed '{feed_name}': {e}")
    except ET.ParseError as e:
        logger.warning(f"Failed to parse RSS feed '{feed_name}': {e}")

    return items


def fetch_fifa_news(
    max_items: int = 20,
    include_processed: bool = False,
) -> List[Dict[str, str]]:
    """
    Fetch latest FIFA / World Cup news from all configured RSS feeds.

    Args:
        max_items: Maximum total headlines to return.
        include_processed: If True, includes already-processed headlines.

    Returns:
        List of headline dicts with keys: title, description, link, pub_date, source
    """
    all_items = []
    history = _load_history()
    processed_hashes = set(history.get("processed", []))

    for feed in RSS_FEEDS:
        items = _parse_rss_feed(
            feed_url=feed["url"],
            feed_name=feed["name"],
            filter_keywords=feed.get("filter_keywords", []),
            max_items=max_items,
        )
        all_items.extend(items)

    # Deduplicate by title similarity
    seen_titles = set()
    unique_items = []
    for item in all_items:
        title_key = item["title"].strip().lower()
        if title_key in seen_titles:
            continue
        seen_titles.add(title_key)

        # Skip already-processed unless requested
        h = _hash_headline(item["title"], item["source"])
        if not include_processed and h in processed_hashes:
            continue

        unique_items.append(item)

    # Sort by publication date (newest first) — best-effort since date formats vary
    unique_items.sort(key=lambda x: x.get("pub_date", ""), reverse=True)

    return unique_items[:max_items]


def mark_as_processed(headlines: List[Dict[str, str]]):
    """Mark headlines as processed so they won't be fetched again."""
    history = _load_history()
    for h in headlines:
        hash_val = _hash_headline(h["title"], h["source"])
        if hash_val not in history["processed"]:
            history["processed"].append(hash_val)
    _save_history(history)


def categorise_headline(title: str, description: str = "") -> Optional[Dict[str, Any]]:
    """
    Use the configured LLM to categorise a news headline into one of
    the 5 FIFA content pillars and generate a video subject.

    Returns:
        {
            "category": "player_stories" | "football_drama" | "educational" |
                        "emotional_narratives" | "predictions_reactions",
            "video_subject": "...",
            "video_script_hint": "..."
        }
        or None if categorisation fails.
    """
    from app.services.fifa_presets import FIFA_PRESETS

    categories_desc = "\n".join(
        f'- "{cid}": {p["description"]}' for cid, p in FIFA_PRESETS.items()
    )

    prompt = f"""You are a FIFA 2026 World Cup content strategist for a YouTube Shorts channel.

Given this news headline and summary, do two things:
1. Categorise it into ONE of these content pillars:
{categories_desc}

2. Create a catchy YouTube Shorts video title (subject) based on this news.
3. Write a one-sentence hint for the video script direction.

NEWS HEADLINE: {title}
SUMMARY: {description}

Respond ONLY with valid JSON, no markdown, no extra text:
{{"category": "category_id_here", "video_subject": "catchy title here", "video_script_hint": "script direction here"}}
"""

    try:
        # Import here to avoid circular imports
        from app.services.llm import _generate_response

        response = _generate_response(prompt)
        if not response or "Error:" in response:
            logger.warning(f"LLM categorisation failed: {response}")
            return None

        # Try to extract JSON from response
        json_match = re.search(r"\{.*\}", response, re.DOTALL)
        if json_match:
            result = json.loads(json_match.group())
            # Validate category
            if result.get("category") in FIFA_PRESETS:
                return result
            else:
                logger.warning(
                    f"LLM returned invalid category: {result.get('category')}"
                )
                return None
        else:
            logger.warning(f"LLM response is not valid JSON: {response}")
            return None

    except Exception as e:
        logger.error(f"Failed to categorise headline: {e}")
        return None


def get_fresh_topics(
    max_topics: int = 5,
) -> List[Dict[str, Any]]:
    """
    High-level convenience function: fetch news → categorise → return
    ready-to-generate video topics.

    Returns list of dicts with:
        category, video_subject, video_script_hint, source_headline, source_link
    """
    headlines = fetch_fifa_news(max_items=max_topics * 3)  # fetch more to account for filtering
    topics = []

    for headline in headlines:
        if len(topics) >= max_topics:
            break

        result = categorise_headline(headline["title"], headline.get("description", ""))
        if result:
            topics.append(
                {
                    **result,
                    "source_headline": headline["title"],
                    "source_link": headline.get("link", ""),
                    "source_name": headline.get("source", ""),
                }
            )

    # Mark all fetched headlines as processed
    mark_as_processed(headlines[: len(headlines)])

    return topics
