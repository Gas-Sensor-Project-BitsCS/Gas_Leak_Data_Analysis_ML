# Gas Monitoring ML Service

Python-based machine learning service for the IoT Gas Monitoring System. It receives real-time sensor readings from Laravel through a Reverb WebSocket connection, processes them using a trained machine learning model, and sends the resulting gas classification back to Laravel.

## 1. Overview

The ML service performs the following operations:

1. Connects to the Laravel Reverb WebSocket server.
2. Authenticates with Laravel to subscribe to the private `gas-monitoring` channel.
3. Receives real-time sensor readings from ESP32 devices.
4. Passes gas, temperature, and humidity values to the trained ML model.
5. Generates one of three classifications:
   - `Critical`
   - `Warning`
   - `Normal`
6. Calculates prediction confidence.
7. Sends the prediction and sensor values to the Laravel API.
8. Laravel broadcasts the prediction to the dashboard.

### System data flow

```text
ESP32 Sensor
     |
     v
Laravel Backend
     |
     v
Laravel Reverb
     |
     v
Python ML Service
     |
     v
Trained ML Model
     |
     v
Prediction + Confidence
     |
     v
Laravel Prediction API
     |
     v
Laravel Reverb
     |
     v
Dashboard
```

## 2. Project Structure

```text
ml-service/
│
├── models/
│   └── new_model.pkl
│
├── .env
├── prediction.py
├── sensor_handler.py
├── websocket_client.py
├── requirements.txt
└── README.md
```

### File descriptions

| File | Description |
|---|---|
| `models/new_model.pkl` | Trained machine learning model |
| `prediction.py` | Loads the model and generates predictions |
| `sensor_handler.py` | Processes incoming sensor readings and sends predictions to Laravel |
| `websocket_client.py` | Connects to Laravel Reverb and listens for sensor events |
| `.env` | Stores configuration and authentication credentials |
| `requirements.txt` | Python dependencies |

## 3. Prerequisites

Install the following before setting up the service:

- Python 3.10 or compatible version supported by the trained model's dependencies.
- pip (Python package manager).
- Git.
- Access to the Laravel Gas Monitoring Server.
- A copy of the trained model file: `new_model.pkl`.

**Important:** The model file must be placed inside `ml-service/models/`. It is loaded from this location by `prediction.py`.

## Environment Configuration

The ML service uses environment variables to connect to Laravel Reverb, communicate with the Laravel API, and authenticate requests.

### Step 1: Create the environment file

After cloning the repository, navigate to the `ml-service` directory.

Copy the example environment file:

**Windows:**
```bash
copy .env.example .env
```

**Linux / macOS:**
```bash
cp .env.example .env
```

### Step 2: Configure the environment variables

Open the newly created `.env` file and configure the following values.

| Variable | Purpose | Where to get it |
|---|---|---|
| `REVERB_APP_KEY` | Authenticates the WebSocket application connection | Laravel `.env` → `REVERB_APP_KEY` |
| `REVERB_HOST` | Hostname or IP address of the Reverb server | Laravel Reverb configuration |
| `REVERB_PORT` | WebSocket server port | Laravel `.env` → `REVERB_PORT` |
| `LARAVEL_API_URL` | Base URL used to send predictions to Laravel | Laravel server URL |
| `ML_SERVICE_TOKEN` | Authenticates the Python service with Laravel's internal APIs | Generate a shared secret and configure it in both projects |
| `REVERB_CHANNEL` | Private channel used to receive sensor readings | Laravel broadcasting configuration |

### Step 3: Configure the Reverb connection

The Python service connects to Laravel Reverb to receive sensor readings in real time.

Make sure these settings match your Laravel project:

```env
REVERB_APP_KEY=your_laravel_reverb_app_key
REVERB_HOST=127.0.0.1
REVERB_PORT=8080
REVERB_CHANNEL=private-gas-monitoring
```

If Python and Laravel run on different machines, `127.0.0.1` will not point to the Laravel machine. Replace it with the Laravel server's reachable hostname or IP address.

### Step 4: Configure Laravel API URL

```env
LARAVEL_API_URL=http://127.0.0.1:8000
```

This is the base URL of the Laravel backend.

The Python service uses this URL to send predictions to:

```text
/api/internal/ml-predictions
```

For local development, make sure the Laravel server is running on the configured port.

### Step 5: Configure ML service authentication

Generate a secure token using Python:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Copy the generated token into the Python `.env` file:

```env
ML_SERVICE_TOKEN=your_generated_secret
```

Add the exact same token to the Laravel project's `.env` file:

```env
ML_SERVICE_TOKEN=your_generated_secret
```

Both applications must use the same token. Laravel uses it to verify that incoming prediction requests originate from the authorized ML service.

After updating the Laravel environment, run:

```bash
php artisan config:clear
```

### Step 6: Security precautions

- Never commit `.env` to GitHub.
- Keep `.env.example` in the repository with placeholder values.
- Never publish your actual `ML_SERVICE_TOKEN`.
- Generate your own token instead of reusing another developer's token.
- Do not share production credentials in public repositories or messages.

