"""
FIFA 2026 — Auto-Generate Videos from Live News

Watches FIFA World Cup news feeds and automatically generates
YouTube Shorts videos from trending stories.

Usage:
    # Dry run — see what news is available and how it would be categorised
    python auto_generate.py --dry-run

    # Generate ONE video from the freshest news
    python auto_generate.py --once

    # Generate up to 5 videos from latest news
    python auto_generate.py --once --max-videos 5

    # Run continuously — check every 2 hours and auto-generate
    python auto_generate.py --watch --interval 7200

    # Run continuously — check every 30 minutes, max 3 videos per cycle
    python auto_generate.py --watch --interval 1800 --max-videos 3
"""

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone

# Add project root to path
root_dir = os.path.dirname(os.path.realpath(__file__))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

from loguru import logger

from app.services.fifa_news import (
    fetch_fifa_news,
    categorise_headline,
    mark_as_processed,
    get_fresh_topics,
)
from app.services.fifa_presets import FIFA_PRESETS, FIFA_VIDEO_DEFAULTS
from app.services import task as tm
from app.utils import utils


def generate_from_news(
    max_videos: int = 1,
    dry_run: bool = False,
) -> list[dict]:
    """
    Fetch latest FIFA news, categorise it, and generate videos.

    Returns list of generation results.
    """
    logger.info("📡 Fetching latest FIFA World Cup news...")
    headlines = fetch_fifa_news(max_items=max_videos * 3)

    if not headlines:
        logger.warning("No new FIFA news found. RSS feeds may be empty or all stories already processed.")
        return []

    logger.info(f"📰 Found {len(headlines)} new headlines")

    results = []
    processed = []

    for headline in headlines:
        if len(results) >= max_videos:
            break

        title = headline["title"]
        description = headline.get("description", "")
        source = headline.get("source", "Unknown")

        logger.info(f"\n📰 [{source}] {title}")

        if dry_run:
            # Still categorise in dry-run to show what would happen
            cat_result = categorise_headline(title, description)
            if cat_result:
                category_label = FIFA_PRESETS.get(
                    cat_result["category"], {}
                ).get("label", cat_result["category"])
                logger.info(
                    f"   🏷️  Category: {category_label}\n"
                    f"   📝 Video subject: {cat_result['video_subject']}\n"
                    f"   💡 Script hint: {cat_result['video_script_hint']}"
                )
                results.append(
                    {
                        "headline": title,
                        "source": source,
                        "category": cat_result["category"],
                        "video_subject": cat_result["video_subject"],
                        "script_hint": cat_result["video_script_hint"],
                        "status": "DRY_RUN",
                        "videos": [],
                    }
                )
            else:
                logger.warning(f"   ⚠️  Could not categorise this headline")
            processed.append(headline)
            continue

        # Categorise the headline
        cat_result = categorise_headline(title, description)
        if not cat_result:
            logger.warning(f"   ⚠️  Skipping — could not categorise")
            processed.append(headline)
            continue

        category_id = cat_result["category"]
        video_subject = cat_result["video_subject"]
        script_hint = cat_result.get("video_script_hint", "")
        preset = FIFA_PRESETS[category_id]

        logger.info(
            f"   🏷️  Category: {preset['label']}\n"
            f"   📝 Generating: {video_subject}"
        )

        # Build params
        from generate_fifa_videos import build_fifa_params

        params = build_fifa_params(
            subject=video_subject,
            category_id=category_id,
            custom_script_hint=script_hint,
        )

        # Generate the video
        task_id = utils.get_uuid()
        try:
            result = tm.start(task_id=task_id, params=params)
            videos = result.get("videos", []) if result else []

            if videos:
                logger.success(f"   ✅ Generated: {videos}")
                status = "SUCCESS"
            else:
                logger.error(f"   ❌ Generation failed")
                status = "FAILED"

            results.append(
                {
                    "headline": title,
                    "source": source,
                    "category": category_id,
                    "video_subject": video_subject,
                    "script_hint": script_hint,
                    "task_id": task_id,
                    "status": status,
                    "videos": videos,
                }
            )
        except Exception as e:
            logger.error(f"   ❌ Error: {e}")
            results.append(
                {
                    "headline": title,
                    "source": source,
                    "category": category_id,
                    "video_subject": video_subject,
                    "task_id": task_id,
                    "status": f"ERROR: {str(e)}",
                    "videos": [],
                }
            )

        processed.append(headline)

    # Mark processed headlines
    if processed:
        mark_as_processed(processed)

    return results


