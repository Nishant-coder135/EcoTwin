
from pathlib import Path
import sys
import os

BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

from app.rl_environment import EcoTwinEnv


ENV_CONFIG = {
    "config_path": Path(os.environ.get("ECOTWIN_SUMO_CONFIG", str(BACKEND_ROOT.parent / "simulation" / "config" / "ecotwin_tls.sumocfg"))),
    "decision_interval": 5,
    "max_simulation_steps": 600,
    "wait_weight": 0.5,
    "co2_weight": 0.5,
}

SEEDS = list(range(42, 52))
GREEN_DURATION_SECONDS = 20
YELLOW_DURATION_SECONDS = 3


def evaluate_episode(episode_number, seed):
    env = EcoTwinEnv(**ENV_CONFIG)

    try:
        observation, _ = env.reset(seed=seed)

        total_reward = 0.0
        decisions = 0

        current_group = 0
        green_started_at = 0.0
        simulation_time = 0.0

        terminated = False
        truncated = False
        info = {}

        while not (terminated or truncated):
            # Keep the current group green until its 20-second
            # green duration has elapsed.
            green_elapsed = simulation_time - green_started_at

            if green_elapsed >= GREEN_DURATION_SECONDS:
                action = 1 - current_group
            else:
                action = current_group

            previous_group = current_group

            observation, reward, terminated, truncated, info = (
                env.step(action)
            )

            total_reward += float(reward)
            decisions += 1
            simulation_time = info["simulation_time"]

            # A group change includes the environment's 3-second
            # yellow transition. The new green begins after yellow.
            if action != previous_group:
                current_group = action
                green_started_at = (
                    simulation_time - ENV_CONFIG["decision_interval"]
                )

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
        "total_vehicle_distance_km",
        "co2_grams_per_vehicle_km",
        "entered_vehicles",
        "completed_vehicles",
        "stopped_vehicle_seconds",
        "observed_stopped_seconds_per_entered_vehicle",
        "average_speed_mps",
        "simulation_time",
    ]

    print("\nFIXED-TIME BASELINE SUMMARY")

    for key in metric_keys:
        mean_value = sum(r[key] for r in results) / len(results)
        print(f"Mean {key}: {mean_value:.4f}")


    total_co2 = sum(r["total_co2_grams"] for r in results)
    total_distance = sum(
        r["total_vehicle_distance_km"] for r in results
    )

    pooled_intensity = (
        total_co2 / total_distance if total_distance > 0 else 0.0
    )

    print(f"Pooled CO2 intensity: {pooled_intensity:.4f} g/km")

def main():
    results = []

    print("Starting 20-second fixed-time baseline evaluation...\n")

    for episode_number, seed in enumerate(SEEDS, start=1):
        result = evaluate_episode(episode_number, seed)
        results.append(result)

        print(f"Episode {episode_number}")
        for key, value in result.items():
            print(f"  {key}: {value}")
        print("-" * 45)

    print_summary(results)


if __name__ == "__main__":
    main()





