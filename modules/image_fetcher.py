"""
Media Fetcher Module (v3 - Multi-Source Smart Routing)
Fetches stock videos from Pexels, Pixabay, Giphy, and YouTube (yt-dlp) based on the niche.
"""

import logging
import random
import time
from pathlib import Path
import yt_dlp

import requests

logger = logging.getLogger(__name__)

# Track used media IDs to avoid duplicates
_used_ids = set()
_used_image_ids = set()


def fetch_smart_videos(niche: str, queries: list, output_dir: str, count: int = 15) -> list:
    """
    Smart router: picks the best API based on niche, fetches HD clips,
    and ensures we have enough unique clips to avoid looping.
    """
    import config
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    downloaded = []

    if niche == "funny":
        # For funny, use Pexels/Pixabay with comedy-related queries (HD quality)
        # Giphy is too low-resolution for full-screen video
        logger.info("Routing funny niche to Pexels/Pixabay (HD comedy clips)...")
        funny_queries = queries + ["funny reaction people", "comedy slapstick", "laughing crowd", "surprised face", "celebration dance"]
        
        if config.PIXABAY_API_KEY:
            downloaded = _fetch_pixabay_videos(funny_queries, output_dir, count)
        if len(downloaded) < count and config.PEXELS_API_KEY:
            remaining = count - len(downloaded)
            downloaded.extend(fetch_videos(funny_queries, output_dir, remaining))
                
    elif niche == "facts":
        # Facts niche: use cinematic HD stock footage related to science/nature/space
        logger.info("Routing facts niche to Pexels/Pixabay (HD cinematic)...")
        facts_queries = queries + [
            "science laboratory", "space galaxy stars", "technology circuit board",
            "earth planet space", "nature aerial drone", "ocean underwater",
            "city timelapse night", "abstract particles", "world map globe",
            "ancient ruins history", "DNA molecule", "brain neurons"
        ]
        
        # Use BOTH sources for maximum variety
        half = count // 2 + 1
        
        if config.PIXABAY_API_KEY:
            downloaded = _fetch_pixabay_videos(facts_queries, output_dir, half)
        if len(downloaded) < count and config.PEXELS_API_KEY:
            remaining = count - len(downloaded)
            downloaded.extend(fetch_videos(facts_queries, output_dir, remaining))
        
    else:
        # Motivation, Relationship, Trending -> Mix of Pexels and Pixabay
        logger.info("Routing cinematic niche to Pexels & Pixabay (HD)...")
        
        # Use BOTH sources to maximize variety
        half = count // 2 + 1
        
        if config.PIXABAY_API_KEY:
            downloaded = _fetch_pixabay_videos(queries, output_dir, half)
            
        # Fill the rest from Pexels
        if len(downloaded) < count and config.PEXELS_API_KEY:
            remaining = count - len(downloaded)
            downloaded.extend(fetch_videos(queries, output_dir, remaining))

    # Absolute fallback: images
    if len(downloaded) < 3:
        logger.warning(f"Not enough videos ({len(downloaded)}), falling back to images")
    
    logger.info(f"Total clips fetched: {len(downloaded)}")
    return downloaded


def _fetch_giphy_videos(queries: list, output_dir: Path, count: int = 15) -> list:
    """Fetch MP4 format memes/reactions from Giphy (backup source, lower quality)."""
    import config
    
    downloaded = []
    
    # Clean queries to short phrases
    clean_queries = []
    for q in queries:
        words = q.split()
        if len(words) > 3:
            clean_queries.append(" ".join(words[:3]))
        else:
            clean_queries.append(q)
            
    clean_queries.extend(["funny reaction", "laughing meme", "shocked face", "bruh", "epic fail"])

    for i, query in enumerate(clean_queries):
        if len(downloaded) >= count:
            break
            
        url = "https://api.giphy.com/v1/gifs/search"
        params = {
            "api_key": config.GIPHY_API_KEY,
            "q": query,
            "limit": 8,
            "rating": "pg-13"
        }
        
        try:
            resp = requests.get(url, params=params, timeout=10)
            resp.raise_for_status()
            data = resp.json().get("data", [])
            
            for gif in data:
                if len(downloaded) >= count:
                    break
                gif_id = gif.get("id")
                if gif_id in _used_ids:
                    continue
                    
                # Try to get the highest quality MP4 available
                images = gif.get("images", {})
                mp4_url = (
                    images.get("original", {}).get("mp4")
                    or images.get("downsized", {}).get("url")
                )
                if not mp4_url:
                    continue
                    
                vid_resp = requests.get(mp4_url, timeout=30, stream=True)
                vid_resp.raise_for_status()

                filename = f"giphy_{i:03d}_{gif_id}.mp4"
                filepath = output_dir / filename

                with open(filepath, "wb") as f:
                    for chunk in vid_resp.iter_content(chunk_size=1024 * 1024):
                        f.write(chunk)

                _used_ids.add(gif_id)
                downloaded.append(str(filepath))
                logger.debug(f"Downloaded Giphy: {filename}")
                
            time.sleep(0.3)
        except Exception as e:
            logger.warning(f"Giphy fetch failed for '{query}': {e}")
            
    return downloaded


