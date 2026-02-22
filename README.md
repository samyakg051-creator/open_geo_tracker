# OpenGeoTracker — Live Geospatial Intelligence

Open-source, real-time geospatial platform that visualises **live aircraft** and **traffic camera detections** on an interactive dark map. Powered entirely by free data sources and open-source models.

---

## ✨ Features

| Feature | Detail |
|---|---|
| ✈ **Live Aircraft** | OpenSky Network REST API, updated every 10 s |
| 🚗 **Vehicle Detection** | YOLOv8n inference on public DOT camera JPEG feeds |
| 🗺 **Interactive Map** | Dark CartoCDN tiles via MapLibre GL JS |
| 🔁 **Real-Time Updates** | FastAPI WebSocket push — no page refresh |
| 📊 **Live Stats Sidebar** | Aircraft count, vehicle count, cycle counter |
| 💥 **Click Popups** | Callsign, altitude, velocity, confidence |

---

## 🗂 Project Structure

```
open-geo-tracker/
├── backend/
│   ├── analysis/
│   │   └── yolo_detector.py   # YOLOv8 inference
│   ├── ingestion/
│   │   ├── opensky.py         # OpenSky REST fetch
│   │   └── traffic_cams.py    # DOT camera JPEG fetch
│   ├── tests/
│   │   ├── test_opensky.py
│   │   ├── test_traffic_cams.py
│   │   └── test_yolo_detector.py
│   ├── config.py              # Env-var configuration
│   ├── main.py                # FastAPI app + WebSocket + detection loop
│   ├── requirements.txt
│   └── yolov8n.pt             # Pre-downloaded model weights
└── frontend/
    ├── src/
    │   ├── LiveMap.jsx        # Map + sidebar + WebSocket client
    │   ├── App.css            # Dark theme, glassmorphism
    │   └── main.jsx
    ├── index.html
    ├── package.json
    └── vite.config.js
```

---

## ⚙️ Prerequisites

| Tool | Version |
|---|---|
| Python | 3.10+ |
| Node.js | 18+ |
| npm | 9+ |

---

## 🚀 Quickstart

### 1. Backend

```powershell
cd backend

# Create and activate virtual environment
python -m venv venv
venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt

# (Optional) copy env file and edit
Copy-Item .env.example .env

# Start server
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Backend available at **http://localhost:8000**  
WebSocket at **ws://localhost:8000/ws/live**  
Health check at **http://localhost:8000/health**

---

### 2. Frontend

```powershell
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173** in your browser.

---

## 🧪 Running Tests

```powershell
cd backend
venv\Scripts\Activate.ps1
pytest tests/ -v
```

---

## 🌐 Environment Variables

Create `backend/.env` (see `.env.example`):

| Variable | Default | Description |
|---|---|---|
| `REFRESH_INTERVAL` | `10` | Detection loop interval in seconds |
| `OPENSKY_BBOX` | *(empty)* | Optional bounding box `lat_min,lon_min,lat_max,lon_max` |

---

## 🧩 Architecture

```
OpenSky API ──┐
              ├─► FastAPI backend ──WebSocket──► React/MapLibre frontend
DOT Cameras ──┤   (detection loop)                       ↑
   + YOLOv8 ──┘                                  Dark CartoCDN tiles
```

---

## 📈 Roadmap (Phase 2)

- [ ] Redis message queue
- [ ] PostgreSQL persistence + playback
- [ ] Kalman-filter object tracking
- [ ] Multi-camera scaling
- [ ] Docker Compose deployment

---

## 📄 License

MIT
