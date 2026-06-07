"""
Centralised configuration for the RTB Bid Optimiser project.
All paths, hyperparameters, and constants are mentioned here.
"""

from pathlib import Path
#  Paths
ROOT_DIR        = Path(__file__).resolve().parent.parent
DATA_DIR        = ROOT_DIR / "data" / "train"
MODEL_DIR       = ROOT_DIR / "models"
OUTPUT_DIR      = ROOT_DIR / "output"

TRAIN_CSV       = DATA_DIR / "train.csv"
CTR_MODEL_PATH  = MODEL_DIR / "ctr_model.pth"
RL_AGENT_PATH   = MODEL_DIR / "ppo_rtb_agent"
DASHBOARD_PATH  = OUTPUT_DIR / "dashboard.html"
#  Data 
NROWS           = 500_000
TEST_SIZE       = 0.2
RANDOM_STATE    = 42
FEATURE_COLS = [
    "C1", "banner_pos", "site_category", "app_category",
    "device_type", "device_conn_type", "hour_of_day",
    "C14", "C15", "C16", "C17", "C18", "C19", "C20", "C21",
]
#  CTR Model
CTR_HIDDEN_1    = 128
CTR_HIDDEN_2    = 64
CTR_DROPOUT_1   = 0.3
CTR_DROPOUT_2   = 0.2
CTR_LR          = 1e-3
CTR_BATCH_SIZE  = 1024
CTR_EPOCHS      = 5
#  Auction Environment 
DEFAULT_BUDGET  = 10_000
MAX_BID         = 300
REWARD_CLICK    = 10.0
REWARD_NO_CLICK = -0.1
REWARD_BROKE    = -5.0
#  RL Agent 
PPO_LEARNING_RATE   = 3e-4
PPO_N_STEPS         = 2048
PPO_BATCH_SIZE      = 64
PPO_N_EPOCHS        = 10
PPO_GAMMA           = 0.99
PPO_TOTAL_TIMESTEPS = 100_000
# Dashboard 
CHART_SAMPLE_POINTS = 200