"""
╔══════════════════════════════════════════════════════════════╗
║                   🤖 AutoContentBot v1.0                     ║
║           Fully Automated Social Media Video Creator         ║
║                                                              ║
║   Generates viral short-form videos for YouTube Shorts &     ║
║   Instagram Reels — 100% automated from trend detection      ║
║   to final render.                                           ║
╚══════════════════════════════════════════════════════════════╝

Usage:
    python main.py              → Run interactively to select niche
    python main.py --auto       → Run fully automated (rotates through niches)
    python main.py --auto --count 1 --niche relationship
"""

import argparse
import json
import logging
import shutil
import sys
import time
from datetime import datetime
from pathlib import Path

# Add parent dir to path
sys.path.insert(0, str(Path(__file__).parent))

import config
from modules import trend_detector, script_generator, audio_generator, image_fetcher
from modules import subtitle_generator, music_manager, video_creator

# ═══════════════════════════════════════════
#  COLORFUL CONSOLE OUTPUT
# ═══════════════════════════════════════════
try:
    from colorama import init, Fore, Style
    init(autoreset=True)
except ImportError:
    # Fallback - no colors
    class Fore:
        RED = GREEN = YELLOW = CYAN = MAGENTA = WHITE = BLUE = ""
        LIGHTGREEN_EX = LIGHTYELLOW_EX = LIGHTCYAN_EX = LIGHTMAGENTA_EX = ""
    class Style:
        BRIGHT = DIM = RESET_ALL = ""


# ═══════════════════════════════════════════
#  LOGGING SETUP
# ═══════════════════════════════════════════
def setup_logging():
    """Configure logging to file and console."""
    config.LOGS_DIR.mkdir(parents=True, exist_ok=True)
    log_file = config.LOGS_DIR / f"bot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.FileHandler(log_file, encoding="utf-8"),
        ],
    )

    # Suppress noisy loggers
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("moviepy").setLevel(logging.WARNING)
    logging.getLogger("PIL").setLevel(logging.WARNING)

    return logging.getLogger("AutoContentBot")


# ═══════════════════════════════════════════
#  BANNER
# ═══════════════════════════════════════════
def print_banner():
    """Print the startup banner."""
    print()
    print(f"{Fore.CYAN}{Style.BRIGHT}╔══════════════════════════════════════════════════════════╗")
    print(f"║              🤖 AutoContentBot v1.0                      ║")
    print(f"║         Fully Automated Video Creator                    ║")
    print(f"╚══════════════════════════════════════════════════════════╝{Style.RESET_ALL}")
    print()


def print_step(step_num: int, total_steps: int, icon: str, message: str, status: str = ""):
    """Print a formatted step message."""
    status_icon = ""
    if status == "done":
        status_icon = f"{Fore.GREEN}✓{Style.RESET_ALL}"
    elif status == "fail":
        status_icon = f"{Fore.RED}✗{Style.RESET_ALL}"
    elif status == "skip":
        status_icon = f"{Fore.YELLOW}⊘{Style.RESET_ALL}"

    print(f"  {Fore.WHITE}[{step_num}/{total_steps}]{Style.RESET_ALL} {icon} {message} {status_icon}")


# ═══════════════════════════════════════════
#  VALIDATION
# ═══════════════════════════════════════════
def validate_config():
    """Validate required configuration."""
    errors = []

    if not config.GEMINI_API_KEY:
        errors.append("GEMINI_API_KEY not set in .env file")
    if not config.PEXELS_API_KEY:
        errors.append("PEXELS_API_KEY not set in .env file")

    if errors:
        print(f"\n{Fore.RED}{Style.BRIGHT}❌ Configuration Errors:{Style.RESET_ALL}")
        for err in errors:
            print(f"   • {err}")
        print(f"\n   Edit the {Fore.YELLOW}.env{Style.RESET_ALL} file and add your API keys.\n")
        sys.exit(1)

    # Check font availability
    font_found = False
    for path in [config.SUBTITLE_FONT_PATH, config.SUBTITLE_FONT_FALLBACK]:
        if Path(path).exists():
            font_found = True
            break
    if not font_found:
        print(f"  {Fore.YELLOW}⚠ No custom subtitle font found, using system default{Style.RESET_ALL}")


