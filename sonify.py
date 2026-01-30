#!/usr/bin/env python3
"""
Convert any numeric data file into audio.

Treats each data point as one audio sample. The sample rate is set so
that the total number of samples plays back in the target duration,
which determines the pitch shift (time compression).

Usage:
    python3 sonify.py data/NYC_1940-2024.txt
    python3 sonify.py data/NYC_1940-2024.txt --duration 30
    python3 sonify.py data/NYC_1940-2024.txt --octaves 25
    python3 sonify.py data/NYC_1940-2024.txt --rate 44100
    python3 sonify.py data/NYC_1940-2024.txt -o my_output.wav

Accepts:
    - One number per line (raw values)
    - Tab-separated: timestamp<TAB>value
    - CSV with header: timestamp,value
    - Lines starting with # are ignored (comments)
"""

import argparse
import math
import numpy as np
from pathlib import Path
from scipy.io import wavfile
import sys


def load_data(filepath):
    """
    Load numeric data from a text file.

    Auto-detects format:
      - Lines starting with # are skipped (comments)
      - If a line contains a tab, the last tab-separated field is used
      - If a line contains a comma, the last comma-separated field is used
      - Otherwise the entire line is parsed as a number
      - The first line is skipped if it looks like a CSV header
    """
    values = []
    skipped_header = False

    with open(filepath, 'r') as f:
        for line in f:
            line = line.strip()

            # Skip empty lines and comments
            if not line or line.startswith('#'):
                continue

            # Detect and skip CSV header (first non-comment line with letters)
            if not skipped_header:
                skipped_header = True
                if any(c.isalpha() for c in line):
                    continue

            # Extract the numeric value
            try:
                if '\t' in line:
                    # Tab-separated: take last column
                    value = float(line.split('\t')[-1])
                elif ',' in line:
                    # Comma-separated: take last column
                    value = float(line.split(',')[-1])
                else:
                    # Raw number
                    value = float(line)
                values.append(value)
            except ValueError:
                continue  # skip unparseable lines

    return np.array(values)


def sonify(data, sample_rate):
    """
    Convert a numeric array to 16-bit PCM audio.

    Steps:
      1. Subtract the mean (remove DC offset)
         - For barometric pressure (~1013 mb), this centers the signal
           at zero so the fluctuations become the audible waveform
      2. Normalize to the range [-1.0, 1.0]
         - Scales the largest deviation to full amplitude
      3. Convert to 16-bit signed integers for WAV output
    """
    # Step 1: Remove DC offset
    centered = data - np.mean(data)

    # Step 2: Normalize to [-1.0, 1.0]
    peak = np.max(np.abs(centered))
    if peak > 0:
        normalized = centered / peak
    else:
        normalized = centered

    # Step 3: Convert to 16-bit PCM
    audio = (normalized * 32767).astype(np.int16)

    return audio


def compute_sample_rate(n_samples, duration=None, octaves=None, rate=None,
                        source_interval_sec=3600):
    """
    Determine the playback sample rate from one of three specifications:
      --duration  Target playback length in seconds
      --octaves   Number of octaves to pitch-shift up
      --rate      Explicit sample rate in Hz

    If none specified, defaults to 26 octaves (for 84 years of hourly data,
    this gives ~39.5 seconds at ~18,641 Hz).
    """
    if rate is not None:
        return rate
    if duration is not None:
        return int(n_samples / duration)
    if octaves is not None:
        # Real-time span of the data
        total_real_seconds = n_samples * source_interval_sec
        # Target duration = real_time / 2^octaves
        target_duration = total_real_seconds / (2 ** octaves)
        return int(n_samples / target_duration)

    # Default: 26 octaves
    total_real_seconds = n_samples * source_interval_sec
    target_duration = total_real_seconds / (2 ** 26)
    return int(n_samples / target_duration)


