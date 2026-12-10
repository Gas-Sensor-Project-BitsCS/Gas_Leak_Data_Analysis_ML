
import joblib
import pandas as pd
from pathlib import Path

MODEL_PATH = Path(__file__).parent / "models" / "new_model.pkl"

# Load the trained model once
model = joblib.load(MODEL_PATH)


def predict_gas(MQ2: float, TEMP: float, HUMIDITY: float):
    input_data = pd.DataFrame([{
        "MQ2": MQ2,
        "TEMP": TEMP,
        "HUMIDITY": HUMIDITY
    }])

    prediction = model.predict(input_data)[0]
    probabilities = model.predict_proba(input_data)[0]

    return {
        "prediction": str(prediction),
        "confidence": round(float(max(probabilities)) * 100, 2)
    }