def print_results(results: list[dict], mode: str = ""):
    """Print generation results."""
    print("\n" + "=" * 80)
    print(f"  ⚽ FIFA 2026 — Auto-Generation Results {mode}")
    print("=" * 80)

    if not results:
        print("  No new stories to process.")
    else:
        for r in results:
            category_label = FIFA_PRESETS.get(r.get("category", ""), {}).get(
                "label", r.get("category", "?")
            )
            status_icon = {
                "SUCCESS": "✅",
                "DRY_RUN": "🔍",
                "FAILED": "❌",
            }.get(r.get("status", ""), "❌")

            print(f"\n  {status_icon} [{category_label}]")
            print(f"     📰 News: {r.get('headline', '?')}")
            print(f"     📝 Video: {r.get('video_subject', '?')}")
            if r.get("videos"):
                for v in r["videos"]:
                    print(f"     📹 {v}")

    total = len(results)
    success = sum(1 for r in results if r.get("status") == "SUCCESS")
    dry = sum(1 for r in results if r.get("status") == "DRY_RUN")

    print("\n" + "-" * 80)
    if dry:
        print(f"  🔍 Dry run: {dry} videos would be generated")
    else:
        print(f"  Total: {total} | ✅ Success: {success} | ❌ Failed: {total - success}")
    print("=" * 80 + "\n")


def main():
    parser = argparse.ArgumentParser(
        description="⚽ FIFA 2026 — Auto-Generate Videos from Live News"
    )
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be generated without generating",
    )
    mode.add_argument(
        "--once",
        action="store_true",
        help="Generate videos from latest news once, then exit",
    )
    mode.add_argument(
        "--watch",
        action="store_true",
        help="Run continuously, checking for news on a schedule",
    )
    parser.add_argument(
        "--max-videos",
        type=int,
        default=1,
        help="Maximum videos to generate per cycle (default: 1)",
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=7200,
        help="Seconds between checks in --watch mode (default: 7200 = 2 hours)",
    )
    args = parser.parse_args()

    if args.dry_run:
        logger.info("🔍 DRY RUN MODE — no videos will be generated\n")
        results = generate_from_news(max_videos=args.max_videos, dry_run=True)
        print_results(results, mode="(Dry Run)")
        return 0

    if args.once:
        logger.info(f"⚡ ONE-SHOT MODE — generating up to {args.max_videos} video(s)\n")
        results = generate_from_news(max_videos=args.max_videos)
        print_results(results)

        # Save results
        output_dir = utils.storage_dir("fifa_auto", create=True)
        output_file = os.path.join(output_dir, f"auto-{utils.get_uuid()[:8]}.json")
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        logger.info(f"Results saved to: {output_file}")
        return 0

    if args.watch:
        logger.info(
            f"👁️  WATCH MODE — checking every {args.interval}s, "
            f"max {args.max_videos} video(s) per cycle\n"
        )
        cycle = 0
        while True:
            cycle += 1
            now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
            logger.info(f"\n{'='*60}")
            logger.info(f"  Cycle #{cycle} — {now}")
            logger.info(f"{'='*60}")

            try:
                results = generate_from_news(max_videos=args.max_videos)
                print_results(results, mode=f"(Cycle #{cycle})")

                # Save cycle results
                output_dir = utils.storage_dir("fifa_auto", create=True)
                output_file = os.path.join(
                    output_dir, f"cycle-{cycle}-{utils.get_uuid()[:8]}.json"
                )
                with open(output_file, "w", encoding="utf-8") as f:
                    json.dump(results, f, indent=2, ensure_ascii=False)
            except Exception as e:
                logger.error(f"Cycle #{cycle} failed: {e}")

            logger.info(
                f"💤 Sleeping {args.interval}s until next check..."
            )
            time.sleep(args.interval)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
