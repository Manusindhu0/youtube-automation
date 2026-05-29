"""
Audio Generator Module (v2)
Text-to-Speech with two engines:
  - edge-tts (free, Microsoft Neural TTS) — default
  - ElevenLabs (paid, hyper-realistic) — optional toggle

Generates voiceover audio with word-level timestamps.
"""

import asyncio
import logging
from pathlib import Path

import edge_tts

logger = logging.getLogger(__name__)


async def generate_audio(text: str, voice: str, output_path: str, rate: str = "+5%", volume: str = "+0%") -> list:
    """
    Generate voiceover audio using the configured TTS engine.

    Args:
        text: The script text to convert to speech
        voice: The voice name (edge-tts voice or ElevenLabs voice ID)
        output_path: Where to save the audio file
        rate: Speech rate adjustment (edge-tts only)
        volume: Volume adjustment (edge-tts only)

    Returns:
        List of word timestamp dicts: [{"text": str, "start": float, "end": float}, ...]
    """
    import config

    engine = getattr(config, "TTS_ENGINE", "edge").lower()

    if engine == "elevenlabs" and getattr(config, "ELEVENLABS_API_KEY", ""):
        logger.info("Using ElevenLabs TTS engine")
        return await _generate_elevenlabs(text, output_path)
    else:
        logger.info("Using Edge TTS engine (free)")
        return await _generate_edge_tts(text, voice, output_path, rate, volume)


async def _generate_edge_tts(text: str, voice: str, output_path: str, rate: str, volume: str) -> list:
    """Generate audio using Microsoft Edge TTS (free) with retry + fallback."""
    import re
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Sanitize text: remove characters that can break Edge TTS
    text = re.sub(r'[^\w\s.,!?;:\'\"-]', '', text)
    text = re.sub(r'\s+', ' ', text).strip()

    if not text:
        raise ValueError("Script text is empty after sanitization")

    # Voices to try (primary → fallbacks)
    voices_to_try = [voice]
    fallback_voices = ["en-US-GuyNeural", "en-US-ChristopherNeural", "en-US-JennyNeural", "en-US-AriaNeural"]
    for fv in fallback_voices:
        if fv != voice and fv not in voices_to_try:
            voices_to_try.append(fv)

    last_error = None

    for current_voice in voices_to_try:
        for attempt in range(3):
            try:
                sentence_boundaries = []
                communicate = edge_tts.Communicate(text, current_voice, rate=rate, volume=volume)

                with open(output_path, "wb") as audio_file:
                    async for chunk in communicate.stream():
                        if chunk["type"] == "audio":
                            audio_file.write(chunk["data"])
                        elif chunk["type"] == "WordBoundary":
                            offset_seconds = chunk["offset"] / 10_000_000
                            duration_seconds = chunk["duration"] / 10_000_000
                            sentence_boundaries.append({
                                "text": chunk["text"],
                                "start": offset_seconds,
                                "end": offset_seconds + duration_seconds,
                                "duration": duration_seconds,
                                "type": "word",
                            })
                        elif chunk["type"] == "SentenceBoundary":
                            offset_seconds = chunk["offset"] / 10_000_000
                            duration_seconds = chunk["duration"] / 10_000_000
                            sentence_boundaries.append({
                                "text": chunk["text"],
                                "start": offset_seconds,
                                "end": offset_seconds + duration_seconds,
                                "duration": duration_seconds,
                                "type": "sentence",
                            })

                # Verify the file actually has audio data
                if output_path.exists() and output_path.stat().st_size > 1000:
                    word_timestamps = _estimate_word_timestamps(sentence_boundaries, text)
                    logger.info(f"Audio generated: {output_path} ({len(word_timestamps)} words) [voice={current_voice}]")
                    return word_timestamps
                else:
                    raise Exception("Audio file is empty or too small")

            except Exception as e:
                last_error = e
                wait_time = (attempt + 1) * 2
                logger.warning(f"Edge TTS attempt {attempt + 1}/3 failed (voice={current_voice}): {e}")
                if attempt < 2:
                    import asyncio as _aio
                    await _aio.sleep(wait_time)

        logger.warning(f"All 3 attempts failed for voice {current_voice}, trying next voice...")

    raise Exception(f"Edge TTS failed after trying all voices. Last error: {last_error}")


