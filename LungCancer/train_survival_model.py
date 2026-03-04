import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import Dense
from tensorflow.keras.models import save_model
from sklearn.preprocessing import LabelEncoder

# -----------------------------
# Load the clinical dataset
# -----------------------------
df = pd.read_csv("clinical.tsv", sep="\t")

# -----------------------------
# Select important columns
# -----------------------------
df = df[
    [
        "demographic.age_at_index",
        "demographic.gender",
        "diagnoses.ajcc_pathologic_stage",
        "demographic.vital_status"
    ]
]

# -----------------------------
# Data Preprocessing
# -----------------------------
df = df.dropna()

# Encoding categorical columns
df["demographic.gender"] = df["demographic.gender"].map({"male": 0, "female": 1})

# Encoding cancer stage
stage_encoder = LabelEncoder()
df["diagnoses.ajcc_pathologic_stage"] = stage_encoder.fit_transform(df["diagnoses.ajcc_pathologic_stage"])

# Encoding survival status
df["demographic.vital_status"] = df["demographic.vital_status"].map({"Alive": 1, "Dead": 0})

# -----------------------------
# Features (X) and Labels (y)
# -----------------------------
X = df[["demographic.age_at_index", "demographic.gender", "diagnoses.ajcc_pathologic_stage"]]
y = df["demographic.vital_status"]

# -----------------------------
# Train/Test Split
# -----------------------------
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

# -----------------------------
# Feature Scaling (Standardizing)
# -----------------------------
scaler = StandardScaler()
X_train = scaler.fit_transform(X_train)
X_test = scaler.transform(X_test)

# -----------------------------
# Build a simple neural network for survival prediction
# -----------------------------
model = Sequential([
    Dense(32, activation="relu", input_shape=(X_train.shape[1],)),
    Dense(16, activation="relu"),
    Dense(1, activation="sigmoid")
])

model.compile(optimizer="adam", loss="binary_crossentropy", metrics=["accuracy"])

# -----------------------------
# Train the model
# -----------------------------
model.fit(X_train, y_train, epochs=30, batch_size=16, validation_split=0.1)

# -----------------------------
# Save the trained model as survival_model.h5
# -----------------------------
model.save("survival_model.h5")

print("✅ Survival model trained and saved as 'survival_model.h5'")
