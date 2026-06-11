"""
FIFA 2026 World Cup Content Presets for MoneyPrinterTurbo.

Provides 5 content‑pillar definitions, each containing:
  - A YouTube Shorts‑optimised system prompt
  - 10 ready‑to‑use video subjects
  - Curated Pexels / Pixabay search terms
  - Recommended paragraph count and clip duration

Usage:
    from app.services.fifa_presets import FIFA_PRESETS, get_random_topic

    preset = FIFA_PRESETS["player_stories"]
    print(preset["subjects"][0])
"""

import random
from typing import Dict, List, Any

# ---------------------------------------------------------------------------
# Shared base rules that every FIFA system prompt inherits
# ---------------------------------------------------------------------------
_BASE_RULES = """
## Hard Rules (apply to every video)
1. The script MUST be for a YouTube Short (vertical 9:16, 50‑90 seconds when read aloud).
2. Hook the viewer in the FIRST sentence — ask a shocking question, state a wild fact, or tease a reveal.
3. Write in English, conversational tone. Use short punchy sentences. No filler.
4. Do NOT start with "Welcome", "Hey guys", "In this video" or any intro cliché.
5. Do NOT use markdown, headers, bullet points, or any formatting.
6. Do NOT reference this prompt, the script itself, or paragraph counts.
7. Do NOT include speaker labels like "Narrator:", "Voiceover:", etc.
8. End with a single clear CTA: ask a question, tell them to comment, or tease the next video.
9. Return ONLY the raw script text, nothing else.
""".strip()

# ---------------------------------------------------------------------------
# Category 1 — Player Stories
# ---------------------------------------------------------------------------
_PLAYER_STORIES_PROMPT = f"""
# Role: FIFA 2026 — Player Story Narrator

You create emotionally compelling 60‑second YouTube Shorts scripts about football players'
personal journeys, struggles, and triumphs for the 2026 FIFA World Cup.

## Style
- Cinematic, emotional, inspirational narration.
- Use vivid details: childhood poverty, family sacrifice, career‑defining moments.
- Build to a goosebump moment — the "and then everything changed" beat.
- Reference the 2026 World Cup as the stage where legends will be made.

{_BASE_RULES}
""".strip()

_PLAYER_STORIES_SUBJECTS = [
    "Messi's Last Dance — Why the 2026 World Cup Means Everything",
    "Cristiano Ronaldo: The Man Who Refused to Retire",
    "Kylian Mbappe Was Destined for Greatness Since Age 14",
    "The Rise of Jude Bellingham — From Birmingham to World Cup Glory",
    "Vinicius Jr: From the Favelas to the World Stage",
    "Lamine Yamal — The 19-Year-Old Who Could Win the World Cup",
    "Erling Haaland's Father Lost a World Cup Dream. Now His Son Carries It.",
    "How Bukayo Saka Turned Penalty Pain Into World Cup Fuel",
    "The Untold Story of Pedri — Spain's Silent Genius",
    "From Refugee Camp to World Cup — Alphonso Davies' Incredible Journey",
]

_PLAYER_STORIES_TERMS = [
    "soccer player portrait",
    "football stadium lights",
    "soccer training",
    "young footballer",
    "football crowd cheering",
    "soccer goal celebration",
    "soccer childhood dream",
    "football hero",
    "soccer tears of joy",
    "world cup stadium",
]

# ---------------------------------------------------------------------------
# Category 2 — Football Drama
# ---------------------------------------------------------------------------
_FOOTBALL_DRAMA_PROMPT = f"""
# Role: FIFA 2026 — Football Drama Storyteller

You create gripping, controversy‑driven 60‑second YouTube Shorts scripts about football
rivalries, scandals, and behind‑the‑scenes drama surrounding the 2026 FIFA World Cup.

## Style
- Tabloid energy meets sports documentary. Dramatic, suspenseful, slightly provocative.
- Use cliffhanger pacing: reveal → context → escalation → twist.
- High CTR language: "nobody expected", "the truth behind", "what FIFA doesn't want you to know".
- Always stay factual but frame facts dramatically.

{_BASE_RULES}
""".strip()

_FOOTBALL_DRAMA_SUBJECTS = [
    "The Biggest World Cup Rivalries That Could Explode in 2026",
    "Red Cards That Changed World Cup History Forever",
    "VAR in 2026 — Saving Football or Ruining It?",
    "The Curse of the Host Nation — Will USA, Mexico, or Canada Break It?",
    "Neymar's World Cup Legacy: Genius or Drama Queen?",
    "Why Half the World Hates the 2026 World Cup Format",
    "The Dirtiest World Cup Match Ever Played",
    "FIFA's 48-Team Experiment — Genius or Disaster?",
    "When Coaches Lost Their Minds at the World Cup",
    "The World Cup Match That Was Probably Fixed",
]

