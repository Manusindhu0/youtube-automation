"""
Video Creator Module (v2 — Premium Quality)
Assembles final video from stock video clips, processed audio, subtitles, and ducked music.
Supports both video clip and image inputs with smart fallback.
"""

import logging
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance

# Pillow 12+ removed ANTIALIAS (renamed to LANCZOS). MoviePy still uses the old name.
if not hasattr(Image, 'ANTIALIAS'):
    Image.ANTIALIAS = Image.LANCZOS

from moviepy.editor import (
    AudioFileClip,
    CompositeAudioClip,
    CompositeVideoClip,
    ImageClip,
    VideoClip,
    VideoFileClip,
    concatenate_audioclips,
    concatenate_videoclips,
)

logger = logging.getLogger(__name__)


def create_video(
    audio_path: str,
    output_path: str,
    subtitle_data: dict,
    music_path: str,
    niche: str = "motivation",
    video_paths: list = None,
    image_paths: list = None,
) -> str:
    """
    Assemble the final premium video.

    Args:
        audio_path: Path to voiceover .mp3
        output_path: Where to save the final .mp4
        subtitle_data: Subtitle segments and styling
        music_path: Path to background music
        niche: Content niche for color grading
        video_paths: List of stock video clip paths (preferred)
        image_paths: List of image paths (fallback)

    Returns:
        Path to the final video file
    """
    import config

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    logger.info("Starting premium video assembly...")

    video_paths = video_paths or []
    image_paths = image_paths or []

    # Step 1: Process voiceover audio (bass boost, reverb, compression)
    processed_audio_path = audio_path
    if getattr(config, "AUDIO_PROCESSING", False):
        try:
            from modules.audio_processor import process_voiceover
            processed_path = str(output_path.parent / "processed_vo.wav")
            processed_audio_path = process_voiceover(audio_path, processed_path)
            logger.info("  Voiceover processed (bass boost + reverb + compression)")
        except Exception as e:
            logger.warning(f"  Audio processing failed ({e}), using raw voiceover")
            processed_audio_path = audio_path

    # Step 2: Load voiceover
    voiceover = AudioFileClip(processed_audio_path)
    total_duration = voiceover.duration
    logger.info(f"  Voiceover duration: {total_duration:.1f}s")

    # Step 3: Create visual track (prefer video clips, fall back to images)
    scene_clips = None

    if video_paths:
        scene_clips = _create_video_slideshow(
            video_paths, total_duration, config.VIDEO_WIDTH, config.VIDEO_HEIGHT, niche
        )
        # Check if video slideshow actually worked (not just a single black frame)
        if len(scene_clips) == 1 and not video_paths:
            scene_clips = None  # Force fallback
            logger.warning("  Video slideshow produced empty result, falling back to images")
        else:
            logger.info(f"  Created {len(scene_clips)} video clip scenes")

    if scene_clips is None and image_paths:
        scene_clips = _create_image_slideshow(
            image_paths, total_duration, config.VIDEO_WIDTH, config.VIDEO_HEIGHT, niche
        )
        logger.info(f"  Created {len(scene_clips)} image scenes (fallback)")

    if scene_clips is None:
        # Last resort: gradient background
        logger.warning("  No visuals available, using gradient background")
        fb_path = _create_fallback_image(niche, str(output_path.parent / "fallback.jpg"))
        scene_clips = _create_image_slideshow(
            [fb_path], total_duration, config.VIDEO_WIDTH, config.VIDEO_HEIGHT, niche
        )

    # Step 4: Gradient overlay for subtitle readability
    gradient_clip = _create_gradient_overlay(
        config.VIDEO_WIDTH, config.VIDEO_HEIGHT, total_duration
    )

    # Step 5: Subtitle layer
    subtitle_clip = _create_subtitle_layer(
        subtitle_data, total_duration, config.VIDEO_WIDTH, config.VIDEO_HEIGHT
    )
    logger.info("  Subtitle layer created")

    # Step 6: Background music with intelligent ducking
    try:
        if getattr(config, "MUSIC_DUCKING", False):
            from modules.audio_processor import duck_music
            ducked_path = str(output_path.parent / "ducked_music.wav")
            ducked_music_path = duck_music(
                voiceover_path=processed_audio_path,
                music_path=music_path,
                output_path=ducked_path,
                speech_vol=getattr(config, "MUSIC_DUCK_SPEECH", 0.08),
                silence_vol=getattr(config, "MUSIC_DUCK_SILENCE", 0.22),
            )
            bg_music = AudioFileClip(ducked_music_path)
            # duck_music already loops/trims to match voiceover duration
            if bg_music.duration > total_duration:
                bg_music = bg_music.subclip(0, total_duration)
            logger.info("  Music ducked (smart volume adjustment)")
        else:
            raise Exception("Ducking disabled")

    except Exception as duck_err:
        # Fallback: simple volume adjustment
        try:
            bg_music = AudioFileClip(music_path)
            if bg_music.duration < total_duration:
                loops = int(np.ceil(total_duration / bg_music.duration))
                bg_music = concatenate_audioclips([bg_music] * loops)
            bg_music = bg_music.subclip(0, total_duration)
            bg_music = bg_music.volumex(config.MUSIC_VOLUME)
            logger.info(f"  Music loaded (simple volume: {config.MUSIC_VOLUME})")
        except Exception as e:
            logger.warning(f"  Music loading failed ({e}), voiceover only")
            bg_music = None

    # Combine audio layers
    if bg_music:
        final_audio = CompositeAudioClip([voiceover, bg_music])
    else:
        final_audio = voiceover
    logger.info("  Audio layers combined")

    # Step 7: Composite all video layers
    video_layers = scene_clips + [gradient_clip, subtitle_clip]
    final_video = CompositeVideoClip(video_layers, size=(config.VIDEO_WIDTH, config.VIDEO_HEIGHT))
    final_video = final_video.set_duration(total_duration)
    final_video = final_video.set_audio(final_audio)

    logger.info(f"  Exporting to {output_path}...")
    final_video.write_videofile(
        str(output_path),
        fps=config.VIDEO_FPS,
        codec="libx264",
        audio_codec="aac",
        bitrate="8000k",
        preset="ultrafast",  # Fastest possible CPU encode
        threads=8,           # Maximize multi-core usage (perfect for gaming laptop CPUs)
        logger=None,
    )

    # Cleanup
    voiceover.close()
    final_video.close()
    try:
        if bg_music:
            bg_music.close()
    except Exception:
        pass

    # Clean up temp audio files
    for temp_file in [
        output_path.parent / "processed_vo.wav",
        output_path.parent / "ducked_music.wav",
    ]:
        try:
            if temp_file.exists():
                temp_file.unlink()
        except Exception:
            pass

    logger.info(f"  Video saved: {output_path}")
    return str(output_path)


