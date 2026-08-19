# app/profiles.py

import random
from typing import Dict, Any


# ============================================================
# Vehicle profiles
# ============================================================
#
# Comportement DE BASE de chaque type de véhicule, par temps normal.
# La météo n'est PAS dupliquée ici -- son effet est appliqué séparément
# via WEATHER_SENSOR_MODIFIERS, au moment de la génération d'une lecture
# (voir generate_normal_reading). Cela évite de maintenir un profil
# complet par combinaison véhicule x météo (15 blocs) -- on maintient
# seulement 3 profils véhicule + 5 jeux de modificateurs météo (8 blocs).
#
# "mileage" n'est plus tiré à chaque lecture : initial_mileage_for()
# fournit uniquement la valeur de DÉPART, tirée une seule fois par
# véhicule simulé (voir generator.py) ; ensuite le kilométrage est
# incrémenté progressivement à partir de la vitesse calculée.
# ============================================================

NORMAL_PROFILES = {

    "VAN": {
        "initial_mileage": (120000, 50000),

        "engine_temperature": (92, 5),
        "oil_level": (75, 5),
        "oil_pressure": (3.5, 0.4),
        "vibration": (2.0, 0.5),

        "speed": (65, 20),
        "rpm": (1900, 300),

        "fuel_level": (60, 20),
        "fuel_consumption": (9.0, 1.5),

        "battery_voltage": (13.8, 0.3),
        "brake_wear": (35, 15),
    },

    "TRUCK": {
        "initial_mileage": (250000, 80000),

        "engine_temperature": (96, 6),
        "oil_level": (70, 6),
        "oil_pressure": (3.8, 0.5),
        "vibration": (4.5, 1.0),

        "speed": (60, 15),
        "rpm": (1600, 250),

        "fuel_level": (55, 20),
        "fuel_consumption": (22.0, 4.0),

        "battery_voltage": (13.7, 0.3),
        "brake_wear": (45, 15),
    },

    "CAR": {
        "initial_mileage": (80000, 30000),

        "engine_temperature": (88, 4),
        "oil_level": (80, 4),
        "oil_pressure": (3.2, 0.3),
        "vibration": (1.2, 0.3),

        "speed": (70, 20),
        "rpm": (2200, 350),

        "fuel_level": (65, 20),
        "fuel_consumption": (7.0, 1.2),

        "battery_voltage": (13.9, 0.25),
        "brake_wear": (30, 12),
    },
}


# ============================================================
# Environment / weather profiles
# ============================================================
#
# Utilisés uniquement pour le TIRAGE INITIAL d'un environnement
# (premier appel de generate_environment, previous=None). Ensuite,
# l'environnement évolue progressivement à partir de lui-même.
# ============================================================

WEATHER_PROFILES = {
    "NORMAL": {
        "temperature": (22, 5), "humidity": (55, 15), "pressure": (1013, 8),
        "wind_speed": (10, 5), "rain_probability": 0.05, "road_condition": "NORMAL",
    },
    "HOT": {
        "temperature": (38, 5), "humidity": (45, 15), "pressure": (1008, 7),
        "wind_speed": (12, 6), "rain_probability": 0.02, "road_condition": "DRY",
    },
    "COLD": {
        "temperature": (5, 5), "humidity": (70, 15), "pressure": (1015, 8),
        "wind_speed": (15, 7), "rain_probability": 0.10, "road_condition": "NORMAL",
    },
    "RAINY": {
        "temperature": (18, 5), "humidity": (80, 10), "pressure": (1005, 8),
        "wind_speed": (20, 8), "rain_probability": 0.85, "road_condition": "WET",
    },
    "STORM": {
        "temperature": (20, 6), "humidity": (85, 10), "pressure": (995, 10),
        "wind_speed": (45, 15), "rain_probability": 0.95, "road_condition": "DANGEROUS",
    },
}


