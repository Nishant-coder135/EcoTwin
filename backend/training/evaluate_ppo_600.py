
from pathlib import Path
import sys
import os

BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

import ray
import torch
from ray import tune
from ray.rllib.algorithms.algorithm import Algorithm
from ray.rllib.core.columns import Columns

from app.rl_environment import EcoTwinEnv


PROJECT_ROOT = BACKEND_ROOT.parent
CHECKPOINT_PATH = PROJECT_ROOT / "checkpoints" / "ppo_ecotwin_v2"

ENV_CONFIG = {
    "config_path": Path(os.environ.get("ECOTWIN_SUMO_CONFIG", str(BACKEND_ROOT.parent / "simulation" / "config" / "ecotwin_tls.sumocfg"))),
    "decision_interval": 5,
    "max_simulation_steps": 600,
    "wait_weight": 0.5,
    "co2_weight": 0.5,
}

SEEDS = list(range(42, 52))


def evaluate_episode(module, episode_number, seed):
    env = EcoTwinEnv(**ENV_CONFIG)

    try:
        observation, _ = env.reset(seed=seed)

        total_reward = 0.0
        decisions = 0

        terminated = False
        truncated = False
        info = {}

        while not (terminated or truncated):
            observation_tensor = torch.as_tensor(
                observation,
                dtype=torch.float32,
            ).unsqueeze(0)

            inference_output = module.forward_inference({
                Columns.OBS: observation_tensor,
            })

            action_logits = inference_output[
                Columns.ACTION_DIST_INPUTS
            ]

            action = int(
                torch.argmax(action_logits, dim=-1).item()
            )

            observation, reward, terminated, truncated, info = (
                env.step(action)
            )

            total_reward += float(reward)
            decisions += 1

        return {
            "episode": episode_number,
            "seed": seed,
            "simulation_time": info["simulation_time"],
            "decisions": decisions,
            "total_reward": total_reward,
            "total_co2_grams": info["total_co2_grams"],
            "total_vehicle_distance_km": (
                info["total_vehicle_distance_m"] / 1000.0
            ),
            "co2_grams_per_vehicle_km": (
                info["total_co2_grams"]
                / (info["total_vehicle_distance_m"] / 1000.0)
                if info["total_vehicle_distance_m"] > 0
                else 0.0
            ),
            "entered_vehicles": info["entered_vehicles"],
            "completed_vehicles": info["completed_vehicles"],
            "stopped_vehicle_seconds": info["stopped_vehicle_seconds"],
            "observed_stopped_seconds_per_entered_vehicle": (
                info["average_stopped_seconds_per_vehicle"]
            ),
            "average_speed_mps": info["average_speed_mps"],
        }

    finally:
        env.close()


def print_summary(results):
    metric_keys = [
        "total_co2_grams",
        "entered_vehicles",
        "completed_vehicles",
        "stopped_vehicle_seconds",
        "observed_stopped_seconds_per_entered_vehicle",
        "average_speed_mps",
        "simulation_time",
        "total_vehicle_distance_km",
        "co2_grams_per_vehicle_km",
    ]

    print("\nPPO EVALUATION SUMMARY")

    for key in metric_keys:
        mean_value = sum(r[key] for r in results) / len(results)
        print(f"Mean {key}: {mean_value:.4f}")
    
    total_co2 = sum(
        result["total_co2_grams"] for result in results
    )

    total_distance = sum(
        result["total_vehicle_distance_km"] for result in results
    )

    pooled_intensity = (
        total_co2 / total_distance
        if total_distance > 0
        else 0.0
    )

    print(
        f"Pooled CO2 intensity: {pooled_intensity:.4f} g/km"
    )


def main():
    if not CHECKPOINT_PATH.exists():
        raise FileNotFoundError(
            f"PPO checkpoint not found: {CHECKPOINT_PATH}"
        )

    tune.register_env(
        "EcoTwin-v0",
        lambda env_config: EcoTwinEnv(**env_config),
    )

    algorithm = None

    ray.init(
        num_cpus=2,
        include_dashboard=False,
        log_to_driver=False,
    )

    try:
        print("Loading trained PPO checkpoint...")
        algorithm = Algorithm.from_checkpoint(str(CHECKPOINT_PATH))
        module = algorithm.get_module()

        print("Checkpoint loaded successfully.")
        print("RLModule loaded successfully.\n")

        results = []

        for episode_number, seed in enumerate(SEEDS, start=1):
            result = evaluate_episode(
                module,
                episode_number,
                seed,
            )
            results.append(result)

            print(f"Episode {episode_number}")
            for key, value in result.items():
                print(f"  {key}: {value}")
            print("-" * 45)

        print_summary(results)

    finally:
        if algorithm is not None:
            algorithm.stop()

        ray.shutdown()
        print("\nRay shut down successfully.")


if __name__ == "__main__":
    main()