# ═══════════════════════════════════════════
#  VIDEO CLIP SLIDESHOW (Primary)
# ═══════════════════════════════════════════

def _create_video_slideshow(
    video_paths: list, duration: float, width: int, height: int, niche: str
) -> list:
    """
    Create a slideshow from stock video clips with crossfade transitions.
    Uses each clip's NATURAL duration (capped at 5s) to avoid ugly looping.
    If we have enough clips, each plays once. If not, we cycle through
    the pool but never repeat the same clip back-to-back.
    """
    import config

    niche_config = config.NICHES.get(niche, {})
    color_grade = niche_config.get("color_grade", {})

    # De-duplicate paths (in case the same file was listed multiple times)
    unique_paths = list(dict.fromkeys(video_paths))
    if not unique_paths:
        return [ImageClip(np.zeros((height, width, 3), dtype=np.uint8)).set_duration(duration)]

    # Cap each individual clip to this many seconds so we get fast-paced cuts
    MAX_CLIP_SECONDS = 5.0
    MIN_CLIP_SECONDS = 2.0
    crossfade = 0.4

    # --- Phase 1: probe the natural duration of every unique file ----------
    clip_pool = []  # list of (path, usable_duration)
    for vpath in unique_paths:
        try:
            probe = VideoFileClip(vpath)
            natural_dur = probe.duration
            probe.close()
            usable = min(natural_dur, MAX_CLIP_SECONDS)
            if usable >= MIN_CLIP_SECONDS:
                clip_pool.append((vpath, usable))
        except Exception as e:
            logger.warning(f"Skipping bad clip {vpath}: {e}")

    if not clip_pool:
        return [ImageClip(np.zeros((height, width, 3), dtype=np.uint8)).set_duration(duration)]

    # Shuffle for variety (don't always show clips in download order)
    random.shuffle(clip_pool)

    # --- Phase 2: build ordered sequence to fill `duration` ----------------
    sequence = []  # (path, clip_duration)
    filled = 0.0
    pool_idx = 0

    while filled < duration:
        path, clip_dur = clip_pool[pool_idx % len(clip_pool)]

        # If this would be the same file as the previous clip, skip ahead
        if sequence and sequence[-1][0] == path and len(clip_pool) > 1:
            pool_idx += 1
            path, clip_dur = clip_pool[pool_idx % len(clip_pool)]

        remaining = duration - filled
        use_dur = min(clip_dur, remaining + 0.5)  # allow tiny overshoot for clean cuts
        if use_dur < MIN_CLIP_SECONDS and filled > 0:
            break  # don't add a micro-clip at the end
        sequence.append((path, use_dur))
        filled += use_dur
        pool_idx += 1

    logger.info(f"  Video sequence: {len(sequence)} scenes from {len(clip_pool)} unique clips for {duration:.1f}s")

    # --- Phase 3: build MoviePy clips --------------------------------------
    clips = []
    current_time = 0.0

    for i, (vpath, scene_dur) in enumerate(sequence):
        try:
            clip = VideoFileClip(vpath, audio=False)

            # Use a random starting offset for variety if clip is longer than needed
            max_start = max(0, clip.duration - scene_dur)
            start_offset = random.uniform(0, max_start) if max_start > 1 else 0
            clip = clip.subclip(start_offset, start_offset + min(scene_dur, clip.duration - start_offset))

            # Resize to fill the portrait frame (cover mode)
            clip = _resize_clip_to_fill(clip, width, height)

            # Apply color grading
            if color_grade:
                clip = _apply_color_grade_to_clip(clip, color_grade)

            clip = clip.set_start(current_time)

            if i > 0 and crossfade > 0:
                clip = clip.crossfadein(crossfade)

            clips.append(clip)
            current_time += clip.duration

        except Exception as e:
            logger.warning(f"Failed to process video clip {vpath}: {e}")

    if not clips:
        black = ImageClip(np.zeros((height, width, 3), dtype=np.uint8))
        return [black.set_duration(duration)]

    return clips


