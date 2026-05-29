# AutoContentBot v1.0 🤖🎥

AutoContentBot is a fully automated social media video creator that generates high-engagement, vertical (9:16) short-form videos for YouTube Shorts and Instagram Reels. 

The system automates the entire content creation pipeline:
1. **Trend Detection**: Scrapes Google Trends and active subreddits to find viral topics.
2. **AI Scriptwriting**: Uses Google Gemini to write highly engaging, human-sounding vertical video scripts.
3. **Voice Narration**: Converts scripts to natural audio speech using Edge TTS (free) or ElevenLabs (premium).
4. **Visual Fetching**: Searches and downloads thematic stock video clips and GIFs from Pexels, Pixabay, and Giphy.
5. **Sound Engineering**: Merges background music with the voiceover and applies dynamic audio ducking (lower music volume during speech, boost during pauses).
6. **Subtitle Generation**: Creates animated, word-by-word subtitles with drop shadows and pop transitions.
7. **Video Rendering**: Assembles the composite elements into a high-quality 1080x1920 MP4 file at 30 FPS.
8. **Auto-Uploading**: Instantly uploads the rendered video to YouTube Shorts and Instagram Reels using secure OAuth and session cache protocols.

---

## Project Structure

```
├── assets/                     # Fonts & background music tracks
├── modules/
│   ├── audio_generator.py      # Voiceover narration (Edge TTS / ElevenLabs)
│   ├── audio_processor.py      # Dynamic volume levels & audio ducking
│   ├── image_fetcher.py        # Video/image search on Pexels, Pixabay, Giphy
│   ├── instagram_uploader.py   # Uploads Reels using Instagrapi
│   ├── music_manager.py        # Background music selection by niche mood
│   ├── script_generator.py     # Gemini scriptwriter and prompt structuring
│   ├── subtitle_generator.py   # Word-by-word timestamps & animated subtitle data
│   ├── trend_detector.py       # Scrapes trending topics from Reddit & Google Trends
│   ├── video_creator.py        # Renders the final video using MoviePy
│   └── youtube_uploader.py     # Uploads Shorts using the YouTube Data API v3
├── main.py                     # Primary runner (CLI & interactive modes)
├── config.py                   # Central settings, niche configs, and topic banks
├── auth_youtube.py             # YouTube Google OAuth authentication setup
├── requirements.txt            # Python dependencies
└── .gitignore                  # Prevents api keys & large outputs from leaking
```

---

## Prerequisites

Before starting, make sure you have the following installed on your machine:
* **Python 3.9 - 3.11** (recommended version range).
* **FFmpeg**: MoviePy requires FFmpeg. It usually installs automatically via `imageio-ffmpeg`, but having it installed on your system PATH is highly recommended.

---

## Step-by-Step Installation

### 1. Set Up a Virtual Environment
It is highly recommended to run this in an isolated environment so dependencies do not conflict.

```bash
# Create the virtual environment
python -m venv .venv

# Activate it (Windows PowerShell)
.venv\Scripts\Activate.ps1

# Activate it (Windows Command Prompt)
.venv\Scripts\activate.bat

# Activate it (macOS/Linux)
source .venv/bin/activate
```

### 2. Install Dependencies
Install all the required Python libraries using the setup script or pip:

**On Windows:**
Double-click `setup.bat` or run:
```bash
pip install -r requirements.txt
```

**On macOS/Linux:**
```bash
bash setup.sh
```

---

## Configuration (`.env`)

Create a file named `.env` in the root directory of the project. This is where you will add your API credentials. 

Here is a template you can copy and paste:

