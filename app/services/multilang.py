"""
Multi-Language Video Factory for FIFA 2026.

Generates the same video topic in multiple languages, each with a
localized script, appropriate TTS voice, and language-specific
search terms. Same stock footage is reused across languages.

Supported languages:
  - English (US)  — en-US-JennyNeural-Female
  - Spanish (MX)  — es-MX-DaliaNeural-Female
  - Portuguese (BR) — pt-BR-FranciscaNeural-Female
  - Arabic (SA)   — ar-SA-ZariyahNeural-Female
  - Hindi (IN)    — hi-IN-SwaraNeural-Female

Usage:
    from app.services.multilang import generate_multilang_videos, LANGUAGE_CONFIGS

    results = generate_multilang_videos(
        subject="Messi's Last Dance at the 2026 World Cup",
        category_id="player_stories",
        languages=["en", "es", "pt"],
    )
"""

import json
import re
from typing import Any, Dict, List, Optional

from loguru import logger

from app.config import config
from app.services.llm import _generate_response
from app.utils import utils


# ---------------------------------------------------------------------------
# Language configurations
# ---------------------------------------------------------------------------
LANGUAGE_CONFIGS: Dict[str, Dict[str, Any]] = {
    "en": {
        "code": "en",
        "name": "English",
        "flag": "🇺🇸",
        "voice_name": "en-US-JennyNeural-Female",
        "video_language": "en",
        "audience": "400M+ speakers",
        "localization_hint": (
            "Write in natural American English. Use casual, energetic sports "
            "commentary style. Reference American sports analogies when helpful."
        ),
        "search_suffix": "",  # English terms are the default
    },
    "es": {
        "code": "es",
        "name": "Spanish",
        "flag": "🇪🇸",
        "voice_name": "es-MX-DaliaNeural-Female",
        "video_language": "es",
        "audience": "500M+ speakers (Mexico, Argentina, Spain, US Latinos)",
        "localization_hint": (
            "Write in Latin American Spanish (Mexican Spanish). Use passionate, "
            "emotional football commentary style. Say 'fútbol' not 'football'. "
            "Reference Liga MX and South American football culture. Use 'GOOOL' "
            "for dramatic moments."
        ),
        "search_suffix": " futbol",
    },
    "pt": {
        "code": "pt",
        "name": "Portuguese",
        "flag": "🇧🇷",
        "voice_name": "pt-BR-FranciscaNeural-Female",
        "video_language": "pt",
        "audience": "250M+ speakers (Brazil is football-crazy)",
        "localization_hint": (
            "Write in Brazilian Portuguese. Use passionate, samba-infused football "
            "narration. Say 'futebol'. Reference Brazilian football legends and "
            "the Brasileirão. Use 'GOOOOL' and 'é tetra, é penta' style energy."
        ),
        "search_suffix": " futebol",
    },
    "ar": {
        "code": "ar",
        "name": "Arabic",
        "flag": "🇸🇦",
        "voice_name": "ar-SA-ZariyahNeural-Female",
        "video_language": "ar",
        "audience": "400M+ speakers (Saudi Arabia, Egypt, UAE — huge football fanbase)",
        "localization_hint": (
            "Write in Modern Standard Arabic. Use dramatic football commentary "
            "style common in Arab sports media. Reference the Saudi Pro League "
            "and Arab football culture. Use exclamatory phrases like 'يا سلام' "
            "for dramatic moments."
        ),
        "search_suffix": " كرة القدم",
    },
    "hi": {
        "code": "hi",
        "name": "Hindi",
        "flag": "🇮🇳",
        "voice_name": "hi-IN-SwaraNeural-Female",
        "video_language": "hi",
        "audience": "600M+ speakers (India's growing football audience)",
        "localization_hint": (
            "Write in Hindi (Devanagari). Use energetic sports commentary style. "
            "Reference Indian football culture and ISL. Mix in common English "
            "football terms that Hindi speakers use (goal, penalty, offside). "
            "Make it accessible to cricket fans discovering football."
        ),
        "search_suffix": " फुटबॉल",
    },
}