def _resize_clip_to_fill(clip, target_w: int, target_h: int):
    """Resize a video clip to fill the target dimensions (cover mode, center crop)."""
    clip_w, clip_h = clip.size  # (width, height)

    clip_ratio = clip_w / clip_h
    target_ratio = target_w / target_h

    if clip_ratio > target_ratio:
        # Clip is wider — scale by height, crop width
        new_h = target_h
        new_w = int(new_h * clip_ratio)
    else:
        # Clip is taller — scale by width, crop height
        new_w = target_w
        new_h = int(new_w / clip_ratio)

    clip = clip.resize((new_w, new_h))

    # Center crop
    x_offset = (new_w - target_w) // 2
    y_offset = (new_h - target_h) // 2
    clip = clip.crop(
        x1=x_offset, y1=y_offset,
        x2=x_offset + target_w, y2=y_offset + target_h
    )

    return clip


def _apply_color_grade_to_clip(clip, color_grade: dict):
    """Apply color grading to a video clip."""
    brightness = color_grade.get("brightness", 1.0)
    contrast = color_grade.get("contrast", 1.0)

    if brightness == 1.0 and contrast == 1.0:
        return clip

    def grade_frame(get_frame, t):
        frame = get_frame(t)
        img = Image.fromarray(frame)

        if brightness != 1.0:
            img = ImageEnhance.Brightness(img).enhance(brightness)
        if contrast != 1.0:
            img = ImageEnhance.Contrast(img).enhance(contrast)

        return np.array(img)

    return clip.fl(grade_frame)


