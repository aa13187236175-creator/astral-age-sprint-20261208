#!/usr/bin/env python3
"""Compose the original ambient soundtrack for "Astral Age".

A slow synth-pad chord progression (Cmaj9 -> Am9 -> Fmaj9 -> Gadd9) with
a gentle bell arpeggio on the pentatonic scale, synthesized sample by
sample with the standard library only. Nothing is sampled or borrowed.

Usage:  python3 generate_audio.py <output.wav> [seconds]
Writes a 16-bit mono WAV at 22050 Hz (default 45 seconds).
"""

import math
import random
import struct
import sys
import wave

SR = 22050

# Pad chords: (start_second, [frequencies in Hz]).
CHORDS = [
    (0.0, [130.81, 164.81, 196.00, 246.94, 293.66]),   # Cmaj9
    (11.25, [110.00, 130.81, 164.81, 196.00, 246.94]),  # Am9
    (22.5, [87.31, 110.00, 130.81, 164.81, 196.00]),   # Fmaj9
    (33.75, [98.00, 123.47, 146.83, 220.00, 293.66]),  # Gadd9
]

# Bell melody: (second, frequency). C major pentatonic, dreamy and slow.
BELLS = [
    (2.0, 523.25), (5.5, 659.25), (9.0, 783.99), (13.0, 587.33),
    (16.5, 880.00), (20.0, 659.25), (24.0, 1046.50), (27.5, 783.99),
    (31.0, 587.33), (34.5, 880.00), (38.0, 1046.50), (41.5, 783.99),
]


def chord_at(t):
    """Return (frequencies, crossfade) of the pad active at time t."""
    for i, (start, freqs) in enumerate(CHORDS):
        end = CHORDS[i + 1][0] if i + 1 < len(CHORDS) else float("inf")
        if start <= t < end:
            fade = min(1.0, (t - start) / 2.0) if i else 1.0
            return freqs, fade
    return CHORDS[-1][1], 1.0


def render(seconds):
    total = int(seconds * SR)
    rng = random.Random(42)
    # Pre-compute bell envelopes as (start_sample, freq, decay).
    bell_events = [(int(t * SR), f) for t, f in BELLS]
    out = bytearray()
    # Slow overall swell in and out so the track breathes.
    for n in range(total):
        t = n / SR
        freqs, fade = chord_at(t)
        env = min(1.0, t / 3.0) * min(1.0, (seconds - t) / 3.0)
        trem = 0.85 + 0.15 * math.sin(2 * math.pi * 0.11 * t)
        sample = 0.0
        for f in freqs:
            sample += 0.055 * math.sin(2 * math.pi * f * t)
            sample += 0.02 * math.sin(2 * math.pi * f * 2.0 * t + 0.4)
        sample *= fade * env * trem
        for start, f in bell_events:
            dt = n - start
            if 0 <= dt < int(2.5 * SR):
                decay = math.exp(-dt / (0.55 * SR))
                sample += 0.14 * decay * math.sin(2 * math.pi * f * dt / SR)
                sample += 0.05 * decay * math.sin(2 * math.pi * f * 2.76 * dt / SR)
        # Gentle shimmer: deterministic soft noise, very quiet.
        sample += 0.006 * math.sin(2 * math.pi * 5230 * t) * math.sin(
            2 * math.pi * 0.07 * t)
        value = max(-1.0, min(1.0, sample))
        out += struct.pack("<h", int(value * 32767))
    return bytes(out)


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "build/audio.wav"
    seconds = float(sys.argv[2]) if len(sys.argv) > 2 else 45.0
    data = render(seconds)
    with wave.open(path, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(SR)
        wav.writeframes(data)
    print(f"wrote {path} ({seconds}s, {len(data)} bytes of audio)")


if __name__ == "__main__":
    main()
