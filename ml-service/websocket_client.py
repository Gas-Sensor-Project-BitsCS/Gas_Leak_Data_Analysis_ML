
import asyncio
import json
import os
from pathlib import Path
import websockets
import requests
from sensor_handler import handle_sensor_reading
from dotenv import load_dotenv
load_dotenv(Path(__file__).parent / ".env")

load_dotenv()

REVERB_APP_KEY = os.getenv("REVERB_APP_KEY")
REVERB_HOST = os.getenv("REVERB_HOST", "127.0.0.1")
REVERB_PORT = os.getenv("REVERB_PORT", "8080")

LARAVEL_API_URL = os.getenv("LARAVEL_API_URL")
ML_SERVICE_TOKEN = os.getenv("ML_SERVICE_TOKEN")

CHANNEL = os.getenv(
    "REVERB_CHANNEL",
    "private-gas-monitoring"
)

AUTH_URL = f"{LARAVEL_API_URL}/api/internal/reverb-auth"

WS_URL = (
    f"ws://{REVERB_HOST}:{REVERB_PORT}/app/{REVERB_APP_KEY}"
    "?protocol=7&client=python&version=1.0&flash=false"
)


def authorize_channel(socket_id):
    """Ask Laravel to authorize our private channel subscription."""

    response = requests.post(
        AUTH_URL,
        headers={
            "X-ML-Service-Token": ML_SERVICE_TOKEN
        },
        json={
            "socket_id": socket_id,
            "channel_name": CHANNEL
        },
        timeout=10
    )

    response.raise_for_status()

    return response.json()["auth"]


async def connect_to_reverb():
    print("[CONNECTING] Connecting to Laravel Reverb...")

    async with websockets.connect(
        WS_URL,
        ping_interval=20,
        ping_timeout=20,
        open_timeout=15
    ) as websocket:

        print("[CONNECTED] WebSocket connection established")

        # Wait for Reverb connection response
        message = json.loads(await asyncio.wait_for(
            websocket.recv(),
            timeout=10
        ))

        if message.get("event") != "pusher:connection_established":
            raise RuntimeError(
                f"Unexpected Reverb response: {message}"
            )

        connection_data = json.loads(message["data"])
        socket_id = connection_data["socket_id"]

        print(f"[SOCKET ID] {socket_id}")

        # Authenticate private channel through Laravel
        auth_signature = await asyncio.to_thread(
            authorize_channel,
            socket_id
        )

        # Subscribe to private channel
        subscribe_message = {
            "event": "pusher:subscribe",
            "data": {
                "auth": auth_signature,
                "channel": CHANNEL
            }
        }

        await websocket.send(json.dumps(subscribe_message))

        print(f"[SUBSCRIBING] {CHANNEL}")

        # Wait for subscription confirmation
        while True:
            message = json.loads(await asyncio.wait_for(
                websocket.recv(),
                timeout=15
            ))

            event = message.get("event")

            if event == "pusher_internal:subscription_succeeded":
                if message.get("channel") == CHANNEL:
                    print(f"[SUBSCRIBED] {CHANNEL}")
                    break

            elif event == "pusher:subscription_error":
                raise RuntimeError(
                    f"Subscription failed: {message}"
                )

        # Listen for events continuously
        async for raw_message in websocket:

            message = json.loads(raw_message)

            event = message.get("event")

            # Handle Pusher protocol ping
            if event == "pusher:ping":
                await websocket.send(json.dumps({
                    "event": "pusher:pong",
                    "data": {}
                }))
                continue

            if event == "sensor.reading.received":
                data = message.get("data", {})

                if isinstance(data, str):
                    data = json.loads(data)

                reading = data.get("reading", data)

                print("\n[READING RECEIVED]")
                print(json.dumps(reading, indent=4))

                handle_sensor_reading(reading)


async def run_forever():

    retry_delay = 2

    while True:
        try:
            await connect_to_reverb()

            retry_delay = 2

        except asyncio.CancelledError:
            raise

        except Exception as error:
            print(f"[CONNECTION ERROR] {error}")
            print(f"[RECONNECTING] Retrying in {retry_delay} seconds...")

            await asyncio.sleep(retry_delay)

            retry_delay = min(retry_delay * 2, 30)


if __name__ == "__main__":
    asyncio.run(run_forever())
