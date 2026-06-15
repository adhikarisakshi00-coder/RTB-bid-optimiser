import logging

from data_pipeline import load_raw
from auction_env import AuctionEnv
from rl_agent import train

logging.basicConfig(level=logging.INFO)

print("Loading data...")
df = load_raw()

print("Creating environment...")
env = AuctionEnv(df)

print("Starting PPO training...")
model = train(env)

print("Training completed successfully!")