# ═══════════════════════════════════════════
#  SINGLE VIDEO PIPELINE
# ═══════════════════════════════════════════
def generate_single_video(
    niche: str, video_number: int, total_videos: int, used_topics: list, logger
) -> dict:
    """
    Generate a single video end-to-end.

    Returns:
        Dict with video info or None if failed
    """
    niche_colors = {
        "motivation": Fore.LIGHTYELLOW_EX,
        "horror": Fore.RED,
        "trending": Fore.LIGHTCYAN_EX,
    }
    niche_icons = {
        "motivation": "💪",
        "horror": "👻",
        "trending": "📈",
    }

    nc = niche_colors.get(niche, Fore.WHITE)
    ni = niche_icons.get(niche, "🎬")

    print(f"\n{Fore.WHITE}{Style.BRIGHT}{'━' * 58}{Style.RESET_ALL}")
    print(f"  {ni} {nc}{Style.BRIGHT}Video {video_number}/{total_videos}{Style.RESET_ALL} │ Niche: {nc}{niche.upper()}{Style.RESET_ALL}")
    print(f"{Fore.WHITE}{'━' * 58}{Style.RESET_ALL}")

    # Setup temp directory for this video
    today = datetime.now().strftime("%Y-%m-%d")
    temp_dir = config.TEMP_DIR / f"video_{video_number}"
    output_dir = config.OUTPUT_DIR / today
    output_dir.mkdir(parents=True, exist_ok=True)

    niche_config = config.NICHES.get(niche, {})
    total_steps = 7

    try:
        # ──────────────────────────────────────
        #  STEP 1: Detect Trending Topic
        # ──────────────────────────────────────
        print_step(1, total_steps, "🔍", "Detecting trending topic...", "")
        topic_data = trend_detector.get_trending_topic(niche, used_topics)
        used_topics.append(topic_data["topic"])

        topic_display = topic_data["topic"][:60]
        source = topic_data.get("source", "Unknown")
        print_step(1, total_steps, "🔍", f"Topic: {Fore.WHITE}{topic_display}{Style.RESET_ALL} ({Fore.WHITE}{source}{Style.RESET_ALL})", "done")

        # ──────────────────────────────────────
        #  STEP 2: Generate Script with AI
        # ──────────────────────────────────────
        print_step(2, total_steps, "📝", "Generating script with AI...", "")
        script = script_generator.generate_script(topic_data, niche)

        word_count = len(script["full_script"].split())
        print_step(2, total_steps, "📝", f"Script ready ({word_count} words)", "done")

        # ──────────────────────────────────────
        #  STEP 3: Create Voiceover Audio
        # ──────────────────────────────────────
        print_step(3, total_steps, "🎙️", "Creating voiceover...", "")
        audio_path = str(temp_dir / "voiceover.mp3")
        voice = niche_config.get("voice", "en-US-GuyNeural")

        word_timestamps = audio_generator.generate_audio_sync(
            script["full_script"], voice, audio_path,
            rate=config.TTS_RATE, volume=config.TTS_VOLUME
        )

        audio_duration = audio_generator.get_audio_duration(audio_path)
        print_step(3, total_steps, "🎙️", f"Voiceover created ({audio_duration:.0f}s)", "done")

        # ──────────────────────────────────────
        #  STEP 4: Fetch Stock Visuals (Videos + Images)
        # ──────────────────────────────────────
        print_step(4, total_steps, "🎥", "Fetching stock video clips...", "")
        visuals_dir = str(temp_dir / "visuals")

        visual_queries = script.get("visual_queries", script.get("image_queries", ["dramatic cinematic landscape"]))

        # Try to get stock video clips using Smart Fetcher (Pixabay, Giphy, Youtube, Pexels)
        video_clip_paths = []
        try:
            video_clip_paths = image_fetcher.fetch_smart_videos(niche, visual_queries, visuals_dir, count=15)
        except Exception as vid_err:
            logger.warning(f"Smart Video fetch failed: {vid_err}")

        # Fallback to images if not enough video clips
        image_paths = []
        if len(video_clip_paths) < 3:
            images_dir = str(temp_dir / "images")
            image_paths = image_fetcher.fetch_images(visual_queries, images_dir, images_per_query=1)
            while len(image_paths) < 3:
                extra = image_fetcher.fetch_images(
                    ["dramatic sunset cinematic", "dark moody atmosphere", "person silhouette dramatic"],
                    images_dir, images_per_query=1
                )
                image_paths.extend(extra)
                if len(image_paths) >= 3:
                    break

        if video_clip_paths:
            print_step(4, total_steps, "🎥", f"Fetched {len(video_clip_paths)} video clips", "done")
        else:
            print_step(4, total_steps, "🖼️", f"Fetched {len(image_paths)} images (fallback)", "done")

        # ──────────────────────────────────────
        #  STEP 5: Generate Background Music
        # ──────────────────────────────────────
        print_step(5, total_steps, "🎵", "Generating background music...", "")
        music_dir = str(temp_dir / "music")
        music_path = music_manager.get_music(niche, audio_duration, music_dir)
        print_step(5, total_steps, "🎵", "Music ready", "done")

        # ──────────────────────────────────────
        #  STEP 6: Create Subtitles
        # ──────────────────────────────────────
        print_step(6, total_steps, "💬", "Creating animated subtitles...", "")
        sub_data = subtitle_generator.create_subtitle_data(word_timestamps, niche)
        num_segments = len(sub_data.get("segments", []))
        print_step(6, total_steps, "💬", f"Subtitles ready ({num_segments} segments)", "done")

        # ──────────────────────────────────────
        #  STEP 7: Assemble Final Video
        # ──────────────────────────────────────
        print_step(7, total_steps, "🎬", "Assembling video (this takes a minute)...", "")

        # Create output filename
        safe_niche = niche.replace(" ", "_")
        filename = f"video_{video_number:03d}_{safe_niche}.mp4"
        output_path = str(output_dir / filename)

        video_creator.create_video(
            audio_path=audio_path,
            output_path=output_path,
            subtitle_data=sub_data,
            music_path=music_path,
            niche=niche,
            video_paths=video_clip_paths,
            image_paths=image_paths,
        )
        print_step(7, total_steps, "🎬", f"Video assembled!", "done")

        # ──────────────────────────────────────
        #  Save Metadata
        # ──────────────────────────────────────
        metadata = {
            "title": script.get("title", ""),
            "description": script.get("description", ""),
            "hashtags": script.get("hashtags", []),
            "niche": niche,
            "topic": topic_data["topic"],
            "topic_source": topic_data.get("source", ""),
            "duration": audio_duration,
            "word_count": word_count,
            "generated_at": datetime.now().isoformat(),
            "video_file": filename,
        }

        meta_path = output_dir / f"video_{video_number:03d}_{safe_niche}_metadata.json"
        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump(metadata, f, indent=2, ensure_ascii=False)

        # Success output
        print(f"\n  {Fore.GREEN}{Style.BRIGHT}✅ SAVED:{Style.RESET_ALL} {Fore.WHITE}{output_path}{Style.RESET_ALL}")
        print(f"  {Fore.GREEN}📋 Title:{Style.RESET_ALL} {script.get('title', 'N/A')}")
        print(f"  {Fore.GREEN}⏱️  Duration:{Style.RESET_ALL} {audio_duration:.0f}s")
        print(f"  {Fore.GREEN}#️⃣  Hashtags:{Style.RESET_ALL} {' '.join('#' + h for h in script.get('hashtags', [])[:5])}")

        # ──────────────────────────────────────
        #  STEP 8: Upload to Platforms
        # ──────────────────────────────────────
        upload_results = {}

        # YouTube Upload
        if config.UPLOAD_YOUTUBE:
            print(f"\n  {Fore.RED}▶{Style.RESET_ALL} Uploading to YouTube...")
            try:
                from modules import youtube_uploader
                yt_result = youtube_uploader.upload_video(
                    video_path=output_path,
                    title=script.get("title", "Untitled"),
                    description=script.get("description", ""),
                    hashtags=script.get("hashtags", []),
                    privacy="public",
                )
                upload_results["youtube"] = yt_result
                if yt_result["status"] == "uploaded":
                    print(f"  {Fore.GREEN}✅ YouTube:{Style.RESET_ALL} {yt_result['url']}")
                else:
                    print(f"  {Fore.YELLOW}⚠ YouTube:{Style.RESET_ALL} {yt_result['status'][:60]}")
            except Exception as yt_err:
                logger.error(f"YouTube upload error: {yt_err}")
                print(f"  {Fore.RED}❌ YouTube failed:{Style.RESET_ALL} {str(yt_err)[:60]}")

        # Instagram Upload
        if config.UPLOAD_INSTAGRAM:
            print(f"\n  {Fore.MAGENTA}📷{Style.RESET_ALL} Uploading to Instagram...")
            try:
                from modules import instagram_uploader
                ig_caption = f"{script.get('title', '')}\n\n{script.get('description', '')}"
                ig_result = instagram_uploader.upload_reel(
                    video_path=output_path,
                    caption=ig_caption,
                    hashtags=script.get("hashtags", []),
                )
                upload_results["instagram"] = ig_result
                if ig_result["status"] == "uploaded":
                    print(f"  {Fore.GREEN}✅ Instagram:{Style.RESET_ALL} {ig_result['url']}")
                else:
                    print(f"  {Fore.YELLOW}⚠ Instagram:{Style.RESET_ALL} {ig_result['status'][:60]}")
            except Exception as ig_err:
                logger.error(f"Instagram upload error: {ig_err}")
                print(f"  {Fore.RED}❌ Instagram failed:{Style.RESET_ALL} {str(ig_err)[:60]}")

        # Save upload results to metadata
        if upload_results:
            metadata["uploads"] = upload_results
            with open(meta_path, "w", encoding="utf-8") as f:
                json.dump(metadata, f, indent=2, ensure_ascii=False)

        return metadata

    except Exception as e:
        logger.error(f"Failed to generate video {video_number} ({niche}): {e}", exc_info=True)
        print(f"\n  {Fore.RED}{Style.BRIGHT}❌ FAILED:{Style.RESET_ALL} {str(e)[:80]}")
        print(f"  {Fore.YELLOW}Check logs for details.{Style.RESET_ALL}")
        return None

    finally:
        # Cleanup temp files
        try:
            if temp_dir.exists():
                shutil.rmtree(temp_dir, ignore_errors=True)
        except Exception:
            pass


