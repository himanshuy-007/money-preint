"""
FIFA 2026 â€” Batch Video Generation Script

Bulk-generate YouTube Shorts about the FIFA 2026 World Cup
from the pre-built content presets.

Usage:
    # Generate 3 Player Stories videos
    python generate_fifa_videos.py --category player_stories --count 3

    # Generate 2 videos from EVERY category (10 total)
    python generate_fifa_videos.py --all --count 2

    # Generate 1 random FIFA video
    python generate_fifa_videos.py --random

    # Multi-language: generate in English + Spanish + Portuguese
    python generate_fifa_videos.py --category player_stories --languages en,es,pt

    # Auto-upload to YouTube after generation
    python generate_fifa_videos.py --random --upload

    # SEO-optimize titles before generation
    python generate_fifa_videos.py --category predictions_reactions --seo

    # Dry run â€” show what would be generated without actually generating
    python generate_fifa_videos.py --all --count 1 --dry-run
"""

import argparse
import json
import sys
import os

# Add project root to path
root_dir = os.path.dirname(os.path.realpath(__file__))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

from loguru import logger

from app.models.schema import VideoParams
from app.services.fifa_presets import (
    FIFA_PRESETS,
    FIFA_VIDEO_DEFAULTS,
    get_category_ids,
    get_random_topic,
)
from app.services import task as tm
from app.utils import utils


def build_fifa_params(
    subject: str,
    category_id: str,
    custom_script_hint: str = "",
) -> VideoParams:
    """Build VideoParams pre-filled with FIFA Shorts-optimised settings."""
    preset = FIFA_PRESETS[category_id]

    # Combine search terms into comma-separated string
    search_terms = ", ".join(preset["search_terms"])

    # Build additional prompt from script hint if provided (from news)
    script_prompt = custom_script_hint or ""

    return VideoParams(
        video_subject=subject,
        video_script="",  # Let the LLM generate it
        video_terms=search_terms,
        video_aspect=FIFA_VIDEO_DEFAULTS["video_aspect"],
        video_concat_mode=FIFA_VIDEO_DEFAULTS["video_concat_mode"],
        video_clip_duration=preset["clip_duration"],
        video_count=FIFA_VIDEO_DEFAULTS["video_count"],
        video_source="pexels",
        voice_name=FIFA_VIDEO_DEFAULTS["voice_name"],
        voice_volume=FIFA_VIDEO_DEFAULTS["voice_volume"],
        voice_rate=FIFA_VIDEO_DEFAULTS["voice_rate"],
        bgm_type=FIFA_VIDEO_DEFAULTS["bgm_type"],
        bgm_volume=FIFA_VIDEO_DEFAULTS["bgm_volume"],
        subtitle_enabled=FIFA_VIDEO_DEFAULTS["subtitle_enabled"],
        subtitle_position=FIFA_VIDEO_DEFAULTS["subtitle_position"],
        text_fore_color=FIFA_VIDEO_DEFAULTS["text_fore_color"],
        stroke_color=FIFA_VIDEO_DEFAULTS["stroke_color"],
        stroke_width=FIFA_VIDEO_DEFAULTS["stroke_width"],
        font_size=FIFA_VIDEO_DEFAULTS["font_size"],
        paragraph_number=preset["paragraph_number"],
        custom_system_prompt=preset["system_prompt"],
        video_script_prompt=script_prompt,
    )


def generate_for_category(
    category_id: str,
    count: int = 1,
    dry_run: bool = False,
) -> list[dict]:
    """Generate videos for a single content category."""
    preset = FIFA_PRESETS[category_id]
    subjects = preset["subjects"]
    results = []

    # Pick subjects sequentially, wrapping around if count > len(subjects)
    for i in range(count):
        subject = subjects[i % len(subjects)]
        task_id = utils.get_uuid()

        logger.info(
            f"[{preset['label']}] ({i + 1}/{count}) "
            f"Subject: {subject}"
        )

        if dry_run:
            results.append(
                {
                    "category": category_id,
                    "subject": subject,
                    "task_id": task_id,
                    "status": "DRY_RUN",
                    "videos": [],
                }
            )
            continue

        params = build_fifa_params(subject=subject, category_id=category_id)
        try:
            result = tm.start(task_id=task_id, params=params)
            videos = result.get("videos", []) if result else []
            status = "SUCCESS" if videos else "FAILED"
            results.append(
                {
                    "category": category_id,
                    "subject": subject,
                    "task_id": task_id,
                    "status": status,
                    "videos": videos,
                }
            )
            if videos:
                logger.success(f"  âœ… Generated: {videos}")
            else:
                logger.error(f"  âŒ Generation failed for: {subject}")
        except Exception as e:
            logger.error(f"  âŒ Error: {e}")
            results.append(
                {
                    "category": category_id,
                    "subject": subject,
                    "task_id": task_id,
                    "status": f"ERROR: {str(e)}",
                    "videos": [],
                }
            )

    return results


