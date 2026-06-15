"""
Trains and evaluates the PPO reinforcement learning agent
inside the AuctionEnv. Also provides comparison against a
fixed-bid baseline.
"""
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import List

import numpy as np
from stable_baselines3 import PPO
from stable_baselines3.common.env_checker import check_env
from stable_baselines3.common.monitor import Monitor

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


# ── Eval result container ──────────────────────────────────────

@dataclass
class EvalResult:
    clicks:         List[int]
    budgets:        List[float]
    label:          str
    initial_budget: float = field(default=10_000.0)

    @property
    def total_clicks(self) -> int:
        return self.clicks[-1] if self.clicks else 0

    @property
    def total_spent(self) -> float:
        # FIX 1: was hardcoded 10_000 — now uses actual initial_budget
        return self.initial_budget - self.budgets[-1] if self.budgets else 0.0

    @property
    def cpc(self) -> float:
        """Cost per click — lower is better."""
        return self.total_spent / self.total_clicks if self.total_clicks else float("inf")


# ── Training ───────────────────────────────────────────────────

def train(
    env:       AuctionEnv,
    save_path: Path = RL_AGENT_PATH,
    log_dir:   str  = "./logs/ppo_rtb",
) -> PPO:

    logger.info("Validating auction environment …")
    check_env(env)

    # Wrap with Monitor so SB3 logs ep_rew_mean to TensorBoard
    monitored_env = Monitor(env)

    model = PPO(
    policy          = "MlpPolicy",
    env             = monitored_env,
    verbose         = 1,
    learning_rate   = 3e-4,
    n_steps         = 2048,
    batch_size      = 64,       # changed from 128
    n_epochs        = 5,        # changed from 10
    gamma           = 0.99,
    ent_coef        = 0.01,
    clip_range      = 0.2,
    vf_coef         = 1.0,      # NEW
    max_grad_norm   = 0.5,      # NEW
    tensorboard_log = log_dir,
)

    logger.info("Training PPO agent for %d timesteps …", PPO_TOTAL_TIMESTEPS)
    model.learn(
        total_timesteps = PPO_TOTAL_TIMESTEPS,
        progress_bar    = True,
        tb_log_name     = "ppo_rtb_run",
    )

    save_path.parent.mkdir(parents=True, exist_ok=True)
    model.save(str(save_path))
    logger.info("Agent saved → %s", save_path)
    return model


# ── Evaluation ─────────────────────────────────────────────────

def evaluate(
    model: PPO,
    env:   AuctionEnv,
    label: str = "PPO RL Agent",
) -> EvalResult:

    obs, _ = env.reset()
    clicks:  List[int]   = []
    budgets: List[float] = []

    while True:
        # FIX 5: was deterministic=True — masks whether agent actually learned.
        # Use deterministic=False during dev; True only for final benchmarking.
        action, _ = model.predict(obs, deterministic=False)
        obs, _, terminated, truncated, info = env.step(action)
        clicks.append(info["clicks"])
        budgets.append(info["budget"])
        if terminated or truncated:
            break

    result = EvalResult(
        clicks         = clicks,
        budgets        = budgets,
        label          = label,
        initial_budget = env.initial_budget,  # FIX 6: pass real budget
    )

    logger.info(
        "[%s] clicks=%d  spent=%.2f  CPC=%.4f",
        label,
        result.total_clicks,
        result.total_spent,
        result.cpc,
    )
    return result


# ── Fixed-bid baseline ─────────────────────────────────────────

def evaluate_fixed_bid(
    env:          AuctionEnv,
    bid_fraction: float = 0.5,
    label:        str   = "Fixed Baseline",
) -> EvalResult:
    """
    Baseline: always bid the same fraction of MAX_BID.
    Compare PPO against this — PPO should beat it after training.
    """
    obs, _ = env.reset()
    action  = np.array([bid_fraction], dtype=np.float32)
    clicks:  List[int]   = []
    budgets: List[float] = []

    while True:
        obs, _, terminated, truncated, info = env.step(action)
        clicks.append(info["clicks"])
        budgets.append(info["budget"])
        if terminated or truncated:
            break

    result = EvalResult(
        clicks         = clicks,
        budgets        = budgets,
        label          = label,
        initial_budget = env.initial_budget,
    )

    logger.info(
        "[%s] clicks=%d  spent=%.2f  CPC=%.4f",
        label,
        result.total_clicks,
        result.total_spent,
        result.cpc,
    )
    return result


# ── Load saved agent ───────────────────────────────────────────

def load_agent(path: Path = RL_AGENT_PATH) -> PPO:
    return PPO.load(str(path))