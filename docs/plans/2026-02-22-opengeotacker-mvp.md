# OpenGeoTracker MVP — Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Harden the OpenGeoTracker skeleton into a production-quality MVP with error handling, TDD tests, and a premium dashboard.

**Architecture:** FastAPI WebSocket backend fetches OpenSky aircraft + DOT camera frames, runs YOLOv8, broadcasts GeoJSON to a React/MapLibre GL JS dark dashboard with popups and stats sidebar.

**Tech Stack:** Python 3.10+, FastAPI, uvicorn, httpx, ultralytics, OpenCV, pytest, pytest-asyncio | React 18, Vite, MapLibre GL JS, @vitejs/plugin-react

---

## Status: ✅ COMPLETE

All tasks implemented and ready for verification.

---

## Wave 1: Backend Hardening ✅

### Task 1: opensky.py — error handling
- Wrap HTTP in try/except, skip null lat/lon, return `[]` on failure

### Task 2: traffic_cams.py — error handling + second camera
- Add `LA_101` camera, timeout=10, return `None` on failure

### Task 3: yolo_detector.py — guards + MIN_CONF
- Confidence threshold, decode guard, YOLO error guard

### Task 4: main.py — lifespan + robust WebSocket
- Replace deprecated on_event, `WebSocketDisconnect`, `/health` endpoint

### Task 5: config.py — env var support
- `python-dotenv`, `REFRESH_INTERVAL`, `OPENSKY_BBOX`

### Task 6: Tests — 13 test cases across 3 modules
- `tests/test_opensky.py` — 4 tests
- `tests/test_traffic_cams.py` — 4 tests
- `tests/test_yolo_detector.py` — 5 tests

---

## Wave 2: Frontend Polish ✅

### Task 7: LiveMap.jsx — full rewrite
- Dark CartoCDN tiles, separate aircraft/vehicle layers
- Click popups, stats sidebar, WebSocket reconnect (exponential back-off)

### Task 8: App.css — premium dark theme
- Glassmorphism, gradient logo, pulsing connection dot, styled popups

### Task 9: index.html — SEO + fonts
### Task 10: vite.config.js — @vitejs/plugin-react

---

## Wave 3: Docs ✅

### Task 11: README.md
- Quickstart, structure, architecture diagram, env vars, roadmap

---

## Verification

```bash
# Backend tests
cd backend && pytest tests/ -v

# Backend server
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Frontend
cd frontend && npm install && npm run dev
```

Open http://localhost:5173 — dark map + sidebar should load immediately.