def get_language_configs() -> Dict[str, Dict[str, Any]]:
    """Return all available language configurations."""
    return LANGUAGE_CONFIGS


def get_supported_language_codes() -> List[str]:
    """Return list of supported language codes."""
    return list(LANGUAGE_CONFIGS.keys())


def get_language_display_options() -> List[tuple[str, str]]:
    """Return (label, code) tuples for UI dropdowns."""
    return [
        (f"{cfg['flag']} {cfg['name']} ({cfg['audience']})", code)
        for code, cfg in LANGUAGE_CONFIGS.items()
    ]


def localize_subject(
    subject: str,
    target_language: str,
) -> str:
    """
    Translate and localize a video subject for a target language.

    This doesn't just translate — it adapts cultural references and
    phrasing to be natural in the target language.
    """
    if target_language == "en":
        return subject  # Already in English

    lang_config = LANGUAGE_CONFIGS.get(target_language)
    if not lang_config:
        logger.warning(f"Unsupported language: {target_language}, using English")
        return subject

    prompt = f"""You are a professional football content localizer.

Translate and LOCALIZE this YouTube Shorts video title into {lang_config['name']}.

ORIGINAL (English): {subject}

LOCALIZATION RULES:
1. {lang_config['localization_hint']}
2. Keep it 40-70 characters
3. Make it sound natural to a native speaker, not like a Google Translate output
4. Keep player names in their original form (Messi, Ronaldo, etc.)
5. Adapt cultural references if needed

Return ONLY the localized title, nothing else."""

    try:
        response = _generate_response(prompt)
        if response and "Error:" not in response:
            # Clean up the response
            localized = response.strip().strip('"').strip("'")
            if localized:
                return localized
    except Exception as e:
        logger.warning(f"Failed to localize subject to {target_language}: {e}")

    return subject  # Fallback to English


def localize_system_prompt(
    system_prompt: str,
    target_language: str,
) -> str:
    """
    Adapt a system prompt for a target language.

    Instead of translating the system prompt itself, we append
    language-specific instructions to guide the LLM.
    """
    if target_language == "en":
        return system_prompt

    lang_config = LANGUAGE_CONFIGS.get(target_language)
    if not lang_config:
        return system_prompt

    # Append language-specific instructions to the existing system prompt
    lang_instructions = f"""

## Language Requirement
- Write the ENTIRE script in {lang_config['name']}.
- {lang_config['localization_hint']}
- Do NOT write in English. The script must be entirely in {lang_config['name']}.
- Keep player names and team names in their original form.
"""
    return system_prompt + lang_instructions


def get_localized_search_terms(
    search_terms: List[str],
    target_language: str,
) -> List[str]:
    """
    Adapt search terms for a target language.

    Pexels/Pixabay work best with English terms, so we keep the original
    terms but add the language-specific suffix for broader coverage.
    """
    lang_config = LANGUAGE_CONFIGS.get(target_language, {})
    suffix = lang_config.get("search_suffix", "")

    # Keep original English terms (they work on stock footage sites)
    # but add a few localized variations
    localized = list(search_terms)
    if suffix:
        # Add suffix to a few key terms
        for term in search_terms[:3]:
            localized.append(f"{term}{suffix}")

    return localized