def print_summary(n_samples, sample_rate, source_interval_sec=3600):
    """Print a summary of the sonification parameters."""
    duration = n_samples / sample_rate
    total_real_seconds = n_samples * source_interval_sec
    compression = total_real_seconds / duration
    octaves = math.log2(compression) if compression > 0 else 0

    print(f"\n{'='*56}")
    print(f"  Data points:     {n_samples:,}")
    print(f"  Sample rate:     {sample_rate:,} Hz")
    print(f"  Duration:        {duration:.2f} seconds")
    print(f"  Time compression: {compression:,.0f}x")
    print(f"  Octave shift:    {octaves:.1f} octaves")
    print(f"  1 second =       ~{compression / (365.25*24*3600):.1f} years of data")
    print(f"{'='*56}")

    # Frequency mapping (assuming hourly source data)
    print(f"\n  What you hear:")
    print(f"  {'Phenomenon':<22} {'Real period':<14} {'Audio freq':>10}")
    print(f"  {'-'*48}")

    mappings = [
        ("Seasonal cycle",     365.25 * 24 * 3600),
        ("Monthly weather",    30     * 24 * 3600),
        ("Weekly storms",      7      * 24 * 3600),
        ("Daily atmos. tide",  24     * 3600),
        ("Semi-diurnal tide",  12     * 3600),
    ]
    for name, period_sec in mappings:
        real_freq = 1.0 / period_sec
        audio_freq = real_freq * compression
        if audio_freq < 20:
            note = "(subsonic)"
        elif audio_freq > 20000:
            note = "(ultrasonic)"
        else:
            note = ""
        print(f"  {name:<22} {format_period(period_sec):<14} {audio_freq:>8.1f} Hz  {note}")

    print()


def format_period(seconds):
    """Format a period in seconds to a human-readable string."""
    if seconds >= 86400:
        days = seconds / 86400
        if days >= 365:
            return f"{days/365.25:.0f} year"
        return f"{days:.0f} days"
    hours = seconds / 3600
    return f"{hours:.0f} hours"


def main():
    parser = argparse.ArgumentParser(
        description="Convert numeric data to audio (sonification)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python3 sonify.py data/NYC_1940-2024.txt
  python3 sonify.py data/NYC_1940-2024.txt --duration 30
  python3 sonify.py data/NYC_1940-2024.txt --octaves 25
  python3 sonify.py data/NYC_1940-2024.txt --rate 44100
  python3 sonify.py my_data.csv -o output.wav

Supported input formats:
  - One number per line
  - Tab-separated (timestamp<TAB>value)
  - CSV with header (timestamp,value)
  - Lines starting with # are ignored
        """
    )

    parser.add_argument("input", help="Input data file")
    parser.add_argument("-o", "--output", help="Output WAV file (default: <input>_sonified.wav)")

    # Duration specification (mutually exclusive)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--duration", type=float, help="Target duration in seconds")
    group.add_argument("--octaves", type=float, help="Octaves of pitch shift (e.g. 26)")
    group.add_argument("--rate", type=int, help="Explicit sample rate in Hz")

    parser.add_argument("--interval", type=float, default=3600,
                        help="Seconds between data points (default: 3600 for hourly)")

    args = parser.parse_args()

    # Load data
    input_path = Path(args.input)
    if not input_path.exists():
        print(f"Error: file not found: {input_path}")
        sys.exit(1)

    print(f"Loading {input_path}...")
    data = load_data(input_path)

    if len(data) == 0:
        print("Error: no numeric data found in file")
        sys.exit(1)

    print(f"Loaded {len(data):,} data points")
    print(f"Range: {np.min(data):.1f} to {np.max(data):.1f}")

    # Compute sample rate
    sample_rate = compute_sample_rate(
        len(data),
        duration=args.duration,
        octaves=args.octaves,
        rate=args.rate,
        source_interval_sec=args.interval
    )

    if sample_rate < 1:
        print(f"Error: computed sample rate too low ({sample_rate}). Try a shorter duration.")
        sys.exit(1)

    # Sonify
    audio = sonify(data, sample_rate)

    # Output path
    if args.output:
        output_path = Path(args.output)
    else:
        output_path = input_path.with_name(f"{input_path.stem}_sonified.wav")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    wavfile.write(str(output_path), sample_rate, audio)

    print(f"\nWrote: {output_path}")
    print(f"Size:  {output_path.stat().st_size / 1024 / 1024:.1f} MB")

    # Print summary
    print_summary(len(data), sample_rate, args.interval)


if __name__ == "__main__":
    main()
