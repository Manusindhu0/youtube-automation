"""
AutoContentBot Configuration
All settings for the video generation pipeline.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# ═══════════════════════════════════════════
#  PATHS
# ═══════════════════════════════════════════
BASE_DIR = Path(__file__).parent
OUTPUT_DIR = BASE_DIR / "output"
TEMP_DIR = BASE_DIR / "temp"
ASSETS_DIR = BASE_DIR / "assets"
MUSIC_DIR = ASSETS_DIR / "music"
FONTS_DIR = ASSETS_DIR / "fonts"
LOGS_DIR = BASE_DIR / "logs"

# ═══════════════════════════════════════════
# API KEYS & AUTHENTICATION
# ═══════════════════════════════════════════

# Fetch from environment variables inside .env
PEXELS_API_KEY = os.getenv("PEXELS_API_KEY", "")
PIXABAY_API_KEY = os.getenv("PIXABAY_API_KEY", "")
GIPHY_API_KEY = os.getenv("GIPHY_API_KEY", "")
ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

# All Gemini API keys for rotation (avoids rate limiting)
GEMINI_API_KEYS = [
    k for k in [
        os.getenv("GEMINI_API_KEY", ""),
        os.getenv("GEMINI_API_KEY_2", ""),
        os.getenv("GEMINI_API_KEY_3", ""),
        os.getenv("GEMINI_API_KEY_4", ""),
    ] if k
]

# Instagram
INSTAGRAM_USERNAME = os.getenv("INSTAGRAM_USERNAME", "")
INSTAGRAM_PASSWORD = os.getenv("INSTAGRAM_PASSWORD", "")

# Upload toggles
UPLOAD_YOUTUBE = os.getenv("UPLOAD_YOUTUBE", "true").lower() == "true"
UPLOAD_INSTAGRAM = os.getenv("UPLOAD_INSTAGRAM", "false").lower() == "true"

# TTS Engine toggle: "edge" (free) or "elevenlabs" (paid, premium quality)
TTS_ENGINE = os.getenv("TTS_ENGINE", "edge").lower()
ELEVENLABS_VOICE_ID = os.getenv("ELEVENLABS_VOICE_ID", "pNInz6obpgDQGcFmaJgB")  # Default: Adam

# ═══════════════════════════════════════════
#  GEMINI MODEL
# ═══════════════════════════════════════════
GEMINI_MODEL = "gemini-2.5-flash"
GEMINI_FALLBACK_MODELS = ["gemini-2.0-flash", "gemini-2.0-flash-lite"]  # Each model has its own quota

# ═══════════════════════════════════════════
#  VIDEO SETTINGS
# ═══════════════════════════════════════════
VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1920
VIDEO_FPS = 30
MIN_DURATION = 30  # seconds
MAX_DURATION = 60  # seconds
TARGET_WORD_COUNT = 120  # ~45 seconds of speech

# ═══════════════════════════════════════════
#  TTS SETTINGS
# ═══════════════════════════════════════════
TTS_RATE = "+5%"   # Slightly faster for engagement
TTS_VOLUME = "+0%"
AUDIO_PROCESSING = True  # Enable bass boost, reverb, compression
MUSIC_DUCKING = True     # Lower music during speech, raise during pauses

# ═══════════════════════════════════════════
#  SUBTITLE SETTINGS
# ═══════════════════════════════════════════
SUBTITLE_FONT_SIZE = 72
SUBTITLE_WORDS_PER_GROUP = 2       # TikTok style: 1-2 words at a time
SUBTITLE_Y_POSITION = 1280         # Center-bottom area
SUBTITLE_OUTLINE_WIDTH = 5
SUBTITLE_POP_SCALE = 1.18           # Pop animation: word starts 18% bigger
SUBTITLE_POP_DURATION = 0.12        # Pop animation duration in seconds
SUBTITLE_SHADOW_OFFSET = 4          # Drop shadow offset in pixels
SUBTITLE_FONT = "Montserrat Black"  # Premium TikTok-style font
SUBTITLE_FONT_PATH = str(FONTS_DIR / "Montserrat-Black.ttf")
SUBTITLE_FONT_FALLBACK = str(FONTS_DIR / "Montserrat-ExtraBold.ttf")
SUBTITLE_FONT_FALLBACK_2 = "C:/Windows/Fonts/impact.ttf"

# ═══════════════════════════════════════════
#  BACKGROUND MUSIC
# ═══════════════════════════════════════════
MUSIC_VOLUME = 0.12  # Relative to voiceover (base level, ducking adjusts dynamically)
MUSIC_DUCK_SPEECH = 0.08    # Music volume during speech
MUSIC_DUCK_SILENCE = 0.22   # Music volume during pauses

# ═══════════════════════════════════════════
#  SCHEDULING
# ═══════════════════════════════════════════
VIDEOS_PER_RUN = 3
NICHE_ROTATION = ["motivation", "facts", "funny"]

# ═══════════════════════════════════════════
#  NICHE CONFIGURATIONS
# ═══════════════════════════════════════════
NICHES = {
    "motivation": {
        "voice": "en-US-GuyNeural",
        "tone": "inspirational, powerful, emotionally moving, confident",
        "subreddits": ["GetMotivated", "selfimprovement", "DecidingToBeBetter", "productivity"],
        "trend_keywords": ["motivation", "success", "mindset", "self improvement", "hustle"],
        "music_mood": "warm",
        "subtitle_highlight_color": (255, 215, 0),   # Gold
        "subtitle_text_color": (255, 255, 255),       # White
        "color_grade": {"brightness": 1.05, "contrast": 1.1, "warmth": 10},
    },
    "facts": {
        "voice": "en-US-ChristopherNeural",
        "tone": "energetic, amazed, enthusiastic, mind-blowing, engaging",
        "subreddits": ["todayilearned", "interestingasfuck", "Damnthatsinteresting", "BeAmazed", "educational"],
        "trend_keywords": ["facts", "mind blowing", "did you know", "TIL", "science facts", "history facts"],
        "music_mood": "upbeat",
        "subtitle_highlight_color": (0, 255, 127),    # Spring Green
        "subtitle_text_color": (255, 255, 255),        # White
        "color_grade": {"brightness": 1.05, "contrast": 1.1, "warmth": 0},
    },
    "trending": {
        "voice": "en-US-ChristopherNeural",
        "tone": "energetic, informative, engaging, surprising, clear",
        "subreddits": ["todayilearned", "Futurology", "technology", "science", "interestingasfuck"],
        "trend_keywords": ["trending", "viral", "technology", "science", "AI", "space"],
        "music_mood": "upbeat",
        "subtitle_highlight_color": (0, 200, 255),    # Cyan
        "subtitle_text_color": (255, 255, 255),        # White
        "color_grade": {"brightness": 1.0, "contrast": 1.05, "warmth": 0},
    },
    "funny": {
        "voice": "en-US-ChristopherNeural",
        "tone": "hilarious, witty, sarcastic, relatable, absurd, quick-paced",
        "subreddits": ["funny", "memes", "tifu", "Unexpected", "StandUpComedy", "ContagiousLaughter"],
        "trend_keywords": ["funny", "memes", "comedy", "humor", "hilarious", "jokes"],
        "music_mood": "upbeat",
        "subtitle_highlight_color": (255, 230, 0),     # Bright Yellow
        "subtitle_text_color": (255, 255, 255),         # White
        "color_grade": {"brightness": 1.1, "contrast": 1.05, "warmth": 5},
    },
    "relationship": {
        "voice": "en-US-JennyNeural",
        "tone": "empathetic, psychological, direct, deep, relatable",
        "subreddits": ["dating_advice", "relationships", "AskMen", "AskWomen", "relationship_advice"],
        "trend_keywords": ["dating", "red flags", "toxic", "relationships", "marriage", "breakup"],
        "music_mood": "lofi",
        "subtitle_highlight_color": (255, 105, 180),  # Hot Pink
        "subtitle_text_color": (255, 255, 255),        # White
        "color_grade": {"brightness": 1.05, "contrast": 1.1, "warmth": 10},
    },
}

# ═══════════════════════════════════════════
#  CURATED TOPIC BANKS (Fallback)
# ═══════════════════════════════════════════
TOPIC_BANK = {
    "motivation": [
        {"topic": "Why successful people wake up at 5 AM", "context": "Morning routines of the world's top performers and how waking early compounds over time"},
        {"topic": "The 2-minute rule that changed millions of lives", "context": "If something takes less than 2 minutes, do it now. Life-changing productivity hack"},
        {"topic": "A janitor who secretly became a millionaire", "context": "Ronald Read was a janitor and gas station attendant who amassed 8 million dollars through patient investing"},
        {"topic": "The Japanese concept that gives life meaning", "context": "Ikigai - finding your purpose at the intersection of what you love, what you're good at, what the world needs, and what you can be paid for"},
        {"topic": "Why failure is the secret ingredient of success", "context": "Every major success story involves massive failures first - Edison, Einstein, Oprah, Steve Jobs"},
        {"topic": "The 10-second rule that kills procrastination", "context": "Count down from 10 and physically move - neuroscience behind breaking inertia"},
        {"topic": "How a homeless man built a billion dollar company", "context": "Howard Schultz grew up in poverty and built Starbucks into a global empire"},
        {"topic": "The one habit that all billionaires share", "context": "Reading - Warren Buffett reads 500 pages a day, Bill Gates reads 50 books a year"},
        {"topic": "Why your comfort zone is slowly killing your potential", "context": "The science behind growth happening only when we push beyond comfortable boundaries"},
        {"topic": "The ancient stoic trick for handling any problem", "context": "Marcus Aurelius technique - ask yourself: will this matter in 5 years? Control what you can, accept what you cannot"},
        {"topic": "The power of showing up when nobody is watching", "context": "Discipline beats motivation. Champions are made when nobody is watching them train"},
        {"topic": "A blind man who climbed Mount Everest", "context": "Erik Weihenmayer - first blind person to summit Everest, proving limits are mental"},
    ],
    "facts": [
        {"topic": "The animal that can freeze solid and come back to life", "context": "Wood frogs can freeze up to 65% of their body water during winter and thaw out alive in spring"},
        {"topic": "Why bananas are technically berries but strawberries are not", "context": "Botanical classifications of fruits that make zero sense to regular people"},
        {"topic": "The ocean at the center of the Earth", "context": "There is a massive reservoir of water bound in ringwoodite deep inside the Earth's mantle, containing more water than all surface oceans combined"},
        {"topic": "There is a color that humans are physically unable to see", "context": "Magenta doesn't exist on the light spectrum - it's an illusion created by our brains to fill the gap between red and violet"},
        {"topic": "Why a day on Venus is longer than a year on Venus", "context": "Venus rotates on its axis so slowly that its day (243 Earth days) takes longer than its orbit around the sun (225 Earth days)"},
        {"topic": "The fungus that turns insects into actual zombies", "context": "Cordyceps fungus takes over the mind and body of ants, controlling their behavior to spread its spores"},
        {"topic": "Cleopatra lived closer to the iPhone than the Pyramids", "context": "Timeline mind-benders: Cleopatra lived around 30 BC, the iPhone came out in 2007 (2000 years), but the Great Pyramid was built around 2560 BC (2500 years before Cleopatra)"},
        {"topic": "You share 50 percent of your DNA with a banana", "context": "Genetic overlap between humans and plants, explaining the fundamentals of evolution"}
    ],
    "trending": [
        {"topic": "Scientists just discovered something impossible under the ocean", "context": "Recent deep-sea discoveries that challenge our understanding of life and geology"},
        {"topic": "This new AI can read your thoughts with 90 percent accuracy", "context": "Brain-computer interfaces and neural decoding technology breakthroughs"},
        {"topic": "Why the richest country in the world has no airports", "context": "Monaco - wealth concentrated in tiny space, fascinating economic facts"},
        {"topic": "The fruit that could cure 5 diseases but nobody talks about", "context": "Lesser-known superfoods with scientifically proven health benefits"},
        {"topic": "NASA just found water on a planet 40 light years away", "context": "Exoplanet discoveries and the search for habitable worlds"},
        {"topic": "This country banned social media and something incredible happened", "context": "Studies on digital detox and what happens when communities disconnect"},
        {"topic": "The 5 jobs that AI will never be able to replace", "context": "Future-proof careers that require uniquely human skills"},
        {"topic": "A teenager invented something that could save millions of lives", "context": "Young inventors creating breakthrough medical and environmental solutions"},
        {"topic": "The psychological trick that makes everything taste better", "context": "How your brain creates flavor - color, sound, and expectation shape taste"},
        {"topic": "Why humans can not survive past this exact age", "context": "The Hayflick limit and biological ceiling of human lifespan research"},
        {"topic": "The country where time literally moves differently", "context": "Relativity in action - GPS satellites and extreme locations where time dilation is measurable"},
        {"topic": "This forgotten invention from 1900 could solve climate change", "context": "Historical green technologies that were abandoned but are now being revisited"},
    ],
    "funny": [
        {"topic": "Things you do when nobody is watching", "context": "Relatable comedy about secret behaviors everyone does alone - talking to pets, dancing in mirror, rehearsing arguments"},
        {"topic": "If adults had to go through school again", "context": "Comedy about adults failing at basic school tasks - PE class, cafeteria drama, homework excuses"},
        {"topic": "The most useless superpowers that would actually ruin your life", "context": "Comedy breakdown of terrible superpowers - always knowing what time it is, talking to ants, smelling wifi"},
        {"topic": "Things your mom says that are actually threats", "context": "Every culture's mom has the same terrifying phrases that sound nice but mean danger"},
        {"topic": "Why autocorrect is secretly trying to destroy your life", "context": "The most embarrassing autocorrect fails that ruined conversations, jobs, and relationships"},
        {"topic": "If animals could talk they would roast us", "context": "Comedy imagining what pets and animals actually think about humans and our weird habits"},
        {"topic": "The five stages of realizing you left your phone at home", "context": "Comedy about the emotional rollercoaster of being without your phone for 5 minutes"},
        {"topic": "Things that are technically legal but feel extremely illegal", "context": "Walking out of a store without buying anything, eating grapes before paying, using a coupon"},
        {"topic": "Why every group chat has the exact same five people", "context": "The meme sender, the one who never replies, the emoji reactor, the voice note person, the one who leaves"},
        {"topic": "If job interviews were actually honest", "context": "Comedy about what people really want to say in interviews vs what they actually say"},
        {"topic": "The worst relationship advice that people actually follow", "context": "Happy wife happy life, play hard to get, never go to bed angry - and why these are terrible"},
        {"topic": "Why WiFi stops working the moment you need it most", "context": "Comedy about the universal experience of WiFi betrayal during important moments"},
    ],
    "relationship": [
        {"topic": "The silent destroyer of modern relationships", "context": "How unspoken expectations and assuming your partner can read your mind leads to deep resentment."},
        {"topic": "Why the 'spark' fades and why that's actually a good thing", "context": "The transition from the honeymoon chemical high to deep, stable attachment, and why people misinterpret peace for boredom."},
        {"topic": "The biggest red flag people ignore early on", "context": "How treating waitstaff poorly or lack of empathy in small situations predicts major relational failure later."},
        {"topic": "Why you attract the same toxic type", "context": "Psychological repetition compulsion: we are drawn to what is familiar, even if the familiar is unhealthy."},
        {"topic": "The 5 to 1 ratio that predicts divorce", "context": "Dr. Gottman's research showing you need 5 positive interactions to counteract 1 negative interaction in a healthy marriage."},
        {"topic": "How 'phubbing' is ruining intimacy", "context": "Phone snubbing: paying more attention to your screen than your partner and how it micro-damages trust."},
        {"topic": "The difference between boundaries and control", "context": "A boundary is about what YOU will do. Control is trying to dictate what THEY do. Explaining the crucial difference."},
        {"topic": "Why communication isn't enough", "context": "You can communicate perfectly, but without comprehension and active behavioral change, communication is just noise."}
    ],
}