def generate_multilang_params(
    subject: str,
    category_id: str,
    languages: List[str],
) -> List[Dict[str, Any]]:
    """
    Generate VideoParams-ready dicts for each language.

    Returns a list of dicts, each containing:
    - language: language code
    - language_name: human-readable name
    - subject: localized subject
    - system_prompt: adapted system prompt
    - voice_name: language-appropriate voice
    - video_language: for subtitle language detection
    - search_terms: adapted search terms
    """
    from app.services.fifa_presets import FIFA_PRESETS

    preset = FIFA_PRESETS.get(category_id, {})
    base_system_prompt = preset.get("system_prompt", "")
    base_search_terms = preset.get("search_terms", [])

    results = []
    for lang_code in languages:
        lang_config = LANGUAGE_CONFIGS.get(lang_code)
        if not lang_config:
            logger.warning(f"Skipping unsupported language: {lang_code}")
            continue

        logger.info(
            f"Preparing {lang_config['flag']} {lang_config['name']} version: {subject}"
        )

        # Localize the subject
        localized_subject = localize_subject(subject, lang_code)

        # Adapt system prompt
        localized_prompt = localize_system_prompt(base_system_prompt, lang_code)

        # Adapt search terms
        localized_terms = get_localized_search_terms(base_search_terms, lang_code)

        results.append({
            "language": lang_code,
            "language_name": lang_config["name"],
            "language_flag": lang_config["flag"],
            "subject": localized_subject,
            "system_prompt": localized_prompt,
            "voice_name": lang_config["voice_name"],
            "video_language": lang_config["video_language"],
            "search_terms": localized_terms,
            "paragraph_number": preset.get("paragraph_number", 3),
            "clip_duration": preset.get("clip_duration", 3),
        })

    return results


def generate_multilang_videos(
    subject: str,
    category_id: str,
    languages: List[str],
    dry_run: bool = False,
) -> List[Dict[str, Any]]:
    """
    Generate the same video in multiple languages.

    Returns list of results with task_id, language, status, and video paths.
    """
    from app.models.schema import VideoParams
    from app.services.fifa_presets import FIFA_VIDEO_DEFAULTS
    from app.services import task as tm

    lang_params = generate_multilang_params(subject, category_id, languages)
    results = []

    for lp in lang_params:
        lang = lp["language"]
        lang_name = lp["language_name"]
        flag = lp["language_flag"]

        logger.info(f"\n{'='*60}")
        logger.info(f"  {flag} Generating {lang_name} version")
        logger.info(f"  Subject: {lp['subject']}")
        logger.info(f"  Voice: {lp['voice_name']}")
        logger.info(f"{'='*60}")

        if dry_run:
            results.append({
                "language": lang,
                "language_name": lang_name,
                "subject": lp["subject"],
                "voice": lp["voice_name"],
                "status": "DRY_RUN",
                "videos": [],
            })
            continue

        # Build VideoParams
        params = VideoParams(
            video_subject=lp["subject"],
            video_script="",
            video_terms=", ".join(lp["search_terms"]),
            video_aspect=FIFA_VIDEO_DEFAULTS["video_aspect"],
            video_concat_mode=FIFA_VIDEO_DEFAULTS["video_concat_mode"],
            video_clip_duration=lp["clip_duration"],
            video_count=1,
            video_source="pexels",
            video_language=lp["video_language"],
            voice_name=lp["voice_name"],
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
            paragraph_number=lp["paragraph_number"],
            custom_system_prompt=lp["system_prompt"],
        )

        task_id = utils.get_uuid()
        try:
            result = tm.start(task_id=task_id, params=params)
            videos = result.get("videos", []) if result else []

            results.append({
                "language": lang,
                "language_name": lang_name,
                "subject": lp["subject"],
                "voice": lp["voice_name"],
                "task_id": task_id,
                "status": "SUCCESS" if videos else "FAILED",
                "videos": videos,
            })

            if videos:
                logger.success(f"  {flag} {lang_name} ✅ {videos}")
            else:
                logger.error(f"  {flag} {lang_name} ❌ Generation failed")

        except Exception as e:
            logger.error(f"  {flag} {lang_name} ❌ Error: {e}")
            results.append({
                "language": lang,
                "language_name": lang_name,
                "subject": lp["subject"],
                "task_id": task_id,
                "status": f"ERROR: {str(e)}",
                "videos": [],
            })

    return results