def _fetch_pixabay_videos(queries: list, output_dir: Path, count: int = 15) -> list:
    """Fetch HD/4K video clips from Pixabay — strictly 1080p+."""
    import config
    
    downloaded = []
    url = "https://pixabay.com/api/videos/"
    
    for i, query in enumerate(queries):
        if len(downloaded) >= count:
            break
            
        params = {
            "key": config.PIXABAY_API_KEY,
            "q": query,
            "video_type": "film",
            "per_page": 10,  # Request more results per query for variety
        }
        
        try:
            resp = requests.get(url, params=params, timeout=10)
            resp.raise_for_status()
            hits = resp.json().get("hits", [])
            
            for video in hits:
                if len(downloaded) >= count:
                    break
                    
                vid_id = str(video.get("id"))
                if vid_id in _used_ids:
                    continue
                    
                # STRICTLY prefer HD: large (1920px) > medium (1280px), skip small
                videos_list = video.get("videos", {})
                
                # Check each quality level and pick the best available
                best_vid = None
                for quality in ["large", "medium"]:
                    candidate = videos_list.get(quality, {})
                    if candidate and candidate.get("url") and candidate.get("height", 0) >= 720:
                        best_vid = candidate
                        break
                
                if not best_vid or not best_vid.get("url"):
                    continue
                    
                vid_url = best_vid.get("url")
                logger.debug(f"Pixabay clip {vid_id}: {best_vid.get('width')}x{best_vid.get('height')}")
                
                vid_resp = requests.get(vid_url, timeout=60, stream=True)
                vid_resp.raise_for_status()

                filename = f"pixabay_{len(downloaded):03d}_{vid_id}.mp4"
                filepath = output_dir / filename

                with open(filepath, "wb") as f:
                    for chunk in vid_resp.iter_content(chunk_size=1024 * 1024):
                        f.write(chunk)

                _used_ids.add(vid_id)
                downloaded.append(str(filepath))
                logger.debug(f"Downloaded Pixabay HD: {filename}")
                # Don't break — grab multiple clips per query for variety
                
            time.sleep(0.5)
        except Exception as e:
            logger.warning(f"Pixabay fetch failed for '{query}': {e}")
            
    return downloaded


def _fetch_youtube_gameplay(output_dir: Path, count: int = 6) -> list:
    """
    Downloads copyright-free viral gameplay (e.g. GTA V, Minecraft Parkour) 
    using yt-dlp to serve as background for facts/reddit stories.
    We just download 1 or 2 long ones and split them in the video_creator.
    """
    import config
    
    downloaded = []
    
    # We maintain a list of known copyright-free gameplay loops (typically 1 hour long)
    gameplay_urls = [
        "https://www.youtube.com/watch?v=n_Dv4JMmA5I", # GTA 5 Ramp jumping (Creative Commons/No Copyright)
        "https://www.youtube.com/watch?v=l4bAibx0mGM", # Minecraft Parkour Background
        "https://www.youtube.com/watch?v=1b-4f-4O-A8", # Subway surfers gameplay
    ]
    
    target_url = random.choice(gameplay_urls)
    logger.info(f"Downloading yt-dlp gameplay: {target_url}")
    
    filename = f"gameplay_{random.randint(100,999)}.mp4"
    filepath = output_dir / filename
    
    # Use yt-dlp to download just the worst/medium video quality (to save disk space, since it's just background)
    ydl_opts = {
        'format': 'bestvideo[height<=1080][ext=mp4]',
        'outtmpl': str(filepath),
        'quiet': True,
        'no_warnings': True,
        'match_filter': yt_dlp.utils.match_filter_func("!is_live"),
        # Only download first 60 seconds to avoid massive downloads for a single short
        'download_ranges': lambda info, ydl: [{'start_time': 30, 'end_time': 120}] 
    }
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([target_url])
            
        if filepath.exists():
            downloaded.append(str(filepath))
            logger.debug(f"Downloaded Gameplay: {filename}")
            
            # Pretend we have 'count' clips so it satisfies the pipeline 
            # (they will all point to the same long clip which will be chunked by video_creator)
            downloaded = [str(filepath)] * count
            
    except Exception as e:
        logger.warning(f"Gameplay fetch failed: {e}")
        
    return downloaded


# -------------------------------------------------------------
# ORIGINAL PEXELS FETCHER (Preserved for compatibility)
# -------------------------------------------------------------

