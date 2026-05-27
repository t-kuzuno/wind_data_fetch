#!/usr/bin/env python3
"""Find the latest available GFS 1.00-degree cycle from NOAA NOMADS."""

import os
import sys
import urllib.request
import urllib.error
from datetime import datetime, timezone, timedelta


def try_cycle(date_str: str, hour_str: str) -> bool:
    url = (
        f"https://nomads.ncep.noaa.gov/cgi-bin/filter_gfs_1p00.pl"
        f"?dir=%2Fgfs.{date_str}%2F{hour_str}%2Fatmos"
        f"&file=gfs.t{hour_str}z.pgrb2.1p00.f000"
        f"&var_UGRD=on&var_VGRD=on&lev_250_mb=on"
    )
    try:
        req = urllib.request.Request(url, method="HEAD")
        urllib.request.urlopen(req, timeout=30)
        return True
    except urllib.error.HTTPError as e:
        print(f"  Cycle {date_str}/{hour_str}z: HTTP {e.code} (not available yet)")
        return False
    except Exception as e:
        print(f"  Cycle {date_str}/{hour_str}z: error - {e}")
        return False


def main():
    now = datetime.now(timezone.utc)

    for i in range(8):
        dt = now - timedelta(hours=i * 6)
        hour = (dt.hour // 6) * 6
        date_str = dt.strftime("%Y%m%d")
        hour_str = f"{hour:02d}"
        print(f"Trying GFS cycle {date_str}/{hour_str}z...")
        if try_cycle(date_str, hour_str):
            output_file = os.environ.get("GITHUB_OUTPUT", "")
            if output_file:
                with open(output_file, "a") as f:
                    f.write(f"date={date_str}\n")
                    f.write(f"hour={hour_str}\n")
            print(f"Found available GFS cycle: {date_str}/{hour_str}z")
            return

    print("Error: No available GFS cycle found in the last 48 hours.", file=sys.stderr)
    sys.exit(1)


if __name__ == "__main__":
    main()
