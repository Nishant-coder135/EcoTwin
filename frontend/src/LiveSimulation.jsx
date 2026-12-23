
import { useEffect, useRef, useState } from "react";
import {
  Activity,
  Car,
  Cloud,
  Radio,
  Play,
  Square,
  TrafficCone,
} from "lucide-react";
import "./LiveSimulation.css";

const API = "http://127.0.0.1:8000";
const WS = "ws://127.0.0.1:8000/api/simulation/ws/live";

function Metric({ icon: Icon, label, value, unit }) {
  return (
    <div className="live-metric">
      <div className="live-metric-heading">
        <Icon size={18} />
        <span>{label}</span>
      </div>
      <div className="live-metric-value">
        {value} <small>{unit}</small>
      </div>
    </div>
  );
}

export default function LiveSimulation() {
  const socketRef = useRef(null);

  const [status, setStatus] = useState("stopped");
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    return () => {
      socketRef.current?.close();
    };
  }, []);

  async function startSimulation() {
    setError("");
    setData(null);
    setStatus("starting");

    try {
      const response = await fetch(`${API}/api/simulation/start`, {
        method: "POST",
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.detail || "Could not start SUMO.");
      }

      setStatus("connecting");

      const socket = new WebSocket(WS);
      socketRef.current = socket;

      socket.onopen = () => {
        setStatus("running");
      };

      socket.onmessage = (event) => {
        const message = JSON.parse(event.data);

        if (message.type === "simulation_update") {
          setData(message.data);
        } else if (
          message.type === "simulation_error" ||
          message.type === "error"
        ) {
          setError(message.message);
          setStatus("error");
        } else if (message.type === "simulation_stopped") {
          setStatus("stopped");
        }
      };

      socket.onerror = () => {
        setError("WebSocket connection failed. Check the backend.");
        setStatus("error");
      };

      socket.onclose = () => {
        setStatus((current) =>
          current === "running" ? "disconnected" : current
        );
      };
    } catch (err) {
      setError(err.message);
      setStatus("error");
    }
  }

  async function stopSimulation() {
    setStatus("stopping");
    setError("");

    try {
      const response = await fetch(`${API}/api/simulation/stop`, {
        method: "POST",
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.detail || "Could not stop SUMO.");
      }

      socketRef.current?.close();
      socketRef.current = null;
      setStatus("stopped");
    } catch (err) {
      setError(err.message);
      setStatus("error");
    }
  }

  const running = status === "running";

  return (
    <section className="live-simulation">
      <div className="live-header">
        <div>
          <div className="live-title">
            <Activity size={21} />
            <h2>Live Urban Simulation</h2>
          </div>
          <p>Real-time traffic and carbon monitoring powered by SUMO.</p>
        </div>

        <div className={`live-status ${status}`}>
          <span />
          {status.toUpperCase()}
        </div>
      </div>

      <div className="live-controls">
        <button
          className="live-start"
          onClick={startSimulation}
          disabled={["starting", "connecting", "running", "stopping"].includes(status)}
        >
          <Play size={16} />
          Start Simulation
        </button>

        <button
          className="live-stop"
          onClick={stopSimulation}
          disabled={!["running", "connecting", "disconnected"].includes(status)}
        >
          <Square size={15} />
          Stop Simulation
        </button>
      </div>

      {error && <div className="live-error">{error}</div>}

      <div className="live-metrics-grid">
        <Metric
          icon={Car}
          label="Active Vehicles"
          value={data?.active_vehicles ?? "--"}
          unit="vehicles"
        />

        <Metric
          icon={Activity}
          label="Average Waiting"
          value={data ? data.average_wait_seconds.toFixed(2) : "--"}
          unit="seconds"
        />

        <Metric
          icon={Cloud}
          label="Latest CO₂"
          value={data ? data.step_co2_grams.toFixed(2) : "--"}
          unit="grams"
        />

        <Metric
          icon={Cloud}
          label="Total CO₂"
          value={data ? data.total_co2_grams.toFixed(2) : "--"}
          unit="grams"
        />
      </div>

      <div className="live-simulation-info">
        <span>
          Simulation time:{" "}
          <strong>
            {data ? `${data.simulation_time.toFixed(0)} s` : "--"}
          </strong>
        </span>

        <span>
          Vehicles tracked:{" "}
          <strong>{data?.vehicles?.length ?? 0}</strong>
        </span>

        <span>
          Traffic lights:{" "}
          <strong>{data?.traffic_lights?.length ?? 0}</strong>
        </span>

        <span>
          RL model:{" "}
          <strong>{data?.rl_model ?? "Not loaded"}</strong>
        </span>

        <span>
          PPO action:{" "}
          <strong>{data?.rl_action_label ?? "--"}</strong>
        </span>

        <span>
          PPO decisions:{" "}
          <strong>{data?.rl_decision_count ?? 0}</strong>
        </span>

        <span>
          Latest reward:{" "}
          <strong>
            {data ? data.rl_reward.toFixed(4) : "--"}
          </strong>
        </span>

        <span>
          Congestion ratio:{" "}
          <strong>
            {data ? `${(data.congestion_ratio * 100).toFixed(1)}%` : "--"}
          </strong>
        </span>
      </div>

      <div className="live-data-grid">
        <div className="live-data-panel">
          <h3><Car size={17} /> Live Vehicles</h3>

          {data?.vehicles?.length ? (
            <div className="live-table-wrapper">
              <table>
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Speed</th>
                    <th>Waiting</th>
                    <th>CO₂ rate</th>
                  </tr>
                </thead>
                <tbody>
                  {data.vehicles.slice(0, 8).map((vehicle) => (
                    <tr key={vehicle.id}>
                      <td>{vehicle.id}</td>
                      <td>{vehicle.speed_mps.toFixed(1)} m/s</td>
                      <td>{vehicle.waiting_seconds.toFixed(1)} s</td>
                      <td>{vehicle.co2_rate_mg_s.toFixed(1)} mg/s</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              {data.vehicles.length > 8 && (
                <p className="live-note">
                  Showing 8 of {data.vehicles.length} active vehicles.
                </p>
              )}
            </div>
          ) : (
            <p className="live-empty">Waiting for vehicle data...</p>
          )}
        </div>

        <div className="live-data-panel">
          <h3><TrafficCone size={17} /> Traffic Signals</h3>

          {data?.traffic_lights?.length ? (
            <div className="live-signal-list">
              {data.traffic_lights.map((light) => (
                <div className="live-signal" key={light.id}>
                  <span>{light.id}</span>
                  <strong>{light.state}</strong>
                </div>
              ))}
            </div>
          ) : (
            <p className="live-empty">Waiting for traffic signal data...</p>
          )}
        </div>
      </div>

      <div className="live-footer">
      <Radio size={15} />

      {running
        ? "PPO v2 is actively controlling traffic light B1 and streaming SUMO metrics."
        : status === "stopped" && data?.finished
          ? "PPO v2 simulation completed successfully."
          : "Start the simulation to activate PPO v2 and receive live data."}
    </div>
    </section>
  );
}
