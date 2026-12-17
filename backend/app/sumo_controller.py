
import os
from pathlib import Path

import sumolib
import traci


PROJECT_ROOT = Path(__file__).resolve().parents[2]
SUMO_CONFIG = PROJECT_ROOT / "simulation" / "config" / "ecotwin_tls.sumocfg"


class SUMOController:
    """Controls a SUMO simulation and collects live traffic/emissions data."""

    def __init__(self, config_path=SUMO_CONFIG, use_gui=False):
        self.config_path = Path(config_path).resolve()
        self.use_gui = use_gui
        self.connection = None
        self.total_co2_grams = 0.0

    def start(self):
        if self.connection is not None:
            raise RuntimeError("SUMO simulation is already running.")

        if not self.config_path.exists():
            raise FileNotFoundError(
                f"SUMO configuration not found: {self.config_path}"
            )

        binary = sumolib.checkBinary(
            "sumo-gui" if self.use_gui else "sumo"
        )

        command = [
            binary,
            "-c", str(self.config_path),
            "--device.emissions.probability", "1",
            "--no-step-log", "true",
        ]

        traci.start(command)
        self.connection = traci.getConnection("default")

        return self.get_snapshot()

    def step(self):
        if self.connection is None:
            raise RuntimeError("Start the SUMO simulation first.")

        self.connection.simulationStep()

        vehicle_ids = self.connection.vehicle.getIDList()
        vehicles = []
        step_co2_grams = 0.0
        waiting_times = []

        for vehicle_id in vehicle_ids:
            vehicle_api = self.connection.vehicle

            x, y = vehicle_api.getPosition(vehicle_id)
            speed = vehicle_api.getSpeed(vehicle_id)
            waiting = vehicle_api.getWaitingTime(vehicle_id)

            # SUMO reports CO2 emission rate in mg/s.
            co2_rate_mg_s = vehicle_api.getCO2Emission(vehicle_id)
            step_co2_grams += (
                co2_rate_mg_s * self.connection.simulation.getDeltaT()
                / 1000.0
            )

            waiting_times.append(waiting)

            vehicles.append({
                "id": vehicle_id,
                "x": x,
                "y": y,
                "speed_mps": speed,
                "waiting_seconds": waiting,
                "co2_rate_mg_s": co2_rate_mg_s,
            })

        self.total_co2_grams += step_co2_grams

        traffic_lights = []
        for light_id in self.connection.trafficlight.getIDList():
            traffic_lights.append({
                "id": light_id,
                "state": self.connection.trafficlight.getRedYellowGreenState(
                    light_id
                ),
            })

        average_wait = (
            sum(waiting_times) / len(waiting_times)
            if waiting_times else 0.0
        )

        return {
            "simulation_time": self.connection.simulation.getTime(),
            "active_vehicles": len(vehicle_ids),
            "average_wait_seconds": average_wait,
            "step_co2_grams": step_co2_grams,
            "total_co2_grams": self.total_co2_grams,
            "vehicles": vehicles,
            "traffic_lights": traffic_lights,
        }

    def get_snapshot(self):
        if self.connection is None:
            raise RuntimeError("Start the SUMO simulation first.")

        return {
            "simulation_time": self.connection.simulation.getTime(),
            "active_vehicles": self.connection.vehicle.getIDCount(),
            "total_co2_grams": self.total_co2_grams,
        }

    def close(self):
        if self.connection is not None:
            try:
                self.connection.close()
            finally:
                self.connection = None
