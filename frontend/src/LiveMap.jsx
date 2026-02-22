import { useEffect, useRef, useState, useCallback } from "react";
import maplibregl from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import "./App.css";

const WS_URL = "ws://localhost:8000/ws/live";
const MAX_RETRIES = 5;

function formatTime(date) {
  return date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
}

export default function LiveMap() {
  const mapContainer = useRef(null);
  const map = useRef(null);
  const wsRef = useRef(null);
  const retryCount = useRef(0);
  const retryTimer = useRef(null);

  const [connected, setConnected] = useState(false);
  const [aircraftCount, setAircraftCount] = useState(0);
  const [vehicleCount, setVehicleCount] = useState(0);
  const [lastUpdate, setLastUpdate] = useState(null);
  const [totalMessages, setTotalMessages] = useState(0);

  // ── WebSocket setup ─────────────────────────────────────────────────────── //
  const connectWS = useCallback(() => {
    if (wsRef.current && wsRef.current.readyState <= 1) return; // already open/connecting

    const ws = new WebSocket(WS_URL);
    wsRef.current = ws;

    ws.onopen = () => {
      setConnected(true);
      retryCount.current = 0;
    };

    ws.onmessage = (event) => {
      try {
        const geojson = JSON.parse(event.data);
        const source = map.current?.getSource("live");
        if (source) source.setData(geojson);

        const features = geojson.features || [];
        const ac = features.filter((f) => f.properties.category === "aircraft").length;
        const veh = features.filter((f) => f.properties.category !== "aircraft").length;
        setAircraftCount(ac);
        setVehicleCount(veh);
        setLastUpdate(new Date());
        setTotalMessages((n) => n + 1);
      } catch (_) { }
    };

    ws.onclose = () => {
      setConnected(false);
      if (retryCount.current < MAX_RETRIES) {
        const delay = Math.min(1000 * 2 ** retryCount.current, 30000);
        retryCount.current += 1;
        retryTimer.current = setTimeout(connectWS, delay);
      }
    };

    ws.onerror = () => ws.close();
  }, []);

  // ── Map initialisation ──────────────────────────────────────────────────── //
  useEffect(() => {
    map.current = new maplibregl.Map({
      container: mapContainer.current,
      style: "https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json",
      center: [-98.5, 39.5], // continental US
      zoom: 4,
      attributionControl: false,
    });

    map.current.addControl(new maplibregl.NavigationControl(), "bottom-right");
    map.current.addControl(
      new maplibregl.AttributionControl({ compact: true }),
      "bottom-left"
    );

    map.current.on("load", () => {
      // — Shared GeoJSON source
      map.current.addSource("live", {
        type: "geojson",
        data: { type: "FeatureCollection", features: [] },
      });

      // — Aircraft layer (red glow circles)
      map.current.addLayer({
        id: "aircraft-layer",
        type: "circle",
        source: "live",
        filter: ["==", ["get", "category"], "aircraft"],
        paint: {
          "circle-radius": ["interpolate", ["linear"], ["zoom"], 3, 4, 10, 10],
          "circle-color": "#ff4444",
          "circle-opacity": 0.9,
          "circle-stroke-width": 1.5,
          "circle-stroke-color": "#ff8888",
        },
      });

      // — Vehicle / detection layer (cyan)
      map.current.addLayer({
        id: "vehicle-layer",
        type: "circle",
        source: "live",
        filter: ["!=", ["get", "category"], "aircraft"],
        paint: {
          "circle-radius": 7,
          "circle-color": "#00e5ff",
          "circle-opacity": 0.85,
          "circle-stroke-width": 1.5,
          "circle-stroke-color": "#80ffff",
        },
      });

      // — Popups for aircraft
      map.current.on("click", "aircraft-layer", (e) => {
        const props = e.features[0].properties;
        const coords = e.features[0].geometry.coordinates.slice();
        new maplibregl.Popup({ className: "geo-popup", maxWidth: "260px" })
          .setLngLat(coords)
          .setHTML(
            `<div class="popup-inner">
              <div class="popup-badge aircraft-badge">✈ AIRCRAFT</div>
              <table class="popup-table">
                <tr><th>Callsign</th><td>${props.callsign || "—"}</td></tr>
                <tr><th>Altitude</th><td>${props.altitude != null ? Math.round(props.altitude) + " m" : "—"}</td></tr>
                <tr><th>Velocity</th><td>${props.velocity != null ? Math.round(props.velocity) + " m/s" : "—"}</td></tr>
                <tr><th>Heading</th><td>${props.heading != null ? Math.round(props.heading) + "°" : "—"}</td></tr>
              </table>
            </div>`
          )
          .addTo(map.current);
      });

      // — Popups for vehicles
      map.current.on("click", "vehicle-layer", (e) => {
        const props = e.features[0].properties;
        const coords = e.features[0].geometry.coordinates.slice();
        new maplibregl.Popup({ className: "geo-popup", maxWidth: "220px" })
          .setLngLat(coords)
          .setHTML(
            `<div class="popup-inner">
              <div class="popup-badge vehicle-badge">🚗 DETECTION</div>
              <table class="popup-table">
                <tr><th>Category</th><td>${props.category}</td></tr>
                <tr><th>Confidence</th><td>${(props.confidence * 100).toFixed(1)}%</td></tr>
                <tr><th>Location</th><td>${props.estimated_lat?.toFixed(4)}, ${props.estimated_lon?.toFixed(4)}</td></tr>
              </table>
            </div>`
          )
          .addTo(map.current);
      });

      // — Cursor pointer on hover
      ["aircraft-layer", "vehicle-layer"].forEach((layerId) => {
        map.current.on("mouseenter", layerId, () => {
          map.current.getCanvas().style.cursor = "pointer";
        });
        map.current.on("mouseleave", layerId, () => {
          map.current.getCanvas().style.cursor = "";
        });
      });
    });

    connectWS();

    return () => {
      clearTimeout(retryTimer.current);
      wsRef.current?.close();
      map.current?.remove();
    };
  }, [connectWS]);

  // ── Render ──────────────────────────────────────────────────────────────── //
  return (
    <div className="app-shell">
      {/* Map canvas */}
      <div ref={mapContainer} className="map-canvas" />

      {/* Header bar */}
      <header className="top-bar">
        <div className="logo">
          <span className="logo-icon">🌍</span>
          <span className="logo-text">OpenGeoTracker</span>
        </div>
        <div className={`status-badge ${connected ? "status-connected" : "status-disconnected"}`}>
          <span className="status-dot" />
          {connected ? "Connected" : "Reconnecting…"}
        </div>
      </header>

      {/* Stats sidebar */}
      <aside className="sidebar">
        <h2 className="sidebar-title">Live Intelligence</h2>

        <div className="stat-card aircraft-card">
          <div className="stat-icon">✈</div>
          <div className="stat-body">
            <div className="stat-value">{aircraftCount.toLocaleString()}</div>
            <div className="stat-label">Aircraft Tracked</div>
          </div>
        </div>

        <div className="stat-card vehicle-card">
          <div className="stat-icon">🚗</div>
          <div className="stat-body">
            <div className="stat-value">{vehicleCount.toLocaleString()}</div>
            <div className="stat-label">Vehicle Detections</div>
          </div>
        </div>

        <div className="stat-card neutral-card">
          <div className="stat-icon">📡</div>
          <div className="stat-body">
            <div className="stat-value">{totalMessages}</div>
            <div className="stat-label">Data Cycles</div>
          </div>
        </div>

        <div className="update-time">
          {lastUpdate ? (
            <>
              <span className="update-label">Last update</span>
              <span className="update-value">{formatTime(lastUpdate)}</span>
            </>
          ) : (
            <span className="update-label">Awaiting first update…</span>
          )}
        </div>

        <div className="legend">
          <div className="legend-item">
            <span className="legend-dot aircraft-dot" />
            Aircraft
          </div>
          <div className="legend-item">
            <span className="legend-dot vehicle-dot" />
            Vehicle / Person
          </div>
        </div>
      </aside>
    </div>
  );
}