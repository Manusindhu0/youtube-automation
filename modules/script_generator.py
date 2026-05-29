"""
Script Generator Module (v2 — Viral Engineering)
Generates high-retention video scripts using Google Gemini AI.
Uses psychological hook-tension-value-twist-cta framework.
"""

import json
import logging
import re

from google import genai
from google.genai import types

logger = logging.getLogger(__name__)


def generate_script(topic_data: dict, niche: str) -> dict:
    """
    Generate a video script using Google Gemini.

    Args:
        topic_data: {"topic": str, "context": str}
        niche: One of "motivation", "horror", "trending"

    Returns:
        {
            "hook": str,
            "body": str, 
            "cta": str,
            "full_script": str,
            "title": str,
            "description": str,
            "hashtags": list,
            "visual_queries": list
        }
    """
    import config

    api_keys = config.GEMINI_API_KEYS if config.GEMINI_API_KEYS else [config.GEMINI_API_KEY]
    if not any(api_keys):
        raise ValueError("No GEMINI_API_KEY set in .env file")

    niche_config = config.NICHES.get(niche, {})
    tone = niche_config.get("tone", "engaging")

    prompt = _build_prompt(topic_data, niche, tone)

    try:
        # Build list of (model, key) combinations to try
        models_to_try = [config.GEMINI_MODEL] + getattr(config, 'GEMINI_FALLBACK_MODELS', [])
        
        last_error = None
        response = None
        client = None
        
        for model_name in models_to_try:
            for key_idx, api_key in enumerate(api_keys):
                client = genai.Client(api_key=api_key)
                
                max_retries_per_key = 3
                for attempt in range(max_retries_per_key):
                    try:
                        response = client.models.generate_content(
                            model=model_name,
                            contents=prompt,
                            config=types.GenerateContentConfig(
                                temperature=0.9,
                                top_p=0.95,
                                response_mime_type="application/json",
                            ),
                        )
                        logger.info(f"Gemini API success (model={model_name}, key #{key_idx + 1}, attempt {attempt+1})")
                        break
                    except Exception as api_err:
                        last_error = api_err
                        err_str = str(api_err)
                        if "429" in err_str or "RESOURCE_EXHAUSTED" in err_str or "503" in err_str or "UNAVAILABLE" in err_str:
                            logger.warning(f"Key #{key_idx + 1} / {model_name} unavailable/rate-limited (attempt {attempt+1}/{max_retries_per_key}). Waiting...")
                            import time
                            time.sleep(3 ** attempt * 2) # 2s, 6s, 18s
                            continue
                        else:
                            break # Go to next key on unrecoverable error
                
                if response is not None:
                    break
            if response is not None:
                break
        
        if response is None:
            raise last_error if last_error else ValueError("All API keys and models exhausted")

        result = _parse_response(response.text)
        
        # Build full script
        result["full_script"] = f"{result['hook']} {result['body']} {result['cta']}"
        
        # Validate word count
        word_count = len(result["full_script"].split())
        logger.info(f"Script generated: {word_count} words")
        
        if word_count > 180:
            logger.warning(f"Script too long ({word_count} words), regenerating shorter...")
            return _regenerate_shorter(topic_data, niche, tone, client)
        
        if word_count < 60:
            logger.warning(f"Script too short ({word_count} words), regenerating longer...")
            return _regenerate_longer(topic_data, niche, tone, client)

        return result

    except Exception as e:
        logger.error(f"Gemini API error: {e}")
        return _fallback_script(topic_data, niche)


