"""
Audio Processor Module
Post-processes voiceover audio for premium quality and implements music ducking.
All processing done with numpy — zero external dependencies.
"""

import logging
import wave
import struct
from pathlib import Path

import numpy as np

logger = logging.getLogger(__name__)


def process_voiceover(input_path: str, output_path: str) -> str:
    """
    Apply premium audio polish to a voiceover recording.

    Processing chain:
      1. Normalize volume
      2. Bass boost (warmth)
      3. Subtle studio reverb
      4. Gentle compression (reduce dynamic range)
      5. Final normalize

    Args:
        input_path: Path to raw TTS .mp3/.wav
        output_path: Where to save processed .wav

    Returns:
        Path to the processed audio file
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Load audio using moviepy (handles mp3 + wav)
    try:
        from moviepy.editor import AudioFileClip
        clip = AudioFileClip(input_path)
        sample_rate = clip.fps
        audio_array = clip.to_soundarray()  # shape: (samples, channels)
        clip.close()
    except Exception as e:
        logger.warning(f"Could not load audio for processing: {e}")
        return input_path  # Return original if processing fails

    # Convert to mono for processing
    if audio_array.ndim == 2:
        mono = np.mean(audio_array, axis=1)
    else:
        mono = audio_array.copy()

    # Step 1: Normalize
    mono = _normalize(mono, target_peak=0.85)

    # Step 2: Bass boost (warm, rich voice)
    mono = _bass_boost(mono, sample_rate, gain_db=3.5, cutoff_hz=250)

    # Step 3: Subtle reverb (studio room feel)
    mono = _add_reverb(mono, sample_rate, decay=0.12, delay_ms=35)

    # Step 4: Gentle compression
    mono = _compress(mono, threshold=0.6, ratio=3.0, attack_ms=5, release_ms=50, sample_rate=sample_rate)

    # Step 5: Final normalize
    mono = _normalize(mono, target_peak=0.92)

    # Save as WAV
    signal_int = (mono * 32767).astype(np.int16)
    _save_wav(signal_int, sample_rate, str(output_path))

    logger.info(f"Audio processed: {output_path}")
    return str(output_path)


def duck_music(voiceover_path: str, music_path: str, output_path: str,
               speech_vol: float = 0.08, silence_vol: float = 0.22,
               fade_ms: float = 150) -> str:
    """
    Intelligently duck background music based on voiceover volume.

    During speech → music at speech_vol (quiet)
    During silence → music at silence_vol (louder, fills the gap)

    Args:
        voiceover_path: Path to the voiceover audio
        music_path: Path to the background music
        output_path: Where to save the ducked music
        speech_vol: Music volume during speech (0-1)
        silence_vol: Music volume during silence (0-1)
        fade_ms: Crossfade duration in ms

    Returns:
        Path to the ducked music file
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        from moviepy.editor import AudioFileClip

        # Load voiceover
        vo_clip = AudioFileClip(voiceover_path)
        vo_sr = vo_clip.fps
        vo_array = vo_clip.to_soundarray()
        vo_duration = vo_clip.duration
        vo_clip.close()

        # Load music
        mu_clip = AudioFileClip(music_path)
        mu_sr = mu_clip.fps
        mu_array = mu_clip.to_soundarray()
        mu_clip.close()

        # Convert voiceover to mono for analysis
        if vo_array.ndim == 2:
            vo_mono = np.mean(vo_array, axis=1)
        else:
            vo_mono = vo_array

        # Analyze voiceover envelope (detect speech vs silence)
        # Use a sliding window RMS to determine volume
        window_size = int(vo_sr * 0.05)  # 50ms windows
        envelope = np.zeros(len(vo_mono))

        for i in range(0, len(vo_mono) - window_size, window_size):
            rms = np.sqrt(np.mean(vo_mono[i:i + window_size] ** 2))
            envelope[i:i + window_size] = rms

        # Determine speech threshold (adaptive)
        non_zero = envelope[envelope > 0.001]
        if len(non_zero) > 0:
            threshold = np.percentile(non_zero, 25)  # Below 25th percentile = silence
        else:
            threshold = 0.01

        # Create ducking envelope
        is_speech = (envelope > threshold).astype(float)

        # Smooth the envelope with a fade
        fade_samples = int(fade_ms / 1000.0 * vo_sr)
        if fade_samples > 1:
            kernel = np.ones(fade_samples) / fade_samples
            is_speech = np.convolve(is_speech, kernel, mode='same')
            is_speech = np.clip(is_speech, 0, 1)

        # Map: speech=1 → speech_vol, silence=0 → silence_vol
        duck_envelope = silence_vol + (speech_vol - silence_vol) * is_speech

        # Match music length to voiceover
        target_samples = len(vo_mono)
        if mu_array.ndim == 2:
            mu_mono = np.mean(mu_array, axis=1)
        else:
            mu_mono = mu_array

        # Loop music if needed
        if len(mu_mono) < target_samples:
            loops = int(np.ceil(target_samples / len(mu_mono)))
            mu_mono = np.tile(mu_mono, loops)
        mu_mono = mu_mono[:target_samples]

        # Trim duck envelope to match
        duck_envelope = duck_envelope[:target_samples]
        if len(duck_envelope) < target_samples:
            duck_envelope = np.pad(duck_envelope, (0, target_samples - len(duck_envelope)),
                                   constant_values=silence_vol)

        # Apply ducking
        ducked = mu_mono * duck_envelope

        # Normalize
        ducked = _normalize(ducked, target_peak=0.9)

        # Save
        signal_int = (ducked * 32767).astype(np.int16)
        _save_wav(signal_int, vo_sr, str(output_path))

        logger.info(f"Music ducked and saved: {output_path}")
        return str(output_path)

    except Exception as e:
        logger.warning(f"Music ducking failed: {e}, returning original")
        return music_path