# ═══════════════════════════════════════════
#  IMAGE SLIDESHOW (Fallback)
# ═══════════════════════════════════════════

def _create_image_slideshow(
    image_paths: list, duration: float, width: int, height: int, niche: str
) -> list:
    """
    Create a slideshow from images with Ken Burns zoom effect and crossfade.
    Used as fallback when stock videos are not available.
    """
    import config

    niche_config = config.NICHES.get(niche, {})
    color_grade = niche_config.get("color_grade", {})

    num_images = len(image_paths)
    scene_duration = duration / num_images
    crossfade_duration = min(0.5, scene_duration * 0.15)

    clips = []

    for i, img_path in enumerate(image_paths):
        try:
            img = Image.open(img_path).convert("RGB")
            img = _resize_and_crop_image(img, width, height)
            img = _apply_color_grade_image(img, color_grade)

            img_array = np.array(img)

            start_time = i * scene_duration
            zoom_direction = 1 if i % 2 == 0 else -1

            def make_frame_fn(img_arr, zoom_dir):
                def make_frame(t):
                    progress = t / scene_duration if scene_duration > 0 else 0
                    if zoom_dir > 0:
                        zoom = 1.0 + 0.08 * progress
                    else:
                        zoom = 1.08 - 0.08 * progress

                    h, w = img_arr.shape[:2]
                    new_h, new_w = int(h / zoom), int(w / zoom)
                    y_start = (h - new_h) // 2
                    x_start = (w - new_w) // 2
                    cropped = img_arr[y_start:y_start + new_h, x_start:x_start + new_w]
                    pil_img = Image.fromarray(cropped)
                    pil_img = pil_img.resize((w, h), Image.LANCZOS)
                    return np.array(pil_img)

                return make_frame

            clip = VideoClip(make_frame_fn(img_array, zoom_direction), duration=scene_duration)
            clip = clip.set_start(start_time)

            if i > 0 and crossfade_duration > 0:
                clip = clip.crossfadein(crossfade_duration)

            clips.append(clip)

        except Exception as e:
            logger.warning(f"Failed to process image {img_path}: {e}")

    if not clips:
        black = ImageClip(np.zeros((height, width, 3), dtype=np.uint8))
        return [black.set_duration(duration)]

    return clips


def _resize_and_crop_image(img: Image.Image, target_w: int, target_h: int) -> Image.Image:
    """Resize and crop image to fill target dimensions (cover mode)."""
    target_w_padded = int(target_w * 1.15)
    target_h_padded = int(target_h * 1.15)

    img_ratio = img.width / img.height
    target_ratio = target_w_padded / target_h_padded

    if img_ratio > target_ratio:
        new_h = target_h_padded
        new_w = int(new_h * img_ratio)
    else:
        new_w = target_w_padded
        new_h = int(new_w / img_ratio)

    img = img.resize((new_w, new_h), Image.LANCZOS)

    left = (new_w - target_w_padded) // 2
    top = (new_h - target_h_padded) // 2
    img = img.crop((left, top, left + target_w_padded, top + target_h_padded))

    return img


def _apply_color_grade_image(img: Image.Image, color_grade: dict) -> Image.Image:
    """Apply niche-specific color grading to an image."""
    brightness = color_grade.get("brightness", 1.0)
    contrast = color_grade.get("contrast", 1.0)

    if brightness != 1.0:
        img = ImageEnhance.Brightness(img).enhance(brightness)
    if contrast != 1.0:
        img = ImageEnhance.Contrast(img).enhance(contrast)

    return img


# ═══════════════════════════════════════════
#  OVERLAY LAYERS
# ═══════════════════════════════════════════

