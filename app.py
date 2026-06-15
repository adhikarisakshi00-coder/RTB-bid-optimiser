from fastapi import FastAPI
from pydantic import BaseModel
import numpy as np
import torch
from stable_baselines3 import PPO

from ctr_model import CTRNet
from config import (
    DEFAULT_BUDGET,
    MAX_BID,
    FEATURE_COLS,
    CTR_MODEL_PATH,
    RL_AGENT_PATH,
)

# =====================================================
# FastAPI App
# =====================================================

app = FastAPI(
    title="RTB Bid Optimiser API",
    description="CTRNet + PPO Bid Prediction API",
    version="1.0.0"
)

# =====================================================
# Load CTR Model
# =====================================================

print("Loading CTR model...")

ctr_model = CTRNet(input_dim=len(FEATURE_COLS))

ctr_model.load_state_dict(
    torch.load(
        CTR_MODEL_PATH,
        map_location="cpu",
        weights_only=True,
    )
)

ctr_model.eval()

print("CTR model loaded.")

# =====================================================
# Load PPO Agent
# =====================================================

print("Loading PPO agent...")

ppo_agent = PPO.load(str(RL_AGENT_PATH))

print(f"PPO action space : {ppo_agent.action_space}")
print(f"  low  = {ppo_agent.action_space.low}")
print(f"  high = {ppo_agent.action_space.high}")
print("PPO agent loaded.")

# =====================================================
# Request Schema
# =====================================================

class AuctionRequest(BaseModel):
    hour: int
    budget: float
    device_type: int
    banner_pos: int


# =====================================================
# Health Check
# =====================================================

@app.get("/")
def root():
    return {"message": "RTB API Running"}


# =====================================================
# Build CTR Features
# =====================================================

def build_ctr_features(
    hour: int,
    device_type: int,
    banner_pos: int,
) -> np.ndarray:
    """
    Creates a 15-feature vector matching training order:

    [
        C1,
        banner_pos,
        site_category,
        app_category,
        device_type,
        device_conn_type,
        hour_of_day,
        C14, C15, C16, C17, C18, C19, C20, C21
    ]
    """

    features = np.zeros(
        (1, len(FEATURE_COLS)),
        dtype=np.float32,
    )

    features[0][1] = banner_pos
    features[0][4] = device_type
    features[0][6] = hour

    return features


# =====================================================
# CTR Prediction
# =====================================================

def predict_ctr(
    hour: int,
    device_type: int,
    banner_pos: int,
) -> float:

    features = build_ctr_features(hour, device_type, banner_pos)
    tensor = torch.tensor(features)

    with torch.no_grad():
        ctr = ctr_model(tensor)

    return float(ctr.item())


# =====================================================
# PPO Observation
# =====================================================

def build_observation(
    ctr_pred: float,
    budget: float,
    hour: int,
    banner_pos: int,
    device_type: int,
) -> np.ndarray:
    # BUG FIX 1 ─ removed dead `return obs` after the actual return statement.
    # The original had `return np.array(...)` followed by `return obs` (obs was
    # never defined), which would raise a NameError if execution ever reached it.
    return np.array(
        [
            ctr_pred,                   # CTR estimate  [0, 1]
            budget / DEFAULT_BUDGET,    # budget ratio  [0, 1]
            hour / 23.0,               # BUG FIX 2 ─ was /24.0; valid hours
                                        # are 0-23 so divide by 23 to hit 1.0
            banner_pos / 10.0,          # normalised banner position
            device_type / 5.0,          # normalised device type
            0.0,                        # device_conn_type (unknown at serve time)
            50.0 / MAX_BID,             # default floor-price ratio
        ],
        dtype=np.float32,
    )


# =====================================================
# Action → Bid scaling
# =====================================================

def scale_action_to_bid(raw_action: np.ndarray) -> float:
    """
    Action space is Box(-1, 1) — SB3 recommended symmetric range.
    Map [-1, 1] → [0, MAX_BID]:
        -1  →  ₹0          (skip auction)
         0  →  ₹MAX_BID/2  (mid bid)
        +1  →  ₹MAX_BID    (max bid)
    Must match the scaling inside AuctionEnv.step() exactly.
    """
    raw = float(np.clip(raw_action[0], -1.0, 1.0))
    bid = (raw + 1.0) / 2.0 * MAX_BID
    return max(0.0, bid)


# =====================================================
# Prediction Endpoint
# =====================================================

@app.post("/predict")
def predict(request: AuctionRequest):

    ctr_pred = predict_ctr(
        request.hour,
        request.device_type,
        request.banner_pos,
    )

    obs = build_observation(
        ctr_pred=ctr_pred,
        budget=request.budget,
        hour=request.hour,
        banner_pos=request.banner_pos,
        device_type=request.device_type,
    )

    print("=" * 50)
    print(f"CTR  = {ctr_pred:.6f}")
    print(f"OBS  = {obs}")

    # BUG FIX 4 ─ was deterministic=True.
    # During inference this forces the policy to always pick the mean of the
    # action distribution.  If the mean hasn't moved away from 0 (early
    # training or an undertrained agent), bid is always 0.
    # deterministic=False samples from the distribution, so the agent
    # can explore and you get non-zero bids even from an undertrained policy.
    action, _ = ppo_agent.predict(obs, deterministic=False)

    print(f"RAW ACTION = {action}")

    bid = scale_action_to_bid(action)

    print(f"BID  = {bid:.4f}")
    print("=" * 50)

    # BUG FIX 5 ─ budget_ratio was computed as request.budget / DEFAULT_BUDGET.
    # When request.budget > DEFAULT_BUDGET this exceeds 1.0, which is
    # misleading (budget_ratio should be "how much budget is left as a
    # fraction of the starting budget").  Clamp to [0, 1].
    budget_ratio = round(
        min(request.budget / DEFAULT_BUDGET, 1.0),
        4,
    )

    return {
        "ctr": round(ctr_pred, 4),
        "recommended_bid": round(bid, 2),
        "budget_ratio": budget_ratio,
    }


# =====================================================
# Run Local
# =====================================================

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app:app",
        host="127.0.0.1",
        port=8000,
        reload=True,
    )