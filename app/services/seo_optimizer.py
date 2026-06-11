"""
YouTube SEO Title & Metadata Optimizer.

Uses YouTube's public search-suggest API (no API key needed) to find
high-volume keywords and optimize video titles, descriptions, and tags
for maximum Click-Through Rate (CTR).

Usage:
    from app.services.seo_optimizer import optimize_title, generate_seo_metadata

    result = optimize_title("Messi World Cup 2026")
    print(result["optimized_title"])
    print(result["suggestions"])

    meta = generate_seo_metadata(
        subject="Messi World Cup 2026",
        script="Lionel Messi is preparing...",
        category="player_stories",
    )
    print(meta["title"], meta["description"], meta["tags"], meta["hashtags"])
"""

import json
import re
import urllib.parse
from typing import Any, Dict, List, Optional

import requests
from loguru import logger

from app.config import config


# ---------------------------------------------------------------------------
# YouTube Search Suggest API (no API key required)
# ---------------------------------------------------------------------------
_YT_SUGGEST_URL = "https://suggestqueries-clients6.youtube.com/complete/search"


def get_youtube_suggestions(query: str, language: str = "en") -> List[str]:
    """
    Fetch YouTube search autocomplete suggestions for a query.

    This uses the same API that powers YouTube's search bar — no API key needed.
    Returns a list of search phrases that real users are typing.
    """
    try:
        params = {
            "client": "youtube",
            "q": query,
            "hl": language,
            "gl": "US",
            "ds": "yt",
        }
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        resp = requests.get(
            _YT_SUGGEST_URL, params=params, headers=headers, timeout=10
        )
        resp.raise_for_status()

        # Response is JSONP — extract the JSON array
        text = resp.text
        # Format: window.google.ac.h(["query",[["suggestion1"],["suggestion2"],...]])
        json_match = re.search(r"\[.*\]", text)
        if json_match:
            data = json.loads(json_match.group())
            if len(data) >= 2 and isinstance(data[1], list):
                return [item[0] for item in data[1] if isinstance(item, list) and item]
        return []
    except Exception as e:
        logger.warning(f"YouTube suggestions fetch failed: {e}")
        return []


def get_trending_keywords(base_topic: str, language: str = "en") -> List[str]:
    """
    Generate a list of trending keywords around a topic by querying
    YouTube suggestions with different seed patterns.
    """
    all_suggestions = set()

    # Direct query
    suggestions = get_youtube_suggestions(base_topic, language)
    all_suggestions.update(suggestions)

    # Add common YouTube modifiers
    modifiers = [
        f"{base_topic} 2026",
        f"{base_topic} world cup",
        f"{base_topic} highlights",
        f"{base_topic} explained",
        f"{base_topic} reaction",
        f"{base_topic} prediction",
        f"why {base_topic}",
        f"how {base_topic}",
    ]

    for mod in modifiers[:5]:  # Limit to avoid too many requests
        suggestions = get_youtube_suggestions(mod, language)
        all_suggestions.update(suggestions)

    return sorted(list(all_suggestions))


def score_title(title: str, keywords: List[str]) -> float:
    """
    Score a video title based on keyword overlap with trending searches.
    Higher score = better SEO potential.

    Scoring factors:
    - Keyword overlap with trending searches (0-50 pts)
    - Title length (8-60 chars optimal) (0-20 pts)
    - Emotional trigger words (0-15 pts)
    - Number/year inclusion (0-15 pts)
    """
    title_lower = title.lower()
    score = 0.0

    # 1. Keyword overlap (max 50 pts)
    keyword_matches = sum(
        1 for kw in keywords if kw.lower() in title_lower or title_lower in kw.lower()
    )
    score += min(keyword_matches * 10, 50)

    # 2. Title length (max 20 pts) — YouTube Shorts titles work best at 40-70 chars
    title_len = len(title)
    if 40 <= title_len <= 70:
        score += 20
    elif 30 <= title_len <= 80:
        score += 10
    elif title_len > 80:
        score += 0
    else:
        score += 5

    # 3. Emotional trigger words (max 15 pts)
    trigger_words = [
        "incredible", "shocking", "unbelievable", "impossible", "secret",
        "truth", "never", "nobody", "everyone", "greatest", "worst",
        "best", "legendary", "insane", "epic", "finally", "last",
        "first", "only", "broke", "changed", "destroyed", "saved",
    ]
    trigger_matches = sum(1 for tw in trigger_words if tw in title_lower)
    score += min(trigger_matches * 5, 15)

    # 4. Numbers or years (max 15 pts) — "Top 5", "2026", etc.
    if re.search(r"\b\d+\b", title):
        score += 15

    return score