def _build_prompt(topic_data: dict, niche: str, tone: str) -> str:
    """Build the viral-engineered prompt for Gemini."""
    
    niche_instructions = {
        "motivation": """
SCRIPT PSYCHOLOGY (Motivation):
- HOOK (first 3 seconds): Start with a SHOCKING statistic, paradox, or emotional gut-punch 
  that creates an instant curiosity gap. Examples: "A janitor died with 8 million dollars." 
  "99% of people will never know this." The viewer MUST feel compelled to stay.
- TENSION (next 5 seconds): Introduce the conflict or mystery. Why is this surprising? 
  What did everyone get wrong? Create a "wait, what?" moment.
- VALUE (next 20-30 seconds): Deliver the life-changing insight through a micro-story. 
  Use sensory details. Make the viewer SEE themselves in the story. Short punchy sentences. 
  Every sentence must make them NEED the next one.
- TWIST (3-5 seconds): A final unexpected revelation that reframes everything they just heard.
- CTA (2-3 seconds): Create urgency to follow. "Follow before this gets taken down."

VOICE STYLE: Confident. Powerful. Like a wise mentor speaking directly into someone's ear.
Use rhetorical questions. Use repetition for emphasis. Use "you" constantly.""",

        "facts": """
SCRIPT PSYCHOLOGY (Mind-Blowing Facts):
- HOOK (first 3 seconds): Lead with the single most mind-blowing fact. 
  "Did you know there's a color humans are physically unable to see?"
  The fact must be SO wild that scrolling past feels impossible.
- TENSION (next 5 seconds): Add stakes. Why should the viewer care? 
  "Your brain literally makes it up to fill the gap."
- VALUE (next 20-30 seconds): Break down the fascinating topic into 
  bite-sized, jaw-dropping revelations. Use comparisons that make big 
  numbers relatable. Each sentence should trigger a "no way" reaction.
- TWIST (3-5 seconds): End with the most surprising implication that 
  the viewer never saw coming.
- CTA (2-3 seconds): "Follow to get smarter every day."

VOICE STYLE: Energetic. Amazed. Like sharing an incredible secret with a friend.""",

        "trending": """
SCRIPT PSYCHOLOGY (Trending/Educational):
- HOOK (first 3 seconds): Lead with the single most mind-blowing fact. 
  "Scientists just accidentally created something that shouldn't exist."
  The fact must be SO wild that scrolling past feels impossible.
- TENSION (next 5 seconds): Add stakes. Why should the viewer care? 
  "And it could change everything we know about..." Build anticipation.
- VALUE (next 20-30 seconds): Break down the fascinating topic into 
  bite-sized, jaw-dropping revelations. Use comparisons that make big 
  numbers relatable. "That's the weight of 40 blue whales." 
  Each sentence should trigger a "no way" reaction.
- TWIST (3-5 seconds): End with the most surprising implication that 
  the viewer never saw coming.
- CTA (2-3 seconds): "Follow to stay ahead of everyone else."

VOICE STYLE: Energetic. Amazed. Like sharing an incredible secret with a friend.""",

        "funny": """
SCRIPT PSYCHOLOGY (Funny/Comedy):
- HOOK (first 3 seconds): Start with the most ABSURD, relatable observation possible.
  "Why does your brain remember every embarrassing moment from 2012 but not where you put your keys?"
  Make the viewer IMMEDIATELY think "OMG that's so true" and laugh.
- SETUP (next 5 seconds): Establish the relatable situation. Everyone must see themselves in it.
  Use specific details that feel universal. "You're in the shower rehearsing an argument you'll never have."
- ESCALATION (next 20-30 seconds): Build the comedy through increasingly absurd observations.
  Use the rule of threes — two normal things, then one ridiculous one.
  Exaggerate just enough to be funny but stay relatable. 
  Use callbacks and unexpected twists. Each line should get funnier.
  Quick rhythm. Short sentences. Punchline. Pause. Next joke.
- CALLBACK (3-5 seconds): Circle back to the opening with a final twist that ties everything together.
- CTA (2-3 seconds): Something funny: "Follow before your WiFi cuts out again."

VOICE STYLE: Deadpan sarcastic. Like a standup comedian talking to a friend. Timing is everything.""",

        "relationship": """
SCRIPT PSYCHOLOGY (Relationship/Dating):
- HOOK (first 3 seconds): State a harsh, relatable truth about modern dating or toxic dynamic.
  "The biggest red flag isn't anger. It's silence."
  It must make the viewer feel seen or targeted.
- VALIDATION (next 5 seconds): Ensure the viewer knows they aren't crazy for feeling this way.
  "If you constantly feel like you're walking on eggshells, you're not the problem."
- VALUE (next 20-30 seconds): Break down the psychology. WHY does this happen? Give them
  vocabulary for their feelings (e.g., 'repetition compulsion', 'gaslighting', 'avoidant').
  Use deep, hard-hitting emotional facts. Make them go "wow, that makes so much sense."
- EMPOWERMENT (3-5 seconds): A strong, grounding statement about knowing their worth.
  "Peace is better than history."
- CTA (2-3 seconds): "Follow for the psychology secrets they don't want you to know."

VOICE STYLE: Empathetic, serious, direct. Like a slightly stern but caring therapist.""",
    }

    specific_instructions = niche_instructions.get(niche, "")

    return f"""You are the world's #1 viral short-form video scriptwriter. Your scripts have generated over 500 million views on TikTok, YouTube Shorts, and Instagram Reels. You understand attention psychology, curiosity gaps, and emotional pacing better than anyone alive.

TOPIC: {topic_data['topic']}
CONTEXT: {topic_data['context']}
NICHE: {niche.upper()}
TONE: {tone}
DURATION: 30-60 seconds when spoken (aim for 100-130 words TOTAL across hook+body+cta)

{specific_instructions}

UNIVERSAL RULES (apply to ALL niches):
1. EVERY sentence must earn the next 2 seconds of attention. If a sentence doesn't create curiosity, tension, or emotion — DELETE IT.
2. Use power words: "secretly", "nobody knows", "shocking", "just discovered", "changed everything", "impossible"
3. Keep EVERY sentence under 12 words. Punch. Impact. Rhythm.
4. NO filler phrases like "in today's video", "let me tell you", "so basically", "you guys"
5. Write for the EAR, not the eye. Use conversational, spoken language.
6. The script must feel like a REVELATION, not a lecture.

⚠️ ABSOLUTE PROHIBITIONS — NEVER do any of these or the script is REJECTED:
- NEVER mention Reddit, r/, subreddits, upvotes, posts, threads, or ANY social media platform
- NEVER say "trending", "viral post", "this post", "someone posted", "I saw online", "from the internet"
- NEVER reference where the topic came from. The viewer must think YOU discovered this.
- NEVER start with "So" or "Hey" or "Welcome"
- NEVER end with a generic CTA like "like and subscribe" — make it niche-specific and memorable
- For FUNNY niche: The script MUST contain actual jokes, punchlines, and comedic observations. If there are no laughs, it is REJECTED.
- For FACTS niche: The script MUST state actual fascinating facts about the topic. If it's vague or generic, it is REJECTED.
- For MOTIVATION niche: Must include a real story or powerful insight. Vague inspiration is REJECTED.
- For RELATIONSHIP niche: Must address a specific psychological dynamic. Generic advice is REJECTED.

STRICT FORMAT — Return ONLY a valid JSON object:
{{
    "hook": "SHOCKING opening line. Maximum 15 words. Creates irresistible curiosity gap. NO questions allowed — make a statement.",
    "body": "Main content. 80-100 words. Must deliver on the hook's promise. Real specifics, not vague claims.",
    "cta": "Niche-specific call to action. 10-15 words. Creative and memorable — NOT generic.",
    "title": "YouTube Shorts title with 1-2 emojis. Max 60 chars. Click-bait but honest.",
    "description": "2-3 punchy sentences about what the video reveals. NO mention of Reddit, sources, or platforms. Make it sound original.",
    "hashtags": ["tag1", "tag2", "tag3", "tag4", "tag5", "tag6", "tag7", "tag8"],
    "visual_queries": ["cinematic pexels/pixabay search query 1", "query 2", "query 3", "query 4", "query 5", "query 6"]
}}

VISUAL QUERY RULES (extremely important):
- These are search terms for stock video APIs (Pexels, Pixabay)
- Make them CINEMATIC and SPECIFIC: "dark abandoned hallway slow motion", "person walking alone rain night", "dramatic sunset mountain silhouette"
- Each query should be 3-5 words describing a SPECIFIC visual scene
- Match the emotional mood of the script
- Include at least 6 diverse queries for visual variety
- For FUNNY: use relatable everyday scenes ("person staring at phone", "spilling coffee slow motion")
- For FACTS: use cinematic nature/science visuals ("space galaxy nebula 4k", "underwater ocean creatures")
- NO abstract concepts. Only concrete, filmable scenes.

CRITICAL: Return ONLY the JSON object. No markdown. No ```json. No explanation."""


