"""
Handles all data loading, cleaning, and feature engineering.
"""
import logging
from typing import Tuple
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from config import (
    FEATURE_COLS,
    NROWS,
    RANDOM_STATE,
    TEST_SIZE,
    TRAIN_CSV,
)
logger = logging.getLogger(__name__)
def load_raw(nrows: int = NROWS) -> pd.DataFrame:
    logger.info("Loading %s rows from %s", nrows, TRAIN_CSV)
    df = pd.read_csv(TRAIN_CSV, nrows=nrows)
    df = _engineer_features(df)
    logger.info("Loaded dataset: shape=%s, CTR=%.2f%%",
                df.shape, df["click"].mean() * 100)
    return df

def encode_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df[FEATURE_COLS + ["click"]].copy()
    for col in FEATURE_COLS:
        le = LabelEncoder()
        df[col] = le.fit_transform(df[col].astype(str))
    return df

def get_train_test_split(
    df: pd.DataFrame,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    encoded = encode_features(df)
    X = encoded[FEATURE_COLS].values.astype(np.float32)
    y = encoded["click"].values.astype(np.float32)
    return train_test_split(
        X, y, test_size=TEST_SIZE, random_state=RANDOM_STATE
    )

def _engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["hour_of_day"] = df["hour"] % 100
    return df