# ============================================================
# Weather impact modifiers
# ============================================================
#
# Effet de CHAQUE type météo sur les capteurs, appliqué PAR-DESSUS
# le profil de base du véhicule (NORMAL_PROFILES). Un seul jeu de
# modificateurs par météo, indépendant du type de véhicule -- évite
# la duplication de 15 profils complets (voir explication précédente).
#
# *_add   : valeur ajoutée directement à la mesure de base
# *_mult  : facteur multiplicatif appliqué à la mesure de base
# ============================================================

WEATHER_SENSOR_MODIFIERS = {
    "NORMAL": {
        "engine_temperature_add": 0,
        "oil_pressure_mult": 1.00,
        "vibration_mult": 1.00,
        "fuel_consumption_mult": 1.00,
        "brake_wear_mult": 1.00,
        "battery_voltage_add": 0.0,
    },
    "HOT": {
        "engine_temperature_add": 8,
        "oil_pressure_mult": 0.95,
        "vibration_mult": 1.00,
        "fuel_consumption_mult": 1.05,
        "brake_wear_mult": 1.00,
        "battery_voltage_add": -0.1,
    },
    "COLD": {
        "engine_temperature_add": -6,
        "oil_pressure_mult": 1.10,
        "vibration_mult": 1.05,
        "fuel_consumption_mult": 1.15,
        "brake_wear_mult": 1.05,
        "battery_voltage_add": -0.3,
    },
    "RAINY": {
        "engine_temperature_add": -2,
        "oil_pressure_mult": 1.00,
        "vibration_mult": 1.10,
        "fuel_consumption_mult": 1.10,
        "brake_wear_mult": 1.20,
        "battery_voltage_add": 0.0,
    },
    "STORM": {
        "engine_temperature_add": -3,
        "oil_pressure_mult": 1.00,
        "vibration_mult": 1.25,
        "fuel_consumption_mult": 1.25,
        "brake_wear_mult": 1.35,
        "battery_voltage_add": -0.1,
    },
}


ANOMALY_TYPES = [
    "overheating", "bearing_failure", "oil_leak", "low_oil_pressure",
    "battery_problem", "brake_wear", "fuel_problem",
]


# ============================================================
# Utility functions
# ============================================================

def clamp(value: float, minimum: float, maximum: float) -> float:
    """Keep a value inside [minimum, maximum]."""
    return max(minimum, min(value, maximum))


def get_weather_modifiers(weather_type: str) -> dict:
    """Retrouve les modificateurs météo pour un type donné (repli sur NORMAL)."""
    return WEATHER_SENSOR_MODIFIERS.get(weather_type, WEATHER_SENSOR_MODIFIERS["NORMAL"])


def _infer_weather_type(temperature: float, wind_speed: float, rain: bool) -> str:
    """
    Déduit une catégorie météo cohérente à partir des valeurs numériques
    actuelles (après évolution progressive), pour piloter les modificateurs
    de capteurs sans réintroduire un tirage aléatoire indépendant du
    contexte précédent.
    """
    if wind_speed > 40 and rain:
        return "STORM"
    if rain:
        return "RAINY"
    if temperature >= 32:
        return "HOT"
    if temperature <= 8:
        return "COLD"
    return "NORMAL"


def initial_mileage_for(vehicle_type: str) -> float:
    """
    Tire UNE SEULE FOIS le kilométrage de départ d'un véhicule, au
    moment de sa création dans le simulateur (voir generator.py).
    Ne doit JAMAIS être rappelée ensuite pour ce même véhicule.
    """
    if vehicle_type not in NORMAL_PROFILES:
        raise ValueError(f"Unknown vehicle type: {vehicle_type}")

    mean, std = NORMAL_PROFILES[vehicle_type]["initial_mileage"]
    return max(0.0, random.gauss(mean, std))


# ============================================================
# Environment generation / evolution
# ============================================================