def seo_optimize_results(results: list[dict]) -> list[dict]:
    """Apply SEO optimization to video titles in results."""
    try:
        from app.services.seo_optimizer import optimize_title, generate_seo_metadata

        for r in results:
            if r.get("status") in ("SUCCESS", "DRY_RUN") and r.get("subject"):
                seo = optimize_title(r["subject"])
                if seo.get("optimized_title") != r["subject"]:
                    logger.info(
                        f"  SEO: '{r['subject']}' -> '{seo['optimized_title']}' "
                        f"(score: {seo.get('original_score', 0):.0f} -> {seo.get('score', 0):.0f})"
                    )
                    r["original_subject"] = r["subject"]
                    r["subject"] = seo["optimized_title"]
                    r["seo_score"] = seo.get("score", 0)

                # Generate full metadata
                meta = generate_seo_metadata(
                    subject=r["subject"],
                    category=r.get("category", ""),
                )
                r["seo_metadata"] = meta
    except Exception as e:
        logger.warning(f"SEO optimization failed: {e}")

    return results


def upload_results_to_youtube(results: list[dict]) -> list[dict]:
    """Upload generated videos to YouTube."""
    try:
        from app.services.youtube_upload import upload_video, is_authenticated
        from app.services.youtube_analytics import track_video

        if not is_authenticated():
            logger.warning("YouTube not authenticated. Run: python youtube_setup.py")
            return results

        for r in results:
            if r.get("status") != "SUCCESS" or not r.get("videos"):
                continue

            for video_path in r["videos"]:
                if not os.path.isfile(video_path):
                    continue

                # Use SEO metadata if available
                meta = r.get("seo_metadata", {})
                title = meta.get("title", r.get("subject", "FIFA 2026"))
                description = meta.get("description", "")
                tags = meta.get("tags", ["FIFA 2026", "World Cup", "Shorts"])

                upload_result = upload_video(
                    video_path=video_path,
                    title=title,
                    description=description,
                    tags=tags,
                )

                r["upload"] = upload_result

                # Track for performance monitoring
                if upload_result.get("video_id"):
                    track_video(
                        video_id=upload_result["video_id"],
                        title=title,
                        category=r.get("category", ""),
                        language=r.get("language", "en"),
                        subject=r.get("subject", ""),
                    )

    except Exception as e:
        logger.warning(f"YouTube upload failed: {e}")

    return results


def print_summary(all_results: list[dict]):
    """Print a summary table of generated videos."""
    print("\n" + "=" * 80)
    print("  âš½ FIFA 2026 â€” Video Generation Summary")
    print("=" * 80)

    total = len(all_results)
    success = sum(1 for r in all_results if r["status"] == "SUCCESS")
    failed = sum(1 for r in all_results if r["status"] not in ("SUCCESS", "DRY_RUN"))
    dry_run = sum(1 for r in all_results if r["status"] == "DRY_RUN")

    for r in all_results:
        category_label = FIFA_PRESETS.get(r.get("category", ""), {}).get("label", r.get("category", "?"))
        status_icon = {"SUCCESS": "âœ…", "DRY_RUN": "ðŸ”", "FAILED": "âŒ"}.get(
            r["status"], "âŒ"
        )
        lang = f" [{r.get('language', '')}]" if r.get("language") else ""
        print(f"  {status_icon} [{category_label}]{lang} {r['subject']}")
        if r.get("videos"):
            for v in r["videos"]:
                print(f"      ðŸ“¹ {v}")
        if r.get("upload", {}).get("url"):
            print(f"      ðŸ”— {r['upload']['url']}")

    print("-" * 80)
    if dry_run:
        print(f"  ðŸ” Dry run: {dry_run} videos would be generated")
    else:
        uploaded = sum(1 for r in all_results if r.get("upload", {}).get("status") == "uploaded")
        print(f"  Total: {total} | âœ… Success: {success} | âŒ Failed: {failed}")
        if uploaded:
            print(f"  ðŸ“¤ Uploaded to YouTube: {uploaded}")
    print("=" * 80 + "\n")


