import pytest

from models.model_loader import ModelBundle


@pytest.fixture(scope="module")
def model_bundle():
    return ModelBundle(version="v1")


def test_model_bundle_loads(model_bundle):
    assert model_bundle.version == "v1"
    assert model_bundle.model is not None
    assert model_bundle.scaler is not None
    assert model_bundle.feature_columns is not None
    assert model_bundle.score_params is not None


def test_feature_columns_non_empty(model_bundle):
    assert len(model_bundle.feature_columns) > 0


def test_score_params_valid(model_bundle):
    assert model_bundle.score_min < model_bundle.score_max


def test_predict_score_returns_float(model_bundle):
    features = {col: 0.0 for col in model_bundle.feature_columns}
    score = model_bundle.predict_score(features)
    assert isinstance(score, float)


def test_predict_score_in_range(model_bundle):
    features = {col: 0.0 for col in model_bundle.feature_columns}
    score = model_bundle.predict_score(features)
    assert 0.0 <= score <= 1.0


def test_predict_score_deterministic(model_bundle):
    features = {col: 1.0 for col in model_bundle.feature_columns}
    s1 = model_bundle.predict_score(features)
    s2 = model_bundle.predict_score(features)
    assert s1 == s2


def test_build_feature_vector_missing_features(model_bundle):
    with pytest.raises(ValueError, match="Features manquantes"):
        model_bundle._build_feature_vector({"only_one": 1.0})
