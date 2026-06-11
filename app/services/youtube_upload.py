"""
YouTube Auto-Upload Service.

Uploads generated videos to YouTube with SEO-optimized metadata.
Uses YouTube Data API v3 with OAuth2 authentication.

Works on Google Colab via browser-based OAuth flow.

Setup:
    1. Go to https://console.cloud.google.com/
    2. Create a project and enable YouTube Data API v3
    3. Create OAuth2 credentials (Desktop app type)
    4. Download client_secrets.json to the project root
    5. Run: python youtube_setup.py

Usage:
    from app.services.youtube_upload import upload_video, is_authenticated

    if not is_authenticated():
        authenticate()  # Opens browser for OAuth

    result = upload_video(
        video_path="storage/tasks/.../final-1.mp4",
        title="Messi's Last Dance — World Cup 2026",
        description="...",
        tags=["FIFA", "World Cup", "2026"],
        category_id="17",  # Sports
    )
    print(result["video_id"], result["url"])
"""

import json
import os
import pickle
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from loguru import logger

from app.config import config
from app.utils import utils

# YouTube API constants
YOUTUBE_API_SERVICE_NAME = "youtube"
YOUTUBE_API_VERSION = "v3"
YOUTUBE_UPLOAD_SCOPE = "https://www.googleapis.com/auth/youtube.upload"
YOUTUBE_READONLY_SCOPE = "https://www.googleapis.com/auth/youtube.readonly"
YOUTUBE_MANAGE_SCOPE = "https://www.googleapis.com/auth/youtube"
YOUTUBE_ANALYTICS_SCOPE = "https://www.googleapis.com/auth/yt-analytics.readonly"

ALL_SCOPES = [
    YOUTUBE_UPLOAD_SCOPE,
    YOUTUBE_READONLY_SCOPE,
    YOUTUBE_MANAGE_SCOPE,
    YOUTUBE_ANALYTICS_SCOPE,
]

# File paths
_CREDENTIALS_DIR = utils.storage_dir("youtube", create=True)
_CREDENTIALS_FILE = os.path.join(_CREDENTIALS_DIR, "youtube_creds.pickle")
_CLIENT_SECRETS_FILE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__)))),
    "client_secrets.json",
)

# YouTube video category IDs
CATEGORY_SPORTS = "17"
CATEGORY_ENTERTAINMENT = "24"
CATEGORY_EDUCATION = "27"
CATEGORY_NEWS = "25"


def _get_client_secrets_path() -> str:
    """Find client_secrets.json in project root or config."""
    custom_path = config.app.get("youtube_client_secrets", "")
    if custom_path and os.path.isfile(custom_path):
        return custom_path
    if os.path.isfile(_CLIENT_SECRETS_FILE):
        return _CLIENT_SECRETS_FILE
    return ""


def is_configured() -> bool:
    """Check if YouTube API client secrets are configured."""
    return bool(_get_client_secrets_path())


def is_authenticated() -> bool:
    """Check if we have valid YouTube credentials."""
    if not os.path.isfile(_CREDENTIALS_FILE):
        return False
    try:
        with open(_CREDENTIALS_FILE, "rb") as f:
            creds = pickle.load(f)
        return creds and creds.valid
    except Exception:
        return False


def authenticate(force_reauth: bool = False) -> bool:
    """
    Authenticate with YouTube via OAuth2.

    On Google Colab, this opens a browser window for authentication.
    Credentials are saved for reuse.

    Returns True if authentication succeeded.
    """
    try:
        from google_auth_oauthlib.flow import InstalledAppFlow
        from google.auth.transport.requests import Request
    except ImportError:
        logger.error(
            "google-auth-oauthlib not installed. Run: "
            "pip install google-auth-oauthlib google-auth-httplib2"
        )
        return False

    secrets_path = _get_client_secrets_path()
    if not secrets_path:
        logger.error(
            "client_secrets.json not found. Download it from Google Cloud Console "
            "and place it in the project root directory."
        )
        return False

    creds = None

    # Load existing credentials
    if not force_reauth and os.path.isfile(_CREDENTIALS_FILE):
        try:
            with open(_CREDENTIALS_FILE, "rb") as f:
                creds = pickle.load(f)
        except Exception:
            creds = None

    # Refresh if expired
    if creds and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
            logger.info("YouTube credentials refreshed successfully")
        except Exception as e:
            logger.warning(f"Failed to refresh credentials: {e}")
            creds = None

    # New authentication if needed
    if not creds or not creds.valid:
        logger.info("Starting YouTube OAuth2 authentication...")
        flow = InstalledAppFlow.from_client_secrets_file(
            secrets_path, scopes=ALL_SCOPES
        )

        try:
            # Try local server first (works on desktop and Colab with port forwarding)
            creds = flow.run_local_server(
                port=8090,
                authorization_prompt_message=(
                    "Please visit this URL to authorize YouTube upload:\n{url}"
                ),
                success_message=(
                    "YouTube authorization complete! You can close this window."
                ),
            )
        except Exception:
            # Fallback to console-based flow (always works)
            logger.info("Local server auth failed, using console flow...")
            creds = flow.run_console()

    if creds and creds.valid:
        # Save credentials
        with open(_CREDENTIALS_FILE, "wb") as f:
            pickle.dump(creds, f)
        logger.success("YouTube authentication successful! Credentials saved.")
        return True

    logger.error("YouTube authentication failed")
    return False


def _get_youtube_service():
    """Get authenticated YouTube API service."""
    if not is_authenticated():
        if not authenticate():
            raise RuntimeError(
                "YouTube authentication required. Run authenticate() first."
            )

    with open(_CREDENTIALS_FILE, "rb") as f:
        creds = pickle.load(f)

    from googleapiclient.discovery import build

    return build(YOUTUBE_API_SERVICE_NAME, YOUTUBE_API_VERSION, credentials=creds)


