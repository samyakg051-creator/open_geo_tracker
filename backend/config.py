import os
from dotenv import load_dotenv

load_dotenv()

REFRESH_INTERVAL: int = int(os.getenv("REFRESH_INTERVAL", "10"))

# Optional bounding box for OpenSky (can be left empty for global)
OPENSKY_BBOX: dict | None = None
_bbox_str = os.getenv("OPENSKY_BBOX", "")  # format: "lat_min,lon_min,lat_max,lon_max"
if _bbox_str:
    try:
        parts = [float(v) for v in _bbox_str.split(",")]
        if len(parts) == 4:
            OPENSKY_BBOX = {
                "laMin": parts[0],
                "loMin": parts[1],
                "laMax": parts[2],
                "loMax": parts[3],
            }
    except ValueError:
        pass