"""
YouTube Performance Tracker.

Tracks video performance metrics using YouTube Analytics API and
feeds insights back into content strategy.

Usage:
    from app.services.youtube_analytics import (
        get_video_performance,
        get_channel_overview,
        get_best_performing_category,
        generate_performance_report,
    )

    # Get performance of recent videos
    overview = get_channel_overview(days=7)
    print(f"Views this week: {overview['total_views']}")

    # Find best performing content type
    best = get_best_performing_category()
    print(f"Best category: {best}")

    # Generate full report
    report = generate_performance_report()
    print(report)
"""

import json
import os
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from loguru import logger

from app.config import config
from app.utils import utils


# Local performance tracking (works without YouTube API)
_PERFORMANCE_DIR = utils.storage_dir("youtube_performance", create=True)
_LOCAL_TRACKING_FILE = os.path.join(_PERFORMANCE_DIR, "video_tracker.json")


def _load_tracking_data() -> dict:
    """Load local video tracking data."""
    if os.path.isfile(_LOCAL_TRACKING_FILE):
        try:
            with open(_LOCAL_TRACKING_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            pass
    return {"videos": [], "last_updated": None}


def _save_tracking_data(data: dict):
    """Save local video tracking data."""
    data["last_updated"] = datetime.now(timezone.utc).isoformat()
    with open(_LOCAL_TRACKING_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def track_video(
    video_id: str,
    title: str,
    category: str = "",
    language: str = "en",
    upload_time: Optional[str] = None,
    subject: str = "",
):
    """
    Track a newly uploaded video for performance monitoring.

    Call this after uploading a video to YouTube.
    """
    data = _load_tracking_data()

    # Check for duplicates
    existing_ids = {v.get("video_id") for v in data["videos"]}
    if video_id in existing_ids:
        logger.debug(f"Video {video_id} already tracked")
        return

    data["videos"].append({
        "video_id": video_id,
        "title": title,
        "category": category,
        "language": language,
        "subject": subject,
        "upload_time": upload_time or datetime.now(timezone.utc).isoformat(),
        "metrics": {},  # Updated by fetch_metrics()
    })

    _save_tracking_data(data)
    logger.info(f"Tracking video: {title} ({video_id})")


def fetch_metrics_from_youtube(video_ids: Optional[List[str]] = None) -> Dict[str, Dict]:
    """
    Fetch current metrics from YouTube for tracked videos.

    Requires YouTube API authentication (see youtube_setup.py).

    Returns dict of video_id -> metrics.
    """
    try:
        from app.services.youtube_upload import _get_youtube_service
        youtube = _get_youtube_service()
    except Exception as e:
        logger.warning(f"YouTube API not available for metrics: {e}")
        return {}

    data = _load_tracking_data()

    if video_ids is None:
        video_ids = [v["video_id"] for v in data["videos"] if v.get("video_id")]

    if not video_ids:
        return {}

    all_metrics = {}

    # YouTube API accepts up to 50 video IDs per request
    for i in range(0, len(video_ids), 50):
        batch = video_ids[i : i + 50]
        try:
            response = youtube.videos().list(
                part="statistics,snippet",
                id=",".join(batch),
            ).execute()

            for item in response.get("items", []):
                vid = item["id"]
                stats = item.get("statistics", {})
                all_metrics[vid] = {
                    "views": int(stats.get("viewCount", 0)),
                    "likes": int(stats.get("likeCount", 0)),
                    "comments": int(stats.get("commentCount", 0)),
                    "fetched_at": datetime.now(timezone.utc).isoformat(),
                }
        except Exception as e:
            logger.warning(f"Failed to fetch metrics batch: {e}")

    # Update local tracking data
    for video in data["videos"]:
        vid = video.get("video_id")
        if vid and vid in all_metrics:
            video["metrics"] = all_metrics[vid]

    _save_tracking_data(data)

    return all_metrics


def get_video_performance(
    video_id: Optional[str] = None,
    last_n: int = 10,
) -> List[Dict[str, Any]]:
    """
    Get performance data for tracked videos.

    Args:
        video_id: Specific video to check, or None for all
        last_n: Number of most recent videos to return

    Returns list of video performance dicts.
    """
    data = _load_tracking_data()
    videos = data.get("videos", [])

    if video_id:
        videos = [v for v in videos if v.get("video_id") == video_id]

    # Sort by upload time (newest first)
    videos.sort(key=lambda v: v.get("upload_time", ""), reverse=True)

    return videos[:last_n]


def get_channel_overview(days: int = 7) -> Dict[str, Any]:
    """
    Get overview metrics for the channel over the last N days.
    """
    data = _load_tracking_data()
    videos = data.get("videos", [])

    cutoff = datetime.now(timezone.utc) - timedelta(days=days)

    recent = []
    for v in videos:
        try:
            upload_time = datetime.fromisoformat(v.get("upload_time", ""))
            if upload_time >= cutoff:
                recent.append(v)
        except (ValueError, TypeError):
            continue

    total_views = sum(v.get("metrics", {}).get("views", 0) for v in recent)
    total_likes = sum(v.get("metrics", {}).get("likes", 0) for v in recent)
    total_comments = sum(v.get("metrics", {}).get("comments", 0) for v in recent)
    total_videos = len(recent)

    avg_views = total_views / total_videos if total_videos else 0

    return {
        "period_days": days,
        "total_videos": total_videos,
        "total_views": total_views,
        "total_likes": total_likes,
        "total_comments": total_comments,
        "avg_views_per_video": round(avg_views, 1),
        "estimated_revenue_usd": round(total_views * 0.004, 2),  # ~$4 RPM estimate
    }


def get_best_performing_category() -> Dict[str, Any]:
    """
    Analyze which content category performs best.

    Returns:
        {
            "best_category": "player_stories",
            "avg_views": 50000,
            "category_stats": {...}
        }
    """
    data = _load_tracking_data()
    videos = data.get("videos", [])

    # Group by category
    category_stats: Dict[str, Dict] = {}
    for v in videos:
        cat = v.get("category", "unknown")
        views = v.get("metrics", {}).get("views", 0)
        likes = v.get("metrics", {}).get("likes", 0)

        if cat not in category_stats:
            category_stats[cat] = {"total_views": 0, "total_likes": 0, "count": 0}

        category_stats[cat]["total_views"] += views
        category_stats[cat]["total_likes"] += likes
        category_stats[cat]["count"] += 1

    # Calculate averages
    for cat, stats in category_stats.items():
        count = stats["count"]
        stats["avg_views"] = round(stats["total_views"] / count, 1) if count else 0
        stats["avg_likes"] = round(stats["total_likes"] / count, 1) if count else 0

    # Find best category
    best_cat = max(
        category_stats.items(),
        key=lambda x: x[1].get("avg_views", 0),
        default=("unknown", {}),
    )

    return {
        "best_category": best_cat[0],
        "best_avg_views": best_cat[1].get("avg_views", 0),
        "category_stats": category_stats,
    }


def get_best_performing_language() -> Dict[str, Any]:
    """
    Analyze which language performs best.
    """
    data = _load_tracking_data()
    videos = data.get("videos", [])

    lang_stats: Dict[str, Dict] = {}
    for v in videos:
        lang = v.get("language", "en")
        views = v.get("metrics", {}).get("views", 0)

        if lang not in lang_stats:
            lang_stats[lang] = {"total_views": 0, "count": 0}

        lang_stats[lang]["total_views"] += views
        lang_stats[lang]["count"] += 1

    for lang, stats in lang_stats.items():
        count = stats["count"]
        stats["avg_views"] = round(stats["total_views"] / count, 1) if count else 0

    best_lang = max(
        lang_stats.items(),
        key=lambda x: x[1].get("avg_views", 0),
        default=("en", {}),
    )

    return {
        "best_language": best_lang[0],
        "best_avg_views": best_lang[1].get("avg_views", 0),
        "language_stats": lang_stats,
    }


def generate_performance_report() -> str:
    """
    Generate a human-readable performance report.
    """
    # Try to refresh metrics from YouTube
    try:
        fetch_metrics_from_youtube()
    except Exception:
        pass

    overview_7d = get_channel_overview(days=7)
    overview_30d = get_channel_overview(days=30)
    best_cat = get_best_performing_category()
    best_lang = get_best_performing_language()
    recent = get_video_performance(last_n=5)

    lines = [
        "=" * 60,
        "  ⚽ FIFA 2026 — YouTube Performance Report",
        "=" * 60,
        "",
        "📊 Last 7 Days:",
        f"   Videos uploaded: {overview_7d['total_videos']}",
        f"   Total views: {overview_7d['total_views']:,}",
        f"   Total likes: {overview_7d['total_likes']:,}",
        f"   Avg views/video: {overview_7d['avg_views_per_video']:,.0f}",
        f"   Est. revenue: ${overview_7d['estimated_revenue_usd']:.2f}",
        "",
        "📊 Last 30 Days:",
        f"   Videos uploaded: {overview_30d['total_videos']}",
        f"   Total views: {overview_30d['total_views']:,}",
        f"   Est. revenue: ${overview_30d['estimated_revenue_usd']:.2f}",
        "",
    ]

    if best_cat.get("category_stats"):
        lines.append("🏆 Best Performing Category:")
        lines.append(
            f"   {best_cat['best_category']} "
            f"(avg {best_cat['best_avg_views']:,.0f} views)"
        )
        lines.append("")
        lines.append("   Category Breakdown:")
        for cat, stats in sorted(
            best_cat["category_stats"].items(),
            key=lambda x: x[1].get("avg_views", 0),
            reverse=True,
        ):
            lines.append(
                f"   - {cat}: {stats['count']} videos, "
                f"avg {stats['avg_views']:,.0f} views"
            )
        lines.append("")

    if best_lang.get("language_stats"):
        lines.append("🌍 Best Performing Language:")
        lines.append(
            f"   {best_lang['best_language']} "
            f"(avg {best_lang['best_avg_views']:,.0f} views)"
        )
        lines.append("")

    if recent:
        lines.append("🎬 Recent Videos:")
        for v in recent:
            views = v.get("metrics", {}).get("views", "?")
            likes = v.get("metrics", {}).get("likes", "?")
            title = v.get("title", "Untitled")[:50]
            lines.append(f"   - {title} | 👁 {views} | 👍 {likes}")
        lines.append("")

    lines.append("=" * 60)

    report = "\n".join(lines)
    
    # Save report to file
    report_file = os.path.join(
        _PERFORMANCE_DIR,
        f"report-{datetime.now().strftime('%Y%m%d-%H%M')}.txt",
    )
    with open(report_file, "w", encoding="utf-8") as f:
        f.write(report)

    return report
