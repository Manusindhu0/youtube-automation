"""
Instagram Upload Module
Uploads videos to Instagram Reels using instagrapi.
Handles login with session caching.
"""

import json
import logging
import time
from pathlib import Path

logger = logging.getLogger(__name__)

# Session file to remember login
SESSION_FILE = Path(__file__).parent.parent / "instagram_session.json"


def _get_client():
    """Get an authenticated Instagram client."""
    try:
        from instagrapi import Client
    except ImportError:
        raise ImportError("instagrapi not installed. Run: pip install instagrapi")

    import config

    username = getattr(config, "INSTAGRAM_USERNAME", "") or ""
    password = getattr(config, "INSTAGRAM_PASSWORD", "") or ""

    if not username or not password:
        logger.warning("Instagram credentials not set in .env — skipping Instagram upload")
        return None

    cl = Client()

    # CRITICAL: Load or create device settings BEFORE login to avoid changing
    # device IDs repeatedly, which triggers Instagram Security Blocks loops.
    if SESSION_FILE.exists():
        try:
            cl.load_settings(str(SESSION_FILE))
        except Exception as e:
            logger.warning(f"Could not load Instagram session settings: {e}")
    else:
        # Create and save immediately so the next request uses the EXACT same device
        cl.dump_settings(str(SESSION_FILE))

    try:
        cl.login(username, password)
        cl.dump_settings(str(SESSION_FILE))  # Save full auth state
        logger.info("Instagram: Logged in successfully")
        return cl
    except Exception as e:
        logger.error(f"Instagram login failed: {e}")
        if "challenge" in str(e).lower():
            logger.error("-> Instagram sent a security challenge. Check the app or your email!")
        return None


def upload_reel(
    video_path: str,
    caption: str,
    hashtags: list = None,
) -> dict:
    """
    Upload a video as an Instagram Reel.

    Args:
        video_path: Path to the .mp4 file
        caption: Post caption
        hashtags: List of hashtags to append

    Returns:
        {"media_id": str, "url": str, "status": str}
    """
    video_path = Path(video_path)
    if not video_path.exists():
        raise FileNotFoundError(f"Video not found: {video_path}")

    # Build caption with hashtags
    if hashtags:
        hashtag_str = " ".join(f"#{tag.replace('#', '')}" for tag in hashtags)
        caption = f"{caption}\n\n{hashtag_str}"

    logger.info(f"Uploading to Instagram Reels...")
    logger.info(f"  File: {video_path.name} ({video_path.stat().st_size / 1024 / 1024:.1f} MB)")

    try:
        cl = _get_client()
        if cl is None:
            return {
                "media_id": None,
                "url": None,
                "status": "skipped: no credentials",
                "platform": "instagram",
            }

        # Upload as reel
        media = cl.clip_upload(
            path=str(video_path),
            caption=caption,
        )

        media_id = media.pk
        media_code = media.code
        url = f"https://www.instagram.com/reel/{media_code}/"

        logger.info(f"  ✅ Instagram Reel uploaded! {url}")

        # Small delay to avoid rate limiting
        time.sleep(3)

        return {
            "media_id": str(media_id),
            "url": url,
            "status": "uploaded",
            "platform": "instagram",
        }

    except Exception as e:
        logger.error(f"  ❌ Instagram upload failed: {e}")
        return {
            "media_id": None,
            "url": None,
            "status": f"failed: {e}",
            "platform": "instagram",
        }


def upload_from_metadata(metadata_path: str) -> dict:
    """
    Upload a video using its metadata JSON file.
    """
    metadata_path = Path(metadata_path)

    with open(metadata_path, "r") as f:
        metadata = json.load(f)

    video_file = metadata_path.parent / metadata["video_file"]
    
    # Build caption from metadata
    title = metadata.get("title", "")
    description = metadata.get("description", "")
    caption = f"{title}\n\n{description}"

    return upload_reel(
        video_path=str(video_file),
        caption=caption,
        hashtags=metadata.get("hashtags", []),
    )
