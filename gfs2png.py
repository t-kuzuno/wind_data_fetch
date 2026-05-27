#!/usr/bin/env python3
"""
Convert GFS 0.25° GRIB2 wind data to grayscale PNG.
Each pixel = min(sqrt(u^2+v^2) / max_speed, 1.0) mapped to 0-255.

Dependencies: cfgrib, xarray, numpy, Pillow

Usage:
  python gfs2png.py <grib_file> -o <output.png> [-l <level_hpa>] [--max <max_speed_mps>]
"""

import argparse
import sys
from pathlib import Path

try:
    import cfgrib
    import xarray as xr
    import numpy as np
    from PIL import Image
except ImportError as e:
    print(f"Error: {e}", file=sys.stderr)
    print("Install with: pip install cfgrib xarray Pillow", file=sys.stderr)
    sys.exit(1)


def load_wind(grib_path: str, level_hpa: int):
    ds_u = xr.open_dataset(
        grib_path, engine="cfgrib",
        backend_kwargs={
            "filter_by_keys": {
                "typeOfLevel": "isobaricInhPa",
                "level": level_hpa,
                "shortName": "u",
            }
        },
    )
    ds_v = xr.open_dataset(
        grib_path, engine="cfgrib",
        backend_kwargs={
            "filter_by_keys": {
                "typeOfLevel": "isobaricInhPa",
                "level": level_hpa,
                "shortName": "v",
            }
        },
    )
    lons = ds_u["longitude"].values
    nx = len(lons)
    u = ds_u["u"].values
    v = ds_v["v"].values

    lo1 = float(lons[0])
    dx = float(lons[1] - lons[0]) if nx > 1 else 360.0 / u.shape[1]

    if lo1 >= 0 and lo1 + dx * (nx - 1) > 180:
        roll_by = int(round((180 - lo1) / dx))
        u = np.roll(u, roll_by, axis=1)
        v = np.roll(v, roll_by, axis=1)

    return u, v


def main():
    parser = argparse.ArgumentParser(
        description="Convert GFS GRIB2 wind data to grayscale wind-speed PNG"
    )
    parser.add_argument("grib_file", help="Path to GFS GRIB2 file (0.25 degree)")
    parser.add_argument("-o", "--output", default="gfs-wind.png", help="Output PNG path")
    parser.add_argument("-l", "--level", type=int, default=250, help="Pressure level in hPa (default: 250)")
    parser.add_argument("--max", type=float, default=100.0, dest="max_speed",
                        help="Wind speed (m/s) that maps to white/255 (default: 100)")
    args = parser.parse_args()

    grib_path = Path(args.grib_file)
    if not grib_path.exists():
        print(f"Error: {grib_path} not found", file=sys.stderr)
        sys.exit(1)

    print(f"Loading {grib_path} (level={args.level}hPa)...")
    u, v = load_wind(str(grib_path), args.level)

    ny, nx = u.shape
    print(f"Grid: {nx}x{ny}, U range: [{u.min():.2f}, {u.max():.2f}], "
          f"V range: [{v.min():.2f}, {v.max():.2f}]")

    mag = np.sqrt(u ** 2 + v ** 2)
    print(f"Wind speed range: [{mag.min():.2f}, {mag.max():.2f}] m/s")

    scaled = np.clip(mag / args.max_speed, 0.0, 1.0)
    pixels = (scaled * 255).astype(np.uint8)

    img = Image.fromarray(pixels, mode="L")
    img.save(args.output, "PNG")

    size_kb = Path(args.output).stat().st_size / 1024
    print(f"Written: {args.output} ({size_kb:.1f} KB)")


if __name__ == "__main__":
    main()
