import { useEffect, useState } from "react";
import { Activity, Leaf, Car, Radio } from "lucide-react";
import "./App.css";
import LiveSimulation from "./LiveSimulation";

function App() {
  const [summary, setSummary] = useState(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    const controller = new AbortController();

    async function loadDashboard() {
      try {
        const response = await fetch(
          "http://127.0.0.1:8000/api/dashboard/summary",
          { signal: controller.signal }
        );

        if (!response.ok) {
          throw new Error("Dashboard API request failed");
        }

        const data = await response.json();
        setSummary(data);
        setError(false);
      } catch (err) {
        if (err.name !== "AbortError") {
          setError(true);
        }
      }
    }

    loadDashboard();

    return () => controller.abort();
  }, []);

  const systemStatus = error
    ? "Disconnected"
    : summary?.system_status ?? "Checking...";

  const simulationStatus =
    summary?.simulation?.description ?? "Loading simulation status...";

  const agentStatus =
    summary?.rl_agent?.description ?? "Loading agent status...";

  return (
    <main className="dashboard">
      <header className="topbar">
        <div className="brand">
          <Leaf size={32} />
          <div className="brand-text">
            <h1>EcoTwin</h1>
            <p>Urban Carbon Dispersal Intelligence</p>
          </div>
        </div>

        <span className={`status ${error ? "status-error" : ""}`}>
          <Radio size={16} />
          {systemStatus}
        </span>
      </header>

      <section className="welcome">
        <p className="eyebrow">SMART CITY DIGITAL TWIN</p>
        <h2>Building cleaner, smarter cities.</h2>
        <p>
          An intelligent traffic management system that balances
          urban mobility with environmental health.
        </p>
      </section>

      <section className="metrics">
        <article>
          <Car />
          <h3>Traffic Simulation</h3>
          <p>{simulationStatus}</p>
        </article>

        <article>
          <Leaf />
          <h3>Carbon Monitoring</h3>
          <p>
            {summary?.metrics?.co2_emissions_grams == null
              ? "Awaiting emissions data"
              : `${summary.metrics.co2_emissions_grams} g CO2`}
          </p>
        </article>

        <article>
          <Activity />
          <h3>RL Intelligence</h3>
          <p>{agentStatus}</p>
        </article>
      </section>

      <section className="map-placeholder">
        <h3>City Simulation Map</h3>
        <p>
          Interactive urban traffic visualization will appear here.
        </p>
        <span className="map-caption">
          SUMO integration is planned for the next development milestone.
        </span>
      </section>
      <LiveSimulation />
    </main>
  );
}

export default App;
