
import requests
from pathlib import Path
from dotenv import load_dotenv
import os

from prediction import predict_gas

# Load ML service environment variables
load_dotenv(Path(__file__).parent / ".env")

LARAVEL_API_URL = os.getenv("LARAVEL_API_URL")
ML_SERVICE_TOKEN = os.getenv("ML_SERVICE_TOKEN")

PREDICTION_API = f"{LARAVEL_API_URL}/api/internal/ml-predictions"


def handle_sensor_reading(reading):

    try:
        # Extract sensor values
        MQ2 = float(reading["gas_value"])
        TEMP = float(reading["temperature"])
        HUMIDITY = float(reading["humidity"])

        # Generate ML prediction
        result = predict_gas(
            MQ2=MQ2,
            TEMP=TEMP,
            HUMIDITY=HUMIDITY
        )

        print("\n[ML PREDICTION]")
        print(f"Gas Value: {MQ2}")
        print(f"Temperature: {TEMP}")
        print(f"Humidity: {HUMIDITY}")
        print(f"Prediction: {result['prediction']}")
        print(f"Confidence: {result['confidence']}%")

        # Prepare payload for Laravel
        payload = {
            "device_id": reading["device_id"],
            "device_uid": reading["device_uid"],
            "prediction": result["prediction"],
            "confidence": result["confidence"],
            "gas_value": MQ2,
            "temperature": TEMP,
            "humidity": HUMIDITY,
            "recorded_at": reading.get("recorded_at")
        }

        # Send prediction to Laravel
        response = requests.post(
            PREDICTION_API,
            headers={
                "X-ML-Service-Token": ML_SERVICE_TOKEN
            },
            json=payload,
            timeout=10
        )
        
        response.raise_for_status()

        print("\n[PREDICTION SENT TO LARAVEL]")
        print(response.json())

        return result

    except KeyError as error:
        print(f"[INVALID READING] Missing field: {error}")

    except requests.RequestException as error:
        print(f"[LARAVEL API ERROR] {error}")

    except Exception as error:
        print(f"[PREDICTION ERROR] {error}")

    return None
