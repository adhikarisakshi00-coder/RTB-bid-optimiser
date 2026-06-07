"""
Defines, trains, and evaluates the Click-Through Rate (CTR)
prediction neural network.

Architecture: Linear(15→128) → ReLU → Dropout →
              Linear(128→64) → ReLU → Dropout →
              Linear(64→1)   → Sigmoid
"""
import logging
from pathlib import Path
from typing import Tuple
import numpy as np
import torch
import torch.nn as nn
from sklearn.metrics import classification_report, roc_auc_score
from torch.utils.data import DataLoader, TensorDataset
from config import (
    CTR_BATCH_SIZE,
    CTR_DROPOUT_1,
    CTR_DROPOUT_2,
    CTR_EPOCHS,
    CTR_HIDDEN_1,
    CTR_HIDDEN_2,
    CTR_LR,
    CTR_MODEL_PATH,
    FEATURE_COLS,
)

logger = logging.getLogger(__name__)
class CTRNet(nn.Module):
    def __init__(self, input_dim: int = len(FEATURE_COLS)) -> None:
        super().__init__()
        self.network = nn.Sequential(
            nn.Linear(input_dim, CTR_HIDDEN_1),
            nn.ReLU(),
            nn.Dropout(CTR_DROPOUT_1),
            nn.Linear(CTR_HIDDEN_1, CTR_HIDDEN_2),
            nn.ReLU(),
            nn.Dropout(CTR_DROPOUT_2),
            nn.Linear(CTR_HIDDEN_2, 1),
            nn.Sigmoid(),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.network(x)

    def predict_proba(self, x: torch.Tensor) -> np.ndarray:
        self.eval()
        with torch.no_grad():
            return self(x).numpy().flatten()
def train(
    X_train: np.ndarray,
    y_train: np.ndarray,
    X_test: np.ndarray,
    y_test: np.ndarray,
    save_path: Path = CTR_MODEL_PATH,
) -> Tuple[CTRNet, float]:
    X_tr = torch.tensor(X_train)
    y_tr = torch.tensor(y_train).unsqueeze(1)
    X_te = torch.tensor(X_test)

    loader = DataLoader(
        TensorDataset(X_tr, y_tr),
        batch_size=CTR_BATCH_SIZE,
        shuffle=True,
    )

    model     = CTRNet()
    criterion = nn.BCELoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=CTR_LR)
    for epoch in range(1, CTR_EPOCHS + 1):
        model.train()
        total_loss = 0.0

        for X_batch, y_batch in loader:
            optimizer.zero_grad()
            loss = criterion(model(X_batch), y_batch)
            loss.backward()
            optimizer.step()
            total_loss += loss.item()

        avg_loss = total_loss / len(loader)
        logger.info("Epoch %d/%d — loss: %.4f", epoch, CTR_EPOCHS, avg_loss)
    y_prob = model.predict_proba(X_te)
    y_pred = (y_prob >= 0.5).astype(int)
    auc    = roc_auc_score(y_test, y_prob)

    logger.info("AUC-ROC: %.4f", auc)
    logger.info("\n%s", classification_report(y_test, y_pred))
    save_path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(model.state_dict(), save_path)
    logger.info("Model saved → %s", save_path)

    return model, auc

def load_model(path: Path = CTR_MODEL_PATH) -> CTRNet:
    model = CTRNet()
    model.load_state_dict(
        torch.load(path, weights_only=True)
    )
    model.eval()
    return model


def add_ctr_predictions(
    df,
    model: CTRNet,
) -> None:
    X = torch.tensor(
        df[FEATURE_COLS].values.astype(np.float32)
    )
    df["ctr_pred"] = model.predict_proba(X)