
import { useEffect, useState } from "react";
import { Activity, Leaf, Car, Radio } from "lucide-react";
import "./App.css";

function App() {
  const [backendStatus, setBackendStatus] = useState("Checking...");

  useEffect(() => {
    fetch("http://127.0.0.1:8000/api/health")
      .then((response) => response.json())
      .then((data) => {
        setBackendStatus(data.status);
      })
      .catch(() => {
        setBackendStatus("Disconnected");
      });
  }, []);

  return (
    <main className="dashboard">
      <header>
        <div className="brand">
          <Leaf size={30} />
          <div>
            <h1>EcoTwin</h1>
            <p>Urban Carbon Dispersal Intelligence</p>
          </div>
        </div>

        <span className="status">
          <Radio size={16} />
          {backendStatus}
        </span>
      </header>

      <section className="welcome">
        <p className="eyebrow">SMART CITY DIGITAL TWIN</p>
        <h2>Building cleaner, smarter cities.</h2>
        <p>
          An intelligent traffic management system that
          balances urban mobility with environmental health.
        </p>
      </section>

      <section className="metrics">
        <article>
          <Car />
          <h3>Traffic Simulation</h3>
          <p>Awaiting SUMO integration</p>
        </article>

        <article>
          <Leaf />
          <h3>Carbon Monitoring</h3>
          <p>Awaiting emissions data</p>
        </article>

        <article>
          <Activity />
          <h3>RL Intelligence</h3>
          <p>Awaiting agent training</p>
        </article>
      </section>

      <section className="map-placeholder">
        <h3>City Simulation Map</h3>
        <p>Interactive urban traffic visualization will appear here.</p>
      </section>
    </main>
  );
}

export default App;
