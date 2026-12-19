from pathlib import Path
import sys

BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

import ray
from ray import tune
from ray.rllib.algorithms.ppo import PPOConfig

from app.rl_environment import EcoTwinEnv


PROJECT_ROOT = BACKEND_ROOT.parent

CHECKPOINT_DIR = PROJECT_ROOT / "checkpoints" / "ppo_ecotwin_v2"
SNAPSHOT_DIR = PROJECT_ROOT / "checkpoints" / "ppo_ecotwin_v2_snapshots"

ENV_CONFIG = {
    "decision_interval": 5,
    "max_simulation_steps": 120,
    "wait_weight": 0.5,
    "co2_weight": 0.5,
}

TRAINING_ITERATIONS = 30
SNAPSHOT_INTERVAL = 10


def main():
    tune.register_env(
        "EcoTwin-v0",
        lambda env_config: EcoTwinEnv(**env_config),
    )

    ray.init(
        num_cpus=2,
        include_dashboard=False,
        log_to_driver=True,
    )

    algorithm = None

    try:
        config = (
            PPOConfig()
            .environment(
                env="EcoTwin-v0",
                env_config=ENV_CONFIG,
                disable_env_checking=False,
            )
            .framework("torch")
            .env_runners(num_env_runners=0)
            .training(
                lr=3e-4,
                gamma=0.99,
                train_batch_size_per_learner=128,
                minibatch_size=32,
                num_epochs=5,
            )
        )

        print("\nBuilding PPO v2 algorithm...")
        algorithm = config.build_algo()

        print("\nStarting EcoTwin PPO v2 training...\n")

        for iteration in range(1, TRAINING_ITERATIONS + 1):
            result = algorithm.train()
            env_metrics = result.get("env_runners", {})

            mean_reward = env_metrics.get(
                "episode_return_mean", "N/A"
            )

            sampled_steps = env_metrics.get(
                "num_env_steps_sampled_lifetime", "N/A"
            )

            print(f"Iteration: {iteration}/{TRAINING_ITERATIONS}")
            print(f"Mean episode reward: {mean_reward}")
            print(f"Sampled environment steps: {sampled_steps}")
            print(
                f"Iteration time: "
                f"{result.get('time_this_iter_s', 'N/A')} seconds"
            )
            print("-" * 50)

            if iteration % SNAPSHOT_INTERVAL == 0:
                snapshot_path = (
                    SNAPSHOT_DIR / f"iteration_{iteration}"
                )
                snapshot_path.parent.mkdir(
                    parents=True,
                    exist_ok=True,
                )

                checkpoint = algorithm.save_to_path(
                    str(snapshot_path)
                )

                print("Training snapshot saved:", checkpoint)

        CHECKPOINT_DIR.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        checkpoint = algorithm.save_to_path(
            str(CHECKPOINT_DIR)
        )

        print("\nEcoTwin PPO v2 training completed.")
        print("Final checkpoint:", checkpoint)

    finally:
        if algorithm is not None:
            algorithm.stop()

        ray.shutdown()
        print("\nRay shut down successfully.")


if __name__ == "__main__":
    main()
