"""
Centralised configuration for the RTB Bid Optimiser project.
All paths, hyperparameters, and constants are mentioned here.
"""
from pathlib import Path

# ── Paths ──────────────────────────────────────────────────────
ROOT_DIR        = Path(__file__).resolve().parent
DATA_DIR        = ROOT_DIR / "data" / "train"
MODEL_DIR       = ROOT_DIR / "models"
OUTPUT_DIR      = ROOT_DIR / "output"

TRAIN_CSV       = DATA_DIR / "train.csv"
CTR_MODEL_PATH  = MODEL_DIR / "ctr_model.pth"
RL_AGENT_PATH   = MODEL_DIR / "ppo_rtb_agent"
DASHBOARD_PATH  = OUTPUT_DIR / "dashboard.html"

# ── Data ───────────────────────────────────────────────────────
NROWS           = 500_000
TEST_SIZE       = 0.2
RANDOM_STATE    = 42
FEATURE_COLS = [
    "C1", "banner_pos", "site_category", "app_category",
    "device_type", "device_conn_type", "hour_of_day",
    "C14", "C15", "C16", "C17", "C18", "C19", "C20", "C21",
]

# ── CTR Model ──────────────────────────────────────────────────
CTR_HIDDEN_1    = 128
CTR_HIDDEN_2    = 64
CTR_DROPOUT_1   = 0.3
CTR_DROPOUT_2   = 0.2
CTR_LR          = 1e-3
CTR_BATCH_SIZE  = 1024
CTR_EPOCHS      = 5

# ── Auction Environment ────────────────────────────────────────
DEFAULT_BUDGET  = 10_000
MAX_BID         = 300

# NOTE: these constants are kept for backward compatibility but
# auction_env.py now uses its own inline reward constants which
# are richer (CTR-weighted).  These values are no longer read
# by AuctionEnv directly.
REWARD_CLICK    = 10.0
REWARD_NO_CLICK =  0.1   # FIX: was -0.1 (punished winning!) → small positive
REWARD_BROKE    = -10.0  # FIX: was -5.0 → stronger one-time penalty

# ── RL Agent ───────────────────────────────────────────────────

# Learning rate: 3e-4 is the SB3 recommended default for PPO.
# 1e-4 (your original) is too slow for 1M steps — policy barely
# moves before the run ends.
PPO_LEARNING_RATE   = 3e-4       # FIX: was 1e-4 (too slow)

# n_steps: rollout buffer size per environment.
# 2048 is fine. With 500k rows per episode this is a short
# fraction of one episode — PPO updates frequently, which helps
# early exploration.
PPO_N_STEPS         = 2048       # OK

# batch_size must evenly divide n_steps.
# 128 divides 2048 (2048/128 = 16 minibatches) — fine.
PPO_BATCH_SIZE      = 128        # OK

# n_epochs: how many passes over each rollout buffer.
# 10 is standard. Reduce to 5 if you see loss spiking.
PPO_N_EPOCHS        = 10         # OK

# gamma: discount factor. 0.99 is standard for long episodes.
PPO_GAMMA           = 0.99       # OK

# Total timesteps: 1M is the right order of magnitude for this
# env. With 500k rows per episode you get ~2 full episodes.
# Increase to 2M if ep_rew_mean hasn't converged by 800k steps.
PPO_TOTAL_TIMESTEPS = 2_000_000  # OK — increase to 2_000_000 if needed

# ── Dashboard ──────────────────────────────────────────────────
CHART_SAMPLE_POINTS = 200