"""
Trend Detector Module
Finds trending topics via Google Trends, Reddit, and curated fallback bank.
Tracks previously used topics across runs to prevent repetition.
"""

import json
import re
import random
import logging
import requests
from pathlib import Path

logger = logging.getLogger(__name__)

# Persistent topic history file (prevents same topics across different runs)
_HISTORY_FILE = Path(__file__).parent.parent / "temp" / "used_topics_history.json"


def _load_topic_history() -> dict:
    """Load previously used topics from disk."""
    try:
        if _HISTORY_FILE.exists():
            with open(_HISTORY_FILE, "r") as f:
                return json.load(f)
    except Exception:
        pass
    return {}


def _save_topic_history(history: dict):
    """Save used topics to disk."""
    try:
        _HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(_HISTORY_FILE, "w") as f:
            json.dump(history, f, indent=2)
    except Exception as e:
        logger.warning(f"Could not save topic history: {e}")


def get_trending_topic(niche: str, used_topics: list = None) -> dict:
    """
    Get a trending topic for the given niche.
    Tries multiple sources with robust fallback.
    Tracks used topics across runs to prevent repetition.
    
    Returns: {"topic": str, "context": str, "source": str}
    """
    if used_topics is None:
        used_topics = []

    # Merge persistent history with current session's used topics
    history = _load_topic_history()
    past_topics = history.get(niche, [])
    all_used = list(set(used_topics + past_topics))

    # Try each source in order
    sources = [
        ("Google Trends", _from_google_trends),
        ("Reddit", _from_reddit),
        ("Topic Bank", _from_topic_bank),
    ]

    for source_name, source_fn in sources:
        try:
            result = source_fn(niche, all_used)
            if result and result["topic"] not in all_used:
                result["source"] = source_name
                logger.info(f"Topic from {source_name}: {result['topic']}")
                # Save to persistent history
                if niche not in history:
                    history[niche] = []
                history[niche].append(result["topic"])
                _save_topic_history(history)
                return result
        except Exception as e:
            logger.warning(f"{source_name} failed for '{niche}': {e}")

    # Ultimate fallback (reset history if all topics exhausted)
    import config
    bank_size = len(config.TOPIC_BANK.get(niche, []))
    if len(past_topics) >= bank_size:
        logger.info(f"All {bank_size} topics used for '{niche}', resetting history")
        history[niche] = []
        _save_topic_history(history)
    return _from_topic_bank(niche, used_topics)


def _from_google_trends(niche: str, used_topics: list) -> dict:
    """Fetch trending topics from Google Trends using pytrends."""
    try:
        from pytrends.request import TrendReq

        pytrends = TrendReq(hl='en-US', tz=360, timeout=(10, 25))
        
        # Import config here to avoid circular imports
        import config
        niche_config = config.NICHES.get(niche, {})
        keywords = niche_config.get("trend_keywords", [niche])

        # Get related queries for niche keywords
        keyword = random.choice(keywords)
        pytrends.build_payload([keyword], cat=0, timeframe='now 7-d')
        
        # Try trending searches
        trending = pytrends.trending_searches(pn='united_states')
        if trending is not None and not trending.empty:
            for _, row in trending.iterrows():
                topic = str(row[0])
                if topic not in used_topics and len(topic) > 5:
                    return {
                        "topic": f"{topic} - {niche} perspective",
                        "context": f"Currently trending on Google: {topic}. Create a {niche}-style video about this.",
                    }

        # Try related queries
        related = pytrends.related_queries()
        if keyword in related and related[keyword].get("rising") is not None:
            rising = related[keyword]["rising"]
            if not rising.empty:
                topic = str(rising.iloc[0]["query"])
                return {
                    "topic": topic,
                    "context": f"Rising trend related to {keyword}: {topic}",
                }

    except ImportError:
        logger.warning("pytrends not installed, skipping Google Trends")
        raise
    except Exception as e:
        raise e

    return None


def _from_reddit(niche: str, used_topics: list) -> dict:
    """Scrape trending topics from Reddit (no API key needed)."""
    import config
    niche_config = config.NICHES.get(niche, {})
    subreddits = niche_config.get("subreddits", [])

    if not subreddits:
        return None

    # Try multiple subreddits for better topic variety
    random.shuffle(subreddits)
    
    headers = {
        "User-Agent": "AutoContentBot/1.0 (Educational Project)"
    }

    for subreddit in subreddits[:3]:
        url = f"https://www.reddit.com/r/{subreddit}/hot.json?limit=25"
        
        try:
            resp = requests.get(url, headers=headers, timeout=15)
            resp.raise_for_status()
            data = resp.json()

            posts = data.get("data", {}).get("children", [])
            
            for post in posts:
                post_data = post.get("data", {})
                title = post_data.get("title", "")
                score = post_data.get("score", 0)
                selftext = post_data.get("selftext", "")[:500]
                is_self = post_data.get("is_self", False)

                # Skip pinned posts
                if post_data.get("stickied"):
                    continue
                # Skip low engagement posts
                if score < 100:
                    continue
                # Skip already-used
                if title in used_topics:
                    continue
                # QUALITY FILTER: Title must be a real topic, not a meme caption
                # - Must be at least 30 chars (meme captions are short)
                # - Must have at least 5 words (real topics are descriptive)
                if len(title) < 30:
                    continue
                if len(title.split()) < 5:
                    continue
                # Skip titles that are just questions with no context
                # (e.g. "What?", "Huh??", "Bruh moment")
                if title.count('?') > 2:
                    continue

                # Build MEANINGFUL context for the AI scriptwriter
                if selftext and len(selftext) > 50:
                    # Post has body text — great, use it as context
                    context = selftext.strip()
                else:
                    # No body text (image/link post) — create context from the title
                    context = f"Topic details: {title}. Focus on exploring the implications and interesting insights surrounding this subject."

                # Clean up the title: remove Reddit formatting
                clean_title = title.strip()
                # Remove [OC], [Serious], etc.
                clean_title = re.sub(r'\[.*?\]', '', clean_title).strip()
                # Remove excessive punctuation
                clean_title = re.sub(r'[!]{2,}', '!', clean_title)
                clean_title = re.sub(r'[?]{2,}', '?', clean_title)

                return {
                    "topic": clean_title,
                    "context": context,
                }

        except Exception as e:
            logger.warning(f"Reddit fetch from r/{subreddit} failed: {e}")
            continue

    return None


def _from_topic_bank(niche: str, used_topics: list) -> dict:
    """Use the curated topic bank as fallback."""
    import config
    topics = config.TOPIC_BANK.get(niche, [])
    
    # Filter out used topics
    available = [t for t in topics if t["topic"] not in used_topics]
    
    if not available:
        available = topics  # Reset if all used
    
    chosen = random.choice(available)
    chosen["source"] = "Topic Bank"
    return chosen
