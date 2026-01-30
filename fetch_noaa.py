#!/usr/bin/env python3
"""
Fetch hourly barometric pressure data from NOAA ISD-Lite.

ISD-Lite (Integrated Surface Database) contains actual weather station
measurements — real instruments at real airports, not modeled data.
Free to access, no API key required.

Data archive: https://www.ncei.noaa.gov/pub/data/noaa/isd-lite/
Station list: https://www.ncei.noaa.gov/pub/data/noaa/isd-history.csv

Usage:
    python3 fetch_noaa.py --station 725030-14732 --start 1973 --end 2024 --name NYC_LaGuardia
    python3 fetch_noaa.py --station 725090-14739 --start 1943 --end 2024 --name Boston_Logan
    python3 fetch_noaa.py --list-stations
"""

import argparse
import gzip
import io
import sys
import time
from pathlib import Path

try:
    import requests
except ImportError:
    print("Error: 'requests' is required. Install with: pip install requests")
    sys.exit(1)


# Common US coastal weather stations with long records.
# Format: (USAF-WBAN, Name, State, Approx. start year)
STATIONS = [
    ("725030-14732", "LaGuardia Airport",              "NY", 1973),
    ("725090-14739", "Boston Logan Airport",            "MA", 1943),
    ("722020-12839", "Miami International Airport",     "FL", 1948),
    ("722010-12836", "Key West International Airport",  "FL", 1948),
    ("722060-13889", "Jacksonville International",      "FL", 1948),
    ("722070-03822", "Savannah/Hilton Head",            "GA", 1948),
    ("722080-13880", "Charleston International",        "SC", 1945),
    ("723080-13737", "Norfolk International",           "VA", 1948),
    ("724070-93730", "Atlantic City International",     "NJ", 1947),
    ("726060-14764", "Portland International Jetport",  "ME", 1948),
    ("722310-12916", "New Orleans (Louis Armstrong)",   "LA", 1945),
    ("722900-23188", "San Diego International",         "CA", 1942),
    ("724940-23234", "San Francisco International",     "CA", 1948),
    ("727930-24233", "Seattle-Tacoma International",    "WA", 1948),
    ("911820-22521", "Honolulu International",          "HI", 1939),
]


def list_stations():
    """Print the table of known stations."""
    print("\nKnown US coastal weather stations (NOAA ISD-Lite):\n")
    print(f"  {'Station ID':<16} {'Name':<38} {'State':<6} {'Since'}")
    print(f"  {'-'*70}")
    for sid, name, state, start in STATIONS:
        print(f"  {sid:<16} {name:<38} {state:<6} {start}")
    print(f"\n  Find more stations at:")
    print(f"  https://www.ncei.noaa.gov/pub/data/noaa/isd-history.csv\n")


def fetch_year(station_id, year, retries=3):
    """
    Download and parse one year of ISD-Lite data.

    ISD-Lite format (fixed-width, space-delimited):
        Col 0: Year
        Col 1: Month
        Col 2: Day
        Col 3: Hour
        Col 4: Air temperature (tenths of degrees C)
        Col 5: Dew point temperature
        Col 6: Sea level pressure (tenths of hectopascals)  <-- this one
        Col 7: Wind direction
        ...

    Missing values are coded as -9999.
    Returns list of (timestamp_str, pressure_mb) tuples.
    """
    usaf, wban = station_id.split('-')
    url = f"https://www.ncei.noaa.gov/pub/data/noaa/isd-lite/{year}/{station_id}-{year}.gz"

    for attempt in range(retries):
        try:
            response = requests.get(url, timeout=60)

            if response.status_code == 404:
                return []  # no data for this year
            if response.status_code != 200:
                if attempt < retries - 1:
                    time.sleep(3 * (attempt + 1))
                    continue
                return []

            # Decompress and parse
            raw = gzip.decompress(response.content).decode('utf-8')
            readings = []

            for line in raw.strip().split('\n'):
                parts = line.split()
                if len(parts) < 7:
                    continue

                yr, mo, dy, hr = parts[0], parts[1], parts[2], parts[3]
                pressure_raw = int(parts[6])

                # Skip missing values
                if pressure_raw == -9999:
                    continue

                # Convert tenths of hPa to millibars (1 hPa = 1 mb)
                pressure_mb = pressure_raw / 10.0

                # Sanity check (reasonable sea level pressure range)
                if pressure_mb < 870 or pressure_mb > 1085:
                    continue

                timestamp = f"{yr}-{mo.zfill(2)}-{dy.zfill(2)}T{hr.zfill(2)}:00"
                readings.append((timestamp, pressure_mb))

            return readings

        except Exception:
            if attempt < retries - 1:
                time.sleep(3 * (attempt + 1))
            else:
                return []

    return []