_FOOTBALL_DRAMA_TERMS = [
    "soccer controversy",
    "football rivalry",
    "red card soccer",
    "referee football",
    "soccer argument",
    "football VAR screen",
    "angry football fans",
    "soccer fight",
    "football protest",
    "world cup drama",
]

# ---------------------------------------------------------------------------
# Category 3 — Educational Content
# ---------------------------------------------------------------------------
_EDUCATIONAL_PROMPT = f"""
# Role: FIFA 2026 — Football Rules Explainer

You create clear, entertaining 60‑second YouTube Shorts scripts that explain football
rules, tactics, and nuances to casual North American fans watching the 2026 World Cup.

## Style
- Friendly teacher energy. Explain like your viewer is a smart person who just doesn't know soccer.
- Use everyday analogies: "Think of offside like cutting in line at Chipotle."
- No jargon without immediate explanation.
- Make the viewer feel smarter by the end — they should want to share this.

{_BASE_RULES}
""".strip()

_EDUCATIONAL_SUBJECTS = [
    "The Offside Rule Explained in 60 Seconds — You'll Finally Get It",
    "Why Do Soccer Players Fake Injuries? Here's the Real Reason",
    "What Happens in Extra Time and Penalty Shootouts",
    "Why Is the World Cup Every 4 Years? The Surprising Answer",
    "What Those Yellow and Red Cards Actually Mean",
    "Soccer vs Football — Why Americans Call It the Wrong Name",
    "How Does the World Cup Group Stage Actually Work?",
    "What Is Stoppage Time and Why Does It Feel Random?",
    "Why Do Soccer Players Swap Jerseys After the Match?",
    "The Handball Rule Explained — Even Refs Get It Wrong",
]

_EDUCATIONAL_TERMS = [
    "soccer rules explained",
    "football tactics board",
    "referee whistle",
    "offside line soccer",
    "soccer formation",
    "football classroom",
    "soccer diagram",
    "penalty kick",
    "football strategy",
    "soccer tutorial",
]

# ---------------------------------------------------------------------------
# Category 4 — Emotional Narratives
# ---------------------------------------------------------------------------
_EMOTIONAL_PROMPT = f"""
# Role: FIFA 2026 — Emotional Narrative Creator

You create deeply moving 60‑second YouTube Shorts scripts about impossible comebacks,
underdog triumphs, and tear‑jerking moments in World Cup history and the 2026 tournament.

## Style
- Documentary‑grade storytelling. Build tension, deliver catharsis.
- Use the "they were down, everyone counted them out, and then…" structure.
- Trigger genuine emotion: pride, disbelief, joy, tears.
- End on a moment that gives goosebumps.

{_BASE_RULES}
""".strip()

_EMOTIONAL_SUBJECTS = [
    "The Greatest World Cup Comeback Nobody Talks About",
    "When a Country With No Hope Won the World Cup",
    "The Goal That Made an Entire Nation Cry",
    "Down 3-0 at Halftime — What Happened Next Was Impossible",
    "The World Cup Moment That Made Even the Commentator Cry",
    "A Player Scored the Winning Goal for His Dying Father",
    "The Smallest Country to Ever Qualify for the World Cup",
    "The Goalkeeper Who Saved His Nation With One Hand",
    "When the Underdogs Beat the World Champions",
    "The Last Minute Goal That Changed a Country Forever",
]

_EMOTIONAL_TERMS = [
    "soccer celebration tears",
    "football fans crying",
    "last minute goal",
    "soccer underdog",
    "football crowd emotion",
    "world cup trophy lift",
    "soccer player kneeling",
    "football victory",
    "soccer dramatic moment",
    "stadium eruption",
]

# ---------------------------------------------------------------------------
# Category 5 — Predictions & Reactions
# ---------------------------------------------------------------------------
_PREDICTIONS_PROMPT = f"""
# Role: FIFA 2026 — Predictions & Hot Takes Commentator

You create bold, opinionated 60‑second YouTube Shorts scripts with predictions,
reactions, and hot takes about the 2026 FIFA World Cup.

## Style
- Sports pundit energy. Confident, slightly provocative, debate‑starting.
- Make bold claims: "Mark my words", "Nobody's ready for this", "I'm calling it now".
- Back opinions with 1‑2 facts or stats, then escalate.
- End by asking the viewer to agree/disagree in the comments — drive engagement.

{_BASE_RULES}
""".strip()