def generate_environment(previous: Dict[str, Any] | None = None) -> Dict[str, Any]:
    """
    Génère ou fait évoluer les conditions environnementales.

    - previous is None : tirage initial d'un environnement (premier
      appel pour un véhicule).
    - previous fourni : évolution PROGRESSIVE à partir de l'état
      précédent -- la météo ne change jamais brutalement de catégorie
      d'un appel à l'autre (voir _infer_weather_type).
    """

    # --------------------------------------------------------
    # Première génération
    # --------------------------------------------------------
    if previous is None:
        weather_type = random.choices(
            list(WEATHER_PROFILES.keys()),
            weights=[55, 15, 10, 15, 5],
            k=1,
        )[0]

        profile = WEATHER_PROFILES[weather_type]

        temperature = random.gauss(*profile["temperature"])
        humidity = clamp(random.gauss(*profile["humidity"]), 0, 100)
        pressure = random.gauss(*profile["pressure"])
        wind_speed = max(0, random.gauss(*profile["wind_speed"]))
        rain = random.random() < profile["rain_probability"]
        road_condition = "WET" if rain else profile["road_condition"]

        return {
            "weather_type": weather_type,
            "temperature": round(temperature, 2),
            "humidity": round(humidity, 2),
            "pressure": round(pressure, 2),
            "rain": rain,
            "wind_speed": round(wind_speed, 2),
            "road_condition": road_condition,
        }

    # --------------------------------------------------------
    # Évolution progressive de l'environnement existant
    # --------------------------------------------------------
    previous_temperature = previous["temperature"]
    previous_humidity = previous["humidity"]
    previous_pressure = previous["pressure"]
    previous_wind_speed = previous["wind_speed"]
    previous_rain = previous["rain"]
    previous_road_condition = previous["road_condition"]

    # Temperature : variation faible par rapport à la valeur précédente
    temperature = clamp(previous_temperature + random.gauss(0, 1.5), -10, 50)

    # Humidity
    humidity = clamp(previous_humidity + random.gauss(0, 3), 0, 100)

    # Atmospheric pressure
    pressure = clamp(previous_pressure + random.gauss(0, 2), 970, 1040)

    # Wind speed
    wind_speed = clamp(previous_wind_speed + random.gauss(0, 3), 0, 120)

    # Rain : persistance -- plus de chances de continuer que de s'arrêter net
    rain = random.random() < (0.80 if previous_rain else 0.15)

    # Road condition
    if rain:
        road_condition = "WET"
    elif previous_road_condition == "WET":
        # Même après l'arrêt de la pluie, la route peut rester humide un moment
        road_condition = "WET" if random.random() < 0.70 else "NORMAL"
    elif wind_speed > 60:
        road_condition = "DANGEROUS"
    else:
        road_condition = "NORMAL"

    # weather_type dérivé des valeurs numériques ACTUELLES, cohérent avec
    # l'évolution progressive plutôt qu'un nouveau tirage indépendant.
    weather_type = _infer_weather_type(temperature, wind_speed, rain)

    return {
        "weather_type": weather_type,
        "temperature": round(temperature, 2),
        "humidity": round(humidity, 2),
        "pressure": round(pressure, 2),
        "rain": rain,
        "wind_speed": round(wind_speed, 2),
        "road_condition": road_condition,
    }


# ============================================================
# Normal telemetry
# ============================================================