def _parse_response(text: str) -> dict:
    """Parse Gemini's response into a structured script dict."""
    
    text = text.strip()
    
    # Remove markdown code blocks if present
    text = re.sub(r'^```json\s*', '', text)
    text = re.sub(r'^```\s*', '', text)
    text = re.sub(r'\s*```$', '', text)
    text = text.strip()

    try:
        result = json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r'\{[\s\S]*\}', text)
        if match:
            try:
                result = json.loads(match.group())
            except json.JSONDecodeError:
                raise ValueError(f"Could not parse JSON from response: {text[:200]}")
        else:
            raise ValueError(f"No JSON found in response: {text[:200]}")

    # Handle both old "image_queries" and new "visual_queries" keys
    if "image_queries" in result and "visual_queries" not in result:
        result["visual_queries"] = result.pop("image_queries")

    # Validate required keys
    required_keys = ["hook", "body", "cta", "title", "description", "hashtags", "visual_queries"]
    for key in required_keys:
        if key not in result:
            if key == "hashtags":
                result[key] = ["viral", "fyp", "trending", "shorts"]
            elif key == "visual_queries":
                result[key] = [
                    "dramatic cinematic landscape", "person silhouette sunset",
                    "dark moody atmosphere", "city lights night rain",
                    "ocean waves slow motion", "abstract light particles"
                ]
            elif key == "cta":
                result[key] = "Follow for more incredible content like this!"
            elif key == "title":
                result[key] = result.get("hook", "Amazing Story")[:60]
            elif key == "description":
                result[key] = result.get("body", "")[:200]
            else:
                result[key] = ""

    return result