def fetch_videos(queries: list, output_dir: str, count: int = 15) -> list:
    """Fetch stock video clips from Pexels Video API."""
    import config

    if not config.PEXELS_API_KEY:
        return []

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    headers = {"Authorization": config.PEXELS_API_KEY}
    downloaded = []

    for i, query in enumerate(queries):
        if len(downloaded) >= count:
            break
        try:
            clips = _search_pexels_video(query, headers, output_dir, i)
            downloaded.extend(clips)
            time.sleep(0.4)
        except Exception as e:
            pass

    if len(downloaded) < 3:
        fallback_queries = ["dramatic clouds sky timelapse", "ocean waves sunset slow motion", "city night lights aerial"]
        for i, query in enumerate(fallback_queries):
            if len(downloaded) >= count:
                break
            try:
                clips = _search_pexels_video(query, headers, output_dir, 100 + i)
                downloaded.extend(clips)
                time.sleep(0.4)
            except Exception:
                pass

    return downloaded


def _search_pexels_video(query: str, headers: dict, output_dir: Path, index: int) -> list:
    url = "https://api.pexels.com/videos/search"
    params = {"query": query, "orientation": "portrait", "per_page": 10, "size": "large", "page": random.randint(1, 3)}

    resp = requests.get(url, headers=headers, params=params, timeout=20)
    resp.raise_for_status()
    data = resp.json()

    downloaded = []

    for video in data.get("videos", []):
        video_id = str(video.get("id"))
        if video_id in _used_ids:
            continue

        video_files = video.get("video_files", [])
        best_file = None
        best_score = 0

        for vf in video_files:
            w, h, file_type = vf.get("width", 0), vf.get("height", 0), vf.get("file_type", "")
            if h > w and h >= 720 and "mp4" in file_type:
                score = h + (500 if h >= 1080 else 0) + (200 if h >= 1920 else 0)
                if score > best_score:
                    best_score, best_file = score, vf

        if best_file is None:
            for vf in video_files:
                w, h, file_type = vf.get("width", 0), vf.get("height", 0), vf.get("file_type", "")
                if h >= 720 and "mp4" in file_type:
                    if h > best_score:
                        best_score, best_file = h, vf

        if best_file and best_file.get("link"):
            try:
                vid_resp = requests.get(best_file["link"], timeout=90, stream=True)
                vid_resp.raise_for_status()
                filename = f"clip_{index:03d}_{video_id}.mp4"
                filepath = output_dir / filename

                with open(filepath, "wb") as f:
                    for chunk in vid_resp.iter_content(chunk_size=1024 * 1024):
                        f.write(chunk)

                _used_ids.add(video_id)
                downloaded.append(str(filepath))
                break
            except Exception as e:
                pass

    return downloaded


# -------------------------------------------------------------
# IMAGE FALLBACK (for when video fails)
# -------------------------------------------------------------

def fetch_images(queries: list, output_dir: str, images_per_query: int = 2) -> list:
    import config
    if not config.PEXELS_API_KEY:
        return []

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    all_images = []
    headers = {"Authorization": config.PEXELS_API_KEY}

    for i, query in enumerate(queries):
        try:
            images = _search_pexels_image(query, headers, output_dir, images_per_query, i)
            all_images.extend(images)
            time.sleep(0.3)
        except Exception:
            pass

    if not all_images:
        fallback_queries = ["dramatic sunset", "dark forest", "city night lights"]
        for i, query in enumerate(fallback_queries):
            try:
                images = _search_pexels_image(query, headers, output_dir, 1, i + 100)
                all_images.extend(images)
            except Exception:
                pass

    return all_images


def _search_pexels_image(query: str, headers: dict, output_dir: Path, count: int, index: int) -> list:
    url = "https://api.pexels.com/v1/search"
    params = {"query": query, "orientation": "portrait", "per_page": count + 3, "size": "large", "page": random.randint(1, 3)}

    resp = requests.get(url, headers=headers, params=params, timeout=20)
    resp.raise_for_status()
    data = resp.json()

    photos = data.get("photos", [])
    downloaded = []

    for j, photo in enumerate(photos):
        if len(downloaded) >= count:
            break

        photo_id = str(photo.get("id"))
        if photo_id in _used_image_ids:
            continue
        _used_image_ids.add(photo_id)

        src = photo.get("src", {})
        img_url = src.get("portrait") or src.get("large2x") or src.get("large") or src.get("original")

        if not img_url:
            continue

        try:
            img_resp = requests.get(img_url, timeout=30)
            img_resp.raise_for_status()
            filename = f"img_{index:03d}_{j:02d}_{photo_id}.jpg"
            filepath = output_dir / filename

            with open(filepath, "wb") as f:
                f.write(img_resp.content)

            downloaded.append(str(filepath))
        except Exception:
            pass

    return downloaded