def main():
    parser = argparse.ArgumentParser(
        description="âš½ FIFA 2026 â€” Batch YouTube Shorts Generator"
    )
    parser.add_argument(
        "--category",
        choices=get_category_ids(),
        help="Generate videos for a specific category",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Generate videos for ALL categories",
    )
    parser.add_argument(
        "--random",
        action="store_true",
        help="Generate one video from a random category",
    )
    parser.add_argument(
        "--count",
        type=int,
        default=1,
        help="Number of videos per category (default: 1)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be generated without generating",
    )
    parser.add_argument(
        "--languages",
        type=str,
        default="",
        help="Comma-separated language codes for multi-language generation (e.g., en,es,pt,ar,hi)",
    )
    parser.add_argument(
        "--upload",
        action="store_true",
        help="Auto-upload generated videos to YouTube",
    )
    parser.add_argument(
        "--seo",
        action="store_true",
        help="SEO-optimize video titles before generation",
    )
    args = parser.parse_args()

    if not any([args.category, args.all, args.random]):
        parser.print_help()
        return 1

    all_results = []

    # Parse languages
    languages = [l.strip() for l in args.languages.split(",") if l.strip()] if args.languages else []

    if args.random:
        category_id, subject, preset = get_random_topic()
        logger.info(f"ðŸŽ² Random pick: [{preset['label']}] {subject}")
        if args.dry_run:
            all_results.append(
                {
                    "category": category_id,
                    "subject": subject,
                    "task_id": "dry-run",
                    "status": "DRY_RUN",
                    "videos": [],
                }
            )
        elif languages:
            # Multi-language generation
            from app.services.multilang import generate_multilang_videos
            lang_results = generate_multilang_videos(
                subject=subject,
                category_id=category_id,
                languages=languages,
                dry_run=False,
            )
            for lr in lang_results:
                all_results.append({
                    "category": category_id,
                    "subject": lr["subject"],
                    "language": lr["language"],
                    "task_id": lr.get("task_id", ""),
                    "status": lr["status"],
                    "videos": lr.get("videos", []),
                })
        else:
            params = build_fifa_params(subject=subject, category_id=category_id)
            task_id = utils.get_uuid()
            result = tm.start(task_id=task_id, params=params)
            videos = result.get("videos", []) if result else []
            all_results.append(
                {
                    "category": category_id,
                    "subject": subject,
                    "task_id": task_id,
                    "status": "SUCCESS" if videos else "FAILED",
                    "videos": videos,
                }
            )
    elif args.all:
        for category_id in get_category_ids():
            if languages:
                from app.services.multilang import generate_multilang_videos
                subject = FIFA_PRESETS[category_id]["subjects"][0]
                for i in range(args.count):
                    subj = FIFA_PRESETS[category_id]["subjects"][i % len(FIFA_PRESETS[category_id]["subjects"])]
                    lang_results = generate_multilang_videos(
                        subject=subj,
                        category_id=category_id,
                        languages=languages,
                        dry_run=args.dry_run,
                    )
                    for lr in lang_results:
                        all_results.append({
                            "category": category_id,
                            "subject": lr["subject"],
                            "language": lr["language"],
                            "task_id": lr.get("task_id", ""),
                            "status": lr["status"],
                            "videos": lr.get("videos", []),
                        })
            else:
                results = generate_for_category(
                    category_id, count=args.count, dry_run=args.dry_run
                )
                all_results.extend(results)
    elif args.category:
        if languages:
            from app.services.multilang import generate_multilang_videos
            for i in range(args.count):
                subj = FIFA_PRESETS[args.category]["subjects"][i % len(FIFA_PRESETS[args.category]["subjects"])]
                lang_results = generate_multilang_videos(
                    subject=subj,
                    category_id=args.category,
                    languages=languages,
                    dry_run=args.dry_run,
                )
                for lr in lang_results:
                    all_results.append({
                        "category": args.category,
                        "subject": lr["subject"],
                        "language": lr["language"],
                        "task_id": lr.get("task_id", ""),
                        "status": lr["status"],
                        "videos": lr.get("videos", []),
                    })
        else:
            results = generate_for_category(
                args.category, count=args.count, dry_run=args.dry_run
            )
            all_results.extend(results)

    # Apply SEO optimization
    if args.seo:
        logger.info("ðŸ” Applying SEO optimization...")
        all_results = seo_optimize_results(all_results)

    # Upload to YouTube
    if args.upload and not args.dry_run:
        logger.info("ðŸ“¤ Uploading to YouTube...")
        all_results = upload_results_to_youtube(all_results)

    print_summary(all_results)

    # Save results to JSON
    output_file = os.path.join(
        utils.storage_dir("fifa_batch", create=True),
        f"batch-{utils.get_uuid()[:8]}.json",
    )
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(all_results, f, indent=2, ensure_ascii=False)
    logger.info(f"Results saved to: {output_file}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
