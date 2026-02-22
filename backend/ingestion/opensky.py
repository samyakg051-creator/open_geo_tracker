import logging
import httpx
from models.schemas import AircraftPosition

logger = logging.getLogger(__name__)

OPENSKY_URL = "https://opensky-network.org/api/states/all"


async def fetch_aircraft() -> list[AircraftPosition]:
    """Fetch live aircraft states from OpenSky Network REST API.

    Returns an empty list on any network, HTTP, or parse error.
    """
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = client.build_request("GET", OPENSKY_URL)
            response = await client.send(resp)
            response.raise_for_status()
            data = response.json()
    except httpx.TimeoutException:
        logger.warning("OpenSky request timed out")
        return []
    except httpx.HTTPStatusError as exc:
        logger.warning("OpenSky HTTP error: %s", exc.response.status_code)
        return []
    except Exception as exc:  # noqa: BLE001
        logger.warning("OpenSky fetch failed: %s", exc)
        return []

    aircraft: list[AircraftPosition] = []
    for state in data.get("states", []) or []:
        try:
            lat = state[6]
            lon = state[5]
            if lat is None or lon is None:
                continue
            aircraft.append(
                AircraftPosition(
                    icao24=state[0] or "",
                    callsign=(state[1] or "").strip(),
                    origin_country=state[2] or "",
                    longitude=float(lon),
                    latitude=float(lat),
                    altitude=state[7],
                    velocity=state[9],
                    heading=state[10],
                )
            )
        except (IndexError, TypeError, ValueError) as exc:
            logger.debug("Skipping malformed aircraft state: %s", exc)
            continue

    return aircraft