# ═══════════════════════════════════════════
#  INTERNAL DSP FUNCTIONS
# ═══════════════════════════════════════════

def _normalize(signal: np.ndarray, target_peak: float = 0.9) -> np.ndarray:
    """Normalize audio to target peak level."""
    max_val = np.max(np.abs(signal))
    if max_val > 0:
        signal = signal / max_val * target_peak
    return signal


def _bass_boost(signal: np.ndarray, sample_rate: int,
                gain_db: float = 3.0, cutoff_hz: int = 250) -> np.ndarray:
    """
    Apply bass boost using a simple low-pass filter + mixing.
    Extracts low frequencies, amplifies them, and mixes back.
    """
    # Simple moving average as a cheap low-pass filter
    # Window size approximates cutoff frequency
    window_size = max(1, int(sample_rate / cutoff_hz))
    kernel = np.ones(window_size) / window_size

    # Extract low frequencies
    low_freq = np.convolve(signal, kernel, mode='same')

    # Amplify
    gain_linear = 10 ** (gain_db / 20)

    # Mix boosted bass back with original
    boosted = signal + low_freq * (gain_linear - 1)

    return boosted


def _add_reverb(signal: np.ndarray, sample_rate: int,
                decay: float = 0.15, delay_ms: float = 40) -> np.ndarray:
    """
    Add a subtle studio-style reverb using multiple delay taps.
    Creates a sense of space without muddiness.
    """
    result = signal.copy()

    # Multiple early reflections at different delays
    taps = [
        (delay_ms, decay * 0.7),
        (delay_ms * 1.7, decay * 0.4),
        (delay_ms * 2.3, decay * 0.25),
        (delay_ms * 3.1, decay * 0.15),
    ]

    for tap_delay_ms, tap_gain in taps:
        delay_samples = int(tap_delay_ms / 1000.0 * sample_rate)
        if delay_samples < len(signal):
            delayed = np.zeros_like(signal)
            delayed[delay_samples:] = signal[:-delay_samples] * tap_gain
            result += delayed

    return result


def _compress(signal: np.ndarray, threshold: float = 0.5,
              ratio: float = 3.0, attack_ms: float = 5,
              release_ms: float = 50, sample_rate: int = 44100) -> np.ndarray:
    """
    Simple dynamic range compression.
    Reduces loud peaks while preserving quiet detail.
    """
    attack_samples = max(1, int(attack_ms / 1000.0 * sample_rate))
    release_samples = max(1, int(release_ms / 1000.0 * sample_rate))

    envelope = np.abs(signal)

    # Smooth envelope with attack/release
    smoothed = np.zeros_like(envelope)
    smoothed[0] = envelope[0]

    for i in range(1, len(envelope)):
        if envelope[i] > smoothed[i - 1]:
            # Attack
            alpha = 1.0 - np.exp(-1.0 / attack_samples)
            smoothed[i] = alpha * envelope[i] + (1 - alpha) * smoothed[i - 1]
        else:
            # Release
            alpha = 1.0 - np.exp(-1.0 / release_samples)
            smoothed[i] = alpha * envelope[i] + (1 - alpha) * smoothed[i - 1]

    # Apply compression
    gain = np.ones_like(smoothed)
    above_threshold = smoothed > threshold
    if np.any(above_threshold):
        excess = smoothed[above_threshold] - threshold
        compressed_excess = excess / ratio
        gain[above_threshold] = (threshold + compressed_excess) / smoothed[above_threshold]

    return signal * gain


def _save_wav(signal: np.ndarray, sample_rate: int, output_path: str):
    """Save numpy signal as WAV."""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with wave.open(str(output_path), 'w') as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(int(sample_rate))
        wav_file.writeframes(signal.tobytes())