async def _generate_elevenlabs(text: str, output_path: str) -> list:
    """
    Generate audio using ElevenLabs API (paid, premium quality).
    Returns estimated word timestamps (ElevenLabs doesn't provide real-time word boundaries
    in its standard API, so we estimate from the audio duration).
    """
    import config

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        import requests

        api_key = config.ELEVENLABS_API_KEY
        voice_id = getattr(config, "ELEVENLABS_VOICE_ID", "pNInz6obpgDQGcFmaJgB")

        logger.info(f"ElevenLabs: voice_id={voice_id}, api_key=...{api_key[-4:]}")
        print(f"    🎤 ElevenLabs voice: {voice_id}")

        url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
        headers = {
            "Accept": "audio/mpeg",
            "Content-Type": "application/json",
            "xi-api-key": api_key,
        }
        data = {
            "text": text,
            "model_id": "eleven_multilingual_v2",
            "voice_settings": {
                "stability": 0.5,
                "similarity_boost": 0.75,
                "style": 0.3,
                "use_speaker_boost": True,
            },
        }

        response = requests.post(url, json=data, headers=headers, timeout=120)
        response.raise_for_status()

        with open(output_path, "wb") as f:
            f.write(response.content)

        file_size_kb = output_path.stat().st_size / 1024
        logger.info(f"ElevenLabs audio generated: {output_path} ({file_size_kb:.0f}KB)")
        print(f"    ✅ ElevenLabs: {file_size_kb:.0f}KB audio generated")

        # Since ElevenLabs doesn't return word timestamps, estimate them
        duration = get_audio_duration(str(output_path))
        word_timestamps = _estimate_from_text_and_duration(text, duration)

        return word_timestamps

    except ImportError:
        logger.error("requests library needed for ElevenLabs. Falling back to Edge TTS.")
        print(f"    ⚠️  ElevenLabs failed: 'requests' not installed. Using Edge TTS.")
        return await _generate_edge_tts(text, "en-US-GuyNeural", str(output_path), "+5%", "+0%")
    except Exception as e:
        err_msg = str(e)
        logger.error(f"ElevenLabs API error: {e}. Falling back to Edge TTS.")
        if "unusual_activity" in err_msg.lower() or "detected_unusual" in err_msg.lower():
            print(f"    ⚠️  ElevenLabs: Free tier blocked (unusual activity). Using Edge TTS.")
            print(f"    💡 Fix: Upgrade to ElevenLabs paid plan, or set TTS_ENGINE=edge in .env")
        elif "401" in err_msg:
            print(f"    ⚠️  ElevenLabs: Auth failed (check API key). Using Edge TTS.")
        else:
            print(f"    ⚠️  ElevenLabs error: {err_msg[:60]}. Using Edge TTS.")
        return await _generate_edge_tts(text, "en-US-GuyNeural", str(output_path), "+5%", "+0%")


def _estimate_word_timestamps(boundaries: list, original_text: str) -> list:
    """
    Estimate word-level timestamps from sentence/word boundaries.
    """
    word_timestamps = []

    if not boundaries:
        return _estimate_from_text_and_duration(original_text, None)

    # Check if we have word-level data
    if boundaries[0].get("type") == "word":
        return [{
            "text": b["text"],
            "start": b["start"],
            "end": b["end"],
            "duration": b["duration"],
        } for b in boundaries]

    # Sentence-level: split each sentence into words with proportional timing
    for boundary in boundaries:
        sentence_text = boundary["text"]
        sentence_start = boundary["start"]
        sentence_duration = boundary["duration"]
        
        words = sentence_text.split()
        if not words:
            continue

        total_chars = sum(len(w) for w in words)
        if total_chars == 0:
            total_chars = 1

        current_time = sentence_start
        for word in words:
            word_proportion = len(word) / total_chars
            word_duration = sentence_duration * word_proportion

            word_timestamps.append({
                "text": word,
                "start": current_time,
                "end": current_time + word_duration,
                "duration": word_duration,
            })
            current_time += word_duration

    return word_timestamps


def _estimate_from_text_and_duration(text: str, duration: float = None) -> list:
    """Estimate word timestamps from text and total duration."""
    words = text.split()
    if not words:
        return []

    if duration is None:
        duration = len(words) * 0.4  # ~150 WPM

    word_duration = duration / len(words)
    timestamps = []

    for i, word in enumerate(words):
        timestamps.append({
            "text": word,
            "start": i * word_duration,
            "end": (i + 1) * word_duration,
            "duration": word_duration,
        })

    return timestamps


def generate_audio_sync(text: str, voice: str, output_path: str, rate: str = "+5%", volume: str = "+0%") -> list:
    """Synchronous wrapper for generate_audio."""
    return asyncio.run(generate_audio(text, voice, output_path, rate, volume))


def get_audio_duration(audio_path: str) -> float:
    """Get the duration of an audio file in seconds."""
    try:
        from moviepy.editor import AudioFileClip
        clip = AudioFileClip(audio_path)
        duration = clip.duration
        clip.close()
        return duration
    except Exception as e:
        logger.error(f"Error getting audio duration: {e}")
        return 45.0


def list_available_voices(language: str = "en") -> list:
    """List available TTS voices for a language."""

    async def _list():
        voices = await edge_tts.list_voices()
        return [v for v in voices if v["Locale"].startswith(language)]

    return asyncio.run(_list())
