import logging
import httpx

logger = logging.getLogger(__name__)

CAMERA_FEEDS: dict[str, dict] = {
    "LA_405": {
        "url": "https://cwwp2.dot.ca.gov/data/d7/cctv/image/i405-lax/i405-lax.jpg",
        "lat": 33.9425,
        "lon": -118.4081,
    },
    "LA_101": {
        "url": "https://cwwp2.dot.ca.gov/data/d7/cctv/image/us101-ventura/us101-ventura.jpg",
        "lat": 34.2805,
        "lon": -119.2945,
    },
}


async def capture_frame(camera_id: str) -> dict | None:
    """Fetch a JPEG snapshot from a public DOT traffic camera.

    Returns a dict with ``image_bytes``, ``lat``, ``lon``, or ``None`` on error.
    """
    cam = CAMERA_FEEDS.get(camera_id)
    if cam is None:
        logger.warning("Unknown camera_id: %s", camera_id)
        return None

    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(cam["url"])
            resp.raise_for_status()
    except httpx.TimeoutException:
        logger.warning("Camera %s timed out", camera_id)
        return None
    except httpx.HTTPStatusError as exc:
        logger.warning("Camera %s HTTP %s", camera_id, exc.response.status_code)
        return None
    except Exception as exc:  # noqa: BLE001
        logger.warning("Camera %s fetch failed: %s", camera_id, exc)
        return None

    return {
        "image_bytes": resp.content,
        "lat": cam["lat"],
        "lon": cam["lon"],
    }