from pathlib import Path

import joblib

# ============================================================
# Répertoire des modèles (par défaut, relatif au package)
# ============================================================

MODELS_DIR = Path(__file__).resolve().parents[1] / "models"


class ModelBundle:
    """
    Charge tous les artefacts nécessaires à l'inférence :

    - Isolation Forest
    - StandardScaler
    - liste et ordre des features
    - paramètres de normalisation du score

    Le même bundle doit être utilisé pour une même version
    de modèle afin de garantir la cohérence entre entraînement,
    calibration et prédiction.
    """

    def __init__(self, version: str = "v1", models_dir: str | None = None):

        self.version = version

        if models_dir is not None:
            models_dir_path = Path(models_dir).resolve()
        else:
            models_dir_path = MODELS_DIR

        # ====================================================
        # Chargement du modèle
        # ====================================================

        self.model = joblib.load(
            models_dir_path / f"isolation_forest_{version}.joblib"
        )

        # ====================================================
        # Chargement du scaler
        # ====================================================

        self.scaler = joblib.load(
            models_dir_path / f"scaler_{version}.joblib"
        )

        # ====================================================
        # Chargement de l'ordre des features
        # ====================================================

        self.feature_columns = joblib.load(
            models_dir_path / f"feature_columns_{version}.joblib"
        )

        # ====================================================
        # Chargement des paramètres de normalisation
        # ====================================================

        score_params_path = (
            models_dir_path / f"score_normalization_{version}.joblib"
        )

        if not score_params_path.exists():
            raise FileNotFoundError(
                f"Paramètres de normalisation introuvables : "
                f"{score_params_path}"
            )

        self.score_params = joblib.load(score_params_path)

        self.score_min = self.score_params["min"]
        self.score_max = self.score_params["max"]

        # Protection contre une division par zéro
        if self.score_max <= self.score_min:
            raise ValueError(
                "Paramètres de normalisation invalides : "
                f"min={self.score_min}, max={self.score_max}"
            )

    # ========================================================
    # Construction du vecteur de features
    # ========================================================

    def _build_feature_vector(self, features: dict) -> list:

        missing_features = [
            col
            for col in self.feature_columns
            if col not in features
        ]

        if missing_features:
            raise ValueError(
                f"Features manquantes pour l'inférence : "
                f"{missing_features}"
            )

        return [
            features[col]
            for col in self.feature_columns
        ]

    # ========================================================
    # Prédiction du score d'anomalie
    # ========================================================

    def predict_score(self, features: dict) -> float:
        """
        Calcule un anomaly_score normalisé entre 0 et 1.

        0 ≈ comportement normal
        1 ≈ comportement très anormal

        La transformation est exactement la même que celle
        utilisée pendant la calibration.
        """

        # ----------------------------------------------------
        # 1. Construction du vecteur
        # ----------------------------------------------------

        X = [
            self._build_feature_vector(features)
        ]

        # ----------------------------------------------------
        # 2. Standardisation
        # ----------------------------------------------------

        X_scaled = self.scaler.transform(X)

        # ----------------------------------------------------
        # 3. Score Isolation Forest
        # ----------------------------------------------------

        raw_score = self.model.decision_function(X_scaled)[0]

        # Isolation Forest :
        # score faible -> plus anormal
        # score élevé  -> plus normal
        #
        # On inverse donc le signe pour obtenir :
        # score faible -> normal
        # score élevé  -> anormal

        anomaly_score = -raw_score

        # ----------------------------------------------------
        # 4. Normalisation min-max
        # ----------------------------------------------------

        normalized_score = (
            (anomaly_score - self.score_min)
            / (self.score_max - self.score_min)
        )

        # ----------------------------------------------------
        # 5. Limitation entre 0 et 1
        # ----------------------------------------------------

        normalized_score = max(
            0.0,
            min(1.0, normalized_score)
        )

        return round(normalized_score, 4)
