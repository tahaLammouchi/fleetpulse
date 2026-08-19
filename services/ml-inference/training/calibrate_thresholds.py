# training/calibrate_thresholds.py

import os

import joblib
import numpy as np
import pandas as pd

# ============================================================
# Configuration
# ============================================================

MODEL_VERSION = os.getenv("MODEL_VERSION", "v1")

# 97e percentile = environ 3% des observations
# considérées comme les plus extrêmes.
THRESHOLD_PERCENTILE = int(os.getenv("THRESHOLD_PERCENTILE", "97"))

DATASET_PATH = "training/telemetry_export.parquet"

MODEL_PATH = f"models/isolation_forest_{MODEL_VERSION}.joblib"
SCALER_PATH = f"models/scaler_{MODEL_VERSION}.joblib"
FEATURES_PATH = f"models/feature_columns_{MODEL_VERSION}.joblib"

THRESHOLDS_PATH = f"models/thresholds_{MODEL_VERSION}.joblib"
NORMALIZATION_PATH = f"models/score_normalization_{MODEL_VERSION}.joblib"

SQL_PATH = "training/thresholds_insert.sql"


# ============================================================
# Calibration
# ============================================================

def calibrate_thresholds(
    df: pd.DataFrame,
    features_df: pd.DataFrame,
    feature_columns: list,
    model,
    scaler,
) -> dict:
    """
    Calibre les seuils d'anomalie à partir du modèle entraîné.

    Pipeline :

        features
            ↓
        StandardScaler
            ↓
        Isolation Forest
            ↓
        raw_score
            ↓
        inversion du score
            ↓
        normalisation min-max
            ↓
        seuils par type de véhicule

    Les paramètres min/max sont sauvegardés afin que le
    model_loader.py puisse appliquer exactement la même
    transformation en production.
    """

    # ========================================================
    # 1. Préparation des features
    # ========================================================

    print("\n==============================================")
    print("1. Préparation des features")
    print("==============================================")

    X = features_df[feature_columns].values

    print(f"Nombre de lignes : {len(X)}")
    print(f"Nombre de features : {len(feature_columns)}")


    # ========================================================
    # 2. Standardisation
    # ========================================================

    print("\n==============================================")
    print("2. Standardisation")
    print("==============================================")

    X_scaled = scaler.transform(X)


    # ========================================================
    # 3. Score Isolation Forest
    # ========================================================

    print("\n==============================================")
    print("3. Calcul des scores Isolation Forest")
    print("==============================================")

    raw_scores = model.decision_function(X_scaled)

    # Isolation Forest :
    #
    # score élevé  -> observation normale
    # score faible  -> observation anormale
    #
    # On inverse donc le signe afin d'obtenir :
    #
    # score faible  -> normal
    # score élevé   -> anomalie

    anomaly_scores = -raw_scores

    print(
        f"Raw score min : {raw_scores.min():.6f}"
    )

    print(
        f"Raw score max : {raw_scores.max():.6f}"
    )

    print(
        f"Anomaly score min : {anomaly_scores.min():.6f}"
    )

    print(
        f"Anomaly score max : {anomaly_scores.max():.6f}"
    )


    # ========================================================
    # 4. Calcul des paramètres min/max
    # ========================================================

    print("\n==============================================")
    print("4. Calcul de la normalisation min-max")
    print("==============================================")

    score_min = float(anomaly_scores.min())
    score_max = float(anomaly_scores.max())

    if score_max <= score_min:
        raise ValueError(
            "Impossible de normaliser les scores : "
            f"score_min={score_min}, "
            f"score_max={score_max}"
        )

    print(f"Score min : {score_min:.6f}")
    print(f"Score max : {score_max:.6f}")


    # ========================================================
    # 5. Sauvegarde min/max
    # ========================================================

    normalization_params = {
        "min": score_min,
        "max": score_max,
    }

    joblib.dump(
        normalization_params,
        NORMALIZATION_PATH,
    )

    print(
        f"\nParamètres de normalisation sauvegardés : "
        f"{NORMALIZATION_PATH}"
    )


    # ========================================================
    # 6. Normalisation des scores entre 0 et 1
    # ========================================================

    normalized_scores = (
        (anomaly_scores - score_min)
        / (score_max - score_min)
    )

    # Protection numérique
    normalized_scores = np.clip(
        normalized_scores,
        0.0,
        1.0,
    )

    features_df = features_df.copy()

    features_df["anomaly_score"] = normalized_scores


    # ========================================================
    # 7. Vérification des scores normalisés
    # ========================================================

    print("\n==============================================")
    print("5. Vérification des scores normalisés")
    print("==============================================")

    print(
        f"Score normalisé min : "
        f"{normalized_scores.min():.4f}"
    )

    print(
        f"Score normalisé max : "
        f"{normalized_scores.max():.4f}"
    )

    print(
        f"Score normalisé moyen : "
        f"{normalized_scores.mean():.4f}"
    )


    # ========================================================
    # 8. Calcul des seuils par type de véhicule
    # ========================================================

    print("\n==============================================")
    print("6. Seuils par type de véhicule")
    print("==============================================")

    thresholds = {}

    vehicle_types = (
        features_df["vehicle_type"]
        .dropna()
        .unique()
    )

    for vehicle_type in sorted(vehicle_types):

        subset_scores = features_df.loc[
            features_df["vehicle_type"] == vehicle_type,
            "anomaly_score",
        ]

        if len(subset_scores) == 0:
            continue

        threshold = np.percentile(
            subset_scores,
            THRESHOLD_PERCENTILE,
        )

        thresholds[vehicle_type] = round(
            float(threshold),
            4,
        )

        print(
            f"{vehicle_type}: "
            f"seuil = {threshold:.4f} "
            f"(sur {len(subset_scores)} lectures)"
        )


    # ========================================================
    # 9. Seuil global de repli
    # ========================================================

    print("\n==============================================")
    print("7. Seuil global")
    print("==============================================")

    global_threshold = np.percentile(
        normalized_scores,
        THRESHOLD_PERCENTILE,
    )

    thresholds[None] = round(
        float(global_threshold),
        4,
    )

    print(
        f"Global (repli): "
        f"seuil = {global_threshold:.4f}"
    )


    return thresholds


