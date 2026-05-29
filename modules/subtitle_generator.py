"""
Subtitle Generator Module (v2 — TikTok Style)
Creates word-by-word "popping" karaoke-style subtitle overlays.
1-2 words at a time, centered on screen, with scale animation and drop shadow.
"""

import logging
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

logger = logging.getLogger(__name__)


def get_font(size: int = 72):
    """Load the Montserrat Black subtitle font with fallbacks."""
    import config

    font_paths = [
        config.SUBTITLE_FONT_PATH,
        config.SUBTITLE_FONT_FALLBACK,
        getattr(config, "SUBTITLE_FONT_FALLBACK_2", "C:/Windows/Fonts/impact.ttf"),
        "C:/Windows/Fonts/impact.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/arial.ttf",
    ]

    for path in font_paths:
        try:
            return ImageFont.truetype(path, size)
        except (OSError, IOError):
            continue

    logger.warning("No TTF font found, using default")
    return ImageFont.load_default()


def create_subtitle_segments(word_timestamps: list, words_per_group: int = 2) -> list:
    """
    Group word timestamps into subtitle segments.
    For TikTok style, we use 1-2 words per group for maximum impact.
    """
    if not word_timestamps:
        return []

    segments = []
    i = 0

    while i < len(word_timestamps):
        group = word_timestamps[i:i + words_per_group]

        segment = {
            "words": group,
            "start": group[0]["start"],
            "end": group[-1]["end"],
            "text": " ".join(w["text"] for w in group),
        }

        segments.append(segment)
        i += words_per_group

    logger.info(f"Created {len(segments)} subtitle segments from {len(word_timestamps)} words")
    return segments


def render_subtitle_frame(
    segment: dict,
    current_time: float,
    width: int = 1080,
    height: int = 200,
    font_size: int = 72,
    text_color: tuple = (255, 255, 255),
    highlight_color: tuple = (255, 215, 0),
    outline_width: int = 5,
) -> np.ndarray:
    """
    Render a TikTok-style subtitle frame with pop animation.

    Features:
      - 1-2 words centered on screen
      - Active word in highlight color, scaled up with pop effect
      - Thick black outline for readability
      - Drop shadow for depth
      - Smooth pop-in animation
    """
    import config

    pop_scale = getattr(config, "SUBTITLE_POP_SCALE", 1.18)
    pop_duration = getattr(config, "SUBTITLE_POP_DURATION", 0.12)
    shadow_offset = getattr(config, "SUBTITLE_SHADOW_OFFSET", 4)

    # Create transparent canvas
    img = Image.new('RGBA', (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    words = segment["words"]
    if not words:
        return np.array(img)

    # Find active word
    active_word_idx = -1
    for idx, word in enumerate(words):
        if word["start"] <= current_time <= word["end"]:
            active_word_idx = idx
            break

    # If between words, highlight the most recent
    if active_word_idx == -1:
        for idx, word in enumerate(words):
            if word["end"] <= current_time:
                active_word_idx = idx

    # If before any word starts, highlight first
    if active_word_idx == -1 and len(words) > 0:
        if current_time < words[0]["start"]:
            active_word_idx = 0

    # Calculate pop animation progress for active word
    pop_progress = 1.0  # 1.0 = fully settled, 0.0 = just appeared
    if active_word_idx >= 0:
        word_start = words[active_word_idx]["start"]
        elapsed = current_time - word_start
        if elapsed < pop_duration:
            pop_progress = elapsed / pop_duration
        else:
            pop_progress = 1.0

    # Calculate current scale based on pop progress (ease-out)
    ease_out = 1 - (1 - pop_progress) ** 3  # Cubic ease-out
    current_scale = pop_scale - (pop_scale - 1.0) * ease_out  # Starts big, shrinks to 1.0

    # Prepare fonts
    base_font = get_font(font_size)
    active_font_size = int(font_size * current_scale)
    active_font = get_font(active_font_size)

    # Calculate total text width for centering
    word_widths = []
    word_heights = []
    for idx, word in enumerate(words):
        is_active = (idx == active_word_idx)
        used_font = active_font if is_active else base_font
        try:
            bbox = used_font.getbbox(word["text"])
            w = bbox[2] - bbox[0]
            h = bbox[3] - bbox[1]
        except AttributeError:
            w = len(word["text"]) * (font_size * 0.6)
            h = font_size
        word_widths.append(w)
        word_heights.append(h)

    # Space between words
    try:
        space_w = base_font.getbbox("  ")[2]
    except (AttributeError, IndexError):
        space_w = font_size * 0.4

    total_width = sum(word_widths) + space_w * (len(words) - 1)
    max_height = max(word_heights) if word_heights else font_size

    # Center position
    x_start = (width - total_width) // 2
    y_center = height // 2

    # ── Draw each word ──
    current_x = int(x_start)

    for idx, word in enumerate(words):
        word_text = word["text"]
        is_active = (idx == active_word_idx)
        used_font = active_font if is_active else base_font
        color = highlight_color if is_active else text_color
        w = word_widths[idx]
        h = word_heights[idx]

        y_pos = int(y_center - h // 2)

        # 1. Drop shadow (dark, offset, slightly blurred look)
        shadow_color = (0, 0, 0, 120)
        for sx in range(shadow_offset - 1, shadow_offset + 2):
            for sy in range(shadow_offset - 1, shadow_offset + 2):
                draw.text(
                    (current_x + sx, y_pos + sy),
                    word_text, font=used_font, fill=shadow_color,
                )

        # 2. Thick black outline
        outline_color = (0, 0, 0, 255)
        ow = outline_width + (1 if is_active else 0)
        for dx in range(-ow, ow + 1):
            for dy in range(-ow, ow + 1):
                if dx * dx + dy * dy <= ow * ow:
                    draw.text(
                        (current_x + dx, y_pos + dy),
                        word_text, font=used_font, fill=outline_color,
                    )

        # 3. Main text
        draw.text(
            (current_x, y_pos),
            word_text, font=used_font, fill=(*color, 255),
        )

        # 4. Glow effect for active word
        if is_active:
            glow_img = Image.new('RGBA', (width, height), (0, 0, 0, 0))
            glow_draw = ImageDraw.Draw(glow_img)
            glow_alpha = int(80 * ease_out)  # Glow fades in with pop
            glow_color = (*highlight_color, glow_alpha)
            for dx in range(-3, 4):
                for dy in range(-3, 4):
                    if dx * dx + dy * dy <= 9:
                        glow_draw.text(
                            (current_x + dx, y_pos + dy),
                            word_text, font=used_font, fill=glow_color,
                        )
            img = Image.alpha_composite(img, glow_img)
            draw = ImageDraw.Draw(img)

        current_x += int(w + space_w)

    return np.array(img)


def create_subtitle_data(word_timestamps: list, niche: str) -> dict:
    """
    Prepare all subtitle data for the video creator.
    """
    import config

    niche_config = config.NICHES.get(niche, {})
    words_per_group = config.SUBTITLE_WORDS_PER_GROUP

    segments = create_subtitle_segments(word_timestamps, words_per_group)

    return {
        "segments": segments,
        "highlight_color": niche_config.get("subtitle_highlight_color", (255, 215, 0)),
        "text_color": niche_config.get("subtitle_text_color", (255, 255, 255)),
        "font_size": config.SUBTITLE_FONT_SIZE,
        "outline_width": config.SUBTITLE_OUTLINE_WIDTH,
        "y_position": config.SUBTITLE_Y_POSITION,
    }