def save_data(readings, output_path, station_id, name, start_year, end_year):
    """Save readings to a text file with metadata header."""
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, 'w') as f:
        f.write(f"# Hourly barometric pressure (millibars)\n")
        f.write(f"# Station: {name} (NOAA ISD {station_id})\n")
        f.write(f"# Period: {start_year} to {end_year}\n")
        f.write(f"# Source: NOAA Integrated Surface Database (ISD-Lite)\n")
        f.write(f"# Readings: {len(readings):,}\n")
        for timestamp, pressure in readings:
            f.write(f"{timestamp}\t{pressure:.1f}\n")

    print(f"\nSaved {len(readings):,} readings to {output_path}")


def main():
    parser = argparse.ArgumentParser(
        description="Fetch barometric pressure data from NOAA ISD-Lite",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python3 fetch_noaa.py --station 725030-14732 --start 1973 --end 2024 --name NYC_LaGuardia
  python3 fetch_noaa.py --station 725090-14739 --start 1943 --end 2024 --name Boston_Logan
  python3 fetch_noaa.py --station 722020-12839 --start 1948 --end 2024 --name Miami
  python3 fetch_noaa.py --list-stations
        """
    )

    parser.add_argument("--station", help="NOAA station ID (format: USAF-WBAN)")
    parser.add_argument("--start", type=int, help="Start year")
    parser.add_argument("--end", type=int, help="End year")
    parser.add_argument("--name", default="station", help="Name for output file")
    parser.add_argument("--output", help="Output file path (default: data/<name>.txt)")
    parser.add_argument("--list-stations", action="store_true",
                        help="Print known station IDs and exit")

    args = parser.parse_args()

    if args.list_stations:
        list_stations()
        return

    if not args.station or not args.start or not args.end:
        parser.error("--station, --start, and --end are required (or use --list-stations)")

    print(f"Fetching NOAA ISD-Lite data")
    print(f"  Station: {args.station}")
    print(f"  Range:   {args.start} to {args.end}")
    print()

    all_readings = []
    for year in range(args.start, args.end + 1):
        print(f"  {year}...", end=" ", flush=True)
        readings = fetch_year(args.station, year)
        print(f"{len(readings):,} readings")
        all_readings.extend(readings)

        # Brief pause between requests
        if year < args.end:
            time.sleep(0.5)

    if not all_readings:
        print("\nNo data retrieved. Check the station ID and year range.")
        print("Use --list-stations to see known station IDs.")
        sys.exit(1)

    # Determine output path
    if args.output:
        output_path = Path(args.output)
    else:
        output_path = Path("data") / f"{args.name}_{args.start}-{args.end}.txt"

    save_data(all_readings, output_path, args.station, args.name,
              args.start, args.end)

    # Print summary
    pressures = [p for _, p in all_readings]
    print(f"\nSummary:")
    print(f"  Total readings: {len(all_readings):,}")
    print(f"  Date range:     {all_readings[0][0]} to {all_readings[-1][0]}")
    print(f"  Pressure range: {min(pressures):.1f} to {max(pressures):.1f} mb")
    print(f"  Mean pressure:  {sum(pressures)/len(pressures):.1f} mb")
    print(f"\nNext step:")
    print(f"  python3 sonify.py {output_path}")


if __name__ == "__main__":
    main()
