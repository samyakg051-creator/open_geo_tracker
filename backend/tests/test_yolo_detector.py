import io
import struct
import pytest
import numpy as np
import cv2


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def _make_valid_jpeg() -> bytes:
    """Create a real 2×2 black JPEG for use in tests."""
    img = np.zeros((2, 2, 3), dtype=np.uint8)
    ok, buf = cv2.imencode(".jpg", img)
    assert ok, "cv2.imencode failed — OpenCV not installed?"
    return bytes(buf)


# --------------------------------------------------------------------------- #
# Tests
# --------------------------------------------------------------------------- #
def test_detect_objects_returns_list_on_valid_image():
    """detect_objects must return a list (possibly empty) for a valid image."""
    from analysis.yolo_detector import detect_objects

    image_bytes = _make_valid_jpeg()
    result = detect_objects(image_bytes, lat=33.94, lon=-118.40)

    assert isinstance(result, list)


def test_detect_objects_returns_empty_on_empty_bytes():
    """Empty bytes input must return [] without raising."""
    from analysis.yolo_detector import detect_objects

    result = detect_objects(b"", lat=33.94, lon=-118.40)
    assert result == []


def test_detect_objects_returns_empty_on_garbage_bytes():
    """Random garbage bytes must return [] without raising."""
    from analysis.yolo_detector import detect_objects

    result = detect_objects(b"\x00\x01\x02\x03bad_data", lat=33.94, lon=-118.40)
    assert result == []


def test_detect_objects_result_has_required_keys():
    """All returned detections must have the four required fields."""
    from analysis.yolo_detector import detect_objects
    from unittest.mock import MagicMock, patch

    # Fake a detection box
    fake_box = MagicMock()
    fake_box.cls = [2]       # COCO class 2 = car
    fake_box.conf = [0.91]

    fake_results = MagicMock()
    fake_results.boxes = [fake_box]

    fake_model = MagicMock()
    fake_model.return_value = [fake_results]
    fake_model.names = {2: "car"}

    image_bytes = _make_valid_jpeg()

    with patch("analysis.yolo_detector.model", fake_model):
        detections = detect_objects(image_bytes, lat=33.94, lon=-118.40)

    assert len(detections) == 1
    d = detections[0]
    assert "category" in d
    assert "confidence" in d
    assert "estimated_lat" in d
    assert "estimated_lon" in d
    assert d["category"] == "car"
    assert d["estimated_lat"] == 33.94
    assert d["estimated_lon"] == -118.40


def test_detect_objects_filters_by_confidence():
    """Detections below MIN_CONF must be excluded."""
    from analysis.yolo_detector import detect_objects, MIN_CONF
    from unittest.mock import MagicMock, patch

    low_conf_box = MagicMock()
    low_conf_box.cls = [2]
    low_conf_box.conf = [MIN_CONF - 0.01]

    fake_results = MagicMock()
    fake_results.boxes = [low_conf_box]

    fake_model = MagicMock()
    fake_model.return_value = [fake_results]
    fake_model.names = {2: "car"}

    image_bytes = _make_valid_jpeg()

    with patch("analysis.yolo_detector.model", fake_model):
        detections = detect_objects(image_bytes, lat=33.94, lon=-118.40)

    assert detections == []
