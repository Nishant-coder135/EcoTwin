import numpy as np
import pytest

from app.rl_environment import EcoTwinEnv


def test_reset_returns_valid_observation():
    env = EcoTwinEnv()

    try:
        observation, info = env.reset()

        assert observation.shape == (7,)
        assert observation.dtype == np.float32
        assert env.observation_space.contains(observation)
        assert info["traffic_light"] == "B1"
        assert info["simulation_time"] == 0.0
    finally:
        env.close()


def test_both_signal_actions_switch_safely():
    env = EcoTwinEnv()

    try:
        env.reset()

        _, _, terminated, _, info = env.step(0)
        assert info["traffic_light_phase"] == 0
        assert info["active_green_group"] == 0
        assert not terminated

        _, _, terminated, _, info = env.step(1)
        assert info["traffic_light_phase"] == 2
        assert info["active_green_group"] == 1
        assert info["simulation_time"] == 13.0
        assert not terminated

        _, _, terminated, _, info = env.step(0)
        assert info["traffic_light_phase"] == 0
        assert info["active_green_group"] == 0
        assert info["simulation_time"] == 21.0
        assert not terminated
    finally:
        env.close()


def test_reward_and_emissions_are_finite():
    env = EcoTwinEnv()

    try:
        env.reset()
        observation, reward, terminated, truncated, info = env.step(0)

        assert np.isfinite(reward)
        assert -1.0 <= reward <= 0.0
        assert np.isfinite(info["step_co2_grams"])
        assert info["step_co2_grams"] >= 0.0
        assert info["total_co2_grams"] >= info["step_co2_grams"]
        assert env.observation_space.contains(observation)
        assert not truncated
    finally:
        env.close()


def test_invalid_action_is_rejected():
    env = EcoTwinEnv()

    try:
        env.reset()

        with pytest.raises(ValueError, match="Invalid action"):
            env.step(2)
    finally:
        env.close()


def test_episode_limit_is_not_exceeded_during_yellow_transition():
    env = EcoTwinEnv(
        decision_interval=3,
        max_simulation_steps=4,
    )

    try:
        env.reset()

        _, _, terminated, _, first_info = env.step(0)
        assert first_info["simulation_time"] == 3.0
        assert not terminated

        _, reward, terminated, truncated, info = env.step(1)

        assert terminated
        assert not truncated
        assert info["simulation_time"] == 4.0
        assert info["traffic_light_phase"] == 1
        assert info["active_green_group"] == 0
        assert np.isfinite(reward)
        assert env.elapsed_steps == 4
    finally:
        env.close()


def test_environment_can_reset_after_closing():
    env = EcoTwinEnv()

    try:
        env.reset()
        env.close()

        assert env.connection is None

        observation, info = env.reset()

        assert observation.shape == (7,)
        assert info["simulation_time"] == 0.0
        assert env.connection is not None
    finally:
        env.close()

    assert env.connection is None
