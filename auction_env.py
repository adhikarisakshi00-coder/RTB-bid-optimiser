"""
Custom OpenAI Gymnasium environment that simulates a real-time
ad auction. Each step represents one auction impression.

Observation space (7 floats, all normalised to [0, 1]):
    [ctr_pred, budget_fraction, hour_norm, banner_norm,
     device_type, device_conn_type, floor_price_norm]

Action space (1 float in [0, 1]):
    Scaled internally to a real bid in [0, MAX_BID].

    NOTE: SB3 MlpPolicy with Box(0,1) action space uses a sigmoid
    output — action[0] is already in [0, 1], so we multiply
    directly by MAX_BID.  Do NOT use tanh here.

Reward (per step, dense):
    +ctr_pred * REWARD_CLICK_SCALE   won AND clicked   (value-weighted)
    +REWARD_WIN_NO_CLICK             won AND no click
    -bid_cost / initial_budget       efficiency penalty (always on a win)
    -MISSED_OPP_PENALTY * ctr_pred   lost auction with high-CTR impression
    -BROKE_PENALTY                   one-time penalty when budget hits 0
     0                               lost auction, low-CTR impression
"""
"""
Custom OpenAI Gymnasium environment that simulates a real-time
ad auction. Each step represents one auction impression.

Observation space (7 floats, all normalised to [0, 1]):
    [ctr_pred, budget_fraction, hour_norm, banner_norm,
     device_type, device_conn_type, floor_price_norm]

Action space (1 float in [0, 1]):
    Scaled internally to a real bid in [0, MAX_BID].

    NOTE: SB3 MlpPolicy with Box(0,1) action space uses a sigmoid
    output — action[0] is already in [0, 1], so we multiply
    directly by MAX_BID.  Do NOT use tanh here.

Reward (per step, dense):
    +ctr_pred * REWARD_CLICK_SCALE   won AND clicked   (value-weighted)
    +REWARD_WIN_NO_CLICK             won AND no click
    -bid_cost / initial_budget       efficiency penalty (always on a win)
    -MISSED_OPP_PENALTY * ctr_pred   lost auction with high-CTR impression
    -BROKE_PENALTY                   one-time penalty when budget hits 0
     0                               lost auction, low-CTR impression
"""
import logging
from typing import Any, Dict, Optional, Tuple

import gymnasium as gym
import numpy as np
import pandas as pd

from config import (
    DEFAULT_BUDGET,
    MAX_BID,
)

logger = logging.getLogger(__name__)

Obs     = np.ndarray
Info    = Dict[str, Any]
StepOut = Tuple[Obs, float, bool, bool, Info]

# ── Reward constants 
REWARD_CLICK_SCALE   = 50.0   # was 5.0
REWARD_WIN_NO_CLICK  =  1.0   # was 0.1
MISSED_OPP_PENALTY   =  5.0   # was 0.5
BROKE_PENALTY        = 100.0  # was 10.0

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

        # Observation: 7 normalised floats
        self.observation_space = gym.spaces.Box(
            low   = 0.0,
            high  = 1.0,
            shape = (7,),
            dtype = np.float32,
        )

        # Action space: [-1, 1] as recommended by SB3 for PPO.
        # -1 = bid 0 (don't bid), +1 = bid MAX_BID (bid max).
        # Internally rescaled in step(): bid = (action+1)/2 * MAX_BID
        self.action_space = gym.spaces.Box(
            low   = -1.0,
            high  =  1.0,
            shape = (1,),
            dtype = np.float32,
        )

        self._idx              = 0
        self._remaining_budget = budget
        self._total_clicks     = 0
        self._total_spent      = 0.0
        self._broke_penalised  = False   # FIX 1: fire broke penalty only once

    # ── reset ─────────────────────────────────────────────────

    def reset(
        self,
        *,
        seed:    Optional[int]  = None,
        options: Optional[Dict] = None,
    ) -> Tuple[Obs, Info]:

        super().reset(seed=seed)          # sets self.np_random
        self.data = self.data.sample(frac=1).reset_index(drop=True)
        self._idx              = 0
        self._remaining_budget = self.initial_budget
        self._total_clicks     = 0
        self._total_spent      = 0.0
        self._broke_penalised  = False

        obs  = self._observe()
        info = {}
        assert obs is not None, "reset() produced None observation"
        return obs, info

    # ── step ──────────────────────────────────────────────────

    def step(self, action: np.ndarray) -> StepOut:

        row = self.data.iloc[self._idx]

        # Action space is [-1, 1] (SB3 recommended).
        # Map [-1,1] → [0, MAX_BID]: bid = (action+1)/2 * MAX_BID
        # -1 → ₹0 (skip auction), 0 → ₹MAX_BID/2, +1 → ₹MAX_BID
        raw = float(np.clip(action[0], -1.0, 1.0))
        bid = (raw + 1.0) / 2.0 * MAX_BID

        floor_price  = float(row.get("C15", 50))
        ctr_pred     = float(row.get("ctr_pred", 0.4))

        won = bid >= floor_price and self._remaining_budget >= floor_price

        reward = 0.0

        if won:
            cost = floor_price
            self._remaining_budget -= cost
            self._total_spent      += cost

            clicked = int(row["click"]) == 1

            if clicked:
                self._total_clicks += 1
                # FIX 3: value-weighted click reward — high-CTR wins matter more
                reward += REWARD_CLICK_SCALE * ctr_pred
            else:
                # FIX 4: was -1.0 (punished winning!) — now small positive
                reward += REWARD_WIN_NO_CLICK

            # Efficiency penalty: spending more than needed is bad
            reward -= (cost / self.initial_budget) * 10   # was just cost/initial_budget

        else:
            # FIX 5: penalise missing a high-value impression (was 0 always)
            # Low-CTR losses get ~0 penalty; high-CTR losses get up to -0.5
            reward -= MISSED_OPP_PENALTY * ctr_pred

        # FIX 6: broke penalty fires exactly once, not every remaining step
        if self._remaining_budget <= 0 and not self._broke_penalised:
            reward -= BROKE_PENALTY
            self._broke_penalised = True

        self._idx += 1

        terminated = (
            self._idx >= len(self.data) - 1
            or self._remaining_budget <= 0
        )

        return (
            self._observe(),
            reward,
            terminated,
            False,
            self._info(),
        )

    # ── helpers ───────────────────────────────────────────────

    def _observe(self) -> Obs:

        # Guard: if step() pushed _idx to len(data), clamp to last row
        idx = min(self._idx, len(self.data) - 1)
        row = self.data.iloc[idx]

        return np.array(
            [
                float(row.get("ctr_pred", 0.4)),

                self._remaining_budget / self.initial_budget,

                # FIX 7: was /24.0 — hour 23 never reached 1.0; use /23.0
                float(row["hour_of_day"]) / 23.0,

                float(row["banner_pos"]) / 10.0,

                float(row.get("device_type", 0))      / 5.0,

                float(row.get("device_conn_type", 0)) / 5.0,

                min(float(row.get("C15", 50)) / MAX_BID, 1.0),
            ],
            dtype=np.float32,
        )

    def _info(self) -> Info:

        return {
            "clicks": self._total_clicks,
            "spent":  self._total_spent,
            "budget": self._remaining_budget,
        }