def _create_gradient_overlay(width: int, height: int, duration: float) -> VideoClip:
    """
    Semi-transparent gradient at bottom for subtitle readability.
    """
    gradient_rgb = np.zeros((height, width, 3), dtype=np.uint8)
    gradient_mask = np.zeros((height, width), dtype=np.uint8)

    gradient_start = int(height * 0.50)  # Start higher for more coverage
    gradient_end = height

    for y in range(gradient_start, gradient_end):
        progress = (y - gradient_start) / (gradient_end - gradient_start)
        alpha = int(progress * 180)  # Slightly stronger than before
        gradient_mask[y, :] = alpha

    gradient_mask_float = gradient_mask.astype(np.float32) / 255.0

    clip = ImageClip(gradient_rgb).set_duration(duration)
    mask_clip = ImageClip(gradient_mask_float, ismask=True).set_duration(duration)
    clip = clip.set_mask(mask_clip)

    return clip


def _create_subtitle_layer(
    subtitle_data: dict, duration: float, width: int, height: int
) -> VideoClip:
    """Create subtitle video layer with TikTok-style pop animation."""
    from modules.subtitle_generator import render_subtitle_frame

    segments = subtitle_data.get("segments", [])
    highlight_color = subtitle_data.get("highlight_color", (255, 215, 0))
    text_color = subtitle_data.get("text_color", (255, 255, 255))
    font_size = subtitle_data.get("font_size", 72)
    outline_width = subtitle_data.get("outline_width", 5)
    y_position = subtitle_data.get("y_position", 1280)

    subtitle_height = 250  # Taller for bigger fonts

    def make_frame_rgb(t):
        current_segment = None
        for seg in segments:
            if seg["start"] <= t <= seg["end"] + 0.1:
                current_segment = seg
                break

        if current_segment is None:
            return np.zeros((height, width, 3), dtype=np.uint8)

        sub_frame = render_subtitle_frame(
            current_segment, t,
            width=width, height=subtitle_height,
            font_size=font_size, text_color=text_color,
            highlight_color=highlight_color, outline_width=outline_width,
        )

        full_frame = np.zeros((height, width, 4), dtype=np.uint8)
        y_start = min(y_position, height - subtitle_height)
        y_end = y_start + subtitle_height

        if sub_frame.shape[0] == subtitle_height and sub_frame.shape[1] == width:
            full_frame[y_start:y_end, :] = sub_frame

        return full_frame[:, :, :3]

    def make_mask_frame(t):
        current_segment = None
        for seg in segments:
            if seg["start"] <= t <= seg["end"] + 0.1:
                current_segment = seg
                break

        if current_segment is None:
            return np.zeros((height, width), dtype=np.uint8)

        sub_frame = render_subtitle_frame(
            current_segment, t,
            width=width, height=subtitle_height,
            font_size=font_size, text_color=text_color,
            highlight_color=highlight_color, outline_width=outline_width,
        )

        full_mask = np.zeros((height, width), dtype=np.uint8)
        y_start = min(y_position, height - subtitle_height)
        y_end = y_start + subtitle_height

        if sub_frame.shape[0] == subtitle_height and sub_frame.shape[1] == width:
            full_mask[y_start:y_end, :] = sub_frame[:, :, 3]

        return full_mask.astype(np.float32) / 255.0

    subtitle_clip = VideoClip(make_frame_rgb, duration=duration)
    mask_clip = VideoClip(make_mask_frame, duration=duration, ismask=True)
    subtitle_clip = subtitle_clip.set_mask(mask_clip)

    return subtitle_clip


def _create_fallback_image(niche: str, output_path: str) -> str:
    """Create a gradient background when no stock visuals available."""
    gradients = {
        "motivation": [(20, 20, 40), (40, 30, 80)],
        "horror": [(10, 10, 15), (30, 10, 10)],
        "trending": [(15, 25, 40), (20, 40, 60)],
    }

    colors = gradients.get(niche, [(20, 20, 30), (40, 40, 60)])
    c1, c2 = colors

    img = Image.new("RGB", (1080, 1920))
    draw = ImageDraw.Draw(img)

    for y in range(1920):
        progress = y / 1920
        r = int(c1[0] + (c2[0] - c1[0]) * progress)
        g = int(c1[1] + (c2[1] - c1[1]) * progress)
        b = int(c1[2] + (c2[2] - c1[2]) * progress)
        draw.line([(0, y), (1080, y)], fill=(r, g, b))

    img.save(output_path, quality=95)
    return output_path
