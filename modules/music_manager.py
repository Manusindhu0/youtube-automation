"""
Music Manager Module
Generates ambient background music using pure numpy (zero external dependencies).
Different moods for each niche: warm/uplifting, dark/eerie, upbeat/energetic.
"""

import logging
import wave
from pathlib import Path

import numpy as np

logger = logging.getLogger(__name__)


def get_music(niche: str, duration: float, output_dir: str) -> str:
    """
    Get or generate background music for the given niche and duration.

    First checks assets/music/ for existing tracks.
    If none found, generates ambient music programmatically.

    Args:
        niche: "motivation", "horror", or "trending"
        duration: Required duration in seconds
        output_dir: Directory to save generated music

    Returns:
        Path to the music file (WAV)
    """
    import config

    # Check for user-provided music files first
    music_dir = config.MUSIC_DIR
    if music_dir.exists():
        for ext in ["*.mp3", "*.wav", "*.ogg"]:
            for f in music_dir.glob(f"{niche}*{ext}"):
                logger.info(f"Using existing music: {f}")
                return str(f)

    # Generate ambient music
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    output_path = output_dir / f"music_{niche}.wav"

    mood = config.NICHES.get(niche, {}).get("music_mood", "neutral")
    generate_ambient_music(mood, duration + 2.0, str(output_path))  # +2s for safety

    logger.info(f"Generated {mood} music: {output_path} ({duration:.1f}s)")
    return str(output_path)


def generate_ambient_music(mood: str, duration: float, output_path: str):
    """
    Generate ambient background music using numpy synthesis.

    Creates layered sine waves with effects to produce
    mood-appropriate ambient soundscapes.
    """
    sample_rate = 44100
    samples = int(duration * sample_rate)
    t = np.linspace(0, duration, samples, dtype=np.float64)

    if mood == "warm":
        signal = _generate_warm(t, duration, samples)
    elif mood == "dark":
        signal = _generate_dark(t, duration, samples)
    elif mood == "upbeat":
        signal = _generate_upbeat(t, duration, samples)
    else:
        signal = _generate_warm(t, duration, samples)

    # Normalize to prevent clipping
    max_val = np.max(np.abs(signal))
    if max_val > 0:
        signal = signal / max_val * 0.7

    # Fade in and fade out (2 seconds each)
    fade_samples = int(2.0 * sample_rate)
    fade_in = np.linspace(0, 1, fade_samples)
    fade_out = np.linspace(1, 0, fade_samples)

    signal[:fade_samples] *= fade_in
    signal[-fade_samples:] *= fade_out

    # Convert to 16-bit PCM
    signal_int = (signal * 32767).astype(np.int16)

    # Save as WAV
    _save_wav(signal_int, sample_rate, output_path)


def _generate_warm(t: np.ndarray, duration: float, samples: int) -> np.ndarray:
    """
    Generate warm, inspirational ambient music.
    C major chord with gentle arpeggiation and reverb-like effect.
    """
    # Base chord: C major (C4, E4, G4, C5)
    c4 = np.sin(2 * np.pi * 261.63 * t)
    e4 = np.sin(2 * np.pi * 329.63 * t)
    g4 = np.sin(2 * np.pi * 392.00 * t)
    c5 = np.sin(2 * np.pi * 523.25 * t)

    # Soft pad (all notes together with gentle volume)
    pad = 0.25 * c4 + 0.20 * e4 + 0.20 * g4 + 0.10 * c5

    # Add gentle vibrato/movement
    vibrato = np.sin(2 * np.pi * 0.3 * t) * 0.08
    pad *= (1 + vibrato)

    # Add octave shimmer (high note that comes and goes)
    shimmer_env = 0.5 * (1 + np.sin(2 * np.pi * 0.15 * t))
    shimmer = shimmer_env * 0.05 * np.sin(2 * np.pi * 1046.5 * t)  # C6

    # Add a gentle bass movement
    bass_env = 0.5 * (1 + np.sin(2 * np.pi * 0.08 * t))
    bass = bass_env * 0.15 * np.sin(2 * np.pi * 130.81 * t)  # C3

    # Combine layers
    signal = pad + shimmer + bass

    # Add warmth with even harmonics
    signal += 0.03 * np.sin(2 * np.pi * 261.63 * 2 * t)

    return signal


