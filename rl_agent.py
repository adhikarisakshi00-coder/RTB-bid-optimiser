"""
Trains and evaluates the PPO reinforcement learning agent
inside the AuctionEnv. Also provides comparison against a
fixed-bid baseline.
"""
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import List
import numpy as np
from stable_baselines3 import PPO
from stable_baselines3.common.env_checker import check_env
from auction_env import AuctionEnv
from config import (
    PPO_BATCH_SIZE,
    PPO_GAMMA,
    PPO_LEARNING_RATE,
    PPO_N_EPOCHS,
    PPO_N_STEPS,
    PPO_TOTAL_TIMESTEPS,
    RL_AGENT_PATH,
)
logger = logging.getLogger(__name__)
@dataclass
class EvalResult:
    clicks:  List[int]
    budgets: List[float]
    label:   str

    @property
    def total_clicks(self) -> int:
        return self.clicks[-1] if self.clicks else 0

    @property
    def total_spent(self) -> float:
        return 10_000 - self.budgets[-1] if self.budgets else 0.0
def train(
    env: AuctionEnv,
    save_path: Path = RL_AGENT_PATH,
) -> PPO:
    logger.info("Validating auction environment …")
    check_env(env)
    model = PPO(
        policy        = "MlpPolicy",
        env           = env,
        verbose       = 1,
        learning_rate = PPO_LEARNING_RATE,
        n_steps       = PPO_N_STEPS,
        batch_size    = PPO_BATCH_SIZE,
        n_epochs      = PPO_N_EPOCHS,
        gamma         = PPO_GAMMA,
    )

    logger.info("Training PPO agent for %d timesteps …",
                PPO_TOTAL_TIMESTEPS)
    model.learn(total_timesteps=PPO_TOTAL_TIMESTEPS,
                progress_bar=True)

    save_path.parent.mkdir(parents=True, exist_ok=True)
    model.save(str(save_path))
    logger.info("Agent saved → %s", save_path)
    return model
def evaluate(model: PPO, env: AuctionEnv,
             label: str = "PPO RL Agent") -> EvalResult:
    obs, _ = env.reset()
    clicks: List[int]   = []
    budgets: List[float] = []
    while True:
        action, _ = model.predict(obs, deterministic=True)
        obs, _, terminated, truncated, info = env.step(action)
        clicks.append(info["clicks"])
        budgets.append(info["budget"])
        if terminated or truncated:
            break

    logger.info(
        "[%s] clicks=%d  spent=₹%.2f",
        label, clicks[-1], 10_000 - budgets[-1],
    )
    return EvalResult(clicks=clicks, budgets=budgets, label=label)
def evaluate_fixed_bid(
    env: AuctionEnv,
    bid_fraction: float = 0.5,
    label: str = "Fixed Baseline",
) -> EvalResult:
    obs, _ = env.reset()
    action = np.array([bid_fraction], dtype=np.float32)
    clicks: List[int]   = []
    budgets: List[float] = []
    while True:
        obs, _, terminated, truncated, info = env.step(action)
        clicks.append(info["clicks"])
        budgets.append(info["budget"])
        if terminated or truncated:
            break

    logger.info(
        "[%s] clicks=%d  spent=₹%.2f",
        label, clicks[-1], 10_000 - budgets[-1],
    )
    return EvalResult(clicks=clicks, budgets=budgets, label=label)
def load_agent(path: Path = RL_AGENT_PATH) -> PPO:
    return PPO.load(str(path))