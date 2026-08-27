# training/validate_thresholds.py
from sklearn.metrics import classification_report


def validate_against_synthetic_anomalies(features_df, y_true_column="is_synthetic_anomaly"):
    """
    Si vous avez gardé une trace des anomalies injectées par le simulateur
    (à ajouter dans telemetry_readings ou reconstruit a posteriori via un
    seuillage simple sur les capteurs), validez ici la précision du modèle.
    """
    if y_true_column not in features_df.columns:
        print("Pas de ground truth disponible — étape ignorée.")
        return

    for vehicle_type in features_df["vehicle_type"].unique():
        subset = features_df[features_df["vehicle_type"] == vehicle_type]
        threshold = subset["anomaly_score"].quantile(0.97)
        y_pred = (subset["anomaly_score"] > threshold).astype(int)
        y_true = subset[y_true_column].astype(int)
        print(f"\n=== {vehicle_type} ===")
        print(classification_report(y_true, y_pred))