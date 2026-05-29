"""
YouTube Upload Module
Uploads videos to YouTube Shorts using the YouTube Data API v3.
Handles OAuth2 authentication with automatic token refresh.
"""

import json
import logging
import os
import pickle
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

logger = logging.getLogger(__name__)

# YouTube API scopes
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]

# Token file to remember login
TOKEN_FILE = Path(__file__).parent.parent / "youtube_token.pickle"
CLIENT_SECRET_FILE = Path(__file__).parent.parent / "client_secret.json"


def authenticate() -> object:
    """
    Authenticate with YouTube API using OAuth2.
    First time: opens browser for login.
    After that: uses saved token (auto-refreshes).
    
    Returns:
        Authorized YouTube API service object
    """
    credentials = None

    # Check for saved token
    if TOKEN_FILE.exists():
        with open(TOKEN_FILE, "rb") as token:
            credentials = pickle.load(token)

    # If no valid credentials, authenticate
    if not credentials or not credentials.valid:
        if credentials and credentials.expired and credentials.refresh_token:
            logger.info("Refreshing expired YouTube token...")
            credentials.refresh(Request())
        else:
            if not CLIENT_SECRET_FILE.exists():
                raise FileNotFoundError(
                    f"client_secret.json not found at {CLIENT_SECRET_FILE}\n"
                    "Download it from Google Cloud Console → APIs & Services → Credentials"
                )
            
            logger.info("Opening browser for YouTube authentication...")
            logger.info("(You only need to do this ONCE)")
            
            flow = InstalledAppFlow.from_client_secrets_file(
                str(CLIENT_SECRET_FILE), SCOPES
            )
            credentials = flow.run_local_server(
                port=8090,
                prompt="consent",
                success_message="✅ YouTube authentication successful! You can close this tab.",
            )

        # Save token for future use
        with open(TOKEN_FILE, "wb") as token:
            pickle.dump(credentials, token)
        logger.info("YouTube token saved — no login needed next time!")

    return build("youtube", "v3", credentials=credentials)


def upload_video(
    video_path: str,
    title: str,
    description: str,
    hashtags: list = None,
    category: str = "22",  # 22 = People & Blogs
    privacy: str = "public",
) -> dict:
    """
    Upload a video to YouTube as a Short.

    Args:
        video_path: Path to the .mp4 file
        title: Video title (max 100 chars)
        description: Video description
        hashtags: List of hashtags to append
        category: YouTube category ID (22 = People & Blogs)
        privacy: "public", "unlisted", or "private"

    Returns:
        {"video_id": str, "url": str, "status": str}
    """
    video_path = Path(video_path)
    if not video_path.exists():
        raise FileNotFoundError(f"Video not found: {video_path}")

    # Build description with hashtags
    if hashtags:
        hashtag_str = " ".join(f"#{tag.replace('#', '')}" for tag in hashtags)
        description = f"{description}\n\n{hashtag_str}\n\n#Shorts"
    else:
        description = f"{description}\n\n#Shorts"

    # Trim title to YouTube's limit
    title = title[:100]

    logger.info(f"Uploading to YouTube: {title}")
    logger.info(f"  File: {video_path.name} ({video_path.stat().st_size / 1024 / 1024:.1f} MB)")

    try:
        youtube = authenticate()

        body = {
            "snippet": {
                "title": title,
                "description": description,
                "tags": hashtags or [],
                "categoryId": category,
            },
            "status": {
                "privacyStatus": privacy,
                "selfDeclaredMadeForKids": False,
                "shorts": {
                    "pendingDeclaration": True,
                },
            },
        }

        # Upload with resumable media
        media = MediaFileUpload(
            str(video_path),
            mimetype="video/mp4",
            resumable=True,
            chunksize=10 * 1024 * 1024,  # 10MB chunks
        )

        request = youtube.videos().insert(
            part="snippet,status",
            body=body,
            media_body=media,
        )

        # Execute upload with progress
        response = None
        while response is None:
            status, response = request.next_chunk()
            if status:
                progress = int(status.progress() * 100)
                logger.info(f"  Upload progress: {progress}%")

        video_id = response["id"]
        video_url = f"https://youtube.com/shorts/{video_id}"

        logger.info(f"  ✅ Upload complete! {video_url}")

        return {
            "video_id": video_id,
            "url": video_url,
            "status": "uploaded",
            "platform": "youtube",
        }

    except Exception as e:
        logger.error(f"  ❌ YouTube upload failed: {e}")
        return {
            "video_id": None,
            "url": None,
            "status": f"failed: {e}",
            "platform": "youtube",
        }


def upload_from_metadata(metadata_path: str, privacy: str = "public") -> dict:
    """
    Upload a video using its metadata JSON file.
    Reads title, description, hashtags from the metadata.
    """
    metadata_path = Path(metadata_path)
    
    with open(metadata_path, "r") as f:
        metadata = json.load(f)

    video_file = metadata_path.parent / metadata["video_file"]

    return upload_video(
        video_path=str(video_file),
        title=metadata.get("title", "Untitled"),
        description=metadata.get("description", ""),
        hashtags=metadata.get("hashtags", []),
        privacy=privacy,
    )