### Environment Configuration Checklist

Before running the ML service, verify:

- [ ] `.env` has been created from `.env.example`.
- [ ] `REVERB_APP_KEY` matches Laravel.
- [ ] `REVERB_HOST` and `REVERB_PORT` point to the correct Reverb server.
- [ ] `LARAVEL_API_URL` points to the correct Laravel backend.
- [ ] `ML_SERVICE_TOKEN` matches in both applications.
- [ ] `REVERB_CHANNEL` matches Laravel's private broadcasting channel.


## 5. Laravel Backend Configuration

Before starting the Python service, make sure the Laravel backend is configured.

The Laravel `.env` file should contain:

```env
BROADCAST_CONNECTION=reverb

REVERB_APP_KEY=your_reverb_app_key
REVERB_APP_SECRET=your_reverb_app_secret
REVERB_APP_ID=your_reverb_app_id

REVERB_HOST=127.0.0.1
REVERB_PORT=8080

ML_SERVICE_TOKEN=your_shared_ml_service_token
```

The token must be identical in both Laravel and Python configurations.

Laravel must also have:

- A working Reverb server.
- A private `gas-monitoring` broadcasting channel.
- The internal Reverb authentication endpoint:
  `/api/internal/reverb-auth`
- The ML prediction endpoint:
  `/api/internal/ml-predictions`
- The `PredictionReceived` broadcasting event.

## 6. Running the Service

Start the services in the following order.

### Terminal 1: Laravel backend

Navigate to the Laravel project:

```bash
php artisan serve
```

### Terminal 2: Laravel Reverb

Navigate to the Laravel project:

```bash
php artisan reverb:start
```

### Terminal 3: Python ML service

Navigate to the `ml-service` directory, activate the virtual environment, and run:

```bash
python websocket_client.py
```

The Python service should connect to Reverb and subscribe to the private `gas-monitoring` channel.

## 7. Prediction Input

The Python service receives sensor readings from Laravel in the following format:

```json
{
    "device_id": 1,
    "device_uid": "ESP32-001",
    "gas_value": "300",
    "temperature": "35",
    "humidity": "60",
    "recorded_at": "2026-12-09T08:30:23.000000Z"
}
```

The service maps the incoming fields to the model's expected input:

| Sensor Reading | Model Input |
|---|---|
| `gas_value` | `MQ2` |
| `temperature` | `TEMP` |
| `humidity` | `HUMIDITY` |

## 8. Prediction Output

The model generates one of three classifications:

| Classification | Description |
|---|---|
| Critical | Critical gas condition classification |
| Warning | Warning-level gas condition classification |
| Normal | Normal gas condition classification |

The service also calculates a confidence percentage.

Example terminal output:

```text
[ML PREDICTION]

Gas Value: 300.0
Temperature: 35.0
Humidity: 60.0

Prediction: Critical
Confidence: 100.0%

[PREDICTION SENT TO LARAVEL]
```

## 9. Database Storage

The Laravel backend handles prediction storage.

- `Critical` predictions are saved in the `ml_predictions` table.
- `Warning` predictions are saved in the `ml_predictions` table.
- `Normal` predictions are broadcast in real time but are not stored.

The Python service does not directly access the Laravel database.

## 10. Troubleshooting

### Connection refused

Check that Laravel and Reverb are running and that the host and port in `.env` are correct.

### Authentication failed

Check that:

- `ML_SERVICE_TOKEN` matches in Python and Laravel.
- Laravel's internal Reverb authentication endpoint is available.
- The Python service is using the correct API URL.

### Model file not found

Ensure the model exists at:

```text
ml-service/models/new_model.pkl
```

### Module not found

Activate the virtual environment and install dependencies:

```bash
pip install -r requirements.txt
```

### Laravel returns HTTP 422

Check the validation response body and verify that the prediction payload contains the required fields:

- `device_id`
- `device_uid`
- `prediction`
- `confidence`
- `gas_value`
- `temperature`
- `humidity`
- `recorded_at`

Also verify that the prediction label is exactly `Critical`, `Warning`, or `Normal`.

### No predictions received

Check that:

- The ESP32 is sending readings successfully.
- Laravel is broadcasting sensor events.
- The Python service is subscribed to the private channel.
- The Reverb connection is active.

## 11. Important Notes

- Keep the Python virtual environment separate from the Laravel environment.
- Do not commit `.env` or other files containing credentials.
- The trained model must be compatible with the installed Python and ML library versions.
- Prediction confidence represents the model's confidence, not a guarantee of real-world accuracy.
- The ML classification is an additional monitoring feature. Existing threshold-based safety alerts in Laravel should remain independent of ML predictions.

---

**Project:** IoT Gas Monitoring System  
**Component:** Python ML Prediction Service  
**Communication:** Laravel Reverb WebSocket + Laravel REST API  
**Model:** `new_model.pkl`