# ============================================================
# Main
# ============================================================

if __name__ == "__main__":

    print("\n")
    print("==============================================")
    print(f"CALIBRATION DU MODÈLE {MODEL_VERSION}")
    print("==============================================")

    # ========================================================
    # 1. Chargement des données
    # ========================================================

    print("\nChargement du dataset...")

    df = pd.read_parquet(
        DATASET_PATH
    )

    print(
        f"Dataset : {len(df)} lignes"
    )

    print(
        f"Véhicules : "
        f"{df['vehicle_id'].nunique()}"
    )

    print(
        f"Types de véhicules : "
        f"{df['vehicle_type'].unique().tolist()}"
    )


    # ========================================================
    # 2. Préparation des features
    # ========================================================

    from train_model import prepare_features

    features_df, feature_columns = prepare_features(
        df
    )


    # ========================================================
    # 3. Chargement du modèle
    # ========================================================

    print("\nChargement du modèle...")

    model = joblib.load(
        MODEL_PATH
    )

    scaler = joblib.load(
        SCALER_PATH
    )

    # Vérification facultative de l'ordre des features
    saved_feature_columns = joblib.load(
        FEATURES_PATH
    )

    if feature_columns != saved_feature_columns:

        raise ValueError(
            "Les features utilisées pour la calibration "
            "ne correspondent pas aux features du modèle.\n\n"
            f"Train : {saved_feature_columns}\n"
            f"Calibration : {feature_columns}"
        )


    # ========================================================
    # 4. Calibration
    # ========================================================

    thresholds = calibrate_thresholds(
        df=df,
        features_df=features_df,
        feature_columns=feature_columns,
        model=model,
        scaler=scaler,
    )


    # ========================================================
    # 5. Sauvegarde des seuils
    # ========================================================

    joblib.dump(
        thresholds,
        THRESHOLDS_PATH,
    )

    print(
        f"\nSeuils sauvegardés : "
        f"{THRESHOLDS_PATH}"
    )


    # ========================================================
    # 6. Génération du SQL
    # ========================================================

    print("\nGénération du SQL...")

    with open(
        SQL_PATH,
        "w",
        encoding="utf-8",
    ) as f:

        f.write(
            "-- Généré automatiquement par "
            "calibrate_thresholds.py\n"
        )

        f.write(
            f"-- Model version : {MODEL_VERSION}\n"
        )

        f.write(
            f"-- Percentile : "
            f"{THRESHOLD_PERCENTILE}\n\n"
        )

        for vehicle_type, value in thresholds.items():

            if vehicle_type is None:
                vtype_sql = "NULL"
            else:
                vtype_sql = (
                    f"'{vehicle_type}'"
                )

            f.write(
                "INSERT INTO alert_threshold "
                "(vehicle_type, model_version, "
                "threshold_value, updated_at) "
                f"VALUES ({vtype_sql}, "
                f"'{MODEL_VERSION}', "
                f"{value}, NOW());\n"
            )

    print(
        f"SQL généré : {SQL_PATH}"
    )


    # ========================================================
    # 7. Résumé final
    # ========================================================

    print("\n==============================================")
    print("CALIBRATION TERMINÉE")
    print("==============================================")

    print("\nSeuils obtenus :")

    for vehicle_type, threshold in thresholds.items():

        label = (
            "GLOBAL"
            if vehicle_type is None
            else vehicle_type
        )

        print(
            f"  {label:<10} → {threshold:.4f}"
        )

    print("\nFichiers générés :")

    print(
        f"  ✓ {NORMALIZATION_PATH}"
    )

    print(
        f"  ✓ {THRESHOLDS_PATH}"
    )

    print(
        f"  ✓ {SQL_PATH}"
    )

    print("\nCalibration terminée avec succès.")