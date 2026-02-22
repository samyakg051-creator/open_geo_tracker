import logging
import cv2
import numpy as np
from ultralytics import YOLO

logger = logging.getLogger(__name__)

# Minimum confidence to include a detection
MIN_CONF: float = 0.40

# COCO classes we care about
TARGET_LABELS: frozenset[str] = frozenset({"car", "truck", "bus", "motorcycle", "person"})

# Load model once at import time (yolov8n.pt must exist in the working directory)
try:
    model = YOLO("yolov8n.pt")
    logger.info("YOLOv8n model loaded successfully")
except Exception as exc:  # noqa: BLE001
    model = None
    logger.error("Failed to load YOLO model: %s", exc)


def detect_objects(image_bytes: bytes, lat: float, lon: float) -> list[dict]:
    """Run YOLOv8 inference on raw JPEG bytes.

    Returns a list of detection dicts with keys:
        category, confidence, estimated_lat, estimated_lon

    Returns an empty list on any error (bad bytes, decode failure, model error).
    """
    if model is None:
        logger.warning("YOLO model not loaded; skipping inference")
        return []

    if not image_bytes:
        return []

    # Decode JPEG
    try:
        np_arr = np.frombuffer(image_bytes, np.uint8)
        img = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
        if img is None:
            logger.warning("cv2.imdecode returned None — invalid image bytes")
            return []
    except Exception as exc:  # noqa: BLE001
        logger.warning("Image decode failed: %s", exc)
        return []

    # Run inference
    try:
        results = model(img, verbose=False)[0]
    except Exception as exc:  # noqa: BLE001
        logger.warning("YOLO inference failed: %s", exc)
        return []

    detections: list[dict] = []
    for box in results.boxes:
        cls = int(box.cls[0])
        label = model.names[cls]
        conf = float(box.conf[0])

        if label not in TARGET_LABELS:
            continue
        if conf < MIN_CONF:
            continue

        detections.append(
            {
                "category": label,
                "confidence": round(conf, 3),
                "estimated_lat": lat,
                "estimated_lon": lon,
            }
        )

    return detections