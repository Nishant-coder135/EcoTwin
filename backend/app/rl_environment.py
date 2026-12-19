from pathlib import Path
import uuid

import gymnasium as gym
import numpy as np
import sumolib
import traci
from gymnasium import spaces


PROJECT_ROOT = Path(__file__).resolve().parents[2]
SUMO_CONFIG = (
    PROJECT_ROOT
    / "simulation"
    / "config"
    / "ecotwin_tls.sumocfg"
)


class EcoTwinEnv(gym.Env):
    """
    Gymnasium environment for multi-objective traffic signal control.

    Actions:
        0: Prefer movement group A.
        1: Prefer movement group B.

    Observations:
        Active vehicles, average waiting time, average speed,
        step CO2, cumulative CO2, signal phase and simulation time.
    """

    metadata = {"render_modes": []}

    def __init__(
        self,
        config_path=SUMO_CONFIG,
        tls_id="B1",
        decision_interval=5,
        max_simulation_steps=600,
        wait_weight=0.5,
        co2_weight=0.5,
    ):
        super().__init__()

        self.config_path = Path(config_path).resolve()
        self.tls_id = tls_id
        self.decision_interval = int(decision_interval)
        self.max_simulation_steps = int(max_simulation_steps)

        self.wait_weight = float(wait_weight)
        self.co2_weight = float(co2_weight)

        if self.decision_interval < 1:
            raise ValueError("decision_interval must be positive.")

        if self.max_simulation_steps < 1:
            raise ValueError("max_simulation_steps must be positive.")

        if self.wait_weight < 0 or self.co2_weight < 0:
            raise ValueError("Reward weights cannot be negative.")

        if self.wait_weight + self.co2_weight == 0:
            raise ValueError("At least one reward weight must be positive.")

        self.action_space = spaces.Discrete(2)

        self.observation_space = spaces.Box(
            low=0.0,
            high=1.0,
            shape=(7,),
            dtype=np.float32,
        )

        self.connection = None
        self.connection_label = None
        self.total_co2_grams = 0.0
        self.elapsed_steps = 0
        self.current_green = 0
        self.entered_vehicle_ids = set()
        self.completed_vehicles = 0
        self.stopped_vehicle_seconds = 0.0
        self.vehicle_seconds = 0.0
        self.speed_distance = 0.0

    def _record_traffic_metrics(self):
        """Accumulate vehicle-level traffic metrics for one SUMO step."""

        delta_seconds = self.connection.simulation.getDeltaT()

        departed_ids = self.connection.simulation.getDepartedIDList()
        arrived_ids = self.connection.simulation.getArrivedIDList()

        self.entered_vehicle_ids.update(departed_ids)
        self.completed_vehicles += len(arrived_ids)

        vehicle_ids = self.connection.vehicle.getIDList()

        speeds = [
            self.connection.vehicle.getSpeed(vehicle_id)
            for vehicle_id in vehicle_ids
        ]

        stopped_count = sum(speed < 0.1 for speed in speeds)

        self.vehicle_seconds += len(vehicle_ids) * delta_seconds
        self.stopped_vehicle_seconds += stopped_count * delta_seconds
        self.speed_distance += sum(speeds) * delta_seconds

    def _install_rl_program(self):
        """Replace the actuated program with a static RL-controlled program."""

        phases = [
            traci.trafficlight.Phase(
                1000000, "GGGggrrrrrGGGggrrrrr"
            ),
            traci.trafficlight.Phase(
                3, "yyyyyrrrrryyyyyrrrrr"
            ),
            traci.trafficlight.Phase(
                1000000, "rrrrrGGGggrrrrrGGGgg"
            ),
            traci.trafficlight.Phase(
                3, "rrrrryyyyyrrrrryyyyy"
            ),
        ]

        logic = traci.trafficlight.Logic(
            "ecotwin_rl",
            0,
            0,
            phases,
        )

        self.connection.trafficlight.setProgramLogic(
            self.tls_id,
            logic,
        )

        self.connection.trafficlight.setProgram(
            self.tls_id,
            "ecotwin_rl",
        )

        self.connection.trafficlight.setPhase(self.tls_id, 0)
        self.current_green = 0

    def _switch_green(self, target_green):
        """Switch directions through yellow without exceeding the episode limit."""

        self._transition_co2_grams = 0.0

        if target_green == self.current_green:
            return True

        yellow_phase = 1 if self.current_green == 0 else 3

        self.connection.trafficlight.setPhase(
            self.tls_id,
            yellow_phase,
        )

        remaining_steps = max(
            0,
            self.max_simulation_steps - self.elapsed_steps,
        )
        transition_steps = min(3, remaining_steps)

        for _ in range(transition_steps):
            self.connection.simulationStep()
            self.elapsed_steps += 1
            self._record_traffic_metrics()

            for vehicle_id in self.connection.vehicle.getIDList():
                co2_rate_mg_s = (
                    self.connection.vehicle.getCO2Emission(vehicle_id)
                )
                self._transition_co2_grams += (
                    co2_rate_mg_s
                    * self.connection.simulation.getDeltaT()
                    / 1000.0
                )

        if transition_steps < 3:
            return False

        target_phase = 0 if target_green == 0 else 2

        self.connection.trafficlight.setPhase(
            self.tls_id,
            target_phase,
        )

        self.current_green = target_green
        return True

    def _get_observation(self):
        vehicle_api = self.connection.vehicle
        vehicle_ids = vehicle_api.getIDList()

        waiting_times = []
        speeds = []

        for vehicle_id in vehicle_ids:
            waiting_times.append(
                vehicle_api.getWaitingTime(vehicle_id)
            )
            speeds.append(
                vehicle_api.getSpeed(vehicle_id)
            )

        vehicle_count = len(vehicle_ids)

        mean_wait = (
            float(np.mean(waiting_times))
            if waiting_times else 0.0
        )

        mean_speed = (
            float(np.mean(speeds))
            if speeds else 0.0
        )

        phase = self.connection.trafficlight.getPhase(
            self.tls_id
        )

        simulation_time = self.connection.simulation.getTime()

        observation = np.array(
            [
                min(vehicle_count / 300.0, 1.0),
                min(mean_wait / 600.0, 1.0),
                min(mean_speed / 13.89, 1.0),
                min(self._last_step_co2 / 1000.0, 1.0),
                min(self.total_co2_grams / 100000.0, 1.0),
                min(phase / 3.0, 1.0),
                min(simulation_time / 600.0, 1.0),
            ],
            dtype=np.float32,
        )

        return observation

    def reset(self, *, seed=None, options=None):
        super().reset(seed=seed)

        self.close()

        if not self.config_path.exists():
            raise FileNotFoundError(
                f"SUMO config not found: {self.config_path}"
            )

        self.total_co2_grams = 0.0
        self.elapsed_steps = 0
        self._last_step_co2 = 0.0
        self._transition_co2_grams = 0.0
        self.entered_vehicle_ids = set()
        self.completed_vehicles = 0
        self.stopped_vehicle_seconds = 0.0
        self.vehicle_seconds = 0.0
        self.speed_distance = 0.0

        self.connection_label = f"ecotwin_rl_{uuid.uuid4().hex[:8]}"

        binary = sumolib.checkBinary("sumo")

        command = [
            binary,
            "-c", str(self.config_path),
            "--device.emissions.probability", "1",
            "--no-step-log", "true",
        ]

        if seed is not None:
            command.extend(["--seed", str(int(seed))])

        traci.start(
            command,
            label=self.connection_label,
        )

        self.connection = traci.getConnection(
            self.connection_label
        )

        try:
            self._install_rl_program()
        except Exception:
            self.close()
            raise

        observation = self._get_observation()

        info = {
            "simulation_time": self.connection.simulation.getTime(),
            "traffic_light": self.tls_id,
            "active_green_group": self.current_green,
            "total_co2_grams": self.total_co2_grams,
        }

        return observation, info

    def step(self, action):
        if self.connection is None:
            raise RuntimeError("Call reset() before step().")

        if not self.action_space.contains(action):
            raise ValueError(f"Invalid action: {action}")

        target_green = int(action)
        # Capture cumulative metrics before this decision interval.
        vehicle_seconds_before = self.vehicle_seconds
        stopped_seconds_before = self.stopped_vehicle_seconds
        self._switch_green(target_green)

        step_co2_grams = self._transition_co2_grams

        remaining_steps = min(
            self.decision_interval,
            self.max_simulation_steps - self.elapsed_steps,
        )

        for _ in range(remaining_steps):
            self.connection.simulationStep()
            self.elapsed_steps += 1
            self._record_traffic_metrics()

            for vehicle_id in self.connection.vehicle.getIDList():
                co2_rate_mg_s = (
                    self.connection.vehicle.getCO2Emission(
                        vehicle_id
                    )
                )

                delta_seconds = (
                    self.connection.simulation.getDeltaT()
                )

                step_co2_grams += (
                    co2_rate_mg_s * delta_seconds / 1000.0
                )

        self._last_step_co2 = step_co2_grams
        self.total_co2_grams += step_co2_grams

        observation = self._get_observation()

        vehicle_ids = self.connection.vehicle.getIDList()

        waiting_times = [
            self.connection.vehicle.getWaitingTime(vehicle_id)
            for vehicle_id in vehicle_ids
        ]

        mean_wait = (
            float(np.mean(waiting_times))
            if waiting_times else 0.0
        )

                # Calculate metrics accumulated during this decision interval.
        interval_vehicle_seconds = (
            self.vehicle_seconds - vehicle_seconds_before
        )

        interval_stopped_seconds = (
            self.stopped_vehicle_seconds - stopped_seconds_before
        )

        # Fraction of observed vehicle time spent stopped.
        congestion_ratio = (
            interval_stopped_seconds / interval_vehicle_seconds
            if interval_vehicle_seconds > 0
            else 0.0
        )

        # CO2 emitted per observed vehicle-second.
        co2_intensity = (
            step_co2_grams / interval_vehicle_seconds
            if interval_vehicle_seconds > 0
            else 0.0
        )

        # Initial normalization reference: 2 grams per vehicle-second.
        co2_reference_intensity = 3.0

        normalized_congestion = min(
            max(congestion_ratio, 0.0),
            1.0,
        )

        normalized_co2 = min(
            max(co2_intensity / co2_reference_intensity, 0.0),
            1.0,
        )

        weight_total = self.wait_weight + self.co2_weight

        if weight_total <= 0:
            raise ValueError("Reward weights must have a positive sum.")

        reward = -(
            self.wait_weight * normalized_congestion
            + self.co2_weight * normalized_co2
        ) / weight_total

        terminated = (
            self.elapsed_steps >= self.max_simulation_steps
            or self.connection.simulation.getMinExpectedNumber() == 0
        )

        truncated = False

        info = {
            "simulation_time": self.connection.simulation.getTime(),
            "active_vehicles": len(vehicle_ids),
            "average_wait_seconds": mean_wait,
            "step_co2_grams": step_co2_grams,
            "total_co2_grams": self.total_co2_grams,
            "active_green_group": self.current_green,
            "traffic_light_phase": self.connection.trafficlight.getPhase(self.tls_id),
            "entered_vehicles": len(self.entered_vehicle_ids),
            "completed_vehicles": self.completed_vehicles,
            "total_vehicle_distance_m": self.speed_distance,
            "stopped_vehicle_seconds": self.stopped_vehicle_seconds,
            "average_stopped_seconds_per_vehicle": (
                self.stopped_vehicle_seconds
                / len(self.entered_vehicle_ids)
                if self.entered_vehicle_ids else 0.0
            ),
            "average_speed_mps": (
                self.speed_distance / self.vehicle_seconds
                if self.vehicle_seconds > 0 else 0.0
            ),
            "interval_vehicle_seconds": interval_vehicle_seconds,
            "interval_stopped_vehicle_seconds": interval_stopped_seconds,
            "congestion_ratio": congestion_ratio,
            "co2_intensity_g_per_vehicle_second": co2_intensity,
            "normalized_congestion": normalized_congestion,
            "normalized_co2": normalized_co2,
        }

        return observation, float(reward), terminated, truncated, info

    def close(self):
        if self.connection is not None:
            try:
                self.connection.close()
            finally:
                self.connection = None
