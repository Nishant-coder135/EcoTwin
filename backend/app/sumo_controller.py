from pathlib import Path

import numpy as np
import torch

from app.rl_environment import EcoTwinEnv


PROJECT_ROOT = Path(__file__).resolve().parents[2]
CHECKPOINT_PATH = PROJECT_ROOT / "checkpoints" / "ppo_ecotwin_v2"
SUMO_CONFIG = PROJECT_ROOT / "simulation" / "config" / "ecotwin_tls.sumocfg"


class SUMOController:
    """Runs SUMO using the trained EcoTwin PPO v2 policy."""

    def __init__(self, config_path=SUMO_CONFIG, use_gui=False):
        self.config_path = Path(config_path).resolve()
        self.use_gui = use_gui

        self.env = None
        self.algorithm = None
        self.module = None

        self.ray = None
        self.owns_ray = False

        self.observation = None
        self.last_info = {}
        self.last_action = None
        self.last_reward = 0.0
        self.decision_count = 0
        self.finished = False

    def start(self):
        if self.env is not None:
            raise RuntimeError("Simulation is already running.")

        if not CHECKPOINT_PATH.exists():
            raise FileNotFoundError(
                f"PPO v2 checkpoint not found: {CHECKPOINT_PATH}"
            )

        if not self.config_path.exists():
            raise FileNotFoundError(
                f"SUMO configuration not found: {self.config_path}"
            )

        try:
            import ray
            from ray import tune
            from ray.rllib.algorithms.algorithm import Algorithm

            self.ray = ray

            if not ray.is_initialized():
                ray.init(
                    num_cpus=2,
                    include_dashboard=False,
                    log_to_driver=False,
                )
                self.owns_ray = True

            # Register the environment before restoring the RLlib checkpoint.
            tune.register_env(
                "EcoTwin-v0",
                lambda env_config: EcoTwinEnv(**env_config),
            )

            print("Loading EcoTwin PPO v2 checkpoint...")

            self.algorithm = Algorithm.from_checkpoint(
                str(CHECKPOINT_PATH)
            )

            self.module = self.algorithm.get_module()

            print("PPO v2 checkpoint loaded successfully.")

            self.env = EcoTwinEnv(
                config_path=self.config_path,
                tls_id="B1",
                decision_interval=5,
                max_simulation_steps=600,
                wait_weight=0.5,
                co2_weight=0.5,
            )

            self.observation, self.last_info = self.env.reset(
                seed=42
            )

            self.finished = False

            print("SUMO environment initialized.")
            print("PPO v2 is ready to control traffic light B1.")

            return self.get_snapshot()

        except Exception:
            self.close()
            raise

    def _predict_action(self):
        observation_tensor = torch.as_tensor(
            self.observation,
            dtype=torch.float32,
        ).unsqueeze(0)

        inference_output = self.module.forward_inference({
            "obs": observation_tensor,
        })

        action_logits = inference_output["action_dist_inputs"]

        action = int(
            torch.argmax(action_logits, dim=-1).item()
        )

        return action

    def step(self):
        if self.env is None:
            raise RuntimeError("Start the simulation first.")

        if self.finished:
            return self.get_snapshot()

        # Use the trained policy to select the next traffic-light action.
        action = self._predict_action()

        (
            self.observation,
            reward,
            terminated,
            truncated,
            self.last_info,
        ) = self.env.step(action)

        self.last_action = action
        self.last_reward = float(reward)
        self.decision_count += 1

        self.finished = bool(terminated or truncated)

        return self.get_snapshot()

    def get_snapshot(self):
        if self.env is None or self.env.connection is None:
            raise RuntimeError("SUMO environment is not running.")

        connection = self.env.connection

        vehicle_ids = connection.vehicle.getIDList()
        vehicles = []
        waiting_times = []

        for vehicle_id in vehicle_ids:
            vehicle_api = connection.vehicle

            x, y = vehicle_api.getPosition(vehicle_id)
            speed = vehicle_api.getSpeed(vehicle_id)
            waiting = vehicle_api.getWaitingTime(vehicle_id)
            co2_rate = vehicle_api.getCO2Emission(vehicle_id)

            waiting_times.append(waiting)

            vehicles.append({
                "id": vehicle_id,
                "x": x,
                "y": y,
                "speed_mps": speed,
                "waiting_seconds": waiting,
                "co2_rate_mg_s": co2_rate,
            })

        traffic_lights = []

        for light_id in connection.trafficlight.getIDList():
            traffic_lights.append({
                "id": light_id,
                "state": (
                    connection.trafficlight
                    .getRedYellowGreenState(light_id)
                ),
                "phase": connection.trafficlight.getPhase(light_id),
            })

        average_wait = (
            sum(waiting_times) / len(waiting_times)
            if waiting_times else 0.0
        )

        return {
            "simulation_time": connection.simulation.getTime(),
            "active_vehicles": len(vehicle_ids),
            "average_wait_seconds": average_wait,

            "step_co2_grams": self.last_info.get(
                "step_co2_grams", 0.0
            ),
            "total_co2_grams": self.last_info.get(
                "total_co2_grams", 0.0
            ),

            "vehicles": vehicles,
            "traffic_lights": traffic_lights,

            # Reinforcement learning metrics.
            "rl_enabled": True,
            "rl_model": "PPO v2",
            "rl_action": self.last_action,
            "rl_action_label": (
                f"Movement Group {'A' if self.last_action == 0 else 'B'}"
                if self.last_action is not None
                else "Waiting for first decision"
            ),
            "rl_reward": self.last_reward,
            "rl_decision_count": self.decision_count,

            # Environment performance metrics.
            "congestion_ratio": self.last_info.get(
                "congestion_ratio", 0.0
            ),
            "co2_intensity_g_per_vehicle_second": (
                self.last_info.get(
                    "co2_intensity_g_per_vehicle_second", 0.0
                )
            ),
            "average_speed_mps": self.last_info.get(
                "average_speed_mps", 0.0
            ),
            "entered_vehicles": self.last_info.get(
                "entered_vehicles", 0
            ),
            "completed_vehicles": self.last_info.get(
                "completed_vehicles", 0
            ),
            "finished": self.finished,
        }

    def close(self):
        if self.env is not None:
            try:
                self.env.close()
            except Exception as exc:
                print(f"Environment shutdown warning: {exc}")
            finally:
                self.env = None

        if self.algorithm is not None:
            try:
                self.algorithm.stop()
            except Exception as exc:
                print(f"RLlib shutdown warning: {exc}")
            finally:
                self.algorithm = None
                self.module = None

        if self.ray is not None and self.owns_ray:
            try:
                if self.ray.is_initialized():
                    self.ray.shutdown()
            finally:
                self.owns_ray = False

        self.observation = None