def _regenerate_shorter(topic_data: dict, niche: str, tone: str, client) -> dict:
    """Regenerate with strict word limit."""
    import config
    prompt = f"""Rewrite this as a VERY SHORT video script (80-100 words TOTAL).

Topic: {topic_data['topic']}
Tone: {tone}

Return ONLY valid JSON:
{{
    "hook": "Attention-grabbing opener. Max 12 words.",
    "body": "Main content. MAXIMUM 70 words. Short punchy sentences.",
    "cta": "Follow for more! Max 10 words.",
    "title": "Short title with emoji",
    "description": "Brief description",
    "hashtags": ["tag1", "tag2", "tag3", "tag4", "tag5"],
    "visual_queries": ["cinematic scene 1", "cinematic scene 2", "cinematic scene 3", "cinematic scene 4"]
}}"""

    from google.genai import types
    try:
        response = client.models.generate_content(
            model=config.GEMINI_MODEL, 
            contents=prompt,
            config=types.GenerateContentConfig(response_mime_type="application/json")
        )
        result = _parse_response(response.text)
        result["full_script"] = f"{result['hook']} {result['body']} {result['cta']}"
        return result
    except Exception:
        return _fallback_script(topic_data, niche)


def _regenerate_longer(topic_data: dict, niche: str, tone: str, client) -> dict:
    """Regenerate with minimum word count."""
    import config
    prompt = f"""Write a DETAILED video script (120-140 words TOTAL).

Topic: {topic_data['topic']}
Tone: {tone}

Return ONLY valid JSON:
{{
    "hook": "Shocking opener. 12-15 words.",
    "body": "Detailed main content. 100-110 words. Rich storytelling.",
    "cta": "Engaging call to action. 12-15 words.",
    "title": "Engaging title with emoji",
    "description": "SEO description with keywords",
    "hashtags": ["tag1", "tag2", "tag3", "tag4", "tag5", "tag6"],
    "visual_queries": ["cinematic scene 1", "cinematic scene 2", "cinematic scene 3", "cinematic scene 4", "cinematic scene 5"]
}}"""

    from google.genai import types
    try:
        response = client.models.generate_content(
            model=config.GEMINI_MODEL, 
            contents=prompt,
            config=types.GenerateContentConfig(response_mime_type="application/json")
        )
        result = _parse_response(response.text)
        result["full_script"] = f"{result['hook']} {result['body']} {result['cta']}"
        return result
    except Exception:
        return _fallback_script(topic_data, niche)