def generate_normal_reading(
    vehicle_type: str,
    current_mileage: float,
    elapsed_seconds: float,
    environment: Dict[str, Any] | None = None,
) -> dict:
    """
    Generate a realistic normal telemetry reading.

    Le comportement de base dépend du véhicule (NORMAL_PROFILES) ;
    la météo module ensuite chaque capteur pertinent via
    WEATHER_SENSOR_MODIFIERS -- jamais l'inverse (l'environnement
    n'est plus un simple "plus" marginal sur un seul capteur).

    current_mileage : kilométrage ACTUEL, fourni par l'appelant --
                       jamais retiré au hasard ici.
    elapsed_seconds  : temps écoulé depuis la dernière lecture, utilisé
                        pour calculer la distance parcourue.
    """

    if vehicle_type not in NORMAL_PROFILES:
        raise ValueError(f"Unknown vehicle type: {vehicle_type}")

    profile = NORMAL_PROFILES[vehicle_type]

    if environment is None:
        environment = generate_environment()

    ambient_temperature = environment["temperature"]
    modifiers = get_weather_modifiers(environment.get("weather_type", "NORMAL"))

    # --------------------------------------------------------
    # Speed -- réduite par vent fort / tempête
    # --------------------------------------------------------
    speed = max(0, random.gauss(*profile["speed"]))
    if environment["wind_speed"] > 40:
        speed *= 0.85
    speed = clamp(speed, 0, 130)

    # --------------------------------------------------------
    # Mileage -- INCRÉMENTÉ, jamais rééchantillonné
    # --------------------------------------------------------
    distance_travelled = speed * (elapsed_seconds / 3600.0)
    mileage = current_mileage + distance_travelled

    # --------------------------------------------------------
    # RPM
    # --------------------------------------------------------
    base_rpm, rpm_std = profile["rpm"]
    rpm_from_speed = speed * random.uniform(8, 15)
    rpm = base_rpm + rpm_from_speed - 700
    rpm += random.gauss(0, rpm_std)
    rpm = clamp(rpm, 700, 5000)

    # --------------------------------------------------------
    # Engine temperature -- effet météo additif
    # --------------------------------------------------------
    base_engine_temp, engine_temp_std = profile["engine_temperature"]
    environmental_effect = (ambient_temperature - 20) * 0.25
    rpm_effect = max(0, rpm - 1500) * 0.003
    engine_temperature = (
        base_engine_temp
        + environmental_effect
        + rpm_effect
        + modifiers["engine_temperature_add"]
        + random.gauss(0, engine_temp_std)
    )

    # --------------------------------------------------------
    # Oil level / pressure -- effet météo multiplicatif sur la pression
    # --------------------------------------------------------
    oil_level = clamp(random.gauss(*profile["oil_level"]), 0, 100)

    base_oil_pressure, oil_pressure_std = profile["oil_pressure"]
    oil_pressure = clamp(
        (base_oil_pressure + (rpm - 1500) * 0.0002 + random.gauss(0, oil_pressure_std))
        * modifiers["oil_pressure_mult"],
        1.0, 6.0,
    )

    # --------------------------------------------------------
    # Vibration -- effet météo multiplicatif (route dégradée)
    # --------------------------------------------------------
    base_vibration, vibration_std = profile["vibration"]
    vibration = max(
        0,
        (base_vibration + max(0, rpm - 1500) * 0.0004 + random.gauss(0, vibration_std))
        * modifiers["vibration_mult"],
    )

    # --------------------------------------------------------
    # Fuel level / consumption -- effet météo multiplicatif
    # --------------------------------------------------------
    fuel_level = clamp(random.gauss(*profile["fuel_level"]), 0, 100)

    base_consumption, consumption_std = profile["fuel_consumption"]
    fuel_consumption = max(
        0,
        (base_consumption + speed * 0.025 + max(0, rpm - 1800) * 0.0005
         + random.gauss(0, consumption_std))
        * modifiers["fuel_consumption_mult"],
    )

    # --------------------------------------------------------
    # Battery voltage -- effet météo additif
    # --------------------------------------------------------
    battery_voltage = clamp(
        random.gauss(*profile["battery_voltage"]) + modifiers["battery_voltage_add"],
        11.5, 14.8,
    )

    # --------------------------------------------------------
    # Brake wear -- effet météo multiplicatif (usure accélérée)
    # --------------------------------------------------------
    base_brake_wear, brake_wear_std = profile["brake_wear"]
    brake_wear = clamp(
        random.gauss(base_brake_wear, brake_wear_std) * modifiers["brake_wear_mult"],
        0, 100,
    )

    return {
        "mileage": round(mileage, 1),

        "environment": {
            "temperature": round(ambient_temperature, 2),
            "humidity": environment["humidity"],
            "pressure": environment["pressure"],
            "rain": environment["rain"],
            "wind_speed": environment["wind_speed"],
            "road_condition": environment["road_condition"],
        },

        "sensors": {
            "engine_temperature": round(engine_temperature, 2),
            "oil_level": round(oil_level, 2),
            "oil_pressure": round(oil_pressure, 2),
            "vibration": round(vibration, 2),
            "speed": round(speed, 2),
            "rpm": round(rpm, 0),
            "fuel_level": round(fuel_level, 2),
            "fuel_consumption": round(fuel_consumption, 2),
            "battery_voltage": round(battery_voltage, 2),
            "brake_wear": round(brake_wear, 2),
        },
    }


