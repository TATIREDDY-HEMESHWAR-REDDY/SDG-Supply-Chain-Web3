import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split

# Sample dataset
data = {
    "transport_time": [10, 15, 20, 25],
    "price": [100, 200, 150, 300],
    "fraud": [0, 1, 0, 1]  # 0 = no fraud, 1 = fraud
}
df = pd.DataFrame(data)

# Train an AI model
X = df[["transport_time", "price"]]
y = df["fraud"]
model = RandomForestClassifier()
model.fit(X, y)

def predict_fraud(transport_time, price):
    result = model.predict([[transport_time, price]])
    return "Fraud Detected" if result[0] == 1 else "No Fraud"
