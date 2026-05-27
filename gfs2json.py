#!/usr/bin/env python3
"""
Convert GFS GRIB2 wind data to JSON for wind-earth.html.

Dependencies:
  pip install cfgrib xarray

Usage:
  python gfs2json.py <grib_file> -o <output.json> [-l <level_hpa>]

Example:
  # Download sample GFS data
  # wget https://nomads.ncep.noaa.gov/cgi-bin/filter_gfs_1p00.pl?dir=%2Fgfs.20260526%2F12%2Fatmos&file=gfs.t12z.pgrb2.1p00.f000&var_UGRD=on&var_VGRD=on&lev_250_mb=on -O gfs.1p00_f000_lev250mb

  # Convert
  python gfs2json.py gfs.1p00_f000_lev250mb -o gfs-wind.json -l 250

Output JSON format:
  {
    "nx": 360,
    "ny": 181,
    "lo1": -180.0,
    "la1": 90.0,
    "dx": 1.0,
    "dy": -1.0,
    "level": 250,
    "timestamp": "2026-05-26T18:00:00Z",
    "forecast_hour": 0,
    "u": [u0, u1, ...],
    "v": [v0, v1, ...]
  }
"""

import argparse
import json
import sys
import struct
from pathlib import Path

try:
    import cfgrib
    import xarray as xr
    import numpy as np
except ImportError:
    print("Error: cfgrib, xarray, and numpy are required.", file=sys.stderr)
    print("Install with: pip install cfgrib xarray", file=sys.stderr)
    sys.exit(1)


def load_grib(filename: str, level_hpa: int) -> dict:
    """Load U/V wind components at specified pressure level from GRIB2 file."""
    level_str = f"{level_hpa}00" if level_hpa >= 100 else f"{level_hpa}0"

    try:
        ds_u = xr.open_dataset(
            filename,
            engine="cfgrib",
            backend_kwargs={
                "filter_by_keys": {
                    "typeOfLevel": "isobaricInhPa",
                    "level": level_hpa,
                    "shortName": "u"
                }
            }
        )
        ds_v = xr.open_dataset(
            filename,
            engine="cfgrib",
            backend_kwargs={
                "filter_by_keys": {
                    "typeOfLevel": "isobaricInhPa",
                    "level": level_hpa,
                    "shortName": "v"
                }
            }
        )
    except Exception as e:
        print(f"Error opening GRIB file with cfgrib: {e}", file=sys.stderr)
        print("Make sure the file contains UGRD and VGRD at the specified level.", file=sys.stderr)
        sys.exit(1)

    u_data = ds_u["u"].values
    v_data = ds_v["v"].values

    ny, nx = u_data.shape

    lats = ds_u["latitude"].values
    lons = ds_u["longitude"].values

    lo1 = float(lons[0])
    la1 = float(lats[0])
    dx = float(lons[1] - lons[0]) if len(lons) > 1 else 360.0 / nx
    dy = float(lats[1] - lats[0]) if len(lats) > 1 else -180.0 / ny

    timestamp = str(ds_u.time.values)
    try:
        forecast_hour = int(ds_u.step.values.astype("timedelta64[h]").astype(int))
    except Exception:
        forecast_hour = 0

    if lo1 >= 0 and lo1 + dx * (nx - 1) > 180:
        roll_by = int(round((180 - lo1) / dx))
        u_data = np.roll(u_data, roll_by, axis=1)
        v_data = np.roll(v_data, roll_by, axis=1)
        lo1 = lo1 - dx * roll_by

    u_flat = u_data.ravel(order="C").tolist()
    v_flat = v_data.ravel(order="C").tolist()

    result = {
        "nx": nx,
        "ny": ny,
        "lo1": lo1,
        "la1": la1,
        "dx": dx,
        "dy": dy,
        "level": level_hpa,
        "timestamp": timestamp,
        "forecast_hour": forecast_hour,
        "u": u_flat,
        "v": v_flat,
    }

    return result


def main():
    parser = argparse.ArgumentParser(
        description="Convert GFS GRIB2 wind data to JSON for wind-earth.html"
    )
    parser.add_argument("grib_file", help="Path to GFS GRIB2 file")
    parser.add_argument("-o", "--output", default="gfs-wind.json", help="Output JSON file path")
    parser.add_argument("-l", "--level", type=int, default=250, help="Pressure level in hPa (default: 250)")
    args = parser.parse_args()

    grib_path = Path(args.grib_file)
    if not grib_path.exists():
        print(f"Error: {grib_path} not found", file=sys.stderr)
        sys.exit(1)

    print(f"Loading {grib_path} (level={args.level}hPa)...")
    data = load_grib(str(grib_path), args.level)

    print(f"Grid: {data['nx']}x{data['ny']}, "
          f"lo1={data['lo1']}, la1={data['la1']}, dx={data['dx']}, dy={data['dy']}")
    print(f"Timestamp: {data['timestamp']}, forecast hour: {data['forecast_hour']}")
    print(f"U range: [{min(data['u']):.2f}, {max(data['u']):.2f}]")
    print(f"V range: [{min(data['v']):.2f}, {max(data['v']):.2f}]")

    output_path = Path(args.output)
    with open(output_path, "w") as f:
        json.dump(data, f, separators=(",", ":"))  # compact output

    size_mb = output_path.stat().st_size / (1024 * 1024)
    print(f"Written: {output_path} ({size_mb:.1f} MB)")


if __name__ == "__main__":
    main()