# ============================================================
# Anomaly telemetry
# ============================================================

def generate_anomaly_reading(
    vehicle_type: str,
    current_mileage: float,
    elapsed_seconds: float,
    environment: Dict[str, Any] | None = None,
) -> dict:
    """
    Generate a telemetry reading containing an artificial mechanical
    anomaly, injectée dans une lecture normale par ailleurs cohérente
    avec le véhicule ET la météo courante (voir generate_normal_reading).

    Les anomalies les plus sensibles au contexte météo (freinage,
    surchauffe) intègrent également les modificateurs météo, pour
    rester cohérentes avec le comportement "normal" perturbé.
    """
    if environment is None:
        environment = generate_environment()

    base = generate_normal_reading(vehicle_type, current_mileage, elapsed_seconds, environment)

    weather_type = environment.get("weather_type", "NORMAL")
    modifiers = get_weather_modifiers(weather_type)

    anomaly_type = random.choice(ANOMALY_TYPES)
    sensors = base["sensors"]

    if anomaly_type == "overheating":
        ambient_temperature = environment["temperature"]
        sensors["engine_temperature"] = round(
            random.gauss(115 + max(0, ambient_temperature - 25) * 0.3, 5)
            + modifiers["engine_temperature_add"],
            2,
        )

    elif anomaly_type == "bearing_failure":
        sensors["vibration"] = round(
            random.gauss(8.0, 1.5) * modifiers["vibration_mult"], 2
        )
        sensors["engine_temperature"] = round(
            sensors["engine_temperature"] + random.uniform(5, 15), 2
        )

    elif anomaly_type == "oil_leak":
        sensors["oil_level"] = round(clamp(random.gauss(20, 5), 0, 100), 2)
        sensors["oil_pressure"] = round(
            clamp(random.gauss(1.5, 0.4) * modifiers["oil_pressure_mult"], 0.5, 6), 2
        )

    elif anomaly_type == "low_oil_pressure":
        sensors["oil_pressure"] = round(
            clamp(random.gauss(1.2, 0.3) * modifiers["oil_pressure_mult"], 0.3, 6), 2
        )
        sensors["engine_temperature"] = round(
            sensors["engine_temperature"] + random.uniform(5, 12), 2
        )

    elif anomaly_type == "battery_problem":
        sensors["battery_voltage"] = round(
            random.gauss(11.2, 0.4) + modifiers["battery_voltage_add"], 2
        )

    elif anomaly_type == "brake_wear":
        severity = random.gauss(90, 5) * modifiers["brake_wear_mult"]
        sensors["brake_wear"] = round(clamp(severity, 0, 100), 2)

    elif anomaly_type == "fuel_problem":
        sensors["fuel_level"] = round(clamp(random.gauss(8, 4), 0, 100), 2)
        sensors["fuel_consumption"] = round(
            random.gauss(sensors["fuel_consumption"] * 1.5, 1.5)
            * modifiers["fuel_consumption_mult"],
            2,
        )

    base["anomaly_type"] = anomaly_type
    return base