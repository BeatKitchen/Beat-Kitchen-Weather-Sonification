# Weather Sonification

[![Watch the video](weathersonification.png)](https://youtube.com/shorts/fdl3Ed7zRws?si=0u_YC-JjWx0m56W_)

What if you could hear everything?

Sound waves aren't rings — they're spheres. Pressure in one dimension, time in the other. And just because you don't hear anything below 20 hertz doesn't mean nobody else does. If you're an elephant, you can probably hear an octave lower. And apparently a pigeon can hear down to about half of one hertz — about six octaves below that.

If you stop to think about it, you experience changes in air pressure all the time. We just call it weather. And just because you can't hear it doesn't mean it isn't sound.

So I downloaded some. And I created this tool to let you do it yourself and hear it.

What you will hear in this data is 84 years of hourly barometric readings — over 700,000 data points, sped up exactly 26 octaves. Every second you hear is about two years of barometric data. And to make things interesting, I put one of them in stereo — New York in the left channel, Boston in the right.

The real question is: what do you do with this? In my view, you take a sound that no one has heard before and you share it. You make something.

We hope to see you in a [Beat Kitchen](https://beatkitchenstudios.com) class.

## What's Included

```
data/           Hourly pressure data for NYC and Boston (1940-2024)
samples/        Pre-generated audio files so you can listen immediately
sonify.py       Convert any data file to a WAV
fetch_noaa.py   Download data from NOAA (real measurements)
fetch_openmeteo.py  Download data from Open-Meteo (modeled, easier)
```

### Listen First

Two sample files are included in `samples/`:

- **`NYC_26oct.wav`** — 84 years of NYC weather as mono audio (39.5 sec)
- **`NYC_Boston_stereo_26oct.wav`** — NYC left channel, Boston right channel

Open them in any audio player. The low pulsing (~2 Hz) is the seasonal pressure cycle — 84 winters and summers. The higher tone (~777 Hz) is the daily atmospheric tide caused by solar heating.

## How It Works

The process is five steps:

1. **Get hourly barometric pressure data** (see "Getting Data" below)
2. **Subtract the mean** — pressure hovers around 1013 mb, so center it at zero
3. **Normalize** — scale the fluctuations to fill the audio range [-1.0 to 1.0]
4. **Set the sample rate** — this determines how fast the data plays back
5. **Write a WAV file**

The sample rate controls the duration:

```
sample_rate = number_of_readings / desired_seconds
```

For 745,128 hourly readings played in 39.5 seconds, the sample rate is **18,641 Hz**. This is a custom rate — not 44.1 kHz or 48 kHz. The playback hardware just reads 18,641 samples per second, and all the frequency content shifts up accordingly.

This is time compression, not resampling. Speed and pitch are locked together, exactly like playing a record at the wrong speed.

## Getting Data

### Option 1: NOAA ISD-Lite (Real Measurements)

NOAA's Integrated Surface Database contains actual weather station measurements from airports worldwide. This is real data from real instruments.

```bash
# NYC LaGuardia Airport, 1973-2024
python3 fetch_noaa.py --station 725030-14732 --start 1973 --end 2024 --name NYC_NOAA

# Boston Logan Airport, 1943-2024
python3 fetch_noaa.py --station 725090-14739 --start 1943 --end 2024 --name Boston_NOAA

# See all known stations
python3 fetch_noaa.py --list-stations
```

**US Coastal Stations with Long Records:**

| Station ID | Location | State | Data Since |
|---|---|---|---|
| 725030-14732 | LaGuardia Airport | NY | 1973 |
| 725090-14739 | Boston Logan Airport | MA | 1943 |
| 722020-12839 | Miami International | FL | 1948 |
| 722010-12836 | Key West International | FL | 1948 |
| 722080-13880 | Charleston International | SC | 1945 |
| 724070-93730 | Atlantic City International | NJ | 1947 |
| 726060-14764 | Portland Jetport | ME | 1948 |
| 722310-12916 | New Orleans (Armstrong) | LA | 1945 |
| 722900-23188 | San Diego International | CA | 1942 |
| 724940-23234 | San Francisco International | CA | 1948 |
| 727930-24233 | Seattle-Tacoma International | WA | 1948 |
| 911820-22521 | Honolulu International | HI | 1939 |

Find more stations: https://www.ncei.noaa.gov/pub/data/noaa/isd-history.csv

### Option 2: Open-Meteo ERA5 (Modeled Data, Easier)

Open-Meteo provides ERA5 reanalysis data from ECMWF — a modeled reconstruction of global weather, hourly since 1940. Free, no API key, any location by coordinates.

ERA5 data is smoother than raw station measurements because it combines observations with atmospheric models. Both sources are valid.

```bash
# Any location by latitude/longitude
python3 fetch_openmeteo.py --lat 40.7128 --lon -74.0060 --name NYC
python3 fetch_openmeteo.py --lat 51.5074 --lon -0.1278 --name London
python3 fetch_openmeteo.py --lat 35.6762 --lon 139.6503 --name Tokyo
```

## Sonifying the Data

### With Python

```bash
# Default: 26 octaves of pitch shift (~39.5 seconds for 84 years of data)
python3 sonify.py data/NYC_1940-2024.txt

# Set a specific duration
python3 sonify.py data/NYC_1940-2024.txt --duration 30

# Set a specific octave shift
python3 sonify.py data/NYC_1940-2024.txt --octaves 25

# Set sample rate directly
python3 sonify.py data/NYC_1940-2024.txt --rate 44100

# Custom output filename
python3 sonify.py data/NYC_1940-2024.txt -o my_weather.wav
```

The script accepts multiple input formats:
- One number per line
- Tab-separated: `timestamp<TAB>value`
- CSV with header: `timestamp,value`
- Lines starting with `#` are ignored

**Dependencies:** `pip install numpy scipy`

### With Audacity (No Code)

1. Open your data file in a spreadsheet
2. Subtract the mean from every value (e.g., subtract 1012.7)
3. Divide every value by the largest absolute value (so all values are between -1 and 1)
4. Save as a plain `.txt` file, one value per line
5. Open Audacity
6. Set the project rate to **18641** (bottom-left dropdown → Other)
7. Go to **Tools → Sample Data Import**
8. Browse to your `.txt` file and import
9. Play

## The Math

**84 years** of hourly data = **745,128** pressure readings.

To compress by exactly **26 octaves**: 2^26 = 67,108,864x time compression.

```
Real time:   84 years = 2,650,838,400 seconds
Audio time:  2,650,838,400 / 67,108,864 = 39.5 seconds
Sample rate: 745,128 / 39.5 = 18,641 Hz
Per second:  ~2.13 years of weather
```

## What You Hear

At 26 octaves of compression, weather phenomena map to these audio frequencies:

| Phenomenon | Real Period | Audio Frequency | What It Sounds Like |
|---|---|---|---|
| Seasonal cycle | 365 days | **~2 Hz** | Low pulsing (subsonic, felt more than heard) |
| Monthly weather | 30 days | **~26 Hz** | Deep bass |
| Weekly storms | 7 days | **~111 Hz** | Low-mid rumble |
| Daily atmospheric tide | 24 hours | **~777 Hz** | Clear midrange tone |
| Semi-diurnal tide | 12 hours | **~1,554 Hz** | Higher tone |

### The Daily Tide Is Real

The prominent tone around 777 Hz is the **daily atmospheric tide** — the atmosphere physically expands and contracts ~1-2 millibars every day from solar heating. It is a real phenomenon, not a processing artifact. The 12-hour semi-diurnal component (at ~1,554 Hz) is a combination of lunar gravitational and thermal effects.

### Historical Events in the Data

The included NYC data (1940-2024) contains:
- Hurricane of 1944 (~960 mb pressure drop)
- Hurricane Sandy (2012) — extreme low pressure at landfall
- 84 winters of nor'easters
- Polar vortex events
- Summer heat domes (persistent high pressure)

These appear as transient amplitude spikes in the audio.

## Data Format

Both fetch scripts output the same format:

```
# Hourly barometric pressure (millibars)
# Location: New York City (40.7128N, 74.0060W)
# Period: 1940-01-01 to 2024-12-31
# Source: ERA5 reanalysis via Open-Meteo
# Readings: 745,128
1940-01-01T00:00	998.4
1940-01-01T01:00	999.0
1940-01-01T02:00	999.8
...
```

`sonify.py` auto-detects this format (tab-separated, comments ignored). It also accepts plain numbers (one per line) or CSV files with headers.

## Data Sources

- **NOAA ISD-Lite**: Real weather station measurements. Integrated Surface Database, maintained by NOAA's National Centers for Environmental Information (NCEI). https://www.ncei.noaa.gov/products/land-based-station/integrated-surface-database
- **Open-Meteo / ERA5**: Modeled reanalysis data from the European Centre for Medium-Range Weather Forecasts (ECMWF). Accessed via Open-Meteo's free API. https://open-meteo.com

## Dependencies

```bash
pip install numpy scipy requests
```

- `numpy` and `scipy` — for sonify.py (array math + WAV writing)
- `requests` — for fetch scripts (HTTP requests to data APIs)