```ini
# --- GEMINI API KEYS (Add multiple for automatic rate-limit rotation) ---
GEMINI_API_KEY="your_primary_gemini_api_key_here"
GEMINI_API_KEY_2="optional_backup_gemini_key_2"
GEMINI_API_KEY_3="optional_backup_gemini_key_3"

# --- STOCK MEDIA API KEYS (Free accounts work fine) ---
PEXELS_API_KEY="your_pexels_api_key_here"
PIXABAY_API_KEY="your_pixabay_api_key_here"
GIPHY_API_KEY="your_giphy_api_key_here"

# --- TTS CONFIGURATION ---
# Set to 'edge' (free, high quality) or 'elevenlabs' (premium, paid)
TTS_ENGINE="edge"
ELEVENLABS_API_KEY=""
ELEVENLABS_VOICE_ID="pNInz6obpgDQGcFmaJgB" # Default voice: Adam

# --- AUTO UPLOAD TOGGLES ---
UPLOAD_YOUTUBE=false
UPLOAD_INSTAGRAM=false

# --- INSTAGRAM CREDENTIALS (Only required if UPLOAD_INSTAGRAM=true) ---
INSTAGRAM_USERNAME="your_username"
INSTAGRAM_PASSWORD="your_password"
```

### Where to get these keys:
* **Gemini API Key**: Go to [Google AI Studio](https://aistudio.google.com/), click "Create API Key". (Free tier available).
* **Pexels API Key**: Go to the [Pexels Developer Portal](https://www.pexels.com/api/), sign up, and copy your API key. (Completely free for search queries).
* **Pixabay API Key**: Create an account on [Pixabay](https://pixabay.com/), then visit their API documentation page to find your unique key. (Completely free).
* **Giphy API Key**: Sign up on the [Giphy Developers Console](https://developers.giphy.com/), create a new app (select API), and copy the SDK key. (Completely free).
* **ElevenLabs API Key**: (Optional) Sign up on [ElevenLabs](https://elevenlabs.io/) to get an API key for ultra-premium voice synthesis.

---

## YouTube API OAuth Setup

If you want the bot to automatically upload generated videos to YouTube Shorts, you must authorize your Google account:

1. Go to the [Google Cloud Console](https://console.cloud.google.com/).
2. Create a new project named `AutoContentBot`.
3. Go to the **API Library** and search for **YouTube Data API v3**. Enable it.
4. Go to the **OAuth consent screen** configuration tab:
   * Select **External**.
   * Add your Google account email as a **Test User** (otherwise authentication will fail while in development mode).
5. Go to the **Credentials** tab:
   * Click **Create Credentials** -> **OAuth client ID**.
   * Choose **Desktop app** as the Application type.
   * Click **Create**, then download the generated JSON file.
6. Rename the downloaded JSON file to `client_secret.json` and place it in the root folder of this project.
7. Double-click `auth_youtube.bat` (or run `python auth_youtube.py`). A browser window will open asking you to log into your Google Account. 
8. Approve permissions. Once authorized, the bot will generate a `youtube_token.pickle` file. The bot will use this token from now on without requiring human log-in steps.

---

## Instagram Setup

To enable auto-uploading to Instagram Reels, set `UPLOAD_INSTAGRAM=true` and fill in your login details in the `.env` file. 

The bot uses `instagrapi` to upload reels. To protect your account from getting flagged:
* The bot logs in and automatically caches your session configuration inside `instagram_session.json`.
* On subsequent runs, it uses the cached session cookie instead of submitting your password again, which emulates an active browser device.

---

## How to Run

You have two main options to run the bot:

### 1. Interactive Mode
This mode is recommended when running the bot manually. It prompts you via console to choose a specific content niche, letting you review choices before rendering.

Double-click `run.bat` or run:
```bash
python main.py
```

### 2. Fully Automated Batch Mode
This mode is designed for scheduled background automation (e.g., cron jobs, task schedulers). It rotates through niches automatically, detects trends, creates scripts, renders, and uploads without requiring any terminal inputs.

Run fully automated (generates 1 video rotating niches):
```bash
python main.py --auto
```

Generate a specific number of videos:
```bash
python main.py --auto --count 3
```

Target a single specific niche:
```bash
python main.py --auto --count 2 --niche motivation
```

*Valid Niches: `motivation`, `facts`, `funny`, `relationship`.*

---

## Video Outputs

Every completed run saves files inside the `output/[YYYY-MM-DD]` folder:
* **The Rendered Video**: A high-resolution `.mp4` file ready to be shared.
* **Metadata JSON**: A matching `_metadata.json` containing the exact title, description, and list of viral hashtags generated by Gemini, making manual copy-pasting incredibly easy.
