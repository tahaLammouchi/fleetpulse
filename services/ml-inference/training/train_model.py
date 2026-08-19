# training/train_model.py

import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
import joblib


def prepare_features(df: pd.DataFrame):
    """
    Prépare toutes les features télémétriques utilisées
    par l'Isolation Forest.
    """

    features_df = df.copy()

    # ============================================================
    # Encodage des variables catégorielles
    # ============================================================

    road_condition_map = {
        "NORMAL": 0,
        "DRY": 1,
        "WET": 2,
        "DANGEROUS": 3
    }

    features_df["road_condition_encoded"] = (
        features_df["road_condition"]
        .map(road_condition_map)
        .fillna(0)
    )

    # Boolean -> 0/1
    features_df["rain_encoded"] = (
        features_df["rain"]
        .astype(int)
    )

    # ============================================================
    # Toutes les features numériques
    # ============================================================

    feature_columns = [
        # Environment
        "ambient_temperature",
        "humidity",
        "atmospheric_pressure",
        "wind_speed",

        # Sensors
        "engine_temperature",
        "oil_level",
        "oil_pressure",
        "vibration",
        "speed",
        "rpm",
        "fuel_level",
        "fuel_consumption",
        "battery_voltage",
        "brake_wear",

        # Encoded categorical / boolean
        "road_condition_encoded",
        "rain_encoded",
    ]

    # ============================================================
    # Vérification des colonnes
    # ============================================================

    missing_columns = [
        col for col in feature_columns
        if col not in features_df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Features manquantes dans le dataset : {missing_columns}"
        )

    # ============================================================
    # Gestion des valeurs manquantes
    # ============================================================

    for col in feature_columns:

        if features_df[col].isnull().any():

            median_value = features_df[col].median()

            features_df[col] = (
                features_df[col]
                .fillna(median_value)
            )

    return features_df, feature_columns


def train_isolation_forest(
    features_df: pd.DataFrame,
    feature_columns: list[str]
):

    X = features_df[feature_columns].values

    # ============================================================
    # Standardisation
    # ============================================================

    scaler = StandardScaler()

    X_scaled = scaler.fit_transform(X)

    # ============================================================
    # Isolation Forest
    # ============================================================

    model = IsolationForest(
        n_estimators=200,
        contamination=0.03,
        max_samples="auto",
        random_state=42,
        n_jobs=-1,
    )

    model.fit(X_scaled)

    return model, scaler


if __name__ == "__main__":

    # Le script est exécuté depuis services/ml-inference
    df = pd.read_parquet(
        "training/telemetry_export.parquet"
    )

    print(
        f"Dataset : {len(df)} lignes"
    )

    print(
        f"Véhicules : "
        f"{df['vehicle_id'].nunique()}"
    )

    # Préparation
    features_df, feature_columns = prepare_features(df)

    print("\nFeatures utilisées :")

    for feature in feature_columns:
        print(f"  - {feature}")

    print(
        f"\nNombre total de features : "
        f"{len(feature_columns)}"
    )

    # Entraînement
    model, scaler = train_isolation_forest(
        features_df,
        feature_columns
    )

    # ============================================================
    # Sauvegarde
    # ============================================================

    joblib.dump(
        model,
        "models/isolation_forest_v1.joblib"
    )

    joblib.dump(
        scaler,
        "models/scaler_v1.joblib"
    )

    joblib.dump(
        feature_columns,
        "models/feature_columns_v1.joblib"
    )

    print(
        "\nModèle entraîné et sauvegardé."
    )