def upload_video(
    video_path: str,
    title: str,
    description: str = "",
    tags: Optional[List[str]] = None,
    category_id: str = CATEGORY_SPORTS,
    privacy_status: str = "public",
    playlist_id: Optional[str] = None,
    publish_at: Optional[str] = None,
    is_short: bool = True,
) -> Dict[str, Any]:
    """
    Upload a video to YouTube.

    Args:
        video_path: Absolute path to the video file
        title: Video title (max 100 chars)
        description: Video description (max 5000 chars)
        tags: List of tags
        category_id: YouTube category ID (17=Sports, 24=Entertainment)
        privacy_status: "public", "private", or "unlisted"
        playlist_id: Optional playlist to add the video to
        publish_at: Optional scheduled publish time (ISO 8601)
        is_short: Whether this is a YouTube Short

    Returns:
        {"video_id": "...", "url": "https://youtube.com/shorts/...", "status": "uploaded"}
    """
    if not os.path.isfile(video_path):
        raise FileNotFoundError(f"Video file not found: {video_path}")

    youtube = _get_youtube_service()

    # Ensure title is within limits
    title = title[:100]
    description = description[:5000]

    # Add #Shorts hashtag for YouTube Shorts detection
    if is_short and "#Shorts" not in description:
        description = f"{description}\n\n#Shorts"

    body = {
        "snippet": {
            "title": title,
            "description": description,
            "tags": tags or [],
            "categoryId": category_id,
        },
        "status": {
            "privacyStatus": privacy_status,
            "selfDeclaredMadeForKids": False,
        },
    }

    if publish_at and privacy_status == "private":
        body["status"]["publishAt"] = publish_at

    from googleapiclient.http import MediaFileUpload

    media = MediaFileUpload(
        video_path,
        mimetype="video/mp4",
        resumable=True,
        chunksize=10 * 1024 * 1024,  # 10MB chunks
    )

    logger.info(f"Uploading to YouTube: {title}")

    try:
        request = youtube.videos().insert(
            part=",".join(body.keys()),
            body=body,
            media_body=media,
        )

        response = None
        while response is None:
            status, response = request.next_chunk()
            if status:
                progress = int(status.progress() * 100)
                logger.info(f"Upload progress: {progress}%")

        video_id = response["id"]
        video_url = f"https://youtube.com/shorts/{video_id}" if is_short else f"https://youtube.com/watch?v={video_id}"

        logger.success(f"Upload complete! {video_url}")

        # Add to playlist if specified
        if playlist_id:
            try:
                add_to_playlist(video_id, playlist_id)
            except Exception as e:
                logger.warning(f"Failed to add to playlist: {e}")

        return {
            "video_id": video_id,
            "url": video_url,
            "status": "uploaded",
            "title": title,
        }

    except Exception as e:
        logger.error(f"Upload failed: {e}")
        return {
            "video_id": None,
            "url": None,
            "status": f"failed: {str(e)}",
            "title": title,
        }


def add_to_playlist(video_id: str, playlist_id: str):
    """Add a video to a YouTube playlist."""
    youtube = _get_youtube_service()

    body = {
        "snippet": {
            "playlistId": playlist_id,
            "resourceId": {
                "kind": "youtube#video",
                "videoId": video_id,
            },
        },
    }

    youtube.playlistItems().insert(part="snippet", body=body).execute()
    logger.info(f"Added video {video_id} to playlist {playlist_id}")


def create_playlist(
    title: str,
    description: str = "",
    privacy_status: str = "public",
) -> str:
    """Create a YouTube playlist and return its ID."""
    youtube = _get_youtube_service()

    body = {
        "snippet": {
            "title": title,
            "description": description,
        },
        "status": {
            "privacyStatus": privacy_status,
        },
    }

    response = youtube.playlists().insert(part="snippet,status", body=body).execute()
    playlist_id = response["id"]
    logger.info(f"Created playlist: {title} (ID: {playlist_id})")
    return playlist_id


def get_channel_info() -> Dict[str, Any]:
    """Get basic info about the authenticated YouTube channel."""
    youtube = _get_youtube_service()

    response = youtube.channels().list(
        part="snippet,statistics",
        mine=True,
    ).execute()

    if response.get("items"):
        channel = response["items"][0]
        return {
            "id": channel["id"],
            "title": channel["snippet"]["title"],
            "subscribers": channel["statistics"].get("subscriberCount", "0"),
            "total_views": channel["statistics"].get("viewCount", "0"),
            "video_count": channel["statistics"].get("videoCount", "0"),
        }
    return {}


def batch_upload(
    videos: List[Dict[str, str]],
    default_tags: Optional[List[str]] = None,
    playlist_id: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """
    Upload multiple videos in sequence.

    Args:
        videos: List of dicts with keys: path, title, description
        default_tags: Tags to add to all videos
        playlist_id: Optional playlist for all videos

    Returns:
        List of upload results
    """
    results = []
    for i, video in enumerate(videos):
        logger.info(f"Uploading {i + 1}/{len(videos)}: {video.get('title', 'Untitled')}")

        tags = list(default_tags or [])
        if video.get("tags"):
            tags.extend(video["tags"])

        result = upload_video(
            video_path=video["path"],
            title=video.get("title", f"FIFA 2026 Video {i + 1}"),
            description=video.get("description", ""),
            tags=tags,
            playlist_id=playlist_id,
        )
        results.append(result)

    # Print summary
    uploaded = sum(1 for r in results if r["status"] == "uploaded")
    logger.info(f"Batch upload complete: {uploaded}/{len(results)} uploaded")

    return results
