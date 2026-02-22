import asyncio
import json
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from analysis.yolo_detector import detect_objects
from config import REFRESH_INTERVAL
from ingestion.opensky import fetch_aircraft
from ingestion.traffic_cams import CAMERA_FEEDS, capture_frame

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s — %(message)s")
logger = logging.getLogger(__name__)

# --------------------------------------------------------------------------- #
# WebSocket connection registry
# --------------------------------------------------------------------------- #
clients: list[WebSocket] = []


async def broadcast(payload: str) -> None:
    """Send payload to all connected clients, removing stale ones."""
    disconnected: list[WebSocket] = []
    for ws in clients:
        try:
            await ws.send_text(payload)
        except Exception:  # noqa: BLE001
            disconnected.append(ws)
    for ws in disconnected:
        try:
            clients.remove(ws)
        except ValueError:
            pass


# --------------------------------------------------------------------------- #
# Detection loop
# --------------------------------------------------------------------------- #
async def detection_loop() -> None:
    logger.info("Detection loop started (interval=%ds)", REFRESH_INTERVAL)
    while True:
        features: list[dict] = []

        # — Aircraft -------------------------------------------------------- #
        try:
            aircraft_list = await fetch_aircraft()
        except Exception as exc:  # noqa: BLE001
            logger.warning("Aircraft fetch raised unexpectedly: %s", exc)
            aircraft_list = []

        for ac in aircraft_list:
            features.append(
                {
                    "type": "Feature",
                    "geometry": {
                        "type": "Point",
                        "coordinates": [ac.longitude, ac.latitude],
                    },
                    "properties": {
                        "category": "aircraft",
                        "callsign": ac.callsign or "N/A",
                        "altitude": ac.altitude,
                        "velocity": ac.velocity,
                        "heading": ac.heading,
                    },
                }
            )

        # — Cameras --------------------------------------------------------- #
        for cam_id in CAMERA_FEEDS:
            frame = await capture_frame(cam_id)
            if frame is None:
                continue

            try:
                detections = detect_objects(frame["image_bytes"], frame["lat"], frame["lon"])
            except Exception as exc:  # noqa: BLE001
                logger.warning("YOLO raised for camera %s: %s", cam_id, exc)
                detections = []

            for det in detections:
                features.append(
                    {
                        "type": "Feature",
                        "geometry": {
                            "type": "Point",
                            "coordinates": [det["estimated_lon"], det["estimated_lat"]],
                        },
                        "properties": det,
                    }
                )

        payload = json.dumps({"type": "FeatureCollection", "features": features})
        logger.info(
            "Broadcasting: %d aircraft, %d vehicle detections to %d clients",
            len(aircraft_list),
            len(features) - len(aircraft_list),
            len(clients),
        )
        await broadcast(payload)
        await asyncio.sleep(REFRESH_INTERVAL)


# --------------------------------------------------------------------------- #
# App + lifespan
# --------------------------------------------------------------------------- #
@asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(detection_loop())
    yield
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass


app = FastAPI(title="OpenGeoTracker", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.websocket("/ws/live")
async def websocket_endpoint(ws: WebSocket) -> None:
    await ws.accept()
    clients.append(ws)
    logger.info("Client connected — total: %d", len(clients))
    try:
        while True:
            # Keep connection alive; client may send pings
            await ws.receive_text()
    except WebSocketDisconnect:
        logger.info("Client disconnected cleanly")
    except Exception:  # noqa: BLE001
        pass
    finally:
        try:
            clients.remove(ws)
        except ValueError:
            pass
        logger.info("Client removed — total: %d", len(clients))


@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "clients": len(clients)}