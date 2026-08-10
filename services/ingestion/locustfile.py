from locust import HttpUser, task, between

import random
import uuid
from datetime import datetime, timezone


class IngestionLoadTest(HttpUser):
    """
    Test de charge du service Ingestion.

    Chaque utilisateur Locust simule un client qui envoie
    régulièrement des événements de télémétrie.
    """

    wait_time = between(0.1, 0.5)

    @task
    def send_telemetry(self):

        payload = {
            "vehicle_id": str(uuid.uuid4()),

            "timestamp": datetime.now(
                timezone.utc
            ).isoformat(),

            "mileage": round(
                random.uniform(30000, 90000),
                1
            ),

            # ============================================
            # Environment
            # ============================================

            "environment": {
                "temperature": round(
                    random.uniform(15, 40),
                    2
                ),

                "humidity": round(
                    random.uniform(30, 90),
                    2
                ),

                "pressure": round(
                    random.uniform(990, 1030),
                    2
                ),

                "rain": random.choice([
                    True,
                    False
                ]),

                "wind_speed": round(
                    random.uniform(0, 50),
                    2
                ),

                "road_condition": random.choice([
                    "NORMAL",
                    "DRY",
                    "WET",
                ]),
            },

            # ============================================
            # Sensors
            # ============================================

            "sensors": {
                "engine_temperature": round(
                    random.uniform(80, 105),
                    2
                ),

                "oil_level": round(
                    random.uniform(50, 100),
                    2
                ),

                "oil_pressure": round(
                    random.uniform(2, 5),
                    2
                ),

                "vibration": round(
                    random.uniform(0.5, 5),
                    2
                ),

                "speed": round(
                    random.uniform(0, 130),
                    2
                ),

                "rpm": random.randint(
                    700,
                    4000
                ),

                "fuel_level": round(
                    random.uniform(10, 100),
                    2
                ),

                "fuel_consumption": round(
                    random.uniform(5, 25),
                    2
                ),

                "battery_voltage": round(
                    random.uniform(12, 14.5),
                    2
                ),

                "brake_wear": round(
                    random.uniform(0, 100),
                    2
                ),
            },
        }

        self.client.post(
            "/ingest",
            json=payload,
        )