def optimize_title(
    original_title: str,
    language: str = "en",
    max_alternatives: int = 5,
) -> Dict[str, Any]:
    """
    Optimize a video title for YouTube SEO.

    Returns:
        {
            "original_title": "...",
            "optimized_title": "...",  # Best scoring version
            "score": 85.0,
            "suggestions": ["...", "..."],  # Alternative titles
            "trending_keywords": ["...", "..."],
        }
    """
    # Extract core topic from title
    core_words = [w for w in original_title.split() if len(w) > 3]
    core_topic = " ".join(core_words[:5])

    # Get trending keywords
    keywords = get_trending_keywords(core_topic, language)

    # Score the original title
    original_score = score_title(original_title, keywords)

    # Generate alternative titles by trying to incorporate trending keywords
    from app.services.llm import _generate_response

    prompt = f"""You are a YouTube Shorts SEO expert. Given this video title and trending search keywords, 
generate {max_alternatives} alternative titles that are MORE clickable and SEO-optimized.

ORIGINAL TITLE: {original_title}

TRENDING KEYWORDS ON YOUTUBE RIGHT NOW:
{chr(10).join(f'- {kw}' for kw in keywords[:15])}

RULES:
1. Each title must be 40-70 characters
2. Include at least one trending keyword
3. Use emotional trigger words (shocking, incredible, nobody expected, etc.)
4. Include numbers or years when relevant
5. Make it irresistible to click

Return ONLY a JSON array of strings, no markdown:
["{original_title} (improved)", "alternative 2", ...]"""

    alternatives = []
    try:
        response = _generate_response(prompt)
        if response and "Error:" not in response:
            json_match = re.search(r"\[.*\]", response, re.DOTALL)
            if json_match:
                alternatives = json.loads(json_match.group())
    except Exception as e:
        logger.warning(f"Failed to generate alternative titles: {e}")

    # Score all titles and pick the best
    all_titles = [original_title] + alternatives
    scored = [(t, score_title(t, keywords)) for t in all_titles]
    scored.sort(key=lambda x: x[1], reverse=True)

    best_title, best_score = scored[0]

    return {
        "original_title": original_title,
        "optimized_title": best_title,
        "score": best_score,
        "original_score": original_score,
        "suggestions": [t for t, _ in scored[1:max_alternatives + 1]],
        "trending_keywords": keywords[:20],
    }


def generate_seo_metadata(
    subject: str,
    script: str = "",
    category: str = "",
    language: str = "en",
) -> Dict[str, Any]:
    """
    Generate complete YouTube SEO metadata for a video.

    Returns:
        {
            "title": "...",
            "description": "...",
            "tags": ["...", "..."],
            "hashtags": ["#shorts", "#worldcup", ...],
        }
    """
    # Get trending keywords for hashtag generation
    core_words = [w for w in subject.split() if len(w) > 3]
    core_topic = " ".join(core_words[:4])
    keywords = get_trending_keywords(core_topic, language)

    # Generate optimized metadata using LLM
    from app.services.llm import _generate_response

    prompt = f"""You are a YouTube SEO expert specializing in YouTube Shorts about FIFA World Cup 2026.

Generate optimized metadata for this video:

VIDEO TITLE: {subject}
VIDEO SCRIPT: {script[:500] if script else 'N/A'}
CONTENT CATEGORY: {category or 'football/soccer'}

TRENDING SEARCH TERMS: {', '.join(keywords[:10])}

Generate:
1. An SEO-optimized TITLE (40-70 chars, clickbait but honest)
2. A YouTube DESCRIPTION (2-3 sentences, include keywords, add a CTA)
3. 15 relevant TAGS (mix of broad and specific)
4. 8 HASHTAGS (always include #shorts #worldcup #fifa2026)

Return ONLY valid JSON, no markdown:
{{"title": "...", "description": "...", "tags": ["tag1", "tag2", ...], "hashtags": ["#shorts", "#worldcup", ...]}}"""

    try:
        response = _generate_response(prompt)
        if response and "Error:" not in response:
            json_match = re.search(r"\{.*\}", response, re.DOTALL)
            if json_match:
                result = json.loads(json_match.group())
                # Ensure hashtags always include essentials
                essential_hashtags = ["#shorts", "#worldcup", "#fifa2026", "#football"]
                existing = set(h.lower() for h in result.get("hashtags", []))
                for h in essential_hashtags:
                    if h.lower() not in existing:
                        result.setdefault("hashtags", []).append(h)
                return result
    except Exception as e:
        logger.warning(f"Failed to generate SEO metadata: {e}")

    # Fallback: basic metadata
    return {
        "title": subject,
        "description": f"{subject}. Subscribe for more FIFA 2026 World Cup content!",
        "tags": [
            "FIFA 2026", "World Cup", "football", "soccer", "shorts",
            "FIFA World Cup 2026", category or "sports",
        ],
        "hashtags": ["#shorts", "#worldcup", "#fifa2026", "#football", "#soccer"],
    }


def generate_thumbnail_text(subject: str) -> Dict[str, str]:
    """
    Generate text overlays for video thumbnails.

    Returns:
        {
            "main_text": "MESSI'S\nLAST DANCE",  # 2-4 words, ALL CAPS
            "sub_text": "World Cup 2026",
            "emoji": "⚽🔥",
        }
    """
    from app.services.llm import _generate_response

    prompt = f"""You create YouTube Shorts thumbnail text overlays for FIFA 2026 videos.

VIDEO TITLE: {subject}

Generate:
1. MAIN TEXT: 2-4 impactful words in ALL CAPS (what viewers see first)
2. SUB TEXT: Short context line (3-5 words)
3. EMOJI: 2-3 relevant emojis

Return ONLY valid JSON:
{{"main_text": "TEXT HERE", "sub_text": "context", "emoji": "⚽🔥"}}"""

    try:
        response = _generate_response(prompt)
        if response and "Error:" not in response:
            json_match = re.search(r"\{.*\}", response, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
    except Exception as e:
        logger.warning(f"Failed to generate thumbnail text: {e}")

    # Fallback
    words = subject.upper().split()[:4]
    return {
        "main_text": " ".join(words),
        "sub_text": "World Cup 2026",
        "emoji": "⚽🔥",
    }