# ═══════════════════════════════════════════
#  MAIN PIPELINE
# ═══════════════════════════════════════════
def main():
    """Run the full video generation pipeline."""
    parser = argparse.ArgumentParser(description="AutoContentBot - Automated Video Creator")
    parser.add_argument("--auto", action="store_true", 
                        help="Run in fully automated batch mode without prompts")
    parser.add_argument("--count", type=int, default=1,
                        help="Number of videos to generate in auto mode")
    parser.add_argument("--niche", type=str, choices=["motivation", "facts", "funny", "relationship"],
                        help="Generate video(s) for a specific niche")
    args = parser.parse_args()

    # Setup
    logger = setup_logging()
    print_banner()
    validate_config()

    niches_to_run = []
    
    # Interactive Mode
    if not args.auto:
        print(f"  {Fore.CYAN}{Style.BRIGHT}Select a Niche to Generate:{Style.RESET_ALL}")
        print("  1. Motivation")
        print("  2. Facts (Mind-Blowing)")
        print("  3. Funny (Comedy)")
        print("  4. Relationship & Dating (Doodle Art)")
        print("  5. Run All Sequentially")
        
        while True:
            try:
                choice = int(input(f"\n  {Fore.YELLOW}Enter choice (1-5): {Style.RESET_ALL}"))
                if 1 <= choice <= 5:
                    break
                print(f"  {Fore.RED}Invalid choice. Please enter 1-5.{Style.RESET_ALL}")
            except ValueError:
                print(f"  {Fore.RED}Please enter a number.{Style.RESET_ALL}")
                
        niche_map = {1: "motivation", 2: "facts", 3: "funny", 4: "relationship"}
        if choice == 5:
            args.count = len(niche_map)
            niches_to_run = [niche_map[i] for i in range(1, 5)]
        else:
            args.count = 1
            niches_to_run = [niche_map[choice]]
            
        print(f"\n  {Fore.GREEN}Selected Niche:{Style.RESET_ALL} {niches_to_run[0].upper() if choice != 5 else 'ALL'}")
        input(f"  {Fore.WHITE}Press <ENTER> to begin generation...{Style.RESET_ALL}")
        print()
    else:
        # Automated Mode
        if args.niche:
            niches_to_run = [args.niche] * args.count
        else:
            # Rotate through configured niches
            for i in range(args.count):
                niches_to_run.append(config.NICHE_ROTATION[i % len(config.NICHE_ROTATION)])

    print(f"  {Fore.WHITE}{Style.BRIGHT}📅 Date:{Style.RESET_ALL} {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print(f"  {Fore.WHITE}{Style.BRIGHT}🎥 Videos:{Style.RESET_ALL} {args.count}")
    print(f"  {Fore.WHITE}{Style.BRIGHT}🎯 Niches:{Style.RESET_ALL} {', '.join(niches_to_run)}")
    print(f"  {Fore.WHITE}{Style.BRIGHT}📂 Output:{Style.RESET_ALL} {config.OUTPUT_DIR / datetime.now().strftime('%Y-%m-%d')}")

    # Generate videos
    start_time = time.time()
    used_topics = []
    results = []
    success_count = 0
    fail_count = 0

    for i, niche in enumerate(niches_to_run, 1):
        result = generate_single_video(niche, i, args.count, used_topics, logger)
        results.append(result)

        if result:
            success_count += 1
        else:
            fail_count += 1

        # Small delay between videos
        if i < len(niches_to_run):
            print(f"\n  {Fore.WHITE}{Style.DIM}Cooling down for 5 seconds...{Style.RESET_ALL}")
            time.sleep(5)

    # Final summary
    elapsed = time.time() - start_time
    minutes = int(elapsed // 60)
    seconds = int(elapsed % 60)

    print(f"\n\n{Fore.CYAN}{Style.BRIGHT}╔══════════════════════════════════════════════════════════╗")
    print(f"║                    📊 SUMMARY                            ║")
    print(f"╚══════════════════════════════════════════════════════════╝{Style.RESET_ALL}")
    print(f"  {Fore.GREEN}✅ Success:{Style.RESET_ALL} {success_count} videos")
    if fail_count > 0:
        print(f"  {Fore.RED}❌ Failed:{Style.RESET_ALL}  {fail_count} videos")
    print(f"  {Fore.WHITE}⏱️  Time:{Style.RESET_ALL}    {minutes}m {seconds}s")
    print(f"  {Fore.WHITE}📂 Output:{Style.RESET_ALL}  {config.OUTPUT_DIR / datetime.now().strftime('%Y-%m-%d')}")
    print()

    if success_count > 0:
        print(f"  {Fore.GREEN}{Style.BRIGHT}🚀 Your videos are ready to upload!{Style.RESET_ALL}")
        print(f"  {Fore.WHITE}Each video has a _metadata.json file with title,")
        print(f"  description, and hashtags ready to paste.{Style.RESET_ALL}")
    print()

    logger.info(f"Session complete: {success_count} success, {fail_count} failed, {minutes}m{seconds}s")


if __name__ == "__main__":
    main()
