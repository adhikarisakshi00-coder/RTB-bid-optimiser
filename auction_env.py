"""
Custom OpenAI Gymnasium environment that simulates a real-time
ad auction. Each step represents one auction impression.

Observation space (4 floats, all normalised to [0, 1]):
    [ctr_pred, budget_fraction, hour_norm, banner_norm]

Action space (1 float in [0, 1]):
    Scaled internally to a real bid in [0, MAX_BID].

Reward:
    +REWARD_CLICK    if won auction AND user clicked
    +REWARD_NO_CLICK if won auction AND user did not click
    +REWARD_BROKE    if budget exhausted (episode penalty)
     0               if auction lost
"""
import logging
from typing import Any, Dict, Optional, Tuple
import gymnasium as gym
import numpy as np
import pandas as pd
from config import (
    DEFAULT_BUDGET,
    MAX_BID,
    REWARD_BROKE,
    REWARD_CLICK,
    REWARD_NO_CLICK,
)

logger = logging.getLogger(__name__)
Obs     = np.ndarray
Info    = Dict[str, Any]
StepOut = Tuple[Obs, float, bool, bool, Info]


class AuctionEnv(gym.Env):

    metadata = {"render_modes": []}

    def __init__(
        self,
        data: pd.DataFrame,
        budget: float = DEFAULT_BUDGET,
    ) -> None:
        super().__init__()
        self.data           = data.reset_index(drop=True)
        self.initial_budget = budget
        self.observation_space = gym.spaces.Box(
            low=0.0, high=1.0, shape=(4,), dtype=np.float32
        )
        self.action_space = gym.spaces.Box(
            low=0.0, high=1.0, shape=(1,), dtype=np.float32
        )
        self._idx              = 0
        self._remaining_budget = budget
        self._total_clicks     = 0
        self._total_spent      = 0.0

    def reset(
        self,
        *,
        seed: Optional[int] = None,
        options: Optional[Dict] = None,
    ) -> Tuple[Obs, Info]:
        super().reset(seed=seed)
        self._idx              = 0
        self._remaining_budget = self.initial_budget
        self._total_clicks     = 0
        self._total_spent      = 0.0
        return self._observe(), {}

    def step(self, action: np.ndarray) -> StepOut:
        row     = self.data.iloc[self._idx]
        bid     = float(action[0]) * MAX_BID
        floor   = float(row.get("C15", 50))
        won     = bid >= floor

        reward = 0.0
        if won and self._remaining_budget >= floor:
            cost                    = floor
            self._remaining_budget -= cost
            self._total_spent      += cost

            if int(row["click"]) == 1:
                reward              = REWARD_CLICK
                self._total_clicks += 1
            else:
                reward = REWARD_NO_CLICK

        if self._remaining_budget <= 0:
            reward += REWARD_BROKE

        self._idx += 1
        terminated = (
            self._idx >= len(self.data) - 1
            or self._remaining_budget <= 0
        )

        return self._observe(), reward, terminated, False, self._info()
    def _observe(self) -> Obs:
        row = self.data.iloc[self._idx]
        return np.array([
            float(row["ctr_pred"]),
            self._remaining_budget / self.initial_budget,
            float(row["hour_of_day"]) / 24.0,
            float(row["banner_pos"])  / 10.0,
        ], dtype=np.float32)

    def _info(self) -> Info:
        return {
            "clicks": self._total_clicks,
            "spent":  self._total_spent,
            "budget": self._remaining_budget,
        }