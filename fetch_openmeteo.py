#!/usr/bin/env python3
"""
Fetch hourly barometric pressure data from Open-Meteo.

Open-Meteo provides ERA5 reanalysis data — a modeled reconstruction of
global weather, hourly since 1940. Free, no API key, any location worldwide.

Unlike NOAA station data (real measurements), ERA5 is smoother because
it combines observations with atmospheric models. Both are valid;
ERA5 is just easier to access.

API docs: https://open-meteo.com/en/docs/historical-weather-api

Usage:
    python3 fetch_openmeteo.py --lat 40.7128 --lon -74.0060 --name NYC
    python3 fetch_openmeteo.py --lat 42.3601 --lon -71.0589 --name Boston
    python3 fetch_openmeteo.py --lat 51.5074 --lon -0.1278 --name London
"""

import argparse
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

try:
    import requests
except ImportError:
    print("Error: 'requests' is required. Install with: pip install requests")
    sys.exit(1)


# Common locations for reference
LOCATIONS = {
    "NYC":        (40.7128, -74.0060),
    "Boston":     (42.3601, -71.0589),
    "Chicago":    (41.8781, -87.6298),
    "Miami":      (25.7617, -80.1918),
    "SF":         (37.7749, -122.4194),
    "Seattle":    (47.6062, -122.3321),
    "London":     (51.5074, -0.1278),
    "Tokyo":      (35.6762, 139.6503),
    "Reykjavik":  (64.1466, -21.9426),
    "Singapore":  (1.3521,  103.8198),
}


def fetch_chunk(lat, lon, start_date, end_date, retries=3):
    """Fetch a single chunk of pressure data from Open-Meteo."""
    url = "https://archive-api.open-meteo.com/v1/archive"
    params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": start_date,
        "end_date": end_date,
        "hourly": "surface_pressure",
        "timezone": "UTC"
    }

    for attempt in range(retries):
        try:
            response = requests.get(url, params=params, timeout=300)

            if response.status_code == 429 or response.status_code >= 500:
                wait = 5 * (attempt + 1)
                print(f"(retry in {wait}s)...", end=" ", flush=True)
                time.sleep(wait)
                continue

            if response.status_code != 200:
                return []

            if not response.text.strip():
                wait = 5 * (attempt + 1)
                print(f"(empty, retry in {wait}s)...", end=" ", flush=True)
                time.sleep(wait)
                continue

            data = response.json()
            if "hourly" not in data:
                return []

            times = data["hourly"]["time"]
            pressures = data["hourly"]["surface_pressure"]

            result = []
            for t, p in zip(times, pressures):
                if p is not None:
                    result.append((t, p))
            return result

        except (requests.exceptions.JSONDecodeError,
                requests.exceptions.ConnectionError):
            wait = 5 * (attempt + 1)
            print(f"(error, retry in {wait}s)...", end=" ", flush=True)
            time.sleep(wait)

    return []


def fetch_pressure_data(lat, lon, start_date, end_date, name="location"):
    """
    Fetch hourly pressure data, chunking by decade to avoid API limits.
    Returns list of (timestamp, pressure_mb) tuples.
    """
    print(f"  Fetching {name} data from Open-Meteo...")
    print(f"  Location: {lat}, {lon}")
    print(f"  Date range: {start_date} to {end_date}")
    print()

    start = datetime.strptime(start_date, "%Y-%m-%d")
    end = datetime.strptime(end_date, "%Y-%m-%d")

    result = []
    chunk_start = start
    chunk_num = 0

    while chunk_start < end:
        chunk_end = min(
            chunk_start.replace(year=chunk_start.year + 10) - timedelta(days=1),
            end
        )
        s = chunk_start.strftime("%Y-%m-%d")
        e = chunk_end.strftime("%Y-%m-%d")
        print(f"  {s} to {e}...", end=" ", flush=True)

        if chunk_num > 0:
            time.sleep(2)

        chunk = fetch_chunk(lat, lon, s, e)
        print(f"{len(chunk):,} readings")
        result.extend(chunk)

        chunk_start = chunk_end + timedelta(days=1)
        chunk_num += 1

    print(f"\n  Total: {len(result):,} readings")
    return result


def save_data(readings, output_path, name, lat, lon, start_date, end_date):
    """Save readings to a text file with metadata header."""
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, 'w') as f:
        f.write(f"# Hourly barometric pressure (millibars)\n")
        f.write(f"# Location: {name} ({lat:.4f}N, {abs(lon):.4f}{'W' if lon < 0 else 'E'})\n")
        f.write(f"# Period: {start_date} to {end_date}\n")
        f.write(f"# Source: ERA5 reanalysis via Open-Meteo\n")
        f.write(f"# Readings: {len(readings):,}\n")
        for timestamp, pressure in readings:
            f.write(f"{timestamp}\t{pressure:.1f}\n")

    print(f"\nSaved {len(readings):,} readings to {output_path}")


def main():
    parser = argparse.ArgumentParser(
        description="Fetch barometric pressure data from Open-Meteo (free, no API key)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python3 fetch_openmeteo.py --lat 40.7128 --lon -74.0060 --name NYC
  python3 fetch_openmeteo.py --lat 42.3601 --lon -71.0589 --name Boston
  python3 fetch_openmeteo.py --lat 51.5074 --lon -0.1278 --name London
  python3 fetch_openmeteo.py --lat 35.6762 --lon 139.6503 --name Tokyo --start 1950-01-01

Common locations:
  New York City:    --lat 40.7128 --lon -74.0060
  Boston:           --lat 42.3601 --lon -71.0589
  San Francisco:    --lat 37.7749 --lon -122.4194
  London:           --lat 51.5074 --lon -0.1278
  Tokyo:            --lat 35.6762 --lon 139.6503
  Reykjavik:        --lat 64.1466 --lon -21.9426
        """
    )

    parser.add_argument("--lat", type=float, required=True, help="Latitude")
    parser.add_argument("--lon", type=float, required=True, help="Longitude")
    parser.add_argument("--name", default="location", help="Name for output file")
    parser.add_argument("--start", default="1940-01-01", help="Start date (default: 1940-01-01)")
    parser.add_argument("--end", default="2024-12-31", help="End date (default: 2024-12-31)")
    parser.add_argument("--output", help="Output file path (default: data/<name>_<start>-<end>.txt)")

    args = parser.parse_args()

    # Fetch data
    readings = fetch_pressure_data(args.lat, args.lon, args.start, args.end, args.name)

    if not readings:
        print("No data retrieved. Check coordinates and date range.")
        sys.exit(1)

    # Determine output path
    if args.output:
        output_path = Path(args.output)
    else:
        start_year = args.start[:4]
        end_year = args.end[:4]
        output_path = Path("data") / f"{args.name}_{start_year}-{end_year}.txt"

    save_data(readings, output_path, args.name, args.lat, args.lon,
              args.start, args.end)

    # Print summary
    pressures = [p for _, p in readings]
    print(f"\nSummary:")
    print(f"  Readings:       {len(readings):,}")
    print(f"  Date range:     {readings[0][0]} to {readings[-1][0]}")
    print(f"  Pressure range: {min(pressures):.1f} to {max(pressures):.1f} mb")
    print(f"  Mean pressure:  {sum(pressures)/len(pressures):.1f} mb")
    print(f"\nNext step:")
    print(f"  python3 sonify.py {output_path}")


if __name__ == "__main__":
    main()
