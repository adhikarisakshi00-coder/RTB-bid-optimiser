import pandas as pd
print("Loading data...")
df = pd.read_csv('data/train/train.csv', nrows=500_000)

# basic info
print("Shape:", df.shape)
print("\nColumn names:")
print(df.columns.tolist())

print("\nFirst 3 rows:")
print(df.head(3))

print("\nClick rate:")
print(df['click'].value_counts())
print("CTR %:", round(df['click'].mean() * 100, 2), "%")

print("\nMissing values:")
print(df.isnull().sum())

print("\nDone ✓")