def _generate_dark(t: np.ndarray, duration: float, samples: int) -> np.ndarray:
    """
    Generate dark, eerie ambient music for horror content.
    Low drones, dissonant intervals, and unsettling pulses.
    """
    # Deep drone (A1 - very low frequency)
    drone = 0.30 * np.sin(2 * np.pi * 55 * t)

    # Add sub-bass rumble
    sub_bass = 0.15 * np.sin(2 * np.pi * 36.71 * t)  # D1

    # Dissonant tritone (the "devil's interval")
    tritone = 0.08 * np.sin(2 * np.pi * 77.78 * t)  # Eb2 (tritone to A)

    # Eerie high tone that phases in and out
    eerie_env = 0.5 * (1 + np.sin(2 * np.pi * 0.1 * t))
    eerie = eerie_env * 0.06 * np.sin(2 * np.pi * 466.16 * t)  # Bb4

    # Slow heartbeat-like pulse
    pulse_freq = 1.2  # ~72 BPM
    pulse = 0.10 * np.abs(np.sin(2 * np.pi * pulse_freq * t)) ** 8
    pulse *= np.sin(2 * np.pi * 55 * t)

    # Random-ish creepy texture (modulated noise-like)
    texture_env = np.sin(2 * np.pi * 0.05 * t) ** 2
    texture = texture_env * 0.04 * np.sin(2 * np.pi * 233.08 * t + np.sin(2 * np.pi * 0.7 * t) * 5)

    # Combine
    signal = drone + sub_bass + tritone + eerie + pulse + texture

    # Add slow volume undulation for unease
    undulation = 0.8 + 0.2 * np.sin(2 * np.pi * 0.07 * t)
    signal *= undulation

    return signal


def _generate_upbeat(t: np.ndarray, duration: float, samples: int) -> np.ndarray:
    """
    Generate upbeat, energetic ambient music for trending content.
    Major progression with rhythmic elements.
    """
    sample_rate = int(len(t) / duration)

    # Chord progression: C - G - Am - F (classic pop)
    chord_duration = 2.0  # Each chord lasts 2 seconds
    signal = np.zeros_like(t)

    chords = [
        (261.63, 329.63, 392.00),  # C major
        (392.00, 493.88, 587.33),  # G major
        (440.00, 523.25, 659.25),  # A minor
        (349.23, 440.00, 523.25),  # F major
    ]

    for i, (note1, note2, note3) in enumerate(chords):
        # Create envelope for this chord
        chord_start = i * chord_duration
        chord_samples = int(chord_duration * sample_rate)

        start_idx = int(chord_start * sample_rate)
        end_idx = min(start_idx + chord_samples, len(t))

        if start_idx >= len(t):
            break

        t_local = t[start_idx:end_idx] - chord_start

        chord = (
            0.20 * np.sin(2 * np.pi * note1 * t_local) +
            0.15 * np.sin(2 * np.pi * note2 * t_local) +
            0.15 * np.sin(2 * np.pi * note3 * t_local)
        )

        signal[start_idx:end_idx] += chord

    # Repeat the progression for the full duration
    progression_length = int(len(chords) * chord_duration * sample_rate)
    if progression_length > 0:
        full_progressions = np.tile(signal[:progression_length],
                                     int(np.ceil(len(signal) / progression_length)))
        signal = full_progressions[:len(signal)]

    # Add rhythmic pulse (simple kick-like)
    bpm = 100
    beat_interval = 60.0 / bpm
    for beat_time in np.arange(0, duration, beat_interval):
        beat_start = int(beat_time * sample_rate)
        beat_length = int(0.1 * sample_rate)
        beat_end = min(beat_start + beat_length, len(signal))
        if beat_start < len(signal):
            beat_t = np.linspace(0, 0.1, beat_end - beat_start)
            kick = 0.12 * np.sin(2 * np.pi * 80 * beat_t) * np.exp(-beat_t * 30)
            signal[beat_start:beat_end] += kick

    # Add bass line following root notes
    bass_signal = np.zeros_like(t)
    bass_notes = [130.81, 196.00, 220.00, 174.61]  # Octave lower roots
    for i, bass_note in enumerate(bass_notes):
        chord_start = i * chord_duration
        start_idx = int(chord_start * sample_rate)
        end_idx = min(start_idx + int(chord_duration * sample_rate), len(t))
        if start_idx < len(t):
            t_local = t[start_idx:end_idx] - chord_start
            bass_signal[start_idx:end_idx] = 0.12 * np.sin(2 * np.pi * bass_note * t_local)

    bass_progression_length = int(len(bass_notes) * chord_duration * sample_rate)
    if bass_progression_length > 0:
        full_bass = np.tile(bass_signal[:bass_progression_length],
                            int(np.ceil(len(bass_signal) / bass_progression_length)))
        signal += full_bass[:len(signal)]

    return signal


def _save_wav(signal: np.ndarray, sample_rate: int, output_path: str):
    """Save a numpy signal as a WAV file."""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with wave.open(str(output_path), 'w') as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(signal.tobytes())

    logger.debug(f"Saved WAV: {output_path}")