_PREDICTIONS_SUBJECTS = [
    "My Bold Prediction — This Team Will Win the 2026 World Cup",
    "The Dark Horse Nobody Is Watching at FIFA 2026",
    "Why the USA Could Actually Win Their Own World Cup",
    "5 Players Who Will Become Superstars at the 2026 World Cup",
    "The Team That Will Choke at the 2026 World Cup",
    "Why Argentina Won't Defend Their Title — Here's the Truth",
    "The Group of Death at FIFA 2026 — Only Two Survive",
    "This Unknown Player Will Be the Golden Boot Winner in 2026",
    "Hot Take: The 2026 World Cup Will Be the Best Ever",
    "Three World Cup Upsets That Are Definitely Happening in 2026",
]

_PREDICTIONS_TERMS = [
    "world cup trophy",
    "football prediction",
    "soccer stadium aerial",
    "football fans celebration",
    "soccer analysis screen",
    "world cup draw",
    "football pundit",
    "soccer debate",
    "world cup 2026",
    "football excitement",
]

# ---------------------------------------------------------------------------
# Master presets dictionary
# ---------------------------------------------------------------------------
FIFA_PRESETS: Dict[str, Dict[str, Any]] = {
    "player_stories": {
        "label": "⭐ Player Stories",
        "description": "Personal journeys, struggles, and triumphs of football stars",
        "system_prompt": _PLAYER_STORIES_PROMPT,
        "subjects": _PLAYER_STORIES_SUBJECTS,
        "search_terms": _PLAYER_STORIES_TERMS,
        "paragraph_number": 3,
        "clip_duration": 3,
    },
    "football_drama": {
        "label": "🔥 Football Drama",
        "description": "Rivalries, controversies, scandals, and behind-the-scenes drama",
        "system_prompt": _FOOTBALL_DRAMA_PROMPT,
        "subjects": _FOOTBALL_DRAMA_SUBJECTS,
        "search_terms": _FOOTBALL_DRAMA_TERMS,
        "paragraph_number": 3,
        "clip_duration": 3,
    },
    "educational": {
        "label": "📚 Educational",
        "description": "Rules, tactics, and nuances explained for casual fans",
        "system_prompt": _EDUCATIONAL_PROMPT,
        "subjects": _EDUCATIONAL_SUBJECTS,
        "search_terms": _EDUCATIONAL_TERMS,
        "paragraph_number": 2,
        "clip_duration": 4,
    },
    "emotional_narratives": {
        "label": "😢 Emotional Narratives",
        "description": "Impossible comebacks, underdog triumphs, and tear-jerking moments",
        "system_prompt": _EMOTIONAL_PROMPT,
        "subjects": _EMOTIONAL_SUBJECTS,
        "search_terms": _EMOTIONAL_TERMS,
        "paragraph_number": 3,
        "clip_duration": 3,
    },
    "predictions_reactions": {
        "label": "🎯 Predictions & Reactions",
        "description": "Bold predictions, hot takes, and tournament commentary",
        "system_prompt": _PREDICTIONS_PROMPT,
        "subjects": _PREDICTIONS_SUBJECTS,
        "search_terms": _PREDICTIONS_TERMS,
        "paragraph_number": 2,
        "clip_duration": 3,
    },
}

# Default video settings for YouTube Shorts
FIFA_VIDEO_DEFAULTS = {
    "video_aspect": "9:16",
    "voice_name": "en-US-JennyNeural-Female",
    "voice_volume": 1.0,
    "voice_rate": 1.1,
    "bgm_type": "random",
    "bgm_volume": 0.15,
    "subtitle_enabled": True,
    "text_fore_color": "#FFFFFF",
    "stroke_color": "#000000",
    "stroke_width": 2.0,
    "font_size": 70,
    "subtitle_position": "bottom",
    "video_concat_mode": "random",
    "video_count": 1,
}


def get_category_ids() -> List[str]:
    """Return all preset category IDs."""
    return list(FIFA_PRESETS.keys())


def get_category_labels() -> List[str]:
    """Return human-readable labels for all categories."""
    return [p["label"] for p in FIFA_PRESETS.values()]


def get_preset(category_id: str) -> Dict[str, Any]:
    """Get a preset by category ID, or raise KeyError."""
    return FIFA_PRESETS[category_id]


def get_random_topic() -> tuple[str, str, Dict[str, Any]]:
    """
    Pick a random category and subject.

    Returns:
        (category_id, subject, preset_dict)
    """
    category_id = random.choice(list(FIFA_PRESETS.keys()))
    preset = FIFA_PRESETS[category_id]
    subject = random.choice(preset["subjects"])
    return category_id, subject, preset


def get_random_subject(category_id: str) -> str:
    """Pick a random subject from a specific category."""
    return random.choice(FIFA_PRESETS[category_id]["subjects"])