def _fallback_script(topic_data: dict, niche: str) -> dict:
    """Generate a viral-style fallback script when Gemini fails."""
    topic = topic_data["topic"]
    context = topic_data.get("context", "")

    # Make topic clean for TTS reading
    clean_topic = topic[:60].replace("?", "").replace("!", "")

    fallbacks = {
        "motivation": {
            "hook": f"A secret about {clean_topic} that successful people won't tell you.",
            "body": f"Most people sleepwalk through life. Not because they're lazy. Because nobody told them about {clean_topic}. The most successful humans on earth all share one hidden trait. It's not talent. It's not money. It's the ability to keep moving when everything screams stop. Every setback is a setup. Every failure is fuel. And the moment you understand that? Nothing limits you.",
            "cta": "Follow now. Your future self will thank you.",
        },
        "facts": {
            "hook": f"Did you know this mind-blowing fact?",
            "body": f"This sounds impossible, but {clean_topic} is 100 percent real science. Researchers have proven this beyond a doubt. The evidence is overwhelming. It changes everything we thought we knew about the world. Most people go their entire lives never knowing this exists. But today, you are one of the lucky few.",
            "cta": "Follow for more daily mind-blowing facts.",
        },
        "trending": {
            "hook": f"We just found something that breaks all known rules.",
            "body": f"This sounds impossible. But {clean_topic} is totally real. Researchers spent years trying to disprove this. They couldn't. The evidence is overwhelming. It challenges everything textbooks taught us. The implications are staggering. Most people won't hear about this for months. But you're hearing it right now.",
            "cta": "Follow to know things before everyone else.",
        },
        "funny": {
            "hook": f"Why does no one talk about how weird {clean_topic} actually is?",
            "body": f"Let's be honest, we all act strange about it. You try to act completely normal in public. But the second you're alone? Full chaos mode. It's like you forget how to function as a regular human being. Your brain immediately picks the most embarrassing memories, and you start rehearsing conversations you'll literally never have. It's completely ridiculous, but you can't be the only one doing this.",
            "cta": "Follow before your WiFi cuts out totally.",
        },
        "relationship": {
            "hook": f"The painful truth no one admits about relationships.",
            "body": f"If you've been feeling exhausted by {clean_topic}, you're not crazy. We stay in toxic loops because our brains confuse drama for passion. But constant anxiety is not love. Walking on eggshells is not compatibility. When someone shows you who they are, believe them. Protect your peace at all costs.",
            "cta": "Follow for relationship psychology that actually heals.",
        },
    }

    script = fallbacks.get(niche, fallbacks["trending"])
    
    # Build a clean description — NEVER expose raw Reddit context
    niche_descriptions = {
        "motivation": f"The mindset secret that changes everything. Most people never discover this about {topic.split()[0].lower()}. Watch before it's gone.",
        "facts": f"A mind-blowing fact about {topic} that science has confirmed. Your brain will never see this the same way again.",
        "funny": f"The most relatable truth about {topic} that nobody admits. You will laugh, cringe, and tag your friends.",
        "trending": f"What everyone is missing about {topic}. This breakthrough changes everything you thought you knew.",
        "relationship": f"The hidden psychology behind {topic} in modern relationships. This one insight could change everything.",
    }
    clean_description = niche_descriptions.get(niche, f"The shocking truth about {topic} that nobody talks about. Watch now.")

    return {
        "hook": script["hook"],
        "body": script["body"],
        "cta": script["cta"],
        "full_script": f"{script['hook']} {script['body']} {script['cta']}",
        "title": f"🔥 {topic[:55]}",
        "description": clean_description,
        "hashtags": ["viral", "fyp", "trending", niche, "shorts", "reels", "mustwatch", "mindblown"],
        "visual_queries": [
            "dramatic cinematic sunset silhouette",
            "person walking alone dark corridor",
            "slow motion ocean waves crashing",
            "city skyline night lights rain",
            "abstract particles floating darkness",
            "mountain peak clouds dramatic",
        ],
    }
