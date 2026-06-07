#  Real-Time Bid Optimiser

> A PPO Reinforcement Learning agent that learns to bid on digital ad auctions
> intelligently — maximising clicks while staying within budget.
> Achieves **168.1% more clicks** than a fixed-bid baseline on the same ₹10,000 budget.

## The Problem

Every time you load a webpage, a silent auction fires in under **100 milliseconds**.
Advertisers must instantly decide — how much to bid for this specific user?

- Bid too high → waste money on users who won't click
- Bid too low → lose the auction entirely
- Fixed bidding → no intelligence, massive budget waste

**68% of digital ad spend is wasted** because advertisers use fixed, unintelligent
bidding strategies. This project solves that using Reinforcement Learning.

---

## The Solution

This system combines **two ML models** working together:

| Model | Role | Details |
|---|---|---|
| CTR Neural Network | Predict click probability | 15 → 128 → 64 → 1 (Sigmoid), AUC-ROC: 0.6764 |
| PPO RL Agent | Decide bid amount | Trained for 100,000 auction steps |

**How they work together:**
1. User loads a webpage → auction fires
2. CTR Network predicts: *"this user has a 31% chance of clicking"*
3. PPO Agent sees CTR + budget remaining + hour + banner position
4. Agent decides bid amount (₹0–₹300) to maximise long-term clicks
5. Win/loss + click result feeds back as reward → agent improves


## Results

| Strategy | Total Clicks | Cost per Click | Improvement |
|---|---|---|---|
| Fixed Bid Baseline | 414 | ₹24.15 | — |
| **PPO RL Agent** | **1110** | **₹9.01** | **+168.1%** |

Same ₹10,000 budget. The RL agent gets **2.68x more clicks** by learning
which users are worth bidding on and pacing the budget intelligently.

##  Architecture
User loads page
↓
Ad Exchange fires auction (<100ms)
↓
CTR Neural Network → predicts click probability
↓
PPO Agent observes [ctr_pred, budget_left, hour, banner_pos]
↓
Agent outputs bid amount (continuous, 0–300)
↓
Win auction → Ad shown → User clicks or ignores
↓
Reward signal → Agent learns → Policy improves

### CTR Neural Network
Input (15 features) → Linear(128) → ReLU → Dropout(0.3)
→ Linear(64)  → ReLU → Dropout(0.2)
→ Linear(1)   → Sigmoid → Click probability

### Auction Environment (Custom Gymnasium)
State:   [ctr_pred, budget_fraction, hour/24, banner/10]
Action:  continuous bid ∈ [0, 1] → scaled to [0, 300]
Reward:  +10.0  user clicked
-0.1   won but no click
-5.0   budget exhausted
0.0   lost auction

### PPO Agent Hyperparameters
Algorithm:     Proximal Policy Optimisation (PPO)
Policy:        MlpPolicy (actor-critic)
Learning rate: 3e-4
n_steps:       2048
batch_size:    64
n_epochs:      10
gamma:         0.99
Total steps:   100,000

## Tech Stack

| Category | Tools |
|---|---|
| Language | Python 3.13 |
| Deep Learning | PyTorch |
| Reinforcement Learning | Stable-Baselines3, OpenAI Gymnasium |
| Data Processing | Pandas, NumPy, Scikit-learn |
| Visualisation | Plotly |
| Dataset | Avazu CTR Prediction (Kaggle) |
| Version Control | Git, GitHub |

## How to Run

### 1. Clone the repository
```bash
git clone https://github.com/adhikarisakshi00-coder/RTB-bid-optimiser.git
cd RTB-bid-optimiser
```

### 2. Install dependencies
```bash
pip install torch pandas numpy scikit-learn
pip install stable-baselines3[extra] gymnasium
pip install plotly tqdm rich
```

### 3. Download the dataset
Download the Avazu CTR dataset from Kaggle:
[kaggle.com/c/avazu-ctr-prediction](https://www.kaggle.com/c/avazu-ctr-prediction/data)

Place `train.csv` inside `data/train/train.csv`

### 4. Train the CTR model
```bash
python ctr_model.py
```
Expected output: `AUC-ROC: 0.6764`

### 5. Train the RL agent
```bash
python train_agent.py
```
Expected output: `Improvement: 168.1%`

### 6. Open the dashboard
```bash
python generate_dashboard.py
```
Opens `dashboard.html` in your browser automatically.

## Dashboard Preview

### Landing Page
![Landing Page](images/dashboard_hero.png)

### Live Bid Simulator
![Live Simulator](images/dashboard_simulator.png)

### Agent vs Baseline Results
![Results](images/dashboard_results.png)

## References

- [Proximal Policy Optimisation (PPO) — OpenAI](https://openai.com/research/openai-baselines-ppo)
- [Real-Time Bidding for Online Advertising — Zhang et al.](https://arxiv.org/abs/1407.7073)
- [Avazu CTR Prediction Dataset — Kaggle](https://www.kaggle.com/c/avazu-ctr-prediction)
- [Stable-Baselines3 Documentation](https://stable-baselines3.readthedocs.io)
- [OpenAI Gymnasium Documentation](https://gymnasium.farama.org)
